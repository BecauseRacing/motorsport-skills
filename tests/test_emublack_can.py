"""Tests for emublack_can.py on synthetic definitions and projects (no vendor data)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-black/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emublack_can as tool  # noqa: E402
import emublack_defs as ed  # noqa: E402

V3_SYMBOLS = """
      <symbol name="canBusSpeed" storage="ubyte" type="paramList" divider="1" default="1" min="0" max="3"/>
      <symbol name="canBusTerminator" storage="ubyte:1" type="bool" divider="1" default="1" min="0" max="1"/>
      <symbol name="canBusSendEMUDataOverCAN" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="canFrame600" storage="word" type="value" radix="16" divider="1" default="1536" min="0" max="2047"/>
      <symbol name="canBusDashType" storage="ubyte" type="paramList:canBUSDash" divider="1" default="0" min="0" max="63"/>
      <symbol name="rx8EmulatePowerSteering" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="pmuAnalogImport" storage="ubyte:2" type="paramList" divider="1" default="1" min="0" max="1"/>
      <symbol name="sendEcumasterDataToBTModule" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="extPortDeviceID" storage="ubyte" type="paramList:extensionPortDevice" divider="1" default="0" min="0" max="4"/>
      <symbol name="csbEnable" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="csbType" storage="ubyte:2" type="paramList" divider="1" default="0" min="0" max="1"/>
      <symbol name="spEnable" storage="ubyte" type="paramList:keypadID" divider="1" default="0" min="0" max="31"/>
      <symbol name="pmuKeyboardEnable" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="enableDBWCANControl" storage="ubyte:1" type="bool" divider="1" default="0" min="0" max="1"/>
      <symbol name="dbwCANControlID" storage="word" type="value" radix="16" divider="1" default="1639" min="0" max="2047"/>
      <symbol name="vssSource" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="6"/>
      <symbol name="brakeInput" storage="ubyte" type="paramList:switches" divider="1" default="0" min="0" max="255"/>
      <symbol name="dbwMode" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="3"/>
      <symbol name="ewgOutput" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="1"/>
      <symbol name="oxygenSensorType" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="7"/>
      <paramlist name="dbwMode"><list name="Disable" value="0"/><list name="Use DUAL H-BRIDGE CAN" value="2"/></paramlist>
      <paramlist name="ewgOutput"><list name="Use H-Bridge 2" value="0"/><list name="Use CAN BUS" value="1"/></paramlist>
      <paramlist name="oxygenSensorType"><list name="Bosch LSU 4.9" value="0"/>
        <list name="ECUMASTER LAMBDA to CAN (id 0x664)" value="4"/></paramlist>
      <paramlist name="canBusSpeed"><list name="1 Mbps" value="0"/><list name="500 Kbps" value="1"/></paramlist>
      <paramlist name="canBUSDash"><list name="None" value="0"/><list name="Mazda RX8" value="12"/>
        <list name="Lotus Elise S3" value="44"/><list name="Subaru GH" value="53"/><list name="Nobody's Car" value="9"/></paramlist>
      <paramlist name="pmuAnalogImport"><list name="Disable" value="0"/><list name="Analog 9-16 (0x66b)" value="1"/>
        <list name="Analog 1-8 (0x66a)" value="2"/></paramlist>
      <paramlist name="extensionPortDevice"><list name="None" value="0"/><list name="CAN-Bus" value="4"/>
        <list name="AIM Dashboard" value="1"/></paramlist>
      <paramlist name="csbType"><list name="CSB V1 0x666" value="0"/><list name="CSB V3 0x640" value="1"/></paramlist>
      <paramlist name="keypadID"><list name="Disable" value="0"/>
        <list name="Keypad CAN ID 0x195, 0x615, 0x0 (CANOpen node 0x15)" value="21"/></paramlist>
      <paramlist name="vssSource"><list name="None" value="0"/><list name="Ecumaster GPS (base ID 0x400)" value="4"/>
        <list name="Ecumaster GPS (base ID 0x646)" value="5"/></paramlist>
      <paramlist name="switches"><list name="None" value="0"/><list name="CAN switch 3" value="52"/></paramlist>
"""

V3_TABLES = '<symbol name="userCANStream" storage="ubyte" width="315" height="1" divider="1" min="0" max="255" bins="1" default="0"/>'

V3_MENU = """
    <item name="CAN, Serial">
      <paramblock name="CAN setup">
        <param name="CAN-Bus speed" variable="canBusSpeed"/>
        <param name="Enable terminator 120Ohm" variable="canBusTerminator"/>
        <param name="Send EMU stream over CAN-Bus" variable="canBusSendEMUDataOverCAN"/>
        <param name="EMU stream base ID(HEX)" variable="canFrame600"/>
        <param name="CAN-Bus stream" variable="canBusDashType"/>
        <param name="Mazda RX8 emulate power steering" variable="rx8EmulatePowerSteering"/>
        <param name="PMU analogs import" variable="pmuAnalogImport"/>
        <param name="Send data to BTCAN module" variable="sendEcumasterDataToBTModule"/>
        <rule arg1="CAN-Bus stream" cond1="neq" arg2="12" action="disable" atrgt1="Mazda RX8 emulate power steering"/>
      </paramblock>
      <paramblock name="Serial"><param name="Device" variable="extPortDeviceID"/></paramblock>
      <item name="CAN switch board">
        <paramblock name="Configuration">
          <param name="Enable" variable="csbEnable"/><param name="CSB Type" variable="csbType"/>
        </paramblock>
      </item>
      <item name="CAN keypad"><paramblock name="Keypad"><param name="Enable" variable="spEnable"/></paramblock></item>
      <item name="PMU keyboard"><paramblock name="Keyboard"><param name="Enable" variable="pmuKeyboardEnable"/></paramblock></item>
    </item>
    <item name="DBW"><paramblock name="Parameters">
      <param name="Enable CAN control" variable="enableDBWCANControl"/><param name="CAN ID(hex)" variable="dbwCANControlID"/>
    </paramblock></item>
    <item name="Sensors and inputs"><paramblock name="VSS">
      <param name="Speed source" variable="vssSource"/><param name="Brake input" variable="brakeInput"/>
      <param name="DBW Mode" variable="dbwMode"/><param name="EWG output" variable="ewgOutput"/>
      <param name="Sensor type" variable="oxygenSensorType"/>
    </paramblock></item>
"""


def v3_definition() -> str:
    return (f'<?xml version="1.0"?><project><memorymap><variables>{V3_SYMBOLS}</variables>'
            f"<tables>{V3_TABLES}</tables></memorymap><configuration>{V3_MENU}</configuration></project>")


def classic_definition() -> str:
    frames = "".join(f'<symbol name="canFrame{600 + i}" storage="word" type="value" divider="1" default="{1536 + i}" '
                     f'min="0" max="2047"/>' for i in range(7))
    menu = "".join(f'<param name="ID 0x{0x600 + i:X}" variable="canFrame{600 + i}"/>' for i in range(7))
    return f"""<?xml version="1.0"?><project><memorymap><variables>
      <symbol name="extPortDeviceID" storage="ubyte" type="paramList:extensionPortDevice" divider="1" default="0" min="0" max="6"/>
      <symbol name="canBusSendEMUDataOverCAN" storage="ubyte" type="value" divider="1" default="0" min="0" max="1"/>
      {frames}
      <paramlist name="extensionPortDevice"><list name="None" value="0"/><list name="CAN-Bus" value="4"/>
        <list name="AIM Dashboard" value="1"/></paramlist>
    </variables><tables/></memorymap><configuration>
      <item name="Ext. port"><paramblock name="General"><param name="Device" variable="extPortDeviceID"/>
        <param name="Send EMU data over CAN-Bus" variable="canBusSendEMUDataOverCAN"/></paramblock>
        <paramblock name="EMU CAN Data">{menu}</paramblock></item>
    </configuration></project>"""


def build_client(folder: Path) -> Path:
    project = folder / "XML" / "Project"
    project.mkdir(parents=True)
    (project / "version3_057.xml").write_text(v3_definition(), encoding="utf-8")
    (project / "version1_227.xml").write_text(classic_definition(), encoding="utf-8")
    return folder


def v3_project(**values) -> str:
    stream = values.pop("_stream", None)
    base = {"canBusSpeed": 1, "canBusTerminator": 1, "canBusSendEMUDataOverCAN": 0, "canFrame600": 1536,
            "canBusDashType": 0, "rx8EmulatePowerSteering": 0, "pmuAnalogImport": 1,
            "sendEcumasterDataToBTModule": 0, "extPortDeviceID": 0, "csbEnable": 0, "csbType": 0, "spEnable": 0,
            "pmuKeyboardEnable": 0, "enableDBWCANControl": 0, "dbwCANControlID": 1639, "vssSource": 0,
            "brakeInput": 0, "dbwMode": 0, "ewgOutput": 0, "oxygenSensorType": 0}
    base.update(values)
    syms = "".join(f'<symbol name="{k}" value="{v}" storage="ubyte" type="paramList"/>' for k, v in base.items())
    data = " ".join(f"{b:X}" for b in (stream or bytes(315)))
    return (f'<?xml version="1.0"?><project version="3.057"><variables>{syms}</variables><tables>'
            f'<symbol name="userCANStream" storage="ubyte" width="315" height="1" data="{data} "/></tables></project>')


def classic_project(on: int, device: int, ids=None) -> str:
    ids = ids or [1536 + i for i in range(7)]
    syms = (f'<symbol name="extPortDeviceID" value="{device}" storage="ubyte" type="paramList"/>'
            f'<symbol name="canBusSendEMUDataOverCAN" value="{on}" storage="ubyte" type="value"/>'
            + "".join(f'<symbol name="canFrame{600 + i}" value="{v}" storage="word" type="value"/>'
                      for i, v in enumerate(ids)))
    return f'<?xml version="1.0"?><project version="1.227"><variables>{syms}</variables></project>'


def run_tool(*args: str, stdin: str = "") -> tuple:
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != ed.ENV}
    with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(out), mock.patch.object(sys, "stdin", io.StringIO(stdin)):
        code = tool.main(list(args))
    return code, out.getvalue()


class Case(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        for cache in ("_INDEX", "_DEFS", "_NAMES", "_LOGS"):
            getattr(ed, cache, {}).clear()
        self.client = str(build_client(self.dir / "client"))

    def write(self, name: str, text: str) -> str:
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    def project(self, name: str = "a.emub3", **values) -> str:
        return self.write(name, v3_project(**values))


class DecodeTest(Case):
    def test_help_example_runs(self):
        source = (SCRIPTS / "emublack_can.py").read_text(encoding="utf-8")
        example = re.search(r'epilog="example: emublack_can\.py (decode [^;"]*);', source)
        self.assertIsNotNone(example)
        code, out = run_tool(*shlex.split(example[1]))
        self.assertEqual(code, 0, out)
        self.assertIn("RPM", out)

    def test_first_frame_values(self):
        code, out = run_tool("decode", "600#E8030F1840010000")
        self.assertEqual(code, 0)
        self.assertIn("RPM 1000 RPM; TPS 7.5 %; IAT 24 C; MAP 320 kPa; Injector PW 0 ms", out)

    def test_signed_values_and_scaling(self):
        # base+2: VSPD 100, BARO 100, oil temp 90, oil press 8 bar (128/16), fuel press 4 bar (64/16), CLT -40
        code, out = run_tool("decode", "602#6400" "64" "5A" "80" "40" "D8FF")
        self.assertIn("VSPD 100 km/h; BARO 100 kPa; Oil Temperature 90 C; Oil Pressure 8 bar; Fuel Pressure 4 bar; "
                      "CLT -40 C", out)
        code, out = run_tool("decode", "603#F6" "28" "80" "C8" "0A00" "0B00")
        self.assertIn("Ignition Angle -5 deg; Dwell Time 2 ms; Lambda 1 lambda; Lambda Correction 100 %", out)
        self.assertIn("EGT1 10 C; EGT2 11 C", out)

    def test_voltage_and_ain(self):
        code, out = run_tool("decode", "604#0AF0" "5E02" "0000", "601#0004")
        self.assertIn("Gear 10 [outside the printed range 0..7]; ECU Temperature -16 C", out)
        self.assertIn("Battery Voltage 16.362 V", out)    # 0x025E = 606 x 0.027
        self.assertIn("AIN #1 5 V", out)

    def test_frames_on_both_sides_of_an_option(self):
        code, out = run_tool("decode", "604#0AF0" "5E02" "0000", "--line", "V3", "601#0004")
        self.assertEqual(code, 0, out)
        self.assertIn("Battery Voltage 16.362 V", out)
        self.assertIn("AIN #1 5 V", out)

    def test_classic_differs(self):
        data = "602#0000" "00" "00" "00" "20" "0000"
        code, v3 = run_tool("decode", data)
        code, classic = run_tool("decode", data, "--line", "Classic")
        self.assertIn("Fuel Pressure 2 bar", v3)
        self.assertIn("Fuel Pressure 1 bar", classic)
        code, v3 = run_tool("decode", "604#00F0")
        code, classic = run_tool("decode", "604#00F0", "--line", "Classic")
        self.assertIn("ECU Temperature -16 C", v3)
        self.assertIn("ECU Temperature 240 C [outside the printed range -40..120]", classic)
        self.assertIn("frames 0x600 to 0x604 at 10 Hz, 0x605 and base+6 at 20 Hz", classic)
        self.assertNotIn("V2 help 20 Hz", classic)
        code, out = run_tool("decode", "607#0000000000000000", "--line", "Classic")
        self.assertEqual(code, 1)           # Classic has seven frames: base+7 is not decoded
        self.assertIn("0x607 x1", out)

    def test_flags_and_dsg(self):
        code, out = run_tool("decode", "604#0000" "0000" "0104" "81" "00")
        self.assertIn("Error Flag ERR_CLT, ERR_FPR", out)
        self.assertIn("FLAGS 1 GEARCUT, BRAKE SWITCH", out)
        code, out = run_tool("decode", "604#0000" "0000" "0104" "81" "00", "--line", "Classic")
        self.assertIn("Error Flag ERR_CLT, bit 10 (not documented)", out)
        self.assertIn("FLAGS 1 GEARCUT, bit 7 (not documented)", out)
        code, out = run_tool("decode", "607#00000005" "00000000")
        self.assertIn("DSG Mode D", out)
        code, out = run_tool("decode", "607#00000035" "00000000")
        self.assertIn("DSG Mode D [high nibble 3 also set; nibble position not documented]", out)
        code, out = run_tool("decode", "606#0000" "0000" "0100" "0000" )
        self.assertIn("OUTFLAGS1 PO1", out)

    def test_base_id_and_other_ids(self):
        code, out = run_tool("decode", "640#E8030F1840010000", "600#00", "--base-id", "0x640")
        self.assertIn("base ID 0x640: 1 of 2", out)
        self.assertIn("RPM 1000 RPM", out)
        self.assertIn("0x600 x1", out)
        code, out = run_tool("decode", "00000600#00", "600#E803")
        self.assertIn("0x00000600 x1", out)       # an extended ID is never the 11-bit stream frame

    def test_short_frame_is_not_padded(self):
        code, out = run_tool("decode", "600#E803")
        self.assertIn("RPM 1000 RPM; TPS: (byte 2 not in the data)", out)

    def test_input_formats(self):
        text = ("(1.500000) can0 600#E8030F1840010000\n"
                "  can0  601   [8]  00 04 00 00 00 00 00 00\n"
                "time,id,data\n"
                "2.5,0x602,64 00 64 5A 80 40 D8 FF\n"
                "# comment\n")
        p = self.write("t.log", text)
        code, out = run_tool("decode", "--file", p)
        self.assertEqual(code, 0)
        self.assertIn("1.500000 0x600 base+0", out)
        self.assertIn("0x601 base+1 0004000000000000: AIN #1 5 V", out)
        self.assertIn("2.5 0x602 base+2", out)
        self.assertNotIn("not read", out)
        code, out = run_tool("decode", "--file", "-", stdin="600#E803\n")
        self.assertIn("RPM 1000 RPM", out)

    def test_bad_input(self):
        for args in (["decode"], ["decode", "600#E80"], ["decode", "600#00112233445566778899"], ["decode", "hello"],
                     ["decode", "600#00", "--base-id", "0x7F9"], ["decode", "600#00", "--base-id", "zz"],
                     ["decode", "--file", "/nonexistent/x.log"]):
            code, out = run_tool(*args)
            self.assertEqual(code, 2, args)
            self.assertIn("error:", out)

    def test_json(self):
        code, out = run_tool("decode", "600#E8030F1840010000", "--json")
        data = json.loads(out)
        self.assertEqual(data["frames"][0]["signals"][0]["value"], 1000)
        self.assertEqual(data["base_id"], 1536)


class DbcTest(Case):
    def test_content(self):
        code, out = run_tool("dbc")
        self.assertEqual(code, 0)
        self.assertIn("BO_ 1536 EMU_600: 8 EMU", out)
        self.assertIn(' SG_ RPM : 0|16@1+ (1,0) [0|16000] "RPM" Vector__XXX', out)
        self.assertIn(' SG_ IAT : 24|8@1- (1,0) [-40|127] "C" Vector__XXX', out)
        self.assertIn("SG_ AIN_1 : 0|16@1+ (0.0048828125,0)", out)
        self.assertIn("BO_ 1543 EMU_607: 8 EMU", out)
        self.assertIn('VAL_ 1543 DSG_Mode 2 "P" 3 "R" 4 "N" 5 "D" 6 "S" 7 "M" 15 "fault" ;', out)
        self.assertIn("SG_ ERR_FPR : 42|1@1+", out)
        self.assertEqual(out.count("BO_ "), 8)
        code, classic = run_tool("dbc", "--line", "Classic", "--base-id", "0x610")
        self.assertEqual(classic.count("BO_ "), 7)
        self.assertIn("BO_ 1552 EMU_610: 8 EMU", classic)
        self.assertIn("(0.03125,0)", classic)
        self.assertNotIn("AIN_5", classic)

    def test_output_file_rules(self):
        target = self.dir / "out.dbc"
        code, out = run_tool("dbc", "-o", str(target))
        self.assertEqual(code, 0)
        first = target.read_text()
        target.write_text("keep me")
        code, out = run_tool("dbc", "-o", str(target))
        self.assertEqual(code, 2)
        self.assertIn("never overwrites", out)
        self.assertEqual(target.read_text(), "keep me")
        code, out = run_tool("dbc", "-o", str(target), "--force")
        self.assertEqual(code, 0)
        self.assertEqual(target.read_text(), first)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir() if p.name.startswith(".dbc")), [])
        code, out = run_tool("dbc", "-o", str(self.dir), "--force")
        self.assertEqual(code, 2)

    def test_base_range(self):
        code, out = run_tool("dbc", "--base-id", "0x7F9")
        self.assertEqual(code, 2)
        self.assertIn("above 0x7FF", out)
        code, out = run_tool("dbc", "--base-id", "0x7F8")
        self.assertEqual(code, 0)
        self.assertIn("BO_ 2047 EMU_7FF", out)


class ProjectTest(Case):
    def test_project_report(self):
        p = self.project(canBusSendEMUDataOverCAN=1, canBusDashType=53, spEnable=21, extPortDeviceID=4)
        code, out = run_tool("project", p, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("V3 (by version), version 3.057, definition version3_057.xml", out)
        self.assertIn("EMU stream: ON; base ID 0x600, frames 0x600-0x607", out)
        self.assertIn("CAN, Serial / CAN setup:", out)
        self.assertIn("CAN-Bus speed [canBusSpeed] = 500 Kbps (1)", out)
        self.assertIn("CAN-Bus stream [canBusDashType] = Subaru GH (53)", out)
        self.assertIn("EMU stream base ID(HEX) [canFrame600] = 0x600 (file value 1536)", out)
        self.assertIn("Mazda RX8 emulate power steering [rx8EmulatePowerSteering] = off (0)  "
                      "(disabled: 'CAN-Bus stream' neq 12)", out)
        self.assertIn("Device [extPortDeviceID] = CAN-Bus (4)", out)
        self.assertIn("Enable [spEnable] = Keypad CAN ID 0x195, 0x615, 0x0 (CANOpen node 0x15) (21)", out)
        self.assertIn("DBW / Parameters / CAN ID(hex) [dbwCANControlID] = 0x667 (file value 1639)", out)

    def test_option_reading_from_can_elsewhere(self):
        p = self.project(brakeInput=52, vssSource=4)
        code, out = run_tool("project", p, "--client", self.client)
        self.assertIn("settings whose selected option reads from CAN or names a CAN ID:", out)
        self.assertIn("Sensors and inputs / VSS / Brake input [brakeInput] = CAN switch 3 (52)", out)
        self.assertIn("Speed source [vssSource] = Ecumaster GPS (base ID 0x400) (4)", out)

    def test_user_stream_zero_and_nonzero(self):
        code, out = run_tool("project", self.project(), "--client", self.client)
        self.assertIn("315 bytes, layout not documented, not interpreted): present, all zero", out)
        raw = bytearray(315)
        raw[1:4] = b"\x01\x43\x06"
        raw[122] = 0xFF
        p = self.write("b.emub3", v3_project(_stream=bytes(raw)))
        code, out = run_tool("project", p, "--client", self.client)
        self.assertIn("4 non-zero byte(s) as offset:value", out)
        self.assertIn("1:01 2:43 3:06 122:FF", out)

    def test_errors(self):
        code, out = run_tool("project", self.project())
        self.assertEqual(code, 2)
        self.assertIn("needs --client", out)
        enc = self.dir / "enc.emub3"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("projectemublackv3.crypted", b"\0")
        enc.write_bytes(buf.getvalue())
        for cmd in ("project", "conflicts"):
            code, out = run_tool(cmd, str(enc), "--client", self.client)
            self.assertEqual(code, 2)
            self.assertIn("encrypted", out)
            self.assertNotIn("Traceback", out)
        code, out = run_tool("project", str(self.dir / "missing.emub3"), "--client", self.client)
        self.assertEqual(code, 2)

    def test_input_not_modified(self):
        p = self.project(canBusSendEMUDataOverCAN=1)
        before = Path(p).read_bytes()
        run_tool("project", p, "--client", self.client)
        run_tool("conflicts", p, "--client", self.client)
        self.assertEqual(Path(p).read_bytes(), before)

    def test_json(self):
        code, out = run_tool("project", self.project(), "--client", self.client, "--json")
        data = json.loads(out)
        self.assertEqual(data["line"], "V3")
        self.assertTrue(any(m["variable"] == "canBusSpeed" for m in data["menu"]))

    def test_classic_project(self):
        p = self.write("c.emu", classic_project(1, 4))
        code, out = run_tool("project", p, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("EMU stream: ON; seven frame IDs (decimal fields): 0x600, 0x601", out)
        self.assertIn("ID 0x600 [canFrame600] = 1536", out)
        self.assertIn("no userCANStream table in this project (Classic has none)", out)


class ConflictTest(Case):
    def run_conflicts(self, **values):
        return run_tool("conflicts", self.project(**values), "--client", self.client)

    def test_default_project_has_no_conflict(self):
        code, out = self.run_conflicts()
        self.assertEqual(code, 0, out)
        self.assertIn("none found", out)
        self.assertIn("0x66B PMU analogs import", out)

    def test_stream_and_subaru_stream_clash(self):
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=1, canBusDashType=53)
        self.assertEqual(code, 1)
        self.assertIn("0x600-0x601: EMU stream (EMU stream base ID(HEX) (canFrame600)) and OEM stream Subaru GH", out)

    def test_stream_off_is_not_a_conflict(self):
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=0, canBusDashType=53)
        self.assertEqual(code, 0)
        self.assertIn("overlaps with a setting that is off:", out)
        self.assertIn("EMU stream is off", out)

    def test_gps_and_lotus_share_0x400(self):
        code, out = self.run_conflicts(canBusDashType=44, vssSource=4)
        self.assertEqual(code, 1)
        self.assertIn("0x400: ", out)
        self.assertIn("OEM stream Lotus Elise S3", out)
        self.assertIn("Ecumaster GPS", out)

    def test_moved_base_hits_pmu_analogs(self):
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=1, canFrame600=0x664)
        self.assertEqual(code, 1)
        self.assertIn("0x66B: EMU stream", out)
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=1, canFrame600=0x640, csbEnable=1, csbType=1)
        self.assertIn("0x640-0x642: EMU stream", out)
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=1, canFrame600=0x640, csbEnable=0, csbType=1)
        self.assertEqual(code, 0)       # the board is off: only listed as inactive

    def test_keypad_and_settings_ids(self):
        code, out = self.run_conflicts(spEnable=21, canBusSendEMUDataOverCAN=1, canFrame600=0x610)
        self.assertEqual(code, 1)
        self.assertIn("0x615: ", out)
        self.assertIn("CAN keypad node 0x15", out)
        code, out = self.run_conflicts(enableDBWCANControl=1, dbwCANControlID=0x601, canBusSendEMUDataOverCAN=1)
        self.assertEqual(code, 1)
        self.assertIn("0x601: ", out)
        self.assertIn("DBW CAN control", out)
        code, out = self.run_conflicts(sendEcumasterDataToBTModule=1, canBusSendEMUDataOverCAN=1, canFrame600=0x7DB - 7)
        self.assertEqual(code, 1)
        self.assertIn("BTCAN module", out)

    def test_gps_0x646_takes_five_ids(self):
        code, out = self.run_conflicts(vssSource=5, canBusSendEMUDataOverCAN=1, canFrame600=0x648)
        self.assertEqual(code, 1)
        self.assertIn("0x646-0x64A Ecumaster GPS", out)
        self.assertIn("0x648-0x64A: ", out)

    def test_lambda_second_frame_is_a_possible_id(self):
        code, out = self.run_conflicts(oxygenSensorType=4)
        self.assertIn("0x664 ECUMASTER LAMBDA to CAN", out)
        self.assertIn("0x665 ECUMASTER LAMBDA to CAN", out)
        self.assertIn("possible second frame (ID+1, 'Send second frame' on the module) [assumed]", out)

    def test_dual_hbridge_dbw_and_ewg(self):
        code, out = self.run_conflicts(dbwMode=2)
        self.assertIn("0x774 Dual H-Bridge: DBW Mode = Use DUAL H-BRIDGE CAN", out)
        code, out = self.run_conflicts(dbwMode=0)
        self.assertNotIn("Dual H-Bridge", out)
        code, out = self.run_conflicts(ewgOutput=1)
        self.assertIn("0x770-0x773 Dual H-Bridge stream", out)
        self.assertIn("bridge CAN ID 0x770 as the help's picture sets it [assumed]", out)

    def test_unknown_oem_stream_is_noted(self):
        code, out = self.run_conflicts(canBusDashType=9)
        self.assertEqual(code, 0)
        self.assertIn("OEM stream 'Nobody's Car': not in the script's ID table", out)

    def test_classic(self):
        code, out = run_tool("conflicts", self.write("c.emu", classic_project(1, 4, [1536, 1537, 1538, 1539, 1540, 1541, 1536])),
                             "--client", self.client)
        self.assertEqual(code, 0)       # the same label is one source: shared, not a conflict
        self.assertIn("EMU CAN Data / ID 0x600 (canFrame600)", out)
        self.assertIn("EMU CAN Data / ID 0x606 (canFrame606)", out)
        code, out = run_tool("conflicts", self.write("d.emu", classic_project(1, 1)), "--client", self.client)
        self.assertIn("extension port Device is 'AIM Dashboard'", out)
        self.assertIn("[off]", out)

    def test_id_setting_gate_matches_option_text_not_number(self):
        # gearDetectionType 2 is 'CAN BUS' in Classic but 'Calculated (Front wheels)' in V2
        gear = ('<?xml version="1.0"?><project><memorymap><variables>'
                '<symbol name="gearDetectionType" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="3"/>'
                '<symbol name="gearCANID" storage="word" type="value" radix="16" divider="1" default="301" min="0" '
                'max="2047"/><paramlist name="gearDetectionType"><list name="Calculated" value="0"/>{}</paramlist>'
                '</variables><tables/></memorymap><configuration><item name="VSS"><paramblock name="Gear">'
                '<param name="Gear detection type" variable="gearDetectionType"/>'
                '<param name="CAN ID" variable="gearCANID"/></paramblock></item></configuration></project>')
        client = self.dir / "gear"
        (client / "XML" / "Project").mkdir(parents=True)
        (client / "XML/Project/version2_075.xml").write_text(
            gear.format('<list name="Calculated (Front wheels)" value="2"/>'), encoding="utf-8")
        (client / "XML/Project/version1_227.xml").write_text(
            gear.format('<list name="CAN BUS" value="2"/>'), encoding="utf-8")
        syms = ('<symbol name="gearDetectionType" value="2" storage="ubyte" type="paramList"/>'
                '<symbol name="gearCANID" value="301" storage="word" type="value"/>')
        for name, version, active in (("g.emub", "2.075", "0 active of 1"), ("g.emu", "1.227", "1 active of 1")):
            p = self.write(name, f'<?xml version="1.0"?><project version="{version}"><variables>{syms}'
                                 f'</variables></project>')
            code, out = run_tool("conflicts", p, "--client", str(client))
            self.assertEqual(code, 0, out)
            self.assertIn(f"({active})", out)

    def test_json(self):
        code, out = self.run_conflicts(canBusSendEMUDataOverCAN=1, canBusDashType=53)
        code, js = run_tool("conflicts", self.project("j.emub3", canBusSendEMUDataOverCAN=1, canBusDashType=53),
                            "--client", self.client, "--json")
        data = json.loads(js)
        self.assertEqual(data["conflicts"][0]["kind"], "conflict")


class SourceTableTest(unittest.TestCase):
    def test_table_entries_are_well_formed(self):
        for name, (ids, ext) in tool.OEM_STREAMS.items():
            self.assertTrue(ids, name)
            for i in ids:
                self.assertLessEqual(i, 0x1FFFFFFF if ext else 0x7FF, name)
                if ext:
                    self.assertGreater(i, 0x7FF, name)

    def test_frame_layouts_fit_eight_bytes(self):
        for line in ed.LINE_NAMES:
            frames, _ = tool.frames_for(line)
            self.assertEqual(len(frames), 7 if line == "Classic" else 8)
            for sigs in frames:
                used = 0
                for s in sigs:
                    size = max(s.bits // 8, 1)
                    mask = ((1 << size) - 1) << s.byte
                    self.assertEqual(used & mask, 0, (line, s.name))
                    used |= mask
                    self.assertLessEqual(s.byte + size, 8)


class BadLineTest(Case):
    def test_one_bad_line_in_a_file_does_not_lose_the_rest(self):
        code, out = run_tool("decode", "--file", "-", stdin="600#E8030F1840010000\n1,123,zz\n")
        self.assertEqual(code, 0, out)


class InputCapTest(Case):
    def test_stdin_over_the_cap_is_refused(self):
        with mock.patch.object(tool, "MAX_INPUT", 30):
            code, out = run_tool("decode", "--file", "-", stdin="600#E8030F1840010000\n" * 3)
        self.assertEqual(code, 2, out)
        self.assertIn("-: larger than", out)
        with mock.patch.object(tool, "MAX_INPUT", 30):
            code, out = run_tool("decode", "--file", "-", stdin="600#E8030F1840010000\n")
        self.assertEqual(code, 0, out)


class BrakeSwitchTest(Case):
    def test_brake_switch_in_both_lines_and_commented_on_v3(self):
        _, v3 = run_tool("dbc", "--line", "V3")
        _, v2 = run_tool("dbc", "--line", "V2")
        for out in (v3, v2):
            self.assertIn(" SG_ BRAKE_SWITCH : 55|1@1+ (1,0) [0|1]", out)
        comment = f'CM_ SG_ 1540 BRAKE_SWITCH "{tool.BRAKE_NOTE}";'
        self.assertIn(comment, v3)
        self.assertNotIn("CM_ SG_ 1540 BRAKE_SWITCH", v2)
        self.assertEqual(tool.BRAKE_NOTE, "listed by the hardware manual and the V2 help, not by the V3 help")
        _, dec3 = run_tool("decode", "604#0000000000008000", "--line", "V3")
        _, dec2 = run_tool("decode", "604#0000000000008000", "--line", "V2")
        self.assertIn(f"BRAKE SWITCH: {tool.BRAKE_NOTE}", dec3)
        self.assertNotIn(tool.BRAKE_NOTE, dec2)


if __name__ == "__main__":
    unittest.main()


class PlanTest(unittest.TestCase):
    """plan: a build with no project yet (devices as options)."""

    def run_plan(self, *args: str) -> tuple:
        return run_tool("plan", *args)

    def test_ewg_on_a_dual_hbridge_clashes_at_the_defaults(self):
        code, out = self.run_plan("--dual-hbridge-ewg")
        self.assertEqual(code, 1, out)
        self.assertIn("0x773: Dual H-Bridge stream", out)
        self.assertIn("ECU EWG control frame (EWG output 'Use CAN BUS', ewgCANControlID default 1907 = 0x773)", out)
        self.assertIn("(a) bridge CAN Input ID 0x773, CAN ID 0x770, ECU ewgCANControlID left at 0x773", out)
        self.assertIn("(b) bridge left at CAN Input ID 0x774, ECU ewgCANControlID set to 0x774 (raw 1908)", out)
        self.assertEqual(tool.EWG_ID_DEFAULT, 0x773)

    def test_rates_ids_and_sources(self):
        code, out = self.run_plan("--pmu", "--adu", "--keypad", "0x15", "--lambda-can", "0x664", "--bt", "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertEqual(data["common_rates"], [500])
        ids = {(c["first"], c["device"]) for c in data["claims"]}
        self.assertIn((0x195, "CAN keypad node 0x15"), ids)
        self.assertIn((0x615, "CAN keypad node 0x15"), ids)
        self.assertIn((0x7DB, "BTCAN module"), ids)
        self.assertIn((0x664, "Lambda to CAN 0x664"), ids)
        self.assertTrue(all(c["source"] for c in data["claims"]))
        rates = {(r["device"], r["bus"]): r for r in data["rates"]}
        self.assertEqual(rates[("ADU", "CAN1")]["rates"], [1000])
        self.assertIsNone(rates[("PMU-16", "CAN2")]["rates"])
        code, out = self.run_plan("--egt")
        self.assertIn("EGT to CAN: rates not documented here; default not documented here", out)
        self.assertIn("left out, rates not documented here: EGT to CAN", out)

    def test_keypad_node_in_the_stream_and_bt_against_1mbps(self):
        code, out = self.run_plan("--keypad", "0x03")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"  0x603: EMU stream \(.*\) and CAN keypad node 0x03")
        self.assertNotIn("lies in the EMU stream", out)        # the collision line says it
        code, out = self.run_plan("--stream", "0x700", "--bt")
        self.assertIn("rates every device listed can use: 500 kbps", out)

    def test_a_device_given_twice_collides(self):
        code, out = self.run_plan("--keypad", "0x15", "--keypad", "0x15")
        self.assertEqual(code, 1, out)
        self.assertIn("  0x195, 0x615, 0x715: --keypad 0x15 given twice", out)
        self.assertNotIn("none found", out)
        self.assertEqual(out.count("keypad BASE = 0x180 + node"), 1)
        self.assertEqual(out.count("CAN keypad node 0x15: 500 kbps"), 1)
        code, out = self.run_plan("--lambda-can", "0x664", "--lambda-can", "0x664")
        self.assertEqual(code, 1, out)
        self.assertIn("--lambda-can 0x664 given twice: two modules on the same ID", out)
        self.assertEqual(out.count("module frame"), 1)
        code, out = self.run_plan("--lambda-can", "0x664", "--lambda-can", "0x644")
        self.assertEqual(code, 0, out)

    def test_hbridge_and_second_frame_claims_match_between_plan_and_project(self):
        a = tool.hbridge_stream_claim("x", "y")
        self.assertEqual((a.first, a.count, a.device), (tool.HBRIDGE_STREAM[0], 4, "Dual H-Bridge stream"))
        b = tool.second_frame_claim(0x664, "Lambda to CAN 0x664", "w", "s")
        self.assertEqual((b.first, b.count), (0x665, 1))
        self.assertIn("[assumed]", b.note)
        code, out = self.run_plan("--dual-hbridge-dbw", "--json")
        claims = {(c["first"], c["count"], c["device"]) for c in json.loads(out)["claims"]}
        self.assertIn((0x770, 4, "Dual H-Bridge stream"), claims)
        self.assertIn((tool.HBRIDGE_DBW_ID, 1, "ECU DBW control frame"), claims)
