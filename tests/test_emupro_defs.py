"""Tests for the EMU PRO definition and project reader, on a small synthetic client folder.

build_client() and the project texts are reused by the other emupro tests. Nothing here is
copied from vendor files: names, ids and option texts are made up in the same layout.
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-pro/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emupro_defs as ed  # noqa: E402

DEFINITION = """<?xml\tversion="1.0"\tencoding="utf-8"?>
<project>
  <family value="261" />
  <help   value="261" />
  <quotas><variableQuota value="5K768"/><uberBufferQuota value="2K"/></quotas>
  <configuration>
    <scope name="Engine" id="engine">
      <channel name="RPM" id="rpm" type="u16" divider="1" unit="rpm">
        <scope name="Limiter" id="rpmLimiter">
          <channel name="Target" id="target" type="u16" unit="rpm">
            <table name="Base" id="targetBase" type="u16" unit="rpm" default="4000" min="1000" max="20000" xBins="sensors/clt">
              <x data="0 1000"/>
            </table>
          </channel>
          <variable name="Cut mode" id="cutMode" type="eCutMode" default="0"/>
          <variable name="Cut rate" id="cutRate" type="u16" unit="%/rev" divider="100" min="0" max="10000" default="300"/>
          <control>cutMode==GRADUAL: cutRate</control>
        </scope>
      </channel>
      <channel name="Efficiency load" id="efficiencyLoad" type="u16" divider="10" unit="%"/>
      <variable name="Displacement" id="displacement" type="u16" unit="ccm" min="10" max="20000" default="1999"/>
      <group name="Cylinders">
        <variable name="Count" id="cylindersCount" type="u8" min="1" max="12" default="4"/>
        <group name="Firing order">
          <variable name="#" id="firingOrder" type="eFiringCylinder" count="12" countLimitId="engine/cylindersCount"/>
        </group>
      </group>
      <variable name="Lock" id="lock" type="bool" default="0">
        <variable name="Lock value" id="lockValue" type="s16" divider="10" unit="deg" min="-100" max="100" default="0"/>
      </variable>
      <cotrnol> misspelt: ignored </cotrnol>
    </scope>
    <scope name="Fuel" id="fuel">
      <variable name="Rails count" id="railsCount" type="u8" min="1" max="3" default="1"/>
      <scope name="Lambda target" id="lambdaTarget">
        <table name="Base" id="base" type="u12" unit="L" divider="1000" min="500" max="6000" default="1000"
               xBins="engine/efficiencyLoad" yBins="engine/rpm"/>
      </scope>
      <scope name="Rail 1" id="rail1">
        <variable name="Injection type" id="type" type="eRailType" default="0"/>
        <variable name="Setup" id="injSetup" type="eInjSetup">
          <override-variable id="refFlow" max="5000"/>
        </variable>
        <group name="Assignment">
          <variable name="Cylinder $" id="injOutputs" type="eInjectorOutputIdx" count="12" countLimitId="engine/cylindersCount"/>
        </group>
      </scope>
    </scope>
    <scope name="Sensors" id="sensors">
      <variable name="Coolant temperature" id="clt" type="eTempSensor"/>
      <variable name="Lambda $" id="lambda" type="eTempSensor" count="2"/>
    </scope>
    <scope name="Resources" id="resources">
      <group name="Analog" resourceType="input" resourceIndex="11" ghost="1">
        <variable name="Analog $" id="analogInputs" count="4" type="eAnalogRes">
          <override-item><override-variable id="pullupdn" type="ePullB"/></override-item>
          <override-item><override-variable id="pullupdn" type="ePullA"/></override-item>
        </variable>
      </group>
      <group name="Injector outputs" resourceType="output" resourceIndex="11" ghost="1">
        <variable name="Injector $" id="injectors" type="eInjRes" count="16"/>
      </group>
    </scope>
  </configuration>
  <structures>
    <struct name="eInjSetup">
      <variable name="Reference flow" id="refFlow" type="u16" divider="10" unit="mL/min" min="100" max="65535" default="3500"/>
      <variable name="Kind" id="kind" type="u8" default="0"/>
    </struct>
    <struct name="eTempSensor">
      <channel name="Value" id="^" type="s16" divider="10" unit="C"/>
      <variable name="Input" id="input" type="eAnalogInputIdx" default="0"/>
    </struct>
    <struct name="eAnalogRes"><variable name="Pull" id="pullupdn" type="ePullA" default="0"/></struct>
    <struct name="eInjRes"><variable name="Testing" id="testingEnabled" type="bool" default="0"/></struct>
    <struct name="eUserFrame"><variable id="frameId" type="u32" radix="16" default="0"/></struct>
  </structures>
  <paramlists>
    <paramlist name="eCutMode" type="u8">
      <item name="Hard" value="0"/>
      <item name="Gradual" value="1"/>
    </paramlist>
    <paramlist name="eFiringCylinder" type="u8">
      <item name="None" value="0"/><item name="Cyl 1" value="1"/><item name="Cyl 2" value="2"/>
      <item name="Cyl 3" value="3"/><item name="Cyl 4" value="4"/>
    </paramlist>
    <paramlist name="eRailType" type="u8">
      <removed-item name="Old way" value="2"/>
      <item name="Manifold" value="0"/>
      <item name="Cylinder" value="1" id="IN_CYL"/>
      <no-item name="Hidden one" value="3"/>
    </paramlist>
    <paramlist name="eInjectorOutputIdx" resourceType="output" type="u8">
      <item value="0" name="None" id="NONE"/>
      <item value="11" name="Inj A"/><item value="12" name="Inj B"/><item value="13" name="Inj C"/>
      <item value="14" name="Inj D"/><item value="19" name="Inj I" hardware="PRO16"/>
    </paramlist>
    <paramlist name="eCanOutputIdx" resourceType="output"><item value="0" name="None"/><item value="71" name="Bus"/></paramlist>
    <paramlist name="eAnyOutputIdx" resourceType="output" base="eInjectorOutputIdx, eCanOutputIdx"></paramlist>
    <paramlist name="eAnalogInputIdx" resourceType="input" type="u8">
      <item value="0" name="None"/><item value="11" name="Ana 1"/><item value="12" name="Ana 2"/>
      <item value="13" name="Ana 3"/><item value="14" name="Ana 4"/>
    </paramlist>
    <paramlist name="ePullA" type="u8"><item name="Down" value="0"/><item name="Up" value="1"/></paramlist>
    <paramlist name="ePullB" type="u8"><item name="Off" value="0"/><item name="Strong" value="1"/></paramlist>
    <paramlist name="eFlags" bitfield="1" type="u8"><item name="First" value="0"/><item name="Third" value="2"/></paramlist>
  </paramlists>
</project>
"""

OLD_DEFINITION = DEFINITION.replace('<family value="261" />', '<family value="200" />').replace(
    '<help   value="261" />', "").replace('name="Displacement"', 'name="Engine size"')

LOG = """<?xml version="1.0" encoding="utf-8"?>
<log><frameData><paramlists>
  <paramlist name="eRunState" type="u8"><item name="Stopped" value="0"/><item name="Turning" value="1"/>
    <item name="Unknown" value="default"/></paramlist>
  <paramlist name="eCutMode" type="u8"><item name="Log copy" value="0"/></paramlist>
</paramlists></frameData></log>
"""

HELP_ENGINE = """<?xml version="1.0" encoding="UTF-8"?>
<content version="3"><items>
  <item id="engine" name="Engine"><bodyTD>Engine scope.</bodyTD><headerTD>##Engine</headerTD></item>
  <item id="displacement" name="Displacement">
    <bodyTD>Swept volume of all cylinders, see [Auto](help://engine/cylindersCount).&lt;br&gt;Second line.</bodyTD>
    <headerTD>##Displacement</headerTD></item>
  <item id="firingOrder0" name="#"><bodyTD>Pick a cylinder.

{#1}</bodyTD><headerTD>x</headerTD>
    <defaults><VariableEnum type="1" text="eFiringCylinder"/></defaults></item>
  <item id="lock/lockValue" name="Lock value"><bodyTD>Angle while locked.</bodyTD><headerTD>x</headerTD></item>
</items></content>
"""

HELP_FUEL = """<?xml version="1.0" encoding="UTF-8"?>
<content version="3"><items>
  <item id="lambdaTarget/base" name="Base"><bodyTD>Base lambda table.
{#1}</bodyTD><headerTD>x</headerTD>
    <defaults><AxesDescription type="2" text="X axis: [Auto](help://engine/efficiencyLoad) [%]"/></defaults></item>
  <item id="rail1/type" name="Injection type"><bodyTD>Where fuel goes. ![](fuel/pic.png 10x10)</bodyTD>
    <headerTD>x</headerTD></item>
</items>
<variableEnums><variableEnum id="eRailType" isBitfield="0">
  <item value="1" name="Cylinder">sprays into the **cylinder**</item>
</variableEnum></variableEnums></content>
"""

PROJECT = """<?xml version="1.0" encoding="UTF-8"?>
<project version="0.261.5" family="0.261" minimumClientVersion="0.090" clientVersion="0.261.5" format="3"
         platform="EMUPRO" variant="8" serialNumber="" firmwareVersion="">
  <comment></comment>
  <scopes>
    <scope id="engine">
      <variable id="rpmLimiter" type="eEngineRpmLimiter">
        <variable id="cutMode" value="0" type="eCutMode"/>
        <variable id="cutRate" value="400" type="u16"/>
        <table id="targetBase" type="u16">
          <x size="2" signed="1" channel="sensors/clt" data="700 1000"/>
          <v data="6500 7000"/>
        </table>
        <channel id="target" base="10" custom="10"/>
      </variable>
      <variable id="displacement" value="2000" type="u16"/>
      <variable id="cylindersCount" value="4" type="u8"/>
      <arrayVariable id="firingOrder" type="eFiringCylinder">
        <item value="1"/>
        <item value="3"/>
        <item value="4"/>
        <item value="2"/>
      </arrayVariable>
      <variable id="lock" value="0" type="bool"/>
      <variable id="lockValue" value="55" type="s16"/>
    </scope>
    <scope id="fuel">
      <variable id="railsCount" value="1" type="u8"/>
      <variable id="lambdaTarget" type="eFuelLambdaTarget">
        <table id="base" type="u12">
          <x size="3" signed="0" channel="engine/efficiencyLoad" data="200 500 1000"/>
          <y size="2" signed="0" channel="engine/rpm" data="1000 6000"/>
          <v data="980 950 900 970 940 880"/>
        </table>
      </variable>
      <variable id="rail1" type="eFuelRail1">
        <variable id="type" value="0" type="eRailType"/>
        <variable id="injSetup" type="eInjSetup">
          <variable id="refFlow" value="3600" type="u16"/>
          <variable id="kind" value="0" type="u8"/>
        </variable>
        <arrayVariable id="injOutputs" type="eInjectorOutputIdx">
          <item value="11"/>
          <item value="12"/>
          <item value="13"/>
          <item value="14"/>
        </arrayVariable>
      </variable>
    </scope>
    <scope id="sensors">
      <variable id="clt" type="eTempSensor">
        <variable id="input" value="11" type="eAnalogInputIdx"/>
        <channel id="^" base="5" custom="5"/>
      </variable>
      <arrayVariable id="lambda" type="eTempSensor">
        <item>
          <variable id="input" value="12" type="eAnalogInputIdx"/>
        </item>
        <item>
          <variable id="input" value="0" type="eAnalogInputIdx"/>
        </item>
      </arrayVariable>
    </scope>
    <scope id="resources">
      <arrayVariable id="analogInputs" type="eAnalogRes">
        <item>
          <variable id="pullupdn" value="1" type="ePullB"/>
        </item>
        <item>
          <variable id="pullupdn" value="0" type="ePullA"/>
        </item>
      </arrayVariable>
    </scope>
    <scope id="custom">
      <uarrayVariable id="frames" type="eUserFrame">
        <item>
          <uvariable id="name" value="My frame" type="name"/>
          <variable id="frameId" value="768" type="u32"/>
        </item>
      </uarrayVariable>
    </scope>
  </scopes>
</project>
"""

ENCRYPTED_SETUP = """        <variable id="injSetup" type="eInjSetup">
          <encrypted data="AAAA"/>
        </variable>"""


def zip_project(xml: str) -> bytes:
    """A project zipped the way the client writes it: one member project.emupro, deflated."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        info = zipfile.ZipInfo("project.emupro", date_time=(2026, 1, 2, 3, 4, 6))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 0
        info.create_version = 30
        z.writestr(info, xml.encode("utf-8"))
    return buffer.getvalue()


def basemap_bytes(projects: dict, manifest: str, description: str = "** Test map **\nA test.") -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.xml", manifest)
        z.writestr("description.td", "\ufeff" + description)
        for name, xml in projects.items():
            z.writestr(name, zip_project(xml))
        z.writestr("Extra/part.emupropart", PROJECT)
    return buffer.getvalue()


MANIFEST = """<?xml version="1.0" encoding="UTF-8"?>
<basemap version="1.0">
  <file name="Test Four" version="1.1" requiresClient="261.0" fueling="PORT" createdAt="2026-01-01"/>
  <category name="Engines" priority="300"/>
  <masterDevice id="EMU_PRO" variants="16">
    <firmware version="261.0"/>
    <project name="Engine" version="1.1">
      <file name="A" folder="A" projectName="A_Base" partFiles="Vehicle\\Car"/>
      <file name="B" folder="B" projectName="B_Base"/>
    </project>
    <option name="Gearbox" subfolder="Gearbox"><file name="Manual" partFiles="Manual_v1"/></option>
  </masterDevice>
  <lightDevice id="Helper" name="Helper Box">
    <firmware file="h.bin" version="2.0"/><project file="H1" version="1.0"/>
  </lightDevice>
</basemap>
"""

PRESET = """<?xml version="1.0" encoding="UTF-8"?>
<preset version="1.0">
  <file version="1.0" createdAt="2026-02-03"/>
  <description pn="TEST123" manufacturer="Maker" model="M-1" engineCode="X9" car="Testcar">
    <equivalents><equivalent pn="ALT456"/></equivalents>
    <notes/>
  </description>
  <variable type="eInjSetup"><encrypted data="QUJD"/></variable>
</preset>
"""


def run_tool(main, *args: str) -> tuple:
    """(exit code, stdout + stderr) of a script's main(), with EMUPRO_CLIENT unset so that only
    --client gives a client folder."""
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != "EMUPRO_CLIENT"}
    with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(out):
        code = main(list(args))
    return code, out.getvalue()


def build_client(folder: Path, basemaps: bool = True) -> Path:
    """A client folder with two definition versions, a log definition, help and base maps."""
    project_dir = folder / "Xml/PRO/Project"
    project_dir.mkdir(parents=True)
    (project_dir / "project0_261_05.xml").write_text(DEFINITION, encoding="utf-8")
    (project_dir / "project0_216.xml").write_text(OLD_DEFINITION, encoding="utf-8")
    (folder / "Xml/PRO/Log").mkdir(parents=True)
    (folder / "Xml/PRO/Log/log0_261_05.xml").write_text(LOG, encoding="utf-8")
    help_dir = folder / "Resources/Help/Content/261"
    help_dir.mkdir(parents=True)
    (help_dir / "engine.xml").write_text(HELP_ENGINE, encoding="utf-8")
    (help_dir / "fuel.xml").write_text(HELP_FUEL, encoding="utf-8")
    (folder / "Resources/Help/Content/90").mkdir(parents=True)
    content = folder / "Resources/Content"
    (content / "BASE_MAPS").mkdir(parents=True)
    (content / "TEST123 - v1.0.emupropreset-Injector").write_text(PRESET, encoding="utf-8")
    if basemaps:
        other = PROJECT.replace('value="2000" type="u16"', 'value="2500" type="u16"').replace(
            '<item value="3"/>', '<item value="2"/>', 1)
        (content / "BASE_MAPS/Test Four - v1.1.emupro-basemap").write_bytes(
            basemap_bytes({"A/A_Base.emupro": PROJECT, "B/B_Base.emupro": other}, MANIFEST))
    return folder


class DefinitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.client = build_client(Path(cls.temp.name))
        cls.defs = ed.load(cls.client, "0.261.5")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_versions(self):
        self.assertEqual(ed.version_key("0.216"), "216")
        self.assertEqual(ed.version_key("0.261.5"), "261_05")
        self.assertEqual(ed.definition_keys(self.client), ["216", "261_05"])
        self.assertEqual(ed.pick_key(self.client, "0.261.5"), ("261_05", ""))
        key, note = ed.pick_key(self.client, "0.218")
        self.assertEqual(key, "216")
        self.assertIn("project0_218.xml", note)
        self.assertEqual(ed.pick_key(self.client, "0.262.1")[0], "261_05")
        with self.assertRaises(ed.DefsError):
            ed.version_key("banana")

    def test_find_client_accepts_xml_pro(self):
        self.assertEqual(ed.find_client(self.client / "Xml/PRO"), self.client)
        with self.assertRaises(ed.DefsError):
            ed.find_client(self.client / "Resources")

    def test_paths_skip_channels_and_groups(self):
        base = self.defs.item("engine/rpmLimiter/targetBase")
        self.assertEqual((base.kind, base.unit, base.minimum, base.bins), ("table", "rpm", 1000, {"x": "sensors/clt"}))
        self.assertEqual(base.display_path, "Engine / RPM / Limiter / Target / Base")
        self.assertEqual(self.defs.item("engine/firingOrder").count_limit, "engine/cylindersCount")
        # a variable nested in a variable adds no level to the id path, but does to the help id
        self.assertEqual(self.defs.item("engine/lockValue").help_path, "engine/lock/lockValue")

    def test_scaling(self):
        lam = self.defs.item("fuel/lambdaTarget/base")
        self.assertAlmostEqual(lam.display(980), 0.98)
        self.assertEqual(lam.raw_value(0.95), (950, 0.95))
        self.assertEqual(lam.decimals(), 3)
        self.assertEqual(lam.range_text(), "min 0.500, max 6.000")

    def test_struct_fields_and_overrides(self):
        flow = self.defs.item("fuel/rail1/injSetup/refFlow")
        self.assertEqual((flow.divider, flow.maximum), (10, 5000))
        self.assertEqual(self.defs.item("resources/analogInputs[1]/pullupdn").type, "ePullB")
        self.assertEqual(self.defs.item("resources/analogInputs[2]/pullupdn").type, "ePullA")
        self.assertEqual(self.defs.item("resources/analogInputs[3]/pullupdn").type, "ePullA")
        self.assertEqual(self.defs.display("resources/analogInputs[3]/pullupdn"), "Resources / Analog / Analog 3 / Pull")

    def test_channels(self):
        self.assertEqual(self.defs.channel("sensors/clt").divider, 10)
        self.assertEqual(self.defs.channel("sensors/lambda2").unit, "C")  # array element glued number
        self.assertEqual(self.defs.channel("engine/rpm").unit, "rpm")
        self.assertIsNone(self.defs.channel("sensors/nothing"))

    def test_paramlists(self):
        rail = self.defs.paramlist("eRailType")
        self.assertEqual(rail.text(1), "Cylinder")
        self.assertEqual(rail.text(2), "Old way (removed)")
        self.assertEqual(rail.get(3).status, "no-item")
        self.assertEqual([o.value for o in rail.offered("8")], [0, 1])
        self.assertEqual(rail.by_symbol("IN_CYL"), 1)
        self.assertEqual(self.defs.paramlist("eCutMode").by_symbol("GRADUAL"), 1)  # derived from the name
        self.assertEqual(self.defs.paramlist("eCutMode").text(0), "Hard")  # Project list wins over Log
        self.assertEqual(self.defs.paramlist("eRunState").source, "Log")
        merged = self.defs.paramlist("eAnyOutputIdx")
        self.assertEqual((merged.text(71), merged.text(12), merged.resource_type), ("Bus", "Inj B", "output"))
        self.assertEqual([o.value for o in self.defs.paramlist("eInjectorOutputIdx").offered("8")], [0, 11, 12, 13, 14])
        self.assertEqual(self.defs.paramlist("eFlags").text(5), "First + Third")

    def test_resources(self):
        self.assertEqual(self.defs.resource_slot("input", 13)[0], "resources/analogInputs[3]")
        self.assertEqual(self.defs.resource_slot("output", 12)[0], "resources/injectors[2]")
        self.assertIsNone(self.defs.resource_slot("output", 71))

    def test_help(self):
        h = self.defs.help("engine/displacement")
        self.assertEqual(h.marker(), "engine#displacement")
        text = self.defs.render_help(h)
        self.assertIn("<engine/cylindersCount>", text)
        self.assertIn("\nSecond line", text)
        firing = self.defs.render_help(self.defs.help("engine/firingOrder[2]"))
        self.assertIn("2 = Cyl 2", firing)
        self.assertIn("X axis: <engine/efficiencyLoad>", self.defs.render_help(self.defs.help("fuel/lambdaTarget/base")))
        self.assertIn("[image: fuel/pic.png]", self.defs.render_help(self.defs.help("fuel/rail1/type")))
        self.assertEqual(self.defs.help("engine/lockValue").id, "lock/lockValue")
        self.assertIn("cylinder", self.defs.enum_help("eRailType")[1][1])

    def test_find(self):
        self.assertEqual([i.path for i in self.defs.find("fuel/lambdaTarget/base")], ["fuel/lambdaTarget/base"])
        self.assertIn("engine/displacement", [i.path for i in self.defs.find("Displacement")])
        self.assertIn("fuel/rail1/injSetup/refFlow", [i.path for i in self.defs.find("*/injSetup/*")])

    def test_controls(self):
        hidden = ed.inactive_paths(self.defs, {"engine/rpmLimiter/cutMode": 0})
        self.assertIn("engine/rpmLimiter/cutRate", hidden)
        self.assertEqual(ed.inactive_paths(self.defs, {"engine/rpmLimiter/cutMode": 1}), {})
        self.assertIsNotNone(ed.is_inactive("engine/rpmLimiter/cutRate", hidden))

    def test_quota_and_family(self):
        self.assertEqual(ed.parse_quota("5K768"), 5888)
        self.assertEqual(ed.parse_quota("2K"), 2048)
        self.assertEqual(ed.parse_quota("100"), 100)
        self.assertEqual(self.defs.help_family, "261")
        old = ed.load(self.client, "0.216")
        self.assertEqual(old.help_family, "200")  # no <help>: the family
        self.assertEqual(old.help_dir.name, "90")  # nearest older folder that exists
        self.assertTrue(any("help folder 200 missing" in n for n in old.notes))
        self.assertEqual(old.item("engine/displacement").name, "Engine size")


RULES_DEFINITION = """<?xml version="1.0" encoding="utf-8"?>
<project>
  <family value="261" />
  <configuration>
    <scope name="Cams" id="cams">
      <variable name="Cam $" id="cam" type="eCam" count="2"/>
    </scope>
    <scope name="Outputs" id="outputs">
      <scope name="Relay" id="relay">
        <variable name="Output" id="output" type="eOut" default="0"/>
        <variable name="Invert" id="invertOutput" type="bool" default="0"/>
        <control> output: invertOutput </control>
        <control> output!=BUS: invertOutput </control>
      </scope>
    </scope>
    <scope name="Link" id="link" ruleEvaluation="showNotHidden">
      <variable name="Pair A" id="pairA" type="bool" default="0"/>
      <variable name="Pair B" id="pairB" type="bool" default="0"/>
      <variable name="Bus" id="bus" type="u8" default="0"/>
      <variable name="Base ID" id="baseId" type="u16" default="0"/>
      <variable name="Other" id="other" type="u8" default="0"/>
      <control> pairA: bus baseId </control>
      <control> pairB: bus baseId </control>
      <control> missing/thing==3: other </control>
    </scope>
    <scope name="Box" id="box" ruleEvaluation="showNotHidden">
      <variable name="Type" id="type" type="eBox" default="0"/>
      <group name="Shift" id="groupShift">
        <variable name="Min RPM" id="minRpm" type="u16" default="1000"/>
        <variable name="Feedback" id="feedback" type="u8" default="0"/>
        <channel name="Cut" id="cut" type="u8" divider="2" unit="%" freq="25" minFreq="5"/>
        <control> type==LEVER: feedback </control>
      </group>
      <control> type==LEVER: groupShift </control>
      <control> type==PADDLE: groupShift </control>
      <control> type==AUTO: groupShift </control>
    </scope>
    <scope name="Knock" id="knock">
      <group name="Retard">
        <channel name="Cylinder $" id="retardCylinder$" type="u8" divider="10" unit="deg" count="4"/>
        <channel name="Chip $ state" id="chip$State" type="eOut" count="2"/>
      </group>
      <variable name="Slot $" id="slot1" count="4" type="eSlot"/>
    </scope>
  </configuration>
  <structures>
    <struct name="eCam">
      <variable name="Actuator" id="actuatorType" type="eAct" default="0"/>
      <scope name="Solenoid" id="solenoid" ruleEvaluation="showNotHidden">
        <variable name="Output" id="output" type="u8" default="0"/>
        <variable name="Output 2" id="output2" type="u8" default="0"/>
        <variable name="Min dual" id="dcMinDual" type="u8" default="0"/>
        <control> ../actuatorType==SINGLE: output </control>
        <control> ../actuatorType==DUAL: dcMinDual
          <control> ../output2: output output2 </control>
        </control>
      </scope>
    </struct>
    <struct name="eSlot"><channel name="Value" id="value" type="u16" freq="0"/></struct>
    <struct name="eUnused"><channel name="Elapsed" id="elapsed" type="u16" unit="ms"/></struct>
  </structures>
  <paramlists>
    <paramlist name="eAct"><item name="Single" value="0"/><item name="Dual" value="1"/></paramlist>
    <paramlist name="eOut"><item name="None" value="0"/><item name="Aux 1" value="1"/><item name="Bus" value="9"/></paramlist>
    <paramlist name="eBox"><item name="None" value="0"/><item name="Lever" value="1"/><item name="Paddle" value="2"/>
      <item name="Auto" value="3"/></paramlist>
  </paramlists>
</project>
"""


class RulesClient(unittest.TestCase):
    """A client folder holding RULES_DEFINITION only."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        folder = Path(cls.temp.name) / "Xml/PRO/Project"
        folder.mkdir(parents=True)
        (folder / "project0_261_05.xml").write_text(RULES_DEFINITION, encoding="utf-8")
        cls.defs = ed.load(Path(cls.temp.name), "0.261.5")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()


class ControlRuleTest(RulesClient):
    """How several <control> rules on one element combine [inferred from the 261.5 definition]."""

    def hidden(self, values):
        return ed.inactive_paths(self.defs, values)

    def test_show_not_hidden_single_solenoid_output_is_used(self):
        # 'output' is listed for single solenoids and, nested, for dual ones: either rule shows it
        values = {"cams/cam[1]/actuatorType": 0, "cams/cam[1]/solenoid/output": 4,
                  "cams/cam[1]/solenoid/output2": 0, "cams/cam[1]/solenoid/dcMinDual": 0}
        hidden = self.hidden(values)
        self.assertIsNone(ed.is_inactive("cams/cam[1]/solenoid/output", hidden))
        self.assertIsNotNone(ed.is_inactive("cams/cam[1]/solenoid/dcMinDual", hidden))
        self.assertIsNotNone(ed.is_inactive("cams/cam[1]/solenoid/output2", hidden))

    def test_default_mode_any_rule_hides(self):
        hidden = self.hidden({"outputs/relay/output": 9, "outputs/relay/invertOutput": 1})
        self.assertIn("outputs/relay/invertOutput", hidden)
        self.assertEqual(self.hidden({"outputs/relay/output": 1, "outputs/relay/invertOutput": 1}), {})

    def test_show_not_hidden_one_pair_enabled_keeps_shared_settings(self):
        hidden = self.hidden({"link/pairA": 1, "link/pairB": 0, "link/bus": 1, "link/baseId": 5})
        self.assertNotIn("link/bus", hidden)
        self.assertNotIn("link/baseId", hidden)
        hidden = self.hidden({"link/pairA": 0, "link/pairB": 0, "link/bus": 1, "link/baseId": 5})
        self.assertIn("link/bus", hidden)

    def test_unknown_condition_counts_as_used(self):
        self.assertNotIn("link/other", self.hidden({"link/pairA": 0, "link/other": 2}))

    def test_group_listed_for_several_types(self):
        values = {"box/type": 1, "box/minRpm": 1500, "box/feedback": 2}
        self.assertEqual(self.hidden(values), {})  # lever: group shown by its own rule
        hidden = self.hidden({**values, "box/type": 3})
        self.assertNotIn("box/minRpm", hidden)  # auto shows the group too
        self.assertIn("box/feedback", hidden)  # a shown group does not overrule the member's own rule
        hidden = self.hidden({**values, "box/type": 0})
        self.assertIn("box/minRpm", hidden)


class ChannelLookupTest(RulesClient):
    def test_find_exact_channel_any_kind(self):
        found = self.defs.find("box/cut", ("variable", "table", "struct", "scope"))
        self.assertEqual([(i.path, i.kind, i.attrs.get("freq")) for i in found], [("box/cut", "channel", "25")])

    def test_numbered_channels(self):
        ch = self.defs.channel("knock/retardCylinder3")
        self.assertEqual((ch.unit, ch.names[-1]), ("deg", "Cylinder 3"))
        self.assertEqual(self.defs.channel("knock/chip2State").type, "eOut")
        self.assertEqual(self.defs.find("knock/chip2State")[0].names[-1], "Chip 2 state")

    def test_array_number_after_digit_in_id(self):
        # array "slot1" element 3 is written "slot13"
        self.assertEqual(self.defs.channel("knock/slot13/value").attrs.get("freq"), "0")

    def test_struct_field_channel(self):
        found = self.defs.find("eUnused/elapsed")
        self.assertEqual([(i.kind, i.unit, i.display_path) for i in found], [("channel", "ms", "eUnused / Elapsed")])


class ReadXmlTest(unittest.TestCase):
    def test_repairs_stray_ampersand(self):
        root = ed.read_xml(b'<a><b name="R&D" value="1"/></a>')
        self.assertEqual(root.find("b").get("name"), "R&D")

    def test_refuses_dtd_and_garbage(self):
        with self.assertRaises(ed.DefsError):
            ed.read_xml(b'<!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>')
        with self.assertRaises(ed.DefsError):
            ed.read_xml(b"<a><b></a>")

    def test_bom_and_tab_declaration(self):
        root = ed.read_xml(b'\xef\xbb\xbf<?xml\tversion="1.0"\tencoding="utf-8"?>\n<p/>')
        self.assertEqual(root.tag, "p")


class ReviewFixesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        cls.defs = ed.load(build_client(cls.dir / "client"), "0.261.5")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_array_index_beyond_count(self):
        d = self.defs
        self.assertIsNotNone(d.item("engine/firingOrder[12]"))
        self.assertIsNone(d.item("engine/firingOrder[13]"))
        self.assertIsNone(d.item("engine/firingOrder[0]"))
        self.assertIsNotNone(d.item("sensors/lambda[2]/input"))
        self.assertIsNone(d.item("sensors/lambda[3]/input"))
        self.assertIsNotNone(d.channel("sensors/lambda2"))
        self.assertIsNone(d.channel("sensors/lambda3"))          # count 2
        self.assertEqual(d.find("engine/firingOrder[99]"), [])
        self.assertEqual(d.find("sensors/lambda[3]/input"), [])

    def test_bad_token_in_table_data(self):
        for bad in ("2.5", "x1"):
            xml = PROJECT.replace('<v data="980 950 900 970 940 880"/>', f'<v data="980 {bad} 900 970 940 880"/>')
            path = self.dir / "bad.emupro"
            path.write_bytes(zip_project(xml))
            with self.assertRaises(ed.ProjectError) as cm:
                ed.open_project(path)
            self.assertIn(f"fuel/lambdaTarget/base <v data>: '{bad}' is not an integer", str(cm.exception))
        xml = PROJECT.replace('channel="sensors/clt" data="700 1000"', 'channel="sensors/clt" data="700 1e3"')
        path.write_bytes(zip_project(xml))
        with self.assertRaises(ed.ProjectError) as cm:
            ed.open_project(path)
        self.assertIn("engine/rpmLimiter/targetBase <x data>: '1e3'", str(cm.exception))

    def test_raw_for_odd_steps(self):
        it = ed.Item("a", "variable", "a", (), divider=819)
        self.assertEqual(it.raw_for(0.1), 82)       # shown as 0.100 for raw 82 (0.10012)
        self.assertIsNone(it.raw_for(0.1003))
        self.assertEqual([it.raw_for(float(it.exact_text(r))) for r in range(60, 90)], list(range(60, 90)))
        it = ed.Item("b", "variable", "b", (), divider=10)
        self.assertIsNone(it.raw_for(0.16))
        self.assertEqual(it.raw_for(0.2), 2)

    def test_bits(self):
        pl = self.defs.paramlist("eFlags")
        named, rest = pl.bits(0b1101)
        self.assertEqual([(b, o.name) for b, o in named], [(0, "First"), (2, "Third")])
        self.assertEqual(rest, 0b1000)
        self.assertEqual(pl.text(0b1101), "First + Third + unknown bits 0x8")

    def test_clean(self):
        self.assertEqual(ed.clean({"a": [float("nan"), 1.23456789]}, 3), {"a": [None, 1.235]})
        self.assertEqual(ed.clean((float("inf"), 2.5)), [None, 2.5])


class ProjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        build_client(cls.dir / "client")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def write(self, name: str, data: bytes) -> Path:
        path = self.dir / name
        path.write_bytes(data)
        return path

    def test_zip_project(self):
        p = ed.open_project(self.write("a.emupro", zip_project(PROJECT)))
        self.assertEqual((p.container, p.member, p.version, p.variant), ("zip", "project.emupro", "0.261.5", "8"))
        self.assertEqual(p.raw("engine/displacement"), 2000)
        self.assertEqual(p.get("engine/firingOrder").items, ["1", "3", "4", "2"])
        self.assertEqual(p.get("sensors/lambda[1]/input").value, "12")
        self.assertEqual(p.channels["engine/rpmLimiter/target"], ("10", "10"))
        self.assertEqual(p.channels["sensors/clt"], ("5", "5"))
        self.assertTrue(p.get("custom/frames[1]/name").user)

    def test_table_order(self):
        t = ed.open_project(self.write("b.emupro", zip_project(PROJECT))).get("fuel/lambdaTarget/base").table
        self.assertEqual(t.shape, (1, 2, 3))
        self.assertEqual(t.cell(0, 0, 2), 900)  # X runs fastest: row 0 = first Y value
        self.assertEqual(t.cell(0, 1, 0), 970)
        self.assertEqual(t.axes["y"].channel, "engine/rpm")

    def test_plain_xml_and_basemap(self):
        p = ed.open_project(self.write("c.emupropart", PROJECT.encode()))
        self.assertEqual((p.container, p.member), ("xml", ""))
        path = self.dir / "client/Resources/Content/BASE_MAPS/Test Four - v1.1.emupro-basemap"
        a = ed.open_project(path)
        self.assertEqual((a.container, a.member, a.others), ("basemap", "A/A_Base.emupro", ["B/B_Base.emupro"]))
        b = ed.open_project(path, "B_Base")
        self.assertEqual(b.raw("engine/displacement"), 2500)
        with self.assertRaises(ed.ProjectError):
            ed.open_project(path, "nothing")
        self.assertEqual(ed.split_selector(f"{path}#B"), (str(path), "B"))

    def test_basemap_exact_member_name_wins_over_substring(self):
        other = PROJECT.replace('value="2000" type="u16"', 'value="3000" type="u16"')
        path = self.write("Overlap - v1.0.emupro-basemap",
                          basemap_bytes({"E85 Race.emupro": other, "Race.emupro": PROJECT}, MANIFEST))
        self.assertEqual(ed.open_project(path, "Race.emupro").raw("engine/displacement"), 2000)
        self.assertEqual(ed.open_project(path, "race.EMUPRO").member, "Race.emupro")
        self.assertEqual(ed.open_project(path, "E85").raw("engine/displacement"), 3000)

    def test_encrypted_block(self):
        xml = PROJECT.replace(PROJECT[PROJECT.index('        <variable id="injSetup"'):
                                      PROJECT.index("        <arrayVariable id=\"injOutputs\"")], ENCRYPTED_SETUP + "\n")
        p = ed.open_project(self.write("d.emupro", zip_project(xml)))
        self.assertEqual(p.encrypted, ["fuel/rail1/injSetup"])
        self.assertIsNone(p.get("fuel/rail1/injSetup/refFlow"))

    def test_unreadable(self):
        with self.assertRaises(ed.ProjectError) as cm:
            ed.open_project(self.write("e.emupro", b"\x00\x01binary"))
        self.assertIn("password", str(cm.exception))
        with self.assertRaises(ed.ProjectError):
            ed.open_project(self.write("f.emupro", b"<notaproject/>"))
        with self.assertRaises(ed.ProjectError):
            ed.open_project(self.dir / "missing.emupro")


class LaterFixesTest(unittest.TestCase):
    """Base map names as FILE, default table data, no bytecode."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.client = build_client(Path(cls.temp.name) / "client")
        maps = cls.client / "Resources/Content/BASE_MAPS"
        cls.four = maps / "Test Four - v1.1.emupro-basemap"
        (maps / "Test Five - v1.0.emupro-basemap").write_bytes(cls.four.read_bytes())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_scripts_do_not_write_bytecode(self):
        """Importing a script switches bytecode writing off before emupro_defs is imported; the
        library leaves the flag to the scripts."""
        import subprocess
        self.assertNotIn("dont_write_bytecode", (SCRIPTS / "emupro_defs.py").read_text(encoding="utf-8"))
        for module in ("emupro_project", "emupro_can", "emupro_log", "emupro_basemap"):
            code = (f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); import {module}; "
                    f"print(sys.dont_write_bytecode)")
            # pycache_prefix: whatever the import itself caches goes to the temp folder, not the skill
            prefix = f"pycache_prefix={self.temp.name}/pyc"
            out = subprocess.run([sys.executable, "-X", prefix, "-c", code], capture_output=True, text=True, check=True)
            self.assertEqual(out.stdout.strip(), "True", module)
            text = (SCRIPTS / f"{module}.py").read_text(encoding="utf-8")
            self.assertLess(text.index("sys.dont_write_bytecode = True"), text.index("import emupro_defs"))

    def test_base_map_by_name_stem_and_part(self):
        for arg in ("Test Four - v1.1.emupro-basemap", "Test Four - v1.1", "test four", "Four"):
            self.assertEqual(ed.resolve_file_arg(arg, self.client), str(self.four), arg)
        self.assertEqual(ed.resolve_file_arg("Four#B_Base", self.client), f"{self.four}#B_Base")
        project = ed.open_selected("Four#B_Base", self.client)
        self.assertEqual(project.member, "B/B_Base.emupro")
        self.assertEqual(project.resolved, f"Four resolved to {self.four}")
        self.assertEqual(ed.open_selected(str(self.four), self.client).resolved, "")

    def test_path_with_a_folder_is_never_looked_up(self):
        for arg in ("BASE_MAPS/Test Four - v1.1.emupro-basemap", "/nonexistent/dir/Four", "./Four"):
            with self.assertRaises(ed.ProjectError) as cm:
                ed.resolve_file_arg(arg, self.client)
            self.assertEqual(str(cm.exception), f"{arg}: no such file")

    def test_existing_path_is_kept(self):
        self.assertEqual(ed.resolve_file_arg(str(self.four), self.client), str(self.four))
        self.assertEqual(ed.resolve_file_arg(f"{self.four}#A", None), f"{self.four}#A")

    def test_ambiguous_or_unknown_name_lists_base_maps(self):
        with self.assertRaises(ed.ProjectError) as cm:
            ed.resolve_file_arg("Test", self.client)
        self.assertIn("matches 2 base maps", str(cm.exception))
        self.assertIn("Test Five - v1.0.emupro-basemap; Test Four - v1.1.emupro-basemap", str(cm.exception))
        with self.assertRaises(ed.ProjectError) as cm:
            ed.resolve_file_arg("Nine", self.client)
        self.assertIn("neither a file nor the name of a base map", str(cm.exception))
        self.assertIn("Test Five - v1.0.emupro-basemap", str(cm.exception))
        with self.assertRaises(ed.ProjectError) as cm:
            ed.resolve_file_arg("Four", None)
        self.assertIn("with --client DIR a base map name", str(cm.exception))

    def test_default_table_cells(self):
        defs = ed.load(self.client, "0.261.5")
        base = defs.item("engine/rpmLimiter/targetBase")
        self.assertEqual(base.default_cells, [])
        text = DEFINITION.replace('<x data="0 1000"/>', '<v data="3500 5000"/><x data="700 1000"/>')
        folder = Path(self.temp.name) / "cells"
        build_client(folder, basemaps=False)
        (folder / "Xml/PRO/Project/project0_261_05.xml").write_text(text, encoding="utf-8")
        base = ed.load(folder, "0.261.5").item("engine/rpmLimiter/targetBase")
        self.assertEqual((base.default_cells, base.default_axes["x"], base.default), ([3500, 5000], [700, 1000], "4000"))


if __name__ == "__main__":
    unittest.main()
