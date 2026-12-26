"""Tests for ms41_defs.py on synthetic calibrations with real item names. No downloaded data: values and addresses are made up."""

from __future__ import annotations

import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Sequence
from xml.sax.saxutils import quoteattr

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms41/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms41_defs as md  # noqa: E402

md.CHAINS.update({"096001": (3, 0x3000), "091201": (3, 0x3000)})     # the synthetic calibrations have three segments

RPM, LOAD, MS = "X*32", "X*0.0211945", "X*0.005333"
LAMBDA_IGA = "X*0.375-23.625"
FILL = 0x5A


def crc(data: bytes, start: int) -> int:
    """CRC-16, 0xA001 reflected, bit by bit: written apart from the table in ms41_defs."""
    for b in data:
        start ^= b
        for _ in range(8):
            start = start >> 1 ^ 0xA001 if start & 1 else start >> 1
    return start


def swap(data: bytes) -> bytes:
    return b"".join(data[(a ^ 0x4000):(a ^ 0x4000) + 0x4000] for a in range(0, len(data), 0x4000))


class Car:
    """A calibration built item by item, with the pointers and point counts of an MS41, and the definitions of it."""

    def __init__(self, text: str = "096001", start: int = 0x60):
        self.text, self.at = text, start
        self.cal = bytearray([FILL]) * md.PARTIAL
        self.cal[:20] = b"\x4E\0\0\0\0\0\0\x09\0\0\0\0" + text.encode() + b"\0\0"
        self.cal[0x3004:] = b"\xFF" * (md.PARTIAL - 0x3004)
        self.cal[0x50:0x52], self.cal[0x2002:0x2004], self.cal[0x3002:0x3004] = b"\0\x20", b"\0\x30", b"\xFF\xFF"
        self.items, self.axes, self.spot = [], {}, {}

    @property
    def family(self) -> str:
        return md.FAMILIES[self.text[:4]][0]

    def put(self, raws, size: int, align: int = 2, signed: bool = False) -> int:
        self.at += self.at % align
        at = self.at
        for r in raws:
            self.cal[self.at:self.at + size] = int(r).to_bytes(size, "little", signed=signed)
            self.at += size
        assert self.at < 0x2000
        return at

    def axis(self, key: str, raws, size: int = 1, eq: str = RPM, units: str = "rpm") -> None:
        at = self.put([len(raws), *raws], size) + size
        self.axes[key] = (at, len(raws), size, eq, units)

    def add(self, name: str, rows: int, cols: int, raws, size: int = 1, eq: str = "X", units: str = "", x: str = "", y: str = "", **more) -> None:
        raws = [raws] * (rows * cols) if isinstance(raws, int) else list(raws)
        assert len(raws) == rows * cols, name
        self.put([self.axes[k][0] - self.axes[k][2] for k in (x, y) if k], 2)
        at = self.put(raws, size, 2 if x or y else size)
        self.spot[name] = at
        self.items.append(dict(dict(name=name, title=md.ALIASES.get(name, name), at=at, rows=rows, cols=cols, size=size, eq=eq, units=units,
                                    x=x, y=y, category="Test"), **more))

    def item(self, name: str) -> dict:
        return next(i for i in self.items if i["name"] == name)

    # -- files

    def partial(self, *put) -> bytes:
        """The 24 KB, with right sums. put: (offset, bytes) written first."""
        cal = bytearray(self.cal)
        for at, data in put:
            cal[at:at + len(data)] = data
        start = int.from_bytes(cal[14:16], "big")
        for a, b in ((0, 0x4E), (0x50, 0x2000), (0x2002, 0x3000)):
            cal[b:b + 2] = crc(cal[a:b], start).to_bytes(2, "little")
        return bytes(cal)

    def memory(self, *put, program: str = "") -> bytes:
        mem = bytearray(b"\xFF" * md.FULL)
        mem[0:0x1C14] = bytes(range(256)) * 28 + bytes(0x14)
        mem[0x2007:0x200D] = (program or self.text[:4] + "02").encode()
        mem[0x2025:0x202C] = md.FAMILIES[self.text[:4]][2].encode()
        mem[0x205C], mem[0x2066:0x2068] = 0x30, b"02"
        mem[0x2100:0x2200], mem[0x4000:0x4300], mem[0x20000:0x20100] = b"\x11" * 256, b"\x22" * 768, b"\x33" * 256
        mem[0x1C80:0x1C82] = crc(mem[:0x1C14], 0x4711).to_bytes(2, "little")
        code = b"\x11" * 256 + b"\x22" * 768 + b"\x33" * 256
        mem[0x2050:0x2052] = crc(code, 0x3032).to_bytes(2, "little")
        mem[md.CAL:md.CAL_END] = self.partial(*put)
        return bytes(mem)

    def full(self, *put, **more) -> bytes:
        return swap(self.memory(*put, **more))

    # -- definitions

    def xdf(self, base: int = 0, title: str = "") -> str:
        ids = {k: n for n, k in enumerate(self.axes, 1000)}

        def data(at, rows, cols, size, eq):
            return (f'<EMBEDDEDDATA mmedaddress="0x{at:X}" mmedelementsizebits="{8 * size}" mmedrowcount="{rows}" mmedcolcount="{cols}" '
                    f'mmedtypeflags="0x02"/><MATH equation="{eq}"><VAR id="X"/></MATH>')

        out = [f"<?xml version='1.0'?><!-- made by a test --><XDFFORMAT><XDFHEADER><deftitle>{title or 'Siemens MS41 ' + md.FAMILIES[self.text[:4]][2]}</deftitle>"
               f'<BASEOFFSET offset="{base}" subtract="0"/><CATEGORY index="0x0" name="Test"/></XDFHEADER>']
        for key, (at, n, size, eq, units) in self.axes.items():
            out.append(f'<XDFTABLE uniqueid="{ids[key]}"><title>{key}</title><XDFAXIS id="z"><units>{units}</units>{data(at, n, 1, size, eq)}</XDFAXIS></XDFTABLE>')
        for i in self.items:
            z = f"<units>{i['units']}</units>{data(i['at'], i['rows'], i['cols'], i['size'], i['eq'])}"
            if i["rows"] * i["cols"] == 1:
                out.append(f'<XDFCONSTANT><title>{i["name"]}</title><CATEGORYMEM index="0" category="1"/>{z}</XDFCONSTANT>')
                continue
            axes = "".join(f'<XDFAXIS id="{k}"><embedinfo type="3" linkobjid="{ids[i[k]]}"/></XDFAXIS>' for k in "xy" if i[k])
            out.append(f'<XDFTABLE><title>{i["name"]}</title><CATEGORYMEM index="0" category="1"/>{axes}<XDFAXIS id="z">{z}</XDFAXIS></XDFTABLE>')
        return "".join(out) + "</XDFFORMAT>"


def roms(*cars: Car, kind: str = md.OFFSETS, extra: str = "") -> str:
    """A RomRaider file: scales in a base <rom>, addresses in one <rom> per car."""
    base, blocks, seen = [], [], set()
    for car in cars:
        def place(at):
            return f"{at if kind == md.OFFSETS else at + 0x14000 if kind == md.FILE_ORDER else at + 0x10000:X}"

        def scale(eq, units):
            return f'<scaling units="{units}" expression="{eq.replace("X", "x")}" to_byte="x" format="0.00"/>'

        mine = []
        for i in car.items:
            axes = {k: car.axes[i[k]] for k in "xy" if i[k]}
            store = f'storagetype="uint{8 * i["size"]}" endian="little"'
            if i["title"] not in seen:
                seen.add(i["title"])
                if i.get("bits"):
                    base.append(f'<table type="BitwiseSwitch" name={quoteattr(i["title"])} category="Test" {store}>'
                                + "".join(f'<bit name="{t}" position="{n}"/>' for n, t in i["bits"]) + "</table>")
                else:
                    subs = "".join(f'<table type="{k.upper()} Axis" storagetype="uint{8 * a[2]}" endian="little">{scale(a[3], a[4])}</table>'
                                   for k, a in axes.items())
                    base.append(f'<table type="{"3D" if min(i["rows"], i["cols"]) > 1 else "2D"}" name={quoteattr(i["title"])} category="Test" {store} '
                                f'sizex="{i["cols"]}" sizey="{i["rows"]}">{scale(i["eq"], i["units"])}{subs}</table>')
            mine.append(f'<table name={quoteattr(i["title"])} storageaddress="{place(i["at"])}">'
                        + "".join(f'<table type="{k.upper()} Axis" storageaddress="{place(a[0])}"/>' for k, a in axes.items()) + "</table>")
        at = {md.OFFSETS: "C", md.FILE_ORDER: "6007", md.CPU_ORDER: "2007"}[kind]
        blocks.append(f'<rom base="MS41BASE"><romid><xmlid>{car.family} test</xmlid><internalidaddress>{at}</internalidaddress>'
                      f'<internalidstring>{car.text[:4]}</internalidstring></romid>{"".join(mine)}</rom>')
    return (f'<?xml version="1.0"?><!DOCTYPE roms [<!ENTITY deg "&#176;">]><roms>{extra}<rom><romid><xmlid>MS41BASE</xmlid></romid>{"".join(base)}</rom>'
            f'{"".join(blocks)}</roms>')


def demo(text: str = "096001", start: int = 0x60) -> Car:
    """The items the check rules look at, with values that hold together."""
    car = Car(text, start)
    car.axis("ldp_n", [20, 60, 120, 203])
    car.axis("ldp_maf", [round(v / 0.0211945) for v in (100, 300, 500, 700)], 2, LOAD, "mg/stroke")
    car.axis("ldp_tco", [10, 60, 120, 200], eq="X*0.75-48", units="°C")
    car.axis("ldp_vb", [80, 120, 160], eq="X*0.1", units="V")
    car.axis("ldp_v", [20, 100, 180, 250], eq="X*0.0195", units="V")
    car.axis("ldp_n2", [5, 30])
    base = [round((2.41 * load / 100 + 0.02 * r) / 0.005333) for r in range(4) for load in (100, 300, 500, 700)]
    two = dict(x="ldp_maf", y="ldp_n")
    car.add("ip_tib__n__maf", 4, 4, base, 2, MS, "ms", **two)
    car.add("ip_ti_ivvt__n__maf", 4, 4, [32768 + 30 * n for n in range(16)], 2, "(X-32768)*0.005333", "ms", **two)
    car.add("ip_ti_cst__n__tco", 2, 4, [4000, 3000, 2000, 1000, 3900, 2900, 1900, 900], 2, MS, "ms", x="ldp_tco", y="ldp_n2")
    car.add("ip_tipr_cst__tco", 4, 1, [4000, 3000, 2000, 1000], 2, MS, "ms", y="ldp_tco")
    car.add("ip_ti_add_dly__vb", 3, 1, [200, 100, 50], eq="X*0.01", units="ms", y="ldp_vb")
    car.add("ip_tco__v_tco", 4, 1, [240, 160, 90, 20], eq="X*0.75-48", units="°C", y="ldp_v")
    car.add("ip_tia__v_tia", 4, 1, [240, 160, 90, 20], eq="X*0.75-48", units="°C", y="ldp_v")
    iga = [130 - 6 * c + 2 * r for r in range(4) for c in range(4)]
    car.add("ip_igab__n__maf", 4, 4, iga, eq=LAMBDA_IGA, units="°CRK", **two)
    car.add("ip_igab_cat_var__n__maf", 4, 4, iga, eq=LAMBDA_IGA, units="°CRK", **two)
    car.add("ip_iga_ivvt__n__maf", 4, 4, [128 + n % 5 for n in range(16)], eq="(X-128)*0.375", units="°CRK", **two)
    car.add(md.MAF_CURVE, 16, 16, [0] * 10 + [n * 180 for n in range(1, 247)], 2, "X/64", "kg/h")
    car.add("c_maf_max_diag", 1, 1, 184, eq="X*5.447", units="mg/stroke")
    car.add("c_ti_min_iv", 1, 1, 66, 2, MS, "ms")
    if car.family == "ID12":
        car.axis("ldp_vs", [10, 40, 90, 110, 120], eq="X", units="km/h")
        for box in ("Manual", "Automatic"):
            for name, raws in (("Hard Limiter", [210, 210, 210, 210, 203]), ("Immediate", [213, 213, 213, 213, 206])):
                car.add(f"Engine Speed Limiter ({name}) vs Vehicle Speed - {box} (new)", 5, 1, raws, eq=RPM, units="rpm", y="ldp_vs")
    else:
        car.add("c_n_max", 1, 1, 203, eq=RPM, units="rpm")
        car.add("c_n_max_max", 1, 1, 206, eq=RPM, units="rpm")
    car.add("c_n_max_hys_max", 1, 1, 10, eq=RPM, units="rpm")
    car.add("c_n_max_hys", 1, 1, 1, eq=RPM, units="rpm")
    return car


def run_tool(main, *args) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


def image(data: bytes) -> md.Image:
    return md.image_from_bytes(data, "car.bin")


def defs(text: str, img=None, family: str = "") -> md.Defs:
    return md.defs_from_bytes(text.encode("utf-8"), "d.xml", img, family)


class ImageTest(unittest.TestCase):
    def test_three_kinds(self):
        car = demo()
        for data, kind, where in ((car.partial(), md.OFFSETS, 0x100), (car.full(), md.FILE_ORDER, 0x14100), (car.memory(), md.CPU_ORDER, 0x10100)):
            img = image(data)
            self.assertEqual((img.kind, img.family, img.variant, img.text), (kind, "ID60", "MS41.1", "096001"))
            self.assertEqual(img.cal, car.partial())
            self.assertEqual(img.place(0x10100), where)
            self.assertEqual(img.to_file(img.mem), data)
        self.assertEqual((img.program, img.part, img.mixed), ("096002", "1437806", False))
        self.assertTrue(image(car.full(program="091202")).mixed)

    def test_edit_keeps_the_order(self):
        data = demo().full()
        img = image(data)
        mem = bytearray(img.mem)
        mem[0x10100] ^= 1
        out = img.to_file(mem)
        self.assertEqual([i for i in range(len(data)) if data[i] != out[i]], [0x14100])

    def test_community(self):
        self.assertEqual(image(demo("091201").full((0x33BB, b"SS1v2"))).community, "SS1v2")

    def test_not_ms41(self):
        for data, hint in ((bytes(100), "another size"), (bytes(md.PARTIAL), "no calibration text")):
            img = image(data)
            self.assertIn(hint, img.hint)
            with self.assertRaises(md.ToolError):
                md.need_family(img)
        data = demo().full()
        turned = bytes(data[i ^ 1] for i in range(len(data)))
        self.assertIn("each pair of bytes is swapped", image(turned).hint)

    def test_read_file(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder, "a.bin")
            p.write_bytes(b"")
            Path(folder, "link").symlink_to(p)
            for path in (p, Path(folder, "link"), Path(folder), Path(folder, "none")):
                with self.assertRaises(md.ToolError):
                    md.open_image(path)


class ChecksumTest(unittest.TestCase):
    def test_all_match(self):
        self.assertEqual([c.ok for c in md.checksums(image(demo().partial()))], [True] * 3)
        for data in (demo().full(), demo().memory()):
            sums = md.checksums(image(data))
            self.assertEqual([(c.area, c.ok) for c in sums], [("calibration", True)] * 3 + [("boot", True), ("program", True)])

    def fixed(self, data: bytes, at: Sequence, program: bool = True, change: Sequence = ()):
        img = image(swap(bytes(b ^ (i in at) for i, b in enumerate(swap(data)))))
        mem = bytearray(img.mem)
        for i in change:
            mem[i] ^= 1
        return md.fix_checksums(mem, img, program), mem

    def test_edit_corrects_its_segment_only(self):
        out, mem = self.fixed(demo().full(), (), False, (0x10100,))
        self.assertEqual([was.ok for was, _, _ in out], [True, False, True, True, True])
        self.assertTrue(all(c.ok for c in md.checksums(image(swap(bytes(mem))))))

    def test_program_only_when_asked(self):
        self.assertIsNone(self.fixed(demo().full(), (0x4010,), False)[0][-1][1])
        out, mem = self.fixed(demo().full(), (0x4010, 0x10100))
        self.assertIsNotNone(out[-1][1])
        self.assertTrue(all(c.ok for c in md.checksums(image(swap(bytes(mem))))))

    def test_refused_when_the_rule_is_not_shown(self):
        out, _ = self.fixed(demo().full(), (0x10010, 0x10100, 0x12100, 0x4010))
        self.assertTrue(all(value is None for was, value, _ in out if was.area != "boot"))
        self.assertIn("none of the calibration sums", out[0][2])
        out, _ = self.fixed(demo().full(), (0x100, 0x4010))
        self.assertEqual([value for _, value, _ in out[3:]], [None, None])

    def test_damaged_start_of_the_last_segment(self):
        data = bytearray(demo().partial())
        data[0x2002] ^= 2                       # the chain still ends properly, one word further on
        img = image(bytes(data))
        self.assertEqual(([c.ok for c in md.checksums(img)], md.segments(img.mem)[1]), ([True, True, False], True))
        with self.assertRaisesRegex(md.ToolError, "every known image of 096001 has 3 with the last sum at"):
            md.fix_checksums(bytearray(img.mem), img, True)
        data[0x0C:0x12] = b"096099"
        self.assertIsNone(md.chain_fault(image(bytes(data))))

    def test_changed_chain_is_refused(self):
        img = image(demo().partial())
        mem = bytearray(img.mem)
        mem[0x10050] ^= 4
        with self.assertRaisesRegex(md.ToolError, "chain"):
            md.fix_checksums(mem, img)

    def test_program_areas_follow_the_list_in_the_file(self):
        mem = bytearray(b"\xFF" * md.FULL)
        mem[0x2100:0x2200] = bytes(256)
        self.assertEqual(md.program_areas(bytes(mem))[0], (0x2100, 0x2200))
        ends = (0x2300, 0x5000, 0x30000)
        mem[md.PROGRAM_ENDS_AT:md.PROGRAM_ENDS_AT + 12] = b"".join(e.to_bytes(4, "little") for e in ends)
        self.assertEqual([b for _, b in md.program_areas(bytes(mem))], [*ends])

    def test_chain_without_an_end(self):
        img = image(demo().partial((0x3002, b"\x02\0")))
        self.assertFalse(md.segments(img.mem)[1])


class FitTest(unittest.TestCase):
    def setUp(self):
        self.car, self.other = demo(), demo("091201", 0x80)

    def test_xdf_layouts(self):
        for data in (self.car.partial(), self.car.full(), self.car.memory()):
            for base in (0, 0x14000, 0x10000):
                d = defs(self.car.xdf(base), image(data))
                self.assertEqual((d.fit()[0], d.family, d.score[0]), (True, "ID60", d.score[1]))
                self.assertAlmostEqual(d.values(d.only("ip_tib__n__maf"), d.image.mem)[0], 2.41, 2)

    def test_romraider_layouts(self):
        for kind in (md.OFFSETS, md.FILE_ORDER, md.CPU_ORDER):
            d = defs(roms(self.car, self.other, kind=kind), image(self.other.full()))
            self.assertEqual((d.fit()[0], d.family), (True, "ID12"))
            self.assertEqual(d.only("ip_tib__n__maf").name, "Fuel Injection - Base")

    def test_wrong_family(self):
        ok, why = defs(self.other.xdf(), image(self.car.partial())).fit()
        self.assertIs(ok, False)
        self.assertIn("made for ID12, the calibration text says 096001 (ID60)", why)
        with self.assertRaisesRegex(md.DefsError, "holds ID12, not ID60"):
            defs(roms(self.other), image(self.car.partial()))

    def test_text_alone_is_no_proof(self):
        """A calibration that says ID60 but has its tables elsewhere."""
        self.assertIs(defs(self.car.xdf(), image(demo(start=0x90).partial())).fit()[0], False)

    def test_nothing_to_prove(self):
        car = Car()
        car.add("c_n_max", 1, 1, 203, eq=RPM)
        self.assertIsNone(defs(car.xdf(), image(car.partial())).fit()[0])

    def test_family_by_option(self):
        text = roms(self.car, self.other)
        with self.assertRaisesRegex(md.DefsError, "--family"):
            defs(text)
        self.assertEqual(defs(text, family="0912").family, "ID12")

    def test_community_uses_id12(self):
        self.assertEqual(defs(roms(self.car, self.other), image(self.other.full((0x33BB, b"SS1v2")))).family, "ID12")


class WrongEntryTest(unittest.TestCase):
    """The bytes put a wrong entry right, or it is refused by itself."""

    def bound(self, change) -> md.Defs:
        car = demo()
        data = car.partial()
        change(car)
        d = defs(car.xdf(), image(data))
        self.assertTrue(d.fit()[0])
        return d

    def test_table_address(self):
        d = self.bound(lambda car: car.item("ip_ti_add_dly__vb").update(at=car.spot["ip_ti_add_dly__vb"] - 6))
        item = d.only("ip_ti_add_dly__vb")
        self.assertEqual(d.raws(item, d.image.mem), [200, 100, 50])
        self.assertIn("address corrected", item.note)
        self.assertEqual(d.corrected, [item])

    def test_axis_address(self):
        def change(car):
            at, *rest = car.axes["ldp_vb"]
            car.axes["ldp_vb"] = (at - 2, *rest)

        d = self.bound(change)
        item = d.only("ip_ti_add_dly__vb")
        self.assertEqual(d.raws(d.axis_source(item, "y"), d.image.mem), [80, 120, 160])
        self.assertIn("address corrected", item.y.note)

    def test_exchanged_axes(self):
        d = self.bound(lambda car: car.item("ip_igab__n__maf").update(x="ldp_n", y="ldp_maf"))
        item = d.only("ip_igab__n__maf")
        self.assertIn("exchanged", item.x.note)
        self.assertEqual(d.axis(item, "x", d.image.mem).unit, "mg/stroke")

    def test_table_nowhere(self):
        d = self.bound(lambda car: car.item("ip_ti_add_dly__vb").update(at=0x2800))
        item = d.find("ip_ti_add_dly__vb")[0]
        self.assertIn("no pointers", item.fault)
        self.assertIsNone(d.only("ip_ti_add_dly__vb"))
        with self.assertRaises(md.ToolError):
            d.encode(item, 1)

    def test_vanos_scale(self):
        car = demo()
        car.item("ip_iga_ivvt__n__maf").update(eq="X/128", units="Multiplier")
        d = defs(roms(car), image(car.partial()))
        item = d.only("ip_iga_ivvt__n__maf")
        self.assertEqual((item.units, d.values(item, d.image.mem)[1]), ("°CRK", 0.375))
        self.assertIn("scale corrected", item.note)

    def test_moved_table_with_another_note_is_listed(self):
        car = demo()
        data = car.partial()
        car.item("ip_iga_ivvt__n__maf").update(eq="X/128", units="Multiplier", at=car.spot["ip_iga_ivvt__n__maf"] + 2)
        d = defs(roms(car), image(data))
        item = d.only("ip_iga_ivvt__n__maf")
        self.assertRegex(item.note, "^scale corrected.*address corrected")
        self.assertIn(item, d.corrected)

    def test_items_of_one_scale_share_the_table_of_values(self):
        d = defs(demo().xdf(), image(demo().partial()))
        for name in ("c_n_max", "c_n_max_max", "c_n_max_hys"):
            d.storage_range(d.only(name))
        self.assertEqual(len(d._encoders), 1)


class LookupTest(unittest.TestCase):
    def setUp(self):
        self.d = defs(demo().xdf(), image(demo().partial()))

    def test_names(self):
        d = self.d
        item = d.only("IP_TIB__n__maf")
        self.assertIs(d.only("Fuel Injection - Base"), item)
        at = item.address - md.CAL
        for place in (at, at + 0x14000, at + 0x10000):
            self.assertEqual(d.find(f"ip_tib__n__maf@0x{place:X}"), [item])
        self.assertIn("is at +0x", d.unknown("ip_tib__n__maf@0x1"))
        self.assertIn("similar: ip_tib__n__maf", d.unknown("ip_tib"))
        self.assertEqual(len(d.match("ip_iga*")), 3)
        self.assertEqual([i.name for i in d.find("ip_tib__n__maf.x")], ["ldp_maf"])
        self.assertEqual(len(d.axis_users(d.find("ldp_maf")[0])), 5)

    def test_siemens_names_in_a_romraider_file(self):
        for name in ("ldpm_maf_1_9", "id_pvs_fl__n", "c_tco_min_fl", "c_vs_min_fl"):
            car = demo()
            car.add(name, 1, 4, [41, 60, 78, 92])
            item = defs(roms(car), image(car.partial())).only(name)
            self.assertEqual((item.name, item.symbol), (md.ALIASES[name], name))

    def test_cautions(self):
        self.assertEqual(self.d.cautions(), [])
        ss1 = demo("091201")
        d = defs(ss1.xdf(), image(ss1.partial((0x33BB, b"SS1v2"))))
        self.assertIn("SS1v2 (MS41.3", " ".join(d.cautions()))
        ss1.items, ss1.axes = [ss1.item("c_n_max_hys")], {}
        self.assertIn("not proven", defs(ss1.xdf(), image(ss1.partial())).cautions()[0])

    def test_ambiguous(self):
        car = demo()
        car.add("c_n_max", 1, 1, 100, eq=RPM)
        d = defs(car.xdf(), image(car.partial()))
        self.assertIsNone(d.only("c_n_max"))
        self.assertIn("ambiguous, 2 items", d.ambiguous(d.find("c_n_max")))

    def test_encode(self):
        d, item = self.d, self.d.only("c_n_max")
        self.assertEqual([d.encode(item, v) for v in (6496, 6500, 0, 8160)], [203, 203, 0, 255])
        with self.assertRaisesRegex(md.ToolError, r"outside what the bytes can hold \(0 .. 8160\)"):
            d.encode(item, 8200)
        self.assertEqual(d.encode(d.only("ip_igab__n__maf"), -23.625), 0)

    def test_two_byte_values_low_byte_first(self):
        item = self.d.only("c_ti_min_iv")
        self.assertEqual(item.pack(66), b"\x42\0")
        self.assertEqual(self.d.raws(item, self.d.image.mem), [66])


class XmlTest(unittest.TestCase):
    def test_entities(self):
        car = Car()
        car.add("c_n_max", 1, 1, 203, eq=RPM, units="&deg;")
        self.assertEqual(defs(roms(car), family="ID60").only("c_n_max").units, "°")

    def test_refused(self):
        for text, part in (('<!DOCTYPE roms SYSTEM "file:///etc/passwd"><roms/>', "external file"),
                           ('<!DOCTYPE roms [<!ENTITY a "aaaaaaaaaa">]><roms>&a;</roms>', "one character"),
                           ('<!DOCTYPE roms [<!ENTITY a SYSTEM "x">]><roms>&a;</roms>', "one character"),
                           ("<ADXFORMAT/>", "log definition"), ("<logger/>", "logger definition"), ("<roms/>", "no <rom>"), ("PK..", "zip"),
                           ("hello", "not XML"), ("<roms>", "not well-formed"), ("<XDFFORMAT/>", "XDFHEADER")):
            with self.assertRaisesRegex(md.DefsError, part):
                defs(text)

    def test_xdf_without_items(self):
        head = "<XDFFORMAT><XDFHEADER><deftitle>ID60</deftitle></XDFHEADER>"
        with self.assertRaises(md.DefsError):
            defs(head + "</XDFFORMAT>")

    def test_axis_without_a_link_stays_unlinked(self):
        car = demo()
        text = re.sub(r' (uniqueid|linkobjid)="[0-9]+"', "", car.xdf())
        d = defs(text, image(car.partial()))
        self.assertTrue(all(a.own is None for i in d.items for _, a, _ in i.dims()))

    def test_bit_positions_outside_a_byte(self):
        car = demo()
        car.add("Byte 7 - Test (new)", 1, 1, 9, bits=((-1, "a"), (3, "b"), (8, "c")))
        self.assertEqual(defs(roms(car), image(car.partial())).only("Byte 7 - Test (new)").bits, ((3, "b"),))

    def test_cylinders_of_the_knock_tables(self):
        car = demo()
        for cylinder in (1, 2, 3, 4, 5, 6):
            car.add(f"Knock Detection Test - Cylinder {cylinder}", 4, 1, [1, 2, 3, 4], y="ldp_n")
        d = defs(roms(car), image(car.partial()))
        self.assertEqual(d.only("Knock Detection Test - Cylinder 1").doubt, "")
        self.assertIn("this is the table of cylinder 5, not 2", d.only("Knock Detection Test - Cylinder 2").doubt)

    def test_table_without_a_base(self):
        car = demo()
        text = roms(car).replace("</romid><table name", '</romid><table name="Flap - Position" storageaddress="100"/><table name', 1)
        item = defs(text, image(car.partial())).find("Flap - Position")[0]
        self.assertIn("base definition has no table", item.problem)

    def test_equations(self):
        for text, x, want in (("X*0.375-23.625", 63, 0), ("-(X-10)/2", 4, 3), ("2^3*X", 2, 16), ("(X-32768)*349.52/65535", 32768, 0)):
            eq = md.Equation(text)
            self.assertAlmostEqual(eq(dict.fromkeys(eq.names, float(x))), want)
        for text in ("__import__('os')", "X;1", "X.real", "(X"):
            with self.assertRaises(md.EquationError):
                eq = md.Equation(text)
                eq(dict.fromkeys(eq.names, 1.0))


class MathTest(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(md.grid([0, 10], [0, 10], [0, 10, 20, 30], 5, 5), 15)
        self.assertEqual(md.grid([0, 10], [0, 10], [0, 10, 20, 30], 99, -5), 10)

    def test_fmt_and_steady(self):
        self.assertEqual((md.fmt(1.50, 2), md.fmt(None)), ("1.5", md.fmt(None)))
        self.assertTrue(md.steady([1, 1, 2]) and md.steady([3, 2, 1]))
        self.assertFalse(md.steady([1, 3, 2]))


if __name__ == "__main__":
    unittest.main()
