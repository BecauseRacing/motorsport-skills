"""Tests for link_can.py on made-up frames, computed from the layouts in can-stream.md and can-stream-2.md."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_link_defs import FolderTest, run_tool  # noqa: E402  (sets the path of the scripts)
import link_can as tool  # noqa: E402


def decode(*args):
    code, out, err = run_tool(tool, "decode", *args, "--json")
    assert code == 0, err
    return {s["signal"]: s for s in json.loads(out)["signals"]}


class DecodeTest(FolderTest):
    def test_generic_dash_is_low_byte_first(self):
        s = decode("3E8#080078005E01E803")          # the worked example of can-stream.md
        self.assertEqual([s[k]["value"] for k in ("Oil Temp", "Oil Pressure", "LF Wheel Speed")], [70, 350, 100])
        s = decode("3E8#0000AB0364006400")
        self.assertEqual([s[k]["value"] for k in ("Engine Speed", "MAP", "MGP")], [939, 100, 0])
        self.assertEqual(decode("3E8#0500000000006400")["Cam Exhaust Bank 1"]["value"], -10)

    def test_generic_dash_bits(self):
        self.assertEqual(decode("3E8#0C00000000000208")["Limits Flags"]["text"], "MAP Limit, GP RPM Limit 1")
        text = decode("3E8#0D00E80300000D20")["Status bit field"]["text"]    # 0x200D
        self.assertEqual(text, "Traction Active; Launch Active; Anti-Lag OFF; Cruise Active")
        self.assertIn("Oil Pressure Signal", decode("3E8#070000003B000000")["Fault Codes"]["text"])

    def test_dash2pro_is_high_byte_first(self):
        s = decode("3E8#1770012C828C8B96", "3EA#0373000075300000", "--stream", "dash2pro")
        self.assertEqual([s[k]["value"] for k in ("Engine Speed", "MGP", "ECT", "IAT")], [6000, 200, 80, 90])
        self.assertAlmostEqual(s["ECU Volts"]["value"], 13.9)
        self.assertAlmostEqual(s["Lambda 1"]["value"], 0.883)
        self.assertAlmostEqual(s["Steering Position"]["value"], 0)

    def test_can_lambda(self):
        s = decode("3B7#32010373030C0600", "3B7#3300FFF605780000")
        self.assertAlmostEqual(s["Lambda 2 value"]["value"], 0.883)
        self.assertEqual((s["Lambda 2 Status"]["text"], s["Lambda 2 Error Code"]["text"]), ("Operating", "OK"))
        self.assertAlmostEqual(s["Lambda 2 Pump Current"]["value"], -0.01)
        self.assertAlmostEqual(s["Lambda 2 Battery Voltage"]["value"], 14.0)
        s = decode("3B6#3223000000140300")
        self.assertEqual(s["Lambda 1 value"]["text"], "NO READING")
        self.assertIn("RComp", s["Lambda 1 Error Code"]["text"])
        self.assertAlmostEqual(decode("3BE#55001388044C0100")["Absolute Exhaust Pressure"]["value"], 110)

    def test_lambda_frame_with_status_not_operating(self):
        frame = "3B6#32010373030C0500"
        s = decode(frame)["Lambda 1 value"]
        self.assertEqual((s["raw"], s["value"], s["text"]), (883, None, "NO READING"))
        path = self.file("h.log", "\n".join([f"can0 {frame}"] * 5))
        for args in ((frame,), (path, "--frames")):
            out = run_tool(tool, "decode", *args)[1]
            self.assertIn("Lambda 1 value = NO READING", out)
            self.assertNotIn("0.883", out)

    def test_lambda_range_leaves_out_no_reading(self):
        def rows(*frames):
            path = self.file("l.log", "\n".join(f"can0 3B6#{f}" for f in frames))
            data = json.loads(run_tool(tool, "decode", path, "--json")[1])["signals"]
            return {s["signal"]: s for s in data}["Lambda 1 value"], run_tool(tool, "decode", path)[1]
        good, cold, stopped = "32010373030C0600", "3223000000140500", "320103E8030C0100"
        s, text = rows(cold, good, stopped, good, cold)
        self.assertEqual((s["min"], s["max"], s["last"], s["frames"], s["no_reading"]), (0.883, 0.883, None, 5, 3))
        self.assertIn("no reading in 3 of 5 frames", text)
        s, text = rows(*[cold] * 5)
        self.assertEqual((s["min"], s["max"], s["no_reading"]), (None, None, 5))
        self.assertIn("NO READING", text)

    def test_free_ids_must_be_named(self):
        s = decode("259#01010064138807D0", "25A#0201020304050900", "--stream", "razor-pdm@600")
        self.assertEqual((s["PDM 1 HP Output 2 duty cycle"]["value"], s["PDM 1 HP Output 2 current"]["value"]), (50, 20))
        self.assertEqual((s["PDM 1 Keypad Function 11"]["value"], s["PDM 1 Keypad Function 16"]["value"]), (1, 9))
        s = decode("4B1#0221000004378C5A", "--stream", "di-driver@0x4B0")
        self.assertEqual(s["DI Driver 2 Inj1A/B Faults"]["text"], "LS Short A, Wiring Fault")
        self.assertEqual((s["DI Driver 2 FP Faults"]["text"], s["DI Driver 2 Temperature"]["value"]), ("Wiring Fault", 40))
        self.assertIn("free choice", run_tool(tool, "decode", "4B1#00", "--stream", "di-driver")[2])

    def test_gauge_and_dyno(self):
        s = decode("33#0384044C03E803E8", "35#FFE2000003000000", "--stream", "gauge-extra")
        self.assertAlmostEqual(s["Lambda Correction 1"]["value"], 10)
        self.assertEqual((s["GP Pressure 2"]["value"], s["GP Input Status"]["text"]), (-30, "GP Input 1, GP Input 2"))
        self.assertAlmostEqual(decode("7E0#0BB8000000000000")["Power"]["value"], 300)

    def test_obd_requests_are_no_dyno(self):
        for frames in (["7E0#0201050000000000"], ["7E0#0322F190AAAAAAAA", "7E0#3000000000000000"], ["7E1#02010C"],
                       ["7E0#0BB8000000000000", "7E8#0441057B00000000"], ["7DF#0201050000000000", "7E0#0BB8000000000000"]):
            with self.subTest(frames=frames):
                data = json.loads(run_tool(tool, "decode", *frames, "--json")[1])
                self.assertEqual((data["decoded"], data["signals"]), (0, []))
                self.assertIn("OBD-II", " ".join(data["assumed"]))
        self.assertAlmostEqual(decode("7E0#0201050000000000", "--stream", "dynolyze")["Power"]["value"], 51.3)
        data = json.loads(run_tool(tool, "decode", "7E0#020105DC09C42792", "--json")[1])      # 51.3 hp, 1013 mbar
        self.assertEqual(data["decoded"], 1)
        self.assertIn("dynolyze", " ".join(data["assumed"]))

    def test_undocumented_streams_are_refused_by_name(self):
        for name in tool.NOT_DOCUMENTED:
            code, _, err = run_tool(tool, "decode", "3E8#00", "--stream", name)
            self.assertEqual(code, 2)
            self.assertIn("cannot be decoded", err)

    def test_1000_that_is_no_generic_dash(self):
        code, out, _ = run_tool(tool, "decode", "3E8#5500AB0364006400")
        self.assertIn("0 of 1 frames decoded", out)
        self.assertIn("AiM Strada", out)

    def test_capture_formats_and_summary(self):
        lines = [f"({k / 20:.6f}) can0 3E8#{'0000' + (3000 + k).to_bytes(2, 'little').hex() + '64006400'}" for k in range(20)]
        lines += ["  can0  640   [2]  01 02", "garbage", "# comment"]
        path = self.file("c.log", "\n".join(lines))
        code, out, _ = run_tool(tool, "decode", path, "--json")
        data = json.loads(out)
        self.assertEqual((data["frames"], data["decoded"], data["unparsed_lines"], data["not_decoded_ids"]), (21, 20, 1, [0x640]))
        self.assertEqual([(s["min"], s["max"]) for s in data["signals"] if s["signal"] == "Engine Speed"], [(3000, 3019)])
        rows = {r["id"]: r for r in json.loads(run_tool(tool, "summary", path, "--json")[1])["ids"]}
        self.assertAlmostEqual(rows[1000]["hz"], 20)
        self.assertEqual((rows[1000]["changing_bytes"], rows[1000]["decoded_as"]), ([2], "generic-dash"))
        self.assertIn("Switch Board", rows[0x640]["documented_users"][0])

    def test_candump_x_lines(self):
        for flags in ("", "RX - -", "TX - -", "RX B -", "TX B E"):
            with self.subTest(flags=flags):
                path = self.file("x.log", f" (0.000000)  can0  {flags}  3E8   [8]  08 00 78 00 5E 01 E8 03\n")
                self.assertEqual(decode(path)["Oil Temp"]["value"], 70)

    def test_dash2pro_is_recognised_by_its_neighbours(self):
        out = run_tool(tool, "decode", "3E8#0000000000000000", "3E9#0000000000000000")[1]
        self.assertIn("decoded as dash2pro", out)

    def test_generic_dash_next_to_foreign_ids(self):
        frames = [f"3E8#{k:02X}00B80B64006400" for k in (0, 1, 2)]
        out = run_tool(tool, "decode", *frames, "3E9#03840000", "3EA#0000")[1]
        self.assertIn("3 of 5 frames decoded as generic-dash", out)
        self.assertEqual(decode(*frames, "3E9#03840000")["Engine Speed"]["value"], 3000)
        out = run_tool(tool, "decode", "3E8#0000012C828C8B96", "3E8#1770012C828C8B96", "3E9#0000000000000000")[1]
        self.assertIn("decoded as dash2pro", out)

    def test_layout(self):
        for name in tool.STREAMS:
            self.assertEqual(run_tool(tool, "layout", name)[0], 0)
        self.assertIn("1500 (0x5DC)", run_tool(tool, "layout", "generic-dash@1500")[1])
        self.assertIn("can-aerospace", run_tool(tool, "layout")[1])

    def test_no_two_signals_share_a_byte(self):
        for st in tool.STREAMS.values():
            used = {}
            for s in st.sigs:
                for b in range(s.byte, s.byte + s.size):
                    key = (s.ident, s.mux, b)
                    self.assertNotIn(key, used, f"{st.name}: {s.name} and {used.get(key)}")
                    self.assertLess(b, 8)
                    used[key] = s.name


class ConflictTest(unittest.TestCase):
    def test_clash(self):
        code, out, _ = run_tool(tool, "conflicts", "--ecu", "dash2pro", "--ecu", "haltech-ic7", "--json")
        self.assertEqual((code, [c["id"] for c in json.loads(out)["conflicts"]]), (1, [1001, 1002, 1003]))   # 1000 is not sent
        code, out, _ = run_tool(tool, "conflicts", "--ecu", "razor-pdm@600", "--device", "logger=0x25F,700-701")
        self.assertEqual(code, 1)
        self.assertIn("607 (0x25F)", out)

    def test_no_clash(self):
        code, out, _ = run_tool(tool, "conflicts", "--ecu", "generic-dash@1500", "--device", "box=1552")
        self.assertEqual(code, 0)
        self.assertIn("default of ECUMaster 8Ch EGT", out)
        self.assertEqual(run_tool(tool, "conflicts", "--device", "a=384", "--device", "b=384x")[0], 0)   # 11 and 29 bit

    def test_extended_range(self):
        for ids in ("384x-386x", "384-386x", "384x-386"):
            for other, code in (("385x", 1), ("385", 0)):
                self.assertEqual(run_tool(tool, "conflicts", "--device", f"a={ids}", "--device", f"b={other}")[0], code,
                                 (ids, other))

    def test_range_across_the_standard_limit(self):
        self.assertEqual(run_tool(tool, "conflicts", "--device", "a=2040-2050", "--device", "b=2041")[0], 1)

    def test_stream_spellings(self):
        self.assertEqual(run_tool(tool, "conflicts", "--ecu", "generic_dash@1000")[0], 0)

    def test_chosen_id_of_streams_without_byte_layout(self):
        for name, usual in (("aim-strada", 1000), ("kms_display", 40), ("microtech", 16)):
            for ecu, device, code in ((name, usual, 1), (f"{name}@{usual}", usual, 1), (f"{name}@1234", 1234, 1),
                                      (f"{name}@0x4D2", 1234, 1), (f"{name}@1234", usual, 0)):
                self.assertEqual(run_tool(tool, "conflicts", "--ecu", ecu, "--device", str(device))[0], code, (ecu, device))
        for name in ("haltech-ic7", "can-aerospace"):
            code, _, err = run_tool(tool, "conflicts", "--ecu", f"{name}@864")
            self.assertEqual(code, 2)
            self.assertIn("fixed", err)

    def test_lambda_programming_ids(self):
        self.assertIn("must stay free", run_tool(tool, "conflicts", "--ecu", "can-lambda", "--device", "960")[1])
        self.assertEqual(run_tool(tool, "conflicts")[0], 2)
        for args, code in ((("--ecu", "generic-dash@960"), 1), (("--ecu", "razor-pdm@100"), 1), (("--device", "a=960x"), 0),
                           ((), 0)):
            self.assertEqual(run_tool(tool, "conflicts", "--ecu", "can-lambda", *args)[0], code, args)


if __name__ == "__main__":
    unittest.main()
