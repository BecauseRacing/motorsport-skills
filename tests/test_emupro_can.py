"""Tests for emupro_can.py on a synthetic client definition, synthetic projects and a synthetic DBC.

Nothing is copied from vendor files: the definition below only has the layout the loader reads
(struct and list names the script looks up are kept, the texts are made up).
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-pro/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emupro_can as tool  # noqa: E402
import emupro_defs as ed  # noqa: E402
import emupro_project as ptool  # noqa: E402
from test_emupro_defs import MANIFEST, basemap_bytes, build_client, run_tool, zip_project  # noqa: E402

DEFINITION = """<?xml version="1.0" encoding="utf-8"?>
<project>
  <family value="261" />
  <help value="261" />
  <configuration>
    <scope name="Communication" id="communication">
      <group name="Stream A">
        <variable name="On" id="emuBlackStreamEnable" type="bool" default="0"/>
        <variable name="Bus" id="emuBlackStreamCanBus" type="eCanBusOrBoth" default="0"/>
        <variable name="Base" id="emuBlackStreamBaseID" type="u16" radix="16" default="1536" min="64" max="2040"/>
        <control> emuBlackStreamEnable: emuBlackStreamCanBus emuBlackStreamBaseID </control>
      </group>
      <group name="Stream B">
        <variable name="On" id="emuBtCanStreamEnable" type="bool" default="0"/>
        <variable name="Bus" id="emuBtCanStreamCanBus" type="eCanBus" default="1"/>
        <variable name="Base" id="emuBtCanStreamBaseID" type="u16" radix="16" default="2011"/>
        <control> emuBtCanStreamEnable: emuBtCanStreamCanBus emuBtCanStreamBaseID</control>
      </group>
      <scope name="CAN 2" id="can2">
        <variable name="Termination" id="terminationRes" type="bool" default="1"/>
        <variable name="Speed" id="busSpeed" type="eCanBusSpeed" default="1"/>
      </scope>
      <scope name="Pair link" id="sentOverCAN" ruleEvaluation="showNotHidden">
        <variable name="Pair A" id="sent12Enable" type="bool" default="0"/>
        <variable name="Pair B" id="sent34Enable" type="bool" default="0"/>
        <variable name="Bus" id="canChannel" type="eCanBus" default="0"/>
        <variable name="Pair A ID" id="canFrameIdSent12" type="u16" radix="16" default="4"/>
        <variable name="Pair B ID" id="canFrameIdSent34" type="u16" radix="16" default="5"/>
        <variable name="Box base" id="canDriverOutBaseId" type="u16" radix="16" default="1776"/>
        <control> sent12Enable: canChannel canFrameIdSent12 canDriverOutBaseId </control>
        <control> sent34Enable: canChannel canFrameIdSent34 canDriverOutBaseId </control>
      </scope>
      <scope name="Board" id="gpsToCan">
        <variable name="On" id="enable" type="bool"/>
        <variable name="Bus" id="canBus" type="eCanBus"/>
        <variable name="Base" id="baseCanID" type="u16" radix="16" default="1024"/>
        <variable name="Fast" id="useHRIMU" type="bool" default="0">
          <variable name="Fast base" id="hrIMUCanID" type="u16" radix="16" default="1032"/>
        </variable>
        <control> enable: canBus baseCanID useHRIMU </control>
      </scope>
    </scope>
  </configuration>
  <structures>
    <struct name="eCanbusTransmitFrame">
      <variable id="canbusID" type="u32"/>
      <variable id="dlc" type="u8" default="8"/>
      <variable id="frequency" type="u8" default="10"/>
      <variable id="canifChannel" type="eCanBus" default="0"/>
      <variable id="triggerChannel" type="channel" default="2"/>
      <variable id="triggerEdge" type="eEdge" default="1"/>
      <variable id="endian" type="eCanbusDataEndian" default="1"/>
      <variable id="formats" type="u8" default="7" count="8"/>
      <variable id="channels" type="channel" default="2" count="8"/>
      <variable id="multipliers" type="u16" default="1" count="8"/>
    </struct>
    <struct name="eCanbusReceiveFrame">
      <variable id="canbusID" type="u32" default="0" radix="16"/>
      <variable id="timeout" type="u16" divider="100" default="100"/>
      <variable id="numSubFrames" type="u8" default="0"/>
      <variable id="type" type="eCanbusReceiveFrameType" default="0"/>
    </struct>
    <struct name="eCanbusReceiveSubFrame">
      <variable id="muxValue" type="u16" default="0" radix="16"/>
    </struct>
    <struct name="eCanbusReceiveChannel">
      <variable id="defaultValue" type="s32a2" default="0"/>
      <variable id="timeoutValue" type="s32a2" default="0"/>
      <variable id="format" type="u8" default="0" min="0" max="2"/>
      <variable id="isFloat" type="u8" default="0" min="0" max="1"/>
      <variable id="bitCountMinus1" type="u8" default="0" min="0" max="31"/>
      <variable id="isLittleEndian" type="u8" default="0" min="0" max="1"/>
      <variable id="holdPrevious" type="u8" default="0" min="0" max="1"/>
      <variable id="startBit" type="u8" default="0" min="0" max="63"/>
      <variable id="isCustom" type="u8" default="0" min="0" max="1"/>
    </struct>
  </structures>
  <paramlists>
    <paramlist name="eCanBus"><item value="0" name="Bus one"/><item value="1" name="Bus two"/></paramlist>
    <paramlist name="eCanBusOrBoth"><item value="0" name="Bus one"/><item value="1" name="Bus two"/>
      <item value="2" name="Both"/></paramlist>
    <paramlist name="eCanBusSpeed"><item value="0" name="Fast"/><item value="1" name="Half"/></paramlist>
    <paramlist name="eCanbusReceiveFrameType"><item value="0" name="Plain"/><item value="1" name="Muxed"/></paramlist>
    <paramlist name="eCanbusDataEndian"><item value="0" name="LITTLE"/><item value="1" name="BIG"/></paramlist>
    <paramlist name="eEdge"><item value="0" name="Down"/><item value="1" name="Up"/></paramlist>
    <paramlist name="eCanbusTransmitChannelFormat">
      <item name="u8" value="0x07"/><item name="s8" value="0x27"/><item name="u16" value="0x0F"/>
      <item name="s16" value="0x2F"/><item name="u32" value="0x1F"/><item name="s32" value="0x3F"/>
    </paramlist>
  </paramlists>
</project>
"""


def rx_channel(name, start, bits, little, signed=0, factor="1", offset="0", unit=""):
    return f"""<item>
      <uvariable id="name" value="{name}" type="name"/>
      <uvariable id="factor" value="{factor}" type="float"/>
      <uvariable id="offset" value="{offset}" type="float"/>
      <uvariable id="isSigned" value="{signed}" type="bool"/>
      <uvariable id="unitx" value="{unit}" type="unitx"/>
      <uchannel id="^" base="10" custom="10"/>
      <variable id="defaultValue" value="0" type="s32a2"/>
      <variable id="timeoutValue" value="0" type="s32a2"/>
      <variable id="format" value="{0 if bits <= 8 else 1 if bits <= 16 else 2}" type="u8"/>
      <variable id="isFloat" value="0" type="u8"/>
      <variable id="bitCountMinus1" value="{bits - 1}" type="u8"/>
      <variable id="isLittleEndian" value="{little}" type="u8"/>
      <variable id="holdPrevious" value="1" type="u8"/>
      <variable id="startBit" value="{start}" type="u8"/>
      <variable id="isCustom" value="0" type="u8"/>
    </item>"""


def rx_frame(name, can_id, channels):
    return f"""<item>
    <uvariable id="name" value="{name}" type="name"/>
    <variable id="canbusID" value="{can_id}" type="u32"/>
    <variable id="timeout" value="50" type="u16"/>
    <variable id="numSubFrames" value="1" type="u8"/>
    <variable id="type" value="0" type="eCanbusReceiveFrameType"/>
    <uarrayVariable id="subFrames" type="eCanbusReceiveSubFrame"><item>
      <variable id="muxValue" value="0" type="u16"/>
      <uarrayVariable id="channels" type="eCanbusReceiveChannel">{''.join(channels)}</uarrayVariable>
    </item></uarrayVariable>
  </item>"""


def tx_frame(name, can_id, bus, freq=25, endian=0):
    return f"""<item>
    <uvariable id="name" value="{name}" type="name"/>
    <variable id="canbusID" value="{can_id}" type="u32"/>
    <variable id="dlc" value="8" type="u8"/>
    <variable id="frequency" value="{freq}" type="u8"/>
    <variable id="canifChannel" value="{bus}" type="u8"/>
    <variable id="triggerChannel" value="" type="channel"/>
    <variable id="triggerEdge" value="1" type="eEdge"/>
    <variable id="endian" value="{endian}" type="eCanbusDataEndian"/>
    <arrayVariable id="formats" type="u8"><item value="15"/><item value="47"/><item value="7"/></arrayVariable>
    <arrayVariable id="channels" type="channel"><item value="engine/rpm"/><item value="sensors/clt"/>
      <item value="sensors/tps1"/></arrayVariable>
    <arrayVariable id="multipliers" type="u16"><item value="1"/><item value="10"/><item value="2"/></arrayVariable>
  </item>"""


def project(stream_enable=1, stream_bus=0, stream_base=1536, sent12=0, sent34=1, rx="", tx="") -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<project version="0.261.5" family="0.261" clientVersion="0.261.5" platform="EMUPRO" variant="16">
  <scopes>
    <scope id="communication">
      <variable id="emuBlackStreamEnable" value="{stream_enable}" type="bool"/>
      <variable id="emuBlackStreamCanBus" value="{stream_bus}" type="eCanBusOrBoth"/>
      <variable id="emuBlackStreamBaseID" value="{stream_base}" type="u16"/>
      <variable id="can2" type="x">
        <variable id="terminationRes" value="0" type="bool"/>
        <variable id="busSpeed" value="1" type="eCanBusSpeed"/>
      </variable>
      <variable id="sentOverCAN" type="x">
        <variable id="sent12Enable" value="{sent12}" type="bool"/>
        <variable id="sent34Enable" value="{sent34}" type="bool"/>
        <variable id="canChannel" value="1" type="eCanBus"/>
        <variable id="canFrameIdSent12" value="4" type="u16"/>
        <variable id="canFrameIdSent34" value="5" type="u16"/>
        <variable id="canDriverOutBaseId" value="1776" type="u16"/>
      </variable>
      <variable id="gpsToCan" type="x">
        <variable id="enable" value="0" type="bool"/>
        <variable id="canBus" value="0" type="eCanBus"/>
        <variable id="baseCanID" value="1024" type="u16"/>
        <variable id="useHRIMU" value="0" type="bool"/>
        <variable id="hrIMUCanID" value="1032" type="u16"/>
      </variable>
    </scope>
    <scope id="custom">
      <uarrayVariable id="canbusReceiveFrames" type="eCanbusReceiveFrame">{rx}</uarrayVariable>
      <uarrayVariable id="canbusTransmitFrames" type="eCanbusTransmitFrame">{tx}</uarrayVariable>
    </scope>
  </scopes>
</project>
"""


BOARD = rx_frame("board", 0x640, [rx_channel("a1", 48, 16, 0, unit="Voltage|mV"),
                                  rx_channel("a4", 0, 16, 0, unit="Voltage|mV"),
                                  rx_channel("nib", 60, 4, 0)])
LITTLE = rx_frame("little", 0x300, [rx_channel("lat", 0, 16, 1, signed=1, factor="0.01"),
                                    rx_channel("long", 16, 16, 1, offset="-10")])
DUPLICATE = rx_frame("again", 0x300, [rx_channel("x", 0, 8, 1)])

DBC = """VERSION ""

BO_ 1636 LAMBDA: 8 Vector__XXX
 SG_ Lambda : 39|16@0+ (0.001,0) [0|65.535] "" Vector__XXX
 SG_ Temp : 24|8@1+ (4,0) [0|1020] "C" Vector__XXX

BO_ 2147484672 EXT_MUX: 8 Node
 SG_ Mode M : 0|8@1+ (1,0) [0|255] "" Node
 SG_ ValA m0 : 8|16@1- (0.1,0) [-3276.8|3276.7] "V" Node
 SG_ ValB m1 : 8|8@1+ (1,0) [0|255] "" Node

VAL_ 2147484672 ValB 3 "three" 4 "four" ;
"""


class CanCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        client = build_client(cls.dir / "client", basemaps=False)
        (client / "Xml/PRO/Project/project0_261_05.xml").write_text(DEFINITION, encoding="utf-8")
        cls.client = str(client)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def write(self, name: str, xml: str) -> str:
        path = self.dir / name
        path.write_bytes(zip_project(xml))
        return str(path)

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)


class ProjectTest(CanCase):
    def test_project_listing(self):
        p = self.write("a.emupro", project(rx=BOARD + LITTLE, tx=tx_frame("out", 0x510, 1)))
        code, out = self.run_tool("project", p, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("CAN 2: Half (1), termination resistor off", out)
        self.assertIn("Communication / Stream A", out)
        self.assertIn("0x600-0x607 tx CAN 1", out)
        self.assertIn("rx 1 'board': ID 0x640 (1600)", out)
        self.assertIn("a1: bytes 0-1, bits 48..63", out)
        self.assertIn("a4: bytes 6-7", out)
        self.assertIn("timeout 0.5 s", out)
        self.assertIn("slot 2: bytes 2-3, s16 (0x2F), channel sensors/clt, x 10", out)
        self.assertNotIn("Board", out)                 # GPS board switched off
        self.assertNotIn("Fast base", out)

    def test_show_not_hidden_scope(self):
        p = self.write("b.emupro", project(sent12=0, sent34=1))
        code, out = self.run_tool("project", p, "--client", self.client, "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        dev = [d for d in data["devices"] if d["container"] == "communication/sentOverCAN"][0]
        paths = [s[1] for s in dev["settings"]]
        self.assertIn("communication/sentOverCAN/canChannel", paths)
        self.assertIn("communication/sentOverCAN/canFrameIdSent34", paths)
        self.assertNotIn("communication/sentOverCAN/canFrameIdSent12", paths)

    def test_needs_client(self):
        p = self.write("c.emupro", project())
        code, out = self.run_tool("project", p)
        self.assertEqual(code, 2)
        self.assertIn("--client", out)


class ConflictTest(CanCase):
    def test_conflicts(self):
        tx = tx_frame("clash", 0x600, 0) + tx_frame("reserved", 0x013, 0)
        p = self.write("d.emupro", project(rx=LITTLE + DUPLICATE + BOARD, tx=tx))
        code, out = self.run_tool("conflicts", p, "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("error  0x600 (1536) on CAN 1: sent by transmit frame 1 'clash' and by built-in", out)
        self.assertIn("[pdf: guide p48]", out)
        self.assertIn("reserved for the EMU PRO Client on CAN 1 [pdf: guide p51]", out)
        self.assertIn("warn   0x300 (768)", out)
        self.assertIn("received by receive frame 1 'little' and by receive frame 2 'again'", out)
        self.assertIn("default ID of CAN Switch Board V3", out)
        self.assertIn("outside the recommended", out)

    def test_clean_project(self):
        p = self.write("e.emupro", project(rx=LITTLE, tx=tx_frame("ok", 0x510, 1)))
        code, out = self.run_tool("conflicts", p, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertNotIn("error", out.split("rules:")[0])

    def test_base_id_typed_as_decimal(self):
        p = self.write("f.emupro", project(stream_base=600))
        code, out = self.run_tool("conflicts", p, "--client", self.client)
        self.assertIn("looks typed as decimal", out)

    def test_rate_and_rx_limits(self):
        many_rx = "".join(rx_frame(f"f{n}", 0x100 + n, [rx_channel("x", 0, 8, 1)]) for n in range(21))
        many_tx = "".join(tx_frame(f"t{n}", 0x500 + n, 1, freq=100) for n in range(6))
        p = self.write("g.emupro", project(stream_enable=0, rx=many_rx, tx=many_tx))
        code, out = self.run_tool("conflicts", p, "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("21 receive IDs; the limit is 20", out)
        self.assertIn("CAN 2: cyclic user transmit frames add up to 600 frames/s", out)

    def test_stream_on_both_buses(self):
        p = self.write("h.emupro", project(stream_bus=2, tx=tx_frame("x", 0x601, 1)))
        code, out = self.run_tool("conflicts", p, "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("0x601 (1537) on CAN 2: sent by", out)


class DecodeTest(CanCase):
    def test_decode_rx_big_and_little(self):
        p = self.write("i.emupro", project(rx=BOARD + LITTLE))
        code, out = self.run_tool("decode", p, "0x640", "0F A0 00 00 00 00 13 88", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("a1: raw 4000 -> 4000 mV (bytes 0-1)", out)
        self.assertIn("a4: raw 5000 -> 5000 mV", out)
        self.assertIn("nib: raw 0", out)
        code, out = self.run_tool("decode", p, "768", "18FC0A00", "--client", self.client)
        self.assertIn("read as decimal", out)
        self.assertIn("lat: raw -1000 -> -10", out)
        self.assertIn("long: raw 10 -> 0", out)

    def test_decode_tx_and_builtin(self):
        p = self.write("j.emupro", project(tx=tx_frame("out", 0x510, 1)))
        code, out = self.run_tool("decode", p, "0x510", "10 27 9C FF 32", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("slot 1 0-1 engine/rpm: raw 10000", out)
        self.assertIn("slot 2 2-3 sensors/clt: raw -100 -> -10", out)   # little endian 0xFF9C, multiplier 10
        self.assertIn("slot 3 4-4 sensors/tps1: raw 50 -> 25", out)
        code, out = self.run_tool("decode", p, "0x603", "00", "--client", self.client)
        self.assertIn("built-in: Communication / Stream A frame +3 (tx)", out)

    def test_bad_input(self):
        p = self.write("k.emupro", project())
        code, out = self.run_tool("decode", p, "0x640", "ZZ", "--client", self.client)
        self.assertEqual(code, 2)
        code, out = self.run_tool("decode", p, "0x640", "00 11 22 33 44 55 66 77 88", "--client", self.client)
        self.assertEqual(code, 2)


class DbcTest(CanCase):
    def setUp(self):
        self.dbc = self.dir / "m.dbc"
        self.dbc.write_text(DBC, encoding="utf-8")

    def test_list(self):
        code, out = self.run_tool("dbc", str(self.dbc))
        self.assertEqual(code, 0, out)
        self.assertIn("0x664 (1636) LAMBDA", out)
        self.assertIn("0x400 (1024) extended EXT_MUX", out)
        self.assertIn("Lambda: start 39, 16 bit, Motorola", out)

    def test_decode_motorola_and_intel(self):
        code, out = self.run_tool("dbc", str(self.dbc), "--decode", "0x664", "00 00 00 C8 03 E8 00 00")
        self.assertEqual(code, 0, out)
        self.assertIn("Lambda: raw 1000 -> 1", out)
        self.assertIn("Temp: raw 200 -> 800 C", out)

    def test_decode_multiplexed(self):
        code, out = self.run_tool("dbc", str(self.dbc), "--decode", "0x400", "01 04")
        self.assertIn("ValB: raw 4 -> 4  'four'", out)
        self.assertNotIn("ValA", out)
        code, out = self.run_tool("dbc", str(self.dbc), "--decode", "0x400", "00 F6 FF")
        self.assertIn("ValA: raw -10 -> -1 V", out)

    def test_decode_short_frame_flags_missing_bytes(self):
        # Temp sits in byte 3; Lambda (Motorola) needs bytes 4-5, which are not given.
        code, out = self.run_tool("dbc", str(self.dbc), "--decode", "0x664", "00 00 00 C8")
        self.assertEqual(code, 0, out)
        self.assertIn("Temp: raw 200 -> 800 C", out)
        self.assertIn("Lambda: raw - -> -  (bits outside the data given)", out)
        # Intel signal past the bytes given
        code, out = self.run_tool("dbc", str(self.dbc), "--decode", "0x664", "00 00")
        self.assertIn("Temp: raw - -> - C (bits outside the data given)", out)

    def test_against_project(self):
        p = self.write("l.emupro", project(rx=rx_frame("lam", 0x664, [rx_channel("l", 16, 16, 0)])))
        code, out = self.run_tool("dbc", str(self.dbc), "--project", p, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("0x664 LAMBDA: receive frame 1 'lam'", out)

    def test_canx_refused(self):
        path = self.dir / "x.canx"
        path.write_text("<x/>", encoding="utf-8")
        code, out = self.run_tool("dbc", str(path))
        self.assertEqual(code, 2)
        self.assertIn(".canx is not supported", out)


class DefsHexTest(CanCase):
    def test_hex_option_values(self):
        defs = ed.load(self.client, "0.261.5")
        self.assertEqual(sorted(defs.paramlist("eCanbusTransmitChannelFormat").options), [7, 15, 31, 39, 47, 63])


def compound_frame(can_id: int) -> str:
    """Type 1 (compound): sub-frame mux 0 holds the MUX channel and 'zero', mux 1 holds 'one'."""
    def sub(mux, channels):
        return f"""<item><variable id="muxValue" value="{mux}" type="u16"/>
      <uarrayVariable id="channels" type="eCanbusReceiveChannel">{''.join(channels)}</uarrayVariable></item>"""
    return f"""<item>
    <uvariable id="name" value="muxed" type="name"/>
    <variable id="canbusID" value="{can_id}" type="u32"/>
    <variable id="timeout" value="50" type="u16"/>
    <variable id="type" value="1" type="eCanbusReceiveFrameType"/>
    <uarrayVariable id="subFrames" type="eCanbusReceiveSubFrame">
      {sub(0, [rx_channel("mux", 56, 8, 0), rx_channel("zero", 48, 8, 0)])}
      {sub(1, [rx_channel("one", 48, 8, 0)])}
    </uarrayVariable>
  </item>"""


class ReviewFixesTest(CanCase):
    def test_compound_frame_decodes_the_matching_mux_only(self):
        p = self.write("mux.emupro", project(rx=compound_frame(0x300)))
        code, out = self.run_tool("decode", p, "0x300", "01 07", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("mux: raw 1", out)
        self.assertIn("one: raw 7", out)
        self.assertNotIn("zero:", out)
        code, out = self.run_tool("decode", p, "0x300", "00 07", "--client", self.client)
        self.assertIn("zero: raw 7", out)
        self.assertNotIn("one:", out)

    def test_slots_after_a_custom_slot_have_no_position(self):
        frame = tx_frame("out", 0x510, 1).replace('<item value="15"/><item value="47"/><item value="7"/>',
                                                  '<item value="15"/><item value="99"/><item value="7"/>')
        code, out = self.run_tool("project", self.write("custom.emupro", project(tx=frame)), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("slot 1: bytes 0-1", out)
        self.assertIn("slot 2: position not documented", out)
        self.assertIn("slot 3: position not known", out)

    def test_each_stream_is_named_from_its_own_group_and_bus(self):
        bt = '<variable id="emuBtCanStreamEnable" value="1" type="bool"/>'
        xml = project(stream_bus=0).replace('<variable id="can2" type="x">', bt + """
      <variable id="emuBtCanStreamCanBus" value="1" type="eCanBus"/>
      <variable id="emuBtCanStreamBaseID" value="2011" type="u16"/>
      <variable id="can2" type="x">""")
        code, out = self.run_tool("project", self.write("bt.emupro", xml), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("0x7DB tx CAN 2: Communication / Stream B", out)
        self.assertIn("0x600-0x607 tx CAN 1: Communication / Stream A", out)

    def test_project_without_version(self):
        xml = project().replace('<project version="0.261.5" ', "<project ")
        code, out = self.run_tool("project", self.write("nover.emupro", xml), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("no version attribute; read with project0_261_05.xml", out)


GUIDE = rx_frame("guide", 0x123, [rx_channel("big", 44, 16, 0), rx_channel("little", 12, 16, 1)])
CHANNEL1 = "custom/canbusReceiveFrames[1]/subFrames[1]/channels[1]"


class LaterFixesTest(CanCase):
    """Bit positions from the Software Guide, channel paths, base map names, apply on rx channels."""

    def test_guide_examples_decode(self):
        p = self.write("guide.emupro", project(rx=GUIDE))
        code, out = self.run_tool("decode", p, "0x123", "17 2F 43 65 13 27 4B 2E", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("big: raw 29428 ->", out)       # 0x72F4 [pdf: guide p47]
        self.assertIn("little: raw 21554 ->", out)    # 0x5432 [pdf: guide p47]
        self.assertIn("(bit positions as the Software Guide shows them [pdf: guide p47])", out)
        self.assertNotIn("inferred", out)

    def test_wording_cites_the_guide(self):
        self.assertNotIn("inferred", tool.__doc__)
        self.assertIn("Bit positions [pdf: guide p47]", tool.__doc__)
        code, out = self.run_tool("project", self.write("w.emupro", project(rx=BOARD)), "--client", self.client)
        self.assertIn("start bit = lowest bit of the field [pdf: guide p47]", out)
        self.assertNotIn("inferred", out)

    def test_project_prints_channel_paths(self):
        code, out = self.run_tool("project", self.write("paths.emupro", project(rx=BOARD + LITTLE)), "--client",
                                  self.client)
        self.assertIn(f"       path {CHANNEL1}", out)
        self.assertIn("       path custom/canbusReceiveFrames[2]/subFrames[1]/channels[2]", out)

    def test_base_map_name_as_file(self):
        maps = Path(self.client) / "Resources/Content/BASE_MAPS"
        (maps / "Car Seven - v1.0.emupro-basemap").write_bytes(
            basemap_bytes({"S/Seven.emupro": project(rx=BOARD)}, MANIFEST))
        try:
            code, out = self.run_tool("project", "Car Seven - v1.0.emupro-basemap", "--client", self.client)
            self.assertEqual(code, 0, out)
            self.assertIn("rx 1 'board'", out)
            code, out = self.run_tool("conflicts", "seven", "--client", self.client)
            self.assertIn("Car Seven - v1.0.emupro-basemap", out)
            note = f"note: seven resolved to {maps / 'Car Seven - v1.0.emupro-basemap'}"
            for cmd in (["project", "seven"], ["conflicts", "seven"], ["decode", "seven", "0x640", "00"]):
                code, out = self.run_tool(*cmd, "--client", self.client)
                self.assertIn(note, out, cmd)
            dbc = self.dir / "n.dbc"
            dbc.write_text(DBC, encoding="utf-8")
            code, out = self.run_tool("dbc", str(dbc), "--project", "seven", "--client", self.client)
            self.assertIn(note, out)
            code, out = self.run_tool("project", self.write("plain.emupro", project(rx=BOARD)), "--client", self.client)
            self.assertNotIn("resolved to", out)
            code, out = self.run_tool("project", "Eight", "--client", self.client)
            self.assertEqual(code, 2)
            self.assertIn("base maps in", out)
            self.assertIn("Car Seven - v1.0.emupro-basemap", out)
        finally:
            (maps / "Car Seven - v1.0.emupro-basemap").unlink()

    def apply(self, name: str, changes: list, src: str = "") -> tuple:
        src = src or self.write(f"{name}-in.emupro", project(rx=BOARD))
        spec = self.dir / f"{name}.json"
        spec.write_text(json.dumps({"changes": changes}), encoding="utf-8")
        out = self.dir / f"{name}-out.emupro"
        code, text = run_tool(ptool.main, "apply", src, str(spec), "-o", str(out), "--client", self.client)
        return code, text, out

    def test_apply_rx_channel_fields(self):
        code, text, out = self.apply("rxok", [
            {"path": f"{CHANNEL1}/startBit", "value": 32},
            {"path": f"{CHANNEL1}/bitCount", "value": 12},
            {"path": f"{CHANNEL1}/byteOrder", "value": "little"},
            {"path": f"{CHANNEL1}/factor", "value": 0.0000001},
            {"path": f"{CHANNEL1}/offset", "value": -40},
            {"path": f"{CHANNEL1}/isSigned", "value": True}])
        self.assertEqual(code, 0, text)
        self.assertIn("6 element(s) changed", text)
        p = ed.open_project(out)
        self.assertEqual([p.get(f"{CHANNEL1}/{k}").value for k in
                          ("startBit", "bitCountMinus1", "isLittleEndian", "factor", "offset", "isSigned")],
                         ["32", "11", "1", "0.0000001", "-40", "1"])
        code, listing = self.run_tool("project", str(out), "--client", self.client)
        self.assertIn("a1: bytes 4-5, bits 32..43 (12 bit, format 16), little endian, signed, x 1e-07 + -40", listing)

    def test_apply_rx_channel_refusals(self):
        bad = [({"path": f"{CHANNEL1}/startBit", "value": 64}, "startBit: 64 outside min 0, max 63 (--ignore-limits"),
               ({"path": f"{CHANNEL1}/bitCount", "value": 33}, "bitCount: 33 outside min 1, max 32"),
               ({"path": f"{CHANNEL1}/bitCount", "value": 0}, "bitCount: 0 outside min 1, max 32"),
               ({"path": f"{CHANNEL1}/defaultValue", "value": 99999999999},
                "defaultValue: 99999999999 is raw 99999999999, outside the range of type s32a2 "
                "(-2147483648..2147483647)"),
               ({"path": f"{CHANNEL1}/timeoutValue", "value": -2147483649}, "outside the range of type s32a2"),
               ({"path": f"{CHANNEL1}/format", "value": 1.5}, "not a multiple of the step 1"),
               ({"path": f"{CHANNEL1}/byteOrder", "value": "middle"}, 'give "big" or "little"'),
               ({"path": f"{CHANNEL1}/factor", "value": "x"}, "give a finite number"),
               ({"path": f"{CHANNEL1}/isSigned", "value": 2}, "give 0 (unsigned) or 1 (signed)"),
               ({"path": f"{CHANNEL1}/name", "value": "y"}, "'name' is not a field of struct eCanbusReceiveChannel"),
               ({"path": f"{CHANNEL1}/startBit", "value": 1.5}, "not a multiple of the step 1"),
               ({"path": f"{CHANNEL1}/startBit", "value": "8"}, "give a whole number"),
               ({"path": "custom/canbusReceiveFrames[1]/subFrames[1]/channels[9]/startBit", "value": 1},
                "no such receive channel")]
        for n, (change, message) in enumerate(bad):
            code, text, out = self.apply(f"rxbad{n}", [change])
            self.assertEqual(code, 2, text)
            self.assertIn(message, text)
            self.assertFalse(out.exists())

    def test_apply_rx_type_range_and_ignore_limits(self):
        code, text, out = self.apply("rxrange", [{"path": f"{CHANNEL1}/defaultValue", "value": 2147483647},
                                                 {"path": f"{CHANNEL1}/timeoutValue", "value": -2147483648}])
        self.assertEqual(code, 0, text)
        p = ed.open_project(out)
        self.assertEqual([p.get(f"{CHANNEL1}/{k}").value for k in ("defaultValue", "timeoutValue")],
                         ["2147483647", "-2147483648"])
        src = self.write("rxforce-in.emupro", project(rx=BOARD))
        spec = self.dir / "rxforce.json"
        spec.write_text(json.dumps({"changes": [{"path": f"{CHANNEL1}/format", "value": 3}]}), encoding="utf-8")
        code, text = run_tool(ptool.main, "apply", src, str(spec), "-o", str(self.dir / "rxforce-out.emupro"),
                              "--client", self.client, "--ignore-limits")
        self.assertEqual(code, 0, text)
        self.assertEqual(ed.open_project(self.dir / "rxforce-out.emupro").get(f"{CHANNEL1}/format").value, "3")
        spec.write_text(json.dumps({"changes": [{"path": f"{CHANNEL1}/format", "value": 256}]}), encoding="utf-8")
        code, text = run_tool(ptool.main, "apply", src, str(spec), "-o", str(self.dir / "rxforce-out2.emupro"),
                              "--client", self.client, "--ignore-limits")
        self.assertEqual(code, 2, text)
        self.assertIn("outside the range of type u8 (0..255)", text)
        self.assertIn("Whether defaultValue and timeoutValue are stored raw", " ".join(ptool.__doc__.split()))

    def test_apply_rx_warns_past_bit_63(self):
        code, text, out = self.apply("rxspan", [{"path": f"{CHANNEL1}/startBit", "value": 56}])
        self.assertEqual(code, 0, text)
        self.assertIn(f"warning: {CHANNEL1}: start bit 56 + 16 bits passes bit 63 of the 8-byte frame "
                      f"[pdf: guide p47]", text)

    def test_apply_empty_list_keeps_user_frames_byte_identical(self):
        src = self.write("rxsame.emupro", project(rx=BOARD + LITTLE, tx=tx_frame("out", 0x510, 1)))
        code, text, out = self.apply("rxsame", [], src)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), Path(src).read_bytes())


if __name__ == "__main__":
    unittest.main()
