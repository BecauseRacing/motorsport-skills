"""Tests for ms43_bin.py on synthetic definitions and flash images."""

from __future__ import annotations

import json
import os
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms43/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms43_bin as tool  # noqa: E402
import ms43_defs as md  # noqa: E402
from test_ms43_defs import entry, image, load_marks, run_tool, xdf  # noqa: E402

# Addresses count from the start of the calibration.
ITEMS = [
    entry("ldpm_n_1", 0x100, 3, uid=1, eq="32*X", unit="rpm", category=2, text="shared speed axis"),
    entry("ldp_maf__ip_ti", 0x110, 2, uid=2, eq="4*X", unit="mg/stk", category=2),
    entry("ip_ti__n__maf", 0x120, 3, 2, bits=16, eq="0.01*X", unit="ms", low=0, high=100, x=(2, "mg/stk"), y=(1, "rpm"),
          category=3, text="Injection time"),
    entry("ip_iga__n", 0x130, 3, eq="0.375*X-23.625", unit="°CRK", y=(1, "rpm"), category=3, text="Ignition angle"),
    entry("c_n_max", 0x140, eq="32*X", unit="rpm", low=0, high=7000, constant=True, text="Engine speed limit"),
    entry("c_conf", 0x141, mask=0x04, text="A switch"),
    entry("c_stoich", 0x142, uid=9, eq="X/10", unit="AFR", constant=True),
    entry("ip_af", 0x143, 1, 2, eq="X*Y/100", links=[("Y", 9)], category=3),
    entry("c_dup", 0x150, category=1), entry("c_dup", 0x151, category=3),
    entry("k_dtc_cs [No Translation]", 0x152, text="spelled with an addition"), entry("c_vs _max", 0x153),
    entry("lc_cks", 0x2FFC, bits=32),
]
PUT = [(0x70100, bytes((25, 100, 200))), (0x70110, bytes((25, 50))),
       (0x70120, struct.pack("<6H", 100, 200, 300, 400, 500, 600)), (0x70130, bytes((70, 80, 90))),
       (0x70140, bytes((200, 0x81, 147, 100, 90))), (0x70150, bytes((1, 2, 3, 4)))]


class ToolCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.bin = self.file("car.bin", image(put=PUT))
        self.xdf = self.file("full.xdf", xdf(ITEMS))

    def file(self, name: str, data) -> str:
        p = self.dir / name
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return str(p)

    def run_tool(self, *args) -> tuple:
        return run_tool(tool.main, *args)

    def ok(self, *args) -> str:
        code, out = self.run_tool(*args)
        self.assertEqual(code, 0, out)
        return out

    def refused(self, part: str, *args) -> str:
        code, out = self.run_tool(*args)
        self.assertEqual(code, 2, out)
        self.assertIn(part, out)
        self.assertNotIn("Traceback", out)
        return out


class InfoTest(ToolCase):
    def test_full(self):
        out = self.ok("info", self.bin, "--xdf", self.xdf)
        for part in ("family: MS43, 512K full", "calibration ID: 43006901 = software 430069; text before it: CTESTSET",
                     "program software: 430069", "full.xdf: fits (430069, 512K full)"):
            self.assertIn(part, out)
        self.assertEqual(len(re.findall(r"stored 0x(\w+), calculated 0x\1: match", out)), 4)

    def test_mismatch_shows_both_numbers(self):
        data = bytearray(image(put=PUT))
        data[0x70100] ^= 1
        out = self.ok("info", self.file("e.bin", bytes(data)))
        self.assertRegex(out, r"calibration CRC-16 .*stored 0x\w{4}, calculated 0x\w{4}: MISMATCH")
        self.assertEqual(out.count("MISMATCH"), 1)

    def test_load_scale_is_stated(self):
        marks, put = load_marks(0.0212, 0.0212)
        out = self.ok("info", self.file("m.bin", image(put=put)), "--xdf", self.file("m.xdf", xdf(marks)))
        self.assertIn("load scale: 8 of 8 reference thresholds have the stock 430069 value, so file and definition agree", out)
        self.assertIn("load scale: not checked", self.ok("info", self.bin))
        self.assertIn("load scale: not checked, the definition lacks", self.ok("info", self.bin, "--xdf", self.xdf))

    def test_partials_and_other_program(self):
        out = self.ok("info", self.file("p.bin", image()[0x70000:]), "--xdf", self.xdf)
        self.assertIn("64K partial", out)
        self.assertIn("does not fit (made for a 512K full file", out)
        self.assertIn("family: MS42, 32K partial", self.ok("info", self.file("q.bin", image("0110C601")[0x48000:0x50000])))
        self.assertIn("MISMATCH: this calibration belongs to other software",
                      self.ok("info", self.file("m.bin", image(prog="430056"))))

    def test_other_files(self):
        self.refused("no MS42 or MS43 calibration ID", "info", self.file("x.bin", bytes(0x80000)))
        link = self.dir / "l.bin"
        os.symlink(self.bin, link)
        self.refused("symbolic link", "info", link)
        self.refused("No such file", "info", self.dir / "none.bin")


class ShowTest(ToolCase):
    def show(self, *args) -> str:
        return self.ok("show", self.bin, "--xdf", self.xdf, *args)

    def test_values(self):
        self.assertIn("c_n_max = 6400 rpm", self.show("c_n_max"))
        out = self.show("ip_ti__n__maf")
        self.assertIn("ip_ti__n__maf: 3x2 (rows x columns), ms  [Fuel]", out)
        for part in ("ldp_maf__ip_ti", "ldpm_n_1", "3200", "6400"):
            self.assertIn(part, out)
        self.assertRegex(out, r"r1\s+3200 \|\s+3\s+4\b")

    def test_globs_limit_raw(self):
        self.assertIn("... 1 more items match", self.show("ip_i*", "ip_t*", "--limit", "1"))
        self.assertIn("80", self.show("ip_iga__n", "--raw"))
        self.assertIn("6.375", self.show("ip_iga__n"))

    def test_labels_that_only_count_are_not_shown_as_axis_values(self):
        out = self.show("ldpm_n_1")
        self.assertRegex(out, r"r0\s+r1\s+r2\n  value \|\s+800\s+3200\s+6400")
        self.assertNotIn("axis", out)
        self.assertNotIn("y", json.loads(self.show("ldpm_n_1", "--json"))["items"][0])
        self.assertIn("ldpm_n_1 [rpm]", self.show("ip_iga__n"))

    def test_json(self):
        got = json.loads(self.show("ip_ti__n__maf", "ip_af", "--json"))
        ti, af = got["items"]
        self.assertEqual((ti["values"], ti["raw"][2], ti["y"]["values"], ti["address"]),
                         ([[1, 2], [3, 4], [5, 6]], [500, 600], [800, 3200, 6400], "0x70120"))
        self.assertEqual(af["values"], [[14.7, 13.23]])

    def test_bare_name_of_a_title_with_additions(self):
        for name in ("k_dtc_cs", "k_dtc_cs [No Translation]"):
            self.assertIn("k_dtc_cs = 3", self.show(name))
        self.assertIn("c_vs_max = 4", self.show("c_vs_max"))

    def test_ambiguous_name(self):
        code, out = self.run_tool("show", self.bin, "--xdf", self.xdf, "c_dup")
        self.assertEqual(code, 1)
        self.assertIn("ambiguous, 2 different items of this name: c_dup@0x70150 (Limits), c_dup@0x70151 (Fuel)", out)
        self.assertNotIn("c_dup@0x70150 =", out)
        self.assertIn("c_dup@0x70151 = 2", self.show("c_dup@0x70151"))

    def test_unknown_name_and_files_that_do_not_fit(self):
        code, out = self.run_tool("show", self.bin, "--xdf", self.xdf, "n_max")
        self.assertEqual(code, 1)
        self.assertIn("no item of this name in full.xdf; similar: c_n_max", out)
        other = self.file("o.xdf", xdf(ITEMS, title="MS430056"))
        self.refused("made for 430056, the calibration ID says 430069", "show", self.bin, "--xdf", other, "c_n_max")
        self.refused("made for a 512K full file", "show", self.file("p.bin", image()[0x70000:]), "--xdf", self.xdf, "c_n_max")

    def test_title_without_version(self):
        mine = self.file("m.xdf", xdf(ITEMS, title="my tune"))
        self.assertIn("names no software version", self.ok("show", self.bin, "--xdf", mine, "c_n_max"))
        self.assertNotIn("note:", self.ok("show", self.bin, "--xdf", mine, "--xdf-is", "430069", "c_n_max"))
        self.refused("its title says 430069", "show", self.bin, "--xdf", self.xdf, "--xdf-is", "430056", "c_n_max")

    def test_bad_definitions(self):
        cut = self.file("cut.xdf", xdf(ITEMS)[:-40])
        self.refused("not well-formed XML", "show", self.bin, "--xdf", cut, "c_n_max")
        self.refused("not XML", "show", self.bin, "--xdf", self.bin, "c_n_max")
        self.refused("give 1 or more", "show", self.bin, "--xdf", self.xdf, "c_n_max", "--limit", "0")

    def test_partial_and_ms42(self):
        part = self.file("p.bin", image(put=PUT)[0x70000:])
        self.assertIn("c_n_max = 6400", self.ok("show", part, "--xdf", self.file("64.xdf", xdf(ITEMS, base=0)), "c_n_max"))
        old = self.file("42.bin", image("0110C601", put=[(0x48140, b"\xC8")]))
        d42 = self.file("42.xdf", xdf([entry("c_n_max", 0x140, eq="32*X", unit="rpm")], title="01100C6", base=0x48000))
        self.assertIn("c_n_max = 6400 rpm", self.ok("show", old, "--xdf", d42, "c_n_max"))


    def test_table_without_z_axis(self):
        x = self.file("z.xdf", xdf([*ITEMS, '<XDFTABLE uniqueid="0x77"><title>ip_noz</title></XDFTABLE>']))
        got = json.loads(self.ok("show", self.bin, "--xdf", x, "ip_noz", "c_n_max", "--json"))["items"]
        self.assertIn("without a z axis", next(i for i in got if i["name"] == "ip_noz")["error"])


class ExplainSearchTest(ToolCase):
    def test_explain_map(self):
        out = self.ok("explain", "--xdf", self.xdf, "ip_ti__n__maf")
        for part in ("Injection time", "address: 0x70120, 3x2", "unsigned 16-bit", "unit: ms   equation: 0.01*X",
                     "storable: 0 .. 655.35 ms, step 0.01 (one count)", "range written in the definition: 0 .. 100",
                     "ldpm_n_1", "ip_iga__n"):
            self.assertIn(part, out)

    def test_explain_axis_curve_and_open_range(self):
        out = self.ok("explain", "--xdf", self.xdf, "ldpm_n_1")
        self.assertIn("this item is an axis of 2 items", out)
        x = self.file("c.xdf", xdf([entry("c_a", 0x100, eq="50/X", low=1)]))
        out = self.ok("explain", "--xdf", x, "c_a")
        self.assertIn("(one count, mid range)", out)
        self.assertIn("range written in the definition: 1 .. none", out)

    def test_explain_names(self):
        self.assertIn("spelled with an addition", self.ok("explain", "--xdf", self.xdf, "k_dtc_cs"))
        code, out = self.run_tool("explain", "--xdf", self.xdf, "c_dup")
        self.assertEqual(code, 1)
        self.assertIn("c_dup@0x70150 (Limits), c_dup@0x70151 (Fuel)", out)

    def test_explain_linked_equation_with_a_file(self):
        self.assertIn("14.7", self.ok("explain", "--xdf", self.xdf, "ip_af", "--bin", self.bin))

    def test_explain_prints_the_values_of_a_table(self):
        out = self.ok("explain", "--xdf", self.xdf, "ip_ti__n__maf", "--bin", self.bin)
        self.assertIn("in this file: 1 .. 6 ms", out)
        self.assertRegex(out, r"r1\s+3200 \|\s+3\s+4\b")

    def test_explain_dead_time_names_the_open_scale(self):
        dead = [entry("ip_ti_add_dly__vb", 0x100, 8, eq="0.032*X")]
        self.assertIn("references/injectors.md", self.ok("explain", "--xdf", self.file("d.xdf", xdf(dead)), "ip_ti_add_dly__vb"))
        old = self.file("d42.xdf", xdf(dead, title="0110C6", base=0x48000))
        self.assertNotIn("disputed", self.ok("explain", "--xdf", old, "ip_ti_add_dly__vb"))

    def test_search(self):
        out = self.ok("search", "--xdf", self.xdf, "ENGINE", "limit")
        self.assertIn("c_n_max", out)
        self.assertNotIn("ip_ti__n__maf", out)
        code, out = self.run_tool("search", "--xdf", self.xdf, "turbo")
        self.assertEqual((code, "nothing found" in out), (1, True))
        self.assertIn("... 12 more (--limit)", self.ok("search", "--xdf", self.xdf, "_", "--limit", "1"))
        for limit in ("0", "-3"):
            self.refused("give 1 or more", "search", "--xdf", self.xdf, "_", "--limit", limit)


class DiffTest(ToolCase):
    def other(self, *put, sealed=True, name="b.bin") -> str:
        return self.file(name, image(put=PUT + list(put), sealed=sealed))

    def test_same(self):
        self.assertIn("identical", self.ok("diff", self.bin, self.other(), "--xdf", self.xdf))

    def test_items_and_axis(self):
        out = self.ok("diff", self.bin, self.other((0x70140, b"\xD5"), (0x70101, b"\x65"), (0x70122, b"\xD2"), (0x70141, b"\x85")),
                      "--xdf", self.xdf)
        for part in ("4 items changed", "c_n_max: 6400 -> 6816 rpm", "ldpm_n_1: 1 of 3 cells, +32 rpm",
                     "an axis: re-scales ip_ti__n__maf, ip_iga__n", "ip_ti__n__maf: 1 of 6 cells, +0.1 ms (+5.0 .. +5.0 %)",
                     "r0 c1 (800 rpm, 200 mg/stk): 2 -> 2.1", "c_conf: off (bit mask 0x4 of 0x81) -> on (bit mask 0x4 of 0x85)", "stored checksums that differ: calibration CRC-16 (normal after an edit",
                     "no changed bytes outside the items"):
            self.assertIn(part, out)

    def test_maps_on_a_moved_axis(self):
        """Speed points 800 3200 6400 become 800 4800 6400: a map that kept its cells is off in between."""
        items = [*ITEMS, entry("ip_flat__n", 0x160, 3, y=(1, "rpm"))]
        d = self.file("m.xdf", xdf(items))
        out = self.ok("diff", self.bin, self.other((0x70101, b"\x96"), (0x70122, b"\xD2")), "--xdf", d)
        self.assertIn("AXIS MOVED, CELLS NOT RESAMPLED: 1.", out)
        self.assertRegex(out, r"\n  ip_iga__n: ldpm_n_1; at the old points -1\.5 \.\. 0 °CRK\n")       # 6.375 at 3200 rpm is now 4.875
        self.assertIn("ip_ti__n__maf: 1 of 6 cells", out)
        self.assertIn("on a moved axis (ldpm_n_1); at the old points -0.8 .. +0.1 ms", out)
        self.assertNotIn("ip_flat__n: ldpm", out)

    def test_a_resampled_map_is_the_same_at_the_old_points(self):
        out = self.ok("diff", self.bin, self.other((0x70101, b"\x96"), (0x70131, bytes([85]))), "--xdf", self.xdf)
        self.assertIn("on a moved axis (ldpm_n_1); the same within one count at the old points", out)
        same = [entry("ldp_x", 0x100, 3, uid=1), entry("ip_line", 0x110, 3, y=(1, ""))]
        a, b = (self.file(n, image(put=[(0x70100, x), (0x70110, y)])) for n, x, y in (
            ("l1.bin", b"\x00\x0A\x14", b"\x00\x0A\x14"), ("l2.bin", b"\x00\x10\x14", b"\x00\x10\x14")))
        self.assertIn("the same within one count at the old points", self.ok("diff", a, b, "--xdf", self.file("l.xdf", xdf(same))))

    def test_a_map_that_is_flat_along_the_moved_axis_only(self):
        """The rows of ip_ti are equal, so the speed points do not matter; its columns differ."""
        rows = (0x70120, struct.pack("<6H", *[100, 200] * 3))
        a = self.other(rows, name="a.bin")
        out = self.ok("diff", a, self.other(rows, (0x70101, b"\x96")), "--xdf", self.xdf)
        self.assertIn("NOT RESAMPLED: 1.", out)
        self.assertNotIn("ip_ti__n__maf: ldpm", out)
        self.assertIn("ip_ti__n__maf: ldp_maf__ip_ti", self.ok("diff", a, self.other(rows, (0x70111, b"\x60")), "--xdf", self.xdf))

    NAMES = ("ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_ti_tco_2_pl_ivvt_2__n__maf", "ip_tib__n__maf", "ip_ti_cst__n__tco",
             "ip_tipr_cst__tco", "ip_ti_pvs__pvs__n", "id_ti_inc_wf__n", "c_ti_ad_add_max")

    def scaled(self, *factors, dead=(100, 50, 25, 12), base=None) -> str:
        """diff of two files; one factor per name in NAMES, a list gives one per cell."""
        cells = {n: [400, 800, 1600, 3200] for n in self.NAMES}
        cells.update(id_ti_inc_wf__n=[5, 3, 2, 1], c_ti_ad_add_max=[94], **(base or {}))
        items = [entry(n, 0x400 + 16 * k, len(cells[n]), bits=16, eq="0.005*X", unit="ms") for k, n in enumerate(self.NAMES)]
        items.append(entry("ip_ti_add_dly__vb", 0x500, 4, eq="0.04*X", unit="ms"))
        files = []
        for name, fs, dly in (("a.bin", [1] * 8, (100, 50, 25, 12)), ("b.bin", factors, dead)):
            put = [(0x70500, bytes(dly))]
            for k, (n, f) in enumerate(zip(self.NAMES, fs)):
                f = f if isinstance(f, list) else [f] * len(cells[n])
                put.append((0x70400 + 16 * k, struct.pack(f"<{len(f)}H", *(max(1, round(v * g)) for v, g in zip(cells[n], f)))))
            files.append(self.file(name, image(put=put)))
        return self.ok("diff", *files, "--xdf", self.file("r.xdf", xdf(items)))

    def test_injector_rescale_that_left_items_behind(self):
        s = 0.584
        out = self.scaled(s, s, s, 1, s, s, s, 2.4)
        self.assertIn("INJECTION TIMES SCALED: 6 of 8 moved by about x0.584", out)
        for part in ("\n  ip_ti_cst__n__tco: unchanged\n", "\n  c_ti_ad_add_max: x2.404\n", "dead time ip_ti_add_dly__vb: unchanged"):
            self.assertIn(part, out)
        self.assertNotIn("id_ti_inc_wf__n: x", out)         # 5 3 2 1 -> 3 2 1 1 is the scale in whole counts
        self.assertNotIn("dead time", self.scaled(s, s, s, 1, s, s, s, s, dead=(90, 45, 20, 10)))
        self.assertNotIn("INJECTION TIMES", self.scaled(*[s] * 8, dead=(90, 45, 20, 10)))
        # tuned by a few percent after the rescale: still scaled
        out = self.scaled([s * 1.08, s, s * 1.05, s * 0.96], s, s, 1, s, s, s, s)
        self.assertIn("7 of 8 moved", out)

    def test_other_fuel_changes_are_no_rescale(self):
        for factors in ([1.3, 1.3, 1.3, 1, 1, 1, 1, 1],                   # base maps only
                        [1.05] * 8,                                       # a few percent on everything
                        [[0.6, 0.8, 0.9, 1.1]] * 6 + [1, 1],              # other tables, no common ratio
                        [0.5, 0.7, 0.9, 1.2, 1.4, 0.8, 1, 0.6]):
            with self.subTest(factors):
                self.assertNotIn("INJECTION TIMES", self.scaled(*factors))

    def test_injector_rescale_with_a_moved_axis(self):
        """A map that was scaled and resampled to other load points still counts as scaled."""
        names = self.NAMES[:6]
        items = [entry("ldp_x", 0x300, 4, uid=5)] + [
            entry(n, 0x400 + 16 * k, 4, bits=16, eq="0.005*X", y=(5, "")) for k, n in enumerate(names)]
        d = self.file("r.xdf", xdf(items))
        files = [self.file(n, image(put=[(0x70300, bytes(x)), *((0x70400 + 16 * k, struct.pack("<4H", *(
            round(v * 10 * (s if k else 1)) for v in x))) for k in range(6))]))
            for n, x, s in (("a.bin", (20, 40, 80, 160), 1), ("b.bin", (20, 60, 100, 160), 0.5))]
        out = self.ok("diff", *files, "--xdf", d)
        self.assertIn("INJECTION TIMES SCALED: 5 of 6 moved by about x0.500", out)
        self.assertIn(f"\n  {names[0]}: x1.000\n", out)

    def test_other_bits_of_a_flag_byte_are_not_the_flag(self):
        out = self.ok("diff", self.bin, self.other((0x70141, b"\x80")), "--xdf", self.xdf)
        self.assertIn("0 items changed", out)
        self.assertIn("in the calibration area that no item covers: 1 in 1 place\n  0x70141: 81 -> 80", out)

    def test_an_item_that_cannot_be_read_does_not_hide_its_bytes(self):
        d = self.file("w.xdf", xdf([*ITEMS, entry("wide", 0x300, bits=16, flags=0x10002)]))
        out = self.ok("diff", self.bin, self.other((0x70300, b"\x05")), "--xdf", d)
        self.assertIn("0x70300: 00 -> 05", out)

    def test_linked_equation(self):
        out = self.ok("diff", self.bin, self.other((0x70142, b"\x5A")), "--xdf", self.xdf)
        self.assertIn("c_stoich: 14.7 -> 9 AFR", out)
        self.assertIn("the item in their equation changed: ip_af", out)

    def test_bytes_outside_by_area(self):
        out = self.ok("diff", self.bin, self.other((0x70800, b"\x01\x02"), (0x60000, b"\xAA"), (0x100, b"\x01")), "--xdf", self.xdf)
        self.assertIn("0 items changed", out)
        self.assertIn("in the calibration area that no item covers: 2 in 1 place\n  0x70800-0x70801 (2 bytes): 00 00 -> 01 02", out)
        self.assertIn("in the program area that no item covers: 1 in 1 place\n  0x60000: 00 -> aa", out)
        self.assertIn("in the boot area", out)

    def test_ambiguous_items_are_reported_with_their_address(self):
        out = self.ok("diff", self.bin, self.other((0x70151, b"\x09")), "--xdf", self.xdf)
        self.assertIn("c_dup@0x70151: 2 -> 9", out)

    def test_each_side_has_its_own_version_statement(self):
        a, b = (self.file(n, xdf(ITEMS, title=n)) for n in ("a.xdf", "b.xdf"))
        x = self.file("x.bin", image("43X00101", put=PUT))
        out = self.ok("diff", self.bin, x, "--xdf", a, "--xdf-is", "430069", "--xdf-b", b, "--xdf-b-is", "43X001")
        self.assertNotIn("note:", out)
        self.refused("made for 430069", "diff", self.bin, x, "--xdf", a, "--xdf-is", "430069",
                     "--xdf-b", b, "--xdf-b-is", "430069")

    def test_other_version_needs_its_definition(self):
        self.refused("give its definition with --xdf-b", "diff", self.bin, self.file("x.bin", image("43X00101")), "--xdf", self.xdf)


    def test_axis_that_cannot_be_read_does_not_stop_diff_and_check(self):
        items = [entry("ldpm_n_1", 0x100, 3, uid=1, flags=4), *ITEMS[1:]]
        x = self.file("axis.xdf", xdf(items))
        out = self.ok("diff", self.bin, self.other((0x70140, b"\xC9")), "--xdf", x)
        self.assertIn("c_n_max", out)
        code, out = self.run_tool("check", self.bin, "--xdf", x)
        self.assertNotEqual(code, 2, out)
        self.assertIn("axis ldpm_n_1: type flags", out)


class VersionDiffTest(ToolCase):
    """Two definitions of other software: names match, addresses and scales differ."""

    def diff(self, a_items, b_items, a_put, b_put, *args) -> str:
        a = self.file("a.bin", image(put=[(0x70000 + at, raw) for at, raw in a_put]))
        b = self.file("b.bin", image("43X00101", put=[(0x70000 + at, raw) for at, raw in b_put]))
        return self.ok("diff", a, b, "--xdf", self.file("a.xdf", xdf(a_items)), "--xdf-b",
                       self.file("b.xdf", xdf(b_items, title="MS43X001", lsb=1)), *args)

    def test_equal_at_another_address(self):
        out = self.diff([entry("ip_a", 0x100, 2)], [entry("ip_a [No Translation]", 0x200, 1, 2)], [(0x100, b"\1\2")],
                        [(0x200, b"\1\2")])
        self.assertIn("1 names in both definitions; 1 equal", out)
        self.assertNotIn("DIFFER", out)

    def test_raw_equal_physical_differs(self):
        out = self.diff([entry("ip_dead", 0x100, eq="0.042667*X", unit="ms")], [entry("ip_dead", 0x100, eq="0.032*X", unit="ms")],
                        [(0x100, b"\x68")], [(0x100, b"\x68")])
        self.assertIn("RAW EQUAL, PHYSICAL DIFFERS", out)
        self.assertIn("ip_dead: A 0.042667*X, B 0.032*X; one count is 0.75 times as much in B; e.g. raw 104 is 4.437 in A, "
                      "3.328 in B ms", out)
        self.assertNotIn("VALUES DIFFER", out)
        self.assertNotIn("PHYSICAL EQUAL", out)

    def test_same_stored_numbers_are_counted_and_the_other_meanings_listed(self):
        ax = [entry("ldp_n", 0x110, 2, uid=1, eq="32*X", unit="rpm")]

        def items(scale):
            return ax + [entry("ip_scale", 0x100, 2, eq=scale), entry("ip_axis", 0x104, 2, y=(1, "rpm")), entry("ip_same", 0x108, 2),
                         entry("ip_flat", 0x10C, 2)]
        put = [(0x100, b"\x50\x60"), (0x104, b"\1\2"), (0x108, b"\3\4"), (0x110, b"\x10\x20")]
        out = self.diff(items("5*X"), items("7*X"), put, [*put[:3], (0x110, b"\x10\x30")])
        self.assertIn("tables with the same stored numbers: 3 (and 1 flat ones). Not a proof of copying", out)
        self.assertRegex(out, r"of these, 2 have another scale or other axis points.*\n\s+ip_scale \(scale\), ip_axis \(axis\)\n")

    def test_physical_equal_scale_differs(self):
        out = self.diff([entry("ldp_maf", 0x100, 2, eq="5*X")], [entry("ldp_maf", 0x100, 2, eq="10*X")], [(0x100, b"\x0A\x0B")],
                        [(0x100, b"\x05\x05")])          # 55 can only be stored as 50 or 60
        self.assertIn("PHYSICAL EQUAL, SCALE DIFFERS", out)
        self.assertRegex(out, r"A 5\*X, B 10\*X; one count is 2 times as much in B: 1\n\s+ldp_maf")
        self.assertNotIn("VALUES DIFFER", out)
        self.assertNotIn("RAW EQUAL", out)

    def test_another_width_is_a_scale(self):
        out = self.diff([entry("c_n", 0x100, bits=16, eq="X")], [entry("c_n", 0x100, eq="32*X")], [(0x100, b"\x40\x01")],
                        [(0x100, b"\x0A")])
        self.assertIn("stored as unsigned 16-bit and unsigned 8-bit: 1", out)

    def test_values_differ(self):
        out = self.diff([entry("c_n", 0x100, eq="32*X", unit="rpm"), entry("c_m", 0x101, eq="5*X")],
                        [entry("c_n", 0x100, eq="32*X", unit="rpm"), entry("c_m", 0x101, eq="10*X")],
                        [(0x100, b"\x64\x0A")], [(0x100, b"\x65\x0A\x00")])
        self.assertIn("VALUES DIFFER: 1", out)
        self.assertIn("c_n: 3200 -> 3232 rpm", out)
        self.assertIn("RAW EQUAL, PHYSICAL DIFFERS", out)                   # c_m
        out = self.diff([entry("c_m", 0x101, eq="5*X")], [entry("c_m", 0x101, eq="10*X")], [(0x101, b"\x0A")], [(0x101, b"\x14")])
        self.assertIn("c_m: 50 -> 200\n    the equations differ too: A 5*X, B 10*X", out)

    def test_rounded_coefficients_are_one_scale(self):
        out = self.diff([entry("c_a", 0x100, eq="0.00024414063*X", bits=16)], [entry("c_a", 0x100, eq="0.000244 * X", bits=16)],
                        [(0x100, b"\x00\x14")], [(0x100, b"\x00\x14")])
        self.assertIn("1 equal", out)

    def test_pressure_units(self):
        out = self.diff([entry("c_p", 0x100, eq="10*X", unit="hPa")], [entry("c_p", 0x100, eq="X", unit="kPa")],
                        [(0x100, b"\x64")], [(0x100, b"\x64")])
        self.assertIn("1 equal", out)
        self.assertIn("c_p: kPa in B converted to hPa", out)

    def test_axes_shapes_names(self):
        ax = [entry("ldp_n", 0x110, 2, uid=1, eq="32*X", unit="rpm")]
        a = ax + [entry("ip_a", 0x100, 2, y=(1, "rpm")), entry("ip_s", 0x104, 2, 2), entry("c_a", 0x108), entry("c_d", 0x109, uid=77),
                  entry("c_d", 0x10A, uid=78)]
        b = ax + [entry("ip_a", 0x100, 2, y=(1, "rpm")), entry("ip_s", 0x104, 2, 3), entry("c_b", 0x120), entry("c_d", 0x10B)]
        out = self.diff(a, b, [(0x100, b"\1\2"), (0x110, b"\x10\x20")], [(0x100, b"\1\2"), (0x110, b"\x10\x30")], "--missing")
        self.assertIn("axis points more than one count apart: 1\n  ip_a: y axis differs at 1 of 2 points, first y1: 1024 against "
                      "1536 rpm", out)
        self.assertIn("ip_s: 2x2 against 2x3", out)
        self.assertIn("c_d: A 0x70109, 0x7010A; B 0x7010B", out)
        self.assertRegex(out, r"only in the definition of A: 1\n\s+c_a\n")
        self.assertRegex(out, r"only in the definition of B: 1\n\s+c_b\n")

    def test_only_the_own_bits_of_a_flag_count(self):
        a = [entry("lv_a", 0x100, mask=1), entry("lv_b", 0x100, mask=2)]
        out = self.diff(a, a, [(0x100, b"\1")], [(0x100, b"\3")])
        self.assertIn("VALUES DIFFER: 1", out)
        self.assertIn("lv_b: 0 -> 1", out)
        self.assertNotIn("lv_a:", out)
        # another mask for the same name: equal bytes, other value
        out = self.diff([entry("lv_a", 0x100, mask=1)], [entry("lv_a", 0x100, mask=2)], [(0x100, b"\1")], [(0x100, b"\1")])
        self.assertIn("lv_a: 1 -> 0", out)


class ApplyTest(ToolCase):
    def changes(self, changes, **more) -> str:
        return self.file("c.json", json.dumps({"title": "Test", "changes": changes, **more}))

    def apply(self, *changes, args=()) -> tuple:
        out = self.dir / "out.bin"
        if out.exists():
            out.unlink()
        text = self.ok("apply", self.bin, self.changes(list(changes)), "--xdf", self.xdf, "-o", out, *args)
        return text, out.read_bytes()

    def refuse(self, part: str, *changes) -> None:
        out = self.dir / "no.bin"
        self.refused(part, "apply", self.bin, self.changes(list(changes)), "--xdf", self.xdf, "-o", out)
        self.assertFalse(out.exists())

    def test_values_rounding_and_checksum(self):
        before = Path(self.bin).read_bytes()
        text, new = self.apply({"name": "c_n_max", "value": 6810, "reason": "built engine"},
                               {"name": "ip_ti__n__maf", "cells": [{"row": 2, "col": 1, "value": 6.234}]})
        self.assertIn("old 6400, requested 6810, stored 6816 (raw 200 -> 213, rounded by +6)", text)
        self.assertIn("reason: built engine", text)
        self.assertIn("r2 c1 (6400 rpm, 200 mg/stk): old 6, requested 6.234, stored 6.23 (raw 600 -> 623, rounded by -0.004)", text)
        self.assertRegex(text, r"calibration CRC-16 at 0x73FE0: 0x\w{4} -> 0x\w{4}")
        self.assertIn("calibration monitor sum at 0x72FFC: 0x", text)
        self.assertEqual({i for i in range(len(new)) if new[i] != before[i]} - {0x73FE0, 0x73FE1}, {0x70140, 0x7012A})
        self.assertNotIn(False, [c.ok for c in md.checksums(md.image_from_bytes(new, "f"))])
        self.assertEqual(Path(self.bin).read_bytes(), before)

    def test_shared_axis_lists_every_map(self):
        text, _ = self.apply({"name": "ldpm_n_1", "cells": [{"row": 2, "col": 0, "value": 7008}]})
        self.assertRegex(text, r"AXIS of 2 items: their cells keep their values.*\n\s+ip_ti__n__maf, ip_iga__n\n")
        text, _ = self.apply({"name": "ldpm_n_1", "cells": [{"row": 0, "col": 0, "value": 5000}]})
        self.assertIn("no longer runs in one direction", text)

    # -- a wrong definition that carries the right ID

    def test_extended_load_definition_on_a_normal_file_and_the_reverse(self):
        c, out = self.changes([{"name": "c_maf_lam_dly_p_max", "value": 600}]), self.dir / "n.bin"
        for stored, factor, part in ((0.0212, 0.0424, "read twice the value every stock file has"),
                                     (0.0424, 0.0212, "read half the value every stock file has")):
            marks, put = load_marks(factor, stored)
            b, d = self.file("m.bin", image(put=put)), self.file("m.xdf", xdf(marks))
            with self.subTest(part):
                text = self.refused(part, "apply", b, c, "--xdf", d, "-o", out)
                self.assertIn("Nothing was written", text)
                self.assertFalse(out.exists())
                self.assertIn(f"WARNING: 8 of 8 load thresholds {part}", self.ok("show", b, "--xdf", d, "c_maf_iga_pas"))
                self.assertIn(part, self.ok("info", b, "--xdf", d))
                self.assertIn("WARNING", self.ok("apply", b, c, "--xdf", d, "--xdf-is", "430069", "-o", out))
                out.unlink()

    # -- items that share bytes

    def overlapping(self, *items) -> str:
        return self.file("s.xdf", xdf([*ITEMS, *items]))

    def test_item_with_the_address_of_another_table_is_refused(self):
        self.xdf = self.overlapping(entry("id_maf_tab__v_maf", 0x200, 4), entry("id_maf_tab__v_1__v_2", 0x200, 2, 2),
                                    entry("id_saf_tab__v_saf", 0x200, 4), entry("id_saf_tab__v_1__v_2", 0x210, 2, 2))
        cell = [{"row": 1, "col": 0, "value": 9}]
        part = "the address of id_maf_tab__v_maf, so these are the bytes of that table; use id_saf_tab__v_1__v_2 at 0x70210"
        self.refuse(part, {"name": "id_saf_tab__v_saf", "cells": cell})
        self.assertIn(part, self.ok("show", self.bin, "--xdf", self.xdf, "id_saf_tab__v_saf"))
        self.assertIn(part, self.ok("explain", "--xdf", self.xdf, "id_saf_tab__v_saf"))
        text, new = self.apply({"name": "id_maf_tab__v_maf", "cells": cell})
        self.assertEqual(new[0x70201], 9)
        self.assertIn("other views of the same bytes: id_maf_tab__v_1__v_2", text)
        self.assertIn("id_saf_tab__v_1__v_2, is unchanged by this edit", text)
        self.assertNotIn("WARNING", text)

    def test_change_of_another_item_is_shown_with_its_values(self):
        self.xdf = self.overlapping(entry("c_wide", 0x200, bits=16), entry("c_byte", 0x201, eq="2*X", unit="V"),
                                    entry("c_far", 0x202), entry("ldp_odd", 0x201, 2, uid=0x900),
                                    entry("ip_on_odd", 0x210, 2, y=(0x900, "")))
        text, _ = self.apply({"name": "c_wide", "value": 0x0305})
        self.assertIn("WARNING: this also changed c_byte [V], 0 -> 6", text)
        self.assertRegex(text, r"AXIS of 1 item: .*\n\s+ip_on_odd")
        self.assertNotIn("c_far", text)
        text, _ = self.apply({"name": "c_wide", "value": 5})        # the byte of the other item stays 0
        self.assertNotIn("WARNING", text)

    def test_two_equations_for_one_table(self):
        self.xdf = self.overlapping(entry("id_m", 0x200, 2), entry("id_m (MAF Hack)", 0x200, 2, eq="2*X"))
        text, _ = self.apply({"name": "id_m (MAF Hack)", "cells": [{"row": 0, "col": 0, "value": 10}]})
        self.assertIn("another equation for the same bytes: id_m, r0 c0: 0 -> 5. Only the one that fits the program", text)

    def test_overlapping_items_in_one_changes_file(self):
        self.xdf = self.overlapping(entry("c_wide", 0x200, bits=16), entry("c_byte", 0x201))
        self.refuse("already set by c_wide", {"name": "c_wide", "value": 5}, {"name": "c_byte", "value": 1})

    def test_signed_and_big_endian_values(self):
        self.xdf = self.overlapping(entry("c_s", 0x200, bits=16, flags=3, eq="0.5*X"), entry("c_b", 0x202, bits=16, flags=0),
                                    entry("c_n", 0x204, flags=3, eq="-0.75*X+48"), entry("c_l", 0x206, bits=32, flags=3))
        _, new = self.apply({"name": "c_s", "value": -1.1}, {"name": "c_b", "value": 258}, {"name": "c_n", "value": 60},
                            {"name": "c_l", "value": -2})
        self.assertEqual(new[0x70200:0x7020A], b"\xFE\xFF\x01\x02\xF0\x00\xFE\xFF\xFF\xFF")
        self.refuse("outside what the bytes can hold (-16384 .. 16383.5)", {"name": "c_s", "value": 16384})

    # -- what the output says

    def test_output_names_input_definition_and_counts(self):
        text, _ = self.apply({"name": "c_n_max", "value": 6400}, {"name": "k_dtc_cs", "value": 9})
        self.assertIn(f"from {self.bin} (430069, 512K full) with full.xdf", text)
        self.assertIn("2 values requested, 1 changed; 1 already stored that way", text)
        self.assertIn("program area unchanged; its checksums match", text)

    def test_small_numbers_are_not_shown_as_zero(self):
        self.xdf = self.overlapping(entry("c_t", 0x200, bits=32, eq="0.0000003*X"))
        text, _ = self.apply({"name": "c_t", "value": 0.0000006})
        self.assertIn("requested 6e-07, stored 0.0000006", text)
        self.refuse("-1e-05 is outside what the bytes can hold", {"name": "c_t", "value": -0.00001})

    def test_checksums_that_were_wrong_before(self):
        data = bytearray(Path(self.bin).read_bytes())
        data[0x7F000] ^= 1
        data[0x50080] ^= 1
        self.bin = self.file("w.bin", bytes(data))
        text, new = self.apply({"name": "c_n_max", "value": 6432})
        self.assertIn("the input file already had a wrong calibration checksum", text)
        self.assertRegex(text, r"program area unchanged:\n(.*\n)?  program CRC-16 at 0x6FDE0: was already WRONG in the input .*, NOT corrected")
        self.assertNotIn("its checksums match", text)
        state = {c.name: c.ok for c in md.checksums(md.image_from_bytes(new, "f"))}
        self.assertEqual((state["calibration CRC-16"], state["program CRC-16"]), (True, False))

    def test_mismatch_of_unverified_software_is_not_called_wrong(self):
        self.bin = self.file("56.bin", image("43005601", put=[*PUT, (0x50080, b"\1"), (0x7F000, b"\1")], sealed=False))
        self.xdf = self.file("56.xdf", xdf(ITEMS, title="MS430056"))
        text, _ = self.apply({"name": "c_n_max", "value": 6432})
        self.assertRegex(text, r"calibration CRC-16 at 0x73FE0: NOT corrected: not verified for 430056")
        self.assertRegex(text, r"program CRC-16 at 0x6FDE0: does not match, but the calculation is not verified for 430056")
        self.assertNotIn("already", text)

    def test_patchlist_definition(self):
        self.xdf = self.file("p.xdf", xdf(ITEMS, extra="<XDFPATCH />"))
        self.assertIn("works only when the patch is in the program area", self.apply({"name": "k_dtc_cs", "value": 9})[0])

    def test_wrong_address_after_the_name(self):
        self.refuse("c_n_max is at 0x70140 in this definition, not at 0x140", {"name": "c_n_max@0x140", "value": 6432})

    def test_swapped_row_and_column(self):
        self.refuse("rows 0..2 are the y axis ldpm_n_1, cols 0..1 the x axis ldp_maf__ip_ti",
                    {"name": "ip_ti__n__maf", "cells": [{"row": 1, "col": 2, "value": 1}]})

    # -- writing

    def test_a_failed_write_leaves_no_file(self):
        c, out = self.changes([{"name": "c_n_max", "value": 6432}]), self.dir / "n.bin"
        before = sorted(os.listdir(self.dir))
        for error, code in ((OSError(28, "No space left on device"), 2), (KeyboardInterrupt(), 130)):
            with self.subTest(code), mock.patch.object(tool.os, "fsync", side_effect=error):
                got, text = self.run_tool("apply", self.bin, c, "--xdf", self.xdf, "-o", out)
                self.assertEqual(got, code, text)
                self.assertNotIn("wrote", text)
                self.assertEqual(sorted(os.listdir(self.dir)), before)

    def test_file_that_appears_while_writing_is_kept(self):
        out = self.dir / "n.bin"

        def appear(*_):
            out.write_bytes(b"other")
            raise OSError(1, "no hard links")
        for link in (appear, None):         # without and with hard links
            with self.subTest(link), mock.patch.object(tool.os, "link", side_effect=link, wraps=os.link):
                out.write_bytes(b"other")
                with self.assertRaises(FileExistsError):
                    tool.write_new(out, b"mine")
                self.assertEqual(out.read_bytes(), b"other")
        with mock.patch.object(tool.os, "link", side_effect=OSError(1, "no hard links")):
            tool.write_new(self.dir / "new.bin", b"mine")
        self.assertEqual((self.dir / "new.bin").read_bytes(), b"mine")
        self.assertFalse(list(self.dir.glob(".*.part")))

    def test_flag_changes_one_bit(self):
        _, new = self.apply({"name": "c_conf", "value": 1})
        self.assertEqual(new[0x70141], 0x85)

    def test_two_flags_of_one_byte_are_not_each_others_side_effect(self):
        self.xdf = self.overlapping(entry("c_flag_a", 0x220, mask=1), entry("c_flag_b", 0x220, mask=2))
        text, _ = self.apply({"name": "c_flag_a", "value": 0}, {"name": "c_flag_b", "value": 1})
        self.assertIn("2 values requested, 1 changed", text)
        self.assertNotIn("WARNING", text)

    def test_equation_uses_the_new_linked_value(self):
        text, new = self.apply({"name": "ip_af", "cells": [{"row": 0, "col": 0, "value": 9}]}, {"name": "c_stoich", "value": 9})
        self.assertEqual(new[0x70142:0x70144], bytes((90, 100)))
        self.assertIn("part of the equation of ip_af", text)

    def test_linked_items_are_looked_up_once(self):
        """Asking for the users of an item again for each cell made large changes files slow."""
        cells = [{"row": r, "col": c, "value": 1} for r in range(3) for c in range(2)]
        with mock.patch.object(md.Defs, "link_users", autospec=True, side_effect=md.Defs.link_users) as asked:
            self.apply({"name": "ip_ti__n__maf", "cells": cells})
        self.assertEqual(asked.call_count, 1)       # the report, once for the item

    def test_bare_name_and_address(self):
        _, new = self.apply({"name": "k_dtc_cs", "value": 7}, {"name": "c_vs_max", "value": 8}, {"name": "c_dup@0x70151", "value": 9})
        self.assertEqual(new[0x70150:0x70154], bytes((1, 9, 7, 8)))
        self.refuse("c_dup@0x70150 (Limits), c_dup@0x70151 (Fuel)", {"name": "c_dup", "value": 5})

    def test_refused_changes(self):
        cell = {"row": 0, "col": 0, "value": 1}
        for part, change in (("no item of this name", {"name": "c_n_maxx", "value": 1}), ("needs a \"name\"", {"name": " "}),
                             ("needs a \"name\"", 5), ("outside the range 0 .. 7000", {"name": "c_n_max", "value": 7500}),
                             ("outside what the bytes can hold", {"name": "c_n_max", "value": 9000}),
                             ("a 3x2 table; give \"cells\"", {"name": "ip_ti__n__maf", "value": 1}),
                             ("outside the 3x2 table", {"name": "ip_ti__n__maf", "cells": [{**cell, "row": 3}]}),
                             ("whole numbers", {"name": "ip_ti__n__maf", "cells": [{**cell, "row": -0.5}]}),
                             ("exactly row, col and value", {"name": "ip_ti__n__maf", "cells": [{"row": 0}]}),
                             ("must be a list", {"name": "ip_ti__n__maf", "cells": []}),
                             ("must be a number", {"name": "c_n_max", "value": "6000"}),
                             ("must be a number", {"name": "c_n_max", "value": True}),
                             ("either \"value\" or \"cells\"", {"name": "c_n_max"}), ("unknown keys", {"name": "c_n_max", "val": 1}),
                             ("must be 0 or 1", {"name": "c_conf", "value": 2}),
                             ("must be 0 or 1", {"name": "c_conf", "value": "1"}), ("must be 0 or 1", {"name": "c_conf", "value": []}), ("a checksum", {"name": "lc_cks", "value": 1})):
            with self.subTest(part):
                self.refuse(part, change)
        self.refuse("already set by", {"name": "c_n_max", "value": 6400}, {"name": "c_n_max", "value": 6432})

    def test_refused_json(self):
        for text, part in (("{", "not valid JSON"), ("[]", "needs {"), ('{"changes": []}', "at least one"),
                           ('{"changes": [{"name": "c_n_max", "value": NaN}]}', "NaN is not allowed"),
                           ('{"changes": [{"name": "c_n_max", "value": 1e999}]}', "must be finite"),
                           ('{"changes": [{"name": "a", "name": "b"}]}', "occurs twice"), ('{"changes": [1], "x": 1}', "unknown keys")):
            with self.subTest(part):
                self.refused(part, "apply", self.bin, self.file("j.json", text), "--xdf", self.xdf, "-o", self.dir / "n.bin")

    def test_ignore_limits(self):
        text, new = self.apply({"name": "c_n_max", "value": 7520}, args=["--ignore-limits"])
        self.assertEqual(new[0x70140], 235)
        self.assertIn("c_n_max: 7520 is outside the range 0 .. 7000 written in the definition; written because of", text)

    def test_never_overwrites(self):
        c = self.changes([{"name": "c_n_max", "value": 6432}])
        before = Path(self.bin).read_bytes()
        self.refused("never overwrites", "apply", self.bin, c, "--xdf", self.xdf, "-o", self.bin)
        self.assertEqual(Path(self.bin).read_bytes(), before)
        dangling = self.dir / "d.bin"
        os.symlink(self.dir / "target.bin", dangling)
        os.link(self.bin, self.dir / "same.bin")
        self.refused("never overwrites", "apply", self.bin, c, "--xdf", self.xdf, "-o", self.dir / "same.bin")
        self.refused("never overwrites", "apply", self.bin, c, "--xdf", self.xdf, "-o", dangling)
        self.assertFalse((self.dir / "target.bin").exists())
        self.refused("must end in .bin", "apply", self.bin, c, "--xdf", self.xdf, "-o", self.dir / "x.xdf")

    def test_definition_must_match(self):
        c, out = self.changes([{"name": "c_n_max", "value": 6432}]), self.dir / "n.bin"
        for title, base, part in (("MS430056", 0x70000, "made for 430056"), ("MS430069", 0, "made for a partial file"),
                                  ("mine", 0x70000, "add --xdf-is 430069")):
            self.refused(part, "apply", self.bin, c, "--xdf", self.file("o.xdf", xdf(ITEMS, title=title, base=base)), "-o", out)
        mixed = self.file("m.bin", image(prog="430056", put=PUT))
        self.refused("program area is 430056", "apply", mixed, c, "--xdf", self.xdf, "-o", out)
        self.assertFalse(out.exists())

    def test_partial_gives_the_same_calibration(self):
        c = self.changes([{"name": "c_n_max", "value": 6432}])
        part, d = self.file("p.bin", image(put=PUT)[0x70000:]), self.file("64.xdf", xdf(ITEMS, base=0))
        self.ok("apply", self.bin, c, "--xdf", self.xdf, "-o", self.dir / "1.bin")
        text = self.ok("apply", part, c, "--xdf", d, "-o", self.dir / "2.bin")
        self.assertIn("holds no program area", text)
        self.assertEqual((self.dir / "1.bin").read_bytes()[0x70000:], (self.dir / "2.bin").read_bytes())

    def test_sum_that_cannot_be_calculated_is_left_and_named(self):
        part = self.file("p.bin", image("43005601", put=PUT)[0x70000:])
        d = self.file("56.xdf", xdf(ITEMS, base=0, title="MS430056"))
        text = self.ok("apply", part, self.changes([{"name": "c_n_max", "value": 6432}]), "--xdf", d, "-o", self.dir / "2.bin")
        self.assertRegex(text, r"calibration monitor sum at 0x2FFC: NOT corrected: .*430056 are not known.*MS4x Flasher")


# --------------------------------------------------------------------------- check


class Car:
    """A small consistent calibration. set() changes values, data() gives the file."""

    def __init__(self, software="430069"):
        self.items, self.values, self.scale = [], {}, {}
        self.at, self.software = 0x100, software

    def add(self, name, values, factor=1.0, unit="", rows=0, cols=1, x=None, y=None) -> None:
        rows = rows or len(values) // cols
        uid = 0x1000 + len(self.items)
        self.items.append(entry(name, self.at, rows, cols, bits=16, eq=f"{factor}*X", unit=unit, uid=uid,
                                x=x and (self.scale[x][2], ""), y=y and (self.scale[y][2], "")))
        self.scale[name] = (self.at, factor, uid)
        self.values[name] = list(values)
        self.at += 2 * len(values)

    def data(self) -> bytes:
        put = [(0x70000 + self.scale[n][0], struct.pack(f"<{len(v)}H", *(round(x / self.scale[n][1]) for x in v)))
               for n, v in self.values.items()]
        return image(self.software + "01", put=put)


def stock() -> Car:
    c = Car()
    rpm, load, press = (800, 2000, 4000, 6500), (100, 200, 400, 600), (300, 600, 1013, 1200)
    for name, values, unit in (("ldpm_n", rpm, "rpm"), ("ldpm_maf", load, "mg/stk"), ("ldpm_map", press, "hPa")):
        c.add(name, values, unit=unit)
    for k in range(1, 9):
        c.add(f"ip_maf_vo_{k}__map__n", [p / 2 for p in press for _ in rpm], 0.1, "mg/stk", cols=4, x="ldpm_n", y="ldpm_map")
    ti = [m * 0.02 for _ in rpm for m in load]
    for name in ("ip_ti_tco_2_pl_ivvt_1", "ip_ti_tco_2_pl_ivvt_2", "ip_ti_tco_1_pl_ivvt_1", "ip_ti_tco_1_pl_ivvt_2", "ip_tib"):
        c.add(f"{name}__n__maf", ti, 0.005, "ms", cols=4, x="ldpm_maf", y="ldpm_n")
    c.add("ip_iga_ron_98_pl_ivvt__n__maf", [20] * 16, 0.375, "°CRK", cols=4, x="ldpm_maf", y="ldpm_n")
    c.add("ip_ti_fl__n", [0.1] * 4, 0.01)
    for tag in ("mt", "at"):
        c.add(f"id_n_max_{tag}__gear", [6496] * 6, 32, "rpm")
        c.add(f"id_n_max_max_{tag}__gear", [6592] * 6, 32, "rpm")
    for side, ini in (("in", 126), ("ex", 80)):
        c.add(f"c_cam_ini_{side}", [ini], 0.375, "°CRK")
        c.add(f"c_cam_adj_rng_max_{side}", [40], 0.375, "°CRK")
    c.add("ip_cam_sp_tco_2_in_pl__n__maf_iv", [126, 90, 100, 120], 0.375, "°CRK")
    c.add("ip_cam_sp_tco_2_ex_pl__n__maf_ex", [80, 90, 100, 120], 0.375, "°CRK")
    c.add("c_maf_min_diag", [5])
    c.add("c_maf_max_diag", [950])
    c.add("id_maf_tab__v_maf", [0, 100, 500, 1000], unit="kg/h")
    c.add("id_pvs_fl__n", [60, 65, 70, 75], unit="°PVS")
    for part in ("fac_is_ivvt", "fac_pl_ivvt", "fac_cam_sp_in_is", "fac_cam_sp_ex_is", "fac_cam_sp_in_pl", "fac_cam_sp_ex_pl"):
        c.add(f"ip_{part}__tco__tco_st", [1, 0.5, 0], 0.01)
    c.add("c_t_ti_as_1", [1], 0.001)
    return c


class CheckTest(ToolCase):
    def check(self, car: Car, *args, title="") -> tuple:
        d = self.file("k.xdf", xdf(car.items, title=title or "MS" + car.software))
        return self.run_tool("check", self.file("k.bin", car.data()), "--xdf", d, *args)

    def finds(self, *parts, **values) -> None:
        car = stock()
        for name, v in values.items():
            self.assertIn(name, car.values)
            car.values[name] = v if isinstance(v, list) else [v]
        code, out = self.check(car)
        self.assertEqual(code, 1, out)
        self.assertEqual(out.count("CONTRADICTION:"), 1, out)
        for p in parts:
            self.assertIn(p, out)

    def test_consistent_file(self):
        code, out = self.check(stock())
        self.assertEqual(code, 0, out)
        self.assertIn("0 contradictions, 0 notes", out)
        self.assertNotIn("not checked", out)

    def test_axis_direction(self):
        self.finds("axis ldpm_map changes direction: point 2: 600 then 500 hPa", "ip_maf_vo_1__map__n",
                   ldpm_map=[300, 600, 500, 1200])

    def test_dead_axis_on_the_bytes_of_a_used_one(self):
        """MS43X001: no map uses ldpm_map_1, its bytes belong to the flex fuel axis ldp_ff__v_ff."""
        car = stock()
        car.items += [entry("ldp_ff__v_ff", 0x801, 8, uid=0x900, unit="V"), entry("ip_ff__v_ff", 0x820, 8, y=(0x900, "V")),
                      entry("ldpm_map_1", 0x802, 4, bits=16, uid=0x901, unit="kPa")]
        d = self.file("k.xdf", xdf(car.items))
        for raw, code, part in ((bytes((10, 20, 30, 40, 50, 60, 70, 80, 0, 0)), 0, "0 contradictions"),
                                (bytes((10, 20, 30, 25, 50, 60, 70, 80, 0, 0)), 1, "axis ldp_ff__v_ff changes direction")):
            data = bytearray(car.data())
            data[0x70801:0x7080B] = raw
            got, out = self.run_tool("check", self.file("k.bin", bytes(data)), "--xdf", d, "--no-checksums")
            with self.subTest(part):
                self.assertEqual(got, code, out)
                self.assertIn(part, out)
                self.assertNotIn("ldpm_map_1", out)

    def test_limiter_order(self):
        self.finds("manual: soft limiter id_n_max_mt__gear above hard limiter", "point 5: 6720 > 6592 rpm",
                   id_n_max_mt__gear=[6496] * 5 + [6720])
        car = stock()
        car.values["id_n_max_at__gear"][0] = 6592
        code, out = self.check(car)
        self.assertEqual(code, 0)
        self.assertIn("note: automatic: soft and hard limiter equal at point 0", out)

    def test_speed_beyond_the_maps(self):
        code, out = self.check(self.raised(7008))
        self.assertEqual(code, 1)
        self.assertIn("last engine speed 6500 rpm, highest hard limiter 7008 rpm", out)

    @staticmethod
    def raised(rpm) -> Car:
        car = stock()
        car.values["id_n_max_max_mt__gear"] = [rpm] * 6
        return car

    def test_load_beyond_the_maps(self):
        car = stock()
        car.values["ip_maf_vo_3__map__n"] = [p * 0.7 for p in (300, 600, 1013, 1200) for _ in range(4)]
        code, out = self.check(car)
        self.assertEqual(code, 1)
        self.assertIn("load axis ldpm_maf ends at 600 mg/stk, but ip_maf_vo_3__map__n gives 709 mg/stk at 1013 hPa", out)

    def test_injection_time(self):
        self.finds("6500 rpm", "of 18.5 ms", "more than 90 % of the cycle", ip_ti_fl__n=[0.1, 0.1, 0.1, 0.7])

    def test_injection_time_with_an_unscaled_enrichment(self):
        """Some definitions give ip_ti_fl__n no equation: 0.1 then reads as a raw count."""
        car = stock()
        i = next(k for k, item in enumerate(car.items) if "ip_ti_fl__n" in item)
        car.items[i] = car.items[i].replace("0.01*X", "X")
        car.values["ip_ti_fl__n"] = [1.5] * 4       # stored as 150
        code, out = self.check(car)
        self.assertEqual(code, 0, out)
        self.assertIn("0 contradictions", out)
        self.assertIn("this XDF shows ip_ti_fl__n as raw numbers, not as a factor", out)

    def test_injector_scale(self):
        self.finds("ip_tib__n__maf (VANOS fault) is 0.75 times ip_ti_tco_2_pl_ivvt_1__n__maf",
                   ip_tib__n__maf=[m * 0.015 for _ in range(4) for m in (100, 200, 400, 600)])

    def test_vanos_range(self):
        self.finds("ip_cam_sp_tco_2_in_pl__n__maf_iv: 78 .. 126", "outside 85.875 .. 126",
                   ip_cam_sp_tco_2_in_pl__n__maf_iv=[126, 78, 100, 120])

    def test_airflow_thresholds(self):
        self.finds("not below c_maf_max_diag", c_maf_min_diag=960)
        self.finds("can never set", c_maf_max_diag=1100)
        self.finds("30 % of the end of the sensor curve", c_maf_max_diag=300)

    def test_full_load_pedal(self):
        self.finds("id_pvs_fl__n up to 88", id_pvs_fl__n=[60, 65, 70, 88])

    def test_map_reduction(self):
        self.finds("cold and warm maps are mixed", ip_fac_pl_ivvt__tco__tco_st=[1, 1, 1])
        car = stock()
        for n in car.values:
            if n.startswith("ip_fac_"):
                car.values[n] = [1, 1, 1]
        code, out = self.check(car)
        self.assertEqual(code, 0)
        self.assertIn("map reduction is active", out)

    def test_clipped_cells(self):
        car = stock()
        car.values["ip_iga_ron_98_pl_ivvt__n__maf"][3] = 65535 * 0.375
        code, out = self.check(car)
        self.assertEqual(code, 1)
        self.assertIn("ip_iga_ron_98_pl_ivvt__n__maf: 1 cell at 24575.625", out)

    def test_cylinder_factor_is_a_note(self):
        car = stock()
        car.values["c_t_ti_as_1"] = [1.05]
        code, out = self.check(car)
        self.assertEqual(code, 0)
        self.assertIn("note: c_t_ti_as_1 = 1.05", out)

    def test_checksums(self):
        car = stock()
        data = bytearray(car.data())
        data[0x7F000] ^= 1
        b, d = self.file("k.bin", bytes(data)), self.file("k.xdf", xdf(car.items))
        code, out = self.run_tool("check", b, "--xdf", d)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"calibration CRC-16 at 0x73FE0: stored 0x\w+, calculated 0x\w+")
        code, out = self.run_tool("check", b, "--xdf", d, "--no-checksums")
        self.assertEqual(code, 0)
        self.assertIn("not checked: checksums (--no-checksums)", out)

    def test_wrong_program_sum_is_not_promised_to_apply(self):
        data = bytearray(stock().data())
        data[0x50080] ^= 1
        _, out = self.run_tool("check", self.file("k.bin", bytes(data)), "--xdf", self.file("k.xdf", xdf(stock().items)))
        self.assertRegex(out, r"program CRC-16 at 0x6FDE0: .*apply does not touch the program area")

    def test_switched_off_checksums_are_notes(self):
        car = stock()
        d = self.file("k.xdf", xdf(car.items))
        monitor = [(0x70E07, b"\xA5")]
        crc = [(0x6FFB0, b"\xA8"), (0x63595, b"\x94"), (0x73FFE, b"\xFF\xFF")]
        for put, notes, bad in (([], 0, 2), (monitor, 1, 1), (monitor + crc, 2, 0), (crc, 1, 1), (monitor + crc[:2], 1, 1)):
            data = bytearray(car.data())
            for at, raw in put:
                data[at:at + len(raw)] = raw
            # correct the program CRC, then break both calibration sums
            for c in md.checksums(md.image_from_bytes(bytes(data), "f"), areas=("program",)):
                data[c.at:c.at + c.size] = c.calculated.to_bytes(c.size, "little")
            for c in md.checksums(md.image_from_bytes(bytes(data), "f"), areas=("calibration",)):
                data[c.at:c.at + c.size] = (c.calculated ^ 1).to_bytes(c.size, "little")
            with self.subTest(put=put):
                b = self.file("k.bin", bytes(data))
                code, out = self.run_tool("check", b, "--xdf", d)
                self.assertEqual((code, out.count("CONTRADICTION:"), out.count("The ECU does not check it")),
                                 (int(bad > 0), bad, notes), out)
                self.assertEqual(self.ok("info", b).count("is not checked by the ECU"), notes)

    # -- rules from the blind tests

    @staticmethod
    def with_items(*items) -> Car:
        car = stock()
        for name, values, *kw in items:
            car.add(name, values, **(kw[0] if kw else {}))
        return car

    def found(self, car: Car, level: str, *parts, title="") -> str:
        code, out = self.check(car, "--no-checksums", title=title)
        self.assertEqual(code, int(level == "CONTRADICTION"), out)
        self.assertEqual(out.count(f"{level}:"), 1, out)
        for p in parts:
            self.assertIn(p, out)
        return out

    def flat(self, name, values, *more) -> Car:
        car = self.with_items((name, values), *more)
        i = list(car.scale).index(name)
        car.items[i] = car.items[i].replace('category="1"', 'category="4"')
        return car

    def test_flat_sensor_curve(self):
        """categories: 4 is 'Sensor Definitions' here."""
        def run(car, level, *parts):
            d = self.file("s.xdf", xdf(car.items, title="MS" + car.software,
                                       categories=("Limits", "Axis", "Fuel", "Sensor Definitions")))
            code, out = self.run_tool("check", self.file("s.bin", car.data()), "--xdf", d, "--no-checksums")
            self.assertEqual((code, out.count("CONTRADICTION:"), out.count("note:")), {"": (0, 0, 0), "bad": (1, 1, 0),
                             "note": (0, 0, 1)}[level], out)
            for p in parts:
                self.assertIn(p, out)
        run(self.flat("ip_tco_raw__v", [20] * 7 + [21]), "")
        run(self.flat("ip_tco_raw__v", [20] * 8), "bad", "sensor curve ip_tco_raw__v: all 8 cells are 20")
        run(self.flat("ip_teg__v", [0] * 8), "note", "right only when this sensor is not used")
        run(self.flat("id_map_tab__v", [0] * 8), "bad")
        for name, notes in (("id_map_tab__v", (1, 2)), ("id_maf_tab__v", (0, 2))):       # 2 is alpha-N: neither sensor
            for load in range(3):
                run(self.flat(name, [0] * 8, ("c_conf_load", [load])), "note" if load in notes else "bad")
        # the secondary air item on the address of the main table is named as the likely cause, once
        car = self.flat("id_maf_x__v", [0] * 8)
        at = car.scale["id_maf_x__v"][0]
        for name, where in (("id_maf_x__v_1", at), ("id_saf_x__v", at), ("id_saf_x__v_1", 0x900)):
            car.items.append(entry(name, where, 8, bits=16, category=4, uid=0x2000 + len(car.items)))
        data = image(put=[*[(0x70000 + a, struct.pack(f"<{len(car.values[n])}H", *(round(x / f) for x in car.values[n])))
                            for n, (a, f, _) in car.scale.items()], (0x70900, bytes(range(16)))])
        car.data = lambda: data
        run(car, "bad", "Likely cause: id_saf_x__v was edited", "the table it means is id_saf_x__v_1")

    def test_torque_limit_above_its_monitor_copies(self):
        def car(main, mon, mon2):
            return self.with_items(("ldp_a", [0, 10]), ("ldp_b", [1000, 4000]), *(
                (n, v, {"factor": f, "cols": 2, "x": "ldp_a", "y": "ldp_b", "unit": "Nm"}) for n, v, f in (
                    ("ip_tq_max__n__pvs_cor_rpl", main, 1), ("ip_tq_max_mon", mon, 2), ("ip_tq_max_mon2", mon2, 2))))
        same = [226, 400, 60, 400]
        self.assertEqual(self.check(car([225, 400, 59, 400], same, same))[0], 0)
        self.found(car([510] * 4, same, [510] * 4), "CONTRADICTION", "above its monitor copy ip_tq_max_mon (largest gap 510 "
                   "against 60 Nm, 4 of 4 cells)")
        self.found(self.with_items(("c_tq_stnd", [450]), ("c_tqi_stnd_mon", [400], {"factor": 2})), "CONTRADICTION",
                   "c_tq_stnd is above its monitor copy c_tqi_stnd_mon")

    def test_catalyst_protection_half_off(self):
        def car(load, load_ron, temp, temp_ron):
            return self.with_items(*((n, [v] * 4) for n, v in (
                ("ip_maf_min_cop__n__iga_dif", load), ("ip_maf_min_cop_ron__n__iga_dif", load_ron),
                ("ip_temp_sub_cat_min_cop__iga_dif", temp), ("ip_temp_sub_cat_min_cop_ron__iga", temp_ron))))
        for values in ((900, 900, 839, 839), (1389, 1389, 987, 987), (2778, 2778, 987, 987)):
            self.assertIn("0 contradictions, 0 notes", self.check(car(*values), "--no-checksums")[1])
        self.found(car(1389, 900, 839, 839), "CONTRADICTION", "switched off in ip_maf_min_cop__n__iga_dif but still active in "
                   "ip_maf_min_cop_ron__n__iga_dif, ip_temp_sub_cat_min_cop__iga_dif")
        self.found(car(1389, 1389, 839, 839), "note", "[assumed: whether one kind")

    def test_full_load_fuel_pasted_from_ms43(self):
        def run(values):
            raw = bytes(round(v / 0.0039) for v in values)
            b = self.file("42.bin", image("0110C601", put=[(0x48140, raw)]))
            d = self.file("42.xdf", xdf([entry("ip_ti_fl__n", 0x140, 1, 4, eq="0.0039*X")], title="0110C6", base=0x48000))
            return self.run_tool("check", b, "--xdf", d, "--no-checksums")
        self.assertEqual(run([0, 0.05, 0.1, 0.3])[0], 0)
        code, out = run([0.59, 0.6, 0.65, 0.73])
        self.assertEqual(code, 1)
        self.assertIn("ip_ti_fl__n 0.59 .. 0.73: full load asks for up to 73 % more fuel", out)
        self.assertIn("the same numbers are 0.09 .. 0.23: looks like a raw copy from an MS43 file", out)
        self.assertNotIn("raw copy", run([0.1, 0.2, 0.3, 0.5])[1])

    def test_overboost_and_copied_ve_rows(self):
        def car(cut, load, rows, count=5):
            c = Car("43X001")
            for name, v in (("c_map_max_diag", 220), ("c_ob_thr_ron98", cut), ("c_conf_load", load), ("c_conf_bc", 0),
                            ("c_abc_inc_load", count)):
                c.add(name, [v])
            c.add("ldp_map", [50, 100, 150, 200])
            c.add("ldp_n", [1000, 6000])
            c.add("ip_map_ve_1__map__n", rows, cols=2, x="ldp_n", y="ldp_map")
            return c
        good = [70, 80, 75, 85, 80, 90, 81, 90]
        self.assertEqual(self.check(car(200, 0, good))[0], 0)
        self.assertEqual(self.check(car(235, 1, good))[0], 0)      # MAF mode: the MAP limit is not the active one
        self.found(car(235, 0, good), "CONTRADICTION", "c_ob_thr_ron98 235 kPa is not below c_map_max_diag 220 kPa")
        self.found(car(200, 0, [70, 80] + [75, 85] * 3), "CONTRADICTION",
                   "ip_map_ve_1__map__n: 150 to 200 kPa (rows 2 to 3) repeat 100 kPa (row 1)")
        # without fault counting the ECU never leaves the sensor: only that is reported, not "the fault comes first"
        self.assertNotIn("overboost cut", self.found(car(235, 0, good, 0), "CONTRADICTION", "c_abc_inc_load = 0"))
        # in MAF mode a note, in alpha-N load still comes from the VE tables
        copied = [70, 80] + [75, 85] * 3
        self.found(car(200, 1, copied), "note", "repeat 100 kPa", "the MAF is the load input")
        self.found(car(200, 2, copied), "CONTRADICTION", "repeat 100 kPa")
        for rows in ([80] * 8, [70, 80] * 4):
            self.assertNotIn("never tuned", self.found(car(200, 0, rows), "CONTRADICTION", "every row is the same from 50 to "
                             "200 kPa, so the VE does not depend on MAP"))

    def test_other_program(self):
        code, out = self.run_tool("check", self.file("m.bin", image(prog="430056", put=PUT)), "--xdf", self.xdf)
        self.assertEqual(code, 1)
        self.assertIn("the program area is 430056, the calibration 430069", out)

    def test_items_that_are_missing_are_named(self):
        code, out = self.run_tool("check", self.bin, "--xdf", self.xdf)
        self.assertEqual(code, 0)
        self.assertIn("not checked: limiter order, manual: items not found", out)

    def test_custom_firmware(self):
        def car(curve="id_map_tab__v_saf", top=250, **values):
            c = Car("43X001")
            base = {"c_abc_inc_load": 5, "c_conf_lc": 1, "c_lc_n_max": 4000, "c_conf_bc": 2, "c_ob_thr_ron98": 200,
                    "c_map_min_diag": 10, "c_map_max_diag": 240, "c_conf_load": 0}
            for name, v in {**base, **values}.items():
                c.add(name, [v])
            c.add("id_n_max_mt__gear", [6500] * 6)
            c.add("ldp_map", [50, 250])
            c.add("ip_map_ve_1__map__n", [80, 90], y="ldp_map")
            c.add(curve, [20, top])
            c.add("ip_bc_map_req_ron98__gear__n", [150, 180])
            return c
        self.assertEqual(self.check(car())[0], 0)
        for part, values in (("c_abc_inc_load = 0", {"c_abc_inc_load": 0}), ("not below the soft limiter", {"c_lc_n_max": 6600}),
                             ("overboost cut c_ob_thr_ron98 at 170 kPa", {"c_ob_thr_ron98": 170}),
                             ("c_map_max_diag at 175 kPa", {"c_map_max_diag": 175}),
                             ("c_map_min_diag 240 is not below", {"c_map_min_diag": 240})):
            with self.subTest(part):
                code, out = self.check(car(**values))
                # a sensor limit of 175 kPa is below the request and below the overboost cut
                self.assertEqual((code, out.count("CONTRADICTION:")), (1, 1 + ("175" in part)), out)
                self.assertIn(part, out)
        # the two names of the curve in the MS43X001 definition
        for curve in ("id_map_tab__v_saf", "id_map_tab__v_map_1__v_map_2"):
            self.found(car(curve, 170), "CONTRADICTION", "boost request ron98 up to 180 kPa, the MAP sensor curve ends at 170 kPa")
        self.assertNotIn("sensor fault", self.found(car(c_map_max_diag=175, c_abc_inc_load=0), "CONTRADICTION", "c_abc_inc_load"))


class CommandLineTest(ToolCase):
    def test_help(self):
        code, out = self.run_tool("--help")
        self.assertEqual(code, 0)
        for name in ("info", "show", "explain", "search", "diff", "check", "apply"):
            self.assertIn(name, out)
            code, text = self.run_tool(name, "--help")
            self.assertEqual(code, 0)
            self.assertIn("example", text)

    def test_wrong_usage(self):
        for args in ((), ("show", self.bin), ("nothing",)):
            self.assertEqual(self.run_tool(*args)[0], 2)


if __name__ == "__main__":
    unittest.main()
