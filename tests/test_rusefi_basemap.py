"""Tests for plugins/ecu/skills/rusefi/scripts/rusefi_basemap.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/rusefi/scripts"
sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location("rusefi_basemap", SCRIPTS / "rusefi_basemap.py")
bm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bm)

BASE = ["--cylinders", "4", "--displacement", "2.0", "--rev-limit", "7000", "--compression", "10",
        "--injector-flow", "440cc", "--injector-pressure", "3bar", "--idle-rpm", "850", "--deadtime", "1.0"]

MSQ = """<?xml version="1.0" encoding="UTF-8"?>
<msq xmlns="http://www.msefi.com/:msq">
<versionInfo fileFormat="5.0" nPages="1" signature="rusEFI master.2026.12.01.uaefi.1"/>
<page number="0">
<constant name="useLambdaOnInterface">"{lam}"</constant>
<constant name="useMetricOnInterface">"{metric}"</constant>
<constant name="map_sensor_type">"MPX4250"</constant>
{extra}
<constant cols="8" digits="1" name="veTable" rows="6" units="%">
{ve}
</constant>
<constant cols="8" digits="2" name="lambdaTable" rows="6" units="lambda">
{ve}
</constant>
<constant cols="1" digits="0" name="veLoadBins" rows="6" units="kPa">1 2 3 4 5 6</constant>
<constant cols="1" digits="0" name="veRpmBins" rows="8" units="RPM">1 2 3 4 5 6 7 8</constant>
</page>
</msq>
"""


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = bm.main(args)
    return code, out.getvalue(), err.getvalue()


def engine(**over):
    d = dict(cylinders=4, displacement=2.0, rev_limit=7000, compression=10, injector_flow=440,
             injector_pressure="300kpa", idle_rpm=850, deadtime=1.0)
    d.update(over)
    return bm.Engine(d)


class FormulaTests(unittest.TestCase):
    def test_standard_air_charge_matches_firmware(self):
        # 0.5 L at 101.325 kPa and 20 C: 0.5 * 101.325 / (0.28705 * 293.15) = 0.602 g
        self.assertAlmostEqual(engine().standard_charge_g(), 0.6021, places=3)

    def test_airmass_scales_with_ve_and_map(self):
        e = engine()
        a = e.airmass_g(100, 100, 20)
        self.assertAlmostEqual(e.airmass_g(50, 100, 20), a / 2)
        self.assertAlmostEqual(e.airmass_g(100, 50, 20), a / 2)

    def test_injector_flow_at_running_pressure(self):
        e = engine(fuel_pressure="400kpa")
        self.assertAlmostEqual(e.inj_flow, 440 * math.sqrt(4 / 3), places=3)

    def test_fixed_rail_loses_flow_in_boost(self):
        ref = engine(aspiration="turbo", max_boost="100kpa")
        fixed = engine(aspiration="turbo", max_boost="100kpa", regulator="fixed")
        self.assertAlmostEqual(ref.flow_gps(0.72, 200), ref.flow_gps(0.72, 30))
        self.assertLess(fixed.flow_gps(0.72, 200), fixed.flow_gps(0.72, 100))

    def test_batch_halves_each_pulse(self):
        self.assertEqual(engine(injection="batch").mode_multiplier(), 0.5)
        self.assertEqual(engine(injection="batch").pulses_per_cycle(), 2)
        self.assertEqual(engine(injection="simultaneous").mode_multiplier(), 0.25)

    def test_tcharge_blend(self):
        e = engine(iat=30)
        self.assertAlmostEqual(e.tcharge(500, 0), 90 + (30 - 90) * 0.25)
        self.assertAlmostEqual(e.tcharge(8000, 100), 90 + (30 - 90) * 0.9)

    def test_rotary_uses_two_stroke_cycle(self):
        e = engine(engine="rotary", cylinders=2, displacement=1.308)
        self.assertAlmostEqual(e.cycle_ms(6000), 10.0)

    def test_units(self):
        self.assertAlmostEqual(bm.parse_quantity("1bar", "kpa", "pressure"), 100)
        self.assertAlmostEqual(bm.parse_quantity("15psi", "kpa", "pressure"), 103.4214, places=3)
        self.assertAlmostEqual(bm.parse_quantity("200hp", "hp", "power"), 149.14, places=2)
        self.assertAlmostEqual(bm.parse_quantity("42lb/hr", "cc", "flow"), 441)


class TableTests(unittest.TestCase):
    def test_spark_never_above_firmware_generator_and_retards_in_boost(self):
        e = engine(aspiration="turbo", max_boost="150kpa", compression=9)
        adv = bm.wot_advance(e)
        self.assertLess(bm.spark_value(e, 5000, 250, adv), bm.spark_value(e, 5000, 100, adv))
        self.assertGreaterEqual(bm.spark_value(e, 5000, 400, adv), 5.0)

    def test_higher_compression_less_advance(self):
        self.assertLess(bm.wot_advance(engine(compression=12)), bm.wot_advance(engine(compression=9)))

    def test_lambda_never_leaner_than_firmware_default(self):
        e = engine(aspiration="turbo", max_boost="150kpa")
        for kpa in (30, 80, 100, 150, 200, 250):
            fw = bm.interp(kpa, list(zip(bm.FW_LAMBDA_LOAD, bm.FW_LAMBDA_ROW)))
            self.assertLessEqual(bm.lambda_value(e, 4000, kpa), fw + 1e-9)

    def test_axes_cover_range_and_increase(self):
        e = engine(aspiration="turbo", max_boost="120kpa")
        load = bm.map_axis(e, 16)
        rpm = bm.rpm_axis(e, 16)
        self.assertGreaterEqual(load[-1], e.max_map)
        self.assertGreaterEqual(rpm[-1], 7000)
        self.assertTrue(all(b > a for a, b in zip(load, load[1:])))
        self.assertTrue(all(b > a for a, b in zip(rpm, rpm[1:])))

    def test_ve_increases_with_map(self):
        e = engine()
        self.assertLess(bm.ve_value(e, 3000, 30), bm.ve_value(e, 3000, 100))


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_report_labels_assumptions(self):
        code, out, _ = run(BASE + ["--map-sensor", "MPX4250"])
        self.assertEqual(code, 0)
        self.assertIn("FIRST START AND LIGHT-LOAD TUNING ONLY", out)
        self.assertIn("knock detection", out)
        self.assertIn("[assumed]", out)
        self.assertIn("[fw: controllers/algo/airmass/speed_density_base.cpp", out)

    def test_missing_required_is_exit_2(self):
        code, out, err = run(["--cylinders", "4"])
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error: "))
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_out_needs_mixture_units(self):
        code, _, err = run(BASE + ["--out", str(self.dir / "c.json")])
        self.assertEqual(code, 2)
        self.assertIn("--mixture-units", err)

    def test_changes_file(self):
        path = self.dir / "c.json"
        code, _, _ = run(BASE + ["--mixture-units", "lambda", "--out", str(path)])
        self.assertEqual(code, 0)
        doc = json.loads(path.read_text())
        byname = {c["name"]: c for c in doc["changes"]}
        self.assertEqual(byname["cylindersCount"]["value"], 4)
        ve = byname["veTable"]["table"]
        self.assertEqual((len(ve), len(ve[0])), (16, 16))
        self.assertEqual(len(byname["veRpmBins"]["table"]), 16)
        self.assertEqual(byname["veRpmBins"]["table"][0], [600.0])
        lam = byname["lambdaTable"]["table"]
        self.assertTrue(all(0.6 <= v <= 1.0 for row in lam for v in row))
        self.assertEqual(byname["crankingCycleBaseFuel"]["table"][0][0], 30.0)
        self.assertEqual(len(byname["crankingCycleBaseFuel"]["table"]), 4)
        for c in doc["changes"]:
            self.assertIn("reason", c)

    def test_refuses_to_overwrite(self):
        path = self.dir / "c.json"
        path.write_text("{}")
        code, _, err = run(BASE + ["--mixture-units", "afr", "--out", str(path)])
        self.assertEqual(code, 2)
        self.assertIn("--force", err)
        self.assertEqual(path.read_text(), "{}")

    def test_msq_sets_shapes_and_afr_units(self):
        msq = self.dir / "t.msq"
        ve = "\n".join(" ".join(["50.0"] * 8) for _ in range(6))
        msq.write_text(MSQ.format(lam="AFR", metric="Metric", ve=ve, extra=""))
        path = self.dir / "c.json"
        code, out, err = run(BASE + ["--msq", str(msq), "--out", str(path)])
        self.assertEqual(code, 0, err)
        byname = {c["name"]: c for c in json.loads(path.read_text())["changes"]}
        self.assertEqual((len(byname["veTable"]["table"]), len(byname["veTable"]["table"][0])), (6, 8))
        lam = byname["lambdaTable"]["table"]
        self.assertTrue(all(12.0 <= v <= 14.7 for row in lam for v in row))
        self.assertIn("MPX4250", out)

    def test_msq_imperial_converts_pressure(self):
        msq = self.dir / "t.msq"
        ve = "\n".join(" ".join(["50.0"] * 8) for _ in range(6))
        msq.write_text(MSQ.format(lam="Lambda", metric="Imperial", ve=ve, extra=""))
        path = self.dir / "c.json"
        code, _, err = run(BASE + ["--msq", str(msq), "--out", str(path)])
        self.assertEqual(code, 0, err)
        byname = {c["name"]: c for c in json.loads(path.read_text())["changes"]}
        self.assertAlmostEqual(byname["fuelReferencePressure"]["value"], 300 * bm.KPA_TO_PSI, places=1)
        # load axis: whole kPa (the stored unit) shown in psi, never whole psi that could repeat
        axis = [r[0] for r in byname["veLoadBins"]["table"]]
        self.assertTrue(all(a < b for a, b in zip(axis, axis[1:])), axis)
        for v in axis:
            self.assertAlmostEqual(v / bm.KPA_TO_PSI, round(v / bm.KPA_TO_PSI), places=2)

    def test_mixture_units_conflict(self):
        msq = self.dir / "t.msq"
        msq.write_text(MSQ.format(lam="AFR", metric="Metric", ve="1", extra=""))
        code, _, err = run(BASE + ["--msq", str(msq), "--mixture-units", "lambda"])
        self.assertEqual(code, 2)
        self.assertIn("disagrees", err)

    def test_bad_msq_is_exit_2(self):
        bad = self.dir / "bad.msq"
        bad.write_text("not xml")
        code, _, err = run(BASE + ["--msq", str(bad)])
        self.assertEqual(code, 2)

    def test_small_injector_fails(self):
        code, out, _ = run(BASE[:-8] + ["--injector-flow", "150cc", "--aspiration", "turbo", "--max-boost", "1bar"])
        self.assertEqual(code, 0)
        self.assertIn("FAIL", out)

    def test_small_map_sensor_fails_for_boost(self):
        code, out, _ = run(BASE + ["--aspiration", "turbo", "--max-boost", "1.5bar", "--map-sensor", "MPX4250"])
        self.assertIn("FAIL: max MAP", out)

    def test_engine_file_and_json(self):
        f = self.dir / "e.json"
        f.write_text(json.dumps(dict(cylinders=6, displacement=3.0, rev_limit=6500, compression=10.5,
                                     injector_flow="550cc", fuel="e85")))
        code, out, _ = run(["--engine-file", str(f), "--json"])
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertIn("veTable", doc["changes"])
        f.write_text(json.dumps(dict(cylinders=6, bogus=1)))
        code, _, err = run(["--engine-file", str(f)])
        self.assertEqual(code, 2)
        self.assertIn("bogus", err)


class ReviewRegressionTests(unittest.TestCase):
    """Defects found in review: unitless pressures, ignored load source, broken pipe, MAP help."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_bare_boost_number_is_refused(self):
        code, _, err = run(BASE + ["--aspiration", "turbo", "--max-boost", "1.2"])
        self.assertEqual(code, 2)
        self.assertIn("no unit", err)
        self.assertIn("1.2bar", err)

    def test_bare_pressure_in_engine_file_is_refused(self):
        f = self.dir / "e.json"
        f.write_text(json.dumps(dict(cylinders=4, displacement=2.0, rev_limit=7000, compression=10,
                                     injector_flow="440cc", injector_pressure=3)))
        code, _, err = run(["--engine-file", str(f)])
        self.assertEqual(code, 2)
        self.assertIn("--injector-pressure", err)
        self.assertIn("no unit", err)

    def test_implausible_values_say_what_was_read(self):
        cases = [
            (["--aspiration", "turbo", "--max-boost", "1.2kpa"], "1.2 kPa"),
            (["--baro", "14.7psi", "--aspiration", "na"], None),            # 101 kPa: fine
            (["--baro", "1bar", "--fuel-pressure", "30psi"], None),         # fine
            (["--baro", "30kpa"], "30 kPa absolute"),
            (["--fuel-pressure", "200bar"], "20000 kPa gauge"),
        ]
        for extra, expect in cases:
            code, _, err = run(BASE + extra)
            if expect is None:
                self.assertEqual(code, 0, (extra, err))
            else:
                self.assertEqual(code, 2, extra)
                self.assertIn("was read as", err)
                self.assertIn(expect, err)

    def test_engine_ranges(self):
        bad = {"--displacement": "20", "--compression": "25", "--rev-limit": "30000",
               "--injector-flow": "42", "--deadtime": "9"}
        for flag, value in bad.items():
            args = list(BASE)
            args[args.index(flag) + 1] = value
            code, _, err = run(args)
            self.assertEqual(code, 2, flag)
            self.assertIn(flag, err)

    def test_fuel_algorithm_and_overrides_always_written(self):
        path = self.dir / "c.json"
        self.assertEqual(run(BASE + ["--mixture-units", "lambda", "--out", str(path)])[0], 0)
        byname = {c["name"]: c for c in json.loads(path.read_text())["changes"]}
        self.assertEqual(byname["fuelAlgorithm"]["value"], "Speed Density")
        for name in ("veOverrideMode", "afrOverrideMode", "ignOverrideMode"):
            self.assertEqual(byname[name]["value"], "None")

    def test_alpha_n_tune_with_map_axes_warns_and_switches(self):
        msq = self.dir / "t.msq"
        ve = "\n".join(" ".join(["50.0"] * 8) for _ in range(6))
        extra = ('<constant name="fuelAlgorithm">"Alpha-N"</constant>\n'
                 '<constant name="ignOverrideMode">"TPS"</constant>')
        msq.write_text(MSQ.format(lam="Lambda", metric="Metric", ve=ve, extra=extra))
        path = self.dir / "c.json"
        code, out, err = run(BASE + ["--msq", str(msq), "--out", str(path)])
        self.assertEqual(code, 0, err)
        self.assertIn("LOAD MISMATCH", out)
        self.assertIn('fuelAlgorithm = "Alpha-N"', out)
        self.assertIn('ignOverrideMode = "TPS"', out)
        byname = {c["name"]: c for c in json.loads(path.read_text())["changes"]}
        self.assertEqual(byname["fuelAlgorithm"]["value"], "Speed Density")
        self.assertEqual(byname["ignOverrideMode"]["value"], "None")

    def test_alpha_n_load_writes_alpha_n(self):
        code, out, _ = run(BASE + ["--load", "tps", "--intake", "itb", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("fuelAlgorithm", json.loads(out)["changes"])

    def test_alpha_n_ve_gives_model_airmass_in_firmware(self):
        """alpha-N airmass is VE at 101.325 kPa and a fixed 20 C; the written VE must still give the
        model's charge [fw: controllers/algo/airmass/alphan_airmass.cpp:17-29]."""
        e = engine(load="tps", intake="itb")
        _, changes = bm.build(e, bm.Target(None, None, e))
        by = {c["name"]: c for c in changes}
        rpms = [r[0] for r in by["veRpmBins"]["table"]]
        tpss = [r[0] for r in by["veLoadBins"]["table"]]
        for li, ri in ((0, 0), (len(tpss) // 2, len(rpms) // 2), (-1, -1)):
            rpm, tps, ve = rpms[ri], tpss[li], by["veTable"]["table"][li][ri]
            fw = e.airmass_g(ve, bm.STD_ATM, bm.STD_IAT + bm.ALPHAN_K - bm.C_K)
            m = bm.tps_to_map(e, rpm, tps)
            model = e.airmass_g(bm.ve_value(e, rpm, m), m, e.tcharge(rpm, tps))
            self.assertAlmostEqual(fw / model, 1.0, delta=0.01)

    def test_broken_pipe_exits_quietly(self):
        class Broken(io.StringIO):
            def write(self, s):
                raise BrokenPipeError

        with contextlib.redirect_stdout(Broken()):
            self.assertEqual(bm.main(BASE), 0)

    def test_unknown_map_sensor_explains_custom(self):
        code, _, err = run(BASE + ["--map-sensor", "Generic 3 bar"])
        self.assertEqual(code, 2)
        self.assertIn("custom:V1:KPA1:V2:KPA2", err)
        self.assertIn("MPX4250", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertEqual(run(BASE + ["--map-sensor", "custom:0.5:20:4.5:300"])[0], 0)


class ColdStartGapTests(unittest.TestCase):
    """Gaps found in a cold-start evaluation: MAP sensor, boost cut, by-hand list, pressure reporting."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def changes(self, extra, msq=None):
        path = self.dir / "c.json"
        if path.exists():
            path.unlink()
        args = BASE + extra + ["--out", str(path)]
        args += ["--msq", str(msq)] if msq else ["--mixture-units", "lambda"]
        code, out, err = run(args)
        self.assertEqual(code, 0, err)
        return {c["name"]: c for c in json.loads(path.read_text())["changes"]}, out

    def test_preset_map_sensor_written_with_ini_label(self):
        byname, _ = self.changes(["--map-sensor", "GM 3 Bar"])
        self.assertEqual(byname["map_sensor_type"]["value"], "GM 3 Bar")
        self.assertIn("rpmHardLimit", byname)

    def test_custom_map_sensor_writes_calibration(self):
        byname, _ = self.changes(["--map-sensor", "custom:0.5:20:4.5:300"])
        self.assertEqual(byname["map_sensor_type"]["value"], "Custom")
        self.assertEqual(byname["mapLowValueVoltage"]["value"], 0.5)
        self.assertEqual(byname["map_sensor_lowValue"]["value"], 20)
        self.assertEqual(byname["mapHighValueVoltage"]["value"], 4.5)
        self.assertEqual(byname["map_sensor_highValue"]["value"], 300)

    def test_no_map_sensor_goes_to_by_hand_list(self):
        byname, out = self.changes([])
        self.assertNotIn("map_sensor_type", byname)
        self.assertNotIn("boostCutPressure", byname)
        self.assertIn("You must still set by hand", out)
        self.assertIn("map_sensor_type: MAP sensor model", out)
        self.assertIn("firingOrder", out)

    def test_boost_cut_is_absolute_peak_plus_margin(self):
        byname, out = self.changes(["--aspiration", "turbo", "--max-boost", "1bar", "--map-sensor", "GM 3 Bar"])
        expect = round(bm.STD_ATM + 100 + bm.BOOST_CUT_MARGIN)
        self.assertEqual(byname["boostCutPressure"]["value"], expect)
        self.assertIn("ABSOLUTE", byname["boostCutPressure"]["reason"])

    def test_boost_cut_capped_by_sensor_top(self):
        byname, out = self.changes(["--aspiration", "turbo", "--max-boost", "1.4bar", "--map-sensor", "MPX4250"])
        top = bm.resolve_map_sensor("MPX4250")["top"]
        self.assertEqual(byname["boostCutPressure"]["value"], round(top - bm.SENSOR_TOP_MARGIN))
        self.assertIn("BELOW peak MAP", out)

    def test_boost_cut_uncapped_with_unknown_sensor(self):
        msq = self.dir / "c.msq"
        ve = "\n".join(" ".join(["50.0"] * 8) for _ in range(6))
        msq.write_text(MSQ.format(lam="Lambda", metric="Metric", ve=ve,
                                  extra='<constant name="map_sensor_type">"Custom"</constant>\n'))
        byname, out = self.changes(["--aspiration", "turbo", "--max-boost", "1bar"], msq=msq)
        self.assertIn("NOT capped", out)
        self.assertIn("boostCutPressure: written as", out)

    def test_map_sensor_table_is_shared(self):
        self.assertIs(bm.MAP_SENSORS, bm.rusefi_msq.MAP_SENSORS)
        self.assertIsNone(bm.resolve_map_sensor("HONDA3BAR"))

    def test_boost_cut_imperial(self):
        msq = self.dir / "t.msq"
        ve = "\n".join(" ".join(["50.0"] * 8) for _ in range(6))
        msq.write_text(MSQ.format(lam="Lambda", metric="Imperial", ve=ve, extra=""))
        byname, _ = self.changes(["--aspiration", "turbo", "--max-boost", "1bar"], msq=msq)
        self.assertAlmostEqual(byname["boostCutPressure"]["value"],
                               round((bm.STD_ATM + 100 + bm.BOOST_CUT_MARGIN) * bm.KPA_TO_PSI), places=0)

    def test_no_conversion_is_not_described_as_one(self):
        byname, out = self.changes([])
        self.assertIn("no conversion", byname["injector_flow"]["reason"])
        self.assertIn("no conversion", out)
        byname, out = self.changes(["--fuel-pressure", "4bar"])
        self.assertIn("sqrt", byname["injector_flow"]["reason"])

    def test_fixed_rail_shows_pressure_drop(self):
        code, out, _ = run(BASE + ["--regulator", "fixed", "--aspiration", "turbo", "--max-boost", "1bar"])
        self.assertEqual(code, 0)
        self.assertIn("dP kPa", out)
        code, out, _ = run(BASE + ["--json", "--regulator", "fixed"])
        pts = json.loads(out)["points"]
        self.assertAlmostEqual(pts[0]["dp_kpa"], 300 + bm.STD_ATM - pts[0]["map_kpa"], places=0)



class InjectorSizingTests(unittest.TestCase):
    def test_fixed_rail_need_matches_duty(self):
        """The needed size must agree with the duty check, both at the reduced drop at peak boost."""
        code, out, _ = run(BASE[:-8] + ["--injector-flow", "550cc", "--aspiration", "turbo", "--max-boost", "1bar",
                                        "--regulator", "fixed", "--target-power", "300hp", "--json"])
        self.assertEqual(code, 0)
        p = json.loads(out)["sizing"]["power"]
        self.assertGreater(p["needed_cc_min_at_fuel_pressure"], 550)
        self.assertAlmostEqual(p["needed_cc_min_at_fuel_pressure"], 550 * p["duty_at_target_pct"] / 85, delta=2)


if __name__ == "__main__":
    unittest.main()
