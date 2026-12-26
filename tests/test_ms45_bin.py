"""Tests for ms45_bin.py on synthetic definitions and flash images with real item names."""

from __future__ import annotations

import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms45/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms45_bin as tool  # noqa: E402
import ms45_defs as md  # noqa: E402
from test_ms45_defs import BN, BO, LO, LOAD16, Car, demo, roms, run_tool  # noqa: E402


class ToolCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def file(self, name: str, data) -> str:
        p = self.dir / name
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return str(p)

    def ok(self, *args, code=0) -> str:
        got, out = run_tool(tool.main, *args)
        self.assertEqual(got, code, out)
        return out

    def refused(self, part: str, *args) -> str:
        out = self.ok(*args, code=2)
        self.assertIn(part, out)
        return out

    def has(self, text: str, *parts: str) -> None:
        for part in parts:
            self.assertIn(part, text)


class DemoCase(ToolCase):
    def setUp(self) -> None:
        super().setUp()
        self.car = demo()
        self.bin, self.full = self.file("car.bin", self.car.image()), self.file("full.bin", self.car.image(True))
        self.xdf, self.xml = self.file("car.xdf", self.car.xdf()), self.file("car.xml", roms(self.car))


class InfoTest(DemoCase):
    def test_full(self):
        lo = self.file("lo.xdf", demo(LO, 0x9000).xdf())
        out = self.ok("info", self.full, "--def", self.xdf, "--xdf", self.xml, "--def", lo)
        self.has(out, "family: 4560BO00, MS45.0, 1024K full", "calibration ID: 0044560BO00S0LA2B", "program ID: 0044560BO00S\n",
                 "car.xdf: XDF, 25 items: fits", "car.xml: RomRaider", "does not fit (made for 4570LO02", "the value of the M54B30",
                 "INVALID: bytes changed since signing", "give that one with --mpc", "above 90 % the definition fits")
        self.assertEqual(out.count(": match"), 2)

    def test_other_program(self):
        self.has(self.ok("info", self.file("a.bin", self.car.image(True, program="4570LO02"))), "MISMATCH: this calibration belongs to another")

    def test_mpc(self):
        out = self.ok("info", self.full, "--mpc", self.file("m.bin", bytes(md.MPC)))
        self.has(out, "does NOT belong to this flash file")
        self.refused("458752", "info", self.full, "--mpc", self.bin)

    def test_no_ms45(self):
        self.refused("no MS45 calibration ID", "info", self.file("x.bin", bytes(md.PARTIAL)))
        self.has(self.ok("info", self.file("y.bin", bytes(md.MPC)), code=2), "--mpc")


class ShowTest(DemoCase):
    def test_values_and_notes(self):
        out = self.ok("show", self.full, "--def", self.xdf, "ip_lamb_fl__n", "c_n_lim_min", "ip_ti_wup__n__maf", "c_vs_fac",
                      "c_fac_mff_ti_stnd_1", "fmy_id_tecu.dtc[0]", "lc_lsh_down_1", "c_pq_sp_max")
        self.has(out, "c_n_lim_min = 7200 rpm", "r3 272.4", "257 times too small", "shared by 2 tables", "c_vs_fac = 2304738 raw",
                 "factor rounded in the definition (0.000006 * X", "8 bytes too late", "10387", "lc_lsh_down_1 = on",
                 "c_pq_sp_max = 0.949997", "TunerPro shows 1.7 % less")

    def test_json(self):
        out = json.loads(self.ok("show", self.bin, "--def", self.xdf, "--json", "ip_ti_wup__n__maf"))
        item = out["items"][0]
        self.assertEqual((item["rows"], item["cols"], item["raw"][1][0]), (4, 6, 78))
        self.assertEqual(item["y"]["shared_with"], ["ip_iga_ref_temp__n__maf"])
        self.assertIn("257", item["notes"][0])

    def test_symbol_in_romraider(self):
        car = Car()
        car.constant("c_ti_as", 128, 8, eq="0.007813 * X", title="Global injection time correction (ALL)")
        out = self.ok("show", self.file("a.bin", car.image()), "--def", self.file("a.xml", roms(car)), "c_ti_as")
        self.has(out, "Global injection time correction (ALL) (c_ti_as) = 1.0001")

    def test_names_and_limits(self):
        self.has(self.ok("show", self.bin, "--def", self.xdf, "c_n_lim", code=1), "similar: c_n_lim_min")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "ip_vol_im_*", "--limit", "2"), "6 more items")
        out = self.ok("show", self.bin, "--def", self.xdf, "ip_vol_im_*", "c_vs_fac", "c_n_lim_min", "--limit", "1")
        self.has(out, "c_vs_fac = ", "c_n_lim_min = ", "7 more items match (--limit 1):", "ip_vol_im_")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "c_vs_fac", "c_n_lim_min", "--limit", "1"), "c_vs_fac = ", "c_n_lim_min = ")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "--raw", "ip_ti_wup__n__maf.y"), "ip_ti_wup__n__maf.y: 1x4", "14", "50")

    def test_other_family(self):
        lo = self.file("lo.xdf", demo(LO, 0x9000).xdf())
        self.refused("does not fit", "show", self.bin, "--def", lo, "c_n_lim_min")


class ExplainSearchTest(DemoCase):
    def test_explain(self):
        out = self.ok("explain", "--bin", self.full, "--def", self.xdf, "ip_ti_wup__n__maf", "c_fac_mff_ti_stnd_1")
        self.has(out, "in a partial file)", "the same bytes are an axis of 1 other table", "ip_iga_ref_temp__n__maf",
                 "raw 53824 now, the bytes end at 65535: at most x 1.2176 (+21.8 %)")

    def test_explain_without_a_file(self):
        both = self.file("two.xml", roms(self.car, demo(LO, 0x9000)))
        self.refused("--family", "explain", "--def", both, "c_n_lim_min")
        self.has(self.ok("explain", "--def", both, "--family", "4570LO00", "c_n_lim_min"), "family 4570LO00")

    def test_search(self):
        self.has(self.ok("search", "--def", self.xdf, "speed", "monitoring"), "c_n_lim_min")
        self.ok("search", "--def", self.xdf, "warpdrive", code=1)


class DiffTest(DemoCase):
    def changed(self, *put) -> str:
        return self.file("b.bin", self.car.image(put=put))

    def test_axes_apart_from_content(self):
        axis = self.car.axes["maf8"][0]
        b = self.changed((axis + 3, bytes([60])), (self.car.spot["c_n_lim_min"], struct.pack(">H", 7400)),
                         (self.car.spot["ip_iga_ref_temp__n__maf"], b"\x09"))
        out = self.ok("diff", self.bin, b, "--def", self.xdf)
        axes, content = out.index("AXES CHANGED: 1"), out.index("CONTENT CHANGED: 2 items")
        self.assertLess(axes, content)
        self.assertLess(axes, out.index("ip_ti_wup__n__maf.y: 1 of 4 points"))
        self.assertLess(out.index("ip_ti_wup__n__maf.y: 1 of 4 points"), content)
        self.has(out[content:], "c_n_lim_min: 7200 -> 7400 rpm", "on a moved axis (y)", "AXIS MOVED, CELLS NOT RESAMPLED: 1",
                 "ip_ti_wup__n__maf: y; at the old points", "no changed bytes outside")

    def test_ratio_of_a_rounded_factor(self):
        b = self.changed((self.car.spot["c_fac_mff_ti_stnd_1"], struct.pack(">H", 32294)), (self.car.spot["c_vs_fac"], struct.pack(">I", 1152369)))
        out = self.ok("diff", self.bin, b, "--def", self.xdf)
        self.has(out, "-> 0.193764 ms/(mg/stk), x 0.6", "raw 2304738 -> 1152369, x 0.5", "compare ratios, not absolute values: 2")

    def test_full_against_partial_and_same(self):
        self.has(self.ok("diff", self.full, self.bin, "--def", self.xdf), "only the calibration is compared", "identical")

    def test_bytes_no_item_covers(self):
        out = self.ok("diff", self.bin, self.changed((0x15000, b"\x01\x02")), "--def", self.xdf)
        self.has(out, "in the calibration that no item covers: 2 in 1 place", "0x15000-0x15001", "00 00 -> 01 02")

    def test_edit_through_the_wrong_address(self):
        car, mass = Car(BN), [0x360 - 5 * i for i in range(12)]
        car.table("ip_mff_cst", mass, bits=16, at=0x6BE4, given=0x6BE5, eq="X*.021194", unit="mg/stk", title="Cranking")
        car.put([0xAB], 8, 0x6BFC)
        xml, before = self.file("w.xml", roms(car)), car.image()
        old = [int.from_bytes(before[k:k + 2], "big") for k in range(0x6BE5, 0x6BFD, 2)]
        late = self.file("late.bin", car.image(put=[(0x6BE5, b"".join(round(v * 1.1).to_bytes(2, "big") for v in old))]))
        out = self.ok("diff", self.file("w.bin", before), late, "--def", xml)
        self.has(out, "x 1.1 in 12 of 12 cells at 0x6BE5: edited through the wrong address", "Restore 0x6BE4-0x6BFC from A",
                 "The changed byte at 0x6BFC next to the table belongs to the same write", "no changed bytes outside")
        right = self.file("right.bin", car.image(put=[(0x6BE4, b"".join(round(v * 1.1).to_bytes(2, "big") for v in mass))]))
        self.assertNotIn("edited through", self.ok("diff", self.dir / "w.bin", right, "--def", xml))

    def test_flag_only_counts_its_own_bit(self):
        out = self.ok("diff", self.bin, self.changed((self.car.spot["lc_lsh_down_1"], b"\x07")), "--def", self.xdf)
        self.has(out, "CONTENT CHANGED: 1 item\n", "lc_lsh_down_2: off")

    def test_only(self):
        b = self.changed((self.car.spot["c_n_lim_min"], b"\x00\x01"), (self.car.spot["ip_lamb_fl__n"], b"\x00\x01"))
        out = self.ok("diff", self.bin, b, "--def", self.xdf, "--only", "ip_*")
        self.assertNotIn("c_n_lim_min", out)


class FamilyDiffTest(DemoCase):
    def setUp(self):
        super().setUp()
        self.other = demo(LO, 0x9000)
        at = self.other.spot["c_n_lim_min"]
        self.other.cal[at:at + 2] = struct.pack(">H", 7300)
        self.other.cal[self.other.axes["t1"][0]] = 11
        self.lo, self.lo_xdf = self.file("lo.bin", self.other.image(True)), self.file("lo.xdf", self.other.xdf())

    def test_by_name(self):
        out = self.ok("diff", self.bin, self.lo, "--def", self.xdf, "--def-b", self.lo_xdf)
        self.has(out, "25 names in both definitions", "AXES DIFFER (points more than one count apart): 1\n  ip_vol_im_1", "cells equal",
                 "CONTENT DIFFERS: 1", "c_n_lim_min: 7200 -> 7300 rpm", "never as bytes")

    def test_one_romraider_file(self):
        both = self.file("two.xml", roms(self.car, self.other))
        self.has(self.ok("diff", self.bin, self.lo, "--def", both), "CONTENT DIFFERS: 1")

    def test_xdf_against_romraider(self):
        out = self.ok("diff", self.bin, self.lo, "--def", self.xdf, "--def-b", self.file("lo.xml", roms(self.other)))
        self.has(out, "c_n_lim_min: 7200 -> 7300 rpm")
        self.assertNotIn("units differ", out)

    def test_needs_the_other_definition(self):
        self.refused("does not fit", "diff", self.bin, self.lo, "--def", self.xdf)


class ApplyTest(DemoCase):
    def apply(self, *changes, source=None, definition=None, code=0, name="out.bin"):
        """(the new image or None, the output)."""
        spec = self.file("changes.json", json.dumps({"title": "test", "changes": list(changes)}))
        out = self.ok("apply", source or self.bin, spec, "--def", definition or self.xdf, "-o", self.dir / name, code=code)
        self.assertEqual((self.dir / name).exists(), code != 2)
        return (self.dir / name).read_bytes() if code != 2 else None, out

    def test_value_checksum_and_signature(self):
        for source in (self.bin, self.full):
            before = Path(source).read_bytes()
            data, out = self.apply({"name": "ip_iga_bas_ron_98__n__maf", "cells": [{"row": 1, "col": 2, "value": 10.1}], "reason": "knock"},
                                   source=source, name=f"{Path(source).stem}_2.bin")
            self.has(out, "requested 10.1, stored 10.125", "reason: knock", "monitoring sum", "still correct", "the flash tool must sign")
            self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(data, "a"))))
            self.assertEqual(Path(source).read_bytes(), before)
            start = 0x40000 if len(data) == md.FULL else 0
            moved = {i for i, (p, q) in enumerate(zip(before, data)) if p != q}
            self.assertLessEqual(moved, {start + self.car.spot["ip_iga_bas_ron_98__n__maf"] + 8, *range(start + 0x100, start + 0x104)})

    def test_monitoring_sum(self):
        car = Car()
        car.table("ip_tqi_ref_mon", [100, 200], at=0x300)
        data, out = self.apply({"name": "ip_tqi_ref_mon", "cells": [{"row": 0, "col": 1, "value": 150}]},
                               source=self.file("m.bin", car.image()), definition=self.file("m.xdf", car.xdf()))
        self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(data, "a"))))
        self.assertRegex(out, r"monitoring sum at 0x5820: 0x\w+ -> 0x")

    def test_ratio_and_raw(self):
        data, out = self.apply({"name": "c_fac_mff_ti_stnd_1", "scale": 0.6}, {"name": "c_vs_fac", "scale": 0.5}, {"name": "c_n_lim_min", "raw": 7300},
                               {"name": "ip_lamb_fl__n", "scale": 0.95}, {"name": "ip_mff_cor_1", "cells": [{"row": 0, "col": 0, "scale": 1.1}]})
        img = md.image_from_bytes(data, "a")
        d = md.load_defs(self.xdf, img)
        raw = {n: d.raws(d.find(n)[0], data) for n in ("c_fac_mff_ti_stnd_1", "c_vs_fac", "c_n_lim_min", "ip_lamb_fl__n", "ip_mff_cor_1")}
        self.assertEqual((raw["c_fac_mff_ti_stnd_1"], raw["c_vs_fac"], raw["c_n_lim_min"]), ([32294], [1152369], [7300]))
        self.assertEqual(raw["ip_lamb_fl__n"], [931, 922, 912, 893, 884, 874])
        self.assertEqual(raw["ip_mff_cor_1"][:2], [36045, 32868])
        self.has(out, "requested x 0.6, stored 0.193764 (raw 53824 -> 32294, ratio 0.59999)", "old raw 2304738", "requested raw 7300")

    def test_ratio_of_a_value_with_an_offset(self):
        car = Car()
        car.constant("ip_ti_cor_maf_sp_wf", 33268, eq="0.004000 * X+ -131.072000", unit="ms")       # 2 ms
        source, xdf = self.file("w.bin", car.image()), self.file("w.xdf", car.xdf())
        _, out = self.apply({"name": "ip_ti_cor_maf_sp_wf", "scale": 0.62716}, source=source, definition=xdf)
        self.has(out, "(raw 33268 -> 33082, ratio 0.628)")

    def test_ratio_of_a_reciprocal_value(self):
        """RomRaider shows c_mff_fac as an air fuel ratio: x 1.5 is 1.5 times the fuel there too."""
        for eq, unit, shown in (("1/(X*0.00000193)", "AFR", "stored 9.79498"), ("0.000002 * X", "", "stored 0.105796")):
            with self.subTest(eq=eq):
                car = Car()
                car.constant("c_mff_fac", 35265, eq=eq, unit=unit)
                source, xdf = self.file("f.bin", car.image()), self.file("f.xdf", car.xdf())
                name = f"out_{unit}.bin"
                _, out = self.apply({"name": "c_mff_fac", "scale": 1.5}, source=source, definition=xdf, name=name)
                self.has(out, shown, "(raw 35265 -> 52898, ratio 1.5")
                self.assertEqual("reciprocal" in out, unit == "AFR")
                _, out = self.apply({"name": "c_mff_fac", "scale": 2}, source=source, definition=xdf, name="none.bin", code=2)
                self.has(out, "does not fit", "at most x 1.8584")

    def test_one_value_for_every_cell(self):
        data, out = self.apply({"name": "ip_lamb_fl__n", "cells": "all", "raw": 900})
        self.assertEqual(md.load_defs(self.xdf, md.image_from_bytes(data, "a")).raws(self.d_item("ip_lamb_fl__n", data), data), [900] * 6)
        self.has(out, "6 values requested")
        for change in ({"cells": "all"}, {"cells": "all", "value": 1, "scale": 2}, {"cells": "every", "value": 1}, {"cells": [], "value": 1}):
            self.apply({"name": "ip_lamb_fl__n", **change}, code=2, name="none.bin")
        _, out = self.apply({"name": "ip_lamb_fl__n", "value": 0.9}, code=2, name="none.bin")
        self.has(out, 'add "cells": "all"')

    def d_item(self, name, data):
        return md.load_defs(self.xdf, md.image_from_bytes(data, "a")).find(name)[0]

    def test_calibration_of_a_full_file(self):
        spec = self.file("c.json", '{"changes": [{"name": "c_n_lim_min", "value": 7300}]}')
        self.ok("apply", self.full, spec, "--def", self.xdf, "-o", self.dir / "all.bin")
        out = self.ok("apply", self.full, spec, "--def", self.xdf, "--cal-only", "-o", self.dir / "cal.bin")
        cal = (self.dir / "cal.bin").read_bytes()
        self.assertEqual(cal, (self.dir / "all.bin").read_bytes()[0x40000:0x5D000])
        self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(cal, "a"))))
        self.has(out, "118784 bytes 0x40000-0x5CFFF", "it belongs on a 4560BO00 program")
        self.ok("apply", self.full, self.file("e.json", '{"changes": []}'), "--cal-only", "-o", self.dir / "cut.bin")
        self.assertEqual((self.dir / "cut.bin").read_bytes(), Path(self.full).read_bytes()[0x40000:0x5D000])
        self.refused("a partial file already", "apply", self.bin, spec, "--def", self.xdf, "--cal-only", "-o", self.dir / "q.bin")

    def test_ceiling(self):
        for change in ({"scale": 1.3}, {"value": 0.45}, {"raw": 70000}):
            _, out = self.apply({"name": "c_fac_mff_ti_stnd_1", **change}, code=2)
            self.has(out, "at most x 1.2176 (+21.8 %)")

    def test_axis(self):
        data, out = self.apply({"name": "ip_ti_wup__n__maf.y", "cells": [{"row": 0, "col": 3, "value": 600}]})
        self.assertEqual(data[self.car.axes["maf8"][0] + 3], 110)
        self.has(out, "AXIS of 2 tables", "ip_iga_ref_temp__n__maf", "257 times too small")
        _, out = self.apply({"name": "ip_ti_wup__n__maf.y", "cells": [{"row": 0, "col": 3, "value": 100}]}, name="b.bin")
        self.has(out, "no longer runs in one direction")

    def test_flag_and_switch(self):
        data, _ = self.apply({"name": "lc_lsh_down_1", "value": 0}, {"name": "lc_lsh_down_2", "value": 1})
        self.assertEqual(data[self.car.spot["lc_lsh_down_1"]], 0x06)
        car = Car()
        at = car.put([1], 8)
        switch = (f'<table type="Switch" name="Exhaust" storageaddress="0x{at:X}" sizey="1"><description>c_conf_cat</description>'
                  f'<state name="one" data="01" /></table>')
        xml = self.file("s.xml", roms(car, blocks=[car.rom(extra=switch)]))
        _, out = self.apply({"name": "c_conf_cat", "value": 7}, source=self.file("s.bin", car.image()), definition=xml, name="s2.bin")
        self.has(out, "WARNING: no position of this switch")

    def test_items_on_the_same_bytes(self):
        car = Car()
        car.table("ip_tq_loss_sa", [1, 2, 3])
        car.table("ip_tq_lim_at", [3, 4, 5], at=car.spot["ip_tq_loss_sa"] + 2)
        source, xdf = self.file("o.bin", car.image()), self.file("o.xdf", car.xdf())
        edit = {"name": "ip_tq_lim_at", "cells": [{"row": 0, "col": 0, "value": 9}]}
        _, out = self.apply(edit, source=source, definition=xdf)
        self.has(out, "WARNING: this also changed ip_tq_loss_sa")
        _, out = self.apply(edit, {"name": "ip_tq_loss_sa", "cells": [{"row": 0, "col": 2, "value": 8}]}, source=source, definition=xdf, code=2,
                            name="p.bin")
        self.has(out, "already set by")

    def test_refused(self):
        cell = {"row": 0, "col": 0, "value": 1}
        self.car.table("ip_tq_lim_at", [1, 2, 3], self.car.axis("bad", [9, 8, 9], counted=False))
        self.car.constant("val_cal_cks", 0, 32, at=0x100)
        self.bin, self.xdf = self.file("r.bin", self.car.image()), self.file("r.xdf", self.car.xdf())
        for change, part in (({"name": "fmy_id_tecu.dtc[0]", "cells": [cell]}, "8 bytes too late"), ({"name": "ip_tq_lim_at.x", "cells": [cell]}, "length field"),
                             ({"name": "val_cal_cks", "value": 1}, "calibration CRC-32"), ({"name": "c_nope", "value": 1}, "no item"),
                             ({"name": "c_n_lim_min"}, "give one of"), ({"name": "c_n_lim_min", "value": 1, "raw": 1}, "give one of"),
                             ({"name": "c_n_lim_min", "value": "1"}, "number"), ({"name": "c_n_lim_min", "value": True}, "number"),
                             ({"name": "c_n_lim_min", "value": 70000}, "outside what the bytes"), ({"name": "c_n_lim_min", "raw": 1.5}, "whole number"),
                             ({"name": "c_n_lim_min", "scale": 0}, "above 0"), ({"name": "c_n_lim_min", "scale": 1e308}, "does not fit"),
                             ({"name": "ip_lamb_fl__n", "value": 1}, "\"cells\""),
                             ({"name": "ip_lamb_fl__n", "cells": [{"row": 1, "col": 0, "value": 1}]}, "outside the 1x6"),
                             ({"name": "ip_lamb_fl__n", "cells": [{"row": 0, "col": 0}]}, "exactly row, col"), ({"name": "lc_lsh_down_1", "value": 2}, "flag"),
                             ({"name": "c_vs_fac", "value": 2}, "ratio"), ({"name": "c_tia_sub_tol", "scale": 1.1}, "°C"),
                             ({"name": "c_n_lim_min", "value": 1, "x": 1}, "unknown keys")):
            _, out = self.apply(change, code=2)
            self.has(out, part)
        self.apply({"name": "c_n_lim_min", "value": 1}, {"name": "c_n_lim_min", "value": 2}, code=2)

    def test_files(self):
        spec = self.file("c.json", '{"changes": [{"name": "c_n_lim_min", "value": 7300}]}')
        self.refused("never overwrites", "apply", self.bin, spec, "--def", self.xdf, "-o", self.full)
        self.refused(".bin", "apply", self.bin, spec, "--def", self.xdf, "-o", self.dir / "a.txt")
        self.refused("does not fit", "apply", self.bin, spec, "--def", self.file("n.xdf", self.car.xdf(title="mine")), "-o", self.dir / "q.bin")
        for text in ("{", "[]", '{"changes": [1]}', '{"changes": [{"name": "c_n_lim_min", "value": NaN}]}'):
            self.ok("apply", self.bin, self.file("bad.json", text), "--def", self.xdf, "-o", self.dir / "q.bin", code=2)
        self.assertFalse((self.dir / "q.bin").exists())

    def test_program_of_another_family(self):
        spec = self.file("c.json", '{"changes": [{"name": "c_n_lim_min", "value": 7300}]}')
        self.refused("nothing was written", "apply", self.file("p.bin", self.car.image(True, program="4570LO02")), spec, "--def", self.xdf, "-o",
                     self.dir / "q.bin")

    def test_failed_write_leaves_nothing(self):
        spec = self.file("c.json", '{"changes": [{"name": "c_n_lim_min", "value": 7300}]}')
        before = set(os.listdir(self.dir))
        with mock.patch.object(tool.os, "fsync", side_effect=OSError(28, "No space left")):
            self.ok("apply", self.bin, spec, "--def", self.xdf, "-o", self.dir / "q.bin", code=2)
        self.assertEqual(set(os.listdir(self.dir)), before)

    def test_wrong_checksums_of_the_input_are_corrected(self):
        """TunerPro and MS45 Flasher leave a wrong monitoring sum under a right CRC."""
        data = bytearray(self.car.image())
        data[0x300] ^= 0x11
        crc = md.crc32(bytes(data[0x200:]), 0xFFFFFFFF)
        data[0x100:0x104] = crc.to_bytes(4, "big")
        source = self.file("u.bin", bytes(data))
        out = self.ok("info", source)
        self.has(out, "MONITORING SUM WRONG", '{"changes": []}')
        self.assertNotIn("CRC-32 WRONG", out)
        self.has(self.ok("check", source, "--def", self.xdf, code=1), "CONTRADICTION: monitoring sum at 0x5820: stored 0x012345", "Repair: apply")
        new, out = self.apply({"name": "c_n_lim_min", "value": 7300}, source=source)
        self.assertRegex(out, r"monitoring sum at 0x5820: was wrong in the input: stored 0x\w{16}, right 0x\w{16}, corrected\n")
        self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(new, "a"))))

    def test_repair_without_changes(self):
        data = bytearray(self.car.fill().image(True))
        data[0x45827] ^= 0x11
        data[0x40100] ^= 0x11
        source = self.file("u.bin", bytes(data))
        for n, extra in enumerate(((), ("--def", self.xdf))):
            out = self.ok("apply", source, self.file("none.json", '{"changes": []}'), *extra, "-o", self.dir / f"r{n}.bin")
            self.assertEqual((self.dir / f"r{n}.bin").read_bytes(), self.car.image(True))
            self.has(out, "no item changed, checksums only", "calibration CRC-32 at 0x40100: was wrong in the input")
        self.refused("nothing was written", "apply", self.bin, self.dir / "none.json", "-o", self.dir / "s.bin")
        self.refused("--def is needed", "apply", self.bin, self.file("c.json", '{"changes": [{"name": "c_n_lim_min", "value": 1}]}'), "-o",
                     self.dir / "s.bin")

    def test_wrong_crc_is_an_edit_or_a_damaged_read(self):
        car = self.car.fill()
        _, out = self.apply({"name": "c_n_lim_min", "value": 7300}, source=self.file("a.bin", car.image()), name="a2.bin")
        self.assertNotIn("WARNING", out)
        data = bytearray(car.image())
        data[0x9001] ^= 0x04                    # one flipped bit
        source = self.file("bit.bin", bytes(data))
        _, out = self.apply({"name": "c_n_lim_min", "value": 7300}, source=source, name="b2.bin")
        self.has(out, "WARNING: the calibration CRC of the input was wrong", "a damaged read look the same", "a second time", "(diff)")
        data[0x9000:0x9400] = b"\xFF" * 0x400
        source, empty = self.file("bad.bin", bytes(data)), self.file("none.json", '{"changes": []}')
        for extra in ((), ("--def", self.xdf)):
            self.has(self.refused("wiped regions", "apply", source, empty, *extra, "-o", self.dir / "c2.bin"), "0x9000-0x93FF", "nothing was written")
        self.assertFalse((self.dir / "c2.bin").exists())

    def test_damaged_read_is_judged_on_the_input_not_on_the_edits(self):
        data = bytearray(self.car.fill().image())
        data[0x9001] ^= 0x04                    # a wrong CRC, no wiped region
        new, out = self.apply({"name": "ip_lamb_fl__n", "cells": "all", "raw": 900}, source=self.file("a.bin", bytes(data)), name="a2.bin")
        self.has(out, "WARNING: the calibration CRC of the input was wrong", "6 values requested")
        self.assertTrue(all(c.ok for c in md.checksums(md.image_from_bytes(new, "a"))))
        at = self.d_item("ip_lamb_fl__n", bytes(data)).offset(0, 0)
        data[at:at + 12] = b"\xFF" * 12         # the whole table wiped, then one cell of it edited
        _, out = self.apply({"name": "ip_lamb_fl__n", "cells": [{"row": 0, "col": 0, "raw": 900}]}, source=self.file("b.bin", bytes(data)),
                            code=2, name="b2.bin")
        self.has(out, "wiped regions", "ip_lamb_fl__n: all 6 cells", "nothing was written")
        self.assertFalse((self.dir / "b2.bin").exists())

    def test_one_full_load_lambda_for_all_speeds_is_a_tune(self):
        data = bytearray(self.car.fill().image())
        at = self.d_item("ip_lamb_fl__n", bytes(data)).offset(0, 0)
        for raw, code in ((901, 0), (0, 2), (0xFFFF, 2), (300, 2)):
            data[at:at + 12] = raw.to_bytes(2, "big") * 6       # the CRC stays wrong, as TunerPro leaves it
            _, out = self.apply({"name": "c_n_lim_min", "value": 7300}, source=self.file(f"f{raw}.bin", bytes(data)), code=code, name=f"g{raw}.bin")
            self.has(out, "ip_lamb_fl__n: all 6 cells" if code else "WARNING: the calibration CRC of the input was wrong")
        self.assertNotIn("wiped or flattened", self.ok("check", self.dir / "g901.bin", "--def", self.xdf))

    def test_checksum_that_cannot_be_corrected_gives_exit_code_1(self):
        self.car.table("ip_tqi_ref_mon", [100, 200], at=0x300)
        self.xdf = self.file("s.xdf", self.car.xdf())
        data = bytearray(self.car.fill().image())
        data[0x5820:0x5828] = bytes(8)
        source = self.file("u.bin", bytes(data))
        new, out = self.apply({"name": "ip_tqi_ref_mon", "cells": [{"row": 0, "col": 1, "value": 150}]}, source=source, code=1)
        self.has(out, "monitoring sum at 0x5820: NOT corrected: the bytes there do not look like this sum", "it is wrong now", "exit code 1")
        self.assertEqual(new[0x5820:0x5828], bytes(8))
        self.has(self.ok("apply", "--help"), "example")
        self.assertRegex(self.ok("--help"), r"could not correct a checksum")

    def test_notes_on_address_and_doubt(self):
        """show, diff and apply name them alike."""
        car = demo(LO)
        car.constant("c_ti_min", 231, unit="ms", eq="0.004 * X")
        car.put([16], 16, 0x8A0A), car.put([16], 16, 0x7EE6)
        wrong = car.axis("bank1", [i * 400 + 500 for i in range(16)], 16, "X", at=0x7EE8)
        car.put([i * 400 + 500 for i in range(16)], 16, 0x7EE8), car.put([i * 400 + 600 for i in range(16)], 16, 0x8A0C)
        car.table("ip_cam_sp_1_in_pl__n__maf_ivvt", list(range(32)), car.axis("m2", [1, 2]), wrong)
        source, xml = self.file("n.bin", car.image()), self.file("n.xml", roms(car))
        cam = "ip_cam_sp_1_in_pl__n__maf_ivvt.y"
        data, applied = self.apply({"name": "c_ti_min", "value": 0.7}, {"name": cam, "cells": [{"row": 0, "col": 15, "value": 7000}]},
                                   source=source, definition=xml)
        self.assertEqual((data[0x8A2A:0x8A2C], data[0x7F06:0x7F08]), (struct.pack(">H", 7000), struct.pack(">H", 6500)))
        shown, compared = self.ok("show", source, "--def", xml, "c_ti_min", cam), self.ok("diff", source, self.dir / "out.bin", "--def", xml)
        for out in (shown, compared, applied):
            self.has(out, "unsettled which is which", f"c_ti_min at +0x{car.spot['c_ti_min']:X}", "address corrected: the definition says +0x7EE8",
                     "+0x8A0C")


def stock(family=LO) -> Car:
    """A consistent car for the check rules. Torque = load / 2 at every speed."""
    c = Car(family)
    rpm, load, torque = [1000, 3000, 5000, 6500], [100, 200, 400, 600], [0, 50, 100, 200, 300]
    raw = [round(v / 0.021195) for v in load]
    n, m = c.axis("n", rpm, 16, "X"), c.axis("m", raw, 16, LOAD16, "mg/stk")
    nm, nr = c.axis("nm", torque, 16, "X", "Nm"), c.axis("nr", rpm, 16, "X")
    c.table("ip_tqi_ref__n__maf", [round(v / 2) for _ in rpm for v in load], m, n, 16, unit="Nm")
    c.table("ip_tqi_ref_mon", [round(v / 2) for _ in rpm for v in load], c.axis("mm", raw, 16, LOAD16, "mg/stk"), c.axis("mn", rpm, 16, "X"), 16, unit="Nm")
    c.table("ip_maf_sp", [round(2 * t / 0.021195) for _ in rpm for t in torque], nm, nr, 16, LOAD16, "mg/stk")
    pv, pn = c.axis("pv", [0, 50, 100], 8, "X", "%"), c.axis("pn", rpm, 16, "X")
    for name in ("ip_fac_tq_req_driv", "ip_fac_tq_req_driv_mon"):
        c.table(name, [round(v * 32768) for _ in rpm for v in (0, 0.4, 1)], pv, pn, 16, "0.000031 * X")
    for name, cut in (("ip_iga_bas_ron_98__n__maf", 0), ("ip_iga_bas_ron_91__n__maf", 10)):
        c.table(name, [150 - 20 * k - r * 2 - cut for r in range(4) for k in range(4)], m, n, eq="0.375000 * X+ -35.625000", unit="°CRK")
    for tag in ("mt", "at", "amt"):
        c.table(f"id_n_max_{tag}", [6500] * 9, bits=16, unit="rpm")
        c.table(f"id_n_max_h_{tag}", [6600] * 9, bits=16, unit="rpm")
    c.constant("c_n_lim_min", 7200, unit="rpm")
    c.constant("c_add_n_max_fcut", 100, unit="rpm")
    for k in "12":
        c.constant(f"c_fac_mff_ti_stnd_{k}", 53824, eq="0.000006 * X", unit="ms/(mg/stk)")
        c.table(f"ip_lamb_bas_{k}", [16384, 16000, 15000, 14800], n, bits=16, eq="0.000061 * X")
    c.constant("c_ti_as", 128, 8, eq="0.007813 * X")
    c.table("id_maf_tab", [i * 250 for i in range(256)], rows=16, bits=16, eq="0.015625 * X", unit="kg/h")
    c.table("ip_tco__v_tco", [255 - 16 * i for i in range(16)], c.axis("v", [16 * i for i in range(16)], 8, "0.019531 * X", "V"),
            eq="0.750000 * X+ -48.000000", unit="°C")
    c.table("ip_lamb_fl__n", [980, 950, 930, 900], n, bits=16, eq="0.000977 * X")
    c.constant("c_lamb_min_ls_act_test_afr", 840, eq="0.000977 * X")
    for name in tool.MONITOR_STEPS:
        c.constant(name, 2, 8)
    c.constant("val_mo3_swi_cal_cks", 0, 8)
    for i in range(c.at, 0x15000):          # filling, so that no empty part looks wiped
        c.cal[i] = i % 200 + 1
    for i in range(0x200, 0x7000):
        c.cal[i] = i % 200 + 1
    for i in range(0x15000, 0x1D000):
        c.cal[i] = 0xFF
    return c


class CheckTest(ToolCase):
    def check(self, *edits, family=LO, code=None, car=None, args=()):
        """edits: (item, index, stored integer) or (item, None, factor)."""
        car = car or stock(family)
        for name, index, value in edits:
            item = next((i for i in car.items if i["name"] == name), None)
            at, bits, count = (item["at"], item["bits"], item["rows"] * item["cols"]) if item else (*car.axes[name][::2][:2], car.axes[name][1])
            for i in range(count) if index is None else (index,):
                old = int.from_bytes(car.cal[at + i * bits // 8:at + (i + 1) * bits // 8], "big")
                car.put([round(old * value) if index is None else value], bits, at + i * bits // 8)
        out = self.ok("check", self.file("c.bin", car.image()), "--def", self.file("c.xdf", car.xdf()), *args,
                      code=1 if code is None and edits else code or 0)
        return out

    def finding(self, part: str, *edits, **how) -> None:
        out = self.check(*edits, **how)
        self.assertIn(part, out)
        self.assertEqual(out.count("CONTRADICTION: "), 1, out)

    def test_consistent_file(self):
        for family in (BO, LO):
            out = self.check(family=family)
            self.has(out, "0 contradictions", "note: signature")

    def test_checksums_and_program(self):
        car = stock()
        xdf = self.file("c.xdf", car.xdf())
        out = self.ok("check", self.file("u.bin", car.image(sealed=False)), "--def", xdf, code=1)
        self.has(out, "monitoring sum at 0x57DC", "calibration CRC-32 at 0x100")
        self.ok("check", self.file("u.bin", car.image(sealed=False)), "--def", xdf, "--no-checksums")
        self.has(self.ok("check", self.file("v.bin", car.image(True, program=BO)), "--def", xdf, code=1), "the program is 0044560BO00S")

    def test_banks(self):
        self.finding("c_fac_mff_ti_stnd_1 and c_fac_mff_ti_stnd_2 differ", ("c_fac_mff_ti_stnd_1", 0, 32294))
        self.finding("ip_lamb_bas_1 and ip_lamb_bas_2 differ in 1 of 4 cells", ("ip_lamb_bas_1", 2, 14900), family=BO)
        self.check(("ip_lamb_bas_1", 2, 14900), code=0)       # MS45.1 stock files hold two maps

    def test_injector_scaled_twice(self):
        both = [(f"c_fac_mff_ti_stnd_{k}", 0, 32294) for k in "12"]
        self.finding("the change is applied twice", *both, ("c_ti_as", 0, 77))
        self.check(*both, code=0)
        self.has(self.check(("c_ti_as", 0, 77), code=0), "note: c_ti_as = 0.6016")

    def test_curves(self):
        self.finding("id_maf_tab (MAF sensor) does not rise", ("id_maf_tab", 100, 5))
        self.finding("all 256 cells are 0 kg/h", ("id_maf_tab", None, 0))
        self.finding("ip_tco__v_tco (coolant temperature sensor) does not fall", ("ip_tco__v_tco", 5, 250))

    def test_torque(self):
        self.finding("ip_tqi_ref_mon does not follow", ("ip_tqi_ref_mon", None, 0.7))
        self.finding("ip_tqi_ref_mon does not follow", ("mm", None, 1.4))
        self.finding("do not belong together", ("ip_maf_sp", None, 1.2))
        self.finding("ip_fac_tq_req_driv is above its monitor copy", ("ip_fac_tq_req_driv", 1, 20000))

        out = self.check(("ip_tqi_ref_mon", 3, 420), ("ip_tqi_ref_mon", 1, 141))     # 120 Nm at 1.40 times, 41 Nm at 1.41
        self.has(out, "at 600 mg/stk, 1000 rpm it holds 420 against 300 Nm, 120 Nm apart. 2 of 12 points")
        self.has(self.check(), "holds: round trip ip_maf_sp", "8 cells come back within 0 Nm")
        self.assertNotIn("holds:", self.check(("ip_maf_sp", None, 1.2)))

    def test_manifold_model_above_the_load_setpoint(self):
        def car(top):
            c = stock()
            c.at = 0x12000
            n = c.axis("vn", [1000, 3000, 6500], 16, "X")
            c.table("ip_eff_vol_slop_max", [round(v / 0.000184) for v in (0.09, 0.3, top)], n, bits=16, eq="0.000184 * X", unit="kg/(h*hPa)")
            return c

        self.assertNotIn("manifold model", self.check(car=car(0.7)))        # 598 of 600 mg/stk
        self.has(self.check(car=car(1.05), code=1), "at 6500 rpm ip_eff_vol_slop_max gives 898 mg/stk at 1000 hPa, ip_maf_sp asks for 600",
                 "too high at 2 of 4 engine speeds, from 5000 rpm", ": 1 contradiction,")

    def test_cranking_fuel_that_rises_with_temperature(self):
        def car(mass, family=LO):
            c = stock(family)
            c.at = 0x12000
            c.table("ip_mff_cst", mass, c.axis("t", [10, 60, 110, 180], eq="0.750000 * X+ -48.000000", unit="°C"),
                    c.axis("cn", [3, 10]), 16, LOAD16, "mg/stk")
            return c

        falls = [9000, 5000, 3000, 3000, 8000, 4000, 2000, 2100]
        self.check(car=car(falls))
        out = self.check(car=car([*falls[:2], 9000, *falls[3:]]), code=1)
        self.has(out, "ip_mff_cst rises with coolant temperature at 1 place, most from 105.975 to 190.755", "Compare with the first read")

    def test_wrong_address_is_blamed_for_many_rises_only(self):
        for mass, blamed in (([5000, 9000, 2000, 8000, 1000, 7000], True), ([9000, 7000, 5000, 3000, 2000, 2800], False)):
            car = stock(BN)
            car.at = 0x12000
            axis = car.axis("t", [10, 40, 70, 100, 130, 180], eq="0.750000 * X+ -48.000000", unit="°C")
            car.table("ip_mff_cst", mass, axis, bits=16, at=0x6BE4, given=0x6BE5, eq=LOAD16, unit="mg/stk")
            out = self.ok("check", self.file("b.bin", car.image()), "--def", self.file("b.xml", roms(car)), code=1)
            self.has(out, "ip_mff_cst rises with coolant temperature")
            for part in ("has this table at 0x6BE5", "restore the bytes 0x6BE4-0x6BF0 from the first read"):
                self.assertEqual(part in out, blamed, out)

    def test_rise_in_the_small_after_start_mass(self):
        for last, count in ((200, 0), (380, 1)):            # 9, 6.4, 4.2 mg/stk, then 4.2 or 8.1
            car = stock()
            car.at = 0x12000
            axis = car.axis("t", [10, 60, 110, 180], eq="0.750000 * X+ -48.000000", unit="°C")
            car.table("ip_mff_lgrd_ast", [425, 300, 200, last], axis, bits=16, eq=LOAD16, unit="mg/stk")
            self.assertEqual(self.check(car=car, code=count).count("ip_mff_lgrd_ast rises with"), count)

    def test_spark_table_pasted_from_ms43(self):
        out = self.check(("ip_iga_bas_ron_98__n__maf", 0, 100))
        self.assertNotIn("MS43", out)
        for lower, there in ((32, True), (16, False)):         # raw: 12 and 6 degrees below stock
            car = stock()
            spot = {k: car.spot[f"ip_iga_bas_ron_{k}__n__maf"] for k in ("98", "91")}
            for i in range(16):
                car.cal[spot["91"] + i] = car.cal[spot["98"] + i] - (0 if i % 3 == 0 else 14)
                car.cal[spot["98"] + i] -= lower
            out = self.check(car=car, code=1)
            self.assertEqual("Either a 12 degree retard made on purpose, or a table pasted as hex from MS43" in out, there, out)
            self.assertEqual("it costs torque over the whole range" in out, there)
            self.assertEqual("comparison with RON91 in this file, not from a stock image" in out, there)
            self.assertNotIn("flat", out)

    def test_limits(self):
        self.finding("manual: basic rev limit id_n_max_mt above", ("id_n_max_mt", 3, 6700))
        self.finding("c_n_lim_min 6650 rpm is below", ("c_n_lim_min", 0, 6650))
        high = [(f"id_n_max_{h}{t}", None, 7100 / v) for h, v in (("", 6500), ("h_", 6600)) for t in ("mt", "at", "amt")]
        self.finding("600 rpm run on the last row", *high)

    def test_lambda_octane_monitoring(self):
        self.finding("down to 0.782, below c_lamb_min_ls_act_test_afr 0.821", ("ip_lamb_fl__n", 3, 800))
        self.finding("ip_iga_bas_ron_91__n__maf is above", ("ip_iga_bas_ron_91__n__maf", 3, 120))
        self.finding("torque monitoring half off: c_abc_inc_maf_mon = 0", ("c_abc_inc_maf_mon", 0, 0))
        self.finding("torque monitoring off: all", *((n, 0, 0) for n in tool.MONITOR_STEPS))
        self.has(self.check(("val_mo3_swi_cal_cks", 0, 0xA5), code=0), "note: val_mo3_swi_cal_cks = A5h")

    def test_wiped(self):
        car = stock()
        car.cal[0x10000:0x10400] = b"\xFF" * 0x400
        self.has(self.check(car=car, code=1), "0x10000-0x103FF: 1024 bytes of FF")
        self.has(self.check(("ip_maf_sp", None, 0)), "ip_maf_sp: all 20 cells hold 0")

    def test_axis_direction_and_length_field(self):
        car = stock()
        at = car.axes["v"][0]
        car.cal[at + 4] = 200
        self.has(self.check(car=car, code=1), "axis ip_tco__v_tco.x changes direction")
        car = stock()
        car.cal[car.axes["v"][0] - 1] = 0
        self.has(self.check(car=car, code=1), "axis ip_tco__v_tco.x: its number of points (16) does not stand before it")

    def test_values_far_outside_stock(self):
        def car(knock=8, oil=165, dead=(33000, 32900)):
            c = stock()
            c.at = 0x12000
            c.table("id_iga_dec_knk_1__n", [8, knock, 10], eq="0.375000 * X", unit="°CRK")
            c.constant("c_toil_max_ect", oil, 8, eq="1.000000 * X+ -40.000000", unit="°C")
            c.constant("c_toil_max_accin_hys", 250, 8, eq="0.750000 * X", unit="°C")
            c.table("ip_ti_add_dly", list(dead), bits=16, eq="0.004000 * X+ -131.072000", unit="ms")
            return c

        self.check(car=car())
        for part, how in (("id_iga_dec_knk_1__n = 93 °CRK at r0 c1", {"knock": 0xF8}), ("c_toil_max_ect = 178 °C (raw 218)", {"oil": 218}),
                          ("ip_ti_add_dly = -129.072 ms", {"dead": (33000, 500)})):
            out = self.check(car=car(**how), code=1)
            self.has(out, part, "far outside every stock image")
            self.assertEqual(out.count("CONTRADICTION: "), 1, out)

    def test_axis_times_one_factor_is_a_note(self):
        ref = self.file("ref.bin", stock().image())
        car = stock()
        at, count = car.axes["m"][:2]           # load axis of the torque reference and the spark maps
        old = [int.from_bytes(car.cal[at + 2 * i:at + 2 * i + 2], "big") for i in range(count)]
        car.put([round(v * 1.02) for v in old], 16, at)
        out = self.check(car=car, code=0, args=("--ref", ref))
        self.has(out, "note: axis ip_tqi_ref__n__maf.x: all 4 points x 1.02 against ref.bin")
        self.assertNotIn("moved against", out)
        self.assertIsNone(tool.one_factor([10, 20, 30], [10, 20, 33], 1))
        self.assertIsNone(tool.one_factor([0, 20, 30], [5, 22, 33], 1))
        self.assertAlmostEqual(tool.one_factor([0, 20, 31], [0, 40, 62], 1), 2)

    def test_axis_of_which_one_table_was_refitted(self):
        ref = self.file("ref.bin", stock().image())
        car = stock()
        at = car.axes["m"][0]
        car.put([round(int.from_bytes(car.cal[at + 2 * i:at + 2 * i + 2], "big") * 1.02) for i in range(4)], 16, at)
        spot = car.spot["ip_tqi_ref__n__maf"]
        car.put([round(int.from_bytes(car.cal[spot + 2 * i:spot + 2 * i + 2], "big") * 1.02) for i in range(16)], 16, spot)
        out = self.check(car=car, code=1, args=("--ref", ref))
        self.has(out, "x 1.02 against ref.bin and is shared: ip_tqi_ref__n__maf got new cells", "kept the old cells", "ip_iga_bas_ron_98__n__maf, ",
                 "ip_iga_bas_ron_91__n__maf, ", "Refit them to the new axis too", ": 1 contradiction,")

    def test_axis_that_moved_alone(self):
        ref = self.file("ref.bin", stock().image())
        car = stock()
        at = car.axes["pv"][0]
        car.cal[at + 1] = 60
        out = self.check(car=car, code=1, args=("--ref", ref))
        self.has(out, "moved against ref.bin", "ip_fac_tq_req_driv")
        self.refused("another calibration", "check", ref, "--def", self.dir / "c.xdf", "--ref", self.file("o.bin", stock(BO).image()))

    def test_missing_items_are_named(self):
        car = Car(LO)
        car.constant("c_n_lim_min", 7200)
        car.cal[0x200:] = bytes(i % 200 + 1 for i in range(0x1CE00))
        car.put([7200], at=car.spot["c_n_lim_min"])
        out = self.check(car=car)
        self.has(out, "not checked: load setpoint", "not checked: rev limits, manual", "not checked: lambda target")


class CommandLineTest(DemoCase):
    def test_help_and_usage(self):
        self.has(self.ok("--help"), "Exit codes", '"scale": 0.6')
        for name in ("info", "show", "explain", "search", "diff", "check", "apply"):
            self.has(self.ok(name, "--help"), "example")
        self.ok("nonsense", code=2)

    def test_unexpected_error_is_one_line(self):
        with mock.patch.object(tool.md, "open_image", side_effect=RuntimeError("boom")):
            self.assertEqual(self.ok("info", self.bin, code=3), "internal error: RuntimeError: boom\n")


if __name__ == "__main__":
    unittest.main()
