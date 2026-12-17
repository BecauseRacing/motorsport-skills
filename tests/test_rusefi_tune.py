"""Tests for the rusEFI tune scripts (rusefi_msq.py, rusefi_tune.py) on small synthetic files."""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/rusefi/scripts"
sys.path.insert(0, str(SCRIPTS))

import rusefi_msq as msq  # noqa: E402
import rusefi_tune as tune_cli  # noqa: E402

SIG = "rusEFI master.2026.12.16.uaefi.12345"

MSQ = f"""<?xml version="1.0" encoding="ISO-8859-1"?>
<msq xmlns="http://www.msefi.com/:msq">
    <versionInfo fileFormat="5.0" firmwareInfo="rusEFI+v20261216" nPages="1" signature="{SIG}"/>
    <page number="0" size="100">
        <constant digits="0" name="cylindersCount" units="">4</constant>
        <constant name="firingOrder">"1-3-4-2"</constant>
        <constant digits="2" name="injector_flow" units="">440.0</constant>
        <constant digits="1" name="displacement" units="L">1.6</constant>
        <constant digits="0" name="rpmHardLimit" units="rpm">7000</constant>
        <constant name="cutFuelOnHardLimit">"yes"</constant>
        <constant name="cutSparkOnHardLimit">"no"</constant>
        <constant name="mainRelayPin">"B9 Main Relay"</constant>
        <constant name="fanPin">"NONE"</constant>
        <constant name="useMetricOnInterface">"Metric"</constant>
        <constant name="useLambdaOnInterface">"AFR"</constant>
        <constant digits="2" name="tpsMin" units="V">0.50</constant>
        <constant digits="0" name="boostCutPressure" units="kPa">250</constant>
        <constant cols="3" digits="{{useLambdaOnInterface ? 2 : 1}}" name="lambdaTable" rows="2" units="{{useLambdaOnInterface ? &quot;lambda&quot; : &quot;afr&quot;}}">
         14.7 14.7 14.7
         12.5 12.5 12.5
</constant>
        <constant cols="1" digits="0" name="veRpmBins" rows="3" units="RPM">
         800
         3000
         6500
      </constant>
        <constant cols="1" digits="0" name="veLoadBins" rows="2" units="kPa">
         30.0
         100.0
</constant>
        <constant cols="3" digits="1" name="veTable" rows="2" units="%">
         40.0 50.0 55.0
         80.0 90.0 95.0
      </constant>
        <constant cols="1" digits="1" name="cltIdleRpm" rows="2" units="RPM">
         1200.0
         900.0
</constant>
    </page>
</msq>
"""

INI = f"""
[TunerStudio]
	signature = "{SIG}"
[Constants]
#define output_pin_e_list="NONE","INVALID","B9 Main Relay","B8 Fan"
page = 1
cylindersCount = scalar, U32, 0, "", 1, 0, 1, 12, 0
firingOrder = bits, U08, 4, [0:1], "One Cylinder", "1-3-4-2", "1-2", "INVALID"
injector_flow = scalar, F32, 8, "", 1, 0, 0, 99999, 2
displacement = scalar, F32, 12, "L", 1, 0, 0, 65, 3
rpmHardLimit = scalar, U16, 16, "rpm", 1, 0, 0, 20000, 0
cutFuelOnHardLimit = bits, U08, 18, [0:0], "no", "yes"
cutSparkOnHardLimit = bits, U08, 18, [1:1], "no", "yes"
useMetricOnInterface = bits, U08, 18, [2:2], "Imperial", "Metric"
useLambdaOnInterface = bits, U08, 18, [3:3], "AFR", "Lambda"
tpsMin = scalar, S16, 70, "V", 0.005, 0, 0, 5, 2
boostCutPressure = scalar, F32, 72, "kPa", 1, 0, 0, 800, 0
lambdaTable = array, U08, 80, [3x2], {{useLambdaOnInterface ? "lambda" : "afr"}}, {{ useLambdaOnInterface ? 1/147 : 1/10 }}, 0, {{useLambdaOnInterface ? 0.6 : 0}}, {{useLambdaOnInterface ? 1.5 : 25}}, 1
mainRelayPin = bits, U16, 20, [0:8], $output_pin_e_list
fanPin = bits, U16, 22, [0:8], $output_pin_e_list
#if LAMBDA
mixtureThing = scalar, U08, 24, "lambda", 1, 0, 0, 2, 2
#else
mixtureThing = scalar, U08, 24, "AFR", 1, 0, 0, 25, 1
#endif
veRpmBins = array, U16, 30, [3], "RPM", 1, 0, 0, 18000, 0
veLoadBins = array, U16, 36, [2], {{bitStringValue(pressureUnitsLabels, useMetricOnInterface)}}, {{useMetricOnInterface ? 1 : 0.145}}, 0, 0, {{useMetricOnInterface ? 600 : 87}}, 0
veTable = array, U16, 40, [3x2], "%", 0.1, 0, 0, 999, 1
cltIdleRpm = array, U08, 60, [2], "RPM", 20.0, 0, 0, 5000, 0
[PcVariables]
	pressureUnitsLabels = bits, U08, [0:0], "psi", "kPa"
[SettingContextHelp]
	injector_flow = "Flow of one injector\\nat reference pressure"
[Menu]
	menu = "&Fuel"
		subMenu = injDialog, "Injectors"
		subMenu = veTableTbl, "VE"
[TableEditor]
	table = veTableTbl, veTableMap, "VE Table", 1
		xBins = veRpmBins, RPMValue
		yBins = veLoadBins, MAPValue
		zBins = veTable
[UserDefined]
	dialog = injPanel, "Injector Settings"
		field = "Injector flow", injector_flow, {{cylindersCount > 0}}
	dialog = injDialog, "", yAxis
		panel = injPanel
[Datalog]
	entry = currentVe, "Fuel: VE", float, "%.1f"
"""


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.msq = self.write("tune.msq", MSQ, "latin-1")
        self.ini = self.write("rusefi.ini", INI)

    def write(self, name, text, enc="utf-8"):
        p = self.dir / name
        p.write_bytes(text.encode(enc))
        return p

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = tune_cli.main([str(a) for a in args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()


class ParserTests(Base):
    def test_msq_values_and_shapes(self):
        t = msq.load_msq(self.msq)
        self.assertEqual(t.signature, SIG)
        self.assertEqual(t.get("firingOrder"), "1-3-4-2")
        self.assertEqual(t.get("injector_flow"), 440.0)
        ve = t.constants["veTable"]
        self.assertEqual((ve.rows, ve.cols), (2, 3))
        self.assertEqual(ve.value[0], [40.0, 50.0, 55.0])  # row 0 = first (lowest) load bin
        self.assertEqual(t.constants["veRpmBins"].value, [[800.0], [3000.0], [6500.0]])

    def test_bad_msq(self):
        p = self.write("bad.msq", "<notmsq/>")
        with self.assertRaises(msq.FileError):
            msq.load_msq(p)
        p = self.write("bad2.msq", "<msq><constant")
        with self.assertRaises(msq.FileError):
            msq.load_msq(p)

    def test_signature_parts(self):
        sp = msq.signature_parts("rusEFI master.2024.02.02.alphax-4chan.1293678056")
        self.assertEqual((sp["branch"], sp["date"], sp["board"], sp["hash"]),
                         ("master", "2024-02-02", "alphax-4chan", "1293678056"))

    def test_ini(self):
        ini = msq.load_ini(self.ini)
        self.assertEqual(ini.signature, SIG)
        fo = ini.constants["firingOrder"]
        self.assertEqual(fo.option_labels(), ["One Cylinder", "1-3-4-2", "1-2"])
        self.assertEqual(ini.constants["mainRelayPin"].options_ref, "output_pin_e_list")
        self.assertEqual(ini.constants["mainRelayPin"].option_index("B9 Main Relay"), 2)
        self.assertEqual(ini.constants["veTable"].shape, (2, 3))  # [3x2] -> 2 rows of 3 cols
        self.assertEqual(ini.constants["mixtureThing"].units, "AFR")  # #else branch
        flow = ini.constants["injector_flow"]
        self.assertEqual(flow.label, "Injector flow")
        self.assertEqual(flow.dialog_title, "Injector Settings")
        self.assertEqual(flow.menu_paths, ["Fuel > Injectors"])
        self.assertIn("\n", flow.help)
        self.assertEqual(ini.axes_for("veTable"), ("veRpmBins", "veLoadBins"))
        self.assertEqual(ini.constants["veTable"].menu_paths, ["Fuel > VE"])
        self.assertEqual(ini.datalog["currentVe"].label, "Fuel: VE")

    def test_ini_if_symbol(self):
        ini = msq.parse_ini_text(INI, settings={"LAMBDA": True})
        self.assertEqual(ini.constants["mixtureThing"].units, "lambda")

    def test_expressions(self):
        ini = msq.load_ini(self.ini)
        t = msq.load_msq(self.msq)
        r = msq.Resolver(ini, t)
        self.assertEqual(r.number("{useMetricOnInterface ? 600 : 87}"), 600)
        self.assertEqual(r.text(ini.constants["veLoadBins"].units), "kPa")
        self.assertEqual(msq.eval_expr("1 + 2 * 3 == 7 && !0", lambda n: 0), 1.0)
        self.assertEqual(msq.eval_expr("cylindersCount >= 4 ? 10 : 20", lambda n: 4.0), 10)

    def test_maintained_value_beats_stale_stored_copy(self):
        # rusEFI's load-axis unit index is recomputed by TunerStudio; a saved pcVariable can be stale.
        ini = msq.parse_ini_text(INI + "\n[PcVariables]\n\tloadIdx = scalar, U08, \"\", 1, 0, 0, 3, 0, noMsqSave\n"
                                 "[ConstantsExtensions]\n\tdefaultValue = loadIdx, 1\n"
                                 "\tmaintainConstantValue = loadIdx, { useMetricOnInterface }\n")
        self.assertIn("loadIdx", ini.maintained)
        imp = msq.parse_msq(b'<msq><constant name="useMetricOnInterface">"Imperial"</constant>'
                            b'<pcVariable name="loadIdx">1.0</pcVariable></msq>')
        self.assertEqual(msq.Resolver(ini, imp).value("loadIdx"), 0.0)
        self.assertEqual(msq.Resolver(ini, None).value("loadIdx"), 1.0)  # no tune: the default

    def test_builtin_axes(self):
        names = {"veTable", "veRpmBins", "veLoadBins", "cltFuelCorr", "cltFuelCorrBins",
                 "boostTableOpenLoop", "boostRpmBins", "boostOpenLoopLoadBins"}
        self.assertEqual(msq.builtin_axes("veTable", names), ("veRpmBins", "veLoadBins"))
        self.assertEqual(msq.builtin_axes("cltFuelCorr", names), ("cltFuelCorrBins", ""))
        self.assertEqual(msq.builtin_axes("boostTableOpenLoop", names), ("boostRpmBins", "boostOpenLoopLoadBins"))


class CliTests(Base):
    def test_info(self):
        code, out, _ = self.run_cli("info", self.msq)
        self.assertEqual(code, 0)
        self.assertIn("board uaefi", out)
        self.assertIn("https://rusefi.com/online/ini/rusefi/master/2026/12/16/uaefi/12345.ini", out)

    def test_show_table_lowest_load_at_bottom(self):
        code, out, _ = self.run_cli("show", self.msq, "veTable")
        self.assertEqual(code, 0)
        lines = [ln for ln in out.splitlines() if re.match(r"\s*r\d", ln)]
        self.assertTrue(lines[0].strip().startswith("r1"))  # highest load printed first
        self.assertIn("40.0", lines[-1])

    def test_show_glob(self):
        code, out, _ = self.run_cli("show", self.msq, "cut*")
        self.assertIn("cutFuelOnHardLimit", out)
        self.assertIn("cutSparkOnHardLimit", out)
        code, _, err = self.run_cli("show", self.msq, "nothingLikeThis")
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_explain(self):
        code, out, _ = self.run_cli("explain", "injector_flow", "--ini", self.ini)
        self.assertEqual(code, 0)
        self.assertIn("Fuel > Injectors", out)
        self.assertIn("Injector Settings", out)
        code, out, _ = self.run_cli("explain", "reference pressure", "--ini", self.ini)
        self.assertIn("injector_flow", out)
        code, out, _ = self.run_cli("explain", "Fuel: VE", "--ini", self.ini)
        self.assertIn("currentVe", out)

    def test_firing_order_label_with_engine_name(self):
        for label, cyl in (("1-8-6-2-7-3-4-5 F136", 8), ("1-8-7-6-5-4-3-10-9-2 XR10", 10),
                           ("1-10-9-4-3-6-5-8-7_2", 10)):
            text = MSQ.replace('"1-3-4-2"', '"%s"' % label).replace(
                'name="cylindersCount" units="">4<', 'name="cylindersCount" units="">%d<' % cyl)
            t = msq.parse_msq(text.encode("latin-1"))
            self.assertNotIn("firing-order", {f.id for f in tune_cli.run_checks(t, None)}, label)

    def test_fractional_zero_digit_field_is_not_integer_only(self):
        # imperial tunes show kPa fields in psi with 0 digits; stored values are fractional
        t = msq.parse_msq(MSQ.replace('digits="0" name="rpmHardLimit" units="rpm">7000',
                                      'digits="0" name="rpmHardLimit" units="rpm">43.5113').encode("latin-1"))
        self.assertFalse(tune_cli._integer_only("rpmHardLimit", None, t))
        self.assertTrue(tune_cli._integer_only("cylindersCount", None, t))

    def test_imperial_metric_dependent_units_are_not_integer_only(self):
        # newer tunes store the units as the .ini expression, so "psi" never appears in them
        expr = "{bitStringValue(pressureUnitsLabels, useMetricOnInterface)}"
        text = MSQ.replace('units="kPa">250', f'units="{expr}">32')
        metric = msq.parse_msq(text.encode("latin-1"))
        imperial = msq.parse_msq(text.replace('"Metric"', '"Imperial"').encode("latin-1"))
        self.assertTrue(tune_cli._integer_only("boostCutPressure", None, metric))
        self.assertFalse(tune_cli._integer_only("boostCutPressure", None, imperial))

    def test_all_digit_text_setting_stays_text(self):
        text = MSQ.replace("    </page>", '        <constant name="engineMake">350</constant>\n    </page>')
        t = msq.parse_msq(text.encode("latin-1"))
        self.assertEqual(t.constants["engineMake"].value, "350")
        self.assertEqual(t.constants["cylindersCount"].value, 4)
        src = self.write("text.msq", text, "latin-1")
        ch = self.write("text.json", json.dumps({"changes": [{"name": "engineMake", "value": "LS1"}]}))
        out = self.dir / "text_out.msq"
        code, _, err = self.run_cli("apply", src, ch, "-o", out)
        self.assertEqual(code, 0, err)
        self.assertIn('name="engineMake">LS1<', out.read_text("latin-1"))  # bare, as TunerStudio writes it

    def test_check_clean_and_findings(self):
        code, out, _ = self.run_cli("check", self.msq, "--ini", self.ini, "--json")
        ids = {f["id"] for f in json.loads(out)["findings"]}
        self.assertNotIn("firing-order", ids)
        bad = MSQ.replace('"1-3-4-2"', '"1-2"').replace("         3000", "         800") \
                 .replace('name="fanPin">"NONE"', 'name="fanPin">"B9 Main Relay"') \
                 .replace('name="cutFuelOnHardLimit">"yes"', 'name="cutFuelOnHardLimit">"no"')
        p = self.write("bad.msq", bad, "latin-1")
        code, out, _ = self.run_cli("check", p, "--ini", self.ini, "--json")
        self.assertEqual(code, 1)
        found = {f["id"]: f for f in json.loads(out)["findings"]}
        self.assertIn("firing-order", found)
        self.assertIn("axis-order", found)
        self.assertEqual(found["axis-order"]["severity"], "error")
        self.assertIn("pin-conflict", found)
        self.assertIn("rev-limit-off", found)
        self.assertTrue(all(f["cite"] for f in found.values()))

    def test_check_rev_limit_above_bins(self):
        p = self.write("t.msq", MSQ.replace(">7000<", ">7500<"), "latin-1")
        code, out, _ = self.run_cli("check", p, "--json")
        ids = [f["id"] for f in json.loads(out)["findings"]]
        self.assertIn("rev-limit-bins", ids)

    def test_diff(self):
        p = self.write("b.msq", MSQ.replace("440.0", "550.0").replace("90.0 95.0", "91.0 95.0"), "latin-1")
        code, out, _ = self.run_cli("diff", self.msq, p)
        self.assertEqual(code, 0)
        self.assertIn("injector_flow", out)
        self.assertIn("440 -> 550", out)
        self.assertIn("r1 c1 veLoadBins=100 veRpmBins=3000", out)

    def changes(self, obj, name="ch.json"):
        return self.write(name, json.dumps(obj))

    def test_apply_keeps_rest_identical(self):
        ch = self.changes({"title": "t", "changes": [
            {"name": "injector_flow", "value": 550, "reason": "r"},
            {"name": "firingOrder", "value": "1-2", "reason": "r"},
            {"name": "veTable", "cells": [{"row": 0, "col": 2, "value": 57.04}], "reason": "r"}]})
        out = self.dir / "new.msq"
        code, text, err = self.run_cli("apply", self.msq, ch, "-o", out, "--ini", self.ini)
        self.assertEqual(code, 0, err)
        self.assertIn("stored as 57", text)  # quantised to the 0.1 step
        old_b, new_b = self.msq.read_bytes(), out.read_bytes()
        old_l, new_l = old_b.split(b"\n"), new_b.split(b"\n")
        self.assertEqual(len(old_l), len(new_l))
        changed = [i for i, (a, b) in enumerate(zip(old_l, new_l)) if a != b]
        self.assertEqual(len(changed), 3)
        self.assertIn(b"40.0 50.0 57.0", new_l[changed[2]])
        t = msq.load_msq(out)
        self.assertEqual(t.get("injector_flow"), 550.0)
        self.assertEqual(t.get("firingOrder"), "1-2")

    def test_apply_fills_self_closing_text_setting(self):
        p = self.write("e.msq", MSQ.replace('<constant name="fanPin">"NONE"</constant>',
                                            '<constant name="vehicleName"/>'), "latin-1")
        ch = self.changes({"changes": [{"name": "vehicleName", "value": "Škoda <1>"}]})
        out = self.dir / "e2.msq"
        code, _, err = self.run_cli("apply", p, ch, "-o", out)
        self.assertEqual(code, 0, err)
        new_b = out.read_bytes()
        self.assertIn(b'<constant name="vehicleName">"&#352;koda &lt;1&gt;"</constant>', new_b)
        self.assertEqual(msq.load_msq(out).get("vehicleName"), "Škoda <1>")

    def test_apply_text_setting_that_needs_quotes(self):
        p = self.write("s.msq", MSQ.replace('<constant name="fanPin">"NONE"</constant>',
                                            '<constant name="luaScript">x=0</constant>'), "latin-1")
        for i, value in enumerate(["x=1\n", "  x=1", '"x" .. y']):
            ch = self.changes({"changes": [{"name": "luaScript", "value": value}]}, f"s{i}.json")
            out = self.dir / f"s{i}.msq"
            code, _, err = self.run_cli("apply", p, ch, "-o", out)
            self.assertEqual(code, 0, err)
            self.assertEqual(msq.load_msq(out).get("luaScript"), value)

    def test_apply_whole_curve(self):
        ch = self.changes({"changes": [{"name": "veRpmBins", "table": [700, 3500, 7000]}]})
        out = self.dir / "n2.msq"
        code, _, err = self.run_cli("apply", self.msq, ch, "-o", out)
        self.assertEqual(code, 0, err)
        self.assertEqual(msq.load_msq(out).constants["veRpmBins"].flat(), [700.0, 3500.0, 7000.0])

    def test_apply_rejects(self):
        cases = [
            {"name": "noSuchThing", "value": 1},
            {"name": "firingOrder", "value": "1-9-9"},
            {"name": "injector_flow", "value": -5},
            {"name": "injector_flow", "value": "fast"},
            {"name": "veTable", "value": 3},
            {"name": "veTable", "cells": [{"row": 5, "col": 0, "value": 1}]},
            {"name": "veRpmBins", "table": [1, 2]},
            {"name": "veRpmBins", "table": [900, 800, 7000]},
        ]
        for i, c in enumerate(cases):
            ch = self.changes({"changes": [c]}, f"c{i}.json")
            out = self.dir / f"r{i}.msq"
            code, _, err = self.run_cli("apply", self.msq, ch, "-o", out, "--ini", self.ini)
            self.assertEqual(code, 2, (c, err))
            self.assertFalse(out.exists())
            self.assertNotIn("Traceback", err)

    def test_apply_refuses_overwrite(self):
        ch = self.changes({"changes": [{"name": "injector_flow", "value": 500}]})
        code, _, err = self.run_cli("apply", self.msq, ch, "-o", self.msq)
        self.assertEqual(code, 2)
        before = self.msq.read_bytes()
        self.assertEqual(before, MSQ.encode("latin-1"))


def big_tune(rows=6, cols=6, sig=SIG, ve=None, bins=None, pins=0):
    ve = ve or [[40.0 + r * 10 + c for c in range(cols)] for r in range(rows)]
    bins = bins or [1000.0 * (i + 1) for i in range(cols)]
    body = "\n".join("         " + " ".join(f"{v:.1f}" for v in row) for row in ve)
    extra = "".join(f'        <constant name="aux{i}Pin">"PA1"</constant>\n' for i in range(pins))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<msq xmlns="http://www.msefi.com/:msq">
    <versionInfo signature="{sig}"/>
    <page number="0">
        <constant cols="1" digits="0" name="veRpmBins" rows="{cols}" units="RPM">
""" + "\n".join(f"         {b:.0f}" for b in bins) + f"""
</constant>
        <constant cols="1" digits="0" name="veLoadBins" rows="{rows}" units="kPa">
""" + "\n".join(f"         {20 * (i + 1)}" for i in range(rows)) + f"""
</constant>
        <constant cols="{cols}" digits="1" name="veTable" rows="{rows}" units="%">
{body}
</constant>
{extra}    </page>
</msq>
"""


class SummaryTests(Base):
    def test_big_table_change_is_summarised(self):
        a = self.write("a.msq", big_tune())
        b = self.write("b.msq", big_tune(ve=[[50.0 + r * 10 + c for c in range(6)] for r in range(6)]))
        code, out, _ = self.run_cli("diff", a, b)
        self.assertEqual(code, 0)
        self.assertIn("36 of 36 cells changed", out)
        self.assertIn("change min 10 max 10", out)
        self.assertNotIn("r0 c0 veLoadBins=20 veRpmBins=1000 ", out.split("largest:")[0])
        self.assertLess(len(out.splitlines()), 20)
        code, out, _ = self.run_cli("diff", a, b, "--cells")
        self.assertEqual(sum(1 for ln in out.splitlines() if "->" in ln), 36)

    def test_uniform_and_axis_collapse(self):
        a = self.write("a.msq", big_tune(rows=6, cols=30, bins=[100.0 * (i + 1) for i in range(30)]))
        b = self.write("b.msq", big_tune(rows=6, cols=30, ve=[[75.0] * 30 for _ in range(6)],
                                         bins=[200.0 * (i + 1) for i in range(30)]))
        code, out, _ = self.run_cli("diff", a, b)
        self.assertIn("now uniform 75.0", out)
        self.assertIn("    old: 100 200", out)
        self.assertIn("    new: 200 400", out)

    def test_ini_mismatch_first_and_collapse(self):
        p = self.write("t.msq", big_tune(sig="rusEFI master.2026.12.16.otherboard.999", pins=8))
        code, out, _ = self.run_cli("check", p, "--json")
        found = json.loads(out)["findings"]
        conflicts = [f for f in found if f["id"] == "pin-conflict"]
        self.assertEqual(len(conflicts), 1)  # one pin shared by 8 settings is one finding
        code, out, _ = self.run_cli("check", p, "--ini", self.ini, "--json")
        found = json.loads(out)["findings"]
        self.assertEqual(found[0]["id"], "ini-mismatch")

    def test_collapse_folds_floods(self):
        F = [tune_cli.Finding("warn", "x", f"t{i}", "e", "w", "c") for i in range(9)]
        F.append(tune_cli.Finding("error", "x", "bad", "e", "w", "c"))
        out = tune_cli.collapse(F)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].sev, "error")
        self.assertIn("10 findings", out[0].title)
        few = tune_cli.collapse(F[:3])
        self.assertEqual(len(few), 3)


class ReviewFixTests(Base):
    def apply(self, changes, name="x"):
        ch = self.write(f"{name}.json", json.dumps({"changes": changes}))
        out = self.dir / f"{name}.msq"
        code, text, err = self.run_cli("apply", self.msq, ch, "-o", out, "--ini", self.ini)
        return code, text, err, out

    def test_flags_helpers(self):
        t = msq.load_msq(self.msq)
        self.assertTrue(msq.is_afr(t))
        self.assertFalse(msq.is_imperial(t))
        t2 = msq.parse_msq(MSQ.replace('"Metric"', '"Imperial"').replace('"AFR"', '"Lambda"').encode("latin-1"))
        self.assertFalse(msq.is_afr(t2))
        self.assertTrue(msq.is_imperial(t2))
        self.assertEqual(msq.KPA_TO_PSI, 0.145038)
        self.assertEqual(msq.LAMBDA_TABLE_STOICH, 14.7)

    def test_write_changes(self):
        out = self.dir / "c.json"
        msq.write_changes(out, "t", [{"name": "x", "value": 1}])
        self.assertEqual(json.loads(out.read_text())["changes"][0]["name"], "x")
        with self.assertRaises(msq.FileError):
            msq.write_changes(out, "t", [])
        msq.write_changes(out, "t2", [], force=True)
        self.assertEqual(json.loads(out.read_text())["title"], "t2")
        with self.assertRaises(msq.FileError):
            msq.write_changes(self.msq, "t", [], force=True, inputs=[self.msq])
        with self.assertRaises(msq.FileError):
            msq.write_changes(self.dir / "no" / "dir.json", "t", [])

    def test_lambda_into_afr_table_rejected(self):
        code, _, err, out = self.apply([{"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 0.85}]}], "l1")
        self.assertEqual(code, 2)
        self.assertIn("looks like lambda", err)
        code, _, err, _ = self.apply([{"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 12.6}]}], "l2")
        self.assertEqual(code, 0, err)

    def test_check_flags_lambda_values_in_afr_tune(self):
        bad = MSQ.replace("14.7 14.7 14.7", "1.0 1.0 1.0").replace("12.5 12.5 12.5", "1.0 1.0 1.0")
        p = self.write("lam.msq", bad, "latin-1")
        code, out, _ = self.run_cli("check", p, "--json")
        ids = {f["id"]: f["severity"] for f in json.loads(out)["findings"]}
        self.assertEqual(ids.get("mixture-units"), "error")
        code, out, _ = self.run_cli("check", self.msq, "--json")
        self.assertNotIn("mixture-units", out)

    def test_unit_flags_rejected(self):
        for flag, v in (("useLambdaOnInterface", "Lambda"), ("useMetricOnInterface", "Imperial")):
            code, _, err, _ = self.apply([{"name": flag, "value": v}], flag)
            self.assertEqual(code, 2)
            self.assertIn("TunerStudio", err)

    def test_written_value_matches_note(self):
        code, text, err, out = self.apply([{"name": "tpsMin", "value": 0.4371},
                                           {"name": "boostCutPressure", "value": 20.3}], "prec")
        self.assertEqual(code, 0, err)
        self.assertIn("0.4371 stored as 0.435", text)
        t = msq.load_msq(out)
        self.assertAlmostEqual(t.get("tpsMin"), 0.435, places=6)
        self.assertAlmostEqual(t.get("boostCutPressure"), 20.3, places=6)

    def test_lambda_mode_quantisation_written_exactly(self):
        lam = MSQ.replace('"AFR"', '"Lambda"').replace("14.7 14.7 14.7", "1.0 1.0 1.0") \
                 .replace("12.5 12.5 12.5", "0.85 0.85 0.85")
        src = self.write("lm.msq", lam, "latin-1")
        ch = self.write("lm.json", json.dumps({"changes": [
            {"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 0.86}]}]}))
        out = self.dir / "lm_out.msq"
        code, text, err = self.run_cli("apply", src, ch, "-o", out, "--ini", self.ini)
        self.assertEqual(code, 0, err)
        self.assertIn("stored as 0.857143", text)
        self.assertAlmostEqual(msq.load_msq(out).constants["lambdaTable"].value[0][0], 126 / 147, places=5)

    def test_bool_row_and_fractional_integer_rejected(self):
        code, _, err, _ = self.apply([{"name": "veTable", "cells": [{"row": True, "col": 0, "value": 50}]}], "b1")
        self.assertEqual(code, 2)
        code, _, err, _ = self.apply([{"name": "cylindersCount", "value": 4.6}], "b2")
        self.assertEqual(code, 2)
        self.assertIn("whole number", err)
        ch = self.write("b3.json", json.dumps({"changes": [{"name": "cylindersCount", "value": 4.6}]}))
        code, _, err = self.run_cli("apply", self.msq, ch, "-o", self.dir / "b3.msq")  # no .ini: digits=0
        self.assertEqual(code, 2)

    def test_same_setting_changed_twice_keeps_last(self):
        code, _, err, out = self.apply([
            {"name": "injector_flow", "value": 440.5}, {"name": "injector_flow", "value": 450},
            {"name": "veTable", "cells": [{"row": 0, "col": 0, "value": 41}]},
            {"name": "veTable", "cells": [{"row": 0, "col": 0, "value": 42}]},
            {"name": "veRpmBins", "table": [800, 3000, 6500]},
            {"name": "veRpmBins", "cells": [{"row": 1, "col": 0, "value": 3200}]}], "twice")
        self.assertEqual(code, 0, err)
        t = msq.load_msq(out)
        self.assertEqual(t.get("injector_flow"), 450.0)
        self.assertEqual(t.get("veTable")[0][0], 42.0)
        self.assertEqual(t.get("veRpmBins")[1][0], 3200.0)


# Imperial load axis: psi only while the VE load is MAP, as in the real .ini.
LOAD_INI = INI.replace(
    "veLoadBins = array, U16, 36, [2], {bitStringValue(pressureUnitsLabels, useMetricOnInterface)}, "
    "{useMetricOnInterface ? 1 : 0.145}, 0, 0, {useMetricOnInterface ? 600 : 87}, 0",
    'fuelAlgorithm = bits, U08, 19, [0:1], "Speed Density", "Alpha-N", "INVALID", "INVALID"\n'
    'veOverrideMode = bits, U08, 19, [2:3], "None", "MAP", "TPS", "INVALID"\n'
    "veLoadBins = array, U16, 36, [2], \"load\", "
    "{!(veOverrideMode == 1 || (veOverrideMode == 0 && fuelAlgorithm == 0)) || useMetricOnInterface ? 1 : 0.145}, "
    "0, 0, {!(veOverrideMode == 1 || (veOverrideMode == 0 && fuelAlgorithm == 0)) || useMetricOnInterface ? 650 : 87}, 0")


def load_mode_msq(alg: str, units: str, bins: str) -> str:
    return (MSQ.replace('"Metric"', '"Imperial"')
            .replace('<constant name="firingOrder">',
                     f'<constant name="fuelAlgorithm">"{alg}"</constant>\n'
                     '        <constant name="veOverrideMode">"None"</constant>\n'
                     '        <constant name="firingOrder">')
            .replace('name="veLoadBins" rows="2" units="kPa">\n         30.0\n         100.0',
                     f'name="veLoadBins" rows="2" units="{units}">\n{bins}'))


class LoadModeChangeTests(Base):
    """A changes file that switches the load mode is checked in the new mode's units."""

    def run_apply(self, tune_text, changes, use_ini=True):
        src = self.write("lm.msq", tune_text, "latin-1")
        ini = self.write("lm.ini", LOAD_INI)
        ch = self.write("lm.json", json.dumps({"changes": changes}))
        out = self.dir / "lm_out.msq"
        if out.exists():
            out.unlink()
        code, _, err = self.run_cli("apply", src, ch, "-o", out, *(("--ini", ini) if use_ini else ()))
        return code, err, out

    def test_ini_has_load_scale(self):
        self.assertIn("veLoadBins = array, U16, 36, [2], \"load\"", LOAD_INI)

    def test_alpha_n_to_map_takes_psi_axis(self):
        tune = load_mode_msq("Alpha-N", "%", "         0\n         100")
        changes = [{"name": "fuelAlgorithm", "value": "Speed Density"},
                   {"name": "veLoadBins", "table": [2.9008, 14.5038]}]
        for use_ini in (True, False):
            with self.subTest(use_ini=use_ini):
                code, err, out = self.run_apply(tune, changes, use_ini)
                self.assertEqual(code, 0, err)
                t = msq.load_msq(out)
                self.assertEqual(t.get("fuelAlgorithm"), "Speed Density")
                self.assertAlmostEqual(t.get("veLoadBins")[0][0], 2.9008, delta=0.08)
                # the file still says "%", but the axis is psi now
                self.assertAlmostEqual(tune_cli.to_native(t, "veLoadBins", 14.5038), 100.0, places=2)
                self.assertEqual(tune_cli.units_text("veLoadBins", t, None), "psi")

    def test_map_to_alpha_n_takes_percent_axis(self):
        tune = load_mode_msq("Speed Density", "psi", "         4.35\n         14.5")
        code, err, out = self.run_apply(tune, [{"name": "fuelAlgorithm", "value": "Alpha-N"},
                                               {"name": "veLoadBins", "table": [13, 100]}])
        self.assertEqual(code, 0, err)
        self.assertEqual(msq.load_msq(out).get("veLoadBins"), [[13.0], [100.0]])


def safety_tune(**kw):
    """A tune with selectable planted flaws for the safety checks."""
    o = dict(boosted=True, default_spark=False, top_load=200, cut=180, lambda_dev=0.1, clt_lim=7000,
             launch_cut="yes", ve_bad=False, oil_vals=1.0)
    o.update(kw)
    loads = [20 + i * (o["top_load"] - 20) / 3 for i in range(4)]
    rpms = [1000, 2500, 4000, 6000]
    if o["default_spark"]:
        ign = [[tune_cli.default_advance(r, l) for r in rpms] for l in loads]
    else:
        ign = [[30 - (l - 20) * 0.1 for r in rpms] for l in loads]
    ve = [[80.0] * 4 for _ in range(4)]
    if o["ve_bad"]:
        ve[2][1] = 999.0

    def arr(name, vals, digits=1):
        return (f'        <constant cols="1" digits="{digits}" name="{name}" rows="{len(vals)}">\n'
                + "\n".join(f"         {v}" for v in vals) + "\n</constant>\n")

    def tbl(name, rows):
        return (f'        <constant cols="{len(rows[0])}" digits="1" name="{name}" rows="{len(rows)}">\n'
                + "\n".join("         " + " ".join(f"{v:.1f}" for v in r) for r in rows) + "\n</constant>\n")

    def c(name, v):
        return f'        <constant name="{name}">{v}</constant>\n'
    body = (c("isForcedInduction", '"yes"' if o["boosted"] else '"no"') + c("fuelAlgorithm", '"Speed Density"')
            + c("ignOverrideMode", '"None"') + c("boostCutPressure", o["cut"] if o["boosted"] else 0)
            + c("map_sensor_type", '"MPX4250"') + c("map_sensor_hwChannel", '"D9 MAP"')
            + c("lambdaProtectionEnable", '"enabled"') + c("useCltBasedRpmLimit", '"yes"')
            + c("launchControlEnabled", '"enabled"') + c("launchActivationMode", '"Launch Button"')
            + c("launchActivatePin", '"NONE"') + c("launchFuelCutEnable", f'"{o["launch_cut"]}"')
            + c("launchSparkCutEnable", f'"{o["launch_cut"]}"') + c("enableOilPressureProtect", '"yes"')
            + c("oilPressure_hwChannel", '"C15"')
            + arr("ignitionRpmBins", rpms) + arr("ignitionLoadBins", loads) + tbl("ignitionTable", ign)
            + arr("veRpmBins", rpms) + arr("veLoadBins", loads) + tbl("veTable", ve)
            + tbl("lambdaMaxDeviationTable", [[o["lambda_dev"]] * 4] * 4)
            + arr("lambdaMaxDeviationLoadBins", [60, 100, 150, 200]) + arr("lambdaMaxDeviationRpmBins", [2000, 3000, 4000, 6000])
            + arr("cltRevLimitRpmBins", [-20, 0, 40, 80]) + arr("cltRevLimitRpm", [o["clt_lim"]] * 4)
            + arr("minimumOilPressureBins", [1000, 7000]) + arr("minimumOilPressureValues", [o["oil_vals"]] * 2))
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<msq xmlns="http://www.msefi.com/:msq">\n'
            f'    <versionInfo signature="{SIG}"/>\n    <page number="0">\n{body}    </page>\n</msq>\n')


class SafetyTests(Base):
    def ids(self, text, *args):
        p = self.write("s.msq", text)
        code, out, _ = self.run_cli("check", p, "--json", *args)
        return {f["id"]: f for f in json.loads(out)["findings"]}, code

    def test_clean_boosted_tune(self):
        found, _ = self.ids(safety_tune())
        for bad in ("spark-boost", "spark-default-table", "lambda-protect-empty", "clt-rev-limit",
                    "launch-no-cut", "ve-range", "oil-protect-empty", "load-axis-short"):
            self.assertNotIn(bad, found)
        self.assertIn("launch-no-input", found)  # button mode with no pin

    def test_tps_load_axes_are_not_read_as_pressure(self):
        # 0-100 % TPS axes on a boosted Speed Density tune must not look like MAP ending at 100 kPa
        tps = "".join(f'<constant name="{p}OverrideMode">"TPS"</constant>' for p in ("ve", "ign", "afr"))
        text = safety_tune(top_load=100).replace('<constant name="ignOverrideMode">"None"</constant>', tps)
        found, _ = self.ids(text)
        self.assertNotIn("load-axis-short", found)

    def test_planted_flaws(self):
        found, code = self.ids(safety_tune(default_spark=True, top_load=100, cut=230, lambda_dev=0.0,
                                           clt_lim=0, launch_cut="no", ve_bad=True, oil_vals=0))
        self.assertEqual(code, 1)
        for want, sev in (("spark-boost", "error"), ("spark-default-table", "error"),
                          ("lambda-protect-empty", "error"), ("clt-rev-limit", "error"), ("ve-range", "error"),
                          ("launch-no-cut", "warn"), ("oil-protect-empty", "warn"), ("load-axis-short", "warn")):
            self.assertIn(want, found)
            self.assertEqual(found[want]["severity"], sev, want)
        self.assertIn("deg", found["spark-boost"]["evidence"])  # shows advance used in boost
        self.assertIn("r2c1=999.0", found["ve-range"]["evidence"])

    def test_no_reduction_in_boost(self):
        text = safety_tune()
        # flat 30 deg at every load: same advance above 100 kPa as at 100 kPa
        import re as _re
        text = _re.sub(r'(name="ignitionTable" rows="4">\n)(.*?)(\n</constant>)',
                       lambda m: m.group(1) + "\n".join(["         30.0 30.0 30.0 30.0"] * 4) + m.group(3),
                       text, flags=_re.S)
        found, _ = self.ids(text)
        self.assertIn("no timing taken out", found["spark-boost"]["title"])

    def test_damaging_first_and_read_first(self):
        p = self.write("s.msq", safety_tune(ve_bad=True, launch_cut="no"))
        code, out, _ = self.run_cli("check", p)
        lines = out.splitlines()
        self.assertTrue(any(ln.startswith("READ FIRST:") for ln in lines[:3]))
        first = [ln for ln in lines if ln.startswith("[")][0]
        self.assertTrue("ve-range" in first or "launch-no-cut" in first)

    def test_firmware_defaults_are_not_boost_evidence(self):
        text = safety_tune(boosted=False, default_spark=True, top_load=120).replace(
            '<constant name="boostCutPressure">0<', '<constant name="boostCutPressure">300<')
        found, _ = self.ids(text)
        self.assertNotIn("spark-boost", found)
        self.assertEqual(found["spark-default-table"]["severity"], "warn")

    def test_default_advance_formula(self):
        self.assertEqual(tune_cli.default_advance(4000, 120), 35.0)  # load clamped to 100 kPa
        self.assertEqual(tune_cli.default_advance(4000, 20), 43.0)
        self.assertEqual(tune_cli.default_advance(500, 100), 10.0)


class FileKindTests(Base):
    def test_info_on_ini(self):
        code, out, _ = self.run_cli("info", self.ini)
        self.assertEqual(code, 0)
        self.assertIn("board uaefi", out)
        self.assertIn("build date 2026-12-16", out)

    def test_wrong_kinds_named(self):
        log = self.write("log.csv", "Time,RPM,MAP\n0.0,800,35\n")
        code, _, err = self.run_cli("check", log)
        self.assertEqual(code, 2)
        self.assertIn("text log", err)
        code, _, err = self.run_cli("show", self.ini, "veTable")
        self.assertIn(".ini definition", err)
        code, _, err = self.run_cli("explain", "x", "--ini", self.msq)
        self.assertIn("tune (.msq)", err)
        code, _, err = self.run_cli("apply", self.msq, self.msq, "-o", self.dir / "o.msq")
        self.assertIn("not a changes file", err)

    def test_validate_against_ini_only(self):
        ok = self.write("ok.json", json.dumps({"changes": [
            {"name": "injector_flow", "value": 550}, {"name": "firingOrder", "value": "1-2"},
            {"name": "veRpmBins", "table": [700, 3500, 7000]},
            {"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 12.5}]}]}))
        code, out, err = self.run_cli("validate", ok, "--ini", self.ini)
        self.assertEqual(code, 0, err)
        self.assertIn("changes OK", out)
        for bad in ({"name": "nope", "value": 1}, {"name": "firingOrder", "value": "9-9"},
                    {"name": "veTable", "cells": [{"row": 9, "col": 0, "value": 1}]},
                    {"name": "veRpmBins", "table": [900, 800, 7000]},
                    {"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 0.85}]}):
            p = self.write("bad.json", json.dumps({"changes": [bad]}))
            code, _, err = self.run_cli("validate", p, "--ini", self.ini)
            self.assertEqual(code, 2, bad)
        p = self.write("lam.json", json.dumps({"changes": [
            {"name": "lambdaTable", "cells": [{"row": 0, "col": 0, "value": 0.85}]}]}))
        code, _, err = self.run_cli("validate", p, "--ini", self.ini, "--lambda")
        self.assertEqual(code, 0, err)


class SharedFactsTests(Base):
    def test_map_ceiling_extrapolated_to_4_8_v(self):
        t = msq.parse_msq(b'<msq><constant name="map_sensor_type">"MPX4250"</constant></msq>')
        top, src = msq.map_sensor_max(t)
        self.assertAlmostEqual(top, 20 + (250 - 20) / (4.896 - 0.204) * (4.8 - 0.204), places=3)
        self.assertIn("4.8 V", src)
        t = msq.parse_msq(b'<msq><constant name="map_sensor_type">"HONDA3BAR"</constant></msq>')
        top, src = msq.map_sensor_max(t)
        self.assertIsNone(top)
        self.assertIn("looks wrong", src)
        t = msq.parse_msq(b'<msq><constant name="map_sensor_type">"Custom"</constant>'
                          b'<constant name="map_sensor_lowValue" units="kPa">20</constant>'
                          b'<constant name="map_sensor_highValue" units="kPa">300</constant>'
                          b'<constant name="mapLowValueVoltage">0.5</constant>'
                          b'<constant name="mapHighValueVoltage">4.5</constant></msq>')
        self.assertAlmostEqual(msq.map_sensor_max(t)[0], 20 + 70 * 4.3, places=3)

    def test_parse_bool_and_to_metric(self):
        for v, want in (('yes', True), ('"enabled"', True), ("enable", True), ("no", False),
                        ("Disabled", False), (1.0, True), ("Speed Density", None)):
            self.assertEqual(msq.parse_bool(v), want, v)
        imp = msq.parse_msq(b'<msq><constant name="useMetricOnInterface">"Imperial"</constant></msq>')
        self.assertAlmostEqual(msq.to_metric(imp, 29.0, "psi"), 29.0 / msq.KPA_TO_PSI)
        self.assertAlmostEqual(msq.to_metric(imp, 212.0, "\u00b0F"), 100.0)
        self.assertAlmostEqual(msq.to_metric(imp, 212.0, "F"), 100.0)
        self.assertEqual(msq.to_metric(imp, 5.0, "V"), 5.0)

    def test_sniff_ini_before_log(self):
        text = b"; Time,RPM,MAP comment that looks like a log header\n[MegaTune]\n"
        self.assertEqual(msq.sniff_kind(text, "x.txt"), msq.KIND_INI)

    def test_imperial_psi_units_give_boost_evidence(self):
        t = msq.parse_msq(b'<msq><constant name="useMetricOnInterface">"Imperial"</constant>'
                          b'<constant name="boostCutPressure" units="psi">30.0</constant></msq>')
        boosted, ev, top = tune_cli.boost_evidence(t, None)
        self.assertTrue(boosted)
        self.assertAlmostEqual(top, 30.0 / msq.KPA_TO_PSI, places=3)

    def test_imperial_load_bins_convert_only_on_map_axis(self):
        raw = "{bitStringValue(veLoadUnitLabels, veLoadUnitIdx)}"

        def tune(alg, ve_mode, ign_mode=b"None"):
            return msq.parse_msq(
                b'<msq><constant name="useMetricOnInterface">"Imperial"</constant>'
                b'<constant name="fuelAlgorithm">"' + alg + b'"</constant>'
                b'<constant name="veOverrideMode">"' + ve_mode + b'"</constant>'
                b'<constant name="ignOverrideMode">"' + ign_mode + b'"</constant>'
                b'<constant name="veLoadBins" rows="3" units="' + raw.encode() + b'">0 50 100</constant>'
                b'<constant name="ignitionLoadBins" rows="3" units="'
                + raw.replace("ve", "ign").encode() + b'">0 50 100</constant></msq>')

        sd_map = tune(b"Speed Density", b"None")
        self.assertAlmostEqual(msq.to_metric(sd_map, 29.0, raw), 29.0 / msq.KPA_TO_PSI)
        self.assertAlmostEqual(msq.to_metric(tune(b"Alpha-N", b"MAP"), 29.0, raw), 29.0 / msq.KPA_TO_PSI)
        # TPS / Alpha-N axes hold % at scale 1, even on Imperial tunes.
        tps = tune(b"Speed Density", b"TPS", b"TPS")
        self.assertEqual(msq.to_metric(tps, 100.0, raw), 100.0)
        self.assertEqual(msq.to_metric(tune(b"Alpha-N", b"None"), 100.0, raw), 100.0)
        # A 100 % TPS axis must not read as ~690 kPa of boost.
        boosted, ev, _ = tune_cli.boost_evidence(tps, None)
        self.assertFalse(boosted, ev)

    def test_map_range_na_default_cut_is_warn_not_read_first(self):
        text = safety_tune(boosted=False, top_load=120).replace(
            '<constant name="boostCutPressure">0<', '<constant name="boostCutPressure">300<')
        p = self.write("na.msq", text)
        code, out, _ = self.run_cli("check", p, "--json")
        f = [x for x in json.loads(out)["findings"] if x["id"] == "map-range"][0]
        self.assertEqual(f["severity"], "warn")
        code, out, _ = self.run_cli("check", p)
        self.assertNotIn("map-range", out.split("READ FIRST:")[1].splitlines()[0] if "READ FIRST:" in out else "")
        p = self.write("b.msq", safety_tune(cut=300))
        code, out, _ = self.run_cli("check", p, "--json")
        f = [x for x in json.loads(out)["findings"] if x["id"] == "map-range"][0]
        self.assertEqual(f["severity"], "error")

    def test_knock_text_names_config_error(self):
        p = self.write("k.msq", MSQ.replace("</page>", '<constant name="enableSoftwareKnock">"enabled"</constant>'
                                                       '<constant name="knockFrequency">0</constant>'
                                                       '<constant name="cylinderBore">0</constant></page>'), "latin-1")
        code, out, _ = self.run_cli("check", p, "--json")
        f = [x for x in json.loads(out)["findings"] if x["id"] == "knock-no-frequency"][0]
        self.assertIn("Invalid knock band frequency", f["why"])


if __name__ == "__main__":
    unittest.main()
