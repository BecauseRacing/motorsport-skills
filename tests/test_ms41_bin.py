"""Tests for ms41_bin.py on synthetic definitions and flash images with real item names."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms41/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import ms41_bin as tool  # noqa: E402
import ms41_defs as md  # noqa: E402
from test_ms41_defs import MS, crc, demo, roms, run_tool  # noqa: E402

BASE, CRANK, FIRST, VANOS = "ip_tib__n__maf", "ip_ti_cst__n__tco", "ip_tipr_cst__tco", "ip_ti_ivvt__n__maf"


class ToolCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.car = demo()
        self.bin, self.full = self.file("car.bin", self.car.partial()), self.file("full.bin", self.car.full())
        self.xdf, self.xml = self.file("car.xdf", self.car.xdf()), self.file("car.xml", roms(self.car, demo("091201", 0x80)))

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

    def apply(self, *changes, src=None, out="out.bin", code=0, d=None, more=()) -> str:
        """Runs apply; returns its text. The new file is self.dir / out."""
        return self.ok("apply", src or self.bin, self.file("c.json", json.dumps({"changes": list(changes)})), "--def", d or self.xdf,
                       "-o", self.dir / out, *more, code=code)


class InfoTest(ToolCase):
    def test_full(self):
        other = self.file("o.xdf", demo("091201", 0x80).xdf())
        out = self.ok("info", self.full, "--def", self.xdf, "--def", self.xml, "--def", other)
        self.has(out, "256 KB full file, calibration at 0x14000", "ID60, MS41.1", "1437806", "096001", "096002 at 0x6007", "3 of 3 segments match",
                 "car.xdf: XDF", "car.xml: RomRaider", "does not fit (made for ID12")
        self.assertEqual(out.count(": fits"), 2)
        self.assertNotIn("needed: ", out)
        self.has(self.ok("info", self.full, "--def", other), "does not fit", "needed: a definition that holds ID60")

    def test_kinds_and_marks(self):
        self.has(self.ok("info", self.bin), "24 KB partial, calibration at 0x0", "definition needed")
        self.has(self.ok("info", self.file("a.mem", self.car.memory())), "256 KB memory read, calibration at 0x10000")
        self.has(self.ok("info", self.file("b.bin", self.car.full(program="091202"))), "MISMATCH: program and calibration are of two families")
        self.has(self.ok("info", self.file("c.bin", demo("091201").full((0x33BB, b"SS1v2")))), "SS1v2 (MS41.3)")
        self.has(self.ok("info", self.file("d.bin", demo("098501").partial())), "ID85", "addresses untested")
        self.refused("not an MS41 file", "info", self.file("e.bin", bytes(5)))

    @unittest.skipUnless(os.path.exists("/dev/full"), "needs /dev/full")
    def test_full_disk_is_one_line(self):
        with open("/dev/full", "w") as full:
            done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "ms41_bin.py"), "info", self.bin], stdout=full, stderr=subprocess.PIPE,
                                  universal_newlines=True)
        self.assertEqual((done.returncode, done.stderr.count("\n"), done.stderr[:9]), (2, 1, "error: No"), done.stderr)

    def test_wrong_sum_and_switch(self):
        data = bytearray(self.car.partial((7, b"\x19")))
        data[0x100] ^= 1
        self.has(self.ok("info", self.file("a.bin", bytes(data))), "2 of 3 segments match", "MISMATCH", "WRONG SUMS", "is switched off")


class ShowTest(ToolCase):
    def test_table_and_value(self):
        out = self.ok("show", self.bin, "--def", self.xdf, BASE, "c_n_max", f"{BASE}.x")
        self.has(out, "ip_tib__n__maf (Fuel Injection - Base): 4x4 (rows x columns), ms", "c_n_max (Engine Speed Limiter (Hard Limiter)) = 6496 rpm",
                 "shared by 5 tables", "r3 6496", "ldp_maf: 1x4")

    def test_titles_of_romraider(self):
        self.has(self.ok("show", self.full, "--def", self.xml, "c_n_max"), "Engine Speed Limiter (Hard Limiter) (c_n_max) = 6496 rpm")

    def test_json(self):
        item = json.loads(self.ok("show", self.full, "--def", self.xdf, "--json", BASE))["items"][0]
        self.assertEqual((item["rows"], item["cols"], len(item["x"]["shared_with"])), (4, 4, 4))
        at = self.car.spot[BASE]
        self.assertEqual((item["offset"], item["file_address"]), (f"0x{at:X}", f"0x{at + 0x14000:X}"))

    def test_limits_and_names(self):
        self.has(self.ok("show", self.bin, "--def", self.xdf, "ip_ig*", "--limit", "1"), "2 more items match")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "c_n_mx", code=1), "no item of this name")
        self.refused("--limit", "show", self.bin, "--def", self.xdf, "ip_ig*", "--limit", "0")

    def test_other_family(self):
        self.refused("does not fit", "show", self.bin, "--def", self.file("o.xdf", demo("091201", 0x80).xdf()), "c_n_max")

    def test_explain_and_list(self):
        self.has(self.ok("explain", "--def", self.xdf, "--bin", self.full, BASE), "low byte first", "an axis of 4 other tables", "in this file: ")
        self.has(self.ok("explain", "--def", self.xml, "--family", "ID60", "c_n_max"), "storable: 0 .. 8160 rpm, step 32")
        self.refused("--family", "explain", "--def", self.xml, "c_n_max")
        for name in ("list", "search"):
            self.has(self.ok(name, "--def", self.xdf, "hard", "limiter"), "c_n_max")
        self.ok("list", "--def", self.xdf, "warpdrive", code=1)


    def test_names_as_printed(self):
        name = "Fuel Injection - Base (ip_tib__n__maf)"
        for d in (self.xdf, self.xml):
            self.has(self.ok("show", self.bin, "--def", d, name), "4x4 (rows x columns)")
            self.ok("explain", "--def", d, "--family", "ID60", name)
            self.apply({"name": "Engine Speed Limiter (Hard Limiter) (c_n_max)", "value": 6400}, d=d, out=f"{Path(d).suffix}.bin")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "Fuel Injection - Base (ip_igab__n__maf)", code=1), "no item of this name", "ip_tib__n__maf")
        self.has(self.ok("show", self.bin, "--def", self.xdf, "Fuel Injektion Base", code=1), "similar: ", "ip_tib__n__maf")

    def test_json_axes(self):
        """Every table names both axes with unit and points."""
        for d in (self.xdf, self.xml):
            item = json.loads(self.ok("show", self.bin, "--def", d, "--json", CRANK))["items"][0]
            self.assertEqual([(len(item[k]["values"]), item[k]["unit"]) for k in "xy"], [(4, "°C"), (2, "rpm")])
            self.assertTrue(item["x"]["name"] and item["y"]["name"])


class DiffTest(ToolCase):
    def changed(self, *put) -> str:
        return self.file("b.bin", self.car.partial(*put))

    def test_axis_and_content(self):
        axis, limit = self.car.axes["ldp_maf"][0], self.car.spot["c_n_max"]
        out = self.ok("diff", self.full, self.changed((axis + 6, b"\x40\x90"), (limit, b"\xD0"), (0x2100, b"\1")), "--def", self.xdf)
        self.has(out, "only the calibration is compared", "AXES CHANGED: 1", "CONTENT CHANGED: 1 item", "6496 -> 6656 rpm", "CELLS NOT RESAMPLED: 5",
                 "calibration checksum x2", "no item covers: 1 in 1 place", "5a -> 01")

    def test_order_does_not_matter(self):
        self.has(self.ok("diff", self.full, self.file("a.mem", self.car.memory()), "--def", self.xdf), "identical")

    def test_program_bytes_are_not_printed(self):
        mem = bytearray(self.car.memory())
        mem[0x4010] ^= 1
        out = self.ok("diff", self.file("a.mem", self.car.memory()), self.file("b.mem", bytes(mem)), "--def", self.xdf)
        self.has(out, "changed bytes in the program and boot part that no item covers: 1", "0x4010: 1 byte")
        self.assertNotIn("22 ->", out)

    def test_families_by_name(self):
        other = demo("091201", 0x80)
        out = self.ok("diff", self.bin, self.file("m3.bin", other.partial((other.spot["c_ti_min_iv"], b"\x50"))), "--def", self.xml, "--missing")
        self.has(out, "names in both definitions", "Fuel - Minimum Injection Time (new) (c_ti_min_iv): 0.352 -> 0.4266 ms",
                 "only in the definition of A: 2", "only in the definition of B: 4")
        self.assertNotIn("Ignition Timing - Base", out)
        self.has(self.ok("diff", self.bin, self.bin, "--def", self.xdf, "--def-b", self.xml), "17 names in both definitions; 17 equal")


class CheckTest(ToolCase):
    def check(self, *put, code=1, d=None, ref=False, car=None, full=False) -> str:
        car = car or self.car
        b = self.file("b.bin", (car.full if full else car.partial)(*put))
        return self.ok("check", b, "--def", d or self.xdf, *(["--ref", self.bin] if ref else []), code=code)

    def put(self, name: str, raws, size: int = 1, first: int = 0) -> tuple:
        return self.car.spot[name] + first * size, b"".join(int(r).to_bytes(size, "little") for r in raws)

    def raws(self, name: str) -> list:
        i = self.car.item(name)
        n = i["rows"] * i["cols"]
        return [int.from_bytes(self.car.cal[i["at"] + k * i["size"]:i["at"] + (k + 1) * i["size"]], "little") for k in range(n)]

    def scaled(self, k: float, *names: str) -> list:
        return [self.put(n, [round((r - 32768) * k) + 32768 if n == VANOS else round(r * k) for r in self.raws(n)], 2) for n in names]

    def test_clean(self):
        for d in (self.xdf, self.xml):
            for car in (self.car, demo("091201", 0x80)):
                if d == self.xml or car is self.car:
                    out = self.check(code=0, d=d, car=car, full=True)
                    self.has(out, "0 contradictions, 0 notes", "all 5 checksums match", "hard rev limit lies below", "not checked:", "does not judge the tune")
        self.has(self.check(code=0, ref=True), "0 contradictions, 0 notes", "no axis differs")

    def test_checksum(self):
        data = bytearray(self.car.partial())
        data[0x2100] ^= 1
        b = self.file("b.bin", bytes(data))
        self.has(self.ok("check", b, "--def", self.xdf, code=1), "1 of 3 checksums do not match")
        self.ok("check", b, "--def", self.xdf, "--no-checksums")

    def test_mixed(self):
        out = self.ok("check", self.file("b.bin", self.car.full(program="091202")), "--def", self.xdf, code=1)
        self.has(out, "two families")

    def test_axis(self):
        at = self.car.axes["ldp_n"][0]
        self.has(self.check((at + 1, b"\x05")), "does not run in one direction: point 1: 640 then 160 rpm")
        self.has(self.check((self.car.axes["ldp_vb"][0] - 1, b"\x09")), "number of points before it is 9, the table has 3")
        self.check((at + 3, b"\xD2"), code=0)

    def test_pointer(self):
        self.has(self.check((self.car.spot[FIRST] - 2, b"\x01\x01")), "no pointers to its axes")

    def test_flat_and_wiped(self):
        self.has(self.check(self.put(BASE, [500] * 16, 2)), "all 16 cells hold", "wiped or flattened")
        self.has(self.check(self.put("ip_iga_ivvt__n__maf", [128] * 16), code=0), "note: ", "right only if that was meant")
        self.has(self.check((0x2100, b"\xFF" * 200)), "200 bytes of FF in a row", "a wiped region")
        self.car.add("ip_ti_wup_test", 16, 16, 7)
        d = self.file("w.xdf", self.car.xdf())
        self.has(self.check(self.put("ip_ti_wup_test", [0] * 256), d=d, code=0), "note: ", "all inside ip_ti_wup_test")

    def test_sensor_curve(self):
        self.has(self.check(self.put("ip_tco__v_tco", [170], first=2)), "coolant temperature sensor) rises at 1 place")

    def test_maf(self):
        curve = self.raws(md.MAF_CURVE)
        self.has(self.check(self.put(md.MAF_CURVE, [100], 2, 200)), "MAF curve falls at 1 place, first at point 200 (r12 c8")
        self.has(self.check(self.put(md.MAF_CURVE, [min(r, 30000) for r in curve], 2)), "MAF curve is capped")
        self.has(self.check(self.put(md.MAF_CURVE, [min(2 * r, 65535) for r in curve], 2), code=0), "highest number the bytes hold")
        self.check(self.put(md.MAF_CURVE, [round(1.3 * r) for r in curve], 2), code=0)

    def test_maf_mode_of_the_program(self):
        at = md.MAF_MODE_AT["096001"]     # place in a full file
        for byte, part in ((b"\x42", "0 notes"), (b"\x32", "note: the program is set to the 2048 kg/h mode"), (b"\x55", "full scale of the MAF curve")):
            data = bytearray(self.car.full(program="096001"))
            data[at:at + 1] = byte
            out = self.ok("check", self.file("b.bin", bytes(data)), "--def", self.xdf, "--no-checksums")
            self.has(out, part)

    def test_load_axis(self):
        at = self.car.axes["ldp_maf"][0]
        self.has(self.check((at + 4, b"\xFF\xFF\xFF\xFF")), "points c2, c3 all stand at 1389", "counts as shorted to battery")
        self.has(self.check((at + 6, b"\xFF\xFF"), self.put("c_maf_max_diag", [255]), code=0), "the ceiling of a load is 1389")
        self.check((at + 6, (900 * 1000000 // 21194).to_bytes(2, "little")), code=0)

    def test_wiped_against_a_reference(self):
        at = self.car.axes["ldp_maf"][0]
        self.check((at, b"\xFF" * 8), ref=True)
        self.check(self.put(BASE, [0] * 16, 2), ref=True)
        wiped = self.file("z.bin", self.car.partial((at, bytes(8))))
        self.ok("check", self.bin, "--def", self.xdf, "--ref", wiped, code=1)

    def test_injectors_alone(self):
        """KNOWN holds sums of real tables; here those of the synthetic ones stand in."""
        known = {}
        for n in tool.KNOWN:
            i = self.car.item(n)
            known[n] = (zlib.crc32(self.car.cal[i["at"]:i["at"] + i["rows"] * i["cols"] * i["size"]]),)
        with mock.patch.dict(tool.KNOWN, known):
            self.has(self.check(*self.scaled(0.6, BASE)), "x0.60 of the ID60 image", "Fuel Injection - Cranking", "ip_ti_add_dly__vb")
            out = self.check(*self.scaled(0.6, BASE, CRANK, FIRST, VANOS), code=0)
            self.has(out, "note: ", "unchanged data of the injector")
            self.has(self.check(*self.scaled(0.9, BASE), code=0), "0 notes", "show only with --ref")
        self.has(self.check(*self.scaled(0.6, BASE, CRANK, FIRST, VANOS), code=0), "1 note\n", "unchanged data of the injector: c_ti_min_iv")

    def test_injectors_against_a_reference(self):
        self.has(self.check(*self.scaled(0.6, BASE, CRANK), ref=True), "multiplied by 0.600, but not by the same factor",
                 "ip_tipr_cst__tco (Fuel Injection - Cranking - Initial) unchanged")
        self.assertNotIn("(Fuel Injection - Cranking) x", self.check(*self.scaled(0.6, BASE, CRANK), ref=True))
        self.has(self.check(*self.scaled(0.6, BASE, CRANK, FIRST, VANOS), ref=True, code=0), "and so were the other")
        self.has(self.check(*self.scaled(0.9, BASE), ref=True, code=0), "note: against car.bin")
        self.has(self.check(*self.scaled(1.2, CRANK, FIRST), ref=True, code=0), "Fuel Injection - Base kept its level")
        self.has(self.check(*self.scaled(1.2, CRANK), ref=True, code=0), "0 notes")

    def test_shortest_pulse(self):
        self.has(self.check(self.put("c_ti_min_iv", [600], 2)), "shorter pulse than is allowed")

    def test_limits(self):
        self.has(self.check(self.put("c_n_max", [210])), "wrong order", "6720 above 6592 rpm")
        self.has(self.check(self.put("c_n_max", [206]), code=0), "both 6592 rpm")
        self.has(self.check(self.put("c_n_max", [235]), self.put("c_n_max_max", [238]), code=0), "run on the last row")
        self.check(self.put("c_n_max", [215]), self.put("c_n_max_max", [218]), code=0)
        self.has(self.check(self.put("c_n_max_hys", [20])), "is below")

    def test_limits_of_id12(self):
        for box in ("Manual", "Automatic"):
            car = demo("091201", 0x80)
            at = car.spot[f"Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - {box} (new)"]
            self.has(self.check((at + 4, b"\xD2"), car=car, d=self.xml), f"- {box} (new)", "6720 above 6592 rpm at r4 c0 (120 km/h)")

    def test_ignition_without_lambda(self):
        self.has(self.check(self.put("ip_igab__n__maf", [90], first=5), code=0), "differ in 1 of 16 cells", "an edit of one does not reach the other")

    def test_axis_against_a_reference(self):
        at = self.car.axes["ldp_maf"][0]
        self.has(self.check((at + 6, b"\x40\x90"), ref=True), "moved against car.bin, but these tables kept their cells")
        points = [round(v * 1.1 / 0.0211945) for v in (100, 300, 500, 700)]
        whole = (at, b"".join(p.to_bytes(2, "little") for p in points))
        self.has(self.check(whole, ref=True, code=0), "all points x1.1")
        refit = self.put("ip_igab__n__maf", [r - 3 for r in self.raws("ip_igab__n__maf")])
        self.has(self.check(whole, refit, ref=True), "is shared. 1 table got new cells", "ip_tib__n__maf, at the old points")

    def test_wrong_axis_address_beside_a_bad_point(self):
        """An axis that runs back cannot prove the right address: the wrong axis item then overlaps that of the other tables."""
        at, *rest = self.car.axes["ldp_maf"]
        self.car.axes["ldp_off"] = (at - 2, *rest)
        self.car.item("ip_tib__n__maf")["x"] = "ldp_off"
        d = self.file("off.xdf", self.car.xdf())
        self.assertNotIn("CONTRADICTION", self.ok("check", self.bin, "--def", d))
        out = self.check((at + 4, self.car.cal[at:at + 2]), d=d, ref=True)
        self.has(out, "does not run in one direction", "ldp_maf moved against car.bin, but these tables kept their cells",
                 "axis ldp_off moved against car.bin: no table with a proven address uses it")

    def test_axis_of_switches_against_a_reference(self):
        self.car.axis("ldp_sw", [20, 60, 120, 203])
        self.car.add("switch", 4, 1, [0, 0, 1, 1], y="ldp_sw")
        self.bin, d = self.file("car.bin", self.car.partial()), self.file("s.xdf", self.car.xdf())
        out = self.check((self.car.axes["ldp_sw"][0] + 2, b"\x82"), d=d, ref=True, code=0)
        self.has(out, "note: axis ldp_sw moved", "changes over at another place")

    def test_axis_with_some_points_resampled(self):
        """Two points moved. A table that follows stays out of the finding, one that follows at one point is named with the other."""
        at, load = self.car.axes["ldp_maf"][0], (100, 300, 600, 900)
        axis = (at, b"".join(round(v / 0.0211945).to_bytes(2, "little") for v in load))
        def cells(name, size, points, f=lambda new, old: old):
            raws = self.raws(name)
            out = list(raws)
            for r in range(4):
                a, b, c, d = raws[4 * r:4 * r + 4]
                want = (a, b, (c + d) / 2, f(900, d))
                for p in points:
                    out[4 * r + p] = round(want[p])
            return self.put(name, out, size)
        fuel = lambda points: cells(BASE, 2, points, lambda new, old: old * new / 700)
        iga = [cells(n, 1, (2,)) for n in ("ip_igab__n__maf", "ip_igab_cat_var__n__maf", "ip_iga_ivvt__n__maf")]
        van = cells(VANOS, 2, (2,))
        self.check(axis, fuel((2, 3)), van, *iga, ref=True, code=0)
        out = self.check(axis, fuel((2,)), van, *iga, ref=True)
        self.has(out, "4 tables got new cells", "ip_tib__n__maf at 900.003 mg/stroke")
        self.assertNotIn("ip_igab__n__maf at", out)
        out = self.check(axis, fuel((2, 3)), van, *iga[1:], ref=True)
        self.has(out, "points: ip_igab__n__maf, at the old points")
        end = (at + 6, axis[1][6:])
        self.has(self.check(end, fuel((3,)), ref=True, code=0), "note: the end of axis ldp_maf was moved out", "hold their old last cells")
        self.has(self.check(end, ref=True), "CONTRADICTION: axis ldp_maf moved", "ip_tib__n__maf, at the old points")

    def test_changed_items_without_a_rule(self):
        self.car.add("Heater - Threshold", 1, 1, 9)
        self.bin, d = self.file("car.bin", self.car.partial()), self.file("s.xdf", self.car.xdf())
        self.has(self.check(self.put("Heater - Threshold", [12]), d=d, ref=True, code=0), "1 changed item against car.bin that no rule covers: Heater - Threshold. Read")
        self.has(self.check(self.put("c_n_max", [202]), d=d, ref=True, code=0), "every item that differs from car.bin is covered")

    def test_block_of_fuel_cells(self):
        flat = [math.log(2.4 + 0.01 * r + 0.02 * c) for r in range(8) for c in range(8)]
        for factor, seen in ((1.1, True), (0.9, True), (1.03, False)):
            v = [q + (math.log(factor) if 3 <= i // 8 <= 5 and 2 <= i % 8 <= 4 else 0) for i, q in enumerate(flat)]
            size, place = max(tool.block_steps(v, 8, 8), key=lambda b: abs(b[0]))
            self.assertEqual(abs(size) >= 0.05, seen)
            if seen:
                self.assertEqual((place, size > 0), ((3, 5, 2, 4), factor > 1))

    def test_slope_of_the_maf_curve(self):
        curve = [round(0.5 * n * n) if n > 9 else 0 for n in range(256)]
        put = lambda f: self.check(self.put(md.MAF_CURVE, [round(f(i) * v) for i, v in enumerate(curve)], 2), code=0)
        self.has(put(lambda i: 0.985 if 120 <= i < 140 else 1.0), "MAF curve bends at point")
        self.has(put(lambda i: 1.3), "has no local dip of 15 % or more")
        self.has(put(lambda i: 1 + 0.03 * max(0, 1 - abs(i - 130) / 30)), "has no local dip of 15 % or more")

    def test_factor_after_a_resampled_axis(self):
        """The load axis moved and the maps were resampled and scaled: no other factor. One that was left out is still seen."""
        load, old = (100, 330, 560, 700), (100, 300, 500, 700)
        axis = (self.car.axes["ldp_maf"][0], b"".join(round(v / 0.0211945).to_bytes(2, "little") for v in load))
        def moved(name, size, k=1.0, zero=0):
            raws = self.raws(name)
            return self.put(name, [round((md.grid(old, [0], raws[4 * r:4 * r + 4], v, 0) - zero) * k + zero) for r in range(4) for v in load], size)
        iga = [moved(n, 1) for n in ("ip_igab__n__maf", "ip_igab_cat_var__n__maf", "ip_iga_ivvt__n__maf")]
        rest = [axis, moved(BASE, 2, 0.6), *self.scaled(0.6, CRANK, FIRST), *iga]
        self.has(self.check(*rest, moved(VANOS, 2, 0.6, 32768), ref=True, code=0), "multiplied by 0.600, and so were")
        self.has(self.check(*rest, moved(VANOS, 2, 1.0, 32768), ref=True), "but not by the same factor: ip_ti_ivvt__n__maf")

    def test_dead_time_with_the_factor(self):
        fuel, dead = self.scaled(0.6, BASE, CRANK, FIRST, VANOS), "ip_ti_add_dly__vb"
        put = lambda k: self.put(dead, [round(k * r) for r in self.raws(dead)])
        self.has(self.check(*fuel, put(0.6), ref=True), "CONTRADICTION: ", "so was every cell of ip_ti_add_dly__vb")
        self.assertNotIn("every cell of", self.check(*fuel, put(0.7), ref=True, code=0))
        self.assertNotIn("every cell of", self.check(*fuel, ref=True, code=0))

    def test_end_of_the_knock_axis(self):
        self.car.axis("ldpm_maf_1_9", [41, 60, 78, 92], eq="X*5.447", units="mg/stroke")
        self.car.add("knock", 4, 4, [1 + c for r in range(4) for c in range(4)], x="ldpm_maf_1_9", y="ldp_n")
        self.bin, d = self.file("car.bin", self.car.partial()), self.file("s.xdf", self.car.xdf())
        end = (self.car.axes["ldp_maf"][0] + 6, round(900 / 0.0211945).to_bytes(2, "little"))
        knock = (self.car.axes["ldpm_maf_1_9"][0] + 3, b"\x90")
        text = "was extended from 700 to 900 mg/stroke, the load axis of the knock tables, ldpm_maf_1_9, was not: 501 before, 501 now"
        self.has(self.check(end, d=d, ref=True), text)
        for put, ref in (((end, knock), True), ((), True), ((end,), False)):
            out = self.ok("check", self.file("b.bin", self.car.partial(*put)), "--def", d, *(["--ref", self.bin] if ref else []), code=1 if put and ref else 0)
            self.assertNotIn("knock tables", out)

    def test_reach_of_the_maf_threshold(self):
        top = self.raws(md.MAF_CURVE)[-1] / 64
        self.has(self.check(code=0), f"1002 mg/stroke, can be reached up to {top * 1e6 / 180 / (184 * 5.447):.0f} rpm")

    def test_slope_is_measured_on_the_curve(self):
        curve = [20 * n for n in range(256)]
        low = list(curve)
        for i in range(120, 256):
            low[i] -= 5 * min(i - 119, 6)      # six points rise by 15 instead of 20
        dips = tool.slope_dips(low, 1)
        self.assertEqual(max(dips, key=lambda t: t[0])[:2], (0.25, 119))
        out = self.check(self.put(md.MAF_CURVE, [0] * 10 + low[10:], 2), code=0)
        self.has(out, "rises from r7 c7 to r7 c10, 37.188 to 37.891 kg/h = 0.234 per point. That is 25 % less", "= 0.312 per point)")
        steps = [v + 60 * (i >= 120) + 60 * (i >= 132) for i, v in enumerate(curve)]    # between two jumps the slope is that of the rest
        self.assertLess(max(tool.slope_dips(steps, 1))[0], 0.01)

    def test_injection_axes_take_the_factor(self):
        self.car.axis("ldp_ti", [328, 1000, 3000, 8000], 2, MS, "ms")
        self.car.add("ip_soi__n__ti", 4, 4, [r + 9 * c for r in range(4) for c in range(4)], units="°CRK", x="ldp_ti", y="ldp_n")
        self.bin, d = self.file("car.bin", self.car.partial()), self.file("s.xdf", self.car.xdf())
        axis = (self.car.axes["ldp_ti"][0], b"".join(round(0.6 * v).to_bytes(2, "little") for v in (328, 1000, 3000, 8000)))
        fuel = self.scaled(0.6, BASE, CRANK, FIRST, VANOS)
        self.has(self.check(*fuel, axis, d=d, ref=True, code=0), "took the factor of the base fuel, x0.600")
        self.has(self.check(axis, d=d, ref=True, code=0), "note: axis ldp_ti: all points x0.6")
        self.has(self.check(*fuel, d=d, ref=True, code=0), "but not these small ones")

    def test_vanos_fuel_scaled_as_stored(self):
        raw = self.put(VANOS, [round(0.6 * r) for r in self.raws(VANOS)], 2)
        self.has(self.check(*self.scaled(0.6, BASE, CRANK, FIRST), raw, ref=True), "is 0 or less in 16 cells", "changed, but not by one factor")

    def test_base_fuel_flat_over_load(self):
        rows = self.raws(BASE)
        for r in range(4):
            rows[4 * r + 3] = rows[4 * r + 2]
        self.has(self.check(self.put(BASE, rows, 2)), "does not follow the load in most rows of c3 (700 mg/stroke)")

    def test_one_gearbox(self):
        car = demo("091201", 0x80)
        self.bin = self.file("m3.bin", car.partial())
        at = car.spot["Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Automatic (new)"]
        self.has(self.check((at, b"\xD3"), car=car, d=self.xml, ref=True, code=0), "right only if the file is for that gearbox alone")
        at2 = car.spot["Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)"]
        raised = [(a, b"\xD4" * 4) for a in (at, at2)]
        self.has(self.check(*raised, car=car, d=self.xml, ref=True, code=0), "was raised but not at r4 c0 (120 km/h)")

    def test_broken_chain(self):
        self.has(self.check((0x50, b"\xFF\xFF")), "the chain of the calibration checksums ends at", "a segment start was overwritten")
        self.has(self.check((0x4000, b"\x12")), "bytes behind the last checksum are used", "apply --cal-only")

    def test_last_segment_with_another_end(self):
        """The sum was made to match at the wrong place, as a repair would do it."""
        data = bytearray(self.car.partial((0x2002, b"\x02\x30")))
        start = int.from_bytes(data[14:16], "big")
        data[0x3002:0x3004] = crc(bytes(data[0x2002:0x3002]), start).to_bytes(2, "little")
        self.has(self.ok("check", self.file("b.bin", bytes(data)), "--def", self.xdf, code=1), "all 3 checksums match", "last sum at +0x3002")
        data[0x2500] ^= 1
        bad, empty = self.file("c.bin", bytes(data)), self.file("c.json", '{"changes": []}')
        self.refused("the sums are not repaired", "apply", bad, empty, "-o", self.dir / "r.bin")
        self.assertFalse((self.dir / "r.bin").exists())
        with mock.patch.dict(md.CHAINS, clear=True):
            self.has(self.ok("apply", bad, empty, "-o", self.dir / "r.bin"), "not provable: whether calibration segment 3 ends")
            self.has(self.check(code=0), "not checked: number and end of the calibration segments")

    def test_rules_name_what_they_lack(self):
        gone = ("c_ti_min_iv", "c_maf_max_diag", "c_n_max_hys", VANOS)
        self.car.items = [i for i in self.car.items if i["name"] not in gone]
        out = self.check(d=self.file("few.xdf", self.car.xdf()), code=0)
        left = "\n".join(t for t in out.splitlines() if t.startswith("not checked: "))
        self.has(left, *gone)
        self.car.items, self.car.axes = [self.car.item("c_n_max")], {}
        out = self.check(d=self.file("one.xdf", self.car.xdf()), code=0)
        self.has(out, "its addresses are untested")
        self.assertNotIn("holds: 0", out)

    def test_reference_of_another_family(self):
        self.refused("another family", "check", self.bin, "--def", self.xdf, "--ref", self.file("m3.bin", demo("091201").partial()))


class ApplyTest(ToolCase):
    def test_edit_keeps_kind_and_sums(self):
        for name, data, at in (("a.bin", self.car.partial(), 0), ("b.bin", self.car.full(), 0x14000), ("c.mem", self.car.memory(), 0x10000)):
            out = self.apply({"name": "c_n_max", "value": 6700, "reason": "test"}, src=self.file(name, data), out="out_" + name)
            self.has(out, "reason: test", "old 6496, requested 6700, stored 6688 (raw 203 -> 209, rounded by -12)", "calibration segment 2")
            new = (self.dir / ("out_" + name)).read_bytes()
            differ = [i for i in range(len(data)) if data[i] != new[i]]
            self.assertEqual(differ[0], at + self.car.spot["c_n_max"])
            self.assertTrue(set(differ[1:]) <= {at + 0x2000, at + 0x2001})
            self.assertTrue(all(c.ok for c in md.checksums(md.open_image(self.dir / ("out_" + name)))))
            self.assertEqual(Path(self.dir / name).read_bytes(), data)

    def test_ways(self):
        out = self.apply({"name": BASE, "scale": 0.5}, {"name": "ip_ti_add_dly__vb", "cells": [{"row": 1, "col": 0, "raw": 90}]},
                         {"name": "ip_igab__n__maf", "cells": "all", "value": 20}, {"name": f"{BASE}.x", "cells": [{"row": 0, "col": 3, "value": 750}]})
        self.has(out, "ratio 0.5", "raw 100 -> 90", "AXIS of 5 tables", "ip_tib__n__maf (also changed here)")

    def test_bits(self):
        self.car.add("Byte 7 - Test (new)", 1, 1, 9, bits=((3, "purge"), (4, "calibration check off")))
        src, d = self.file("a.bin", self.car.partial()), self.file("a.xml", roms(self.car))
        out = self.apply({"name": "Byte 7 - Test (new)", "bit": 4, "value": 1}, {"name": "Byte 7 - Test (new)", "bit": 3, "value": 0}, src=src, d=d)
        self.has(out, "bit 4: 0 -> 1  calibration check off (byte 0x09 -> 0x11)")
        self.assertEqual((self.dir / "out.bin").read_bytes()[self.car.spot["Byte 7 - Test (new)"]], 0x11)
        for order in (range(8), reversed(range(8))):    # raw 9: bits 0 and 3 are set
            changes = [{"name": "Byte 7 - Test (new)", "bit": b, "value": 0} for b in order]
            self.has(self.apply(*changes, src=src, d=d, out=f"all{changes[0]['bit']}.bin"), "8 values requested, 2 changed; 6 already stored that way")
        self.has(self.apply({"name": "Byte 7 - Test (new)", "bit": 9, "value": 1}, src=src, d=d, out="o2.bin", code=2), "0 to 7")

    def test_refused_changes(self):
        one = {"row": 0, "col": 0}
        for change, part in (({"name": "nope", "value": 1}, "no item"), ({"name": "c_n_max", "value": 9000}, "outside what the bytes can hold"),
                             ({"name": BASE, "value": 1}, 'add "cells": "all"'), ({"name": BASE, "cells": [dict(one, row=4, value=1)]}, "outside the 4x4"),
                             ({"name": "c_n_max", "value": 1, "raw": 1}, "give one of"), ({"name": BASE, "scale": 30}, "at most x"),
                             ({"name": "c_n_max", "value": 6400, "why": ""}, "unknown keys"), ({"value": 1}, 'needs a "name"'),
                             ({"name": BASE, "cells": [dict(one, value=1), dict(one, value=2)]}, "already set by"),
                             ({"name": "c_n_max", "value": True}, "c_n_max")):
            self.has(self.apply(change, code=2), part)
            self.assertFalse((self.dir / "out.bin").exists())

    def test_ids_and_sums_are_guarded(self):
        self.car.items.append(dict(self.car.item("c_n_max"), name="id text", title="id text", at=0x0D))
        self.car.items.append(dict(self.car.item("c_n_max"), name="sum", title="sum", at=0x2000))
        for name, part in (("id text", "calibration text"), ("sum", "calibration checksum")):
            self.has(self.apply({"name": name, "raw": 1}, d=self.file("g.xdf", self.car.xdf()), code=2), part)

    def test_pointers_and_point_counts_are_guarded(self):
        for name, at in (("count", self.car.axes["ldp_n"][0] - 1), ("pointer", self.car.spot[BASE] - 2)):
            self.car.items.append(dict(self.car.item("c_n_max"), name=name, title=name, at=at))
        for name, part in (("count", "number of points of"), ("pointer", "pointers of ip_tib__n__maf")):
            self.has(self.apply({"name": name, "raw": 1}, d=self.file("g.xdf", self.car.xdf()), code=2), part)

    def test_control_characters_are_not_printed(self):
        out = self.apply({"name": "c_n_max", "value": 6400, "reason": "a\x1b[31mb\nc"})
        self.has(out, "reason: a [31mb c")
        self.assertNotIn("\x1b", out)

    def test_wrong_definition(self):
        self.has(self.apply({"name": "c_n_max", "value": 6400}, d=self.file("o.xdf", demo("091201", 0x80).xdf()), code=2), "does not fit")
        self.has(self.apply({"name": "c_n_max", "value": 6400}, src=self.file("m.bin", self.car.full(program="091202")), code=2), "two families")
        self.car.items = [self.car.item("c_n_max")]
        self.car.axes = {}
        self.has(self.apply({"name": "c_n_max", "value": 6400}, d=self.file("n.xdf", self.car.xdf()), code=2), "no table that the bytes could prove")

    def test_wrong_entry_alone_is_refused(self):
        self.car.item("ip_ti_add_dly__vb")["at"] = 0x2800
        d = self.file("w.xdf", self.car.xdf())
        self.has(self.apply({"name": "ip_ti_add_dly__vb", "scale": 1.1}, d=d, code=2), "no pointers to its axes")
        self.apply({"name": "c_n_max", "value": 6400}, d=d)

    def test_shared_bytes(self):
        self.car.items.append(dict(self.car.item("c_n_max"), name="two limits", title="two limits", rows=1, cols=2))
        out = self.apply({"name": "c_n_max", "value": 6400}, d=self.file("s.xdf", self.car.xdf()))
        self.has(out, "WARNING: this also changed two limits")

    def test_never_overwrites(self):
        self.refused("never overwrites", "apply", self.bin, self.file("c.json", '{"changes": []}'), "-o", self.full)
        self.refused(".bin or .mem", "apply", self.bin, self.file("c.json", '{"changes": []}'), "-o", self.dir / "x.txt")

    def test_repair(self):
        empty = self.file("c.json", '{"changes": []}')
        self.refused("nothing was written", "apply", self.full, empty, "-o", self.dir / "o.bin")
        mem = bytearray(self.car.memory())
        mem[0x4010] ^= 1
        mem[0x10100] ^= 1
        out = self.ok("apply", self.file("bad.mem", bytes(mem)), empty, "-o", self.dir / "o.mem")
        self.has(out, "WARNING: the input had wrong checksums", "program at 0x2050: was wrong in the input")
        self.assertTrue(all(c.ok for c in md.checksums(md.open_image(self.dir / "o.mem"))))
        out = self.apply({"name": "c_n_max", "value": 6400}, src=str(self.dir / "bad.mem"), code=1)
        self.has(out, "program at 0x2050: WRONG, NOT corrected", "exit code 1")

    def test_a_write_to_the_place_of_the_other_order(self):
        at = self.car.spot["c_n_max"]
        data = {"wrong.bin": bytearray(self.car.full()), "wrong.mem": bytearray(self.car.memory())}
        data["wrong.bin"][0x10000 + at], data["wrong.mem"][0x14000 + at] = 0xD8, 0xD8
        for name in data:
            out = self.ok("info", self.file(name, bytes(data[name])), "--def", self.xdf)
            self.has(out, "unknown bytes: 1 behind", ": D8\n", "is the place of c_n_max", "the stray bytes read 6912 rpm", "the item itself holds 6496 rpm")
            self.assertNotIn("is the place of", self.ok("info", self.dir / name))
        far = bytearray(self.car.full())
        far[0x12100] = 1                        # CPU 0x16100: behind the calibration
        self.has(self.ok("info", self.file("far.bin", bytes(far))), "unknown bytes: 1 behind", "0x12100: 01")

    def test_info_names_a_definition(self):
        self.has(self.ok("info", self.full), "MS41_Diolum_Definitions.xml", "MS41 ECU Definitions.xml", "it is ID42, ID60 and ID85, each with",
                 "entry for a full file", "8160 rpm")
        self.has(self.ok("info", self.file("m.bin", demo("091201").partial())), "Definitions.xml")
        self.assertNotIn("alone says too little", self.ok("info", self.dir / "m.bin"))

    def test_order_of_the_blocks(self):
        empty, mem = self.file("c.json", '{"changes": []}'), self.file("car.mem", self.car.memory())
        self.has(self.ok("info", mem), "WARNING: a flash tool expects", "apply --order file")
        self.assertNotIn("--order", self.ok("info", self.full))
        self.has(self.ok("apply", mem, empty, "--order", "file", "-o", self.dir / "f.bin"), "order changed")
        self.assertEqual((self.dir / "f.bin").read_bytes(), self.car.full())
        self.ok("apply", self.full, empty, "--order", "cpu", "-o", self.dir / "m.mem")
        self.assertEqual((self.dir / "m.mem").read_bytes(), self.car.memory())
        self.refused("nothing was written", "apply", self.full, empty, "--order", "file", "-o", self.dir / "same.bin")
        self.refused("one order only", "apply", self.bin, empty, "--order", "file", "-o", self.dir / "p.bin")
        self.apply({"name": "c_n_max", "value": 6400}, src=mem, more=("--order", "file"))
        self.assertTrue(all(c.ok for c in md.checksums(md.open_image(self.dir / "out.bin"))))

    def test_unknown_bytes_behind_the_segments(self):
        full = self.file("u.bin", self.car.full((0x4000, b"\x12\x13")))
        self.has(self.ok("info", full), "unknown bytes: 2 behind the last calibration segment", "+0x4000")
        self.assertNotIn("unknown bytes", self.ok("info", self.full))
        self.has(self.ok("apply", full, self.file("c.json", '{"changes": []}'), "--cal-only", "-o", self.dir / "o.bin"), "copied along: 2 unknown bytes")

    def test_calibration_cut(self):
        out = self.ok("apply", self.full, self.file("c.json", '{"changes": []}'), "--cal-only", "-o", self.dir / "o.bin")
        self.has(out, "a 24 KB partial")
        self.assertEqual((self.dir / "o.bin").read_bytes(), self.car.partial())
        self.refused("a partial file already", "apply", self.bin, self.file("c.json", '{"changes": []}'), "--cal-only", "-o", self.dir / "p.bin")


if __name__ == "__main__":
    unittest.main()
