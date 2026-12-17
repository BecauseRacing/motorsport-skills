"""Tests for the MaxxECU base map helper on small synthetic tunes."""

from __future__ import annotations

import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_basemap as mb  # noqa: E402
import maxxecu_save as save  # noqa: E402
import maxxecu_tune as tune  # noqa: E402


def table(name: str, xs, ys, rows, ysrc=20) -> str:
    data = "\r\n".join(",".join(str(v) for v in r) for r in rows)
    return (f'<DynamicTable name="{name} data" AxisPageMemAddr="1" tableSettingsBits="0">'
            f'<DynamicTableAxis name="X" AxisCellCount="{len(xs)}" AxisDataSource="61" StepMode="False">'
            f'{",".join(map(str, xs))}</DynamicTableAxis>'
            f'<DynamicTableAxis name="Y" AxisCellCount="{len(ys)}" AxisDataSource="{ysrc}" StepMode="False">'
            f'{",".join(map(str, ys))}</DynamicTableAxis>'
            f'<DynamicTableAxis name="Z" AxisCellCount="1" AxisDataSource="246" StepMode="False">0</DynamicTableAxis>'
            f'<DynamicTableData XSize="{len(xs)}" YSize="{len(ys)}" DynamicMemoryAddress="1">{data}</DynamicTableData>'
            "</DynamicTable>")


LAMBDA_ROWS = [[1, 1, 1, 1], [1, 1, 1, 1], [0.9, 0.88, 0.86, 0.86]]


def make_tune(cyl=4, cc=2000, wheel=1, teeth=(60, 2), flow=440, hw="RACE", ysrc=20, items=None,
              lam=LAMBDA_ROWS) -> str:
    xs = [800, 2000, 4000, 6000]
    ys = [20, 60, 100] if ysrc == 20 else [0, 50, 100]
    base = {"Engine Type": 0, "Engine Cylcount": cyl, "Engine Volume": cc, "Trigger Wheeltype": wheel,
            "Trigger Toothcount": teeth[0], "Trigger Missingtoothcount": teeth[1], "Fuel Injflow": flow,
            "Fuel InjectorPredef": 10101, "Fuel pressureadj": 3, "Fuel StoichAFR": 147, "Revlimit RPM": 6000,
            "BoostCut Enable": 0, "BoostCut MAP level": 200, "Ign Method": 1, "Ign Dwelltime": 2,
            "Fuel Injdrv Use PHDriver": 0, "Multiply Lambda": 1, "DBW Enable": 0,
            "Fuel Injdeadtime BattVPt": "8,10,12,14,16,18", "Fuel Injdeadtime TimePt": "2,1.6,1.3,1,0.9,0.8"}
    base.update({f"Engine Fireorder {i}": v for i, v in enumerate([0, 2, 3, 1] + [255] * 8, 1)})
    base.update(items or {})
    body = "".join(f'<ECUSettingsItem name="{k}">{v}</ECUSettingsItem>' for k, v in base.items())
    body += table("VE Table 1", xs, ys, [[40, 45, 50, 50], [60, 70, 80, 78], [80, 90, 95, 92]], ysrc)
    body += table("IgnAdv Table 1", xs, ys, [[15, 30, 36, 38], [12, 26, 32, 34], [10, 18, 24, 26]], ysrc)
    body += table("Lambda Table 1", xs, ys, lam, ysrc)
    return (f'<?xml version="1.0" encoding="utf-16"?>\r\n<MaxxECUSettingsFile><Fileinfo>'
            f"<Softwareversion>1.162</Softwareversion><EcuHWType>{hw}</EcuHWType></Fileinfo>{body}"
            "</MaxxECUSettingsFile>")


def run(*args) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = mb.main(list(args))
    return code, out.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def tune_file(self, name="base.MaxxECU-save", **kw) -> Path:
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(make_tune(**kw).encode("latin-1"))
        return p


class UnitsAndModel(unittest.TestCase):
    def test_pressure_needs_a_unit_and_units_convert(self):
        self.assertAlmostEqual(mb.quantity("1bar", "pressure", "x"), 100)
        self.assertAlmostEqual(mb.quantity("14.5psi", "pressure", "x"), 99.97, places=1)
        self.assertAlmostEqual(mb.quantity("2.0L", "volume", "x"), 2000)
        self.assertAlmostEqual(mb.quantity("42lb/hr", "flow", "x"), 441)
        with self.assertRaises(mb.InputError):
            mb.quantity("1.2", "pressure", "max_boost")

    def test_flow_is_converted_to_three_bar_and_back(self):
        f3 = mb.to_3bar(500, 400)
        self.assertAlmostEqual(f3, 500 * math.sqrt(0.75))
        self.assertAlmostEqual(mb.flow_at(f3, 400), 500)

    def test_pulse_matches_a_hand_calculation(self):
        e = mb.Engine({"cylinders": 4, "displacement": "2000cc", "rev_limit": 7000, "fuel_pressure": "3bar"})
        open_ms, total = mb.pulse_ms(e, 500, 100, 100, 1.0, 1.0)
        air = 0.0005 * 100000 / (287.05 * 293.15) * 1000
        expect = air / 14.7 / 0.75 / (500 / 60000)
        self.assertAlmostEqual(open_ms, expect, places=4)
        self.assertAlmostEqual(total, expect + 1.0, places=4)

    def test_twice_the_flow_halves_the_open_time_at_the_same_ve(self):
        e = mb.Engine({"cylinders": 4, "displacement": "2l", "rev_limit": 7000})
        a, _ = mb.pulse_ms(e, 400, 80, 100, 0.9, 1.0)
        b, _ = mb.pulse_ms(e, 800, 80, 100, 0.9, 1.0)
        self.assertAlmostEqual(a, 2 * b)

    def test_bad_facts_are_refused(self):
        for d in ({"cylinders": 4, "displacement": "2l", "firing_order": "1-2-2-4"},
                  {"fuel": "diesel"}, {"aspiration": "turbo"}, {"cylinders": 4, "displacement": "30l"},
                  {"colour": "red"}):
            with self.assertRaises(mb.InputError, msg=str(d)):
                mb.Engine(d)


class Axes(unittest.TestCase):
    def test_rpm_axis_keeps_size_and_reaches_the_rev_limit(self):
        old = [500, 800, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 7000]
        new = mb.rpm_axis(old, 8500, 900)
        self.assertEqual(len(new), len(old))
        self.assertEqual(new[:3], [500, 800, 1000])
        self.assertGreaterEqual(new[-1], 8500)
        self.assertTrue(all(b > a for a, b in zip(new, new[1:])))

    def test_map_axis_for_boost_keeps_size_and_reaches_peak(self):
        old = [20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120]
        new = mb.map_axis(old, 250, True)
        self.assertEqual(len(new), len(old))
        self.assertIn(100, new)
        self.assertGreaterEqual(new[-1], 250)
        self.assertTrue(all(b > a for a, b in zip(new, new[1:])))

    def test_na_axis_near_baro_is_left_alone(self):
        old = [20, 40, 60, 80, 100]
        self.assertEqual(mb.map_axis(old, 101.3, False), old)

    def test_spark_and_lambda_are_pulled_back_beyond_the_old_top(self):
        t = save.parse(make_tune().encode("latin-1"))
        ign = mb.resample(t.table("IgnAdv Table 1"), [6000], [100, 200], "ign", mb.FUELS["gasoline"])[0]
        lam = mb.resample(t.table("Lambda Table 1"), [6000], [100, 200], "lambda", mb.FUELS["gasoline"])[0]
        self.assertAlmostEqual(ign[1][0], 26 - 0.15 * 100)
        self.assertAlmostEqual(lam[1][0], 0.76)


class Ranking(Base):
    def test_decoder_ranks_before_stored_teeth_and_partials_are_skipped(self):
        root = self.dir / "mtune"
        self.tune_file("mtune/BaseMaps/Engine/Good 60-2.MaxxECU-save", wheel=1)
        self.tune_file("mtune/BaseMaps/Engine/Other decoder.MaxxECU-save", wheel=34)  # stores the idle 60-2
        part = root / "BaseMaps/Load in tunes/part.MaxxECU-save"
        part.parent.mkdir(parents=True)
        part.write_text('<MaxxECUSettingsFile><Fileinfo/><ECUSettingsItem name="A">1</ECUSettingsItem>'
                        "</MaxxECUSettingsFile>", encoding="latin-1")
        e = mb.Engine({"cylinders": 4, "displacement": "2l", "trigger": "60-2"})
        ranked = mb.rank(e, root, 5)
        self.assertEqual([Path(r["file"]).stem for r in ranked], ["Good 60-2", "Other decoder"])
        self.assertGreater(ranked[0]["score"], ranked[1]["score"] + 20)
        self.assertIn("decoder 34", ranked[1]["why"])


class Changes(Base):
    def changes(self, *args) -> tuple:
        base = self.tune_file()
        out = self.dir / "c.json"
        code, text = run("--base", str(base), "--out", str(out), *args)
        return code, text, (json.loads(out.read_text()) if out.exists() else None), base

    def test_injector_swap_leaves_ve_alone(self):
        code, text, doc, _ = self.changes("--injector-flow", "1000cc", "--deadtime", "8:2.2,14:0.9,16:0.8")
        names = [c["name"] for c in doc["changes"]]
        self.assertNotIn("VE Table 1", names)
        self.assertIn("Fuel Injflow", names)
        self.assertEqual(next(c for c in doc["changes"] if c["name"] == "Fuel InjectorPredef")["value"], 0)
        self.assertIn("VE stays", text)

    def test_firing_order_is_written_zero_based(self):
        code, _, doc, _ = self.changes("--cylinders", "6", "--displacement", "3l", "--firing-order", "1-5-3-6-2-4",
                                       "--rev-limit", "6000")
        slots = {c["name"]: c["value"] for c in doc["changes"] if c["name"].startswith("Engine Fireorder")}
        self.assertEqual([slots.get(f"Engine Fireorder {i}") for i in (1, 2, 5, 6)], [None, 4, 1, 3])

    def test_boost_writes_absolute_cut_and_apply_accepts_the_file(self):
        code, _, doc, base = self.changes("--aspiration", "turbo", "--max-boost", "1bar", "--rev-limit", "7500")
        vals = {c["name"]: c.get("value") for c in doc["changes"]}
        self.assertEqual(vals["BoostCut MAP level"], 221)
        self.assertEqual(vals["BoostCut Enable"], 1)
        new = self.dir / "new.MaxxECU-save"
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(tune.main(["apply", str(base), str(self.dir / "c.json"), "-o", str(new)]), 0)
        ve = save.load(new).table("VE Table 1")
        self.assertEqual(len(ve.y.values), 3)
        self.assertGreaterEqual(ve.y.values[-1], 221)
        self.assertGreaterEqual(ve.x.values[-1], 7500)

    def test_generated_tables_are_tagged(self):
        code, _, doc, _ = self.changes("--generate-tables", "--rev-limit", "6500")
        tabs = [c for c in doc["changes"] if "table" in c]
        self.assertEqual(len(tabs), 3)
        self.assertTrue(all("[assumed]" in c["reason"] for c in tabs))

    def test_exit_codes_and_no_overwrite(self):
        base = self.tune_file()
        out = self.dir / "c.json"
        out.write_text("{}")
        self.assertEqual(run("--base", str(base), "--out", str(out))[0], 2)
        self.assertEqual(out.read_text(), "{}")
        self.assertEqual(run("--base", str(base), "--max-boost", "1.2", "--aspiration", "turbo")[0], 2)
        self.assertEqual(run("--base", str(base), "--aspiration", "turbo", "--max-boost", "3.5bar")[0], 1)
        code, text = run("--base", str(base), "--injector-flow", "1200cc", "--injector-impedance", "2ohm",
                         "--ecu", "MINI")
        self.assertEqual(code, 1)
        self.assertIn("resistors", text)

    def table_change(self, doc, name):
        return next((c for c in doc["changes"] if c["name"] == name), None)

    def test_rescaled_cells_are_re_interpolated_not_relabelled(self):
        _, _, doc, base = self.changes("--rev-limit", "8000")
        ve = self.table_change(doc, "VE Table 1")
        old = save.load(base).table("VE Table 1")
        nx = ve["axis"]["x"]
        self.assertNotEqual(nx, old.x.values)
        for yi, y in enumerate(old.y.values):
            for xi, x in enumerate(nx):
                self.assertAlmostEqual(ve["table"][yi][xi], round(old.lookup(x, y), 1), places=6)
        self.assertEqual(ve["table"][2][-1], 92)  # beyond the old 6000 rpm the edge is held

    def test_lean_wot_lambda_is_richened_even_without_axis_changes(self):
        base = self.tune_file(lam=[[0.98] * 4, [0.98] * 4, [0.96] * 4])  # the default tune's 0.96 at 100 kPa
        out = self.dir / "c2.json"
        code, text = run("--base", str(base), "--out", str(out))
        lam = self.table_change(json.loads(out.read_text()), "Lambda Table 1")
        self.assertNotIn("axis", lam)
        self.assertEqual(lam["table"][2], [0.86] * 4)
        self.assertEqual(lam["table"][0], [0.98] * 4)  # light load untouched
        self.assertIn("richened by up to 0.10", text)

    def test_boost_lambda_is_capped_rich(self):
        _, _, doc, _ = self.changes("--aspiration", "turbo", "--max-boost", "1bar", "--fuel", "e85")
        lam = self.table_change(doc, "Lambda Table 1")
        ys = lam["axis"]["y"]
        top = lam["table"][-1]
        self.assertTrue(all(v <= max(0.78, 0.86 - 0.001 * (ys[-1] - 100)) + 1e-9 for v in top))

    def test_alcohol_base_on_petrol_retards_spark_and_warns(self):
        base = self.tune_file(items={"Fuel StoichAFR": 97})
        out = self.dir / "c3.json"
        code, text = run("--base", str(base), "--out", str(out), "--fuel", "gasoline")
        ign = self.table_change(json.loads(out.read_text()), "IgnAdv Table 1")
        self.assertEqual(ign["table"][2], [6, 14, 20, 22])  # 100 kPa row less 4 deg
        self.assertEqual(ign["table"][0], [15, 30, 36, 38])  # 20 kPa row untouched
        self.assertIn("not petrol", text)
        stoich = next(c for c in json.loads(out.read_text())["changes"] if c["name"] == "Fuel StoichAFR")
        self.assertEqual(stoich["value"], 147)

    def test_petrol_base_on_e85_keeps_spark(self):
        _, text, doc, _ = self.changes("--fuel", "e85")
        self.assertIsNone(self.table_change(doc, "IgnAdv Table 1"))
        self.assertIn("conservative for this fuel", text)

    def test_na_engine_on_boosted_base_warns(self):
        base = self.tune_file(items={"BoostCut Enable": 1})
        code, text = run("--base", str(base))
        self.assertIn("base map is boosted", text)

    def test_report_points_at_the_checklist_section(self):
        _, text, _, _ = self.changes()
        self.assertIn("timing light before any load", text)
        self.assertIn("section 6", text)


class HandCalcs(unittest.TestCase):
    """Four very different engines, computed by hand."""

    def test_returnless_pressure_tracks_map(self):
        e = mb.Engine({"cylinders": 8, "displacement": "5.7l", "fuel_pressure": "4bar", "regulator": "returnless",
                       "aspiration": "turbo", "max_boost": "1bar", "baro": "100kpa"})
        self.assertAlmostEqual(mb.across_injector(e, 40), 460)
        self.assertAlmostEqual(mb.across_injector(e, 200), 300)

    def test_returnless_boost_sizing_uses_the_pressure_at_peak(self):
        e = mb.Engine({"cylinders": 4, "displacement": "2l", "fuel_pressure": "4bar", "regulator": "returnless",
                       "aspiration": "turbo", "max_boost": "1bar", "baro": "100kpa", "target_power": "300hp"})
        cc_min = 300 * 0.6 * 453.6 / 60 / 0.745 / (4 * 0.85)
        self.assertAlmostEqual(mb.size_injector(e), cc_min, places=3)  # 3 bar across the nozzle at 200 kPa

    def test_motorcycle_duty_at_13000(self):
        e = mb.Engine({"cylinders": 4, "displacement": "600cc", "fuel_pressure": "3.5bar", "rev_limit": 13000})
        _, total = mb.pulse_ms(e, 230, 88, 101.3, 0.86, 0.6)
        air = 0.00015 * 101300 / (287.05 * 293.15) * 1000 * 0.88
        expect = air / (14.7 * 0.86) / 0.75 / (230 * math.sqrt(3.5 / 3) / 60000) + 0.6
        self.assertAlmostEqual(total, expect, places=6)
        self.assertAlmostEqual(total / mb.cycle_ms(e, 13000), expect / (120000 / 13000), places=6)

    def test_e85_turbo_six_sizing_and_boost_cut(self):
        e = mb.Engine({"cylinders": 6, "displacement": "3l", "fuel": "e85", "aspiration": "turbo",
                       "max_boost": "1.8bar", "fuel_pressure": "4bar", "target_power": "600hp"})
        lb_h = 600 * 0.6 * 14.7 / 9.7
        self.assertAlmostEqual(mb.size_injector(e), lb_h * 453.6 / 60 / 0.785 / 5.1 * math.sqrt(3 / 4), places=3)
        self.assertAlmostEqual(e.peak_map, 281.3)
        self.assertGreaterEqual(mb.map_axis([20, 40, 60, 80, 100, 120, 140, 160, 180, 200], e.peak_map, True)[-1], 301.3)

    def test_low_boost_axis_reaches_the_boost_cut(self):
        self.assertGreaterEqual(mb.map_axis([20, 40, 60, 80, 100, 120], 151.3, True)[-1], 171.3)

    def test_target_power_needing_impossible_ve_is_flagged(self):
        e = mb.Engine({"cylinders": 4, "displacement": "600cc", "rev_limit": 13000, "target_power": "140hp"})
        air_need = 140 * 0.5 * 14.7 * 0.86 * 453.6 / 3600
        air_full = 0.00015 * 101300 / (287.05 * 293.15) * 1000 * 4 * 13000 / 120
        self.assertAlmostEqual(mb.ve_needed(e, 13000), air_need / air_full)
        self.assertGreater(mb.ve_needed(e, 13000), mb.MAX_VE_NEEDED)

    def test_v8_firing_order_zero_based_and_too_many_cylinders_refused(self):
        e = mb.Engine({"cylinders": 8, "firing_order": "1-8-4-3-6-5-7-2"})
        self.assertEqual([o - 1 for o in e.order], [0, 7, 3, 2, 5, 4, 6, 1])
        with self.assertRaises(mb.InputError):
            mb.Engine({"cylinders": 16})


if __name__ == "__main__":
    unittest.main()
