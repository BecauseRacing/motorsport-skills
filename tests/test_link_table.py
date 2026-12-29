"""Tests for link_table.py on synthetic .lte files."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_link_defs import FolderTest, ld, lte_text, run_tool  # noqa: E402  (sets the path of the scripts)
import link_table as tool  # noqa: E402

XS, YS = [500, 1000, 2000, 3000], [-80, -40, 0]
CELLS = [["40.0", 42, 44, 46], [50, 52, "54.5", 56], [60, 62, 64, 66]]


class TableTest(FolderTest):
    def setUp(self):
        super().setUp()
        self.table = self.file("fuel.lte", lte_text(XS, YS, CELLS, x_pad=18, y_pad=17))
        self.raw = self.table.read_bytes()

    def apply(self, *changes, out="new.lte", file=None, **top):
        js = self.file("c.json", json.dumps({"changes": list(changes), **top}))
        (self.dir / out).unlink(missing_ok=True)
        code, text, err = run_tool(tool, "apply", file or self.table, js, "-o", self.dir / out)
        self.assertEqual(self.table.read_bytes(), self.raw)      # the input never changes
        return code, text + err

    def new(self):
        return ld.read_lte(self.dir / "new.lte")

    def test_show_and_interp(self):
        code, text, _ = run_tool(tool, "show", self.table)
        self.assertEqual(code, 0)
        self.assertIn("4 columns x 3 rows, X Engine Speed [RPM], Y MGP [kPa]", text)
        self.assertIn("18 entries after the last X breakpoint 3000, 17 entries after the last Y breakpoint 0", text)
        self.assertIn("All columns and rows shown above are real", text)
        code, text, _ = run_tool(tool, "interp", self.table, "750", "--", "-60")
        self.assertTrue(text.startswith("46 at"), text)
        self.assertIn("held at the edge", run_tool(tool, "interp", self.table, 9000, 0)[1])
        self.assertEqual(run_tool(tool, "interp", self.table, 750)[0], 2)

    def test_apply_changes_only_what_is_asked(self):
        code, text = self.apply({"cells": [{"x": 2000, "y": -40, "scale_percent": 4, "old": 54.5}, {"row": 0, "col": 3, "add": 1}]})
        self.assertEqual(code, 0, text)
        want = self.raw.replace(b"54.5", b"56.7").replace(b"40.0,42,44,46", b"40.0,42,44,47")
        self.assertEqual((self.dir / "new.lte").read_bytes(), want)      # CRLF, order, '40.0' and filler kept
        self.assertIn("untested", text)

    def test_apply_reports_the_change_in_table_units_too(self):
        text = self.apply({"cells": [{"row": 0, "col": 0, "add": 20}, {"row": 0, "col": 1, "add": 21}]})[1]
        self.assertIn("2 cells changed by 20 to 21 in table units (+50.0 to +50.0%)", text)

    def test_fields_that_ve_adds_are_accepted(self):
        change = {"cells": [{"x": 2000, "y": -40, "add": 1}]}
        code, text = self.apply(change, verdict="CHANGE", why=["1 of 12"], need_second_visit=2, one_visit=1)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.apply(change, verdikt="CHANGE")[0], 2)

    def test_region_and_whole_table(self):
        self.apply({"region": {"x": [1000, 2000], "y": [-40, 0]}, "scale_percent": 10}, {"region": {}, "add": 1})
        self.assertEqual(self.new().cells, [[41, 43, 45, 47], [51, 58.2, 61, 57], [61, 69.2, 71.4, 67]])

    def test_new_axis_keeps_the_shape(self):
        code, text = self.apply({"set_x_axis": [500, 750, 1000, 1500, 2000, 3000, 4000], "interpolate": True})
        new = self.new()
        self.assertEqual((new.shape, new.x_len), ((3, 7), 22))
        old = ld.read_lte(self.table)
        for x in (500, 800, 1300, 2700):
            for y in YS:
                self.assertAlmostEqual(new.at(x, y), old.at(x, y), delta=0.06)
        self.assertIn("edge value", text)
        self.assertIn(b"4000,4000,4000", (self.dir / "new.lte").read_bytes())      # filler repeats the last value

    def test_axis_with_many_decimals(self):
        for keep_shape in (True, False):
            code, text = self.apply({"set_x_axis": [500, 4000 / 3, 2000, 3000], "interpolate": keep_shape},
                                    {"set_y_axis": [-60, -5 * 6.894757293168, 0], "interpolate": keep_shape})
            self.assertEqual(code, 0, text)
            self.assertEqual((self.new().xs[1], self.new().ys[1]), (1333.333333, -34.473786))

    def test_axis_without_interpolation_says_the_map_is_shifted(self):
        code, text = self.apply({"set_y_axis": [-60, -30, 0], "interpolate": False})
        self.assertIn("SHIFTED", text)
        self.assertEqual(self.new().cells, ld.read_lte(self.table).cells)

    def test_noise_of_other_cells_stays(self):
        path = self.file("d.lte", lte_text([8, 9, 10], [], [["20.000000949949", "8.90000042272732", "7.15000033960678"]],
                                           x_id=1081, y_id=0))
        code, text = self.apply({"cells": [{"x": 9, "scale_percent": 5}]}, file=path)
        self.assertEqual(code, 0, text)
        self.assertIn(b"20.000000949949,9.345,7.15000033960678", (self.dir / "new.lte").read_bytes())

    def test_second_apply_keeps_the_decimals_of_a_noisy_table(self):
        path = self.file("d.lte", lte_text([8, 9, 10], [], [["20.000000949949", "4.10000038146973", "3.6500001733657"]],
                                           x_id=1081, y_id=0))
        self.assertEqual(self.apply({"cells": [{"x": 9, "value": 4.2}]}, file=path)[0], 0)
        code, text = self.apply({"cells": [{"x": 10, "scale_percent": 2}]}, file=self.dir / "new.lte", out="twice.lte")
        self.assertEqual(code, 0, text)
        self.assertIn(b"20.000000949949,4.2,3.723", (self.dir / "twice.lte").read_bytes())

    def test_typed_value_on_a_cell_with_noise(self):
        noisy = self.file("n.lte", lte_text([1000, 2000], [0, 50], [["80.000003799796", 60], [70, 71]]))
        code, text = self.apply({"cells": [{"x": 1000, "y": 0, "value": 80}, {"x": 2000, "y": 0, "value": 62}]}, file=noisy)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.new().cells, [[80.000003799796, 62], [70, 71]])

    def test_old_is_checked_at_the_resolution_of_the_table(self):
        lam = self.file("lam.lte", lte_text([1000, 2000], [0, 50], [["0.82", "0.9"], ["0.85", 1]]))
        for op in ({"add": -0.04}, {"scale_percent": -4}):
            change = {"cells": [{"x": 1000, "y": 0, "old": 0.82, **op}]}
            code, text = self.apply(change, file=lam)
            self.assertEqual(code, 0, text)
            code, text = self.apply(change, file=self.dir / "new.lte", out="twice.lte")
            self.assertEqual(code, 2, text)
            self.assertIn("already applied", text)
        # one decimal in the table: an "old" rounded to one decimal still fits
        self.assertEqual(self.apply({"cells": [{"x": 2000, "y": -40, "old": 54.55, "add": 1}]})[0], 0)

    def test_refusals(self):
        cell = {"x": 1000, "y": 0, "value": 1}
        for change, text in (
                ({"cells": [{**cell, "old": 70}]}, "made for another table"), ({"cells": [{**cell, "x": 1100}]}, "not a breakpoint"),
                ({"cells": [{**cell, "add": 1}]}, "exactly one of"), ({"cells": [cell, cell]}, "twice"),
                ({"cells": [{**cell, "colour": 1}]}, "unknown key"), ({"cells": [{"row": 9, "col": 0, "value": 1}]}, "row 9"),
                ({"region": {"x": [1100, 1200]}, "add": 1}, "no cell centre"), ({"set_x_axis": [1, 2]}, "interpolate"),
                ({"set_x_axis": [2, 1], "interpolate": True}, "must rise"), ({"set_x_axis": list(range(23)), "interpolate": True}, "at most"),
                ({"region": {}, "add": 0}, "leave the table as it is"), ({"cells": [{**cell, "value": True}]}, "finite number"),
                ({}, "exactly one of cells")):
            with self.subTest(change):
                code, out = self.apply(change)
                self.assertEqual(code, 2, out)
                self.assertIn(text, out)
                self.assertFalse((self.dir / "new.lte").exists())

    def test_axis_names_are_checked(self):
        code, out = self.apply({"region": {}, "add": 1}, y_axis="MAP")
        self.assertEqual(code, 2)
        self.assertIn("for the Y axis MAP, the table has MGP", out)

    def test_more_decimals_than_the_file(self):
        path = self.file("lam.lte", lte_text([1000, 2000], [0, 50], [["1", "1"], ["0.9", "0.9"]]))
        code, text = self.apply({"cells": [{"row": 0, "col": 0, "value": 0.85}, {"row": 1, "col": 0, "value": 0.88},
                                           {"row": 1, "col": 1, "scale_percent": 2}]}, file=path)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.new().cells, [[0.85, 1], [0.88, 0.918]])

    def test_requests_too_small_to_show_are_reported(self):
        code, text = self.apply({"cells": [{"x": 500, "y": 0, "scale_percent": 0.01}, {"x": 1000, "y": 0, "add": 1}]})
        self.assertEqual(code, 0, text)
        self.assertIn("1 requested cell did not change", text)

    def test_read_back_is_compared_with_the_request(self):
        put = tool.Editor.put
        try:
            tool.Editor.put = lambda self, r, c, *a: put(self, r, c, *a) or self.toks[r].__setitem__(c, "1.0") or \
                self.cells[r].__setitem__(c, 1.0)
            code, text = self.apply({"cells": [{"x": 500, "y": 0, "value": 70}]})
        finally:
            tool.Editor.put = put
        self.assertEqual(code, 2, text)
        self.assertIn("nothing written", text)

    def test_diff_sees_breakpoints_that_only_b_has(self):
        a = self.file("a.lte", lte_text([2000, 3000], YS, [[60, 70]] * 3))
        b = self.file("b.lte", lte_text([2000, 2500, 3000], YS, [[60, 40, 70]] * 3))
        for one, two in ((a, b), (b, a)):
            code, text, _ = run_tool(tool, "diff", one, two)
            self.assertEqual(code, 1)
            self.assertTrue(text.startswith("3 of 9 cells differ"), text)
            rows = json.loads(run_tool(tool, "diff", one, two, "--json")[1])["differences"]
            self.assertEqual([(r["x"], abs(r["diff"])) for r in rows], [(2500, 25)] * 3)

    def test_diff_reports_a_change_of_exactly_the_tolerance(self):
        a = self.file("a.lte", lte_text([1000, 2000], [0, 100], [[0.81, 0.9], [0.9, 0.9]]))
        for value, code in ((0.82, 1), (0.8199, 0)):    # 0.82 - 0.81 is a little below 0.01 in floating point
            b = self.file("b.lte", lte_text([1000, 2000], [0, 100], [[value, 0.9], [0.9, 0.9]]))
            for one, two in ((a, b), (b, a)):
                self.assertEqual(run_tool(tool, "diff", one, two)[0], code, value)

    def test_never_overwrites(self):
        js = self.file("c.json", json.dumps({"changes": [{"region": {}, "add": 1}]}))
        for out in (self.table, js, self.file("there.lte", "x")):
            self.assertEqual(run_tool(tool, "apply", self.table, js, "-o", out)[0], 2)
        self.assertEqual(self.table.read_bytes(), self.raw)

    def test_diff(self):
        self.assertEqual(run_tool(tool, "diff", self.table, self.table)[0], 0)
        self.apply({"cells": [{"x": 3000, "y": 0, "scale_percent": 10}]})
        code, text, _ = run_tool(tool, "diff", self.table, self.dir / "new.lte")
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("1 of 12 cells differ, +10.0 to +10.0%"), text)
        other = self.file("o.lte", lte_text([500, 2000], YS, [[40, 44], [50, 54], [60, 64]]))
        code, text, _ = run_tool(tool, "diff", self.table, other)
        self.assertIn("3 points lie outside one of the tables", text)
        self.assertIn("only in A 1000, 3000", text)
        tps = self.file("t.lte", lte_text(XS, YS, CELLS, y_id=1078))
        self.assertIn("different parameters", run_tool(tool, "diff", self.table, tps)[2])


if __name__ == "__main__":
    unittest.main()
