"""Tests for plugins/ecu/skills/engine-tuning/scripts/engine_calc.py.

Expected values are worked by hand from the formulas, not taken from the script's output.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/engine-tuning/scripts/engine_calc.py"
_spec = importlib.util.spec_from_file_location("engine_calc", SCRIPT)
ec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ec)


def run(*args: str):
    """Return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = ec.main(list(args))
        except SystemExit as exc:  # argparse errors
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def number(out: str, pattern: str) -> float:
    """First number captured by pattern, which holds one group like r'(\\S+) g/s'."""
    m = re.search(pattern, out)
    assert m, f"{pattern!r} not found in:\n{out}"
    return float(m.group(1))


class UnitsTests(unittest.TestCase):
    def test_gauge_to_absolute(self):
        # 15 psi = 103.42 kPa; + 101.325 = 204.75 kPa = 2.0475 bar
        code, out, _ = run("units", "pressure", "15psi", "--kind", "gauge", "--baro", "101.325")
        self.assertEqual(code, 0)
        self.assertAlmostEqual(number(out, r"kPa: absolute ([\d.]+)"), 204.746, delta=0.002)
        self.assertAlmostEqual(number(out, r"bar: absolute ([\d.]+)"), 2.047, delta=0.002)

    def test_absolute_to_gauge(self):
        _, out, _ = run("units", "pressure", "2bar", "--kind", "abs", "--baro", "100")
        self.assertAlmostEqual(number(out, r"kPa: absolute \S+, gauge (\S+)"), 100.0, delta=0.001)

    def test_pressure_refusals(self):
        self.assertEqual(run("units", "pressure", "15psi", "--kind", "gauge")[0], 2)  # gauge needs baro
        self.assertEqual(run("units", "pressure", "15", "--kind", "abs")[0], 2)  # no unit
        self.assertEqual(run("units", "pressure", "15psi", "--kind", "gauge", "--baro", "14.7")[0], 2)  # baro in psi
        self.assertEqual(run("units", "pressure", "-120kpa", "--kind", "gauge", "--baro", "101")[0], 2)  # below vacuum

    def test_pressure_must_say_gauge_or_absolute(self):
        code, _, err = run("units", "pressure", "15psi")
        self.assertEqual(code, 2)
        self.assertIn("--kind", err)

    def test_temperature(self):
        _, out, _ = run("units", "temp", "194f")
        self.assertIn("90.00 C", out)
        self.assertEqual(run("units", "temp", "-300c")[0], 2)
        self.assertEqual(run("units", "temp", "90")[0], 2)

    def test_flow_volume_to_mass(self):
        # 440 cc/min x 0.745 g/cc = 327.8 g/min = 5.4633 g/s = 19.668 kg/h = 43.36 lb/h
        _, out, _ = run("units", "flow", "440cc/min", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"(\S+) g/s"), 5.4633, delta=0.0002)
        self.assertAlmostEqual(number(out, r"(\S+) kg/h"), 19.668, delta=0.001)
        self.assertAlmostEqual(number(out, r"(\S+) lb/h"), 43.36, delta=0.01)

    def test_flow_lb_per_h_to_cc(self):
        # 42 lb/h = 19051 g/h = 317.5 g/min / 0.745 = 426.2 cc/min
        _, out, _ = run("units", "flow", "42lb/h", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"(\S+) cc/min"), 426.2, delta=0.2)

    def test_flow_needs_density_for_cc(self):
        self.assertEqual(run("units", "flow", "440cc/min")[0], 2)
        self.assertEqual(run("units", "flow", "-5g/s")[0], 2)
        code, out, _ = run("units", "flow", "10g/s")  # mass to mass works without a fuel
        self.assertEqual(code, 0)
        self.assertAlmostEqual(number(out, r"(\S+) lb/min"), 1.3228, delta=0.0005)


class LambdaTests(unittest.TestCase):
    def test_gasoline_both_ways(self):
        _, out, _ = run("lambda", "--lambda", "0.85", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"AFR (\S+):1"), 12.495, delta=0.001)
        _, out, _ = run("lambda", "--afr", "12.495", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"lambda (\S+),"), 0.85, delta=0.0005)

    def test_e85_by_mass(self):
        # gasoline 0.15 x 0.745 = 0.11175 g, ethanol 0.85 x 0.789 = 0.67065 g per cc of blend
        # stoich = (0.11175 x 14.7 + 0.67065 x 9.0) / 0.7824 = 9.814; density 0.7824
        _, out, _ = run("lambda", "--lambda", "1", "--fuel", "e85")
        self.assertAlmostEqual(number(out, r"AFR (\S+):1"), 9.814, delta=0.002)
        self.assertAlmostEqual(ec.resolve_fuel("e85", ec.fuel_table(None))[2], 0.7824, places=4)

    def test_afr_on_another_fuel_warns_about_the_gauge_scale(self):
        _, out, _ = run("lambda", "--afr", "12.5", "--fuel", "e85")
        self.assertIn("0.850", out)  # 12.5 / 14.7
        self.assertNotIn("gasoline scale", run("lambda", "--afr", "12.5", "--fuel", "gasoline")[1])

    def test_blend_ends_equal_pure_fuels(self):
        self.assertEqual(ec.resolve_fuel("e0", ec.fuel_table(None))[1:], (14.7, 0.745))
        self.assertEqual(ec.resolve_fuel("e100", ec.fuel_table(None))[1:], (9.0, 0.789))

    def test_override_and_custom(self):
        _, out, _ = run("lambda", "--lambda", "1", "--fuel", "gasoline", "--set", "gasoline.stoich=14.0")
        self.assertAlmostEqual(number(out, r"AFR (\S+):1"), 14.0, delta=0.001)
        _, out, _ = run("lambda", "--lambda", "0.9", "--stoich", "10")
        self.assertAlmostEqual(number(out, r"AFR (\S+):1"), 9.0, delta=0.001)

    def test_refusals(self):
        self.assertEqual(run("lambda", "--lambda", "12.5", "--fuel", "gasoline")[0], 2)  # an AFR
        self.assertEqual(run("lambda", "--afr", "0.85", "--fuel", "gasoline")[0], 2)  # a lambda
        self.assertEqual(run("lambda", "--lambda", "0.9")[0], 2)  # no fuel
        self.assertEqual(run("lambda", "--lambda", "0.9", "--afr", "13", "--fuel", "gasoline")[0], 2)
        self.assertEqual(run("lambda", "--lambda", "1", "--fuel", "e0.85")[0], 2)  # fraction
        self.assertEqual(run("lambda", "--lambda", "1", "--fuel", "e101")[0], 2)
        self.assertEqual(run("lambda", "--lambda", "1", "--fuel", "kerosene")[0], 2)
        self.assertEqual(run("lambda", "--lambda", "1", "--fuel", "gasoline", "--set", "x.stoich=1")[0], 2)
        self.assertEqual(run("lambda", "--lambda", "1", "--fuel", "gasoline", "--density", "745")[0], 2)  # lambda takes no density


AIR = ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "6000", "--ve", "100", "--map", "100kpa", "--iat", "25"]


class AirflowTests(unittest.TestCase):
    def test_four_stroke(self):
        # rho = 100000 / (287.05 x 298.15) = 1.16844 kg/m3; x 0.5 L = 0.58422 g per cylinder
        # 6000 rpm 4-stroke = 50 cycles/s; x 4 cylinders = 116.84 g/s = 15.46 lb/min
        _, out, _ = run(*AIR, "--strokes", "4")
        self.assertAlmostEqual(number(out, r"per cylinder per cycle (\S+) g"), 0.58422, delta=0.0002)
        self.assertAlmostEqual(number(out, r"air flow (\S+) g/s"), 116.84, delta=0.05)
        self.assertAlmostEqual(number(out, r"= (\S+) lb/min"), 15.46, delta=0.01)

    def test_two_stroke_doubles_cycles(self):
        _, out, _ = run(*AIR, "--strokes", "2")
        self.assertAlmostEqual(number(out, r"air flow (\S+) g/s"), 233.69, delta=0.1)

    def test_fuel_at_lambda(self):
        # 584.22 mg / (0.85 x 14.7) = 46.76 mg per cylinder per cycle
        _, out, _ = run(*AIR, "--strokes", "4", "--lambda", "0.85", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"fuel per cylinder per cycle (\S+) mg"), 46.76, delta=0.02)

    def test_refusals(self):
        def with_(**kw):
            args = list(AIR) + ["--strokes", "4"]
            for k, v in kw.items():
                args[args.index("--" + k) + 1] = v
            return run(*args)[0]
        self.assertEqual(with_(ve="0.95"), 2)         # fraction
        self.assertEqual(with_(map="-50kpa"), 2)      # vacuum gauge
        self.assertEqual(with_(map="100"), 2)         # no unit
        self.assertEqual(with_(map="1.5"), 2)
        self.assertEqual(with_(displacement="2000"), 2)  # cc
        self.assertEqual(with_(iat="-400"), 2)
        self.assertEqual(with_(rpm="-6000"), 2)
        self.assertEqual(run(*AIR)[0], 2)             # strokes missing
        self.assertEqual(run(*AIR, "--strokes", "4", "--fuel", "gasoline")[0], 2)  # fuel but no lambda


class InjectorTests(unittest.TestCase):
    def test_size_from_power(self):
        # 400 hp x 0.55 = 220 lb/h; / 4 / 0.8 = 68.75 lb/h = 31184 g/h = 519.7 g/min / 0.745 = 697.6 cc/min
        _, out, _ = run("injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"injector flow (\S+) cc/min"), 697.6, delta=0.3)
        self.assertAlmostEqual(number(out, r"cc/min = (\S+) lb/h"), 68.75, delta=0.06)

    def test_size_gives_a_gasoline_rating_for_a_dense_fuel(self):
        # 100 g/s air / (0.8 x 9.814) = 12.737 g/s; / 4 / 0.8 = 3.9803 g/s = 305.2 cc/min of E85;
        # x sqrt(0.7824 / 0.745) = 312.8 cc/min on the test fluid
        _, out, _ = run("injector", "size", "--air-gs", "100", "--lambda", "0.8", "--fuel", "e85", "--injectors", "4")
        self.assertAlmostEqual(number(out, r"required injector flow (\S+) cc"), 305.2, delta=0.5)
        self.assertAlmostEqual(number(out, r"at least (\d+) cc/min"), 313, delta=1)

    def test_size_units_agree(self):
        # 298.28 kW, 334.6 g/kWh is the same demand as 400 hp at 0.55 lb/hp/h
        _, a, _ = run("injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4", "--fuel", "gasoline")
        _, b, _ = run("injector", "size", "--power", "298.28kw", "--bsfc", "334.6g/kwh", "--injectors", "4", "--fuel", "gasoline")
        self.assertAlmostEqual(number(a, r"injector flow (\S+) cc/min"), number(b, r"injector flow (\S+) cc/min"), delta=0.5)

    def test_size_from_airflow(self):
        # 100 g/s / (0.8 x 14.7) = 8.503 g/s; 2 injectors, 80%: 5.314 g/s = 427.9 cc/min
        _, out, _ = run("injector", "size", "--air-gs", "100", "--lambda", "0.8", "--injectors", "2", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"injector flow (\S+) cc/min"), 427.9, delta=0.5)

    def test_size_refusals(self):
        base = ["injector", "size", "--injectors", "4", "--fuel", "gasoline"]
        self.assertEqual(run(*base, "--power", "400", "--bsfc", "0.55lb/hp/h")[0], 2)    # no power unit
        self.assertEqual(run(*base, "--power", "400hp", "--bsfc", "0.55")[0], 2)          # no bsfc unit
        self.assertEqual(run(*base, "--power", "400hp", "--bsfc", "5lb/hp/h")[0], 2)
        self.assertEqual(run(*base, "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--max-duty", "0.8")[0], 2)
        self.assertEqual(run(*base)[0], 2)                                                # no source
        self.assertEqual(run("injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4")[0], 2)  # no fuel

    def test_pressure(self):
        # 440 x sqrt(4 / 3) = 508.07
        _, out, _ = run("injector", "pressure", "--flow", "440cc/min", "--rated-dp", "3bar", "--actual-dp", "4bar")
        self.assertAlmostEqual(number(out, r"flow (\S+) cc/min"), 508.07, delta=0.02)
        _, out, _ = run("injector", "pressure", "--flow", "440cc/min", "--rated-dp", "300kpa", "--actual-dp", "43.51psi")
        self.assertAlmostEqual(number(out, r"multiplier (\S+),"), 1.0, delta=0.001)
        self.assertEqual(run("injector", "pressure", "--flow", "440", "--rated-dp", "3bar", "--actual-dp", "4bar")[0], 2)

    def test_duty(self):
        # 6000 rpm 4-stroke: cycle 20 ms. 10 ms once = 50%; 2-stroke cycle is 10 ms, so 5 ms = 50%
        _, out, _ = run("injector", "duty", "--pw", "10", "--rpm", "6000", "--events", "1", "--strokes", "4")
        self.assertIn("duty 50.0%", out)
        _, out, _ = run("injector", "duty", "--pw", "5", "--rpm", "6000", "--events", "1", "--strokes", "2")
        self.assertIn("duty 50.0%", out)
        _, out, _ = run("injector", "duty", "--pw", "5", "--rpm", "6000", "--events", "2", "--strokes", "4")
        self.assertIn("duty 50.0%", out)

    def test_duty_over_100_is_refused(self):
        self.assertEqual(run("injector", "duty", "--pw", "11", "--rpm", "6000", "--events", "2", "--strokes", "4")[0], 2)
        self.assertEqual(run("injector", "duty", "--pw", "10", "--rpm", "6000", "--strokes", "4")[0], 2)  # events missing

    def test_pulse_width(self):
        # 10 mg / 0.745 g/cc = 0.013423 cc; at 440 cc/min = 7.3333 cc/s -> 1.8305 ms open; + 0.8 ms dead time
        _, out, _ = run("injector", "pw", "--fuel-mg", "10", "--flow", "440cc/min", "--deadtime", "0.8",
                        "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"pulse width (\S+) ms"), 2.6305, delta=0.001)
        self.assertAlmostEqual(number(out, r"duty (\S+)%"), 13.15, delta=0.05)
        # two events halve the fuel per event
        _, out, _ = run("injector", "pw", "--fuel-mg", "10", "--flow", "440cc/min", "--deadtime", "0",
                        "--rpm", "6000", "--events", "2", "--strokes", "4", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"open time (\S+) ms"), 0.9153, delta=0.001)

    def test_pulse_width_from_air(self):
        # 100 mg air / (1 x 14.7) = 6.80 mg fuel -> 6.80 / 0.745 / 440 x 60 = 1.2447 ms
        _, out, _ = run("injector", "pw", "--air-mg", "100", "--lambda", "1", "--flow", "440cc/min", "--deadtime", "0",
                        "--rpm", "3000", "--events", "1", "--strokes", "4", "--fuel", "gasoline")
        self.assertAlmostEqual(number(out, r"open time (\S+) ms"), 1.2447, delta=0.002)


class BoostTests(unittest.TestCase):
    BASE = ["boost", "--boost", "100kpa", "--baro", "100", "--ambient", "26.85", "--comp-eff", "70"]

    def test_temperatures_and_density(self):
        # PR = 200 / 100 = 2; 2^(2/7) = 1.21901; Tout = 300 x (1 + 0.21901 / 0.7) = 393.86 K = 120.7 C
        # IC 80% to 300 K: 393.86 - 0.8 x 93.86 = 318.77 K = 45.6 C; density (200 / 318.77) / (100 / 300) = 1.882
        _, out, _ = run(*self.BASE, "--ic-eff", "80")
        self.assertIn("= 200.0 / 100.0 = 2.0000", out)
        self.assertAlmostEqual(number(out, r"outlet (\S+) C"), 120.7, delta=0.1)
        self.assertAlmostEqual(number(out, r"after intercooler (\S+) C"), 45.6, delta=0.1)
        self.assertAlmostEqual(number(out, r"air density (\S+) x"), 1.882, delta=0.003)

    def test_losses_change_pressure_ratio(self):
        # inlet loss 5 -> 95 kPa in; 10 kPa after the compressor -> 210 out; PR = 2.2105
        _, out, _ = run(*self.BASE, "--inlet-loss", "5", "--ic-loss", "10")
        self.assertIn("= 210.0 / 95.0 = 2.2105", out)

    def test_corrected_flow(self):
        # reference equal to the inlet state returns the flow; 5 kPa inlet loss divides by 95 / 100
        _, out, _ = run(*self.BASE, "--mass-flow", "40g/s", "--ref-temp-k", "300", "--ref-press-kpa", "100")
        self.assertAlmostEqual(number(out, r"corrected flow (\S+) g/s"), 40.0, delta=0.01)
        _, out, _ = run(*self.BASE, "--inlet-loss", "5", "--mass-flow", "40g/s", "--ref-temp-k", "300", "--ref-press-kpa", "100")
        self.assertAlmostEqual(number(out, r"corrected flow (\S+) g/s"), 42.105, delta=0.01)

    def test_refusals(self):
        self.assertEqual(run(*self.BASE, "--mass-flow", "40g/s")[0], 2)  # no reference conditions
        self.assertEqual(run(*self.BASE, "--mass-flow", "40g/s", "--ref-temp-k", "15", "--ref-press-kpa", "100")[0], 2)  # C
        self.assertEqual(run("boost", "--boost", "15", "--baro", "100", "--ambient", "25", "--comp-eff", "70")[0], 2)
        self.assertEqual(run("boost", "--boost", "0psi", "--baro", "100", "--ambient", "25", "--comp-eff", "70")[0], 2)
        self.assertEqual(run("boost", "--boost", "100kpa", "--baro", "100", "--ambient", "25", "--comp-eff", "0.7")[0], 2)
        self.assertEqual(run("boost", "--boost", "100kpa", "--baro", "100", "--ambient", "25", "--comp-eff", "99")[0], 2)
        self.assertEqual(run("boost", "--boost", "900kpa", "--baro", "100", "--ambient", "25", "--comp-eff", "70")[0], 2)
        self.assertEqual(run(*self.BASE, "--ic-eff", "0.8")[0], 2)


class VeTests(unittest.TestCase):
    def test_lean_raises_ve(self):
        # 80 x 0.92 / 0.85 = 86.588
        _, out, _ = run("ve", "--old-ve", "80", "--measured-lambda", "0.92", "--target-lambda", "0.85")
        self.assertAlmostEqual(number(out, r"new VE (\S+)%"), 86.59, delta=0.01)

    def test_rich_lowers_ve(self):
        _, out, _ = run("ve", "--old-ve", "80", "--measured-lambda", "0.80", "--target-lambda", "0.85")
        self.assertAlmostEqual(number(out, r"new VE (\S+)%"), 75.29, delta=0.01)

    def test_trim_is_added_back(self):
        # on target only because the ECU added 10% fuel: the table itself is 10% short -> 88.0
        _, out, _ = run("ve", "--old-ve", "80", "--measured-lambda", "0.85", "--target-lambda", "0.85", "--trim", "10")
        self.assertAlmostEqual(number(out, r"new VE (\S+)%"), 88.0, delta=0.01)

    def test_limit_and_units(self):
        self.assertEqual(run("ve", "--old-ve", "80", "--measured-lambda", "1.5", "--target-lambda", "0.85")[0], 2)
        self.assertEqual(run("ve", "--old-ve", "80", "--measured-lambda", "1.5", "--target-lambda", "0.85", "--max-change", "100")[0], 2)
        code, out, _ = run("ve", "--old-ve", "80", "--measured-lambda", "1.0", "--target-lambda", "0.85", "--max-change", "20")
        self.assertEqual(code, 0)
        self.assertIn("apply all of it", out)  # never leave a lean cell half corrected

    def test_removing_fuel_is_done_in_halves(self):
        code, out, _ = run("ve", "--old-ve", "80", "--measured-lambda", "0.80", "--target-lambda", "0.90")
        self.assertEqual(code, 0)
        self.assertIn("apply half", out)
        self.assertEqual(run("ve", "--old-ve", "0.8", "--measured-lambda", "0.9", "--target-lambda", "0.85")[0], 2)
        self.assertEqual(run("ve", "--old-ve", "80", "--measured-lambda", "12.5", "--target-lambda", "0.85")[0], 2)


class PistonTests(unittest.TestCase):
    def test_speed(self):
        # 2 x 0.086 m x 7000 / 60 = 20.067 m/s
        _, out, _ = run("piston", "speed", "--stroke", "86", "--rpm", "7000")
        self.assertAlmostEqual(number(out, r"Result:\s+(\S+) m/s"), 20.067, delta=0.01)
        self.assertEqual(run("piston", "speed", "--stroke", "3.4", "--rpm", "7000")[0], 2)  # inches
        self.assertEqual(run("piston", "speed", "--stroke", "86")[0], 2)

    def test_knock_frequency(self):
        # c = sqrt(1.3 x 287 x 2400) = 946.3 m/s; f = 1.8412 x 946.3 / (pi x 0.086) = 6449 Hz
        _, out, _ = run("piston", "knock", "--bore", "86")
        self.assertAlmostEqual(number(out, r"\(1,0\) root 1.8412: (\d+) Hz"), 6449, delta=5)
        self.assertIn("[assumed", out)
        # frequency is inversely proportional to bore
        _, out2, _ = run("piston", "knock", "--bore", "172")
        self.assertAlmostEqual(number(out2, r"\(1,0\) root 1.8412: (\d+) Hz"), 3224.5, delta=5)
        self.assertEqual(run("piston", "knock", "--bore", "3.4")[0], 2)

    def test_degrees_and_ms(self):
        _, out, _ = run("piston", "deg2ms", "--rpm", "6000", "--deg", "720", "--strokes", "4")
        self.assertIn("20.000 ms", out)
        _, out, _ = run("piston", "deg2ms", "--rpm", "6000", "--deg", "360", "--strokes", "2")
        self.assertIn("10.000 ms", out)
        _, out, _ = run("piston", "ms2deg", "--rpm", "6000", "--ms", "2", "--strokes", "4")
        self.assertIn("72.00 crank degrees", out)
        self.assertEqual(run("piston", "deg2ms", "--rpm", "6000", "--deg", "800", "--strokes", "4")[0], 2)
        self.assertEqual(run("piston", "deg2ms", "--rpm", "6000", "--deg", "-10", "--strokes", "4")[0], 2)
        self.assertEqual(run("piston", "ms2deg", "--rpm", "6000", "--ms", "25", "--strokes", "4")[0], 2)
        self.assertEqual(run("piston", "ms2deg", "--rpm", "6000", "--ms", "2")[0], 2)  # strokes missing


class FuelSwitchTests(unittest.TestCase):
    def test_gasoline_to_e85(self):
        # mass 14.7 / 9.814 = 1.4978; volume x 0.745 / 0.7824 = 1.4262; time x sqrt(0.9522) = 1.4616
        _, out, _ = run("fuelswitch", "--from", "gasoline", "--to", "e85")
        self.assertAlmostEqual(number(out, r"mass x(\S+),"), 1.498, delta=0.002)
        self.assertAlmostEqual(number(out, r"tank\) x(\S+),"), 1.426, delta=0.002)
        self.assertAlmostEqual(number(out, r"open time x(\S+)"), 1.462, delta=0.002)

    def test_pulse_width_keeps_dead_time(self):
        # (5 - 1) x 1.4616 + 1 = 6.846
        _, out, _ = run("fuelswitch", "--from", "e0", "--to", "e85", "--pw", "5", "--deadtime", "1")
        self.assertAlmostEqual(number(out, r"-> (\S+) ms"), 6.846, delta=0.005)

    def test_identity_and_reverse(self):
        _, out, _ = run("fuelswitch", "--from", "e30", "--to", "e30")
        self.assertAlmostEqual(number(out, r"open time x(\S+)"), 1.0, delta=0.0005)
        _, a, _ = run("fuelswitch", "--from", "gasoline", "--to", "methanol")
        _, b, _ = run("fuelswitch", "--from", "methanol", "--to", "gasoline")
        self.assertAlmostEqual(number(a, r"open time x(\S+)") * number(b, r"open time x(\S+)"), 1.0, delta=0.002)

    def test_refusals(self):
        self.assertEqual(run("fuelswitch", "--from", "gasoline", "--to", "e0.85")[0], 2)
        self.assertEqual(run("fuelswitch", "--from", "gasoline", "--to", "e85", "--pw", "1", "--deadtime", "1.5")[0], 2)
        self.assertEqual(run("fuelswitch", "--from", "gasoline")[0], 2)


class CliTests(unittest.TestCase):
    def test_error_goes_to_stderr_with_exit_2(self):
        code, out, err = run("lambda", "--lambda", "12.5", "--fuel", "gasoline")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("error:", err)
        self.assertIn("--afr", err)

    def test_output_has_the_four_parts(self):
        _, out, _ = run("lambda", "--lambda", "0.9", "--fuel", "gasoline")
        for part in ("Inputs:", "Formula:", "Result:", "Assumptions:"):
            self.assertIn(part, out)

    def test_script_runs_standalone(self):
        done = subprocess.run([sys.executable, "-I", str(SCRIPT), "units", "temp", "90c"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        done = subprocess.run([sys.executable, "-I", str(SCRIPT), "units", "temp", "90"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)

    def test_no_subcommand_is_an_error(self):
        self.assertNotEqual(run()[0], 0)


class RefusalTests(unittest.TestCase):
    """Options that would be ignored, ambiguous or out of range are refused with exit 2."""

    def refused(self, *args, text=""):
        code, out, err = run(*args)
        self.assertEqual((code, out), (2, ""), args)
        self.assertIn(text, err)

    def test_lambda_above_2_needs_diesel(self):
        self.refused("lambda", "--lambda", "3", "--fuel", "gasoline", text="--afr")
        self.refused("injector", "size", "--air-gs", "100", "--lambda", "12", "--injectors", "4", "--fuel", "gasoline")
        self.refused("ve", "--old-ve", "80", "--measured-lambda", "3", "--target-lambda", "1")
        self.refused("lambda", "--afr", "40", "--fuel", "gasoline")  # lambda 2.7
        self.assertEqual(run("lambda", "--lambda", "3", "--fuel", "diesel")[0], 0)

    def test_integers_are_not_truncated(self):
        self.refused("injector", "duty", "--pw", "5", "--rpm", "6000", "--events", "1.5", "--strokes", "4")
        self.refused("injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4.5", "--fuel", "gasoline")
        self.refused(*AIR[:3], "4.5", *AIR[4:], "--strokes", "4")

    def test_fuelswitch_dead_time_goes_with_pw(self):
        self.refused("fuelswitch", "--from", "e0", "--to", "e85", "--pw", "5", text="--deadtime")
        self.refused("fuelswitch", "--from", "e0", "--to", "e85", "--deadtime", "1", text="--pw")

    def test_set_cannot_bypass_the_range_check(self):
        self.refused("lambda", "--lambda", "1", "--fuel", "gasoline", "--set", "gasoline.stoich=1")
        self.refused("lambda", "--lambda", "1", "--fuel", "e85", "--set", "ethanol.density=790")
        self.refused("fuelswitch", "--from", "e0", "--to", "e85", "--set", "gasoline.density=0.0")
        self.refused("fuelswitch", "--from", "e0", "--to", "e85", "--set", "gasoline.stoich=1e999")
        self.refused("fuelswitch", "--from", "e0", "--to", "e85", "--set", "gasoline.stoich=1.2.3")

    def test_gamma_and_gas_constant_ranges(self):
        self.refused("piston", "knock", "--bore", "86", "--gamma", "2")
        self.refused("piston", "knock", "--bore", "86", "--gas-r", "8.3")
        self.refused(*TURBO, "--gamma", "1.1")

    def test_ignored_options(self):
        self.refused(*TURBO, "--ic-coolant", "30", text="--ic-eff")
        self.refused(*TURBO, "--ref-temp-k", "300", text="--mass-flow")
        self.refused(*TURBO, "--ref-press-kpa", "100", text="--mass-flow")
        self.refused(*AIR, "--strokes", "4", "--fuel", "gasoline", text="--lambda")
        self.refused(*AIR, "--strokes", "4", "--stoich", "14.7", text="--lambda")
        self.refused("injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--lambda", "0.8",
                     "--injectors", "4", "--fuel", "gasoline", text="--lambda")
        self.refused("injector", "size", "--air-gs", "100", "--lambda", "0.8", "--bsfc", "0.55lb/hp/h",
                     "--injectors", "4", "--fuel", "gasoline", text="--bsfc")
        self.refused("injector", "size", "--power", "400hp", "--injectors", "4", "--fuel", "gasoline", text="--bsfc")
        self.refused("injector", "pw", "--fuel-mg", "10", "--lambda", "1", "--flow", "440cc/min", "--deadtime", "0.8",
                     "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline", text="--lambda")
        self.refused("injector", "pw", "--air-mg", "100", "--flow", "440cc/min", "--deadtime", "0.8",
                     "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline", text="--lambda")
        self.refused("injector", "pw", "--fuel-mg", "10", "--stoich", "14.7", "--flow", "440cc/min", "--deadtime", "0.8",
                     "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline", text="--stoich")
        self.refused("lambda", "--lambda", "1", "--fuel", "gasoline", "--density", "0.74")  # option does not exist
        self.refused("units", "flow", "10g/s", "--stoich", "14.7")

    def test_units_are_required_on_pressures_and_flows(self):
        self.refused("boost", "--boost", "100", "--baro", "100", "--ambient", "25", "--comp-eff", "70", text="unit")
        self.refused(*TURBO, "--mass-flow", "40", "--ref-temp-k", "300", "--ref-press-kpa", "100", text="unit")
        self.refused(*TURBO, "--mass-flow", "40cc/min", "--ref-temp-k", "300", "--ref-press-kpa", "100", text="unit")

    def test_trim_fraction_trap(self):
        self.refused("ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "0.9", "--trim", "0.05", text="fraction")
        self.refused("ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "0.9", "--trim", "-0.5", text="fraction")
        self.refused("ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "0.9", "--trim", "40")


class BoostInputTests(unittest.TestCase):
    TAIL = ["--baro", "100", "--ambient", "26.85", "--comp-eff", "70"]

    def test_map_is_the_same_as_gauge_boost(self):
        _, a, _ = run("boost", "--boost", "100kpa", *self.TAIL)
        _, b, _ = run("boost", "--map", "200kpa", *self.TAIL)
        self.assertIn("= 200.0 / 100.0 = 2.0000", b)
        self.assertEqual(number(a, r"outlet (\S+) C"), number(b, r"outlet (\S+) C"))
        self.assertIn("ABSOLUTE", b)
        self.assertIn("GAUGE", a)

    def test_exactly_one_of_boost_and_map(self):
        self.assertEqual(run("boost", *self.TAIL)[0], 2)
        self.assertEqual(run("boost", "--boost", "1bar", "--map", "200kpa", *self.TAIL)[0], 2)
        self.assertEqual(run("boost", "--map", "90kpa", *self.TAIL)[0], 2)  # below baro is not boost

    def test_mass_flow_unit_is_converted(self):
        # 40 lb/min = 40 x 453.59237 / 60 = 302.39 g/s; reference equal to the inlet state
        _, out, _ = run("boost", "--boost", "100kpa", *self.TAIL, "--mass-flow", "40lb/min", "--ref-temp-k", "300", "--ref-press-kpa", "100")
        self.assertAlmostEqual(number(out, r"corrected flow (\S+) g/s"), 302.39, delta=0.02)


class MiscInputTests(unittest.TestCase):
    def test_ve_warning_without_boost(self):
        _, out, _ = run(*AIR[:8], "130", *AIR[9:], "--strokes", "4")
        self.assertIn("VE above 125%", out)

    def test_density_only_calls_need_no_stoich(self):
        args = ["injector", "pw", "--fuel-mg", "10", "--flow", "440cc/min", "--deadtime", "0.8", "--rpm", "6000", "--events", "1", "--strokes", "4"]
        code, out, _ = run(*args, "--density", "0.745")
        self.assertEqual(code, 0)
        self.assertAlmostEqual(number(out, r"open time (\S+) ms"), 1.8305, delta=0.001)
        self.assertEqual(run(*args)[0], 2)  # but a density is needed

    def test_every_leaf_has_help_with_units(self):
        code, out, _ = run("injector", "size", "--help")
        self.assertEqual(code, 0)
        self.assertIn("g/s", out)
        self.assertIn("lb/hp/h", out)


TURBO = ["boost", "--boost", "100kpa", "--baro", "100", "--ambient", "26.85", "--comp-eff", "70"]
HARD = ["nan", "inf", "-inf", "1e308", "1e999", "99999999999", "abc", "", "5furlong", "psi", "5 psi psi", "1e999bar"]
EDGE = ["0", "-1", "-0", "0kpa", "-5psi"]  # may be valid for some fields, but must never crash
FUZZ = [  # every numeric option of every mode; each is attacked with BAD (and UNITED for options that take a unit)
    ["units", "pressure", "V", "--kind", "gauge", "--baro", "101"],
    ["units", "temp", "V"], ["units", "flow", "V", "--fuel", "gasoline"],
    ["lambda", "--lambda", "V", "--fuel", "gasoline"], ["lambda", "--afr", "V", "--fuel", "gasoline"],
    ["lambda", "--lambda", "1", "--stoich", "V"],
    ["airflow", "--displacement", "V", "--cylinders", "4", "--rpm", "6000", "--ve", "90", "--map", "100kpa", "--iat", "25", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "V", "--rpm", "6000", "--ve", "90", "--map", "100kpa", "--iat", "25", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "V", "--ve", "90", "--map", "100kpa", "--iat", "25", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "6000", "--ve", "V", "--map", "100kpa", "--iat", "25", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "6000", "--ve", "90", "--map", "V", "--iat", "25", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "6000", "--ve", "90", "--map", "100kpa", "--iat", "V", "--strokes", "4"],
    ["airflow", "--displacement", "2", "--cylinders", "4", "--rpm", "6000", "--ve", "90", "--map", "100kpa", "--iat", "25", "--strokes", "4", "--lambda", "V", "--fuel", "gasoline"],
    ["injector", "size", "--power", "V", "--bsfc", "0.55lb/hp/h", "--injectors", "4", "--fuel", "gasoline"],
    ["injector", "size", "--power", "400hp", "--bsfc", "V", "--injectors", "4", "--fuel", "gasoline"],
    ["injector", "size", "--air-gs", "V", "--lambda", "0.8", "--injectors", "4", "--fuel", "gasoline"],
    ["injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "V", "--fuel", "gasoline"],
    ["injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4", "--max-duty", "V", "--fuel", "gasoline"],
    ["injector", "size", "--power", "400hp", "--bsfc", "0.55lb/hp/h", "--injectors", "4", "--density", "V"],
    ["injector", "pressure", "--flow", "V", "--rated-dp", "3bar", "--actual-dp", "4bar"],
    ["injector", "pressure", "--flow", "440cc/min", "--rated-dp", "V", "--actual-dp", "4bar"],
    ["injector", "pressure", "--flow", "440cc/min", "--rated-dp", "3bar", "--actual-dp", "V"],
    ["injector", "duty", "--pw", "V", "--rpm", "6000", "--events", "1", "--strokes", "4"],
    ["injector", "duty", "--pw", "5", "--rpm", "V", "--events", "1", "--strokes", "4"],
    ["injector", "duty", "--pw", "5", "--rpm", "6000", "--events", "V", "--strokes", "4"],
    ["injector", "pw", "--fuel-mg", "V", "--flow", "440cc/min", "--deadtime", "1", "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline"],
    ["injector", "pw", "--air-mg", "V", "--lambda", "1", "--flow", "440cc/min", "--deadtime", "1", "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline"],
    ["injector", "pw", "--fuel-mg", "10", "--flow", "V", "--deadtime", "1", "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline"],
    ["injector", "pw", "--fuel-mg", "10", "--flow", "440cc/min", "--deadtime", "V", "--rpm", "6000", "--events", "1", "--strokes", "4", "--fuel", "gasoline"],
    ["boost", "--boost", "V", "--baro", "100", "--ambient", "25", "--comp-eff", "70"],
    ["boost", "--map", "V", "--baro", "100", "--ambient", "25", "--comp-eff", "70"],
    ["boost", "--boost", "1bar", "--baro", "V", "--ambient", "25", "--comp-eff", "70"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "V", "--comp-eff", "70"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--inlet-loss", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--ic-loss", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--ic-eff", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--ic-eff", "60", "--ic-coolant", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--gamma", "V"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--mass-flow", "V", "--ref-temp-k", "300", "--ref-press-kpa", "100"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--mass-flow", "40g/s", "--ref-temp-k", "V", "--ref-press-kpa", "100"],
    ["boost", "--boost", "1bar", "--baro", "100", "--ambient", "25", "--comp-eff", "70", "--mass-flow", "40g/s", "--ref-temp-k", "300", "--ref-press-kpa", "V"],
    ["ve", "--old-ve", "V", "--measured-lambda", "0.9", "--target-lambda", "0.9"],
    ["ve", "--old-ve", "80", "--measured-lambda", "V", "--target-lambda", "0.9"],
    ["ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "V"],
    ["ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "0.9", "--trim", "V"],
    ["ve", "--old-ve", "80", "--measured-lambda", "0.9", "--target-lambda", "0.9", "--max-change", "V"],
    ["piston", "speed", "--stroke", "V", "--rpm", "6000"], ["piston", "speed", "--stroke", "86", "--rpm", "V"],
    ["piston", "knock", "--bore", "V"], ["piston", "knock", "--bore", "86", "--gas-temp-k", "V"],
    ["piston", "knock", "--bore", "86", "--gamma", "V"], ["piston", "knock", "--bore", "86", "--gas-r", "V"],
    ["piston", "deg2ms", "--rpm", "V", "--deg", "100", "--strokes", "4"], ["piston", "deg2ms", "--rpm", "6000", "--deg", "V", "--strokes", "4"],
    ["piston", "ms2deg", "--rpm", "V", "--ms", "2", "--strokes", "4"], ["piston", "ms2deg", "--rpm", "6000", "--ms", "V", "--strokes", "4"],
    ["fuelswitch", "--from", "e0", "--to", "e85", "--pw", "V", "--deadtime", "1"],
    ["fuelswitch", "--from", "e0", "--to", "e85", "--pw", "5", "--deadtime", "V"],
    ["fuelswitch", "--from", "V", "--to", "e85"], ["fuelswitch", "--from", "e0", "--to", "V"],
]


class FuzzTests(unittest.TestCase):
    """Wrong, huge or non-finite values exit 2 without a traceback; edge values never crash."""

    def test_bad_values(self):
        checked = 0
        for template in FUZZ:
            for bad in HARD + EDGE:
                args = [bad if x == "V" else x for x in template]
                try:
                    code, out, err = run(*args)
                except Exception as exc:  # a traceback
                    self.fail(f"{args}: raised {exc!r}")
                checked += 1
                if bad in HARD:
                    self.assertEqual(code, 2, f"{args} gave {code}")
                else:
                    self.assertIn(code, (0, 2), args)
                if code == 2:
                    self.assertNotIn("Traceback", err)
        self.assertGreater(checked, 900)


if __name__ == "__main__":
    unittest.main()
