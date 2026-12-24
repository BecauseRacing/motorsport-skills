"""Tests for ms43_defs.py on synthetic definitions and flash images built here."""

from __future__ import annotations

import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms43/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms43_defs as md  # noqa: E402

CAL_SUM_RANGES = ((0x712C6, 0x71316), (0x7EB94, 0x7EE16))
PROG_SUM_RANGES = ((0x50000, 0x50100), (0x6E876, 0x6E878))
CAL_CRC_RANGES = ((0x70000, 0x73FDF), (0x74000, 0x7FFFF))      # end inclusive, as stored
PROG_CRC_RANGES = ((0x50000, 0x500FF),)


# --------------------------------------------------------------------------- builders


def axis(link=None, count=1, unit="", labels=(), key="x") -> str:
    """An x or y axis: a link to an item by uniqueid, or labels."""
    info = f'<embedinfo type="3" linkobjid="0x{link:X}" />' if link is not None else ""
    text = "".join(f'<LABEL index="{i}" value={quoteattr(str(v))} />' for i, v in enumerate(labels))
    return (f'<XDFAXIS id="{key}"><EMBEDDEDDATA mmedelementsizebits="8" /><units>{escape(unit)}</units>'
            f'<indexcount>{count}</indexcount>{info}{text}<MATH equation="X"><VAR id="X" /></MATH></XDFAXIS>')


def entry(title, address, rows=1, cols=1, *, bits=8, flags=2, eq="X", unit="", low=None, high=None, x=None, y=None,
          category=1, uid=0, text="", links=(), constant=False, mask=None, major=0) -> str:
    """One XDF item. x and y are (uniqueid, unit) of a linked axis or a tuple of labels."""
    where = "" if address is None else f' mmedaddress="0x{address:X}"'
    data = (f'<EMBEDDEDDATA mmedtypeflags="0x{flags:02X}"{where} mmedelementsizebits="{bits}" mmedrowcount="{rows}" '
            f'mmedcolcount="{cols}" mmedmajorstridebits="{major}" mmedminorstridebits="0" />')
    var = "".join(f'<VAR id="{n}" type="link" linkid="0x{u:X}" />' for n, u in links)
    math = f'<MATH equation={quoteattr(eq)}><VAR id="X" />{var}</MATH>'
    head = (f'uniqueid="0x{uid or (address or 0) + 1:X}"><title>{escape(title)}</title><description>{escape(text)}'
            f'</description><CATEGORYMEM index="0" category="{category}" />')
    if mask is not None:
        return f'<XDFFLAG {head}{data}<mask>0x{mask:X}</mask></XDFFLAG>'
    if constant:
        ends = "".join(f"<{tag}>{v}</{tag}>" for tag, v in (("rangelow", low), ("rangehigh", high)) if v is not None)
        return f'<XDFCONSTANT {head}{data}<units>{escape(unit)}</units>{ends}{math}</XDFCONSTANT>'
    axes = ""
    for key, spec, count in (("x", x, cols), ("y", y, rows)):
        if spec and isinstance(spec[0], int):
            axes += axis(spec[0], count, spec[1], key=key)
        else:
            axes += axis(None, count, "", spec or (), key)
    ends = "".join(f"<{tag}>{v}</{tag}>" for tag, v in (("min", low), ("max", high)) if v is not None)
    return (f'<XDFTABLE {head}{axes}<XDFAXIS id="z">{data}<units>{escape(unit)}</units>{ends}{math}</XDFAXIS></XDFTABLE>')


def xdf(items, title="MS430069", base=0x70000, lsb=0, categories=("Limits", "Axis", "Fuel"), extra="") -> bytes:
    names = "".join(f'<CATEGORY index="0x{i:X}" name={quoteattr(n)} />' for i, n in enumerate(categories))
    return (f'<!-- written by a test -->\n<XDFFORMAT version="1.60"><XDFHEADER><deftitle>{escape(title)}</deftitle>'
            f'<BASEOFFSET offset="{base}" subtract="0" /><DEFAULTS datasizeinbits="8" lsbfirst="{lsb}" signed="0" />{names}'
            f'</XDFHEADER>{"".join(items)}{extra}</XDFFORMAT>').encode("utf-8")


def slow_crc(data, crc) -> int:
    """Bit by bit, written apart from the table version under test."""
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = crc >> 1 ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def seal(data: bytearray, family="MS43") -> bytearray:
    """Store right checksums in a 512K image, with arithmetic written apart from the tool."""
    if family == "MS43":
        for at, ranges in ((0x72FFC, CAL_SUM_RANGES), (0x6FDAE, PROG_SUM_RANGES)):
            total = 0xA5A5A5A5
            for a, b in ranges:
                for i in range(a, b, 2):
                    total += data[i] + 256 * data[i + 1]
            struct.pack_into("<I", data, at, total % 2 ** 32)
        crcs = ((0x73FE0, CAL_CRC_RANGES, 0x7000C), (0x6FDE0, PROG_CRC_RANGES, 0x6FFBA))
    else:
        crcs = ((0x4FEE0, ((0x48000, 0x4FEDF),), 0x4800C), (0x50306, ((0x51000, 0x510FF),), 0x50032))
    for at, ranges, seed in crcs:
        crc = data[seed] + 256 * data[seed + 1]
        for a, b in ranges:
            crc = slow_crc(data[a:b + 1], crc)
        struct.pack_into("<H", data, at, crc)
    return data


def image(cal="43006901", prog="", put=(), sealed=True) -> bytes:
    """A 512K file: IDs, checksum descriptors, and put = [(address, bytes)]. The rest is zero."""
    data = bytearray(0x80000)
    family = "MS42" if cal.startswith("0110") else "MS43"
    start, prog_id = (0x70000, 0x6FFBA) if family == "MS43" else (0x48000, 0x50036)
    data[start:start + 16] = b"CTESTSET" + cal.encode()
    data[prog_id:prog_id + 6] = (prog or cal[:6]).encode()
    if family == "MS43":
        struct.pack_into("<I", data, 0x6ED42, 0x86FFBA)         # the pointer carries more than 19 bits
        for at, ranges in ((0x73FE0, CAL_CRC_RANGES), (0x6FDE0, PROG_CRC_RANGES)):
            data[at + 2] = len(ranges)
            for i, (a, b) in enumerate(ranges):
                struct.pack_into("<II", data, at + 4 + 8 * i, a, b)
        for at, ranges in ((0x6FDCE, CAL_SUM_RANGES), (0x6FDBE, PROG_SUM_RANGES)):
            struct.pack_into("<IIII", data, at, *ranges[0], *ranges[1])
        data[0x712C6:0x712CA] = b"\x01\x02\xFF\xFF"
        data[0x50000:0x50004] = b"\x34\x12\x78\x56"
    else:
        data[0x50032:0x50036] = b"CA42"
        for at, a, b in ((0x4FEE0, 0x48000, 0x4FEDF), (0x50306, 0x51000, 0x510FF)):
            data[at + 2] = 1
            struct.pack_into("<II", data, at + 4, a, b)
    for at, raw in put:
        data[at:at + len(raw)] = raw
    return bytes(seal(data, family) if sealed else data)


def run_tool(main, *args) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


def load_marks(factor: float, stored: float) -> tuple:
    """(items, bytes) of the load thresholds: a definition with one factor, a file written with another."""
    items = [entry(n, 0x400 + 2 * i, bits=16, eq=f"{factor}*X", unit="mg/stk") for i, n in enumerate(md.LOAD_MARKS)]
    raw = struct.pack(f"<{len(md.LOAD_MARKS)}H", *(round(v / stored) for v in md.LOAD_MARKS.values()))
    return items, [(0x70400, raw)]


def defs(items, **kw) -> md.Defs:
    return md.defs_from_bytes(xdf(items, **kw), "test.xdf")


# --------------------------------------------------------------------------- tests


class EquationTest(unittest.TestCase):
    def test_values(self):
        for text, x, want in (("0.5*X+3", 4, 5), ("X", 7, 7), ("", 7, 7), ("-X^2", 3, -9), ("2^3^2", 0, 512),
                              ("4.011765 * X+ -33.000000", 0, -33), ("(X-1)*(X+1)/2", 5, 12), ("6.9388939e-018+X", 1, 1),
                              ("10-4-3", 0, 3), ("50/X", 4, 12.5), ("X*.5", 3, 1.5), ("--X", 2, 2)):
            with self.subTest(text):
                self.assertAlmostEqual(md.Equation(text)({"X": x}), want)

    def test_refused(self):
        for text in ("X+", "(X", "X)", "2 X", "__import__('os')", "X;1", "X.real", "sin(X)", "X if X else 1", "*X", "1" * 500,
                     "(" * 200 + "X" + ")" * 200):
            with self.subTest(text[:20]), self.assertRaises(md.EquationError):
                md.Equation(text)

    def test_no_value(self):
        for text, x in (("50/X", 0), ("X^X", -0.5), ("10^X", 1e6), ("Y", 1)):
            with self.subTest(text), self.assertRaises(md.EquationError):
                md.Equation(text)({"X": x})


class TextTest(unittest.TestCase):
    def test_bare_name(self):
        for title, want in (("k_dtc_cs [No Translation]", "k_dtc_cs"), ("c_vs _max_accin", "c_vs_max_accin"),
                            (" ip_a__n ", "ip_a__n"), ("id_maf_tab (MAF Hack)", "id_maf_tab (MAF Hack)")):
            self.assertEqual(md.bare_name(title), want)

    def test_unit(self):
        for text, want in (("[mg/strk]", "mg/strk"), ("-", ""), ("12", ""), ("°CRK", "°CRK"), (None, "")):
            self.assertEqual(md.clean_unit(text), want)

    def test_fmt(self):
        self.assertEqual([md.fmt(v, d) for v, d in ((None, 2), (0.375, 1), (6528.0, 0), (-0.0001, 2), (1.2345, 2))],
                         ["?", "0.375", "6528", "0", "1.23"])

    def test_software_of_title(self):
        for title, want in (("MS430069", "430069"), ("MS43X001 v1", "43X001"), ("Siemens MS42 01100C6", "0110C6"),
                            ("0110AD", "0110AD"), ("my file", ""), ("1430069", "")):
            self.assertEqual(md.software_of_title(title), want)


class LoadTest(unittest.TestCase):
    def test_storage_forms(self):
        """Base offset, byte order per item or by default, sign, sizes."""
        for flags, lsb, raw, want in ((2, 0, b"\x34\x12", 0x1234), (0, 0, b"\x34\x12", 0x3412), (0, 1, b"\x34\x12", 0x1234),
                                      (3, 0, b"\xFE\xFF", -2), (1, 0, b"\xFF\xFE", -2)):
            with self.subTest(flags=flags, lsb=lsb):
                d = defs([entry("a", 4, bits=16, flags=flags)], base=0x10, lsb=lsb)
                self.assertEqual(d.items[0].address, 0x14)
                self.assertEqual(d.raws(d.items[0], bytes(0x14) + raw), [want])
                self.assertEqual(d.items[0].pack(want), raw)

    def test_table_order_axes_and_category(self):
        d = defs([entry("ldp_n", 0, 2, uid=1, eq="32*X", unit="rpm", category=2),
                  entry("ip_a", 2, 2, 3, x=("a", "b", "c"), y=(1, "rpm"), category=3)], base=0)
        data = bytes((10, 20, 1, 2, 3, 4, 5, 6))
        item = d.find("ip_a")[0]
        self.assertEqual(d.values(item, data), [1, 2, 3, 4, 5, 6])
        self.assertEqual(item.category, "Fuel")
        y, x = d.axis(item, "y", data), d.axis(item, "x", data)
        self.assertEqual((y.name, y.unit, y.values), ("ldp_n", "rpm", [320, 640]))
        self.assertEqual(x.texts, ["a", "b", "c"])
        self.assertEqual(d.axis_users(d.find("ldp_n")[0]), [item])

    def test_unit_of_a_column_is_on_its_axis(self):
        one = entry("c", 0).replace("<units></units>", "<units>rpm</units>", 1)
        self.assertEqual(defs([one]).items[0].unit(), "rpm")

    def test_linked_variable_and_odd_variable_names(self):
        d = defs([entry("c_stoich", 0, uid=9, eq="X/10"), entry("ip_af", 1, eq="X*Y", links=[("Y", 9)]),
                  entry("c_t", 2, eq="X000*2")], base=0)
        data = bytes((147, 2, 5))
        self.assertAlmostEqual(d.values(d.find("ip_af")[0], data)[0], 29.4)
        self.assertEqual(d.values(d.find("c_t")[0], data), [10])
        self.assertEqual(d.link_users(d.find("c_stoich")[0]), [d.find("ip_af")[0]])

    def test_missing_link_gives_no_value(self):
        d = defs([entry("ip_af", 0, eq="X*Y", links=[("Y", 9)])], base=0)
        self.assertEqual(d.values(d.items[0], b"\x01"), [None])

    def test_items_that_cannot_be_read_keep_their_reason(self):
        d = defs([entry("ok", 0), entry("none", None), entry("wide", 1, bits=64), entry("fl", 1, flags=0x10000),
                  entry("fn", 1, eq="sin(X)"), entry("two", 1, eq="X+Y"), entry("big", 1, 5000, 5000),
                  entry("mask", 1, mask=0), entry("mask9", 1, mask=0x100)])
        why = {i.name: i.problem for i in d.items}
        self.assertEqual(why.pop("ok"), "")
        for name, part in (("none", "no address"), ("wide", "64-bit"), ("fl", "type flags"), ("fn", "not supported"),
                           ("two", "unknown variables"), ("big", "unusable size"), ("mask", "without a mask"),
                           ("mask9", "that fits 8 bits")):
            self.assertIn(part, why[name])

    def test_row_stride(self):
        d = defs([entry("a", 0, 2, 2, major=32)], base=0)
        self.assertEqual(d.raws(d.items[0], bytes(range(8))), [0, 1, 4, 5])

    def test_repeats_merge_and_other_items_of_a_name_stay(self):
        d = defs([entry("a", 0, uid=1), entry("a [No Translation]", 0, uid=2), entry("b", 1, uid=3), entry("b", 2, uid=4)])
        self.assertEqual([d.label(i) for i in d.items], ["a", "b@0x70001", "b@0x70002"])
        self.assertIs(d.linked(2), d.linked(1))
        self.assertIn("b@0x70001", d.ambiguous(d.find("b")))
        self.assertEqual(d.find("b@0x70002")[0].address, 0x70002)
        self.assertEqual(d.find("b@0x7"), [])

    def test_unknown_names(self):
        d = defs([entry("c_a", 0)])
        self.assertIn("c_a is at 0x70000 in this definition, not at 0x0", d.unknown("c_a@0x0"))
        self.assertIn("similar: c_a", d.unknown("_a"))

    def test_axis_users_through_shared_bytes_and_own_axes(self):
        own = entry("ip_own", 0x20, 2, y=("1", "2")).replace(
            '<XDFAXIS id="y"><EMBEDDEDDATA ', '<XDFAXIS id="y"><embedinfo type="1" /><EMBEDDEDDATA mmedaddress="0x1" ')
        d = defs([entry("ldp_a", 0, 2, uid=1), entry("ldp_b", 1, 2, uid=2), entry("ip_a", 0x10, 2, y=(1, "")),
                  entry("ip_b", 0x12, 2, y=(2, "")), own, entry("c", 8)], base=0)
        users = {i.name: [u.name for u in d.axis_users(i)] for i in d.items}
        self.assertEqual((users["ldp_a"], users["ldp_b"], users["c"]), (["ip_a", "ip_b", "ip_own"], ["ip_a", "ip_b", "ip_own"], []))
        self.assertEqual([u.name for u in d.axis_users(d.items[0], shared=False)], ["ip_a"])

    def test_misplaced_item(self):
        d = defs([entry("id_a__x", 0, 4), entry("id_a__y__z", 0, 2, 2), entry("id_b__x", 0, 4), entry("id_b__y__z", 8, 2, 2),
                  entry("ldp_n__p", 0x20, 2), entry("ldp_n__q", 0x30, 2), entry("ldp_m", 0x20, 2)])
        self.assertEqual({i.name: d.misplaced(i).name for i in d.items if d.misplaced(i)}, {"id_b__x": "id_b__y__z"})

    def test_find_by_bare_name_and_by_title(self):
        d = defs([entry("k_dtc_cs [No Translation]", 0), entry("c_vs _max", 1)])
        for name in ("k_dtc_cs", "K_DTC_CS", "k_dtc_cs [No Translation]", "k_dtc_cs@0x70000"):
            self.assertEqual(len(d.find(name)), 1, name)
        self.assertEqual(d.find("c_vs_max"), d.find("c_vs _max"))
        self.assertEqual([i.name for i in d.match("c_*")], ["c_vs_max"])

    def test_refused_files(self):
        good = xdf([entry("a", 0)])
        for raw, part in ((good[:-30], "not well-formed"), (b"\x00\x01binary", "not XML"), (b"PK\x03\x04", "zip archive"),
                          (b"<ADXFORMAT/>", "log definition"), (b"<roms/>", "RomRaider"), (b"<html/>", "'html'"),
                          (b"<XDFFORMAT/>", "no XDFHEADER"), (xdf([]), "holds no tables"),
                          (xdf([entry("a", None)]), "no item could be read"),
                          (b'<!DOCTYPE x [<!ENTITY a "b">]>' + good, "DTDs")):
            with self.subTest(part), self.assertRaises(md.DefsError) as e:
                md.defs_from_bytes(raw, "f.xdf")
            self.assertIn(part, str(e.exception))
            self.assertIn("f.xdf", str(e.exception))

    def test_encodings(self):
        text = xdf([entry("a", 0, unit="°CRK")]).decode()
        for raw in (b"\xef\xbb\xbf" + text.encode(), text.encode("cp1252"), text.encode("utf-16")):
            self.assertEqual(md.defs_from_bytes(raw, "f").items[0].unit(), "°CRK")

    def test_comments_and_declaration(self):
        body = '<X a="1"/>'
        declared = '<?xml version="1.0" encoding="utf-8"?>\n' + body
        for text in (body, declared, "\n <!-- a -->\n<!-- b --> " + declared, "<!-- a --><!-- b -->" + body,
                     "<!-- <?xml ?> -->" + body):
            with self.subTest(text):
                self.assertEqual(md.parse_xml(text.encode(), "f").get("a"), "1")

    def test_many_comments_without_declaration(self):
        """Repeated comments took exponential time: 40 of them never finished."""
        many = "<!--a-->\n" * 40
        for text in (many + "<X/>", "<!--a--><X>" + many + "</X>"):
            self.assertEqual(md.parse_xml(text.encode(), "f").tag, "X")

    def test_patches_are_named(self):
        self.assertIn("1 patches", defs([entry("a", 0)], extra="<XDFPATCH />").notes[0])


class EncodeTest(unittest.TestCase):
    def one(self, eq, bits=8, flags=2, **kw):
        d = defs([entry("a", 0, bits=bits, flags=flags, eq=eq, **kw)], base=0)
        return d, d.items[0]

    def test_every_stored_number_survives(self):
        for eq, flags in (("32*X", 2), ("0.375*X-23.625", 2), ("-0.75*X+48", 3), ("50/X", 2), ("X^2/10", 2)):
            d, item = self.one(eq, flags=flags)
            for raw in range(item.raw_range()[0], item.raw_range()[1] + 1):
                if eq == "50/X" and raw == 0:
                    continue
                with self.subTest(eq, raw=raw):
                    self.assertEqual(d.encode(item, d.physical(item, raw, b"\0"), b"\0"), raw)

    def test_nearest(self):
        d, item = self.one("32*X")
        self.assertEqual([d.encode(item, v, b"\0") for v in (6810, 6700, 0, 8160)], [213, 209, 0, 255])

    def test_out_of_range(self):
        for eq, value in (("32*X", 9000), ("32*X", -20), ("50/X", 51), ("X^2", -3), ("X", 1e300)):
            d, item = self.one(eq)
            with self.subTest(eq, value=value), self.assertRaisesRegex(md.ToolError, "outside what the bytes can hold"):
                d.encode(item, value, b"\0")

    def test_curved_four_byte_value_is_refused(self):
        d, item = self.one("50/X", bits=32)
        with self.assertRaisesRegex(md.ToolError, "not linear"):
            d.encode(item, 3, bytes(4))

    def test_declared_range(self):
        d, item = self.one("32*X", low=0, high=255)
        self.assertEqual(d.declared_range(item, bytes([5]))[:2], (0, 255))
        low, high, note = d.declared_range(item, bytes([200]))      # the file itself holds 6400
        self.assertEqual((low, high), (None, None))
        self.assertIn("ignored", note)


class ImageTest(unittest.TestCase):
    def test_family_and_size(self):
        full, ms42 = image(), image("0110C601")
        for data, want in ((full, ("MS43", "430069", "430069", "512K full")),
                           (full[0x70000:], ("MS43", "430069", "", "64K partial")),
                           (image("43X00101"), ("MS43", "43X001", "43X001", "512K full")),
                           (ms42, ("MS42", "0110C6", "0110C6", "512K full")),
                           (ms42[0x48000:0x50000], ("MS42", "0110C6", "", "32K partial"))):
            img = md.image_from_bytes(data, "f")
            self.assertEqual((img.family, img.software, img.program_software, img.size_text), want)

    def test_unknown(self):
        for data in (bytes(0x80000), bytes(100), image()[1:]):
            img = md.image_from_bytes(data, "f")
            self.assertEqual(img.family, "")
            with self.assertRaisesRegex(md.ToolError, "no MS42 or MS43 calibration ID"):
                md.need_family(img)

    def test_fit(self):
        img, part = md.image_from_bytes(image(), "f"), md.image_from_bytes(image()[0x70000:], "f")
        d512, d64 = defs([entry("a", 0x100)]), defs([entry("a", 0x100)], base=0)
        self.assertEqual([d512.fit(img)[0], d512.fit(part)[0], d64.fit(img)[0], d64.fit(part)[0]],
                         [True, False, False, True])
        ok, why = defs([entry("a", 0)], title="MS430056").fit(img)
        self.assertFalse(ok)
        self.assertIn("made for 430056, the calibration ID says 430069", why)
        self.assertIsNone(defs([entry("a", 0)], title="mine").fit(img)[0])
        self.assertIn("past the end", defs([entry("a", 0x20000)]).fit(img)[1])

    def test_family_in_a_title_without_version(self):
        d = defs([entry("a", 0x100)], title="MS42 - English", base=0x48000)
        self.assertIn("is for MS42", d.fit(md.image_from_bytes(image(), "f"))[1])
        self.assertIsNone(d.fit(md.image_from_bytes(image("0110C601"), "f"))[0])

    def test_one_stray_address_does_not_make_a_definition_for_full_files(self):
        """A published 64K definition has one item at 0x40397."""
        img = md.image_from_bytes(image(), "f")
        ok, why = defs([*(entry(f"c_{i}", i) for i in range(20)), entry("stray", 0x40397)], base=0).fit(img)
        self.assertFalse(ok)
        self.assertIn("made for a partial file", why)

    def test_load_scale(self):
        for stored, factor, software, word in ((0.0212, 0.0212, "43006901", ""), (0.0212, 0.0424, "43006901", "twice"),
                                               (0.0424, 0.0212, "43006901", "half"), (0.0212, 0.0424, "43X00101", "twice"),
                                               (0.0212, 0.0424, "43005601", "")):
            items, put = load_marks(factor, stored)
            text = defs(items).load_scale(md.image_from_bytes(image(software, put=put), "f"))
            with self.subTest(stored=stored, factor=factor, software=software):
                self.assertIn(word, text)
                self.assertEqual(bool(text), bool(word))
        self.assertEqual(defs([entry("a", 0)]).load_scale(md.image_from_bytes(image(), "f")), "")

    def test_a_single_retuned_threshold_is_not_a_scale(self):
        items, put = load_marks(0.0212, 0.0212)
        data = image(put=[*put, (0x70400, struct.pack("<H", 2 * round(97 / 0.0212)))])
        self.assertEqual(defs(items).load_scale(md.image_from_bytes(data, "f")), "")

    def test_file_kinds(self):
        with tempfile.TemporaryDirectory() as t:
            real, link, empty, big = (Path(t) / n for n in ("r.bin", "l.bin", "e.bin", "b.bin"))
            real.write_bytes(image())
            os.symlink(real, link)
            empty.touch()
            with open(big, "wb") as f:
                f.truncate(md.MAX_IMAGE_BYTES + 1)
            self.assertEqual(md.open_image(real).software, "430069")
            for path, part in ((link, "symbolic link"), (empty, "empty file"), (big, "too large"), (Path(t), "not a regular"),
                               (Path(t) / "none", "No such file"), ("a\0b", "cannot read")):
                with self.subTest(part), self.assertRaisesRegex(md.ToolError, part):
                    md.open_image(path)


class ChecksumTest(unittest.TestCase):
    def states(self, data):
        return {c.name: c.ok for c in md.checksums(md.image_from_bytes(bytes(data), "f"))}

    def test_crc_vector(self):
        self.assertEqual(md.crc16(b"123456789", 0), 0xBB3D)         # published check value of CRC-16/ARC
        self.assertEqual(slow_crc(b"123456789", 0), 0xBB3D)

    def test_right_sums(self):
        self.assertEqual(self.states(image()), dict.fromkeys(
            ("calibration monitor sum", "calibration CRC-16", "program monitor sum", "program CRC-16"), True))
        self.assertEqual(self.states(image("0110C601")), {"calibration CRC-16": True, "program CRC-16": True})
        self.assertEqual(self.states(image()[0x70000:]), {"calibration monitor sum": True, "calibration CRC-16": True,
                                                          "program monitor sum": None, "program CRC-16": None})

    def test_which_sum_a_byte_breaks(self):
        for at, broken in ((0x70200, {"calibration CRC-16"}), (0x7FFFF, {"calibration CRC-16"}),
                           (0x712C6, {"calibration CRC-16", "calibration monitor sum"}),
                           (0x500FF, {"program CRC-16", "program monitor sum"}), (0x50100, set()),
                           (0x6E878, set()), (0x6E877, {"program monitor sum"}), (0x71316, {"calibration CRC-16"})):
            data = bytearray(image())
            data[at] ^= 0x40
            with self.subTest(hex(at)):
                self.assertEqual({k for k, ok in self.states(data).items() if ok is False}, broken)

    def test_fix(self):
        for cal, at in (("43006901", 0x712C8), ("43X00101", 0x70300), ("0110C601", 0x48100)):
            for part in (False, True):
                full = image(cal)
                start, size = (0x48000, 0x8000) if cal[0] == "0" else (0x70000, 0x10000)
                data = full[start:start + size] if part else full
                img, new = md.image_from_bytes(data, "f"), bytearray(data)
                new[at - (start if part else 0)] ^= 0x15
                self.assertIn(False, self.states(new).values())
                md.fix_checksums(new, img)
                with self.subTest(cal, partial=part):
                    got = self.states(new)
                    self.assertTrue(all(ok for name, ok in got.items() if not part or name.startswith("cal")))

    def test_a_wrong_input_is_corrected_for_verified_software_only(self):
        for cal, written in (("43006901", True), ("43005601", False)):
            data = bytearray(image(cal))
            data[0x70200] ^= 1
            img = md.image_from_bytes(bytes(data), "f")
            got = {c.name: value is not None for c, value, _ in md.fix_checksums(data, img)}
            self.assertEqual(got, {"calibration monitor sum": True, "calibration CRC-16": written})

    def test_unverified_software_is_corrected_when_the_rule_reproduced_its_sums(self):
        img = md.image_from_bytes(image("43005601"), "f")
        data = bytearray(img.data)
        data[0x712C6] ^= 1
        self.assertTrue(all(v is not None for _, v, _ in md.fix_checksums(data, img)))
        self.assertNotIn(False, self.states(data).values())

    def test_sum_of_a_partial_of_other_software_is_not_guessed(self):
        img = md.image_from_bytes(image("43005601")[0x70000:], "f")
        c = md.checksums(img)[0]
        self.assertIsNone(c.calculated)
        self.assertIn("not known", c.why)
        data = bytearray(img.data)
        before = bytes(data[0x2FFC:0x3000])
        self.assertIsNone(md.fix_checksums(data, img)[0][1])
        self.assertEqual(bytes(data[0x2FFC:0x3000]), before)

    def test_unusable_descriptors(self):
        for at, raw, name in ((0x73FE2, b"\0", "calibration CRC-16"), (0x73FE4, struct.pack("<II", 0x7FFFF, 0x70000), "calibration CRC-16"),
                              (0x6FDCE, bytes(16), "calibration monitor sum"),
                              (0x6ED42, b"\xFF" * 4, "program CRC-16")):
            data = image(put=[(at, raw)], sealed=False)
            with self.subTest(hex(at)):
                c = next(c for c in md.checksums(md.image_from_bytes(data, "f")) if c.name == name)
                self.assertIsNone(c.calculated)
                self.assertTrue(c.why)


if __name__ == "__main__":
    unittest.main()
