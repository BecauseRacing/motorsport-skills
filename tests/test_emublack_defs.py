"""Tests for emublack_defs.py on synthetic client folders and projects (no vendor data)."""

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

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-black/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emublack_defs as ed  # noqa: E402

# A V3 definition in the layout of the vendor files: <memorymap> with structures, variables
# (paramlists among them) and tables, then the menu tree. Names follow the vendor's; values are
# made up.
DEF_V3 = """<?xml version="1.0" encoding="utf-8"?>
<project>
  <memorymap>
    <tablesSize value="100"/>
    <variableSize value="40"/>
    <structures>
      <struct name="eTmpSensorCal">
        <symbol name="index" storage="ubyte" type="value" divider="1" unit="" default="255" min="0" max="255"/>
      </struct>
    </structures>
    <variables>
      <symbol name="variablesChecksum" storage="word" type="value" radix="16" divider="1" unit="" default="0" min="0" max="65535"/>
      <symbol name="tablesChecksum" storage="word" type="value" radix="16" divider="1" unit="" default="0" min="0" max="65535"/>
      <symbol name="fuelingType" storage="ubyte" type="paramList" divider="1" unit="" default="0" min="0" max="1"/>
      <symbol name="numCylinders" storage="ubyte" type="value" divider="1" unit="" default="4" min="2" max="8"/>
      <symbol name="rpmLimit" storage="word" type="value" divider="1" unit="rpm" default="6000" min="1500" max="20000"/>
      <symbol name="primTrigPullup" storage="ubyte" type="paramList:pupdList" divider="1" unit="" default="4" min="0" max="6"/>
      <symbol name="enableBaro" storage="ubyte:1" type="bool" divider="1" unit="" default="0" min="0" max="1"/>
      <symbol name="cruiseControlEnable" storage="ubyte:1" type="bool" divider="4" unit="" default="0" min="0" max="400"/>
      <symbol name="oilTempFailSafe" storage="ubyte" type="value" divider="1" unit="°C" offset="-40" default="100" min="0" max="255"/>
      <symbol name="idleTarget" storage="word" type="value" divider="10" unit="%" default="20" min="0" max="1000"/>
      <symbol name="shiftRpm" storage="ubyte" type="value" divider="-25" unit="rpm" default="200" min="30" max="254"/>
      <symbol name="iatSensorCal" storage="eTmpSensorCal" type="struct" divider="1" unit="" default="0" min="0" max="1"/>
      <symbol name="aux1Output" storage="ubyte" type="paramList:auxOutputs" divider="1" unit="" default="0" min="0" max="8"/>
      <symbol name="fanOutput" storage="ubyte" type="paramList:auxOutputs" divider="1" unit="" default="0" min="0" max="8"/>
      <symbol name="ignCyl1" storage="ubyte" type="paramList:ignitionOutputs" divider="1" unit="" default="1" min="0" max="2"/>
      <symbol name="boostDelay" storage="ubyte" type="paramList:boostDelay" divider="1" unit="ms" default="0" min="0" max="1"/>
      <symbol name="crankRpm" storage="word" type="value" divider="1" unit="rpm" default="400" min="100" max="1000"/>
      <symbol name="stallRpm" storage="word" type="value" divider="1" unit="rpm" default="300" min="100" max="1000"/>
      <paramlist name="fuelingType" export="1">
        <list name="Speed density" value="0"/>
        <list name="Alpha-N" value="1"/>
        <list name="Alpha-N with MAP multiplication" value="2"/>
      </paramlist>
      <paramlist name="pupdList" export="1">
        <list name="None" value="0"/>
        <list name="Pullup 4K7" value="1"/>
        <list name="Pulldown 4K7" value="4"/>
      </paramlist>
      <paramlist name="auxOutputs" export="1">
        <list name="None" value="0"/>
        <list name="Aux 1 (5A, G21)" value="1"/>
        <list name="Aux 2 (5A, G13)" value="2"/>
        <list name="Ignition output 4 (10A, B16))" value="7"/>
      </paramlist>
      <paramlist name="ignitionOutputs" export="1">
        <list name="None" value="0"/>
        <list name="Ignition output 1 (15A, G8)" value="1"/>
        <list name="Ignition output 4 (15A, B14)" value="4"/>
      </paramlist>
      <paramlist name="boostDelay" export="1">
        <list name="0" value="0"/>
        <list name="20" value="1"/>
      </paramlist>
    </variables>
    <tables>
      <symbol name="mapBins" storage="word" width="3" height="1" divider="1" unit="kPa" min="0" max="600" desc="MAP" bins="1" logdep="MAP" defHex="1" default="14 32 64"/>
      <symbol name="rpmBins" storage="word" width="2" height="1" divider="1" unit="rpm" min="0" max="20000" desc="Rpm" bins="1" logdep="RPM" defHex="1" default="3E8 BB8"/>
      <symbol name="veTable" storage="u12" width="3" height="2" divider="10" unit="%" min="0" max="4000" default="400" desc="Load" xBins="mapBins" yBins="rpmBins"/>
      <symbol name="overrunFuel" offset="-100" storage="ubyte" width="3" height="1" divider="1" unit="%" min="0" max="250" default="-100" desc="Fuel" xBins="mapBins"/>
      <symbol name="tpsBinsWarmup" storage="ubyte" width="4" height="1" divider="1" unit="%" min="0" max="100" desc="TPS" bins="1" logdep="TPS" default="0 24 48 64"/>
      <symbol name="userFunctions" storage="ubyte" width="4" height="1" divider="1" unit="" min="0" max="255" desc="User" bins="1" logdep="" default="0"/>
    </tables>
  </memorymap>
  <configuration>
    <item name="Fueling" icon="fuel">
      <paramblock name="General">
        <param name="Fueling type" variable="fuelingType" color="1"/>
        <param name="Number of cylinders" variable="numCylinders" color="1"/>
        <param name="RPM Limit" variable="rpmLimit" color="1"/>
        <param name="Enable baro correction" variable="enableBaro" color="1"/>
        <param name="Baro pullup" variable="primTrigPullup" color="1"/>
        <rule arg1="Enable baro correction" cond1="eq" arg2="0" action="disable" atrgt1="Baro pullup"/>
        <rule arg1="Enable baro correction" cond1="eq" arg2="1" action="enable" atrgt1="Baro pullup"/>
      </paramblock>
      <table name="VE table" variable="veTable"/>
      <table name="Overrun fuel" variable="overrunFuel"/>
    </item>
    <item name="Engine start" icon="start">
      <paramblock name="Cranking">
        <param name="Cranking threshold" variable="crankRpm"/>
        <param name="Engine stall rev limit" variable="stallRpm"/>
        <rule arg1="Cranking threshold" arg2="Engine stall rev limit" cond1="lte" action="veto"/>
        <rule arg1="Cranking threshold" cond1="eq" arg2="9999" action="disable" atrgt10="Engine stall rev limit" atrgt2="Cranking threshold"/>
      </paramblock>
    </item>
    <item name="Outputs" icon="outputs">
      <paramblock name="Aux">
        <param name="Aux output" variable="aux1Output"/>
        <param name="Fan output" variable="fanOutput"/>
        <param name="Coil 1" variable="ignCyl1"/>
        <param name="Oil temp fail safe" variable="oilTempFailSafe"/>
        <param name="Shift RPM" variable="shiftRpm"/>
        <param name="Boost delay" variable="boostDelay"/>
      </paramblock>
      <symbol name="cruiseControlEnable" storage="ubyte:1" type="bool" divider="1" unit="" default="1" min="0" max="1"/>
      <wizard name="IAT sensor wizard" wndClass="eTemperatureWizard" wndParam1="veTable" wndParam2="iatSensorCal" wndParam3=""/>
    </item>
    <item name="Functions" icon="function">
      <function name="Fn 1"/>
    </item>
  </configuration>
</project>
"""

# The V2 definition: same names where V3 kept them, other option texts and scaling where V3 changed.
DEF_V2 = (DEF_V3.replace('<list name="Alpha-N" value="1"/>', '<list name="Alpha N old" value="1"/>')
          .replace('<symbol name="overrunFuel" offset="-100"', '<symbol name="overrunFuel"')
          .replace('min="0" max="250" default="-100" desc="Fuel"', 'min="0" max="250" default="100" desc="Fuel"')
          .replace('<symbol name="shiftRpm"', '<symbol name="oldOnlySetting" storage="ubyte" type="value" divider="1" '
                   'unit="" default="0" min="0" max="10"/>\n      <symbol name="shiftRpm"'))

LOG_V3 = """<?xml version="1.0" encoding="utf-8"?>
<log>
  <frameData>
    <bitfields name="flags1">
      <bitfield name="Was reset" value="1"> </bitfield>
      <bitfield name="Fuel cut" value="2"> </bitfield>
    </bitfields>
    <variables>
      <symbol name="frameStamp" storage="word" type="value" divider="1" unit="" group="Debug"/>
      <symbol name="RPM" storage="word" type="value" divider="1" unit="rpm" group="Basic" guid="20"/>
      <symbol name="lambdaErrorMult" storage="sbyte" type="value" offset="1" divider="200" unit="%" group="Fueling"/>
      <symbol name="flagA" storage="ubyte:1" type="paramList:yesNo" divider="1" unit="" group="Flags"/>
      <symbol name="flagB" storage="ubyte:3" type="value" divider="1" unit="" group="Flags"/>
      <symbol name="duty" storage="percent7" type="value" divider="1" unit="%" group="Flags"/>
      <symbol name="egt" storage="word:10" type="value" divider="1" unit="C" group="Flags"/>
      <symbol name="egtStatus" storage="word:3" type="value" divider="1" unit="" group="Flags"/>
      <paramlist name="injCutSrc" export="1" bitfield="1">
        <list name="None" value="0"/>
        <list name="TC" value="1"/>
        <list name="Idle" value="2"/>
        <list name="LC" value="3"/>
      </paramlist>
      <paramlist name="muxSwitch" export="1" bitfield="1">
        <list name="NONE" value="0"/>
        <list name="MUXS1" value="1"/>
      </paramlist>
      <paramlist name="yesNo" export="1">
        <list name="No" value="0"/>
        <list name="Yes" value="1"/>
      </paramlist>
    </variables>
  </frameData>
  <presets><preset name="Basic"><symbol name="RPM"/></preset></presets>
  <logGroups><group name="Basic"><item name="RPM" color="1"/></group></logGroups>
</log>
"""


def project_xml(version: str = "3.057", rpm: int = 6600, fueling: int = 0, ve: str = "190 1A4 1B8 1C2 1D6 1EA ",
                extra: str = "", tables_extra: str = "") -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<project version="{version}">
  <variables>
    <symbol name="variablesChecksum" value="27918" storage="word" type="value"/>
    <symbol name="tablesChecksum" value="10233" storage="word" type="value"/>
    <symbol name="fuelingType" value="{fueling}" storage="ubyte" type="paramList"/>
    <symbol name="numCylinders" value="4" storage="ubyte" type="value"/>
    <symbol name="rpmLimit" value="{rpm}" storage="word" type="value"/>
    <symbol name="primTrigPullup" value="4" storage="ubyte" type="paramList"/>
    <symbol name="enableBaro" value="1" storage="ubyte" type="bool"/>
    <symbol name="cruiseControlEnable" value="1" storage="ubyte" type="bool"/>
    <symbol name="oilTempFailSafe" value="100" storage="ubyte" type="value"/>
    <symbol name="idleTarget" value="20" storage="word" type="value"/>
    <symbol name="shiftRpm" value="200" storage="ubyte" type="value"/>
    <symbol name="iatSensorCal" value="0" storage="eTmpSensorCal" type="struct"/>
    <symbol name="aux1Output" value="1" storage="ubyte" type="paramList"/>
    <symbol name="fanOutput" value="0" storage="ubyte" type="paramList"/>
    <symbol name="ignCyl1" value="1" storage="ubyte" type="paramList"/>
    <symbol name="boostDelay" value="1" storage="ubyte" type="paramList"/>
    <symbol name="crankRpm" value="400" storage="word" type="value"/>
    <symbol name="stallRpm" value="300" storage="word" type="value"/>{extra}
  </variables>
  <tables>
    <symbol name="mapBins" storage="word" width="3" height="1" data="14 32 64 "/>
    <symbol name="rpmBins" storage="word" width="2" height="1" data="3E8 BB8 "/>
    <symbol name="veTable" storage="u12" width="3" height="2" data="{ve}"/>
    <symbol name="overrunFuel" storage="ubyte" width="3" height="1" data="0 -3C -64 "/>
    <symbol name="tpsBinsWarmup" storage="ubyte" width="4" height="1" data="0 24 48 64 "/>
    <symbol name="userFunctions" storage="ubyte" width="4" height="1" data="69 6E 0 0 "/>{tables_extra}
  </tables>
  <userNames>
    <userName id="0" default="Injector 1" name="Front"/>
  </userNames>
  <userFunctions ver="1">
    <function id="0" name="intake" output="3" value="0" opStartIdx="0" numOps="1" action="0" invert="0"/>
    <operator id="0" value="3900" channelIdx="20" timeOn="1" timeOff="0" flags="1" operator="5" orGroup="0"/>
  </userFunctions>
</project>
"""


def build_client(folder: Path, line: str = "V3", xml_case: str = "XML") -> Path:
    """A client program folder holding XML/Project definitions and a log definition."""
    folder.mkdir(parents=True, exist_ok=True)
    project = folder / xml_case / "Project"
    project.mkdir(parents=True)
    log = folder / xml_case / "Log"
    log.mkdir(parents=True)
    if line == "V3":
        (project / "version3_057.xml").write_text(DEF_V3, encoding="utf-8")
        (project / "version3_061.xml").write_text(DEF_V3, encoding="utf-8")
        (project / "V2").mkdir()
        (project / "V2/version2_174.xml").write_text(DEF_V2, encoding="utf-8")
        (log / "version3_061.xml").write_text(LOG_V3, encoding="utf-8")
    else:
        (project / "version2_175.xml").write_text(DEF_V2, encoding="utf-8")
        (log / "version2_175.xml").write_text(LOG_V3, encoding="utf-8")
    return folder


def encrypted_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name in ("projectemublackv3.crypted", "variables.crypted", "tables.crypted", "data.crypted"):
            z.writestr(name, b"\x00\x01")
    return buffer.getvalue()


def run_tool(main, *args: str) -> tuple:
    """(exit code, stdout + stderr) of a script's main(), with EMUBLACK_CLIENT unset."""
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != ed.ENV}
    with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(out):
        code = main(list(args))
    return code, out.getvalue()


class DefsCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.client = build_client(self.dir / "v3client")
        ed._INDEX.clear()
        ed._DEFS.clear()
        ed._NAMES.clear()
        ed._LOGS.clear()

    def write(self, name: str, text: str) -> Path:
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p


class ClientTest(DefsCase):
    def test_find_client_accepts_program_xml_and_project_folders(self):
        self.assertEqual(ed.find_client(self.client), self.client)
        self.assertEqual(ed.find_client(self.client / "XML"), self.client)
        self.assertEqual(ed.find_client(self.client / "XML/Project"), self.client)

    def test_xml_folder_case_is_ignored(self):
        other = build_client(self.dir / "lower", xml_case="xml")
        self.assertEqual(ed.find_client(other), other)
        self.assertIn("3_061", ed.definition_index([other]))

    def test_not_a_client(self):
        with self.assertRaises(ed.DefsError):
            ed.find_client(self.dir)

    def test_index_includes_v2_subfolder_and_several_clients(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        idx = ed.definition_index([self.client, v2])
        self.assertEqual(sorted(idx), ["2_174", "2_175", "3_057", "3_061"])
        self.assertEqual(ed.list_versions([self.client, v2], line="V2"), ["2.174", "2.175"])
        self.assertIn("3_061", ed.definition_index([self.client], "Log"))

    def test_env_holds_several_folders(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        with mock.patch.dict(os.environ, {ed.ENV: f"{self.client}{os.pathsep}{v2}"}):
            self.assertEqual(ed.clients_from_args(None), [self.client, v2])
        self.assertEqual(ed.clients_from_args([str(v2)]), [v2])


class VersionTest(DefsCase):
    def test_version_key_and_lines(self):
        self.assertEqual(ed.version_key("3.057"), "3_057")
        self.assertIsNone(ed.version_key("1.0"))
        self.assertIsNone(ed.version_key("0.000"))
        self.assertEqual(ed.line_of_version("1.227"), "Classic")
        self.assertEqual(ed.line_of_version("0.972"), "Classic")
        self.assertEqual(ed.line_of_version("2.175"), "V2")
        self.assertEqual(ed.line_of_suffix("a.EMUB3"), "V3")
        self.assertEqual(ed.line_of_suffix(".emub"), "V2")     # a bare suffix, as explain --line passes it
        self.assertEqual(ed.line_of_suffix(".EMU"), "Classic")
        self.assertEqual(ed.line_of_suffix("notes.txt"), "")

    def test_exact_and_nearest(self):
        key, path, notes = ed.pick_definition([self.client], "3.057")
        self.assertEqual((key, notes), ("3_057", []))
        key, path, notes = ed.pick_definition([self.client], "3.060")
        self.assertEqual(key, "3_061")
        self.assertIn("nearest of the same line", notes[0])
        key, _, notes = ed.pick_definition([self.client], "2.100")
        self.assertEqual(key, "2_174")
        with self.assertRaises(ed.DefsError):
            ed.pick_definition([self.client], "1.100")

    def test_placeholder_version_is_guessed_by_symbols(self):
        key, _, notes = ed.pick_definition([self.client], "1.0", ["oldOnlySetting", "rpmLimit"], "x.emub")
        self.assertEqual(key, "2_174")
        self.assertIn("guess", notes[0])
        key, _, notes = ed.pick_definition([self.client], "0.000", None, "x.emub3")
        self.assertEqual(key, "3_061")
        self.assertIn("guess", notes[0])


class DefinitionTest(DefsCase):
    def defs(self) -> ed.Defs:
        return ed.load_definition(ed.definition_index([self.client])["3_061"])

    def test_paramlist_binding_both_forms(self):
        d = self.defs()
        self.assertEqual(d.option_text(d.symbol("fuelingType"), 1), "Alpha-N")
        self.assertEqual(d.option_text(d.symbol("primTrigPullup"), 4), "Pulldown 4K7")
        self.assertEqual(d.option_value(d.symbol("primTrigPullup"), "pullup  4k7"), 1)
        self.assertIsNone(d.option_text(d.symbol("primTrigPullup"), 2))

    def test_menu_names_and_find(self):
        d = self.defs()
        self.assertEqual(d.menu_path("rpmLimit"), "Fueling / General / RPM Limit")
        self.assertEqual(d.menu_path("veTable"), "Fueling / VE table")
        self.assertEqual([s.name for s in d.find("RPM limit")], ["rpmLimit"])
        self.assertEqual([s.name for s in d.find("Fueling / VE table")], ["veTable"])
        self.assertIn("rpmBins", [s.name for s in d.find("*Bins")])
        self.assertEqual(d.wizards_for("iatSensorCal")[0].name, "IAT sensor wizard")

    def test_scaling(self):
        d = self.defs()
        ve, shift, oil, idle = d.symbol("veTable"), d.symbol("shiftRpm"), d.symbol("oilTempFailSafe"), d.symbol("idleTarget")
        self.assertEqual(ve.display(428), 42.8)
        self.assertEqual(ve.to_file(42.8), (428, 42.8))
        self.assertEqual(shift.display(200), 5000)          # negative divider multiplies
        self.assertEqual(shift.file_for(5000), 200)
        self.assertEqual(oil.display(100), 100)              # offset does not enter the display
        self.assertEqual(oil.file_range(), (-40, 215))
        self.assertEqual(idle.text_of(idle.default_values()[0]), "2.0")
        self.assertEqual(d.symbol("overrunFuel").file_range(), (-100, 150))
        self.assertEqual(d.symbol("enableBaro").storage_range(), (0, 1))
        self.assertEqual(d.symbol("veTable").storage_range(), (0, 4095))

    def test_defaults_list_is_hex_single_is_decimal(self):
        d = self.defs()
        self.assertEqual(d.symbol("tpsBinsWarmup").default_values(), [0, 36, 72, 100])
        self.assertEqual(d.symbol("veTable").default_values(), [400] * 6)
        self.assertEqual(d.symbol("mapBins").default_values(), [20, 50, 100])
        self.assertEqual(d.symbol("overrunFuel").default_values(), [-100] * 3)

    def test_duplicate_in_menu_tree_is_kept_aside(self):
        d = self.defs()
        self.assertEqual(d.symbol("cruiseControlEnable").divider, 4)
        self.assertEqual(d.duplicates["cruiseControlEnable"], ["default", "divider", "max"])
        self.assertEqual(d.alternates["cruiseControlEnable"][0].divider, 1)

    def test_rules(self):
        d = self.defs()
        states = d.rule_states({"enableBaro": 0, "primTrigPullup": 4})
        self.assertEqual(states["primTrigPullup"][0], "disabled")
        self.assertNotIn("primTrigPullup", d.rule_states({"enableBaro": 1}))
        veto = [r for r in d.rules_for("crankRpm") if r.action == "veto"][0]
        self.assertFalse(d.rule_holds(veto, {"crankRpm": 400, "stallRpm": 300}))
        self.assertTrue(d.rule_holds(veto, {"crankRpm": 300, "stallRpm": 400}))
        two = [r for r in d.rules_for("crankRpm") if r.action == "disable"][0]
        self.assertEqual(two.targets, ["Cranking threshold", "Engine stall rev limit"])   # atrgt2 before atrgt10


class LogDefinitionTest(DefsCase):
    def test_channels_in_frame_order_and_layout(self):
        ld = ed.load_log_definition(ed.definition_index([self.client], "Log")["3_061"])
        self.assertEqual([c.name for c in ld.channels][:3], ["frameStamp", "RPM", "lambdaErrorMult"])
        self.assertEqual(ld.paramlist_of(ld.channel("flagA")).text(1), "Yes")
        self.assertEqual(ld.bitfields["flags1"], [("Was reset", 1), ("Fuel cut", 2)])
        self.assertEqual(ld.presets["Basic"], ["RPM"])
        fields, size = ed.frame_layout(ld.channels)
        where = {c.name: (off, bit, bits) for c, off, bit, bits in fields}
        self.assertEqual(where["flagA"], (5, 0, 1))
        self.assertEqual(where["flagB"], (5, 1, 3))
        self.assertEqual(where["duty"], (6, 0, 7))   # 7 more bits do not fit the byte of flagA/flagB
        self.assertEqual(where["egt"], (7, 0, 10))
        self.assertEqual(where["egtStatus"], (7, 10, 3))
        self.assertEqual(size, 9)
        cut = ld.paramlists["injCutSrc"]
        self.assertEqual(cut.text(5), "TC + LC")
        self.assertEqual(cut.text(0), "None")
        self.assertEqual(cut.text(9), "TC + unknown bits 0x8")
        self.assertTrue(cut.bit_rule.startswith("documented"))
        self.assertTrue(ld.paramlists["muxSwitch"].bit_rule.startswith("assumed"))
        ch = ld.channel("lambdaErrorMult")
        self.assertAlmostEqual(ch.display(-14), 0.93)
        self.assertAlmostEqual(ch.display_alt(-14), -0.065)
        self.assertFalse(ch.offset_settled)


class ProjectTest(DefsCase):
    def test_parse_values_tables_and_spans(self):
        p = ed.open_project(self.write("a.emub3", project_xml()))
        self.assertEqual((p.version, p.line), ("3.057", "V3"))
        self.assertEqual(p.raw("rpmLimit"), 6600)
        self.assertEqual(p.tables["overrunFuel"].values, [0, -60, -100])
        self.assertEqual(p.tables["veTable"].rows(), [[400, 420, 440], [450, 470, 490]])
        a, b = p.variables["rpmLimit"].span
        self.assertEqual(p.xml[a:b], b"6600")
        self.assertEqual(p.user_names()[0]["name"], "Front")
        self.assertEqual(p.user_functions()[0][0]["name"], "intake")

    def test_encrypted_zip_lists_members(self):
        f = self.dir / "enc.emub3"
        f.write_bytes(encrypted_zip())
        with self.assertRaises(ed.EncryptedError) as cm:
            ed.open_project(f)
        self.assertIn("encrypted, cannot be read", str(cm.exception))
        self.assertIn("data.crypted", str(cm.exception))

    def test_binary_and_malformed(self):
        f = self.dir / "bin.emub"
        f.write_bytes(b"\x93\x00\x11garbage")
        with self.assertRaises(ed.EncryptedError):
            ed.open_project(f)
        with self.assertRaises(ed.ProjectError):
            ed.open_project(self.write("bad.emub3", project_xml(ve="1 2 ZZ 4 5 6 ")))
        with self.assertRaises(ed.ProjectError):
            ed.open_project(self.write("cut.emub3", project_xml()[:300]))
        with self.assertRaises(ed.ProjectError):
            ed.open_project(self.dir / "missing.emub3")

    def test_defs_for_without_client(self):
        p = ed.open_project(self.write("a.emub3", project_xml()))
        defs, notes = ed.defs_for([], p)
        self.assertIsNone(defs)
        self.assertIn("no client folder", notes[0])

    def test_hex_words(self):
        self.assertEqual(ed.parse_hex_words("-1E A 3E8 ", "x"), [-30, 10, 1000])
        self.assertEqual([ed.format_hex_word(v) for v in (-50, 1000, 0)], ["-32", "3E8", "0"])



class ImprovementTest(unittest.TestCase):
    """Bounds readings, variable-and-table names, AFR/lambda tables, help-only masks, guess ranges."""

    def sym(self, **kw) -> ed.Symbol:
        base = dict(name="x", kind="variable", storage="ubyte", type="value")
        base.update(kw)
        return ed.Symbol(**base)

    def test_bounds_readings(self):
        plain = self.sym(minimum=0, maximum=100)
        self.assertEqual((plain.file_range(), plain.bounds_uncertain()), ((0, 100), ""))
        over = self.sym(offset=-100, minimum=0, maximum=100)          # overrunFuel: reading A, certain
        self.assertEqual((over.file_range(), over.bounds_uncertain()), ((-100, 0), ""))
        fail = self.sym(offset=-40, minimum=-40, maximum=250)         # customTemperatureFailSafe1: uncertain
        self.assertIn("bounds uncertain", fail.bounds_uncertain())
        self.assertIn("neither reading fits the storage", fail.bounds_uncertain())
        self.assertEqual(fail.file_range(), (-40, 215))
        boost = self.sym(kind="table", divider=-2, offset=50, minimum=0, maximum=600)   # both readings agree
        self.assertEqual((boost.file_range(), boost.bounds_uncertain()), ((50, 305), ""))

    def test_name_is_a_variable_and_a_table(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "version2_081.xml"
            f.write_text('<project><memorymap><variables><symbol name="dummy" storage="word" type="value" '
                         'divider="1" min="0" max="1"/></variables><tables><symbol name="dummy" storage="word" '
                         'width="2" height="1" divider="1" min="0" max="100"/></tables></memorymap></project>')
            defs = ed.Defs(f)
            pf = Path(d) / "p.emub"
            pf.write_text('<project version="2.081"><variables><symbol name="dummy" value="0" storage="word" '
                          'type="value"/></variables><tables><symbol name="dummy" storage="word" width="2" '
                          'height="1" data="1E 28 "/></tables></project>')
            p = ed.open_project(pf)
        self.assertEqual(defs.symbol("dummy", "variable").kind, "variable")
        self.assertEqual(defs.symbol("dummy", "table").kind, "table")
        self.assertEqual((p.duplicates, p.raw("dummy"), p.tables["dummy"].values), ([], 0, [30, 40]))
        self.assertEqual(p.symbols(), ["dummy"])

    def test_afr_table_follows_the_fuel_strategy(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "version1_168.xml"
            f.write_text('<project><memorymap><variables><symbol name="fuelStrategy" storage="ubyte" '
                         'type="paramList:fuelStrategy" divider="1"/><paramlist name="fuelStrategy">'
                         '<list name="Basic (AFR)" value="0"/><list name="Basic (Lambda)" value="1"/></paramlist>'
                         '</variables><tables><symbol name="afrTable" storage="ubyte" width="2" height="1" '
                         'divider="10" min="50" max="200"/></tables></memorymap><configuration><item name="F">'
                         '<table name="AFR/Lambda #1" variable="afrTable" wndClass="eTable3DWithLoadAFR" '
                         'wndParam1="fuelStrategy"/></item></configuration></project>')
            defs = ed.Defs(f)
        s = defs.symbol("afrTable")
        lam, note = defs.table_scale(s, {"fuelStrategy": 1}, [90, 85])
        self.assertEqual((lam.display(90), lam.unit), (0.9, "λ"))
        self.assertIn("lambda x 100", note)
        afr, note = defs.table_scale(s, {"fuelStrategy": 0}, [90, 85])
        self.assertEqual(afr.display(147), 14.7)
        self.assertIn("looks like lambda x 100", note)
        afr, note = defs.table_scale(s, {"fuelStrategy": 0}, [147, 130])
        self.assertNotIn("looks like", note)
        _, note = defs.table_scale(s, {}, [90, 85])
        self.assertIn("not stored", note)

    def test_help_only_masks_on_v3_lists_only(self):
        log = ('<log><frameData><variables><symbol name="ignError" storage="ubyte" type="paramList:ignError"/>'
               '</variables></frameData><paramlist name="ignError" bitfield="{bf}"><list name="NO ERROR" value="0"/>'
               '<list name="TOOTH OUT OF RANGE" value="1"/></paramlist>'
               '<paramlist name="injCutSrc" bitfield="1"><list name="Overrun" value="14"/></paramlist>'
               '<paramlist name="sparkCutSrc" bitfield="1"><list name="Overrun" value="10"/></paramlist></log>')
        with tempfile.TemporaryDirectory() as d:
            v3, v2 = Path(d) / "version3_061.xml", Path(d) / "version2_175.xml"
            v3.write_text(log.format(bf="1"))
            v2.write_text(log.format(bf="0"))
            l3, l2 = ed.load_log_definition(v3), ed.load_log_definition(v2)
        pl = l3.paramlists["ignError"]
        self.assertEqual(pl.text(5), "TOOTH OUT OF RANGE + CAM SYNC ERROR (per help, not in the definition)")
        self.assertEqual(l2.paramlists["ignError"].text(5), None)       # V2: a plain list, 5 is not an option
        self.assertEqual(l3.paramlists["injCutSrc"].text(8192), "Overrun")
        self.assertEqual(l3.paramlists["sparkCutSrc"].text(512), "Overrun")
        self.assertEqual(l3.paramlists["sparkCutSrc"].text(8192), "unknown bits 0x2000")

    def test_empty_project_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "e.emub3"
            f.write_bytes(b"")
            with self.assertRaisesRegex(ed.ProjectError, "empty file"):
                ed.open_project(f)

    def test_ranges_text(self):
        self.assertEqual(ed.ranges_text(["2_108", "2_109", "2_110", "2_175", "3_000"]), "2.108 to 2.110, 2.175, 3.000")
        self.assertEqual(ed.ranges_text([]), "")

    def test_scripts_do_not_write_bytecode(self):
        """Each script switches bytecode writing off before it imports emublack_defs; run as a script
        nothing is cached next to it."""
        import subprocess
        for module in ("emublack_project", "emublack_can", "emublack_log", "emublack_basemap"):
            text = (SCRIPTS / f"{module}.py").read_text(encoding="utf-8")
            self.assertLess(text.index("sys.dont_write_bytecode = True"), text.index("import emublack_defs"))
            with tempfile.TemporaryDirectory() as d:
                out = subprocess.run([sys.executable, "-X", f"pycache_prefix={d}", str(SCRIPTS / f"{module}.py"),
                                      "--help"], capture_output=True, text=True)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertEqual(list(Path(d).rglob("emublack_*.pyc")), [], module)


class ReviewFixTest(unittest.TestCase):
    def test_default_that_overflows(self):
        for text in ("inf", "1e999", "-1e999"):
            s = ed.Symbol(name="x", kind="variable", storage="ubyte", type="value", default=text)
            self.assertEqual(s.default_values(), [])

    def parser(self, exc: BaseException):
        import argparse

        def build():
            p = argparse.ArgumentParser()

            def func(args):
                raise exc
            p.set_defaults(func=func)
            return p
        return build

    def test_ctrl_c_returns_130_quietly(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ed.run_main(self.parser(KeyboardInterrupt()), []), 130)
        self.assertEqual(err.getvalue(), "")

    def test_broken_pipe_when_stdout_has_no_file(self):
        with contextlib.redirect_stdout(io.StringIO()):   # fileno() raises
            self.assertEqual(ed.run_main(self.parser(BrokenPipeError()), []), 0)

    def test_paramlist_text_and_set_names(self):
        pl = ed.Paramlist("p", [ed.Option(1, "A"), ed.Option(2, "B")], bitfield=True)
        self.assertEqual((pl.text(0), pl.text(3), pl.text(9)), ("none set", "A + B", "A + unknown bits 0x8"))
        self.assertEqual(pl.set_names(0), [])

    def test_encrypted_error_lists_members(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.emub"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("tables.crypted", b"x")
            p.write_bytes(buf.getvalue())
            with self.assertRaises(ed.EncryptedError) as cm:
                ed.open_project(p)
            self.assertEqual(cm.exception.members, ["tables.crypted"])

    def test_project_files(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "maps/sub").mkdir(parents=True)
            (base / "other").mkdir()
            for name in ("maps/a.emub", "maps/sub/b.EMU", "maps/notes.txt", "other/c.emub3"):
                (base / name).write_text("x")
            (base / "maps/link").symlink_to(base / "other", target_is_directory=True)
            self.assertEqual([p.relative_to(base).as_posix() for p in ed.project_files(base / "maps")],
                             ["maps/a.emub", "maps/sub/b.EMU"])
            self.assertEqual(ed.project_files(base / "other/c.emub3"), [base / "other/c.emub3"])
            with self.assertRaisesRegex(ed.ToolError, "none: no such folder or file \\(--maps\\)"):
                ed.project_files(base / "none")
            with mock.patch.object(ed, "MAX_PROJECT_FILES", 1), self.assertRaisesRegex(ed.ToolError, "more than 1"):
                ed.project_files(base / "maps")

    def test_line_keys(self):
        with tempfile.TemporaryDirectory() as d:
            ed._INDEX.clear()
            client = build_client(Path(d) / "c", "V2")
            keys = ed.line_keys([client], "Project", "V2")
            self.assertTrue(keys)
            self.assertEqual(keys, sorted(keys, key=ed.key_tuple))
            self.assertEqual(ed.line_keys([client], "Project", "V3"), [])


if __name__ == "__main__":
    unittest.main()
