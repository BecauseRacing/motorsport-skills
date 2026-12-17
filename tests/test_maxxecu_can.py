"""Tests for plugins/ecu/skills/maxxecu/scripts/maxxecu_can.py with small synthetic files."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_can as can  # noqa: E402


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = can.main([str(a) for a in argv])
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


def tune_xml(items: dict, hw: str = "RACE") -> str:
    body = "".join('  <ECUSettingsItem name="%s">%s</ECUSettingsItem>\r\n' % kv for kv in items.items())
    return ('<?xml version="1.0" encoding="utf-16"?>\r\n<MaxxECUSettingsFile>\r\n  <Fileinfo>\r\n'
            "    <Softwareversion>1.162</Softwareversion>\r\n    <EcuHWType>%s</EcuHWType>\r\n"
            "  </Fileinfo>\r\n%s</MaxxECUSettingsFile>\r\n" % (hw, body))


BASE = {"CAN1 BitRate": "0", "CAN Protocol MaxxECU": "2", "CAN MaxxecuProt Bus": "0",
        "DefaultCANProtocol ID Offset": "0", "CAN Protocol OEM": "0"}
# User CAN input 1: 0x403 byte 1, signed 16 big endian, resolution code 103 (0.001).
IN1 = {"CANInVal 1 Enable": "1", "CANInVal 1 MsgID": "1027", "CANInVal 1 ByteOffset": "1",
       "CANInVal 1 ByteOrder": "1", "CANInVal 1 ValueType": "2", "CANInVal 1 ValOffset": "0",
       "CANInVal 1 ValMult": "1", "CANInVal 1 ValDiv": "1", "CANInVal 1 Scale": "103",
       "CANInVal 1 TextName": "AccX", "CANInVal 1 TextUnit": "g", "CANInVal 1 Bus": "0",
       "CANInVal 1 Bitmask": "0", "CANInVal 1 Pinfunc": "255", "CANInVal 1 Timeout Enable": "1",
       "CANInVal 1 Timeout Time": "0.5"}
# User CAN output 1: 0x211, CLT as u8 /10 +40, then a fixed u8.
OUT1 = {"CANOutVal 1 Enable": "1", "CANOutVal 1 Bus": "0", "CANOutVal 1 MsgID": "529",
        "CANOutVal 1 MsgIDType": "0", "CANOutVal 1 ByteOrder": "1", "CANOutVal 1 ValueCount": "2",
        "CANOutVal 1 Rate": "0", "CANOutVal 1 1 ValueType": "1", "CANOutVal 1 1 ValSrcIndex": "18",
        "CANOutVal 1 1 ValOffset": "40", "CANOutVal 1 1 ValMult": "1", "CANOutVal 1 1 ValDiv": "10",
        "CANOutVal 1 2 ValueType": "11", "CANOutVal 1 2 FixedValue": "77"}

CANDUMP = (
    "(100.000000) can0 520#E803E8034C04E803\n"
    "(100.020000) can0 520#F003E8034C04E803\n"
    "(100.040000) can0 520#F803E8034C04E803\n"
    "(100.050000) can0 530#EA04F20390018603\n"
    "(100.060000) can0 526#0A00000088130000\n"
    "(100.070000) can0 403#00FF380000000000\n"
    "(100.080000) can0 211#7D4D\n"
    "(100.090000) can0 123##1AABB\n"
    "(100.100000) can0 777#00112233445566778899\n"
    "not a frame\n"
)
SAVVY = ("Time Stamp,ID,Extended,Dir,Bus,LEN,D1,D2,D3,D4,D5,D6,D7,D8\n"
         "1000000,00000520,false,Rx,0,8,E8,03,00,00,00,00,00,00\n"
         "1020000,00000520,false,Rx,0,8,F0,03,00,00,00,00,00,00\n")
PCAN = (";$FILEVERSION=1.1\n;$STARTTIME=1\n"
        "     1)      1000.0  Rx         0520  8  E8 03 00 00 00 00 00 00 \n"
        "     2)      1020.0  Error      0000  0  \n")
VECTOR = ("date Mon Jan 1 00:00:00 2024\nbase hex  timestamps absolute\n"
          "   1.000000 1  520             Rx   d 8 E8 03 00 00 00 00 00 00\n"
          "   1.020000 1  18FF0001x       Rx   d 2 01 02\n")
BUSMASTER = ("***BUSMASTER Ver 3.2.2***\n***HEX***\n"
             "10:00:00:0000 Rx 1 0x520 s 8 E8 03 00 00 00 00 00 00\n")
MTUNE = ("Bus;Dir;ID;Count;Time;Len;D0;D1;D2;D3;D4;D5;D6;D7;Period\n"
         "CAN 1;In;0x520;1;10.0000;8;E8;03;00;00;00;00;00;00;0.0000\n"
         "CAN 1;Out;0x520;2;10.0200;8;F0;03;00;00;00;00;00;00;0.0200\n"
         "CAN 1;In;0x111;1;10.0300;5;50;00;00;08;00;;;;0.0000\n")


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def write(self, name: str, text: str) -> str:
        path = self.dir / name
        path.write_bytes(text.encode("latin-1"))
        return str(path)


class Protocol(unittest.TestCase):
    def test_table_versions_and_offset(self):
        rc, out, _ = run("protocol")
        self.assertEqual(rc, 0)
        self.assertIn("0x542", out)
        self.assertIn("Oil pressure", out)
        rc, out, _ = run("protocol", "--version", "1.2")
        self.assertNotIn("0x537", out)
        self.assertNotIn("Oil pressure", out)
        self.assertIn("Boost solenoid duty", out)
        rc, out, _ = run("protocol", "--offset", "2", "--json")
        data = json.loads(out)
        self.assertEqual(data[0]["id"], 0x522)

    def test_decode_default_signs_and_bits(self):
        sigs = dict((s.name, v) for s, v in can.decode_default(0x521, bytes.fromhex("0000000038FF0000"), "1.3"))
        self.assertAlmostEqual(sigs["Ignition angle"], -20.0)  # 0xFF38 = -200 -> -20.0 deg (ATDC)
        bits = dict((s.name, v) for s, v in can.decode_default(0x526, bytes([0x0A, 0x40, 0, 0, 0x88, 0x13, 0, 0]),
                                                                "1.3"))
        self.assertEqual((bits["Rev-limit active"], bits["Launch control active"], bits["Shiftcut active"]), (1, 1, 0))
        self.assertEqual(bits["Nitrous active"], 1)
        self.assertEqual(bits["Rev-limit RPM"], 5000)
        self.assertEqual(can.decode_default(0x537, bytes(8), "1.2"), [])
        self.assertEqual(len(can.decode_default(0x536, bytes(8), "1.2")), 2)

    def test_ids_and_user_channels(self):
        self.assertEqual(len(can.protocol_ids("1.2")), 12)
        self.assertIn(0x542 + 1000, can.protocol_ids("1.3", 1000))
        self.assertEqual(can.user_can_channel(1), 296)
        self.assertEqual(can.user_can_channel(13), 759)
        self.assertEqual(can.user_can_channel(36), 1193)
        self.assertIsNone(can.user_can_channel(37))


class Captures(Files):
    def test_candump_rejects_fd_and_long_frames(self):
        cap = can.load_capture(self.write("a.log", CANDUMP))
        self.assertEqual(cap.fmt, "candump")
        self.assertEqual(len(cap.frames), 7)
        self.assertEqual(cap.errors, 1)
        self.assertEqual(cap.unparsed, 2)  # 10-byte frame, text line

    def test_formats_detected(self):
        for name, text, fmt in (("s.csv", SAVVY, "savvycan"), ("p.trc", PCAN, "pcan"), ("v.asc", VECTOR, "vector"),
                                ("b.log", BUSMASTER, "busmaster"), ("m.csv", MTUNE, "mtune")):
            cap = can.load_capture(self.write(name, text))
            self.assertEqual(cap.fmt, fmt, name)
            self.assertEqual(cap.frames[0].id, 0x520, name)
            self.assertEqual(cap.frames[0].data[:2], b"\xe8\x03", name)
        cap = can.load_capture(self.write("v2.asc", VECTOR))
        self.assertTrue(cap.frames[1].ext)
        cap = can.load_capture(self.write("m2.csv", MTUNE))
        self.assertEqual([f.dir for f in cap.frames], ["rx", "tx", "rx"])
        self.assertEqual(len(cap.frames[2].data), 5)

    def test_bad_input_exit_2(self):
        rc, _, err = run("summary", self.write("x.txt", "hello\nworld\n"))
        self.assertEqual(rc, 2)
        self.assertIn("unknown capture format", err)
        rc, _, err = run("summary", str(self.dir / "missing.log"))
        self.assertEqual(rc, 2)
        rc, _, err = run("tune", self.write("t.MaxxECU-save", "<nope/>"))
        self.assertEqual(rc, 2)

    def test_summary_rates_and_owner(self):
        rc, out, _ = run("summary", self.write("a.log", CANDUMP), "--json")
        self.assertEqual(rc, 0)
        rows = {r["id"]: r for r in json.loads(out)["ids"]}
        self.assertAlmostEqual(rows[0x520]["rate_hz"], 50.0, places=1)
        self.assertEqual(rows[0x520]["changing"], "x.......")
        self.assertIn("MaxxECU default protocol", rows[0x520]["known"])
        self.assertIn("Porsche (ME 7.8)", rows[0x520]["known"])

    def test_decode_without_tune(self):
        rc, out, _ = run("decode", self.write("a.log", CANDUMP), "--json")
        self.assertEqual(rc, 0)
        sig = {s["signal"]: s for s in json.loads(out)["signals"]}
        self.assertEqual(sig["0x520 RPM"]["min"], 1000)
        self.assertEqual(sig["0x520 RPM"]["max"], 1016)
        self.assertAlmostEqual(sig["0x530 Battery voltage"]["last"], 12.58)
        rc, out, _ = run("decode", self.write("a.log", CANDUMP), "--offset", "4096")
        self.assertEqual(rc, 2)  # no frame at 0x1520 and up

    def test_decode_with_tune_inputs_and_outputs(self):
        tune = self.write("t.MaxxECU-save", tune_xml({**BASE, **IN1, **OUT1}))
        rc, out, _ = run("decode", self.write("a.log", CANDUMP), "--tune", tune, "--frames", "--json")
        self.assertEqual(rc, 0)
        vals = {r["signal"]: r["value"] for r in json.loads(out)["signals"]}
        self.assertEqual(vals["0x403 CAN input 1 AccX"], "-0.2")  # 0xFF38 big endian = -200 * 0.001
        self.assertEqual(vals["0x211 CAN output 1 byte 0 [18]"], "125")  # raw without --mtune
        self.assertEqual(vals["0x211 CAN output 1 byte 1 fixed"], "77")

    def test_input_formula_and_digital(self):
        ci = can.CanIn(1, 1, 0, 0x430, 5, "s8", True, 1, 1, 1, 0.1, 0, "TC", "", 0, [(0x80, 0, 30)], None, 0)
        d = can.decode_input(ci, bytes([0, 0, 0, 0, 0, 0x10, 0, 0]))
        self.assertAlmostEqual(d["value"], 1.7)  # the help's example: 0.1*(16+1)
        self.assertEqual(d["digital 1 (fn 30)"], 0)
        d = can.decode_input(ci._replace(kind="u8"), bytes([0, 0, 0, 0, 0, 0x90, 0, 0]))
        self.assertEqual(d["digital 1 (fn 30)"], 1)
        masked = can.decode_input(ci._replace(kind="u16", offset=0, big=False, mask=0x0FFF, res=1.0, add=0),
                                  bytes([0xFF, 0xFF]))
        self.assertEqual(masked["raw"], 0x0FFF)

    def test_resolution_codes(self):
        # Codes as the vendor load-in files use them: 101 = 1, 102 = 0.01, 103 = 0.001, 0 = 0.1.
        def value(scale, kind, data, add=0, mult=1, div=1, big=True):
            items = {**IN1, "CANInVal 1 Scale": str(scale), "CANInVal 1 ValueType": kind, "CANInVal 1 ByteOffset": "0",
                     "CANInVal 1 ValOffset": str(add), "CANInVal 1 ValMult": str(mult),
                     "CANInVal 1 ValDiv": str(div), "CANInVal 1 ByteOrder": "1" if big else "0"}
            ci = can.can_inputs(can.load_tune(self.write("r.MaxxECU-save", tune_xml(items))))[0]
            return can.decode_input(ci, data)["value"]
        self.assertAlmostEqual(value(101, "3", bytes([0x0C, 0x80]), div=4), 800.0)  # thermocouple 0.25 C/bit
        self.assertAlmostEqual(value(101, "1", bytes([150]), add=-50), 100.0)  # ethanol Hz - 50
        self.assertAlmostEqual(value(102, "3", bytes([0x03, 0xFF]), mult=500, div=1023), 5.0)  # 10-bit ADC in V
        self.assertAlmostEqual(value(0, "1", bytes([150]), add=-60, mult=10), 90.0)  # VAG oil temp raw - 60
        self.assertAlmostEqual(value(103, "2", bytes([0xFC, 0x18])), -1.0)  # s16 big endian, -1000 * 0.001
        self.assertAlmostEqual(value(103, "2", bytes([0x18, 0xFC]), big=False), -1.0)

    def test_pcan_v12_and_v13_have_a_bus_column(self):
        for version, gap in (("1.2", ""), ("1.3", "-  ")):
            cap = can.load_capture(self.write("p.trc", f";$FILEVERSION={version}\n"
                                              f"      1)      1000.000 2  Rx        0520 {gap}8  E8 03 00 00 00 00 00 00\n"))
            f = cap.frames[0]
            self.assertEqual((f.id, f.bus, f.dir, f.data[:2]), (0x520, "2", "rx", b"\xe8\x03"), version)

    def test_pcan_v10_has_no_direction_column(self):
        text = (";$FILEVERSION=1.0\n     1)      1841  0520  8  E8 03 00 00 00 00 00 00\n"
                "     2)      1861  0520  8  F0 03 00 00 00 00 00 00\n")
        cap = can.load_capture(self.write("v10.trc", text))
        self.assertEqual([(f.id, f.dir) for f in cap.frames], [(0x520, None), (0x520, None)])
        self.assertAlmostEqual(cap.frames[1].t, 0.02)


class TwoBuses(Files):
    TUNE = {**BASE, "CAN MaxxecuProt Bus": "1", **IN1, "CANInVal 1 MsgID": str(0x520), "CANInVal 1 Scale": "101",
            "CANInVal 1 ByteOffset": "0", "CANInVal 1 ByteOrder": "0", "CANInVal 1 ValueType": "3"}
    CAP = ("Bus;Dir;ID;Count;Time;Len;D0;D1;D2;D3;D4;D5;D6;D7;Period\n"
           "CAN 1;In;0x520;1;10.0000;8;10;00;00;00;00;00;00;00;0.0000\n"
           "CAN 2;Out;0x520;1;10.0100;8;E8;03;00;00;00;00;00;00;0.0000\n")

    def test_same_id_on_the_other_bus_is_no_conflict(self):
        tune = self.write("t.MaxxECU-save", tune_xml(self.TUNE, "PRO"))
        rc, out, _ = run("conflicts", tune, self.write("m.csv", self.CAP))
        self.assertEqual(rc, 0, out)
        rc, out, _ = run("conflicts", tune, self.write("m.csv", self.CAP.replace("CAN 1;In", "CAN 2;In")))
        self.assertEqual(rc, 1)
        self.assertIn("CAN2 0x520 arrives from another node", out)

    def test_decode_keeps_buses_apart(self):
        tune = self.write("t.MaxxECU-save", tune_xml(self.TUNE, "PRO"))
        rc, out, _ = run("decode", self.write("m.csv", self.CAP), "--tune", tune, "--json")
        sig = {s["signal"]: s for s in json.loads(out)["signals"]}
        self.assertEqual((sig["0x520 RPM"]["frames"], sig["0x520 RPM"]["last"]), (1, 1000))  # CAN2 only
        self.assertEqual((sig["0x520 CAN input 1 AccX"]["frames"], sig["0x520 CAN input 1 AccX"]["last"]), (1, 16))

    def test_bus_option_accepts_number(self):
        rc, out, _ = run("summary", self.write("m.csv", self.CAP), "--bus", "1", "--json")
        self.assertEqual(rc, 0)
        self.assertEqual([r["bus"] for r in json.loads(out)["ids"]], ["CAN 1"])


class Tune(Files):
    def test_tune_report(self):
        items = {**BASE, **IN1, **OUT1, "OBD Enable": "1", "CAN OBD Bus": "0", "OBD VIN": "ABC",
                 "CAN Protocol OEM": "4", "CAN OEM Bus": "0", "HaveCAN PWM1": "1", "CAN Modules Bus": "0",
                 "DefaultCANProtocol User CH1": "18", "CAN Analyzer Enable": "3"}
        rc, out, _ = run("tune", self.write("t.MaxxECU-save", tune_xml(items)))
        self.assertEqual(rc, 0)
        self.assertIn("MaxxECU Default 1.3", out)
        self.assertIn("0x403 on CAN1 byte 1 s16 big endian", out)
        self.assertIn("0x211 on CAN1, big endian", out)
        self.assertIn("BMW E46 330i (MS43)", out)
        self.assertIn("PWM1", out)
        self.assertIn("ch1=[18]", out)
        self.assertIn("shown as [296]", out)
        self.assertIn("incoming + outgoing", out)

    def test_disabled_and_unset_items_are_skipped(self):
        items = {**IN1, "CANInVal 1 Enable": "255", "CANOutVal 1 Enable": "0"}
        rc, out, _ = run("tune", self.write("t.MaxxECU-save", tune_xml(items)), "--json")
        data = json.loads(out)
        self.assertEqual((data["inputs"], data["outputs"]), ([], []))


class Conflicts(Files):
    def test_clean_tune(self):
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save", tune_xml({**BASE, **IN1, **OUT1})))
        self.assertEqual(rc, 0, out)
        self.assertIn("no conflict found", out)
        self.assertIn("0x540", out)  # DSG note for protocol 1.3

    def test_two_pdm20_share_the_alive_id_without_conflict(self):
        items = {**BASE, "HaveCAN PDM1": "1", "HaveCAN PDM2": "1"}
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save", tune_xml(items)))
        self.assertEqual(rc, 0, out)

    def test_frames_past_the_limit_are_reported(self):
        rc, out, _ = run("decode", self.write("a.log", CANDUMP), "--frames", "--limit", "1")
        self.assertEqual(rc, 0, out)
        self.assertIn("--frames: first 1 of ", out)

    def test_oem_and_output_collisions(self):
        items = {**BASE, **OUT1, "CAN Protocol OEM": "3", "CAN OEM Bus": "0", "CANOutVal 1 MsgID": "1313"}
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save", tune_xml(items)))
        self.assertEqual(rc, 1)
        self.assertIn("0x520 used by: Default protocol 1.3; OEM: Porsche (ME 7.8)", out)
        self.assertIn("0x521 used by: Default protocol 1.3; CAN output 1", out)

    def test_input_reads_own_id_and_bus2_on_single_bus_ecu(self):
        items = {**BASE, **IN1, "CANInVal 1 MsgID": str(0x530), "CANInVal 2 Enable": "1",
                 "CANInVal 2 MsgID": "100", "CANInVal 2 Bus": "1"}
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save", tune_xml(items, "SPORT")))
        self.assertEqual(rc, 1)
        self.assertIn("listens to 0x530", out)
        self.assertIn("SPORT has one CAN bus", out)
        rc, out, _ = run("conflicts", self.write("p.MaxxECU-save", tune_xml(items, "PRO")))
        self.assertNotIn("one CAN bus", out)

    def test_capture_checks(self):
        tune = self.write("t.MaxxECU-save", tune_xml(BASE))
        rc, out, _ = run("conflicts", tune, self.write("m.csv", MTUNE))
        self.assertEqual(rc, 1)
        self.assertIn("0x520 arrives from another node", out)
        self.assertIn("0x111 (PWM (1))", out)
        rc, out, _ = run("conflicts", tune, self.write("a.log", CANDUMP), "--ecu-off")
        self.assertEqual(rc, 1)
        self.assertIn("with the ECU off", out)
        fast = "".join("(%f) can0 520#E803000000000000\n" % (i * 0.01) for i in range(50))
        rc, out, _ = run("conflicts", tune, self.write("f.log", fast))
        self.assertIn("expected 50 Hz: two senders?", out)

    def test_alive_message_switch(self):
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save", tune_xml({**BASE, "Test setting 4": "321"})))
        self.assertIn("0x321 alive message switched off", out)

    def test_extended_offset(self):
        rc, out, _ = run("conflicts", self.write("t.MaxxECU-save",
                                                 tune_xml({**BASE, "DefaultCANProtocol ID Offset": "1000"})),
                         "--json")
        self.assertEqual(rc, 0)
        self.assertEqual(can.idhex(0x520 + 1000), "0x00000908")


class ReviewFixes(unittest.TestCase):
    def test_fmtn_takes_nan_and_inf(self):
        self.assertEqual(can.fmtn(float("nan")), "nan")
        self.assertEqual(can.fmtn(float("-inf")), "-inf")
        self.assertEqual(can.fmtn(0.25), "0.25")

    def test_a_bug_is_not_reported_as_bad_input(self):
        def broken(args):
            raise KeyError("bug")
        old, can.cmd_protocol = can.cmd_protocol, broken
        self.addCleanup(setattr, can, "cmd_protocol", old)
        with self.assertRaises(KeyError):
            run("protocol")


if __name__ == "__main__":
    unittest.main()
