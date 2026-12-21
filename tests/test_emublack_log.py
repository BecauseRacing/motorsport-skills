"""Tests for emublack_log.py on synthetic Log definitions and synthetic logs (no vendor data).

The binary logs are written with the layout rule the script states: gzip, 12-byte header (magic
82 60 44 22, uint32 5, uint32 frame count), frames of the definition's packed channels, zero padding
and a 4-byte tail whose first word counts seconds."""

from __future__ import annotations

import gzip
import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-black/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emublack_defs as ed  # noqa: E402
import emublack_log as tool  # noqa: E402
import emublack_project as project_tool  # noqa: E402
from test_emublack_defs import build_client, project_xml, run_tool  # noqa: E402

LISTS = """
      <paramlist name="yesNo" export="0">
        <list name="NO" value="0"/>
        <list name="YES" value="1"/>
      </paramlist>
      <paramlist name="emuState" export="0">
        <list name="UNKNOWN" value="0"/>
        <list name="INACTIVE" value="1"/>
        <list name="CRANKING" value="2"/>
        <list name="AFTERSTART" value="3"/>
        <list name="RUNNING" value="4"/>
      </paramlist>
      <paramlist name="engineProtection" export="0" bitfield="1">
        <list name="NONE" value="0"/>
        <list name="CLT" value="1"/>
        <list name="EGT" value="2"/>
      </paramlist>"""
IGN_PLAIN = """
      <paramlist name="ignError" export="0">
        <list name="NO ERROR" value="0"/>
        <list name="TOOTH OUT OF RANGE" value="1"/>
        <list name="CAM SYNC ERROR" value="4"/>
      </paramlist>"""
IGN_BITS = """
      <paramlist name="ignError" export="0" bitfield="1">
        <list name="NO ERROR" value="0"/>
        <list name="TOOTH OUT OF RANGE" value="1"/>
        <list name="UNEXPECTED MISSING TOOTH" value="2"/>
        <list name="FALSE SEC TRIGGER, FILTERED" value="5"/>
      </paramlist>"""
CHANNELS = """
      <symbol name="frameStamp" storage="word" type="value" divider="1" unit="" group="Debug"/>
      <symbol name="RPM" storage="word" type="value" divider="1" unit="rpm" gaugeMin="0" gaugeMax="9000"/>
      <symbol name="MAP" storage="word" type="value" divider="1" unit="kPa" gaugeMin="0" gaugeMax="400"/>
      <symbol name="TPS" storage="ubyte" type="value" divider="1" unit="%" gaugeMin="0" gaugeMax="100"/>
      <symbol name="IAT" storage="sbyte" type="value" divider="1" unit="°C" gaugeMin="-40" gaugeMax="120"/>
      <symbol name="Batt" storage="word" type="value" divider="37" unit="V" gaugeMin="8" gaugeMax="20" userName="Battery voltage"/>
      <symbol name="TPSRate" storage="sbyte" type="value" divider="1" unit="%/s" gaugeMin="-120" gaugeMax="120"/>
      <symbol name="VE" storage="word" type="value" divider="10" unit="%" gaugeMin="0" gaugeMax="200"/>
      <symbol name="wboLambda" storage="ubyte" type="value" divider="128" unit="λ" gaugeMin="0.5" gaugeMax="1.3" userName="Lambda"/>
      <symbol name="lambdaTarget" storage="ubyte" type="value" divider="100" unit="λ" gaugeMin="0.7" gaugeMax="1.3"/>
      <symbol name="egoCorrection" storage="ubyte" type="value" divider="2" unit="%" gaugeMin="75" gaugeMax="125"/>
      <symbol name="CLT" storage="sword" type="value" divider="1" unit="°C" gaugeMin="-40" gaugeMax="220"/>
      <symbol name="fuelCut" storage="ubyte:1" type="paramList:yesNo" divider="1" unit=""/>
      <symbol name="fcrOverrun" storage="ubyte:1" type="paramList:yesNo" divider="1" unit=""/>
      <symbol name="lambdaIsValid" storage="ubyte:1" type="paramList:yesNo" divider="1" unit=""/>
      <symbol name="EMUState" storage="ubyte:3" type="paramList:emuState" divider="1" unit="" userName="ECU State"/>
      <symbol name="ignError" storage="ubyte" type="paramList:ignError" divider="1" unit=""/>
      <symbol name="lambdaErrorMult" storage="sbyte" type="value" offset="1" divider="200" unit="%" gaugeMin="0.5" gaugeMax="1.5"/>
"""
NEWER = """
      <symbol name="engineProtection" storage="ubyte" type="paramList:engineProtection" divider="1" unit=""/>
      <symbol name="analogIn1" storage="ubyte" type="value" divider="51" unit="V" gaugeMin="0" gaugeMax="5"/>
"""


def log_def(newer: bool = True, ign: str = IGN_PLAIN) -> str:
    return (f"<log>\n  <frameData>\n    <bitfields name=\"flags1\"><bitfield name=\"Was reset\" value=\"1\"> </bitfield>"
            f"</bitfields>\n    <variables>{CHANNELS}{NEWER if newer else ''}{LISTS}{ign}\n    </variables>\n"
            f"  </frameData>\n  <presets><preset name=\"Fuel\"><symbol name=\"RPM\"/></preset></presets>\n</log>\n")


FRAME = 32      # 23 bytes of channels (2.175 here), 5 bytes padding, 4 bytes tail
N = 500
JUMP = 400      # frameStamp restarts here; the tail counter jumps 30 s further
VE_ROWS = [[40.0, 42.0, 44.0], [45.0, 47.0, 49.0]]   # project_xml veTable: X mapBins 20 50 100, Y rpmBins 1000 3000


def ve_at(map_kpa: float, rpm: float) -> float:
    xs, ys = [20.0, 50.0, 100.0], [1000.0, 3000.0]
    return tool.interp(VE_ROWS, xs, ys, map_kpa, rpm)


def rows(n: int = N) -> list:
    out = []
    for i in range(n):
        rpm = 2000 + 900 * math.sin(i / 40)
        cut = 200 <= i < 220
        out.append({
            "frameStamp": (i if i < JUMP else i + 1000) & 0xFFFF, "RPM": round(rpm), "MAP": 50,
            "TPS": 0 if 300 <= i < 340 else 20 + i % 15, "IAT": 30, "Batt": round(13.8 * 37), "TPSRate": 0,
            "VE": round(ve_at(50, round(rpm)) * 10), "wboLambda": 255 if cut else 135 + i % 13, "lambdaTarget": 100,
            "egoCorrection": 200, "CLT": min(85, 40 + i), "fuelCut": int(cut), "fcrOverrun": int(cut),
            "lambdaIsValid": 1, "EMUState": 4, "ignError": 1 if i == 450 else 0,
            "engineProtection": 1 if 460 <= i < 470 else 0, "lambdaErrorMult": -14, "analogIn1": 100 + i % 20,
            "_tail": 100 + i // 25 + (30 if i >= JUMP else 0)})
    return out


def frames(ld: ed.LogDef, data: list, frame: int = FRAME, tail: bool = True) -> bytes:
    fields, _ = ed.frame_layout(ld.channels)
    out = bytearray()
    for row in data:
        fr = bytearray(frame)
        for ch, off, bit, bits in fields:
            v = int(row.get(ch.name, 0))
            if bit is not None:
                unit = int.from_bytes(fr[off:off + ch.size], "little") | ((v & ((1 << bits) - 1)) << bit)
                fr[off:off + ch.size] = unit.to_bytes(ch.size, "little")
            else:
                fr[off:off + ch.size] = (v & ((1 << (8 * ch.size)) - 1)).to_bytes(ch.size, "little")
        if tail:
            fr[-4:-2] = struct.pack("<H", row["_tail"])
            fr[-2:] = b"\x00\x01"
        out += fr
    return bytes(out)


class LogCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        for cache in (ed._INDEX, ed._DEFS, ed._NAMES, ed._LOGS):
            cache.clear()
        client = build_client(self.dir / "v2client", "V2")
        (client / "XML/Log/version2_175.xml").write_text(log_def(), encoding="utf-8")
        (client / "XML/Log/version2_100.xml").write_text(log_def(newer=False), encoding="utf-8")
        self.client = str(client)
        self.ld = ed.load_log_definition(client / "XML/Log/version2_175.xml")

    def write_log(self, name: str = "run.emublog", data: list = None, magic: bytes = bytes.fromhex("82604422"),
                  frame: int = FRAME, compress: bool = True, count: int = None) -> str:
        data = rows() if data is None else data
        body = magic + struct.pack("<II", 5, len(data) if count is None else count) + frames(self.ld, data, frame)
        p = self.dir / name
        p.write_bytes(gzip.compress(body) if compress else body)
        return str(p)

    def project(self, version: str = "2.175") -> str:
        p = self.dir / "car.emub"
        p.write_text(project_xml(version=version, rpm=7000), encoding="utf-8")
        return str(p)

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)


class BinaryTest(LogCase):
    def test_layout_by_fit_with_evidence(self):
        code, out = self.run_tool("info", self.write_log(), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("magic 82 60 44 22 (as in the V2 samples), uint32 5, uint32 500", out)
        self.assertIn("500 frames of 32 bytes", out)
        self.assertIn("version2_175.xml (2.175) (by fit: 1 of 2 V2 Log definitions pass", out)
        self.assertIn("frame bytes 23..27 are 0 in every sampled frame", out)
        self.assertIn("decoded, fitted layout (PARTIAL: 9 bytes per frame are not in the definition)", out)
        self.assertRegex(out, r"a counter, 100 \.\. 149, \+1 every 2\d\.\d+ frames")
        self.assertIn("2 segment(s)", out)
        self.assertIn("segment 1: 0 .. 15.96 s, 400 frames", out)
        self.assertIn("no frames from 15.96 s to 46 s; gap taken from the tail counter [assumed]", out)
        self.assertIn("segment 2: 46 .. 49.96 s, 100 frames", out)
        self.assertIn("firmware version in the file: none found", out)

    def test_channels_decode_scaling_bits_and_offset(self):
        code, out = self.run_tool("show", self.write_log(), "--client", self.client, "--at", "0", "--window", "0",
                                  "-c", "Batt,EMUState,lambdaIsValid,lambdaErrorMult,TPS")
        self.assertEqual(code, 0, out)
        self.assertIn("13.81", out)            # 511 / 37
        self.assertIn("4 RUNNING", out)
        self.assertIn("1 YES", out)
        self.assertIn("0.93", out)                # V2 rule: raw / divider + offset
        code, out = self.run_tool("stats", self.write_log(), "--client", self.client, "-c", "RPM,CLT",
                                  "--where", "CLT >= 85 and not fuelCut")
        self.assertEqual(code, 0, out)
        self.assertIn("rows selected: 435 of 500", out)

    def test_older_definition_decodes_only_the_shared_leading_fields(self):
        code, out = self.run_tool("info", self.write_log(), "--client", self.client, "--version", "2.100")
        self.assertEqual(code, 0, out)
        self.assertIn("version2_100.xml, chosen from --version 2.100, does not fit", out)
        self.assertIn("frame bytes 21..27 should be padding but", out)
        code, out = self.run_tool("channels", self.write_log(), "--client", self.client, "--version", "2.100")
        self.assertIn("PARTIAL", out)
        self.assertIn("lambdaErrorMult", out)
        self.assertNotIn("analogIn1", out)

    def test_definition_override(self):
        code, out = self.run_tool("info", self.write_log(), "--definition",
                                  str(Path(self.client) / "XML/Log/version2_175.xml"))
        self.assertEqual(code, 0, out)
        self.assertIn("from --definition", out)
        self.assertIn("decoded, fitted layout", out)

    def test_refusals(self):
        bad = self.write_log("bad.emublog", magic=b"ABCD")
        code, out = self.run_tool("info", bad, "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("NOT the V2 sample magic", out)
        self.assertIn("refused", out)
        code, out = self.run_tool("channels", bad, "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("no channels decoded", out)
        odd = self.write_log("odd.emublog", count=7)
        code, out = self.run_tool("info", odd, "--client", self.client)
        self.assertIn("is not a multiple of the header frame count 7", out)
        code, out = self.run_tool("info", self.write_log("nocl.emublog"))
        self.assertIn("container only: no --client", out)
        self.assertIn("rises by 1 except at 1 frame(s)", out)
        broken = self.dir / "trunc.emublog"
        broken.write_bytes(Path(self.write_log("whole.emublog")).read_bytes()[:-200])
        code, out = self.run_tool("info", str(broken), "--client", self.client)
        self.assertIn("gzip stream ends early", out)

    def test_edl_is_not_read(self):
        for ext in (".bgc", ".bg3", ".bgg"):
            p = self.dir / f"x{ext}"
            p.write_bytes(b"\x00\x01")
            code, out = self.run_tool("info", str(p))
            self.assertEqual(code, 2)
            self.assertIn("not documented", out)
            self.assertIn("export CSV", out)

    def test_v3_and_classic_untested_and_refused_without_a_fitting_definition(self):
        code, out = self.run_tool("info", self.write_log("run.emublog3"), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn(".emublog3 support is UNTESTED", out)
        self.assertIn("none of 0 V3 Log definitions fits", out)
        code, out = self.run_tool("info", self.write_log("run.emulog"), "--client", self.client)
        self.assertIn(".emulog support is UNTESTED", out)

    def test_v3_decodes_when_it_fits_and_prints_both_offset_readings(self):
        v3 = build_client(self.dir / "v3client")
        (v3 / "XML/Log/version3_061.xml").write_text(log_def(ign=IGN_BITS), encoding="utf-8")
        ed._INDEX.clear()
        data = rows()
        data[450]["ignError"] = 13      # 1 + 4 + 8: two masks only the V3 help names
        path = self.write_log("run.emublog3", data=data)
        code, out = self.run_tool("channels", path, "--client", str(v3), "lambdaErrorMult")
        self.assertEqual(code, 0, out)
        self.assertIn("UNTESTED", out)
        self.assertIn("alt -0.065", out)         # (raw + offset) / divider
        code, out = self.run_tool("events", path, "--client", str(v3), "--kind", "sync")
        self.assertEqual(code, 1, out)
        self.assertIn("+TOOTH OUT OF RANGE +CAM SYNC ERROR (per help, not in the definition) +CAM SYNC ERROR, "
                      "TOOTH OUT OF RANGE (per help, not in the definition)", out)


class AnalysisTest(LogCase):
    def test_events(self):
        code, out = self.run_tool("events", self.write_log(), "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("reset: frameStamp jumps 1 time(s)", out)
        self.assertIn("cut: fuelCut", out)
        self.assertIn("0 NO -> 1 YES", out)
        self.assertIn("sync: ignError", out)
        self.assertIn("0 NO ERROR -> 1 TOOTH OUT OF RANGE", out)
        self.assertIn("protection: engineProtection", out)
        self.assertIn("+CLT", out)
        self.assertIn("cut episodes (1)", out)
        self.assertIn("fuelCut; fcrOverrun", out)

    def test_events_reports_a_fault_that_never_changes(self):
        data = rows()
        for r in data:
            r["ignError"] = 1
        code, out = self.run_tool("events", self.write_log(data=data), "--client", self.client, "--kind", "sync")
        self.assertEqual(code, 1, out)
        self.assertIn("already set at the first sample: 1 TOOTH OUT OF RANGE", out)

    def test_bad_arguments_and_csv_are_input_errors(self):
        code, out = self.run_tool("events", self.write_log(), "--client", self.client, "--kind", "cuts")
        self.assertEqual(code, 2, out)
        self.assertIn("--kind: unknown cuts", out)
        p = self.dir / "quote.csv"
        p.write_text('a,b\n1,2\n"' + "1,2\n" * 50000, encoding="utf-8")
        code, out = self.run_tool("info", str(p))
        self.assertEqual(code, 2, out)
        self.assertIn("not readable as CSV", out)

    def test_clipped_and_natural_stops(self):
        code, out = self.run_tool("clipped", self.write_log(), "--client", self.client)
        self.assertEqual(code, 0, out)   # the lambda runs at the storage end all fall in the fuel cut
        self.assertIn("wboLambda: at 1.9922 = storage maximum", out)
        self.assertIn("every run is during a fuel cut: free air, expected (not counted)", out)
        self.assertNotIn("TPS: at 0", out)
        self.assertIn("TPS", out.split("not listed (--all):")[1])
        code, out = self.run_tool("clipped", self.write_log(), "--client", self.client, "--all")
        self.assertIn("TPS: at 0 = its own minimum", out)

    def test_clipped_lambda_outside_a_fuel_cut_counts(self):
        data = rows()
        for r in data[100:130]:
            r["wboLambda"] = 255
        code, out = self.run_tool("clipped", self.write_log(data=data), "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("wboLambda: at 1.9922 = storage maximum", out)
        self.assertNotIn("every run is during a fuel cut", out)

    def test_ve_counts_exclusions_and_writes_an_applicable_changes_file(self):
        proj = self.project()
        out_json = self.dir / "ve.json"
        code, out = self.run_tool("ve", self.write_log(), "--client", self.client, "--project", proj,
                                  "--out", str(out_json), "--max-step", "20", "--min-samples", "5")
        self.assertEqual(code, 0, out)
        self.assertIn("The V2 help publishes a fuel equation", out)
        self.assertIn("still the ratio of measured to target lambda\n  [assumed]", out)
        self.assertNotIn("V3 help and guide publish no fuel equation", out)
        self.assertIn("engine not running", out)
        self.assertRegex(out, r"\s20\s+fuel or spark cut")
        self.assertRegex(out, r"\s30\s+cold: CLT below 70 C")
        self.assertIn("trim at its limit", out)
        self.assertNotIn("logged VE differs", out)
        self.assertTrue(out.rstrip().splitlines()[-1].startswith("verdict: "))
        spec = json.loads(out_json.read_text())
        cells = spec["changes"][0]["cells"]
        self.assertEqual(spec["changes"][0]["name"], "veTable")
        self.assertTrue(cells and all(c["value"] > VE_ROWS[c["row"]][c["col"]] for c in cells))
        new = self.dir / "new.emub"
        code, applied = run_tool(project_tool.main, "apply", proj, str(out_json), "-o", str(new), "--client",
                                 self.client)
        self.assertEqual(code, 0, applied)
        code, out = self.run_tool("ve", self.write_log(), "--client", self.client, "--project", proj,
                                  "--out", str(out_json))
        self.assertEqual(code, 2)
        self.assertIn("never overwrites", out)

    def test_ve_needs_project(self):
        code, out = self.run_tool("ve", self.write_log(), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("needs --project", out)

    def test_match(self):
        code, out = self.run_tool("match", self.write_log(), "--client", self.client, "--project", self.project())
        self.assertEqual(code, 0, out)
        self.assertIn("ok   version: definition of the project's version (2.175, version2_175.xml) fits the frame "
                      "size; the file holds no firmware version, so this does not prove the log came from this "
                      "firmware", out)
        self.assertIn("ok   VE follows veTable", out)
        self.assertIn("verdict: fits", out)
        code, out = self.run_tool("match", self.write_log(), "--client", self.client, "--project",
                                  self.project("2.100"))
        self.assertIn("NO   version: definition of the project's version (2.100, version2_100.xml) does not fit", out)
        self.assertIn("PARTIAL", out)

    def test_decode(self):
        code, out = self.run_tool("decode", "engineProtection", "3", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("3 = 0x3, set: CLT + EGT", out)
        self.assertIn("documented (V3 help", out)
        code, out = self.run_tool("decode", "ECU State", "2", "--client", self.client)
        self.assertIn("2 = CRANKING", out)
        code, out = self.run_tool("decode", "Batt", "511", "--client", self.client)
        self.assertIn("raw 511 = 13.81 V", out)
        code, out = self.run_tool("decode", "nothing", "1", "--client", self.client)
        self.assertEqual(code, 2)

    def test_export_and_never_overwrite(self):
        target = self.dir / "out.csv"
        code, out = self.run_tool("export", self.write_log(), "--client", self.client, "-o", str(target),
                                  "-c", "RPM,EMUState", "--text", "--every", "1")
        self.assertEqual(code, 0, out)
        text = target.read_text().splitlines()
        self.assertEqual(text[0], "Time [s],RPM [rpm],EMUState")
        self.assertTrue(text[1].endswith(",RUNNING"))
        code, out = self.run_tool("info", str(target), "--client", self.client)   # reads its own export back
        self.assertEqual(code, 0, out)
        self.assertIn("unit row: no", out)
        code, out = self.run_tool("export", self.write_log(), "--client", self.client, "-o", str(target))
        self.assertEqual(code, 2)
        self.assertIn("never overwrites", out)

    def test_where_empty_cells_and_bit(self):
        csv_path = self.dir / "gaps.csv"
        csv_path.write_text("Time;RPM;MAP\n0;1000;50\n0,04;1100;\n0,08;1200;70\n", encoding="utf-8")
        base = ("stats", str(csv_path), "--client", self.client, "-c", "RPM", "--hold", "0")
        _, yes = self.run_tool(*base, "--where", "MAP > 40")
        _, no = self.run_tool(*base, "--where", "not MAP > 40")
        self.assertIn("rows selected: 2 of 3", yes)
        self.assertIn("rows selected: 0 of 3", no)
        _, out = self.run_tool(*base, "--where", "bit(RPM, 3)")
        self.assertIn("rows selected: 2 of 3", out)   # 1000 and 1100 have bit 3 set, 1200 does not
        code, out = self.run_tool(*base, "--where", "RPM >")
        self.assertEqual(code, 2)


class CsvTest(LogCase):
    def test_semicolon_decimal_comma_unit_row_and_texts(self):
        p = self.dir / "export.csv"
        lines = ["EMU Black export", "Time;RPM;Lambda;ECU State;Unknown thing", "s;rpm;λ;;"]
        lines += [f"{i * 0.04:.2f}".replace(".", ",") + f";{1000 + i};0,9{i % 10};RUNNING;1" for i in range(30)]
        p.write_text("\n".join(lines) + "\n", encoding="cp1252", errors="replace")
        code, out = self.run_tool("info", str(p), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("CSV support is UNTESTED", out)
        self.assertIn("column separator: semicolon", out)
        self.assertIn("decimal mark: ','", out)
        self.assertIn("unit row: yes", out)
        self.assertIn("header row: row 2 (1 row(s) before it skipped)", out)
        self.assertIn("time: column 'Time', unit s", out)
        self.assertIn("columns matched: 3 of 4", out)
        self.assertIn("EMUState: 30 option texts mapped", out)
        self.assertIn("'Unknown thing': no channel of this name", out)
        code, out = self.run_tool("stats", str(p), "--client", self.client, "-c", "wboLambda,rpm")
        self.assertIn("0.945", out)

    def test_csv_of_mostly_option_texts_reads_back(self):
        # export --text of mostly state channels: each data row is under half numbers
        p = self.dir / "states.csv"
        p.write_text("Time [s],EMUState,Flag A,Flag B\n"
                     + "".join(f"{i * 0.04:.2f},RUNNING,NO,YES\n" for i in range(20)), encoding="utf-8")
        code, out = self.run_tool("info", str(p), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("header row: row 1", out)
        self.assertIn("unit row: no", out)
        self.assertIn("EMUState: 20 option texts mapped", out)

    def test_csv_without_client_and_time_in_ms(self):
        p = self.dir / "plain.csv"
        p.write_text("time,RPM\n" + "".join(f"{i * 40},{1000 + i}\n" for i in range(20)), encoding="utf-8")
        code, out = self.run_tool("info", str(p))
        self.assertEqual(code, 0, out)
        self.assertIn("whole numbers with steps of 1 or more read as ms", out)
        self.assertIn("none (no --client)", out)


class HelpTest(LogCase):
    def test_help_states_what_is_untested(self):
        parser = tool.build_parser()
        text = parser.format_help()
        for word in (".emublog3", "UNTESTED", "EDL-1", "--where"):
            self.assertIn(word, text)
        sub = parser._subparsers._group_actions[0].choices
        self.assertEqual(set(sub), {"info", "channels", "stats", "show", "events", "clipped", "ve", "match",
                                    "decode", "export"})
        self.assertIn("UNTESTED", sub["info"].format_help())

    def test_no_pycache_in_scripts(self):
        self.assertFalse((SCRIPTS / "__pycache__").exists())


class ReviewFixTest(LogCase):
    def test_decode_channel_json(self):
        code, out = self.run_tool("decode", "Batt", "511", "--client", self.client, "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertEqual((data["channel"], data["raw"], data["unit"]), ("Batt", 511, "V"))
        self.assertAlmostEqual(data["value"], 13.81, places=2)

    def test_decode_negative_bit_field_value(self):
        code, out = self.run_tool("decode", "engineProtection", "-1", "--client", self.client)
        self.assertEqual(code, 2, out)
        self.assertIn("engineProtection is a bit field; give a value of 0 or more", out)
        self.assertNotIn("0x-", out)

    def test_bit_field_option_text_reads_as_its_mask(self):
        path = self.dir / "bits.xml"
        path.write_text(log_def(ign=IGN_BITS), encoding="utf-8")
        pl = ed.load_log_definition(path).paramlists["ignError"]
        for text, want in (("FALSE SEC TRIGGER, FILTERED", 16), ("TOOTH OUT OF RANGE", 1), ("NO ERROR", 0),
                           ("TOOTH OUT OF RANGE + FALSE SEC TRIGGER, FILTERED", 17)):
            self.assertEqual(tool.text_value(pl, text), want, text)
            self.assertEqual(tool.text_value(pl, tool.option_text(pl, want)), want, text)
        for want in (13, 64, 65):       # masks only the V3 help names, and bits nothing names
            self.assertEqual(tool.text_value(pl, tool.option_text(pl, want)), want, tool.option_text(pl, want))
        self.assertEqual(tool.text_value(self.ld.paramlists["emuState"], "RUNNING"), 4)
        blank = ed.Paramlist("miscFlags", [ed.Option(1, "PER INJ FC"), ed.Option(4, "")], bitfield=True)
        self.assertEqual(tool.option_text(blank, 9), "PER INJ FC + unknown bits 0x8")
        self.assertEqual(tool.text_value(blank, tool.option_text(blank, 9)), 9)

    def test_option_texts_that_are_or_begin_with_numbers_read_back(self):
        def cell_value(pl, cell):       # as read_csv reads a cell: a number first, else option text
            v = tool.to_float(cell, ".")
            return v if tool.finite(v) else tool.text_value(pl, cell)
        knock = ed.Paramlist("knockIntegrator", [ed.Option(i, f"{40 + 5 * i} uSec") for i in range(32)])
        tbl = ed.Paramlist("tblSet", [ed.Option(0, "1"), ed.Option(1, "2")])
        self.assertEqual(tool.text_value(knock, "40 uSec"), 0)
        self.assertEqual(tool.text_value(knock, "0 40 uSec"), 0)     # as show prints it
        self.assertEqual(tool.option_text(tbl, 0), "0 1")
        self.assertEqual(tool.option_text(tbl, 5), "5")
        for pl in (knock, tbl):
            for o in pl.options:
                self.assertEqual(cell_value(pl, tool.option_text(pl, o.value)), o.value, (pl.name, o.name))

    def test_export_onto_its_input(self):
        log = self.write_log()
        code, out = self.run_tool("export", log, "--client", self.client, "-o", log)
        self.assertEqual(code, 2, out)
        self.assertIn("--output must differ from the input", out)

    def test_held_returns_the_stored_values(self):
        _, log = tool.load(tool.build_parser().parse_args(["stats", self.write_log(), "--client", self.client]))
        c = log.col("RPM")
        self.assertIs(log.held(c), c.values)

    def test_plausibility_memo_gives_the_same_evidence(self):
        c = tool.read_container(self.write_log(), "V2")
        sample, ns = tool.sample_frames(c)
        plain = tool.check_fit(c, self.ld, sample, ns)
        memo: dict = {}
        tool.check_fit(c, self.ld, sample, ns, memo=memo)
        again = tool.check_fit(c, self.ld, sample, ns, memo=memo)
        self.assertTrue(memo)
        self.assertEqual((plain.plausible, plain.evidence, plain.fail_offset),
                         (again.plausible, again.evidence, again.fail_offset))


class BlindTest2LogTest(LogCase):
    def test_channels_pattern_is_a_glob_or_substring_never_a_regex(self):
        log = self.write_log()
        code, out = self.run_tool("channels", log, "*att*", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("Batt", out)
        for pat in ("*ut*", "(", "[", "+", "a{2", "\\"):
            code, out = self.run_tool("channels", log, pat, "--client", self.client)
            self.assertEqual(code, 0, f"{pat}: {out}")
            self.assertNotIn("internal error", out)
        code, out = self.run_tool("channels", log, "(", "--client", self.client)
        self.assertIn("no channel matches '('", out)
        self.assertTrue(tool.name_match("Batt", "rpm|batt"))
        self.assertTrue(tool.name_match("wboLambda", "LAMBDA"))
        self.assertFalse(tool.name_match("RPM", "*x*"))

    def test_user_strings_never_end_as_internal_errors(self):
        log = self.write_log()
        for args in (("stats", log, "-c", "(,["), ("stats", log, "--where", "RPM > ["),
                     ("show", log, "--where", "*"), ("show", log, "-c", "a{2")):
            code, out = self.run_tool(*args, "--client", self.client)
            self.assertEqual(code, 2, f"{args}: {out}")
            self.assertNotIn("internal error", out)

    def test_decode_value_must_be_a_number(self):
        code, out = self.run_tool("decode", "EMUState", "RPM", "--client", self.client)
        self.assertEqual(code, 2, out)
        self.assertIn("a number (decimal or 0x hex)", out)
        code, out = self.run_tool("decode", "engineProtection", "1.5", "--client", self.client)
        self.assertEqual(code, 2, out)
        self.assertIn("give an integer", out)
        code, out = self.run_tool("decode", "engineProtection", "0x3", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("3 = 0x3, set: CLT + EGT", out)
        code, out = self.run_tool("decode", "Batt", "0x1FF", "--client", self.client)
        self.assertIn("raw 511 = 13.81 V", out)
        code, out = self.run_tool("decode", "EMUState", "RPM")
        self.assertIn("decode takes a channel or list name and a number", out)


if __name__ == "__main__":
    unittest.main()


LAMBDA_DEF = ('<symbol name="lambdaTable" storage="ubyte" width="3" height="2" divider="100" unit="λ" min="0" '
              'max="255" default="64" desc="Lambda" xBins="mapBins" yBins="rpmBins"/>\n    </tables>')
FLAT_CHANNEL = ('      <symbol name="oilPressure" storage="ubyte" type="value" divider="10" unit="bar" group="Pressure" '
                'gaugeMin="0" gaugeMax="10"/>\n      <symbol name="canEGT1" storage="ubyte" type="value" divider="-4" '
                'offset="200" unit="°C" group="EGT"/>\n      <symbol name="analogIn5" storage="ubyte" type="value" '
                'divider="51" unit="V" group="Analog inputs"/>\n      <symbol name="lcBoostTarget" storage="ubyte" '
                'type="value" divider="1" unit="kPa" group="Pressure"/>\n')


class BlindTestFixesTest(LogCase):
    """Changes after the blind tests: ve / match on a log the project did not make, segments in info, flat
    sensors in clipped."""

    def other_project(self, ve: str = "258 258 258 258 258 258 ") -> str:
        p = self.dir / "other.emub"
        p.write_text(project_xml(version="2.175", rpm=7000, ve=ve), encoding="utf-8")
        return str(p)

    def test_ve_not_applicable_without_force_and_with_force(self):
        out_json = self.dir / "ve.json"
        code, out = self.run_tool("ve", self.write_log(), "--client", self.client, "--project", self.other_project(),
                                  "--out", str(out_json), "--min-samples", "5")
        self.assertEqual(code, 1, out)
        self.assertIn("NO VE follows veTable", out)
        self.assertNotIn("Y (row)", out)                       # no cell list
        self.assertFalse(out_json.exists())
        self.assertIn("not written: ", out)
        self.assertTrue(out.rstrip().splitlines()[-1].startswith(
            "verdict: NOT APPLICABLE: the log does not follow this project (VE matches in 0 % of samples"), out)
        code, out = self.run_tool("ve", self.write_log("b.emublog"), "--client", self.client, "--project",
                                  self.other_project(), "--out", str(out_json), "--min-samples", "5", "--force")
        self.assertEqual(code, 1, out)
        self.assertLess(out.index("WARNING (--force): the log does not follow this project"), out.index("Y (row)"))
        spec = json.loads(out_json.read_text())
        n = len(spec["changes"][0]["cells"])
        last = out.rstrip().splitlines()[-1]
        self.assertTrue(last.startswith("verdict: NOT APPLICABLE: the log does not follow this project"), last)
        self.assertTrue(last.endswith(f"; under --force {n} cell(s) listed and written to {out_json}"), last)
        self.assertEqual(list(spec)[0], "warning")
        self.assertIn("does not follow this project", spec["warning"])
        new = self.dir / "forced.emub"
        code, applied = run_tool(project_tool.main, "apply", self.other_project(), str(out_json), "-o", str(new),
                                 "--client", self.client)
        self.assertEqual(code, 0, applied)
        self.assertIn("WARNING from the changes file: --force: the log does not follow", applied)

    def test_ve_method_note_per_line(self):
        self.assertIn("V3 help and guide publish no fuel equation", "\n".join(tool.ve_text("V3")))
        v2 = "\n".join(tool.ve_text("V2"))
        self.assertIn("V2 help publishes a fuel equation with VE as a factor and the lambda target as a divisor", v2)
        self.assertIn("[assumed]", v2)
        classic = "\n".join(tool.ve_text("Classic"))
        self.assertIn("no lambda target term", classic)
        self.assertNotIn("V3 help", classic)

    def test_match_table_checks_decide(self):
        code, out = self.run_tool("match", self.write_log(), "--client", self.client, "--project", self.other_project())
        self.assertEqual(code, 1, out)
        self.assertIn("ok   line", out)                         # the other checks agree ...
        self.assertIn("NO   VE follows veTable", out)
        self.assertIn("verdict: does NOT fit (VE matches in 0 % of samples)", out)   # ... the VE check decides
        self.assertNotIn("partly fits", out)

    def test_match_lambda_target_table(self):
        defs = Path(self.client) / "XML/Project/version2_175.xml"
        defs.write_text(defs.read_text(encoding="utf-8").replace("    </tables>", "      " + LAMBDA_DEF, 1),
                        encoding="utf-8")
        for cache in (ed._INDEX, ed._DEFS, ed._NAMES):
            cache.clear()
        for name, cells, ok in (("same.emub", "64 64 64 64 64 64 ", True), ("lean.emub", "55 55 55 55 55 55 ", False)):
            p = self.dir / name
            p.write_text(project_xml(version="2.175", rpm=7000, tables_extra=(
                f'\n    <symbol name="lambdaTable" storage="ubyte" width="3" height="2" data="{cells}"/>')),
                encoding="utf-8")
            code, out = self.run_tool("match", self.write_log(name + ".emublog"), "--client", self.client,
                                      "--project", str(p))
            if ok:
                self.assertIn("ok   lambdaTarget follows lambdaTable", out)
                self.assertIn("lambdaTarget is the final target and may include corrections", out)
                self.assertIn("verdict: fits", out)
            else:
                self.assertIn("NO   lambdaTarget follows lambdaTable", out)
                self.assertIn("verdict: does NOT fit (VE matches in 100 % of samples, lambda target in 0 %)", out)

    def test_info_segments_and_events_gap(self):
        code, out = self.run_tool("info", self.write_log(), "--client", self.client, "--json")
        segs = json.loads(out)["segments"]
        self.assertEqual([s["frames"] for s in segs], [400, 100])
        self.assertEqual(segs[0]["gap_after"]["source"], "taken from the tail counter [assumed]")
        code, out = self.run_tool("events", self.write_log("e.emublog"), "--client", self.client)
        self.assertIn("no frames from 15.96 s to 46 s (gap taken from the tail counter [assumed])", out)

    def test_clipped_flat_sensor(self):
        path = Path(self.client) / "XML/Log/version2_175.xml"
        path.write_text(log_def().replace("    </variables>", FLAT_CHANNEL + "    </variables>", 1)
                        .replace(LISTS, LISTS, 1), encoding="utf-8")
        text = path.read_text(encoding="utf-8")
        self.assertIn("oilPressure", text)
        ed._LOGS.clear()
        self.ld = ed.load_log_definition(path)
        data = rows()
        for r in data:
            r.update({"oilPressure": 60, "canEGT1": 0, "analogIn5": 254, "lcBoostTarget": 150})
        code, out = self.run_tool("clipped", self.write_log(data=data), "--client", self.client, "--flat-rpm", "1000",
                                  "--flat-load", "0", "--flat-time", "5")
        self.assertEqual(code, 1, out)
        self.assertIn("flat: oilPressure reads 6 bar in 100 % of running samples", out)
        self.assertIn("groups checked: Pressure, Temperature, EGT, Analog inputs, Analog inputs CAN, WBO", out)
        self.assertNotIn("flat: canEGT1", out)                  # raw 0 = nothing received
        self.assertNotIn("flat: lcBoostTarget", out)            # a target, not a sensor
        self.assertIn("not listed as flat: analogIn5 4.9804 V at a 0 V / 5 V rail", out)
        code, out = self.run_tool("clipped", self.write_log("c.emublog", data=data), "--client", self.client)
        self.assertNotIn("flat: oilPressure", out)              # default thresholds: RPM span under 2000 here

    def test_flat_candidate_by_group_and_type(self):
        ch = ed.LogChannel
        self.assertTrue(tool.flat_candidate(ch("oilPressure", "ubyte", "value", unit="bar", group="Pressure")))
        self.assertTrue(tool.flat_candidate(ch("oilPressure", "ubyte", "value", unit="Bar", group="Basic")))
        self.assertTrue(tool.flat_candidate(ch("wboLambda", "ubyte", "value", unit="λ", group="WBO")))
        self.assertFalse(tool.flat_candidate(ch("wboVS", "ubyte", "value", unit="V", group="WBO")))
        self.assertFalse(tool.flat_candidate(ch("RPM", "word", "value", unit="rpm", group="Basic")))
        self.assertFalse(tool.flat_candidate(ch("Baro", "ubyte", "value", unit="kPa", group="Basic,Pressure")))
        self.assertFalse(tool.flat_candidate(ch("oilPressureSensorStatus", "ubyte", "paramList:sensorStatus",
                                                group="Sensors")))
        self.assertFalse(tool.flat_candidate(ch("boostTarget", "word", "value", unit="kPa", group="Pressure")))


class ReviewRound2Test(LogCase):
    def test_ve_not_compared_kinds_next_to_the_verdict(self):
        code, out = self.run_tool("ve", self.write_log(), "--client", self.client, "--project", self.project(),
                                  "--min-samples", "5")
        self.assertEqual(code, 0, out)
        tail = out.rstrip().splitlines()
        self.assertTrue(tail[-1].startswith("verdict: "), tail[-1])
        self.assertEqual(tail[-2], "not compared: ignition, lambda target (channel, table or axes missing, or under "
                                   "50 running samples)")

    def test_ve_nothing_compared_is_not_verified(self):
        out_json = self.dir / "ve.json"
        args = ("--client", self.client, "--project", self.project(), "--out", str(out_json), "--min-samples", "1")
        code, out = self.run_tool("ve", self.write_log(data=rows(40)), *args)
        self.assertEqual(code, 1, out)
        self.assertIn("not compared: VE, ignition, lambda target", out)
        self.assertEqual(out.rstrip().splitlines()[-1],
                         "verdict: NOT VERIFIED: nothing in this log could be compared with the project")
        self.assertFalse(out_json.exists())
        self.assertNotIn("Y (row)", out)
        code, out = self.run_tool("ve", self.write_log("f.emublog", data=rows(40)), *args, "--force")
        self.assertEqual(code, 1, out)
        self.assertTrue(out_json.exists())
        self.assertIn("verdict: NOT VERIFIED: nothing in this log could be compared with the project; under --force",
                      out)

    def test_clipped_flat_check_not_run(self):
        data = rows()
        for r in data:
            r.update({"EMUState": 1, "RPM": 0})
        code, out = self.run_tool("clipped", self.write_log(data=data), "--client", self.client)
        self.assertIn("flat check not run: no running samples", out)
        self.assertNotIn("no flat sensor found", out)

    def test_info_short_gap_with_a_valid_tail_counter(self):
        data = rows()
        for i, r in enumerate(data):
            r["_tail"] = 100 + i // 25 - (1 if i >= JUMP else 0)
        code, out = self.run_tool("info", self.write_log(data=data), "--client", self.client, "--json")
        gap = json.loads(out)["segments"][0]["gap_after"]["source"]
        self.assertIn("the tail counter gives less than its 1 s resolution", gap)
        self.assertNotIn("no valid tail counter", gap)

    def test_info_one_segment_prints_no_segment_lines(self):
        data = rows()
        for i, r in enumerate(data):
            r["frameStamp"], r["_tail"] = i, 100 + i // 25
        code, out = self.run_tool("info", self.write_log(data=data), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("1 segment(s)", out)
        self.assertNotIn("segment 1:", out)
        self.assertNotIn("segments (time", out)


class EventsGapTest(LogCase):
    def test_change_at_a_segment_start_is_marked(self):
        data = rows()
        for r in data[JUMP:]:
            r["EMUState"] = 1
        code, out = self.run_tool("events", self.write_log(data=data), "--client", self.client)
        self.assertIn("46 s  4 RUNNING -> 1 INACTIVE (first frame after the gap; the previous value is from 15.96 s, "
                      "so the change happened somewhere in between)", out)


class EventsCountdownTest(LogCase):
    def test_only_a_reset_counter_folds_countdowns_and_counts_do_not_depend_on_per_channel(self):
        extra = ('      <symbol name="sparkCutPercent" storage="ubyte" type="value" divider="1" unit="%"/>\n'
                 '      <symbol name="wasReset" storage="ubyte" type="value" divider="1" unit=""/>\n')
        path = Path(self.client) / "XML/Log/version2_175.xml"
        path.write_text(log_def().replace(NEWER, NEWER + extra), encoding="utf-8")
        for cache in (ed._INDEX, ed._LOGS):
            cache.clear()
        self.ld = ed.load_log_definition(path)
        data = rows()
        for i, r in enumerate(data):
            r["sparkCutPercent"] = [0, 20, 19, 0][i % 4] if i < 40 else 0     # 10 x (0 -> 20, 20 -> 19, 19 -> 0)
            r["wasReset"] = 10 - (i - 100) if 100 <= i <= 110 else 0
        log = self.write_log(data=data)
        for per_channel in ("1", "12", "1000"):
            code, out = self.run_tool("events", log, "--client", self.client, "--kind", "cut,reset",
                                      "--per-channel", per_channel)
            self.assertIn("cut: sparkCutPercent, 30 event(s)", out, per_channel)
            self.assertIn("reset: wasReset, 1 event(s)", out, per_channel)
            self.assertIn("0 -> 10, then counts down by 1 to 0 in 10 steps", out, per_channel)
            self.assertNotIn("counts down by 1 to 19", out, per_channel)


class SampleStepTest(unittest.TestCase):
    def test_info_names_the_step_sample_frames_used(self):
        for n in (1499, 1500, 3001, 4499, 13808, 16704):
            c = SimpleNamespace(count=n, frame=1, data=bytes(tool.HEADER) + bytes(range(256)) * (n // 256 + 1))
            _, ns = tool.sample_frames(c)
            step = tool.sample_step(n)
            self.assertEqual(ns, len(range(0, n, step)), n)
            self.assertEqual(step == 1, ns == n, n)   # "all N frames" only when every frame was read
        self.assertEqual((tool.sample_step(16704), tool.sample_step(3001)), (11, 2))

