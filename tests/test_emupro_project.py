"""Tests for emupro_project.py on synthetic projects and a synthetic client folder."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-pro/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emupro_project as tool  # noqa: E402
from test_emupro_defs import DEFINITION, PROJECT, build_client, run_tool, zip_project  # noqa: E402

# Manifold pressure sensor, boost and lambda guard in the layout of the 261.5 definition. The option
# texts the check rule matches (Sensor, Disabled, CO2 dome pressure target, Manifold boost pressure,
# Standard pressure) are the vendor's; the rest is made up.
MAP_BOOST_DEFS = DEFINITION.replace(
    '<scope name="Sensors" id="sensors">', '''<scope name="Sensors" id="sensors">
      <scope name="Manifold pressure" id="map">
        <channel name="Value" id="^" type="u16" divider="10" unit="kPa"/>
        <variable name="Source" id="source" type="eMapSourceT" default="0"/>
        <variable name="Sensor" id="sensor" type="eMapSensorT"/>
      </scope>''').replace(
    '<scope name="Fuel" id="fuel">', '''<scope name="Boost" id="boost">
      <variable name="Mode" id="mode" type="eBoostModeT"/>
      <scope name="Pressure" id="pressure">
        <variable name="Reference" id="reference" type="eBoostRefT" default="0"/>
      </scope>
      <scope name="Target" id="target">
        <variable name="Base type" id="baseType" type="eBoostTypeT" default="0"/>
        <scope name="Pressure" id="pressure">
          <table name="Base" id="base" type="u16" divider="10" unit="kPa g" min="0" max="10000" default="0"
                 xBins="engine/rpm"/>
        </scope>
      </scope>
      <group name="Overboost" id="groupOver">
        <variable name="Enable" id="protectEnable" type="bool" default="1"/>
        <variable name="Limit" id="protectMAPLimit" type="u16" divider="10" unit="kPa" min="0" max="7000" default="2500"/>
        <control>protectEnable: protectMAPLimit</control>
      </group>
      <control> mode!=DISABLED: target groupOver </control>
    </scope>
    <scope name="Fuel" id="fuel">''').replace(
    '<variable name="Displacement"', '''<scope name="Protection" id="protection">
        <variable name="Guard on" id="lambdaGuardEnable" type="bool" default="0"/>
        <variable name="Guard MAP min" id="lambdaGuardMapMin" type="u16" unit="kPa" min="0" max="1500" default="100"/>
      </scope>
      <variable name="Displacement"''').replace(
    '<struct name="eAnalogRes">', '''<struct name="eMapSensorT">
      <variable name="Input" id="input" type="eAnalogInputIdx"/>
      <channel name="Voltage" id="voltage" type="u16" divider="819" unit="V"/>
      <table name="Calibration" id="calibration" type="u16" divider="10" unit="kPa" min="0" max="12000" default="1000"
             xBins="sensors/map/sensor/voltage"/>
      <control>input!=0: calibration voltage</control>
    </struct>
    <struct name="eAnalogRes">''').replace(
    '<paramlist name="eCutMode" type="u8">', '''<paramlist name="eMapSourceT"><item name="Sensor" value="0"/>
      <item name="Estimate" value="1"/></paramlist>
    <paramlist name="eBoostModeT"><item name="Disabled" value="0"/><item name="Solenoid" value="1"/>
      <item name="CO2 dome pressure target" value="4"/></paramlist>
    <paramlist name="eBoostRefT"><item name="Standard pressure" value="0"/><item name="Baro sensor" value="1"/></paramlist>
    <paramlist name="eBoostTypeT"><item name="Manifold boost pressure" value="0"/>
      <item name="Turbospeed" value="2"/></paramlist>
    <paramlist name="eCutMode" type="u8">''')


def map_boost_project(limit=3000, top=2600, target="1000 1750", mode=1, reference=0, source=0, guard_on=0,
                      guard_min=100, protect=1) -> str:
    """PROJECT with a MAP sensor calibration ending at `top` (raw, kPa x 10), boost and lambda guard."""
    return PROJECT.replace('''<scope id="sensors">''', f'''<scope id="sensors">
      <variable id="map" type="eMap">
        <variable id="source" value="{source}" type="eMapSourceT"/>
        <variable id="sensor" type="eMapSensorT">
          <variable id="input" value="11" type="eAnalogInputIdx"/>
          <table id="calibration" type="u16">
            <x size="2" signed="0" channel="sensors/map/sensor/voltage" data="328 3809"/>
            <v data="150 {top}"/>
          </table>
        </variable>
      </variable>''').replace('''<scope id="fuel">''', f'''<scope id="boost">
      <variable id="mode" value="{mode}" type="eBoostModeT"/>
      <variable id="pressure" type="eP"><variable id="reference" value="{reference}" type="eBoostRefT"/></variable>
      <variable id="target" type="eT">
        <variable id="baseType" value="0" type="eBoostTypeT"/>
        <variable id="pressure" type="eP">
          <table id="base" type="u16">
            <x size="2" signed="0" channel="engine/rpm" data="2000 6000"/>
            <v data="{target}"/>
          </table>
        </variable>
      </variable>
      <variable id="protectEnable" value="{protect}" type="bool"/>
      <variable id="protectMAPLimit" value="{limit}" type="u16"/>
    </scope>
    <scope id="fuel">''').replace('''<variable id="displacement"''', f'''<variable id="protection" type="eProt">
        <variable id="lambdaGuardEnable" value="{guard_on}" type="bool"/>
        <variable id="lambdaGuardMapMin" value="{guard_min}" type="u16"/>
      </variable>
      <variable id="displacement"''')


class ToolCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        cls.client = str(build_client(cls.dir / "client"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def project(self, name: str, xml: str = PROJECT, zipped: bool = True) -> str:
        path = self.dir / name
        path.write_bytes(zip_project(xml) if zipped else xml.encode())
        return str(path)

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)


class ReadTest(ToolCase):
    def test_info(self):
        code, out = self.run_tool("info", self.project("i.emupro"), "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("variant: EMU PRO-8", out)
        self.assertIn("project0_261_05.xml", out)
        self.assertIn("[Engine / Displacement] = 2000 ccm", out)
        self.assertIn("Cyl 1 (1), Cyl 3 (3), Cyl 4 (4), Cyl 2 (2)", out)
        self.assertIn("user elements: frames 1", out)

    def test_info_without_client(self):
        code, out = self.run_tool("info", self.project("j.emupro"))
        self.assertEqual(code, 0)
        self.assertIn("engine/displacement = 2000", out)
        self.assertIn("no --client", out)

    def test_show_table_in_file_order(self):
        code, out = self.run_tool("show", self.project("s.emupro"), "fuel/lambdaTarget/base", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("rows in FILE order, r0 = first Y value", out)
        self.assertIn("X (columns): engine/efficiencyLoad", out)
        lines = out.splitlines()
        row0 = next(x for x in lines if x.strip().startswith("r0"))
        self.assertIn("1000 | 0.980 0.950 0.900", row0)
        self.assertTrue(any("20.0" in x and "50.0" in x and "100.0" in x for x in lines))  # axis scaled by channel

    def test_show_glob_unused_and_user(self):
        code, out = self.run_tool("show", self.project("g.emupro"), "engine/rpmLimiter/*", "custom/frames[1]/*",
                                  "--client", self.client)
        self.assertIn("cutRate", out)
        self.assertIn("4.00 %/rev  (unused: rule 'cutMode==GRADUAL' does not hold", out)
        self.assertIn("Hard (0)", out)
        self.assertIn("768 (0x300)", out)
        self.assertIn('"My frame"', out)

    def test_explain(self):
        code, out = self.run_tool("explain", "fuel/rail1/type", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("1 = Cylinder: sprays into the cylinder", out)
        self.assertIn("2 = Old way (removed)", out)
        self.assertIn("[help: fuel#rail1/type]", out)
        code, out = self.run_tool("explain", "engine/firingOrder", "--project", self.project("e.emupro"),
                                  "--client", self.client)
        self.assertIn("elements used limited by engine/cylindersCount", out)
        self.assertIn("in project: engine/firingOrder", out)
        self.assertIn("(options of eFiringCylinder: see above)", out)
        code, out = self.run_tool("explain", "fuel/lambdaTarget/base", "--client", self.client)
        self.assertIn("displayed = raw / 1000", out)
        self.assertIn("raw min 500, max 6000, default 1000; displayed min 0.500, max 6.000, default 1.000", out)

    def test_explain_channel_and_no_match(self):
        code, out = self.run_tool("explain", "engine/efficiencyLoad", "--client", self.client)
        self.assertEqual(code, 0)  # an exact channel id needs no --channels
        self.assertIn("kind: channel", out)
        self.assertIn("default log rate: not set in the definition", out)
        code, out = self.run_tool("explain", "engine/noSuchThing", "--client", self.client)
        self.assertEqual(code, 1)
        self.assertIn("no definition matches 'engine/noSuchThing'", out)

    def test_explain_needs_client(self):
        code, out = self.run_tool("explain", "x")
        self.assertEqual(code, 2)
        self.assertIn("needs --client", out)

    def test_diff(self):
        other = (PROJECT.replace('value="2000" type="u16"', 'value="2100" type="u16"')
                 .replace("980 950 900 970 940 880", "980 950 900 970 940 870")
                 .replace('value="0" type="eRailType"', 'value="1" type="eRailType"'))
        code, out = self.run_tool("diff", self.project("a.emupro"), self.project("b.emupro", other), "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("engine/displacement  [Engine / Displacement]: 2000 ccm -> 2100 ccm", out)
        self.assertIn("Manifold (0) -> Cylinder (1)", out)
        self.assertIn("r1 (Y 6000) c2 (X 100.0): 0.880 -> 0.870", out)
        code, out = self.run_tool("diff", self.project("a2.emupro"), self.project("b2.emupro", other), "--only", "fuel/*",
                                  "--client", self.client)
        self.assertNotIn("displacement", out)

    def test_origin(self):
        code, out = self.run_tool("origin", self.project("o.emupro"), "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("100.0%", out.splitlines()[1])
        self.assertIn("#A_Base", out.splitlines()[1])

    def test_pins(self):
        code, out = self.run_tool("pins", self.project("p.emupro"), "--client", self.client, "--all")
        self.assertEqual(code, 0)
        self.assertIn("Inj A", out)
        self.assertIn("<- fuel/rail1/injOutputs[1]", out)
        self.assertIn("Ana 1                    <- sensors/clt/input", out)
        self.assertIn("resources/analogInputs[1]: pullupdn Strong (1)", out)
        free = next(x for x in out.splitlines() if "free:" in x and "Ana" in x)
        self.assertIn("Ana 3", free)
        self.assertNotIn("Inj I", out)  # PRO16-only output on a PRO-8 project


class CheckTest(ToolCase):
    def check(self, xml: str, name: str) -> tuple:
        return self.run_tool("check", self.project(name, xml), "--client", self.client)

    def test_clean(self):
        code, out = self.check(PROJECT, "clean.emupro")
        self.assertEqual(code, 0)
        self.assertIn("no contradictions found", out)
        self.assertNotIn("safe", out.lower())

    def test_planted_faults(self):
        bad = (PROJECT.replace('value="2000" type="u16"', 'value="25000" type="u16"')
               .replace("<item value=\"3\"/>", "<item value=\"1\"/>", 1)
               .replace('<item value="14"/>', '<item value="19"/>')
               .replace('<item value="13"/>', '<item value="11"/>')
               .replace('value="0" type="eRailType"', 'value="7" type="eRailType"'))
        code, out = self.check(bad, "bad.emupro")
        self.assertEqual(code, 1)
        self.assertIn("error engine/displacement: value 25000 ccm outside min 10, max 20000", out)
        self.assertIn("cylinder value(s) [1] listed twice", out)
        self.assertIn("'Inj I' exists on PRO16 only; project variant is 8", out)
        self.assertIn("value 7 is not an option of eRailType", out)
        self.assertIn("output 'Inj A' selected by 2 settings", out)

    def test_removed_option_and_table_shape(self):
        bad = (PROJECT.replace('value="0" type="eRailType"', 'value="2" type="eRailType"')
               .replace("980 950 900 970 940 880", "980 950 900 970 940")
               .replace('data="700 1000"', 'data="1000 700"'))
        code, out = self.check(bad, "shape.emupro")
        self.assertEqual(code, 1)
        self.assertIn("'Old way' is a removed entry of eRailType", out)
        self.assertIn("5 cells but axes give 1x2x3", out)
        self.assertIn("X axis not rising", out)

    def test_unused_values_are_not_errors(self):
        bad = PROJECT.replace('id="cutRate" value="400"', 'id="cutRate" value="20000"')
        code, out = self.check(bad, "unused.emupro")
        self.assertEqual(code, 0)
        self.assertIn("info  engine/rpmLimiter/cutRate", out)

    def test_firing_order_and_missing_output(self):
        bad = PROJECT.replace('<item value="12"/>', '<item value="0"/>').replace(
            '<item value="2"/>\n      </arrayVariable>', '<item value="0"/>\n      </arrayVariable>')
        code, out = self.check(bad, "fo.emupro")
        self.assertEqual(code, 1)
        self.assertIn("an entry within the first 4 is None", out)
        self.assertIn("cylinder(s) [2] have no output selected", out)


class ApplyTest(ToolCase):
    def changes(self, name: str, spec) -> str:
        path = self.dir / name
        path.write_text(json.dumps(spec) if not isinstance(spec, str) else spec, encoding="utf-8")
        return str(path)

    def test_empty_change_list_is_byte_identical(self):
        src = self.project("rt.emupro")
        out = self.dir / "rt-out.emupro"
        code, text = self.run_tool("apply", src, self.changes("empty.json", {"changes": []}), "-o", str(out),
                                   "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), Path(src).read_bytes())

    def test_changes(self):
        src = self.project("in.emupro")
        before = Path(src).read_bytes()
        out = self.dir / "out.emupro"
        spec = {"title": "t", "changes": [
            {"path": "engine/displacement", "value": 2200, "reason": "bigger"},
            {"path": "fuel/rail1/type", "value": "Cylinder"},
            {"path": "engine/firingOrder[2]", "value": "Cyl 4"},
            {"path": "engine/firingOrder[3]", "value": 3},
            {"path": "fuel/lambdaTarget/base", "cells": [{"row": 1, "col": 2, "value": 0.85}]},
            {"path": "engine/rpmLimiter/targetBase", "axis": {"x": [60, 95]}},
            {"path": "fuel/rail1/injSetup/refFlow", "value": 450.5},
            {"name": "Engine / RPM / Limiter / Cut mode", "value": "GRADUAL"}]}
        code, text = self.run_tool("apply", src, self.changes("c.json", spec), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(Path(src).read_bytes(), before)
        self.assertIn("2000 ccm -> 2200 ccm", text)
        self.assertIn("Manifold (0) -> Cylinder (1)", text)
        self.assertIn("c2 (X 100.0): 0.880 -> 0.850", text)
        self.assertIn("Hard (0) -> Gradual (1)", text)
        z = zipfile.ZipFile(out)
        self.assertEqual([i.filename for i in z.infolist()], ["project.emupro"])
        self.assertEqual(z.infolist()[0].compress_type, zipfile.ZIP_DEFLATED)
        xml = z.read("project.emupro").decode()
        self.assertIn('<variable id="displacement" value="2200" type="u16"/>', xml)
        self.assertIn('<v data="980 950 900 970 940 850"/>', xml)
        self.assertIn('data="600 950"', xml)
        self.assertIn('<variable id="refFlow" value="4505" type="u16"/>', xml)
        changed = [a for a, b in zip(PROJECT.splitlines(), xml.splitlines()) if a != b]
        self.assertEqual(len(changed), 8)  # one line per edited element, nothing else

    def test_table_entries_accumulate(self):
        src = self.project("acc.emupro")
        out = self.dir / "acc-out.emupro"
        spec = {"changes": [
            {"path": "fuel/lambdaTarget/base", "cells": [{"row": 0, "col": 0, "value": 0.99}]},
            {"path": "fuel/lambdaTarget/base", "cells": [{"row": 1, "col": 2, "value": 0.85}]}]}
        code, text = self.run_tool("apply", src, self.changes("acc.json", spec), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        xml = zipfile.ZipFile(out).read("project.emupro").decode()
        self.assertIn('<v data="990 950 900 970 940 850"/>', xml)

    def test_refusals(self):
        src = self.project("r.emupro")
        cases = [
            ({"changes": [{"path": "engine/displacement", "value": 30000}]}, "outside min 10, max 20000"),
            ({"changes": [{"path": "engine/displacement", "value": 2000.5}]}, "not a multiple of the step 1"),
            ({"changes": [{"path": "fuel/rail1/type", "value": "Old way"}]}, "not an option of eRailType"),
            ({"changes": [{"path": "fuel/rail1/injOutputs[1]", "value": "Inj I"}]}, "offered on PRO-8"),
            ({"changes": [{"path": "nope/x", "value": 1}]}, "not in the project"),
            ({"changes": [{"path": "fuel/lambdaTarget/base", "table": [[1, 1]]}]}, "needs 2 rows of 3 values"),
            ({"changes": [{"path": "engine/firingOrder", "value": ["Cyl 1"]}]}, "list of 4"),
            ("{broken", "c.json"),
        ]
        for n, (spec, message) in enumerate(cases):
            out = self.dir / f"refused{n}.emupro"
            code, text = self.run_tool("apply", src, self.changes("c.json", spec), "-o", str(out), "--client", self.client)
            self.assertEqual(code, 2, text)
            self.assertIn(message, text)
            self.assertFalse(out.exists())

    def test_ignore_limits(self):
        out = self.dir / "forced.emupro"
        code, text = self.run_tool("apply", self.project("f.emupro"),
                                   self.changes("f.json", {"changes": [{"path": "engine/displacement", "value": 30000}]}),
                                   "-o", str(out), "--client", self.client, "--ignore-limits")
        self.assertEqual(code, 0, text)

    def test_never_overwrites(self):
        src = self.project("n.emupro")
        code, text = self.run_tool("apply", src, self.changes("n.json", {"changes": []}), "-o", src, "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("exists", text)

    def test_plain_xml_part_stays_plain(self):
        src = self.project("part.emupropart", zipped=False)
        out = self.dir / "part-out.emupropart"
        spec = {"changes": [{"path": "engine/cylindersCount", "value": 4}]}
        code, text = self.run_tool("apply", src, self.changes("p.json", spec), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), PROJECT.encode())

    def test_encrypted_block_refused(self):
        xml = PROJECT.replace('          <variable id="refFlow" value="3600" type="u16"/>\n'
                              '          <variable id="kind" value="0" type="u8"/>\n', '          <encrypted data="AAAA"/>\n')
        code, text = self.run_tool("apply", self.project("enc.emupro", xml),
                                   self.changes("enc.json", {"changes": [{"path": "fuel/rail1/injSetup/refFlow", "value": 300}]}),
                                   "-o", str(self.dir / "enc-out.emupro"), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("encrypted", text)


class ReviewFixesTest(ApplyTest):
    """Findings of the script review: one test per fix."""

    def odd_step_client(self) -> str:
        """A client whose cut rate has divider 819, a step that is not a decimal fraction."""
        import emupro_defs as ed
        from test_emupro_defs import DEFINITION
        folder = self.dir / "odd-client"
        if not folder.exists():
            build_client(folder, basemaps=False)
            (folder / "Xml/PRO/Project/project0_261_05.xml").write_text(
                DEFINITION.replace('unit="%/rev" divider="100"', 'unit="V" divider="819"'), encoding="utf-8")
            ed._CACHE.clear()
        return str(folder)

    def test_value_as_show_prints_it_is_accepted(self):
        client = self.odd_step_client()
        src = self.project("odd.emupro")
        code, text = self.run_tool("show", src, "engine/rpmLimiter/cutRate", "--client", client)
        self.assertIn("= 0.488 V", text)                      # raw 400 / 819 = 0.48840
        out = self.dir / "odd-out.emupro"
        spec = {"changes": [{"path": "engine/rpmLimiter/cutRate", "value": 0.490}]}  # raw 401 = 0.48962
        code, text = self.run_tool("apply", src, self.changes("odd.json", spec), "-o", str(out), "--client", client)
        self.assertEqual(code, 0, text)
        self.assertIn('id="cutRate" value="401"', zipfile.ZipFile(out).read("project.emupro").decode())
        spec = {"changes": [{"path": "engine/rpmLimiter/cutRate", "value": 0.4885}]}
        code, text = self.run_tool("apply", src, self.changes("odd2.json", spec), "-o", str(self.dir / "odd2.emupro"),
                                   "--client", client)
        self.assertEqual(code, 2, text)
        self.assertIn("nearest 0.488 or 0.490", text)
        for n, shown in enumerate(("0.488", "0.490")):            # each candidate printed is accepted
            spec = {"changes": [{"path": "engine/rpmLimiter/cutRate", "value": float(shown)}]}
            code, text = self.run_tool("apply", src, self.changes(f"odd3{n}.json", spec), "-o",
                                       str(self.dir / f"odd3{n}.emupro"), "--client", client)
            self.assertEqual(code, 0, text)

    def test_bad_data_token_is_one_line_error(self):
        for bad in ("980 2.5 900 970 940 880", "980 x 900 970 940 880"):
            src = self.project("tok.emupro", PROJECT.replace('<v data="980 950 900 970 940 880"/>', f'<v data="{bad}"/>'))
            code, text = self.run_tool("show", src, "fuel/lambdaTarget/base", "--client", self.client)
            self.assertEqual(code, 2, text)
            self.assertIn("fuel/lambdaTarget/base <v data>: '" + bad.split()[1] + "' is not an integer", text)
            self.assertNotIn("Traceback", text)

    def test_output_suffix(self):
        src = self.project("suf.emupro")
        spec = self.changes("suf.json", {"changes": []})
        code, text = self.run_tool("apply", src, spec, "-o", str(self.dir / "x.emupro-basemap"), "--client", self.client)
        self.assertEqual(code, 2, text)
        self.assertIn("give a .emupro output", text)
        out = self.dir / "y.emupropart"
        code, text = self.run_tool("apply", src, spec, "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), PROJECT.encode())       # plain XML, not a zip

    def test_overwriting_an_input_is_impossible(self):
        src = self.project("guard.emupro")
        before = Path(src).read_bytes()
        spec = self.changes("guard.json", {"changes": [{"path": "engine/displacement", "value": 2100}]})
        for target in (src, str(Path(src).parent / "." / Path(src).name)):
            code, text = self.run_tool("apply", src, spec, "-o", target, "--client", self.client)
            self.assertEqual(code, 2, text)
        self.assertEqual(Path(src).read_bytes(), before)

    def test_project_without_version_uses_newest_definition(self):
        src = self.project("nover.emupro", PROJECT.replace('<project version="0.261.5" ', "<project "))
        code, text = self.run_tool("info", src, "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertIn("definition: Xml/PRO/Project/project0_261_05.xml", text)
        self.assertIn("no version attribute; read with project0_261_05.xml", text)

    def test_show_array_element(self):
        code, out = self.run_tool("show", self.project("el.emupro"), "engine/firingOrder[2]", "engine/firingOrder[9]",
                                  "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("engine/firingOrder[2]", out)
        self.assertIn("Cyl 3", out)
        self.assertNotIn("Cyl 4", out)
        self.assertIn("engine/firingOrder has 4 elements", out)

    def test_option_as_decimal_text(self):
        src = self.project("dec.emupro")
        spec = {"changes": [{"path": "engine/firingOrder[2]", "value": "4.0"}]}
        code, text = self.run_tool("apply", src, self.changes("dec.json", spec), "-o",
                                   str(self.dir / "dec-out.emupro"), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertIn("Cyl 4", text)

    def test_cell_needs_row_and_col(self):
        src = self.project("rc.emupro")
        for cell in ({"col": 0, "value": 0.9}, {"row": 0, "value": 0.9}, {"r": 1, "c": 2, "value": 0.9},
                     {"row": 0, "col": 0, "value": 0.9, "zz": 1}):
            spec = {"changes": [{"path": "fuel/lambdaTarget/base", "cells": [cell]}]}
            code, text = self.run_tool("apply", src, self.changes("rc.json", spec), "-o",
                                       str(self.dir / "rc-out.emupro"), "--client", self.client)
            self.assertEqual(code, 2, text)
            self.assertIn("cell", text)
            self.assertFalse((self.dir / "rc-out.emupro").exists())

    def test_cell_index_must_be_whole(self):
        src = self.project("cell.emupro")
        for bad in (1.9, "1", None):
            spec = {"changes": [{"path": "fuel/lambdaTarget/base", "cells": [{"row": bad, "col": 0, "value": 0.9}]}]}
            code, text = self.run_tool("apply", src, self.changes("cell.json", spec), "-o",
                                       str(self.dir / "cell-out.emupro"), "--client", self.client)
            self.assertEqual(code, 2, text)
            self.assertIn("cell row must be a whole number", text)

    def test_windows_1252_project_is_patched_byte_for_byte(self):
        xml = PROJECT.replace("<comment></comment>", "<comment>90\xb0 V8</comment>").encode("cp1252")
        src = self.dir / "cp.emupropart"
        src.write_bytes(xml)
        out = self.dir / "cp-out.emupropart"
        spec = {"changes": [{"path": "engine/displacement", "value": 2100}]}
        code, text = self.run_tool("apply", str(src), self.changes("cp.json", spec), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), xml.replace(b'"displacement" value="2000"', b'"displacement" value="2100"'))

    def test_unexpected_error_is_exit_3(self):
        with mock.patch.object(tool, "cmd_info", side_effect=RuntimeError("boom")):
            code, text = self.run_tool("info", self.project("boom.emupro"), "--client", self.client)
        self.assertEqual(code, 3)
        self.assertIn("internal error: RuntimeError: boom", text)
        self.assertNotIn("Traceback", text)

    def test_client_without_definitions(self):
        empty = self.dir / "empty-client"
        (empty / "Xml/PRO/Project").mkdir(parents=True, exist_ok=True)
        code, text = self.run_tool("explain", "engine/displacement", "--client", str(empty))
        self.assertEqual(code, 2, text)
        self.assertIn("no project0_*.xml definition files", text)

    def test_definition_taken_from_another_path_is_marked(self):
        xml = PROJECT.replace('      <variable id="lock" value="0" type="bool"/>',
                              '      <variable id="old" type="x"><variable id="cutRate" value="300" type="u16"/></variable>\n'
                              '      <variable id="lock" value="0" type="bool"/>')
        src = self.project("borrow.emupro", xml)
        code, text = self.run_tool("show", src, "engine/old/cutRate", "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertIn("= 3.00 %/rev  (definition taken from engine/rpmLimiter/cutRate)", text)
        xml = xml.replace('<variable id="cutRate" value="300" type="u16"/></variable>',
                          '<variable id="cutRate" value="99999" type="u16"/></variable>')
        code, text = self.run_tool("check", self.project("borrow2.emupro", xml), "--client", self.client)
        self.assertIn("engine/old/cutRate: value 999.99 %/rev outside min 0.00, max 100.00 (definition taken from "
                      "engine/rpmLimiter/cutRate)", text)


class LaterFixesTest(ToolCase):
    """Base map names as FILE, diff header, show cut-off and user elements, table defaults in explain,
    check: CAN pointer and sensor range, apply on user CAN receive channels."""

    def map_client(self) -> str:
        import emupro_defs as ed
        folder = self.dir / "map-client"
        if not folder.exists():
            build_client(folder)
            (folder / "Xml/PRO/Project/project0_261_05.xml").write_text(MAP_BOOST_DEFS, encoding="utf-8")
            ed._CACHE.clear()
        return str(folder)

    def test_base_map_name_as_file_in_diff_and_show(self):
        mine = self.project("bm.emupro")
        code, out = self.run_tool("diff", mine, "Test Four - v1.1.emupro-basemap#B_Base", "--only", "engine/*",
                                  "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("B: " + str(self.dir / "client/Resources/Content/BASE_MAPS/Test Four - v1.1.emupro-basemap")
                      + " [B/B_Base.emupro] (version 0.261.5)", out)
        self.assertIn("2000 ccm -> 2500 ccm", out)
        code, out = self.run_tool("show", "Four", "engine/displacement", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("= 2000 ccm", out)                      # first project of the base map (A)
        code, out = self.run_tool("info", "No such map", "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("base maps in", out)
        self.assertIn("Test Four - v1.1.emupro-basemap", out)

    def test_diff_header_names_a_and_b(self):
        a, b = self.project("ha.emupro"), self.project("hb.emupro", PROJECT.replace('value="2000"', 'value="2100"'))
        code, out = self.run_tool("diff", a, b, "--client", self.client)
        lines = out.splitlines()
        self.assertEqual(lines[0], f"A: {a} (version 0.261.5)")
        self.assertEqual(lines[1], f"B: {b} (version 0.261.5)")
        self.assertEqual(lines[2], "each changed line reads 'A value -> B value'; + only in B, - only in A")

    def test_show_cut_off_says_so_last(self):
        code, out = self.run_tool("show", self.project("cut.emupro"), "engine/*", "--max", "2", "--client", self.client)
        self.assertEqual(code, 0)
        body = [x for x in out.splitlines() if not x.startswith("note:")]
        self.assertRegex(body[-1], r"^\d+ more matches not shown, use --max \d+$")
        code, out = self.run_tool("show", self.project("cut2.emupro"), "engine/*", "--client", self.client)
        self.assertNotIn("more matches not shown", out)

    def test_show_user_elements(self):
        code, out = self.run_tool("show", self.project("u.emupro"), "user/*", "--client", self.client)
        self.assertIn('custom/frames[1]/name = "My frame"  (user element)', out)
        self.assertNotIn("engine/", out)
        code, out = self.run_tool("show", self.project("u2.emupro"), "user/frames[1]/frameId", "--client", self.client)
        self.assertIn("custom/frames[1]/frameId", out)
        hint = "note: this project has user elements (u-prefixed in the XML, stored under custom/): show FILE 'user/*' lists them"
        code, out = self.run_tool("show", self.project("u3.emupro"), "nothing/here", "--client", self.client)
        self.assertIn("note: nothing in the project matches 'nothing/here'", out)
        self.assertNotIn(hint, out)
        for pattern in ("user/nothing", "custom/nothing", "can/nothing", "My fr*", "my frame"):
            code, out = self.run_tool("show", self.project("u4.emupro"), pattern, "--client", self.client)
            if "nothing in the project matches" in out:
                self.assertIn(hint, out, pattern)

    def test_show_cut_off_header_is_the_total(self):
        code, out = self.run_tool("show", self.project("cut3.emupro"), "engine/*", "--max", "2", "--client", self.client)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^\d+ matches$")
        self.assertEqual(sum("--max" in x for x in lines), 1)

    def test_missing_path_with_folder_is_not_a_base_map(self):
        code, out = self.run_tool("show", "/nonexistent/dir/Four", "engine/displacement", "--client", self.client)
        self.assertEqual(code, 2, out)
        self.assertIn("/nonexistent/dir/Four: no such file", out)
        self.assertNotIn("2000 ccm", out)

    def test_base_map_lookup_says_what_it_read(self):
        maps = self.dir / "client/Resources/Content/BASE_MAPS/Test Four - v1.1.emupro-basemap"
        for cmd in (["show", "Four", "engine/displacement"], ["info", "Four"], ["check", "Four"], ["pins", "Four"],
                    ["origin", "Four"], ["diff", "Four", "Four"]):
            code, out = self.run_tool(*cmd, "--client", self.client)
            self.assertIn(f"note: Four resolved to {maps}", out, cmd)
        code, out = self.run_tool("show", str(maps), "engine/displacement", "--client", self.client)
        self.assertNotIn("resolved to", out)

    def test_explain_table_default_cells(self):
        import emupro_defs as ed
        folder = self.dir / "cells-client"
        build_client(folder, basemaps=False)
        (folder / "Xml/PRO/Project/project0_261_05.xml").write_text(
            DEFINITION.replace('<x data="0 1000"/>', '<v data="3500 5000"/><x data="700 1000"/>'), encoding="utf-8")
        ed._CACHE.clear()
        code, out = self.run_tool("explain", "engine/rpmLimiter/targetBase", "--client", str(folder))
        self.assertEqual(code, 0, out)
        self.assertIn("default 4000; displayed min 1000, max 20000, default 4000 (value of cells without default data)",
                      out)
        self.assertIn("default cell data rpm (definition <v data>, X running fastest)", out)
        self.assertIn("    3500 5000", out)
        code, out = self.run_tool("explain", "fuel/lambdaTarget/base", "--client", self.client)
        self.assertNotIn("default cell data", out)

    def test_check_points_to_can_conflicts(self):
        code, out = self.run_tool("check", self.project("c0.emupro"), "--client", self.client)
        self.assertNotIn("emupro_can.py conflicts", out)
        frames = PROJECT.replace('<uarrayVariable id="frames" type="eUserFrame">',
                                 '<uarrayVariable id="canbusReceiveFrames" type="eUserFrame">')
        code, out = self.run_tool("check", self.project("c1.emupro", frames), "--client", self.client)
        self.assertIn("info  -: CAN IDs and frames are not checked here: run emupro_can.py conflicts", out)

    def test_check_threshold_above_map_sensor_range(self):
        client = self.map_client()
        code, out = self.run_tool("check", self.project("m1.emupro", map_boost_project()), "--client", client)
        self.assertEqual(code, 0, out)
        self.assertIn("warn  boost/protectMAPLimit: Overboost protection 'Manifold pressure limit' (absolute) 300.0 kPa "
                      "(fuel cut above it) is above the highest point of the MAP sensor calibration, 260.0 kPa", out)
        self.assertIn("[def: boost/protectMAPLimit] [help: boost#protectMAPLimit] [def: sensors/map/sensor/calibration]",
                      out)
        self.assertIn("warn  boost/target/pressure/base: boost target reaches 175.0 kPa g, 275.0 kPa absolute with "
                      "Reference 'Standard pressure'", out)
        self.assertIn("[help: boost#eBoostPressureReference]", out)
        self.assertNotIn("[help: boost#target/pressure/base]", out)

    def test_check_threshold_rule_stays_quiet(self):
        client = self.map_client()
        quiet = {
            "in range": map_boost_project(limit=2500, target="1000 1500"),
            "boost off": map_boost_project(mode=0),
            "protection off": map_boost_project(protect=0, target="0 0"),
            "estimate source": map_boost_project(source=1),
            "baro reference": map_boost_project(reference=1, limit=2500),
            "CO2 dome target": map_boost_project(mode=4, limit=2500),
        }
        for name, xml in quiet.items():
            code, out = self.run_tool("check", self.project(f"q-{name}.emupro", xml), "--client", client)
            self.assertNotIn("MAP sensor calibration", out, name)

    def test_check_lambda_guard_minimum(self):
        client = self.map_client()
        xml = map_boost_project(limit=2500, target="0 0", guard_on=1, guard_min=280)
        code, out = self.run_tool("check", self.project("lg.emupro", xml), "--client", client)
        self.assertIn("warn  engine/protection/lambdaGuardMapMin: Lambda guard 'Manifold pressure min' 280 kPa (the guard "
                      "is blocked below it) is above", out)
        self.assertIn("[help: engine#protection/lambdaGuardMapMin]", out)
        xml = map_boost_project(limit=2500, target="0 0", guard_on=0, guard_min=280)
        code, out = self.run_tool("check", self.project("lg0.emupro", xml), "--client", client)
        self.assertNotIn("lambdaGuardMapMin", out)


class AxisRangeTest(ToolCase):
    def changes(self, name: str, spec) -> str:
        path = self.dir / name
        path.write_text(json.dumps(spec), encoding="utf-8")
        return str(path)

    def refused(self, name: str, xml: str, change: dict) -> str:
        out = self.dir / f"{name}-out.emupro"
        code, text = self.run_tool("apply", self.project(f"{name}.emupro", xml),
                                   self.changes(f"{name}.json", {"changes": [change]}), "-o", str(out),
                                   "--client", self.client)
        self.assertEqual(code, 2, text)
        self.assertFalse(out.exists())
        return text

    def test_axis_value_outside_the_channel_type_is_refused(self):
        text = self.refused("ax-u16", PROJECT, {"path": "fuel/lambdaTarget/base", "axis": {"y": [1000, 70000]}})
        self.assertIn("outside the range of type u16", text)

    def test_negative_value_on_an_unsigned_axis_is_refused(self):
        xml = PROJECT.replace('<x size="2" signed="1" channel="sensors/clt"', '<x size="2" signed="0" channel="sensors/clt"')
        self.assertNotEqual(xml, PROJECT)
        text = self.refused("ax-unsigned", xml, {"path": "engine/rpmLimiter/targetBase", "axis": {"x": [-10, 95]}})
        self.assertIn("axis x is unsigned", text)


if __name__ == "__main__":
    unittest.main()
