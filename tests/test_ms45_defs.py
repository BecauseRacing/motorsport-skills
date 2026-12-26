"""Tests for ms45_defs.py on synthetic definitions and flash images built here."""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import escape, quoteattr

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms45/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms45_defs as md  # noqa: E402

BO, LO, BN = "4560BO00", "4570LO00", "4560BN00"
SUM_AT = {BO: 0x5820, LO: 0x57DC, BN: 0x57AC}
LOAD16, LOAD8 = "0.021195 * X", "5.447059 * X"


# --------------------------------------------------------------------------- builders


def crc_of_byte(b: int) -> int:
    """The CRC register after one byte, bit by bit."""
    crc = b << 24
    for _ in range(8):
        crc = (crc << 1 ^ 0x04C11DB7 if crc & 0x80000000 else crc << 1) & 0xFFFFFFFF
    return crc


CRC_TABLE = [crc_of_byte(b) for b in range(256)]


def slow_crc(data, crc) -> int:
    """CRC-32 byte by byte, written apart from the version under test, which uses zlib."""
    for b in data:
        crc = (crc << 8 & 0xFFFFFFFF) ^ CRC_TABLE[crc >> 24 ^ b]
    return crc


class Car:
    """A calibration and the definitions of its items in both formats. Values are given as stored integers."""

    def __init__(self, family=BO, start=0x7000):
        self.family, self.cal, self.at = family, bytearray(0x1D000), start
        self.items, self.axes, self.spot = [], {}, {}
        self.cal[0x10:0x21] = f"004{family}S0LA2B".encode()
        struct.pack_into(">IIII", self.cal, 0x104, 1, 0xFFE40200, 0xFFE5CFFF, 0xFFFFFFFF)
        struct.pack_into(">I", self.cal, 0x130, 2)
        struct.pack_into(">IIIIII", self.cal, 0x134, 0xFFF40000, 0, 0xFFF40200, 0, 0x170, 0x1CE00)
        self.cal[0x200:0x240] = bytes(range(1, 65))

    def put(self, raws, bits=16, at=None) -> int:
        size = bits // 8
        if at is None and size > 1:
            self.at += self.at % 2              # as in the real files
        where = self.at if at is None else at
        for i, v in enumerate(raws):
            self.cal[where + i * size:where + (i + 1) * size] = (v & (1 << bits) - 1).to_bytes(size, "big")
        if at is None:
            self.at += len(raws) * size
        return where

    def axis(self, name, raws, bits=8, eq="32.000000 * X", unit="rpm", counted=True, at=None) -> str:
        """An axis with its number of points before it. Tables name it."""
        if at is None:
            self.put([len(raws) if counted else 0xEE], bits)
            at = self.put(raws, bits)
        self.axes[name] = (at, len(raws), bits, eq, unit)
        return name

    def table(self, name, raws, x=None, y=None, bits=8, eq="X", unit="-", rows=None, signed=False, at=None, category=1, text="",
              given=None, title=None):
        """given: the address the definition states, when it is not the right one."""
        rows = rows or (self.axes[y][1] if y else 1)
        where = self.put(raws, bits, at)
        self.spot[name] = where
        self.items.append(dict(name=name, at=where if given is None else given, rows=rows, cols=len(raws) // rows, bits=bits, eq=eq, unit=unit,
                               x=x, y=y, signed=signed, category=category, text=text, title=title or name, kind="table"))

    def constant(self, name, raw, bits=16, eq="X", unit="-", **kw):
        self.table(name, [raw], bits=bits, eq=eq, unit=unit, **kw)
        self.items[-1]["kind"] = "constant"

    def flag(self, name, raw, mask, at=None):
        self.table(name, [raw], at=at)
        self.items[-1].update(kind="flag", mask=mask)

    def fill(self) -> "Car":
        """Something in place of the empty parts, which would look wiped."""
        for m in list(re.finditer(rb"\x00{64,}", self.cal[0x200:])):
            self.cal[0x200 + m.start():0x200 + m.end()] = bytes(i % 200 + 1 for i in range(len(m.group(0))))
        return self

    # -- files

    def image(self, full=False, put=(), sealed=True, program=None) -> bytes:
        cal = bytearray(self.cal)
        for at, raw in put:
            cal[at:at + len(raw)] = raw
        if sealed:
            total = 0x0123456789ABCDEF + sum(int.from_bytes(cal[i:i + 4], "big") for i in range(0x240, 0x7C8, 4))
            struct.pack_into(">Q", cal, SUM_AT[self.family], total % 2 ** 64)
            struct.pack_into(">I", cal, 0x100, slow_crc(cal[0x200:0x1D000], 0xFFFFFFFF))
        if not full:
            return bytes(cal)
        data = bytearray(b"\xFF" * 0x100000)
        data[0x40000:0x5D000] = cal
        data[0x6031C:0x60328] = f"004{program or self.family}S".encode()
        return bytes(data)

    def xdf(self, full=False, title=None, lsb=1, extra="", header="") -> bytes:
        base = 0x40000 if full else 0
        text = ""
        for i in self.items:
            data = (f'<EMBEDDEDDATA mmedtypeflags="0x{int(i["signed"]):02X}" mmedaddress="0x{i["at"]:X}" mmedelementsizebits="{i["bits"]}" '
                    f'mmedrowcount="{i["rows"]}" mmedcolcount="{i["cols"]}" mmedmajorstridebits="0" mmedminorstridebits="0" />')
            math = f'<MATH equation={quoteattr(i["eq"])}><VAR id="X" /></MATH>'
            head = (f'uniqueid="0x0"><title>{escape(i["title"])}</title><description>{escape(i["text"])}</description>'
                    f'<CATEGORYMEM index="0" category="{i["category"]}" />')
            if i["kind"] == "flag":
                text += f'<XDFFLAG {head}{data}<mask>0x{i["mask"]:X}</mask></XDFFLAG>'
            elif i["kind"] == "constant":
                text += f'<XDFCONSTANT {head}{data}<units>{escape(i["unit"])}</units>{math}</XDFCONSTANT>'
            else:
                axes = ""
                for key, count in (("x", i["cols"]), ("y", i["rows"])):
                    if i[key]:
                        at, n, bits, eq, unit = self.axes[i[key]]
                        axes += (f'<XDFAXIS id="{key}"><EMBEDDEDDATA mmedaddress="0x{at:X}" mmedelementsizebits="{bits}" mmedcolcount="{n}" />'
                                 f'<units>{escape(unit)}</units><indexcount>{n}</indexcount><MATH equation={quoteattr(eq)}><VAR id="X" />'
                                 f'</MATH></XDFAXIS>')
                    else:
                        axes += f'<XDFAXIS id="{key}"><units>-</units><indexcount>{count}</indexcount><LABEL index="0" value="" /></XDFAXIS>'
                text += f'<XDFTABLE {head}{axes}<XDFAXIS id="z">{data}<units>{escape(i["unit"])}</units>{math}</XDFAXIS></XDFTABLE>'
        name = f"Siemens MS45 {self.family[:3]}{self.family[4:6]}02S" if title is None else title
        cats = "".join(f'<CATEGORY index="0x{k}" name="{n}" />' for k, n in enumerate(("INJ: Fuel", "IGA: Timing", "LIM: Limits")))
        return (f'<!-- written by a test -->\n{header}<XDFFORMAT version="1.70"><XDFHEADER><deftitle>{escape(name)}</deftitle>'
                f'<BASEOFFSET offset="{base}" subtract="0" /><DEFAULTS datasizeinbits="8" lsbfirst="{lsb}" signed="0" />{cats}'
                f'</XDFHEADER>{text}{extra}</XDFFORMAT>').encode()

    def rom(self, full=False, move=None, extra="") -> str:
        """One <rom> of a RomRaider file. The names of the axes and descriptions come from the base rom. move: {name: address}."""
        base, out = 0x40000 if full else 0, ""
        for i in self.items:
            at = (move or {}).get(i["name"], i["at"] + base)
            unit = i["unit"].replace("mg/stk", "mg/stroke")
            scale = f'<scaling units={quoteattr(unit)} expression={quoteattr(i["eq"].replace("X", "x"))} />'
            kind = f'{"int" if i["signed"] else "uint"}{i["bits"]}'
            axes = ""
            for key in "xy":
                if i[key]:
                    a, n, bits, eq, u = self.axes[i[key]]
                    axes += (f'<table type="{key.upper()} Axis" storageaddress="0x{(move or {}).get(i[key], a + base):X}" storagetype="uint{bits}">'
                             f'<scaling units={quoteattr(u.replace("mg/stk", "mg/stroke"))} expression={quoteattr(eq.replace("X", "x"))} /></table>')
            out += (f'<table name={quoteattr(i["title"])} storageaddress="0x{at:X}" storagetype="{kind}" sizex="{i["cols"]}" sizey="{i["rows"]}">'
                    f'{scale}{axes}</table>')
        return (f'<rom base="BASE"><romid><xmlid>{self.family} {"full" if full else "part"}</xmlid><internalidstring>{self.family}S</internalidstring>'
                f'<filesize>{"1024kb" if full else "116kb"}</filesize><submodel>MS45</submodel></romid>{out}{extra}</rom>')


def roms(*cars, blocks=None, base_extra="") -> bytes:
    """A RomRaider file: a base rom with types, categories and descriptions, then one or more blocks."""
    seen = {}
    for c in cars:
        for i in c.items:
            kind = "3D" if i["rows"] > 1 and i["cols"] > 1 else "2D"
            seen.setdefault(i["title"], f'<table type="{kind}" name={quoteattr(i["title"])} category="Fuel">'
                                        f'<description>{escape(i["text"] or i["name"])}</description></table>')
    body = "".join(blocks if blocks is not None else [c.rom(full) for c in cars for full in (False, True)])
    return (f'<?xml version="1.0"?>\n<!DOCTYPE roms [ <!ENTITY deg "&#176;"> ]>\n<roms><rom><romid><xmlid>BASE</xmlid></romid>'
            f'{"".join(seen.values())}{base_extra}</rom>{body}</roms>').encode()


def demo(family=BO, start=0x7000) -> Car:
    """Real item names with plausible numbers; 13 axes, so that the axis test can speak."""
    c = Car(family, start)
    n, m = c.axis("n", [16, 32, 64, 96, 160, 200]), c.axis("maf", [2359, 4718, 9436, 18873], 16, LOAD16, "mg/stk")
    c.table("ip_iga_bas_ron_98__n__maf", [80 - 4 * i % 50 for i in range(24)], n, m, eq="0.375000 * X+ -35.625000", unit="°CRK", category=2)
    c.table("ip_lamb_fl__n", [980, 970, 960, 940, 930, 920], n, bits=16, eq="0.000977 * X", text="lambda at full load")
    c.table("ip_mff_cor_1", [32768 + 100 * i for i in range(24)], n, m, 16, "0.000031 * X")
    c.constant("c_n_lim_min", 7200, unit="rpm", category=3, text="speed limit of the monitoring")
    c.constant("c_fac_mff_ti_stnd_1", 53824, eq="0.000006 * X", unit="ms/(mg/stk)")
    c.constant("c_pq_sp_max", 62259, eq="0.000015 * X")
    c.constant("c_vs_fac", 2304738, 32, eq="0.000000 * X", unit="m")
    c.constant("c_tia_sub_tol", 144, 8, eq="0.750000 * X+ -48.000000", unit="°C")
    c.constant("c_iga_as", -8, 8, eq="0.375000 * X", unit="°CRK", signed=True)
    c.flag("lc_lsh_down_1", 0x05, 0x01)
    c.flag("lc_lsh_down_2", 0x05, 0x02, at=c.spot["lc_lsh_down_1"])
    # one byte per point; the definition gives the first of them the two-byte factor
    short, right = c.axis("maf8", [14, 23, 32, 50], 8, LOAD16, "mg/stk"), c.axis("maf8b", [10, 20, 30, 40], 8, LOAD8, "mg/stk")
    c.table("ip_ti_wup__n__maf", [72 + i for i in range(24)], n, short)
    c.table("ip_iga_ref_temp__n__maf", [i for i in range(24)], n, short)
    c.table("ip_thd_is_er__n__maf", [i for i in range(24)], n, right)
    for k in range(1, 9):
        c.table(f"ip_vol_im_{k}", [k, 2, 3], c.axis(f"t{k}", [k, k + 20, k + 40], 8, "0.750000 * X+ -48.000000", "°C"))
    # a fault record: 12 bytes of codes, 4 environment, class, filler
    codes = c.put([0x0669, 0x0668, 0, 0, 0, 0x2893])
    env, cls = c.put([0x41, 0x21, 0x24, 0x3C], 8), c.put([0x10], 8)
    c.put([0], 8)
    c.table("fmy_id_tecu.dtc[0]", [0x0669, 0x0668, 0, 0, 0, 0x2893], bits=16, at=codes, given=codes + 8)
    c.table("fmy_id_tecu.envd", [0x41, 0x21, 0x24, 0x3C], at=env)
    c.constant("fmy_id_tecu.c_err_clas", 0x10, 8, at=cls)
    return c


def bound(car: Car, full=False, definition=None, **how):
    img = md.image_from_bytes(car.image(full, **how), "car.bin")
    return img, md.defs_from_bytes(definition or car.xdf(), "test.xdf", img)


def run_tool(main, *args) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


# --------------------------------------------------------------------------- tests


class EquationTest(unittest.TestCase):
    def test_grammar(self):
        for text, x, want in (("0.750000 * X+ -48.000000", 100, 27), ("(x*0.75)-48", 100, 27), ("1/(x*0.5)", 4, 0.5), ("-X^2", 3, -9),
                              ("X / 32768", 32768, 1), ("2^-1*x", 4, 2)):
            e = md.Equation(text)
            self.assertAlmostEqual(e(dict.fromkeys(e.names, x)), want)

    def test_refused(self):
        for text in ("__import__('os')", "abs(X)", "X.real", "X;1", "X +", "(X", "9**9", "X" * 500, "(" * 90 + "X" + ")" * 90):
            with self.assertRaises(md.EquationError, msg=text):
                md.Equation(text)

    def test_no_value(self):
        with self.assertRaises(md.EquationError):
            md.Equation("1/X")({"X": 0})


class ImageTest(unittest.TestCase):
    def test_partial_and_full(self):
        for full in (False, True):
            img = md.image_from_bytes(Car().image(full), "a.bin")
            self.assertEqual((img.family, img.variant, img.full, img.start), (BO, "MS45.0", full, 0x40000 if full else 0))
        self.assertEqual(md.image_from_bytes(Car(LO).image(True, program="4570LO02"), "a").program_family, "4570LO02")

    def test_same_family(self):
        self.assertTrue(md.same_family("4570LO02", LO))
        self.assertFalse(md.same_family("4560BL00", "4560BL30"))
        self.assertFalse(md.same_family("", BO))

    def test_family_names(self):
        for text, want in (("Siemens MS45.0 456BO02S Partial", "4560BO02"), ("0044560BN00S0FA0N", BN), ("4570LN00", "4570LN00"), ("MS43", "")):
            self.assertEqual(md.family_of(text), want)

    def test_other_files(self):
        for data, part in ((bytes(100), "100 bytes"), (bytes(md.MPC), "--mpc"), (md.swapped(Car().image()), "swapped"), (bytes(md.PARTIAL), "no MS45")):
            with self.assertRaisesRegex(md.ToolError, part):
                md.need_family(md.image_from_bytes(data, "x.bin"))

    def test_files_that_are_not_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.bin"
            p.write_bytes(b"")
            os.symlink(p, Path(d) / "link.bin")
            for path, part in ((p, "empty"), (Path(d) / "link.bin", "symbolic"), (Path(d), "regular"), (Path(d) / "none", "cannot read")):
                with self.assertRaisesRegex(md.ToolError, part):
                    md.open_image(path)


class ChecksumTest(unittest.TestCase):
    def test_right_and_changed(self):
        for family in (BO, LO, BN):
            img = md.image_from_bytes(Car(family).image(True), "a")
            total, crc = md.checksums(img)
            self.assertEqual((total.ok, total.at, crc.ok, crc.at), (True, 0x40000 + SUM_AT[family], True, 0x40100))
            data = bytearray(img.data)
            data[0x40300] ^= 1
            self.assertEqual([c.ok for c in md.checksums(img, bytes(data))], [False, False])
            data[0x40300] ^= 1
            data[0x47000] ^= 1
            self.assertEqual([c.ok for c in md.checksums(img, bytes(data))], [True, False])

    def test_fix(self):
        img = md.image_from_bytes(Car().image(), "a")
        data = bytearray(img.data)
        data[0x300] ^= 0x55
        self.assertEqual([why for _, _, why in md.fix_checksums(data, img)], ["", ""])
        self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(bytes(data), "b"))))

    def test_wrong_in_the_input(self):
        for family in SUM_AT:
            right = Car(family).image(put=[(0x300, b"\x77")])
            data = bytearray(right)
            data[SUM_AT[family] + 7] ^= 0x55
            data[0x103] ^= 1
            img = md.image_from_bytes(bytes(data), "a")
            self.assertEqual([(c.ok, c.sure) for c in md.checksums(img)], [(False, True)] * 2)
            self.assertEqual([why for _, _, why in md.fix_checksums(data, img)], ["", ""])
            self.assertEqual(bytes(data), right)

    def test_known_places(self):
        self.assertEqual(md.SUM_AT, {"4560BO00": 0x5820, "4570LO00": 0x57DC, "4560BN00": 0x57AC, "4570LN00": 0x5740, "4570LM00": 0x5714,
                                     "4560BL00": 0x587C, "4560BL30": 0x589C})

    def test_bytes_that_are_no_sum_and_another_descriptor(self):
        data = bytearray(Car().image())
        data[0x5820:0x5828] = bytes(8)
        data[0x113] = 0xFE
        img, before = md.image_from_bytes(bytes(data), "a"), bytes(data)
        self.assertEqual([value for _, value, _ in md.fix_checksums(data, img)], [None, None])
        self.assertEqual(bytes(data), before)
        self.assertIn("012345", md.checksums(img)[0].why)
        self.assertIn("descriptor", md.checksums(img)[1].why)

    def test_sum_of_a_family_without_a_known_place(self):
        car = Car(BO)
        data = bytearray(car.image())
        data[0x10:0x21] = b"0044570LG23S0LA2B"
        img = md.image_from_bytes(bytes(data), "a")
        self.assertEqual((md.checksums(img)[0].at, md.checksums(img)[0].sure), (0x5820, False))     # found by its value
        data[0x5827] ^= 1
        img = md.image_from_bytes(bytes(data), "a")
        c = md.checksums(img)[0]
        self.assertEqual((c.at, c.ok), (-1, None))
        self.assertIn("not known", c.why)
        # a definition that names both halves gives the place
        car.table("val_mo3_cal_cks_high", [0], bits=32, at=0x5820)
        car.table("val_mo3_cal_cks_low", [0], bits=32, at=0x5824)
        for k in range(12):
            car.table(f"ip_vol_im_{k}", [1, 2], car.axis(f"t{k}", [1, 2]))
        for k in range(12):
            data[car.axes[f"t{k}"][0] - 1] = 2
        img = md.image_from_bytes(bytes(data), "a")
        md.defs_from_bytes(car.xdf(title="457LG23"), "x", img)
        self.assertEqual((md.checksums(img)[0].at, md.checksums(img)[0].sure, md.checksums(img)[0].ok), (0x5820, True, False))

    def test_program_crc_needs_the_mpc_file(self):
        data = bytearray(Car().image(True))
        mpc = bytes(i % 251 for i in range(md.MPC))
        struct.pack_into(">5I", data, 0x60004, 0x1111, 0x100, 0xFFF60020, 0x1FF, 0xFFF601FF)
        crc = slow_crc(bytes(data[0x60020:0x60200]), slow_crc(mpc[0x100:0x200], 0x1111))
        struct.pack_into(">I", data, 0x60000, crc)
        img = md.image_from_bytes(bytes(data), "a")
        self.assertIsNone(md.program_crc(img).ok)
        self.assertTrue(md.program_crc(img, mpc).ok)
        self.assertFalse(md.program_crc(img, bytes(md.MPC)).ok)

    def test_signature(self):
        """With exponent 1 the stored number is the digest itself, so the check can be tested without a key."""
        data = bytearray(Car().image())
        digest = hashlib.md5(bytes(data[:0x170]) + bytes(data[0x200:])).digest() + bytes(48)
        for i in range(16):
            data[0x174 + 4 * i:0x178 + 4 * i] = digest[4 * i:4 * i + 4][::-1]
        img = md.image_from_bytes(bytes(data), "a")
        with mock.patch.object(md, "PUBLIC_E", 1):
            self.assertTrue(md.signature(img).valid)
            data[0x9000] ^= 1
            self.assertFalse(md.signature(img, bytes(data)).valid)
        self.assertFalse(md.signature(img).valid)


class DefinitionTest(unittest.TestCase):
    def test_every_mix_of_full_and_partial(self):
        car = demo()
        for made in (car.xdf(False), car.xdf(True), roms(car), roms(car, blocks=[car.rom(False)]), roms(car, blocks=[car.rom(True)])):
            for full in (False, True):
                img, d = bound(car, full, made)
                self.assertTrue(d.fit()[0], d.fit())
                item = d.find("ip_lamb_fl__n")[0]
                self.assertEqual(item.address, car.spot["ip_lamb_fl__n"] + img.start)
                self.assertAlmostEqual(d.values(item, img.data)[0], 980 * 0.000977)

    def test_byte_order_comes_from_the_image(self):
        car = demo()
        for lsb in (0, 1):
            img, d = bound(car, definition=car.xdf(lsb=lsb))
            self.assertEqual(d.raws(d.find("c_n_lim_min")[0], img.data), [7200])

    def test_other_family_is_refused(self):
        bo, lo = demo(BO), demo(LO, 0x9000)
        img = md.image_from_bytes(bo.image(), "a")
        ok, why = md.defs_from_bytes(lo.xdf(), "x", img).fit()
        self.assertFalse(ok)
        self.assertIn("4570LO02", why)
        ok, why = md.defs_from_bytes(lo.xdf(title="Siemens MS45 456BO02S"), "x", img).fit()      # a wrong title does not help
        self.assertFalse(ok)
        self.assertIn("although the name says", why)
        self.assertIsNone(md.defs_from_bytes(bo.xdf(title="my car"), "x", img).fit()[0])
        with self.assertRaisesRegex(md.DefsError, "holds 4570LO00, not 4560BO00"):
            md.defs_from_bytes(roms(lo), "x", img)

    def test_romraider_picks_the_family(self):
        bo, lo = demo(BO), demo(LO, 0x9000)
        raw = roms(bo, lo)
        for car in (bo, lo):
            _, d = bound(car, True, raw)
            self.assertEqual((d.family, d.kind), (car.family, "RomRaider"))
        self.assertEqual(md.defs_from_bytes(raw, "x", family="4570LO00").family, LO)
        with self.assertRaisesRegex(md.DefsError, "--family"):
            md.defs_from_bytes(raw, "x")

    def test_romraider_switches_symbols_and_entities(self):
        car = Car()
        at = car.put([0x05, 0x02], 8)
        switch = (f'<table type="Switch" name="Exhaust configuration" storageaddress="0x{at + 1:X}" sizey="1"><description>c_conf_cat</description>'
                  f'<state name="one" data="01" /><state name="two&deg;" data="02" /></table>'
                  f'<table type="BitwiseSwitch" name="Catalyst" storageaddress="0x{at:X}"><description>c_obd_state_1</description>'
                  f'<bit name="b" position="2" /></table>')
        img, d = bound(car, definition=roms(car, blocks=[car.rom(extra=switch)]))
        s, b = d.find("c_conf_cat")[0], d.find("Catalyst")[0]
        self.assertEqual((s.state(img.data), s.kind), ("two°", "constant"))
        self.assertEqual((b.kind, b.mask, b.symbol, d.values(b, img.data)), ("flag", 4, "c_obd_state_1.2", [1.0]))

    def test_romraider_blocks_that_disagree(self):
        car = demo()
        lamb = car.spot["ip_lamb_fl__n"]
        # a partial address in the full block is moved; another place is a fault; an axis is decided by its length field
        full = car.rom(True, move={"ip_lamb_fl__n": lamb, "c_n_lim_min": 0x49999, "t1": car.axes["t1"][0] + 0x40002})
        img, d = bound(car, True, roms(car, blocks=[car.rom(False), full]))
        self.assertEqual((d.find("ip_lamb_fl__n")[0].address, d.find("ip_lamb_fl__n")[0].fault), (lamb + 0x40000, ""))
        self.assertIn("different places", d.find("c_n_lim_min")[0].fault)
        axis = d.find("ip_vol_im_1.x")[0]
        self.assertEqual((axis.address, axis.fault), (car.axes["t1"][0] + 0x40000, ""))
        self.assertIn("other block", axis.note)

    def test_two_views_of_one_table(self):
        car = Car()
        curve = [i * 256 for i in range(256)]
        car.table("id_maf_tab", curve, rows=16, bits=16, eq="X/64", unit="kg/hr", title="MAF Sensor Scaling")
        car.table("id_maf_tab", curve, rows=16, bits=16, eq="X/32", unit="kg/hr", title="MAF Sensor Scaling (2048 kg/hr)",
                  at=car.spot["id_maf_tab"])
        full = car.rom(True)
        car.items.reverse()                     # the partial entries list the 2048 view first
        both = roms(car, blocks=[car.rom(False), full])
        for on_full in (False, True):           # the symbol means the same scale in every block
            img, d = bound(car, on_full, both)
            self.assertEqual([i.name for i in d.find("id_maf_tab")], ["MAF Sensor Scaling"])
            self.assertEqual(d.values(d.find("id_maf_tab")[0], img.data)[100], 400)
            other = d.find("MAF Sensor Scaling (2048 kg/hr)")[0]
            self.assertEqual((other.symbol, d.values(other, img.data)[100]), ("", 800))
            self.assertIn("patched to 2048 kg/h", other.note)
        car.items.pop()                         # the 2048 view alone does not get the symbol either
        self.assertEqual([i["title"] for i in car.items], ["MAF Sensor Scaling (2048 kg/hr)"])
        _, d = bound(car, definition=roms(car))
        self.assertEqual((d.find("id_maf_tab"), len(d.find("MAF Sensor Scaling (2048 kg/hr)"))), ([], 1))

    def test_untrusted_files(self):
        car = Car()
        car.constant("c_n_lim_min", 1)
        bomb = '<!DOCTYPE x [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;">]>'
        for raw, part in ((car.xdf(header=bomb), "one character"), (car.xdf(header='<!DOCTYPE x SYSTEM "file:///etc/passwd">'), "external"),
                          (car.xdf(header='<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]>'), "one character"),
                          (b"<XDFFORMAT>", "well-formed"), (b"PK\x03\x04", "zip"), (b"\x00\x01", "not XML"), (b"<ADXFORMAT/>", "log definition"),
                          (b"<XDFFORMAT><XDFHEADER/></XDFFORMAT>", "no tables"), (b"<html/>", "not a TunerPro")):
            with self.assertRaisesRegex(md.DefsError, part, msg=raw[:60]):
                md.defs_from_bytes(raw, "x.xdf")

    def test_items_that_cannot_be_read(self):
        car = Car()
        car.constant("c_n_lim_min", 1)
        car.constant("c_ti_min", 1, eq="system(X)")
        car.constant("c_vs_max", 1, eq="X*Q*Z")
        car.constant("c_t_far", 1, at=0x100, given=0x1FFFFF)
        img, d = bound(car)
        self.assertIn("not supported", d.find("c_ti_min")[0].problem)
        self.assertIn("unknown variables", d.find("c_vs_max")[0].problem)
        with self.assertRaisesRegex(md.DefsError, "outside the file"):
            d.raws(d.find("c_t_far")[0], img.data)


class FaultTest(unittest.TestCase):
    """Faults of the published definitions that are corrected or marked."""

    def setUp(self):
        self.car = demo()
        self.img, self.d = bound(self.car)

    def test_one_byte_load_axis(self):
        axis = self.d.find("ip_ti_wup__n__maf.y")[0]
        self.assertAlmostEqual(self.d.values(axis, self.img.data)[3], 50 * 5.447059, 3)
        self.assertIn("257 times too small", axis.note)
        self.assertEqual({i.name for i in self.d.axis_users(axis)}, {"ip_ti_wup__n__maf", "ip_iga_ref_temp__n__maf"})
        self.assertEqual(self.d.encode(axis, 600), 110)
        for name in ("ip_thd_is_er__n__maf.y", "ip_iga_bas_ron_98__n__maf.y"):
            self.assertEqual(self.d.find(name)[0].note, "")

    def test_one_byte_axis_in_a_small_definition(self):
        car = Car()
        car.table("ip_ti_wup__n__maf", [1, 2], car.axis("a", [14, 23], 8, LOAD16, "mg/stk"))
        for definition in (car.xdf(), roms(car)):
            img, d = bound(car, definition=definition)
            axis = d.find("ip_ti_wup__n__maf.x")[0]
            self.assertAlmostEqual(d.values(axis, img.data)[1], 23 * 5.447059, 3)
            self.assertIn("257 times too small", axis.note)

    def test_one_byte_item_that_nothing_decides(self):
        car = Car()
        car.constant("c_a", 200, 8, eq="0.000050 * X", unit="V")
        car.constant("c_b", 200, 16, eq="0.000050 * X", unit="V")
        _, d = bound(car)
        self.assertEqual([bool(d.find(n)[0].doubt) for n in ("c_a", "c_b")], [True, False])
        self.assertIn("Nothing in this definition decides it", d.find("c_a")[0].doubt)

    def test_voltage_axis_with_two_scales(self):
        car = Car()
        v = car.axis("v", [214, 286, 357], 16, "0.028 * X", "V")
        car.table("ip_td__vb", [5, 4, 3], v)
        car.axes["w"] = (*car.axes[v][:3], "0.101961 * X", "V")
        car.table("ip_td_mpl", [6, 5, 4], "w")
        img, d = bound(car)
        for name in ("ip_td__vb", "ip_td_mpl"):
            self.assertAlmostEqual(d.axis(d.find(name)[0], "x", img.data).values[2], 9.996)
        self.assertEqual((d.find("ip_td__vb")[0].x.note, len(d.axis_users(d.find("ip_td__vb.x")[0]))), ("", 2))
        self.assertIn("3.6 times too much", d.find("ip_td_mpl")[0].x.note)

    def test_wrong_places_in_romraider(self):
        """An axis of another table has a length field too, so only the list helps."""
        for family, first, cam, cells, wrong_cells in ((LO, 0x7EE8, 0x8A0C, None, None), (BN, 0x7BE0, 0x8696, 0x6BE4, 0x6BE5)):
            car = Car(family, 0x9000)
            speeds = [500 + 400 * i for i in range(16)]
            for name, at, raws in (("bank1", first, speeds), ("cams", cam, [v + 100 for v in speeds])):
                car.put([16], 16, at - 2)
                car.axis(name, raws, 16, "X", at=car.put(raws, 16, at))
            car.table("ip_mff_cor_1", list(range(16)), "bank1", title="Bank 1")
            car.table("ip_cam_sp_1_in_fl__n_ivvt", list(range(16)), "cams", title="Full load")
            car.table("ip_cam_sp_1_in_pl__n__maf_ivvt", list(range(32)), car.axis("m", [1, 2]), "bank1", title="Part load")
            if cells:
                car.table("ip_mff_cst", [900, 800, 700], bits=16, at=cells, given=wrong_cells, title="Cranking")
            for full in (False, True):
                img, d = bound(car, full, roms(car))
                part, load = d.find("ip_cam_sp_1_in_pl__n__maf_ivvt")[0], d.find("Full load")[0]
                self.assertEqual(part.y.own.address - img.start, cam)
                self.assertIs(part.y.own, load.x.own)
                self.assertEqual(d.axis_users(d.find("ip_mff_cor_1.x")[0]), d.find("ip_mff_cor_1"))
                self.assertIn(f"the definition says +0x{first:X}, there stands the axis of bank 1", part.y.note)
                self.assertEqual("[assumed" in part.y.note, family == BN)
                self.assertEqual(load.x.note, "")
                self.assertEqual((part.y.moved, load.x.moved, part.moved), (cam - first, 0, 0))
                if cells:
                    self.assertEqual(d.find("ip_mff_cst")[0].moved, cells - wrong_cells)
                    item = d.find("ip_mff_cst")[0]
                    self.assertEqual((d.raws(item, img.data), item.fault), ([900, 800, 700], ""))
                    self.assertIn("+0x6BE5", item.note)

    def test_list_of_wrong_places(self):
        for family, rows in md.MISPLACED.items():
            for name, key, said, right, what in rows:
                self.assertTrue(name and what and key in ("", "x", "y") and said != right and max(said, right) < md.PARTIAL, (family, name))

    def test_wrong_cells_in_older_romraider_files(self):
        for family, name, title, right, given, raws, bits in (
                (LO, "ip_lamb_bas_2", "Lambda 2", 0xE9D0, 0xE9D2, [900, 910, 920], 16), (LO, "c_vs_max", "Limiter", 0x1944, 0x9D0, [250], 8),
                (LO, "", "MAF Sensor Scaling", 0xB7E8, 0x8858, [1, 2, 3], 16),
                (BN, "c_ti_as_cyl", "Cylinders", 0x1834, 0x1833, [128, 129, 130], 8),
                (BN, "c_obd_state_1.4", "Misfire monitoring status", 0x16DD, 0x16DB, [7], 8),
                (BN, "c_obd_state_2.0", "Catalyst monitoring", 0x16DE, 0x16DC, [0x61], 8)):
            car = Car(family, 0x10000)
            car.table(name, raws, bits=bits, at=right, given=given, title=title)
            symbol, _, bit = name.partition(".")
            definition = roms(car)
            if bit:                             # one bit of a byte, as RomRaider writes it
                definition = definition.replace(b'type="2D"', b'type="BitwiseSwitch"').replace(
                    f"<description>{name}</description>".encode(),
                    f'<bit position="{bit}" name="Enabled"/><description>{symbol} bit {bit}</description>'.encode())
            for full in (False, True):
                img, d = bound(car, full, definition)
                item = d.find(title)[0]
                self.assertEqual((item.address - img.start, item.moved, d.raws(item, img.data)), (right, right - given, raws), title)
                self.assertIn(f"the definition says +0x{given:X}", item.note)

    def test_corrected_axis_that_was_overwritten(self):
        car = Car(LO, 0x9000)
        car.table("ip_mff_cor_2", [1, 2, 3], car.axis("x", [1, 2, 3], 16, "X", at=0x7EE8))
        _, d = bound(car, definition=roms(car))
        self.assertIn("the corrected address, so the bytes were overwritten", d.find("ip_mff_cor_2.x")[0].fault)

    def test_odd_address_and_overlap(self):
        car = Car()
        car.table("ip_tq_lim_at", [1, 2, 3, 4], bits=16)
        at = car.spot["ip_tq_lim_at"]
        car.table("ip_n_max_a", [1, 2], bits=16, at=at + 6)
        car.table("ip_n_max_b", [1, 2], bits=16, at=at + 40, given=at + 41)
        img, d = bound(car, definition=roms(car))
        odd = d.find("ip_n_max_b")[0]
        self.assertIn("odd address", odd.fault)
        with self.assertRaisesRegex(md.ToolError, "odd address"):
            d.encode(odd, 1)
        self.assertIn("2 of its bytes also belong to ip_n_max_a", d.find("ip_tq_lim_at")[0].doubt)
        self.assertIn("ip_tq_lim_at", d.find("ip_n_max_a")[0].doubt)

    def test_a_second_doubt_keeps_the_first(self):
        for name, unit, eq, bits, own in (("c_mff_ad_add_max", "mg/stk", "0.021195 * X", 16, ""), ("c_mff_ad_add_max", "ms", "0.021195 * X", 16, "not ms"),
                                          ("c_ti_min", "ms", "0.004 * X", 16, "c_ti_min at"), ("c_toil_min_ect", "°C", "1.000000 * X+ -40.000000", 8, "right"),
                                          ("c_other", "mg/stk", "0.021195 * X", 16, "")):
            car = demo(LO)
            car.constant(name, 100, bits, eq=eq, unit=unit)
            car.table("ip_n_max_a", [1, 2, 3], bits=16, at=car.spot[name] - 4)
            doubt = bound(car)[1].find(name)[0].doubt
            self.assertIn("of its bytes also belong to ip_n_max_a", doubt, name)
            self.assertIn(own, doubt)

    def test_items_the_definitions_disagree_about(self):
        car = demo(LO)
        car.constant("c_ti_min", 231, unit="ms", eq="0.004 * X")
        car.constant("c_toil_min_ect", 138, 8, unit="°C", eq="1.000000 * X+ -40.000000")
        _, xdf = bound(car)
        car.items[-1]["eq"] = "(X*0.75)-48"
        car.constant("c_mff_ad_add_min", 65000, unit="ms", eq="(X-65535)*.021194")
        _, rom = bound(car, definition=roms(car))
        self.assertIn(f"c_ti_min at +0x{car.spot['c_ti_min']:X}", xdf.find("c_ti_min")[0].doubt)
        self.assertIn("probably right", xdf.find("c_toil_min_ect")[0].doubt)
        self.assertIn("is doubted", rom.find("c_toil_min_ect")[0].doubt)
        self.assertIn("not ms", rom.find("c_mff_ad_add_min")[0].doubt)
        self.assertEqual(xdf.find("c_n_lim_min")[0].doubt, "")

    def test_rounded_factors_as_romraider_writes_them(self):
        car = Car()
        car.table("ip_fac_tq_req_driv", [0, 32768], car.axis("t", [0, 32768], 16, "X*0.0031", "%"), bits=16, eq="X*.000031", unit="%/100 of max Nm")
        img, d = bound(car, definition=roms(car))
        item = d.find("ip_fac_tq_req_driv")[0]
        self.assertEqual((d.values(item, img.data), d.values(item.x.own, img.data)), ([0, 1], [0, 100]))
        self.assertEqual(item.rounded, 0)
        self.assertIn("RomRaider shows 1.6 % more", item.note)
        self.assertIn("1.6 % more", item.x.own.note)

    def test_fault_record(self):
        item = self.d.find("fmy_id_tecu.dtc[0]")[0]
        self.assertEqual(self.d.raws(item, self.img.data), [0x0669, 0x0668, 0, 0, 0, 0x2893])
        self.assertIn("8 bytes too late", item.fault)
        with self.assertRaisesRegex(md.ToolError, "not edited"):
            self.d.encode(item, 0)
        self.assertEqual(self.d.overlaps(item), [])

    def test_rounded_factors(self):
        value = {n: self.d.values(self.d.find(n)[0], self.img.data)[0] for n in ("c_pq_sp_max", "ip_mff_cor_1")}
        self.assertAlmostEqual(value["c_pq_sp_max"], 0.95, 4)
        self.assertEqual(value["ip_mff_cor_1"], 1)
        self.assertIn("1.7 % less", self.d.find("c_pq_sp_max")[0].note)
        injector, lost, fine = (self.d.find(n)[0] for n in ("c_fac_mff_ti_stnd_1", "c_vs_fac", "ip_lamb_fl__n"))
        self.assertAlmostEqual(injector.rounded, 1 / 12)
        self.assertEqual((lost.rounded, fine.rounded), (1, 0))
        with self.assertRaisesRegex(md.ToolError, "ratio"):
            self.d.encode(lost, 5)

    def test_axis_without_its_length_field(self):
        self.car.table("ip_tq_lim_at", [1, 2, 3], self.car.axis("bad", [9, 8, 9], counted=False))
        img, d = bound(self.car)
        self.assertTrue(d.fit()[0])
        axis, item = d.find("ip_tq_lim_at.x")[0], d.find("ip_tq_lim_at")[0]
        self.assertIn("no length field", axis.fault)
        self.assertIsNone(d.axis_source(item.x))
        self.assertEqual(d.axis(item, "x", img.data).values, [None] * 3)

    def test_generator_map_holds_both_counts_before_its_y_axis(self):
        car = Car()
        car.at = 0x7000
        car.put([2, 3], 8)
        y = car.axis("y", [10, 20], 8, at=car.put([10, 20], 8))
        x = car.axis("x", [5, 6, 7], 16, "X", at=car.put([5, 6, 7], 16))
        car.table("KFIGENKA0", [1, 2, 3, 4, 5, 6], x, y)
        _, d = bound(car)
        self.assertEqual((d.length_score, [a.fault for a in d.axes]), ((2, 2), ["", ""]))


class ItemTest(unittest.TestCase):
    def setUp(self):
        self.car = demo()
        self.img, self.d = bound(self.car)

    def test_names(self):
        d = self.d
        at = self.car.spot["c_n_lim_min"]
        self.assertEqual(d.find("C_N_LIM_MIN"), d.find(f"c_n_lim_min@0x{at:X}"))
        self.assertEqual(d.find("c_n_lim_min@0x10"), [])
        self.assertIn("not at 0x10", d.unknown("c_n_lim_min@0x10"))
        self.assertIn("similar: c_n_lim_min", d.unknown("n_lim"))
        self.assertIn("no address", d.unknown("fmy_id_tecu.envd.x"))
        self.assertEqual(len(d.match("ip_vol_im_*")), 8)

    def test_encode(self):
        d = self.d
        iga = d.find("ip_iga_bas_ron_98__n__maf")[0]
        self.assertEqual(d.encode(iga, 10.1), 122)
        for value in (100, -36):
            with self.assertRaisesRegex(md.ToolError, "outside what the bytes can hold"):
                d.encode(iga, value)
        signed = d.find("c_iga_as")[0]
        self.assertEqual((d.values(signed, self.img.data), d.encode(signed, -6)), ([-3.0], -16))

    def test_reciprocal(self):
        car = Car()
        car.constant("c_mff_fac", 35265, eq="1/(X*0.00000193)", unit="AFR")
        img, d = bound(car)
        item = d.find("c_mff_fac")[0]
        self.assertAlmostEqual(d.values(item, img.data)[0], 14.692, 2)
        self.assertEqual(d.encode(item, d.values(item, img.data)[0]), 35265)

    def test_flags_of_one_byte(self):
        a, b = (self.d.find(f"lc_lsh_down_{k}")[0] for k in "12")
        self.assertEqual([self.d.values(i, self.img.data) for i in (a, b)], [[1.0], [0.0]])
        self.assertEqual(self.d.overlaps(a), [])


if __name__ == "__main__":
    unittest.main()
