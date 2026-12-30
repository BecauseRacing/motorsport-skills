"""Tests for link_log.py on synthetic logs.

`Drive` writes the log of an engine whose needed fuel is known: measured lambda = target x needed fuel / given fuel. So
every test of `ve` knows the right answer. The engine holds points on the breakpoints, with short transitions between.
"""

from __future__ import annotations

import json
import random
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_link_defs import FolderTest, csv_bytes, ld, lte_text, native_bytes, run_tool  # noqa: E402
import link_log as tool  # noqa: E402
import link_table  # noqa: E402

XS, YS = [1000, 2000, 3000, 4000, 5000, 6000], [-60, -40, -20, 0, 20, 40, 60]
BAP = 100.0


class Drive:
    """need(rpm, mgp): percent of fuel the table is short. Everything else is an option."""

    def __init__(self, need=lambda x, y: 0.0, seed=1, sensor=1.0, trim_on=False, clip=None, ect=88.0, target=None, rounds=3,
                 iat=0.0, noise=True, delay=0.2, hold=3.0, knock=lambda x, y: 0.0,
                 trim_max=15.0):
        rnd = random.Random(seed)
        self.t, self.col = [], {k: [] for k in ("rpm", "map", "mgp", "tps", "lam", "tgt", "ect", "cl", "cut", "accel", "iat",
                                                "ft", "epw", "knock")}
        target = target or (lambda y: 0.93 - 0.07 * max(-1.0, min(1.0, y / 20)))
        points = [(x, y) for x in XS for y in YS] * rounds
        rnd.shuffle(points)
        x0, y0, t, trim, gas = 1000.0, -60.0, 0.0, 0.0, []       # gas: lambda on its way to the sensor
        for x, y in points:
            for k in range(round(hold / 0.05)):     # 0.5 s transition, then steady
                f = min(1.0, k / 10)
                rpm, mgp = x0 + (x - x0) * f, y0 + (y - y0) * f
                seen = mgp + rnd.gauss(0, 0.3) if noise else mgp
                sensor_mgp = min(seen, clip) if clip is not None else seen
                extra = knock(rpm, mgp)
                fuel = (sensor_mgp + BAP) * (1 + (iat + trim + extra) / 100)
                needed = (mgp + BAP) * (1 + need(rpm, mgp) / 100) * (1 + iat / 100)
                tgt = target(sensor_mgp)
                gas.append(tgt * needed / fuel)
                lam = gas[max(0, len(gas) - 1 - round(delay / 0.05))] * sensor * (1 + rnd.gauss(0, 0.003))
                if trim_on:
                    trim = max(-trim_max, min(trim_max, trim + (lam / tgt - 1) * 12))
                row = {"rpm": round(rpm + rnd.gauss(0, 4)), "map": round(sensor_mgp + BAP, 1), "mgp": round(sensor_mgp, 1),
                       "tps": round((mgp + 70) / 1.35, 1), "lam": round(lam, 3), "tgt": round(tgt, 3), "ect": ect,
                       "cl": round(trim, 1), "cut": 0, "accel": 0.2 if k < 10 and y > y0 else 0, "iat": iat, "ft": 60,
                       "epw": round((mgp + BAP) / 20, 3), "knock": round(extra, 1)}
                for key, v in row.items():
                    self.col[key].append(v)
                self.t.append(round(t, 3))
                t += 0.05
            x0, y0 = x, y

    NAMES = {"rpm": ("Engine Speed", "RPM"), "map": ("MAP", "kPa"), "mgp": ("MGP", "kPa"), "tps": ("TPS (Main)", "%"),
             "lam": ("Lambda 1", "Lambda"), "tgt": ("AFR/Lambda Target", "Lambda"), "ect": ("ECT", "°C"),
             "cl": ("CL Lambda  Fuel  Corr.", "%"), "cut": ("% Fuel Cut", "%"), "accel": ("Accel Fuel", "ms"),
             "iat": ("IAT Fuel Corr.", "%"), "ft": ("Fuel Table 1", "%"), "epw": ("Injection Effective PW", "ms"),
             "knock": ("Knock F-Trim Inj 2", "%")}

    def channels(self, leave_out=(), extra=()):
        n = len(self.t)
        chans = [(*self.NAMES[k], v) for k, v in self.col.items() if k not in leave_out]
        return chans + [("BAP", "kPa", [BAP] * n), ("CL Lambda LT corr.", "%", [0] * n)] + list(extra)

    def csv(self, **kw):
        return csv_bytes(self.t, self.channels(**kw))


def region(x, y):
    """8 % short around 3000 to 4000 RPM and 0 to 20 kPa, fading to 0 at the next breakpoints."""
    fx = max(0.0, 1 - max(0, 3000 - x, x - 4000) / 1000)
    fy = max(0.0, 1 - max(0, 0 - y, y - 20) / 20)
    return 8 * fx * fy


class VeTest(FolderTest):
    def setUp(self):
        super().setUp()
        self.table = self.file("fuel.lte", lte_text(XS, YS, [[60] * len(XS) for _ in YS], x_pad=16, y_pad=13))

    def ve(self, drive, *args, table=True, **kw):
        path = self.file("run.csv", drive.csv(**kw))
        code, out, err = run_tool(tool, "ve", path, *(["--table", self.table] if table else []), "--json", *args)
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertEqual(res["verdict"] == "CHANGE", res["changes"] is not None)
        return res

    def values(self, res):
        self.assertEqual(res["verdict"], "CHANGE", res["why"])
        return {(c["x"], c["y"]): c["scale_percent"] for c in res["changes"]["changes"][0]["cells"]}

    def test_table_short_in_a_region(self):
        got = self.values(self.ve(Drive(region)))
        self.assertEqual(set(got), {(3000, 0), (4000, 0), (3000, 20), (4000, 20)})
        for v in got.values():
            self.assertAlmostEqual(v, 8, delta=0.8)

    def test_right_table_and_rich_target_need_nothing(self):
        for drive in (Drive(), Drive(target=lambda y: 0.81 - 0.09 * max(-1.0, min(1.0, y / 20))), Drive(iat=3.0)):
            res = self.ve(drive)
            self.assertEqual(res["verdict"], "NO CHANGE", res["why"])

    def test_closed_loop_trim_is_counted_in(self):
        drive = Drive(region, trim_on=True)
        steady = list(zip(drive.col["lam"], drive.col["tgt"]))[59::60]   # the last row of every hold
        self.assertLess(max(abs(a / b - 1) for a, b in steady), 0.03)      # lambda alone looks right
        self.assertAlmostEqual(self.values(self.ve(drive))[(3000, 0)], 8, delta=1.2)

    def test_trim_at_its_limit_says_the_engine_ran_lean(self):
        said = "leaner than target there. If that value is the closed loop clamp"
        res = self.ve(Drive(region, trim_on=True, trim_max=3.0))
        self.assertAlmostEqual(self.values(res)[(3000, 0)], 8, delta=1.2)
        text = " ".join(res["warnings"])
        self.assertIn(said, text)
        self.assertIn("(+3.0%) in 4 of the cells", text)
        for drive in (Drive(region, trim_on=True), Drive(region), Drive(trim_on=True, trim_max=3.0)):
            self.assertNotIn(said, " ".join(self.ve(drive)["warnings"]))
        frozen = Drive(region)                       # a trim that never moves has not run into a clamp
        frozen.col["cl"] = [2.0] * len(frozen.col["cl"])
        self.assertNotIn(said, " ".join(self.ve(frozen)["warnings"]))

    def test_load_option_is_the_table_axis(self):
        text = " ".join(run_tool(tool, "ve", "--help")[1].split())
        self.assertIn("channel of the table's Y axis", text)

    def test_hidden_trim_is_undecided(self):
        res = self.ve(Drive(region, trim_on=True), leave_out=("cl",))
        self.assertEqual(res["verdict"], "UNDECIDED")
        self.assertIn("closed loop trim may hide", res["why"][0])

    def test_percent_trims_add(self):
        got = self.values(self.ve(Drive(region, trim_on=True, iat=20.0)))
        self.assertAlmostEqual(got[(4000, 20)], 8, delta=1.2)      # the trim itself reads 9.6

    def test_same_error_everywhere_gives_no_values(self):
        for drive in (Drive(sensor=1.05), Drive(sensor=1.05, trim_on=True)):
            res = self.ve(drive)
            self.assertEqual(res["verdict"], "COMMON ERROR", res["why"])
            self.assertIn("sensor", res["why"][0])
        self.assertEqual(self.ve(Drive(sensor=1.05), "--causes-checked")["verdict"], "CHANGE")

    def test_common_error_says_what_to_do(self):
        for sensor, master, flow in ((1.05, 1.05, 1 / 1.05), (0.95, 0.95, 1 / 0.95)):
            text = self.ve(Drive(sensor=sensor))["why"][0]
            self.assertIn("--causes-checked is for after they were reported", text)
            got = [float(v) for v in re.findall(r" x (\d\.\d{3})", text)]       # Master Fuel, then injector flow
            self.assertAlmostEqual(got[0], master, delta=0.005)
            self.assertAlmostEqual(got[1], flow, delta=0.005)

    def test_few_cells_cannot_tell_table_from_sensor(self):
        drive = Drive(sensor=1.06)
        keep = [i for i, x in enumerate(drive.col["rpm"]) if 2900 < x < 3100 and abs(drive.col["mgp"][i]) < 3]
        drive.t = [round(k * 0.05, 3) for k in range(len(keep))]
        drive.col = {k: [v[i] for i in keep] for k, v in drive.col.items()}
        res = self.ve(drive)
        self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
        self.assertIn("too few to tell", res["why"][0])

    def test_clipped_map_leaves_out_its_rows_only(self):
        res = self.ve(Drive(clip=25.0))
        self.assertEqual(res["verdict"], "NO CHANGE", res["why"])
        self.assertIn("CLIPPED at 125", " ".join(res["why"]))
        self.assertTrue(all(not c["change"] for c in res["cells"]))
        res = self.ve(Drive(lambda x, y: region(x, y + 60), clip=45.0))      # 8 % short at -60 and -40, far below
        self.assertEqual({k[1] for k in self.values(res)}, {-60, -40})
        out = run_tool(tool, "ve", self.dir / "run.csv", "--table", self.table)[1].splitlines()[0]
        self.assertTrue(out.startswith("CHANGE: 4 of "), out)
        self.assertIn("CLIPPED at 145", out)
        self.assertIn("rows 40, 60", out)
        self.assertIn("MAP Limit and closed loop boost do not see the pressure rise", out)
        self.ve(Drive(clip=25.0))
        code, out, _ = run_tool(tool, "clipped", self.dir / "run.csv")
        self.assertEqual(code, 1)
        self.assertIn("MAP [kPa]", out)

    def test_clipped_map_with_long_running_just_below_the_clip(self):
        for clip in (40.5, 41.0, 42.0):                 # the 40 kPa points are held as long as the clipped ones
            res = self.ve(Drive(clip=clip))
            self.assertEqual(res["verdict"], "NO CHANGE", res["why"])
            self.assertIn("CLIPPED at 14", " ".join(res["why"]))

    def test_steady_load_is_not_a_clipped_sensor(self):
        res = self.ve(Drive(region, noise=False))       # every load is held exactly, the highest too
        self.assertEqual(res["verdict"], "CHANGE", res["why"])
        self.assertIn("could be steady", " ".join(res["warnings"]))

    def test_cold_engine(self):
        res = self.ve(Drive(ect=45.0, sensor=0.9))
        self.assertEqual((res["verdict"], res["used"]), ("UNDECIDED", 0))
        self.assertIn("not warm", res["why"][0])

    def test_cut_samples_are_left_out(self):
        drive = Drive()
        for i, y in enumerate(drive.col["mgp"]):
            if y < -50:
                drive.col["cut"][i], drive.col["lam"][i] = 100, 1.35
        res = self.ve(drive)
        self.assertEqual(res["verdict"], "NO CHANGE", res["why"])
        self.assertTrue(any("fuel cut" in r["reason"] and r["flagged"] for r in res["rejected"]))

    def test_lambda_status_and_zero(self):
        drive = Drive()
        n = len(drive.t)
        for k in range(n // 2):
            drive.col["lam"][k] = 0
        res = self.ve(drive, extra=[("Lambda 1 Status", "", [5 if k < n // 2 else 6 for k in range(n)])])
        self.assertEqual(res["verdict"], "NO CHANGE", res["why"])
        self.assertTrue(any("not 6 Operating" in r["reason"] for r in res["rejected"]))

    def test_falling_fuel_pressure_is_named(self):
        drive = Drive(lambda x, y: 8 if x * (y + 100) > 600000 else 0)
        press = [400 + y - (70 if x * (y + 100) > 550000 else 0) for x, y in zip(drive.col["rpm"], drive.col["mgp"])]
        res = self.ve(drive, extra=[("Fuel Pressure", "kPa", press)])
        self.assertIn("FUEL PRESSURE", " ".join(res["warnings"]))
        self.assertNotEqual(res["verdict"], "CHANGE", res["why"])

    def test_error_that_follows_the_pulse_is_a_dead_time_question(self):
        res = self.ve(Drive(lambda x, y: 100 * 0.35 / ((y + 100) / 20)))
        self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
        self.assertIn("dead time", res["why"][0])

    def test_cap(self):
        cells = [c for c in self.ve(Drive(lambda x, y: 3.4 * region(x, y)))["cells"] if c["change"]]
        self.assertEqual(max(c["change"] for c in cells), 15)
        self.assertTrue(any("CAPPED: find the cause first" in c["note"] for c in cells))

    def test_wrong_table_is_noticed(self):
        self.table = self.file("other.lte", lte_text(XS, YS, [[70] * len(XS) for _ in YS]))
        res = self.ve(Drive(region))
        self.assertEqual(res["verdict"], "UNDECIDED")
        self.assertIn("another tune", res["why"][0])

    def test_units_afr_and_psi_give_the_same_answer(self):
        drive = Drive(region)
        base = self.values(self.ve(drive))
        chans = []
        for name, unit, vals in drive.channels():
            if unit == "Lambda":
                unit, vals = "AFR", [round(v * 14.7, 2) for v in vals]
            if unit == "kPa":
                unit, vals = "psi", [round(v / 6.894757, 3) for v in vals]
            chans.append((name, unit, vals))
        path = self.file("us.csv", csv_bytes(drive.t, chans))
        got = self.values(json.loads(run_tool(tool, "ve", path, "--table", self.table, "--json")[1]))
        self.assertEqual(set(got), set(base))
        for k, v in got.items():
            self.assertAlmostEqual(v, base[k], delta=0.5)

    def test_mixed_units_are_refused(self):
        drive = Drive(rounds=1)
        chans = [(n, "AFR" if n == "Lambda 1" else u, v) for n, u, v in drive.channels()]
        code, _, err = run_tool(tool, "ve", self.file("m.csv", csv_bytes(drive.t, chans)), "--table", self.table)
        self.assertEqual(code, 2)
        self.assertIn("not guessed", err)

    def test_without_a_table(self):
        res = self.ve(Drive(region), "--load", "MGP", "--rpm-axis", "1000,2000,3000,4000,5000,6000",
                      "--load-axis=-60,-40,-20,0,20,40,60", table=False)
        self.assertEqual(res["verdict"], "CHANGE")
        self.assertNotIn("old", res["changes"]["changes"][0]["cells"][0])
        self.assertEqual(run_tool(tool, "ve", self.dir / "run.csv")[0], 2)

    def test_out_goes_through_link_table(self):
        path = self.file("run.csv", Drive(region).csv())
        out = self.dir / "c.json"
        text = run_tool(tool, "ve", path, "--table", self.table, "--out", out)[1]
        self.assertTrue(text.startswith("CHANGE: 4 of 42 cells"), text)
        self.assertEqual(run_tool(tool, "ve", path, "--table", self.table, "--out", out)[0], 2)      # never overwrites
        doc = json.loads(out.read_text())
        self.assertEqual((doc["verdict"], doc["need_second_visit"], doc["one_visit"]), ("CHANGE", 0, 0))
        self.assertIn("4 of 42 cells", doc["why"][0])
        code, text, err = run_tool(link_table, "apply", self.table, out, "-o", self.dir / "new.lte")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(ld.read_lte(self.dir / "new.lte").at(3000, 0), 64.8, delta=0.5)
        # a second step on the changed table is refused: the old values do not fit any more
        self.assertEqual(run_tool(link_table, "apply", self.dir / "new.lte", out, "-o", self.dir / "n2.lte")[0], 2)
        run_tool(tool, "ve", self.file("ok.csv", Drive().csv()), "--table", self.table, "--out", self.dir / "none.json")
        self.assertFalse((self.dir / "none.json").exists())

    # --- one test per finding of the first review

    def test_knock_fuel_trim_is_not_a_table_error(self):
        res = self.ve(Drive(knock=lambda x, y: 6.0 if x > 3500 else 0.0))
        self.assertNotEqual(res["verdict"], "CHANGE", res["why"])
        self.assertTrue(any("nock fuel trim" in r["reason"] and r["flagged"] for r in res["rejected"]))

    def test_every_percent_trim_has_a_place(self):
        drive = Drive(rounds=1)
        n = len(drive.t)
        for name, unit in (("Gear Shift Fuel Trim", "%"), ("Launch Fuel Trim", "%"), ("Anti-lag Fuel Trim", "%"),
                           ("Anti-lag Fuel Correction", "%"), ("Limit Fuel Trim", "%"), ("Nitrous Fuel Trim", "g/s"),
                           ("Nitrous Lambda Trim", "Lambda"), ("Knock F-Trim Cyl 1", "%"), ("AC Fuel Trim", "ms"),
                           ("Eng Fan Trim", "ms"), ("Warm Up Enrichment", "%"), ("Crank Enrich", "%")):
            res = self.ve(drive, extra=[(name, unit, [4] * n)])
            self.assertEqual(res["used"], 0, name)
        for name in ("Fuel 4D Table", "FTrim Cylinder 2", "Some New Fuel Trim"):
            res = self.ve(drive, extra=[(name, "%", [4] * n)])
            self.assertIn(name.split(" 2")[0], " ".join(res["warnings"]), name)

    def test_cells_seen_once_make_it_undecided(self):
        res = self.ve(Drive(lambda x, y: 0.575 * region(x, y), rounds=1))
        self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
        self.assertIn("second visit", res["why"][0])
        self.assertIn("4 cell", res["why"][0])

    def test_one_visit_is_enough_for_a_large_error(self):
        """A dyno sweep holds each cell once. Values come from 5 % up, are right, and none lands on a right cell."""
        res = self.ve(Drive(region, rounds=1))
        got = self.values(res)
        self.assertEqual(set(got), {(3000, 0), (4000, 0), (3000, 20), (4000, 20)})
        for v in got.values():
            self.assertAlmostEqual(v, 8, delta=0.5)
        self.assertTrue(all(c["note"] == ["one visit only"] for c in res["cells"] if c["change"]))
        self.assertEqual((res["changes"]["one_visit"], res["changes"]["need_second_visit"]), (4, 0))
        out = run_tool(tool, "ve", self.dir / "run.csv", "--table", self.table)[1]
        self.assertIn("normal in a steady sweep", out)
        self.assertNotIn("normal in a steady sweep", self.text(Drive(region)))
        slow = self.ve(Drive(region, rounds=1), "--delay", "0.6")      # the tail of the transition is in the visit
        self.assertEqual((slow["verdict"], slow["need_second_visit"]), ("UNDECIDED", 4), slow["why"])

    def test_delay_is_measured_on_the_target_steps_of_throttle_moves(self):
        """Throttle moves make the target steps: without those rows noise picked 0.5 s and one visit gave no value."""
        for trim_on, delay in ((False, 0.2), (True, 0.2), (True, 0.8)):
            for seed in (1, 2, 5):
                with self.subTest(trim_on=trim_on, delay=delay, seed=seed):
                    drive = Drive(region, seed=seed, rounds=1, delay=delay, trim_on=trim_on)
                    drive.t = drive.t[::2]                                                     # 10 Hz
                    drive.col = {k: v[::2] for k, v in drive.col.items()}
                    res = self.ve(drive)
                    self.assertAlmostEqual(res["delay"], delay, delta=0.06)
                    self.assertEqual(res["verdict"], "CHANGE" if delay < 0.5 else "UNDECIDED", res["why"])

    def text(self, drive, *args):
        return run_tool(tool, "ve", self.file("t.csv", drive.csv()), "--table", self.table, *args)[1]

    def test_rows_that_are_right_are_named(self):
        self.assertIn("38 more cells with data are right, within 3% in the MGP rows -60, -40, -20, 0, 20, 40, 60",
                      self.text(Drive(region)))
        self.assertIn("in the MGP rows -60, -40, -20, 0, 20 (", self.text(Drive(region, clip=45.0)))

    def test_no_verdict_from_two_cells(self):
        drive = Drive(rounds=4)
        keep = [i for i, (x, y) in enumerate(zip(drive.col["rpm"], drive.col["mgp"])) if 1950 < x < 2050 and -41.5 < y < -38.5]
        drive.t = [round(k * 0.05, 3) for k in range(len(keep))]
        drive.col = {k: [v[i] for i in keep] for k, v in drive.col.items()}
        res = self.ve(drive)
        self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
        out = run_tool(tool, "ve", self.dir / "run.csv", "--table", self.table)[1]
        self.assertIn("only 1 cell", out.splitlines()[0])

    def dead_time(self, *leave_out, extra=None):
        drive = Drive(lambda x, y: 100 * 0.35 / ((y + 100) / 20))
        duty = [round(p * x / 1200, 1) for p, x in zip(drive.col["epw"], drive.col["rpm"])]
        return self.ve(drive, leave_out=("epw", *leave_out), extra=(extra(drive, duty) if extra else []))

    def test_dead_time_without_effective_pulse_width(self):
        for name, extra in (("actual", lambda d, u: [("Injection Actual PW", "ms", [p + 1 for p in d.col["epw"]]),
                                                     ("Injection Deadtime", "ms", [1] * len(u))]),
                            ("duty", lambda d, u: [("Injector Duty Cycle", "%", u)])):
            with self.subTest(name):
                res = self.dead_time(extra=extra)
                self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
                self.assertIn("dead time", res["why"][0])

    def test_dead_time_that_cannot_be_checked_is_said(self):
        res = self.ve(Drive(region), leave_out=("epw",))
        self.assertIn("dead time could not be checked", " ".join(res["warnings"]))
        self.ve(Drive(region))
        out = run_tool(tool, "ve", self.dir / "run.csv", "--table", self.table)[1]
        self.assertRegex(out, r"dead time considered: [-+]\d.*ms, r2 ")
        self.assertIn("injection pulse", run_tool(tool, "info", self.file("x.csv", Drive(rounds=1).csv(leave_out=("epw",))))[1])

    def test_one_bank_uses_its_own_trim(self):
        drive = Drive()
        n = len(drive.t)
        for k in range(n):
            drive.col["cl"][k] = 8.0
        res = self.ve(drive, "--causes-checked", extra=[("CL Lambda  Fuel  Corr. 2", "%", [-8.0] * n)])
        values = self.values(res)
        self.assertAlmostEqual(sum(values.values()) / len(values), 8, delta=0.5)
        self.assertIn("Bank", " ".join(res["warnings"]))

    def test_long_delay_with_short_holds_gives_no_values(self):
        flat = {"target": lambda y: 0.95}
        res = self.ve(Drive(region, delay=1.5, hold=1.5, rounds=6, **flat))
        self.assertEqual(res["verdict"], "UNDECIDED", res["why"])
        res = self.ve(Drive(rounds=1, **flat))
        self.assertTrue(any("delay" in w and "0.6 s" in w and "--delay" in w for w in res["warnings"]), res["warnings"])

    def test_delay_at_any_log_rate(self):
        """0.05 s and 0.1 s are no whole number of periods at most of these rates."""
        rnd = random.Random(3)
        level = [rnd.choice((0.8, 0.85, 0.9, 0.95)) for _ in range(60)]        # one target, one cell, for 3 s each
        for hz in (10, 15, 20, 25, 30, 40, 50, 100):
            time = [round(i / hz, 4) for i in range(170 * hz)]
            log = SimpleNamespace(time=time, piece=[0] * len(time))
            tgt = [level[int(t / 3)] for t in time]
            lam = [level[int(max(0, t - 1.5) / 3)] for t in time]
            self.assertAlmostEqual(tool.estimate_delay(log, lam, tgt, [True] * len(time)), 1.5, delta=0.08, msg=hz)
            keys = [(0, int(v * 100)) for v in tgt]
            self.assertAlmostEqual(tool.delay_from_cells(log, lam, keys), 1.5, delta=0.11, msg=hz)

    def test_delay_from_the_end_of_a_fuel_cut(self):
        drive = Drive(target=lambda y: 0.95, delay=0.9)
        n = len(drive.t)
        for start in range(400, n - 200, 600):
            for k in range(start, start + 40):
                drive.col["cut"][k] = 100
                drive.col["lam"][k + 18] = 1.35
        res = self.ve(drive)
        self.assertAlmostEqual(res["delay"], 0.9, delta=0.15)

    def test_unknown_axis_makes_the_round_trip(self):
        self.table = self.file("odd.lte", lte_text(XS, YS, [[60] * len(XS) for _ in YS], y_id=4711))
        path, out = self.file("run.csv", Drive(region).csv()), self.dir / "c.json"
        code, _, err = run_tool(tool, "ve", path, "--table", self.table, "--load", "MGP", "--out", out)
        self.assertEqual(code, 0, err)
        code, _, err = run_tool(link_table, "apply", self.table, out, "-o", self.dir / "new.lte")
        self.assertEqual(code, 0, err)

    def test_fuel_pressure_with_empty_cells(self):
        drive = Drive(region)
        n = len(drive.t)
        self.ve(drive, extra=[("Fuel Pressure", "kPa", ["" if k < 5 else 300 for k in range(n)])])
        out = run_tool(tool, "ve", self.dir / "run.csv", "--table", self.table)[1]
        self.assertNotIn("no live Fuel Pressure", out)

    def test_blank_speed_or_load_without_a_pulse_channel(self):
        """The pulse is then table value x MAP, and a row with no place in the table has none."""
        for key in ("rpm", "mgp"):
            with self.subTest(blank=key):
                drive = Drive(region)
                for k in (0, 1, 500):
                    drive.col[key][k] = ""
                got = self.values(self.ve(drive, leave_out=("epw",)))
                self.assertEqual(set(got), {(3000, 0), (4000, 0), (3000, 20), (4000, 20)})
                for v in got.values():
                    self.assertAlmostEqual(v, 8, delta=0.8)

    def test_wrong_load_channel_is_refused(self):
        path = self.file("run.csv", Drive(rounds=1).csv())
        self.assertIn("wrong row", run_tool(tool, "ve", path, "--table", self.table, "--load", "MAP")[2])

    def test_load_accepts_an_alias_of_the_table_axis(self):
        path = self.file("run.csv", Drive(rounds=1).csv())
        table = self.file("tps.lte", lte_text(XS, [0, 25, 50, 75, 100], [[60] * len(XS)] * 5, y_id=1078))
        plain = run_tool(tool, "ve", path, "--table", table)
        self.assertNotEqual(plain[0], 2, plain[2])
        self.assertEqual(run_tool(tool, "ve", path, "--table", table, "--load", "tps"), plain)


class ReportTest(FolderTest):
    def log(self, n=400, step=0.05, **cols):
        """RPM 3000 etc. unless given; a column is (unit, function of the row). A '~' ends a repeated name."""
        base = {"Engine Speed": ("RPM", lambda i: 3000), "MAP": ("kPa", lambda i: 100), "TPS (Main)": ("%", lambda i: 40),
                "Lambda 1": ("Lambda", lambda i: 0.9), "AFR/Lambda Target": ("Lambda", lambda i: 0.9), **cols}
        chans = [(k.rstrip("~"), u, [f(i) for i in range(n)]) for k, (u, f) in base.items()]
        return self.file("r.csv", csv_bytes([round(i * step, 3) for i in range(n)], chans))

    def events(self, path, *args):
        code, out, err = run_tool(tool, "events", path, "--json", *args)
        self.assertIn(code, (0, 1), err)
        return code, json.loads(out)["events"]

    def test_cut_with_its_limiter(self):
        on = range(100, 120)
        path = self.log(**{"% Ignition Cut": ("%", lambda i: 60 if i in on else 0), "RPM Limit": ("", lambda i: int(i in on)),
                           "Limits Flags Word": ("", lambda i: 1 if i in on else 0), "MAP Limit": ("", lambda i: 2)})
        code, ev = self.events(path)
        cut = [e for e in ev if e["kind"] == "cut"]
        self.assertEqual((code, len(cut), cut[0]["t"], cut[0]["problem"]), (0, 1, 5.0, False))
        self.assertIn("RPM Limit", cut[0]["text"])
        self.assertEqual(cut[0]["class"], "by design")
        self.assertEqual(cut[0]["state"]["Engine Speed"], 3000)
        self.assertFalse(any("MAP Limit" in e["text"] for e in ev))

    def test_two_cuts_in_a_row_are_two_events(self):
        def ign(i):
            return 82 if 100 <= i < 160 else 30 if 160 <= i < 170 else 0     # decays into the overrun
        path = self.log(**{"% Ignition Cut": ("%", ign), "% Fuel Cut": ("%", lambda i: 100 if 160 <= i < 218 else 0),
                           "MAP Limit": ("", lambda i: 1 if 100 <= i < 160 else 4 if 160 <= i < 170 else 0),
                           "MAP Limit~": ("kPa", lambda i: 140), "MAP": ("kPa", lambda i: 141 if i < 160 else 30),
                           "Boost Target": ("kPa", lambda i: 240), "TPS (Main)": ("%", lambda i: 90 if i < 160 else 0),
                           "Overrun Fuel Cut Status": ("", lambda i: int(160 <= i < 218))})
        code, ev = self.events(path, "--kind", "cut")
        self.assertEqual([(e["t"], e["class"]) for e in ev], [(5.0, "problem"), (8.0, "by design")])
        self.assertIn("MAP Limit (limit 140 kPa, highest MAP 141 kPa, Boost Target 240 kPa)", ev[0]["text"])
        self.assertNotIn("fuel cut", ev[0]["text"])
        self.assertIn("overrun fuel cut, as set up", ev[1]["text"])
        self.assertNotIn("MAP Limit", ev[1]["text"])
        self.assertNotIn("ignition", ev[1]["text"])
        hard = self.log(**{"% Ignition Cut": ("%", lambda i: 90 if 100 <= i < 160 else 0), "RPM Limit": ("", lambda i: int(100 <= i < 160)),
                           "% Fuel Cut": ("%", lambda i: 100 if 120 <= i < 130 else 0)})
        self.assertEqual(len(self.events(hard, "--kind", "cut")[1]), 1)        # one limiter with a hard fuel cut

    def test_map_limit_far_below_the_boost_target(self):
        def text(gate=lambda i: 90, target=240, unit="kPa", k=1.0, leave_out=()):
            cols = {"% Ignition Cut": ("%", lambda i: 80 if 100 <= i < 160 else 0),
                    "MAP Limit": ("", lambda i: int(100 <= i < 160)), "MAP": (unit, lambda i: (100 + i / 5) / k),
                    "Boost Target": (unit, lambda i: target / k), "WGate DC": ("%", gate)}
            path = self.log(**{a: b for a, b in cols.items() if a not in leave_out})
            return " ".join(e["text"] for e in self.events(path, "--kind", "cut")[1])
        said = "this log cannot judge boost control"
        self.assertIn("WGate DC constant at 90%", text())
        self.assertIn(said, text(unit="psi", k=6.894757))
        for other in (text(gate=lambda i: 60 + i % 5), text(gate=lambda i: 0), text(target=150),
                      text(leave_out=("WGate DC",)), text(leave_out=("Boost Target",))):
            self.assertIn("MAP Limit", other)
            self.assertNotIn(said, other)

    def test_repeated_names_explain_themselves(self):
        path = self.log(**{"Fuel Table 1": ("%", lambda i: 60), "Fuel Table 1~": ("", lambda i: 1),
                           "Bus Off": ("", lambda i: 0), "Bus Off~": ("", lambda i: 5)})
        out = run_tool(tool, "channels", path)[1]
        for name in ("Fuel Table 1#value", "Fuel Table 1#state", "Bus Off#1", "Bus Off#2", "Not table or limit 1 and 2"):
            self.assertIn(name, out)
        self.assertNotIn("Fuel Table 1#2", out)
        for key, want in (("Fuel Table 1#2", "Fuel Table 1#state"), ("Fuel Table 1#1", "Fuel Table 1#value"),
                          ("Bus Off#2", "Bus Off#2")):                     # the number still works as input
            self.assertIn(want, run_tool(tool, "stats", path, "-c", key)[1])
        self.assertNotIn("#state", run_tool(tool, "channels", path, "lambda")[1])

    def test_no_row_gives_the_range(self):
        for cmd in ("stats", "show"):
            code, _, err = run_tool(tool, cmd, self.log(MAP=("kPa", lambda i: 50 + i / 10)), "--where", "map > 9999")
            self.assertEqual(code, 2)
            self.assertIn("in this log: MAP [kPa] 50 to 89.9", err)

    def test_wrong_tooth_count_while_cranking(self):
        def state(i):
            return 0 if i < 20 else 2 if (i - 20) % 20 < 3 else 7
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 0 if i < 20 or (i - 20) % 20 < 3 else 220),
                           "Trigger 1 State": ("", state), "Trig1 Err Counter": ("", lambda i: max(0, i - 20) // 20)})
        code, ev = self.events(path, "--kind", "trigger")
        text = " ".join(e["text"] for e in ev)
        self.assertEqual(code, 1)
        self.assertIn("every 1 s", text)
        self.assertIn("pattern", text)
        self.assertRegex(text, r"Trigger 1 State falls back .* 18 times \(2 s, 3 s, 4 s")
        self.assertIn("engine speed drops to 0", text)
        rnd = random.Random(5)
        steps = [rnd.random() < 0.05 for _ in range(400)]
        noise = self.log(**{"Engine Speed": ("RPM", lambda i: 220), "Trig1 Err Counter": ("", lambda i: sum(steps[:i + 1]))})
        self.assertNotIn("regular", " ".join(e["text"] for e in self.events(noise)[1]))

    def test_stop_and_restart_is_no_lost_sync(self):
        def rpm(i, off=0):
            p = i % 400 + off
            return 0 if p < 80 else 200 if p < 100 else 900 if p < 340 else 200 if p < 346 else 0
        for off in (-4, 0, 4):                    # the state falls after, with or before the speed
            with self.subTest(off=off):
                path = self.log(1600, **{"Engine Speed": ("RPM", rpm), "Trig1 Err Counter": ("", lambda i: 0),
                                         "Trigger 1 State": ("", lambda i: 7 if rpm(i, off) else 0)})
                code, ev = self.events(path)
                text = " ".join(e["text"] for e in ev)
                self.assertEqual(code, 0, text)
                self.assertNotIn("sync lost", text)
                self.assertEqual(text.count("(stopped)"), 4)
        # triggers still arrive (state 2): not a stop, however long it lasts
        lost = self.log(1600, **{"Engine Speed": ("RPM", rpm), "Trigger 1 State": ("", lambda i: 7 if rpm(i) else 2)})
        self.assertIn("3 times", " ".join(e["text"] for e in self.events(lost, "--kind", "trigger")[1]))

    def test_info_reads_device_rows_by_any_label(self):
        chans = [("Engine Speed", "RPM", [900] * 40)]
        times = [k / 40 for k in range(40)]
        for rows in ((("ECU", "G4X Fury"), ("Firmware Version", "6.31.2")), (("ECU Type", "G4X Fury"), ("ECU firmware", "6.31.2"))):
            path = self.file("d.csv", csv_bytes(times, chans, details=rows))
            out = run_tool(tool, "info", path)[1]
            self.assertNotIn("not in this file", out)
            self.assertIn(f"{rows[1][0]}: 6.31.2", out)
            self.assertIn("G4X Fury FW 6.31.2", run_tool(tool, "stats", path)[1])

    def test_flag_that_does_not_cut_is_not_the_cause(self):
        path = self.log(**{"% Fuel Cut": ("%", lambda i: 50 if i in (100, 101) else 0), "Limits Flags Word": ("", lambda i: 256),
                           "Under Voltage": ("", lambda i: 1)})
        code, ev = self.events(path, "--kind", "cut")
        self.assertIn("cause not in the log", ev[0]["text"])
        self.assertIn("also set: Under Voltage, Low Supply Voltage Flag", ev[0]["text"])
        self.assertEqual(code, 1)

    def test_active_functions_are_named_with_a_cut(self):
        path = self.log(**{"% Ignition Cut": ("%", lambda i: 50 if 100 <= i < 110 else 0),
                           "Launch Control Status": ("", lambda i: 1 if i < 200 else 2)})
        code, ev = self.events(path, "--kind", "cut")
        self.assertIn("active at the same time: Launch Control Status", ev[0]["text"])
        self.assertEqual((code, ev[0]["class"], ev[0]["problem"]), (0, "by design", False))

    def test_shift_and_rev_limit_are_by_design(self):
        shift = self.log(**{"% Ignition Cut": ("%", lambda i: 100 if i in (100, 101) else 0),
                            "Gear Shift Status": ("", lambda i: 5 if i in (100, 101) else 1)})
        code, ev = self.events(shift)
        self.assertEqual((code, [e["class"] for e in ev if e["kind"] == "cut"]), (0, ["by design"]))
        rev = self.log(**{"% Ignition Cut": ("%", lambda i: 60 if i > 380 else 0), "RPM Limit": ("", lambda i: int(i > 380))})
        code, ev = self.events(rev)
        self.assertEqual(code, 0)
        self.assertEqual([e["kind"] for e in ev if e["class"] == "by design"], ["cut"])       # not the status as well
        boost = self.log(**{"% Ignition Cut": ("%", lambda i: 60 if i > 380 else 0), "MAP Limit": ("", lambda i: int(i > 380))})
        code, ev = self.events(boost)
        self.assertEqual((code, sum(e["problem"] for e in ev)), (1, 1))

    def test_overrun_is_no_problem(self):
        path = self.log(**{"% Fuel Cut": ("%", lambda i: 100 if i > 300 else 0),
                           "TPS (Main)": ("%", lambda i: 0 if i > 290 else 40)})
        code, ev = self.events(path)
        self.assertEqual(code, 0)
        self.assertIn("looks like overrun", ev[0]["text"])

    def test_unknown_cause_is_said(self):
        _, ev = self.events(self.log(**{"% Ignition Cut": ("%", lambda i: 50 if i == 10 else 0)}))
        self.assertIn("cause not in the log", ev[0]["text"])

    def test_engine_kill_is_the_cause_and_counts_once(self):
        def kill(i):
            return int(100 <= i < 200)
        cuts = {n: ("%", lambda i: 100 * kill(i)) for n in ("% Fuel Cut", "% Ignition Cut")}
        for names in (("Throttle Safety",), ("Engine Kill",), ("Engine Kill", "Throttle Safety")):
            code, ev = self.events(self.log(**cuts, **{n: ("", kill) for n in names}))
            problems = [e for e in ev if e["problem"]]
            self.assertEqual((code, [e["kind"] for e in problems]), (1, ["cut"]))
            self.assertTrue(problems[0]["text"].endswith("; ".join(names)), problems[0]["text"])
        code, ev = self.events(self.log(**{"Throttle Safety": ("", kill)}))          # no cut listed: the state counts
        self.assertEqual((code, [e["kind"] for e in ev if e["problem"]]), (1, ["state"]))

    def test_kill_fault_during_a_cut_still_counts(self):
        cuts = {n: ("%", lambda i: 100 if 100 <= i < 200 else 0) for n in ("% Fuel Cut", "% Ignition Cut")}
        fault = {"Throttle Safety": ("", lambda i: 3 if 120 <= i < 180 else 0)}
        _, ev = self.events(self.log(**cuts, **fault))
        self.assertEqual([e["kind"] for e in ev if e["problem"]], ["cut", "state"])

    def test_fault_codes_that_alternate(self):
        _, ev = self.events(self.log(**{"Fault Codes": ("", lambda i: 29 if i // 10 % 2 else 59)}))
        faults = [e["text"] for e in ev if e["kind"] == "fault"]
        self.assertEqual(len(faults), 2)
        self.assertIn("An Volt 7 below Error Low", " ".join(faults))

    def test_fault_count_that_is_there_from_the_start(self):
        for count in (lambda i: 3, lambda i: 3 if i < 50 else 0):
            code, ev = self.events(self.log(**{"Fault Code Count": ("", count)}))
            self.assertEqual(code, 1)
            self.assertIn("Fault Code Count is 3 from the start", ev[0]["text"])
        self.assertEqual(self.events(self.log(**{"Fault Code Count": ("", lambda i: 0)})), (0, []))

    def test_oil_pressure_switch_counts_with_the_engine_running(self):
        def run(rpm, active):
            code, ev = self.events(self.log(**{"Engine Speed": ("RPM", rpm), "Oil Pressure Switch": ("", active)}))
            return code, [e["t"] for e in ev if e["problem"]]

        def drive(i):
            return 900 if 100 <= i < 300 else 0
        self.assertEqual(run(drive, lambda i: int(i < 110 or i >= 305)), (0, []))              # key on, start, stop
        self.assertEqual(run(drive, lambda i: int(i < 110 or 200 <= i < 220 or i >= 305)), (1, [10]))
        code, at = run(drive, lambda i: 1)                          # never clears after the start
        self.assertEqual((code, len(at)), (1, 1))
        self.assertAlmostEqual(at[0], 6.5, delta=0.1)

    def test_fault_right_after_a_resume_is_not_cranking(self):
        def pairs(f):
            return [(k / 20, f(k)) for k in range(400)]
        chans = [(1000, "Engine Speed", "RPM", False, 0.05, pairs(lambda k: 3000)),
                 (1001, "Trig1 Err Counter", "", False, 0.05, pairs(lambda k: 0 if k < 210 else 3)),
                 (1002, "Batt Voltage", "V", False, 0.05, pairs(lambda k: 9 if 206 <= k < 216 else 14))]
        path = self.file("b.llg5", native_bytes(chans, markers=(("Record Start", 0.0, 0), ("Record Resume", 10.0, 0))))
        code, ev = self.events(path)
        self.assertEqual(code, 1)
        self.assertEqual({e["kind"] for e in ev if e["problem"]}, {"trigger", "supply"}, ev)
        self.assertNotIn("cranking", " ".join(e["text"] for e in ev))

    def test_late_first_engine_speed_sample_is_not_a_start(self):
        for off in (False, True):       # running from the start of the file; or off, then resumed with the engine running
            with self.subTest(resume=off):
                n0 = 200 if off else 0
                rpm = [(k / 20, 0) for k in range(n0)] + [(k / 20 + 0.01, 3000) for k in range(n0, 400)]
                chans = [(1000, "Engine Speed", "RPM", False, 0.05, rpm),
                         (1001, "Trig1 Err Counter", "", False, 0.05, [(k / 20, 0 if k < n0 + 10 else 3) for k in range(400)])]
                marks = (("Record Start", 0.0, 0),) + ((("Record Resume", 10.0, 0),) if off else ())
                code, ev = self.events(self.file("s.llg5", native_bytes(chans, markers=marks)))
                self.assertEqual((code, {e["kind"] for e in ev if e["problem"]}), (1, {"trigger"}), ev)
                self.assertNotRegex(" ".join(e["text"] for e in ev), r"cranking|\(start\)")

    def test_start_after_a_resume_is_still_a_start(self):
        rpm = [(k / 20 + 0.01, 3000 if k < 200 or k >= 240 else 0) for k in range(400)]
        chans = [(1000, "Engine Speed", "RPM", False, 0.05, rpm),
                 (1001, "Trig1 Err Counter", "", False, 0.05, [(k / 20, 0 if k < 250 else 3) for k in range(400)])]
        path = self.file("s.llg5", native_bytes(chans, markers=(("Record Start", 0.0, 0), ("Record Resume", 10.0, 0))))
        code, ev = self.events(path)
        text = " ".join(e["text"] for e in ev)
        self.assertEqual((code, text.count("(start)")), (0, 1), ev)
        self.assertIn("cranking", text)

    def test_trigger_errors_cranking_and_running(self):
        rpm = ("RPM", lambda i: 200 if i < 50 else 2500)
        few = self.log(**{"Engine Speed": rpm, "Trig1 Err Counter": ("", lambda i: min(i, 3))})
        self.assertEqual(self.events(few)[0], 0)
        late = self.log(**{"Engine Speed": rpm, "Trig1 Err Counter": ("", lambda i: 3 if i < 300 else 5),
                           "Trigger 1 State": ("", lambda i: 0 if i in (300, 301) else 7)})
        code, ev = self.events(late)
        self.assertEqual(code, 1)
        self.assertTrue(any("+2 to 5" in e["text"] for e in ev))
        self.assertTrue(any("sync lost" in e["text"] for e in ev))

    def test_short_speed_dropout_is_not_cranking(self):
        for rows in (1, 2, 8):
            with self.subTest(rows=rows):
                def gone(i):
                    return 200 <= i < 200 + rows
                path = self.log(**{"Engine Speed": ("RPM", lambda i: 0 if gone(i) else 5000),
                                   "Trig1 Err Counter": ("", lambda i: 3 if i >= 200 else 0),
                                   "Trigger 1 State": ("", lambda i: 3 if gone(i) else 7),
                                   "Engine Running Time": ("s", lambda i: i / 20 if i < 200 else (i - 200) / 20)})
                code, ev = self.events(path)
                text = " ".join(e["text"] for e in ev if e["problem"])
                self.assertEqual(code, 1)
                for part in ("engine speed drops to 0", "+3 to 3", "sync lost", "Engine Running Time falls back"):
                    self.assertIn(part, text)
                self.assertNotRegex(" ".join(e["text"] for e in ev), r"cranking|\(start\)|\(stopped\)")

    def test_dip_above_zero_and_repeated_dropouts(self):
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 250 if 200 <= i < 216 else 3000)})
        code, ev = self.events(path)
        self.assertEqual(code, 0, ev)
        self.assertIn("falls below 400 RPM in a running engine, back after 0.8 s", " ".join(e["text"] for e in ev))
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 0 if i in (200, 203, 204) else 3000)})
        code, ev = self.events(path)
        self.assertEqual(code, 1, ev)
        self.assertIn("2 times, longest 0.1 s", " ".join(e["text"] for e in ev))

    def test_speed_dropout_right_after_the_start_is_still_cranking(self):
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 0 if i < 100 or 110 <= i < 114 else 900),
                           "Trig1 Err Counter": ("", lambda i: 3 if i >= 110 else 0)})
        code, ev = self.events(path)
        self.assertEqual(code, 0, ev)
        self.assertIn("cranking", " ".join(e["text"] for e in ev))

    def test_trigger_errors_without_engine_speed_are_not_called_cranking(self):
        path = self.file("n.csv", csv_bytes([i / 20 for i in range(400)], [
            ("MAP", "kPa", [100] * 400), ("Trig1 Err Counter", "", [0] * 200 + [5] * 200)]))
        code, out, err = run_tool(tool, "events", path, "--json")
        data = json.loads(out)
        self.assertEqual((code, data["problems"]), (1, 1), err)
        self.assertIn("Engine Speed", data["not_logged"])
        self.assertIn("Engine Speed is not logged", data["events"][0]["text"])
        self.assertNotIn("while cranking", data["events"][0]["text"])

    def test_every_state_before_counting_is_a_lost_sync(self):
        for state in range(12):
            path = self.log(**{"Engine Speed": ("RPM", lambda i: 4000),
                               "Trigger 1 State": ("", lambda i: state if 200 <= i < 220 else 7)})
            code, ev = self.events(path, "--kind", "trigger")
            self.assertEqual((code, any("sync lost" in e["text"] for e in ev)), (1, True) if state < 7 else (0, False), state)

    def test_lost_sync_at_idle_speed(self):
        def lost(rpm, state):
            path = self.log(**{"Engine Speed": ("RPM", rpm), "Trigger 1 State": ("", state)})
            code, ev = self.events(path, "--kind", "trigger")
            return code, sum("sync lost" in e["text"] for e in ev)
        for speed in (450, 750, 800, 801):
            self.assertEqual(lost(lambda i: speed, lambda i: 3 if 200 <= i < 206 else 7), (1, 1), speed)
        self.assertEqual(lost(lambda i: 750, lambda i: 3 if i >= 200 else 7), (1, 1))       # never found again
        # switched off: the state falls while the last speed is still on display
        self.assertEqual(lost(lambda i: 750 if i < 200 else max(0, 750 - 50 * (i - 200)),
                              lambda i: 7 if i < 202 else 0), (0, 0))

    def test_speed_limit_names_both_wheel_speeds(self):
        def text(*leave_out):
            cols = {"% Ignition Cut": ("%", lambda i: 50 if 100 <= i < 140 else 0),
                    "Speed Limit": ("", lambda i: int(100 <= i < 140)), "Speed Limit~": ("kph", lambda i: 60),
                    "Driving Wheel Speed": ("kph", lambda i: 61), "Driven Wheel Speed": ("kph", lambda i: 0)}
            path = self.log(**{a: b for a, b in cols.items() if a not in leave_out})
            return self.events(path, "--kind", "cut")[1][0]["text"]
        note = "which one counts is the setting Speed Source, not in the log)"
        self.assertIn("Speed Limit (limit 60 kph, highest Driving Wheel Speed 61 kph, highest Driven Wheel Speed 0 kph, "
                      + note, text())
        self.assertIn("(limit 60 kph, highest Driving Wheel Speed 61 kph, ", text("Driven Wheel Speed"))
        self.assertIn("Speed Limit (limit 60 kph)", text("Driving Wheel Speed", "Driven Wheel Speed"))

    def test_blank_state_cells_are_not_a_fall_from_counting(self):
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 200),
                           "Trigger 1 State": ("", lambda i: "" if i in (100, 150, 200) else 7)})
        self.assertEqual(self.events(path, "--kind", "trigger"), (0, []))

    def test_nothing_across_a_record_resume(self):
        pairs = [(k / 10, 3000 if k < 50 else 0) for k in range(100)]
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.1, pairs)],
                            markers=(("Record Start", 0.0, 0), ("Record Resume", 5.0, 0)))
        path = self.file("a.llg5", data)
        self.assertEqual(self.events(path)[1], [])               # no stall: the recording paused
        self.assertIn("no row fits", run_tool(tool, "show", path, "--where", "abs(d(rpm)) > 1000")[2])

    def test_filter_expressions(self):
        path = self.log(**{"RPM Limit": ("", lambda i: int(i > 200)), "RPM Limit~": ("RPM", lambda i: 7000),
                           "MAP": ("kPa", lambda i: i)})

        def rows(expr):
            code, out, err = run_tool(tool, "stats", path, "-c", "rpm", "--where", expr, "--json")
            return json.loads(out)["rows"] if code == 0 else err
        self.assertEqual(rows("map > 100 and not map >= 110"), 9)
        self.assertEqual(rows('"RPM Limit#state" == 1'), 199)
        self.assertEqual(rows('"RPM Limit" == 7000 and min(map, 5) < 5'), 5)
        self.assertEqual(rows("bit(map, 0) and map < 10 or map == 20"), 6)
        for bad, text in (("300 < map < 4000", "use: a < x and x < b"), ("map == 1 == 1", "use:"), ("map >", "unexpected"), ("nope > 1", "no channel"), ("map > 1)", "unexpected"),
                          ("__import__('os')", "no channel")):
            self.assertIn("error", rows(bad))
            self.assertIn(text, rows(bad))

    def test_unquoted_name_with_spaces_says_how_to_quote(self):
        path = self.log(**{"Engine Speed Limit": ("RPM", lambda i: 7000), "% Fuel Cut": ("%", lambda i: 0)})
        for bad, hint in (("map > 10 and Engine Speed > 4000", '"Engine Speed"'), ("d(Engine Speed) > 1", '"Engine Speed"'),
                          ("Lambda 1 > 1", '"Lambda 1"'), ("Engine > 4000", "in its own quotes"),
                          ("% Fuel Cut > 0", "needs quotes")):
            code, _, err = run_tool(tool, "stats", path, "--where", bad)
            self.assertEqual(code, 2, bad)
            self.assertIn(hint, err)
        self.assertEqual(run_tool(tool, "stats", path, "--where", '"Engine Speed" > 100')[0], 0)
        for cmd in ("show", "stats"):
            text = " ".join(run_tool(tool, cmd, "--help")[1].split())
            self.assertIn("vbat < 9", text)
            self.assertIn("Aliases: rpm", text)

    def test_filter_names_its_units(self):
        self.assertIn("units: MAP kPa", run_tool(tool, "stats", self.log(), "--where", "map > 10")[1])

    def test_state_statistics_are_shares(self):
        path = self.log(**{"CL Lambda Status 1": ("", lambda i: 1 if i < 100 else 3)})
        self.assertIn("3 Max Clamp? 74.9%", run_tool(tool, "stats", path, "-c", "CL Lambda Status 1")[1])

    def test_trims(self):
        path = self.log(**{"CL Lambda Fuel Corr.": ("%", lambda i: 6), "CL Lambda LT corr.": ("%", lambda i: 2),
                           "CL Lambda Status 1": ("", lambda i: 1 if i < 200 else 3)})
        out = run_tool(tool, "trims", path)[1]
        self.assertTrue(out.startswith("closed loop adds +8.0% on average"), out)
        self.assertIn("at the trim limit", out)
        off = self.log(**{"CL Lambda Fuel Corr.": ("%", lambda i: 0), "CL Lambda Status 1": ("", lambda i: 0)})
        self.assertIn("never works", run_tool(tool, "trims", off)[1])
        self.assertEqual(json.loads(run_tool(tool, "trims", off, "--json")[1])["cells"], [])

    def test_trims_shows_every_cell_with_min_time_0(self):
        path = self.log(**{"Engine Speed": ("RPM", lambda i: 2100 if i < 200 else 4100),
                           "MAP": ("kPa", lambda i: 45 if i < 200 else 105), "CL Lambda Fuel Corr.": ("%", lambda i: 6)})
        code, out, err = run_tool(tool, "trims", path, "--min-time", "0")
        self.assertEqual(code, 0, err)
        self.assertIn("cell = mean total trim", out)

    def test_events_rejects_an_unknown_kind(self):
        self.assertEqual(run_tool(tool, "events", self.log(), "--kind", "cuts")[0], 2)

    def test_clipped_load_channel_without_engine_speed(self):
        chans = [("MAP", "kPa", [round(min(150 + i / 10, 155), 1) for i in range(400)])]
        path = self.file("m.csv", csv_bytes([round(i * 0.05, 3) for i in range(400)], chans))
        self.assertEqual(run_tool(tool, "clipped", path)[0], 1)

    def test_knock(self):
        path = self.log(**{"Knock Table 3 Counter": ("", lambda i: i // 200), "Knock Table 1 Counter": ("", lambda i: 0),
                           "Knock I-Trim Cyl 3": ("", lambda i: -2 if i > 200 else 0), "Knock System Status": ("", lambda i: 0)})
        out = run_tool(tool, "knock", path)[1]
        self.assertTrue(out.startswith("knock counted 1 time(s), most on allocation 3"), out)
        quiet = self.log(**{"Knock Table 1 Counter": ("", lambda i: 0), "Knock System Status": ("", lambda i: 7)})
        self.assertIn("proves nothing", run_tool(tool, "knock", quiet)[1])

    def test_clipped_or_not(self):
        rnd = random.Random(3)
        rpm = ("RPM", lambda i: 2000 + 5 * i)
        live = [150 + rnd.gauss(0, 1) for _ in range(400)]
        path = self.log(**{"Engine Speed": rpm, "MAP": ("kPa", lambda i: round(live[i], 1))})
        self.assertEqual(run_tool(tool, "clipped", path)[0], 0)
        path = self.log(**{"Engine Speed": rpm, "MAP": ("kPa", lambda i: round(min(live[i] + i / 10, 155), 1))})
        self.assertEqual(run_tool(tool, "clipped", path)[0], 1)
        na = self.log(**{"Engine Speed": rpm, "MAP": ("kPa", lambda i: 60 if i < 100 else 99.8), "BAP": ("kPa", lambda i: 100.0)})
        code, out, _ = run_tool(tool, "clipped", na)
        self.assertEqual(code, 0)
        self.assertIn("close to BAP", out)

    def test_boost_that_tapers_from_a_clip_or_from_a_live_peak(self):
        rnd = random.Random(5)
        true = [40 + rnd.gauss(0, 1) if i % 220 < 60 else 256 - (i % 220 - 60) / 10 + rnd.gauss(0, 0.8) for i in range(880)]
        for end, digits, code in ((250, 1, 1), (250, 0, 1), (999, 1, 0), (999, 0, 0)):
            chans = [("Engine Speed", "RPM", [2500 + max(0, i % 220 - 60) * 28 for i in range(880)]),
                     ("MAP", "kPa", [round(min(v, end), digits) for v in true])]
            path = self.file("pull.csv", csv_bytes([round(i * 0.05, 3) for i in range(880)], chans))
            self.assertEqual(run_tool(tool, "clipped", path)[0], code, (end, digits))

    def test_clipped_min_time_holds_for_load_channels(self):
        def names(rows, min_time):
            vals = [130 + i % 20 for i in range(300)] + [155] * rows + [130 + i % 20 for i in range(100 - rows)]
            both = ("kPa", lambda i: vals[i])
            path = self.log(**{"Engine Speed": ("RPM", lambda i: 1000 + i * 137 % 5000), "MAP": both, "Oil Pressure": both})
            data = json.loads(run_tool(tool, "clipped", path, "--min-time", min_time, "--json")[1])["clipped"]
            return sorted(d["channel"].split(" [")[0] for d in data)
        self.assertEqual(names(20, "5"), [])
        self.assertEqual(names(9, "0.35"), ["MAP", "Oil Pressure"])

    def test_clipped_says_when_and_in_which_cut(self):
        def log(cut):
            return self.log(**{"Engine Speed": ("RPM", lambda i: 2000 + 10 * i),
                               "Lambda 1": ("Lambda", lambda i: 1.9 if 200 <= i < 260 else round(0.8 + i % 7 / 100, 3)),
                               "% Fuel Cut": ("%", lambda i: 100 if cut and 195 <= i < 255 else 0),
                               "% Ignition Cut": ("%", lambda i: 80 if i < 100 else 0)})
        data = json.loads(run_tool(tool, "clipped", log(True), "--json")[1])["clipped"]
        self.assertEqual([d["longest_at"] for d in data], [10.0])
        self.assertIn("100% of it in fuel cuts, 0% of it in ignition cuts", data[0]["note"])
        out = run_tool(tool, "clipped", log(False))[1]
        self.assertIn("it starts at [s]", out)
        self.assertIn("(0% of it in fuel cuts", out)

    def test_pins_and_info(self):
        path = self.log(**{"An Volt 3 - MAP": ("", lambda i: 1), "An Volt 3 - MAP~": ("V", lambda i: 2.5),
                           "Aux 2 Duty": ("%", lambda i: 0), "Aux 2": ("", lambda i: 2)})
        out = run_tool(tool, "pins", path)[1]
        self.assertTrue(out.startswith("1 pins carry a function in this log, 1 show none"), out)
        code, out, err = run_tool(tool, "info", path)
        self.assertEqual(code, 0, err)
        self.assertIn("missing for fuel work: closed loop trim", out)
        self.assertIn("tick Device Information", out)

    def test_decode(self):
        for args, text in ((("fault", "59"), "Oil Pressure Signal Error"), (("flags", "2050"), "MAP Limit, GP RPM Limit 1"),
                           (("lambda-error", "35"), "RComp"), (("RPM Limit", "1"), "documented"), (("Aux 7", "3"), "Confirm"),
                           (("CL Lambda Status 1", "3"), "Confirm"), (("Launch Control Status", "2"), "Inactive")):
            code, out, _ = run_tool(tool, "decode", *args)
            self.assertEqual(code, 0)
            self.assertIn(text, out)
        self.assertEqual(run_tool(tool, "decode", "Nonsense", "1")[0], 2)

    def test_tune_file_is_refused(self):
        code, _, err = run_tool(tool, "info", self.file("car.pcl5", b"\x00\x01"))
        self.assertEqual(code, 2)
        self.assertIn("encrypted", err)

    def test_every_subcommand_has_help(self):
        for cmd in ("info", "channels", "pins", "stats", "show", "events", "trims", "knock", "clipped", "ve", "decode"):
            code, out, _ = run_tool(tool, cmd, "--help")
            self.assertEqual(code, 0)
            self.assertIn("example", out)


if __name__ == "__main__":
    unittest.main()
