"""Tests for emublack_project.py on synthetic projects and synthetic client folders."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-black/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emublack_defs as ed  # noqa: E402
import emublack_project as tool  # noqa: E402
from test_emublack_defs import build_client, encrypted_zip, project_xml, run_tool  # noqa: E402


def texts(m, cat: str, relevant=None) -> list:
    """The lines of one migrate category (relevant: only those whose value differs from the V2 default,
    or only those at the default)."""
    return [x.text for x in m.items if x.cat == cat and (relevant is None or x.relevant == relevant)]


class ToolCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.client = str(build_client(self.dir / "v3client"))
        for cache in (ed._INDEX, ed._DEFS, ed._NAMES, ed._LOGS):
            cache.clear()

    def project(self, name: str, xml: str = "") -> str:
        p = self.dir / name
        p.write_text(xml or project_xml(), encoding="utf-8")
        return str(p)

    def changes(self, changes, name: str = "c.json") -> str:
        p = self.dir / name
        p.write_text(json.dumps({"changes": changes}), encoding="utf-8")
        return str(p)

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)


class ReadTest(ToolCase):
    def test_info(self):
        code, out = self.run_tool("info", self.project("a.emub3"), "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("V3 (by version), version 3.057, definition version3_057.xml", out)
        self.assertIn("fuelingType = Speed density (0)  [Fueling / General / Fueling type]", out)
        self.assertIn("Fn 1 'intake': output 3", out)
        self.assertIn("op 0: operator 5, channelIdx 20, value 3900", out)
        self.assertIn("channelIdx left as numbers: the Log definition of this exact version is not in", out)
        log = Path(self.client) / "XML/Log"
        (log / "version3_057.xml").write_text((log / "version3_061.xml").read_text(encoding="utf-8"), encoding="utf-8")
        ed._INDEX.clear()
        code, out = self.run_tool("info", self.project("b.emub3"), "--client", self.client)
        self.assertIn("op 0: operator 5, channelIdx 20 = RPM [assumed], value 3900", out)
        self.assertIn("channelIdx read as the guid of a channel in version3_057.xml", out)
        self.assertIn("userName 0: 'Front'", out)
        self.assertIn("variablesChecksum = 27918 (0x6D0E): stored, not verified", out)
        self.assertIn("enableBaro  [Fueling / General / Enable baro correction]", out)

    def test_info_without_client(self):
        code, out = self.run_tool("info", self.project("a.emub3"))
        self.assertEqual(code, 0)
        self.assertIn("definition none", out)
        self.assertIn("rpmLimit = 6600", out)
        self.assertIn("could not be looked up", out)

    def test_show_table_with_axes_in_file_order(self):
        code, out = self.run_tool("show", self.project("a.emub3"), "VE table", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("veTable  [Fueling / VE table]  3 x 2, % (file / 10)", out)
        self.assertIn("X: mapBins kPa   Y: rpmBins rpm", out)
        self.assertRegex(out, r"1000 \|\s*40\.0\s+42\.0\s+44\.0")
        self.assertRegex(out, r"3000 \|\s*45\.0\s+47\.0\s+49\.0")

    def test_show_offset_bool_list_and_missing(self):
        code, out = self.run_tool("show", self.project("a.emub3"), "overrunFuel", "cruiseControlEnable", "boostDelay",
                                  "shiftRpm", "--client", self.client)
        self.assertRegex(out, r"r0 \|\s*0\s+-60\s+-100")
        self.assertIn("cruiseControlEnable = on (1)", out)
        self.assertIn("boostDelay = 20 (1)", out)     # option text, no unit appended
        self.assertIn("shiftRpm = 5000 rpm", out)
        p = self.project("b.emub3", project_xml().replace(
            '<symbol name="stallRpm" value="300" storage="word" type="value"/>', ""))
        code, out = self.run_tool("show", p, "stallRpm", "--client", self.client)
        self.assertIn("stallRpm: not in the file; definition default 300 rpm", out)

    def test_show_opaque_and_no_match(self):
        code, out = self.run_tool("show", self.project("a.emub3"), "userFunctions", "--client", self.client)
        self.assertIn("4 bytes, layout not documented", out)
        code, out = self.run_tool("show", self.project("a.emub3"), "nothingLikeThis", "--client", self.client)
        self.assertEqual(code, 1)

    def test_explain(self):
        code, out = self.run_tool("explain", "Fueling type", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("shown as: 'Fueling type' in Fueling / General", out)
        self.assertIn("1 = Alpha-N", out)
        self.assertIn("max 1 is below option 2", out)
        code, out = self.run_tool("explain", "cruiseControlEnable", "shiftRpm", "oilTempFailSafe", "--client", self.client)
        self.assertIn("divider 4 and max 400 of the definition do not apply", out)
        self.assertIn("defined again inside the menu tree", out)
        self.assertIn("file x 25", out)
        self.assertIn("offset -40: the file holds the displayed value", out)
        code, out = self.run_tool("explain", "Baro pullup", "--project", self.project("a.emub3"), "--client", self.client)
        self.assertIn("'Enable baro correction' eq 0 -> disable 'Baro pullup'", out)
        self.assertIn("value in a.emub3: Pulldown 4K7 (4)", out)
        code, out = self.run_tool("explain", "rpmLimit", "--version", "2.175", "--client", self.client)
        self.assertIn("version2_174.xml", out)
        self.assertIn("nearest of the same line", out)

    def test_explain_needs_client_and_no_match(self):
        code, out = self.run_tool("explain", "rpmLimit")
        self.assertEqual(code, 2)
        self.assertIn("needs --client", out)
        code, out = self.run_tool("explain", "zzzz", "--client", self.client)
        self.assertEqual(code, 1)

    def test_encrypted_file(self):
        f = self.dir / "enc.emub3"
        f.write_bytes(encrypted_zip())
        for cmd in ("info", "check", "pins"):
            code, out = self.run_tool(cmd, str(f), "--client", self.client)
            self.assertEqual(code, 2)
            self.assertIn("encrypted, cannot be read", out)
            self.assertNotIn("Traceback", out)

    def test_malformed_is_one_line(self):
        for xml in (project_xml(ve="1 2 ZZ 4 5 6 "), project_xml()[:400], "<other/>"):
            code, out = self.run_tool("check", self.project("m.emub3", xml), "--client", self.client)
            self.assertEqual(code, 2)
            self.assertEqual(len(out.strip().splitlines()), 1, out)

    def test_unexpected_error_is_exit_3(self):
        with mock.patch.object(tool, "cmd_info", side_effect=KeyError("x")):
            code, out = self.run_tool("info", self.project("a.emub3"))
        self.assertEqual(code, 3)
        self.assertIn("internal error", out)

    def test_placeholder_version_is_guessed(self):
        p = self.project("old.emub3", project_xml(version="1.0"))
        code, out = self.run_tool("info", p, "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("version=\"1.0\" matches no definition file", out)
        self.assertIn("guess", out)


class CompareTest(ToolCase):
    def test_diff(self):
        a = self.project("a.emub3")
        b = self.project("b.emub3", project_xml(rpm=7000, fueling=1, ve="190 1A4 1C2 1C2 1D6 1EA "))
        code, out = self.run_tool("diff", a, b, "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("rpmLimit: 6600 rpm -> 7000 rpm", out)
        self.assertIn("fuelingType: Speed density (0) -> Alpha-N (1)", out)
        self.assertIn("r0 c2: 44.0 -> 45.0", out)
        code, out = self.run_tool("diff", a, b, "--only", "rpm*", "--client", self.client)
        self.assertNotIn("fuelingType", out)

    def test_diff_flags_same_number_other_text(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        a = self.project("a.emub", project_xml(version="2.175", fueling=1))
        b = self.project("b.emub3", project_xml(fueling=1))
        code, out = self.run_tool("diff", a, b, "--client", self.client, "--client", str(v2))
        self.assertIn("A is V2 and B is V3", out)
        self.assertIn("fuelingType: Alpha N old (1) -> Alpha-N (1)  (same number, other text)", out)

    def test_diff_one_side_names_are_counted(self):
        a = self.project("a.emub3")
        b = self.project("b.emub3", project_xml().replace(
            '<symbol name="stallRpm" value="300" storage="word" type="value"/>', ""))
        code, out = self.run_tool("diff", a, b, "--client", self.client)
        self.assertIn("1 names are in one file only", out)
        code, out = self.run_tool("diff", a, b, "--missing", "--client", self.client)
        self.assertIn("stallRpm: only in A", out)

    def test_origin_skips_encrypted(self):
        maps = self.dir / "maps"
        maps.mkdir()
        (maps / "same.emub3").write_text(project_xml(), encoding="utf-8")
        (maps / "other.emub3").write_text(project_xml(rpm=7000, ve="1 2 3 4 5 6 "), encoding="utf-8")
        (maps / "enc.emub3").write_bytes(encrypted_zip())
        code, out = self.run_tool("origin", self.project("a.emub3"), "--maps", str(maps), "--client", self.client)
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertIn("100.0 %  same.emub3", lines[1])
        self.assertIn("other.emub3", lines[2])
        self.assertIn("skipped enc.emub3: encrypted, cannot be read", out)

    def test_migrate(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        p = self.project("a.emub", project_xml(version="2.175", fueling=1,
                                               extra='\n    <symbol name="oldOnlySetting" value="3" storage="ubyte" type="value"/>'))
        code, out = self.run_tool("migrate", p, "--client", self.client, "--client", str(v2))
        self.assertEqual(code, 0, out)
        self.assertIn("-> V3 version3_061.xml", out)
        self.assertIn("The client does the real conversion", out)
        self.assertIn("SAME NUMBER, DIFFERENT MEANING", out)
        self.assertIn("fuelingType = 1: V2 'Alpha N old', V3 'Alpha-N'", out)
        self.assertIn("overrunFuel: offset 0 -> -100 (V3: 0 % = no correction, V2: 100 %)", out)
        self.assertIn("overrunFuel: cells -100..0 % in this file; a stored -100..0 would mean -100..0 % in V3", out)
        self.assertIn("no V3 counterpart (no symbol of the name, no rename in the migration reference): 1\n"
                      "    (no menu entry in the V2 definition) (1):\n      oldOnlySetting = 3 (V2 default 0)\n"
                      "    1 listed, 0 not listed\n", out)
        self.assertIn("plus the renames of migration-names.md section 2", out)
        self.assertIn("'File > Import EMU BLACK V2\nfile' as the migration guide writes it [pdf: migration p4]", out)
        self.assertLess(out.index("== IN THIS PROJECT"), out.index("DIFFERENT MEANING"))
        self.assertLess(out.index("DIFFERENT MEANING"), out.index("== ABOUT THE DEFINITIONS"))
        code, out = self.run_tool("migrate", self.project("b.emub3"), "--client", self.client)
        self.assertEqual(code, 2)


MIG_V2 = """<project><memorymap><variables>
<symbol name="oilPressureInput" storage="ubyte" type="paramList:inputs" divider="1" unit="" default="0"/>
<symbol name="tcActivationSwitch" storage="ubyte" type="paramList:sw2" divider="1" unit="" default="0"/>
<symbol name="pidDebug" storage="ubyte" type="paramList" divider="1" unit="" default="0"/>
<symbol name="spKey1Id" storage="ubyte" type="paramList:sw2" divider="1" unit="" default="0"/>
<symbol name="gone" storage="ubyte" type="paramList:inputs" divider="1" unit="" default="0"/>
<symbol name="idleCrankingDC" storage="ubyte" type="value" divider="1" unit="%" default="0"/>
<symbol name="stopSwitchTimeout" storage="ubyte" type="value" divider="1" unit="ms" default="0" min="0" max="255"/>
<paramlist name="inputs"><list name="None" value="0"/><list name="Analog input #1 (B31)" value="7"/>
 <list name="Analog input #3 (B17)" value="5"/><list name="Analog input #6 (B37)" value="13"/></paramlist>
<paramlist name="sw2"><list name="CAN SW1" value="1"/><list name="Always active" value="99"/></paramlist>
<paramlist name="pidDebug"><list name="noDebug" value="0"/></paramlist>
</variables><tables>
<symbol name="warmupTbl" storage="ubyte" width="2" height="1" divider="1" unit="%" min="0" max="255" default="100"/>
</tables></memorymap><configuration/></project>"""
MIG_V3 = """<project><memorymap><variables>
<symbol name="oilPressureInput" storage="ubyte" type="paramList:inputs" divider="1" unit="" default="0"/>
<symbol name="tcActivationSwitch" storage="ubyte" type="paramList:sw3" divider="1" unit="" default="0"/>
<symbol name="pidDebug" storage="ubyte" type="paramList" divider="1" unit="" default="0"/>
<symbol name="spKey1Id" storage="ubyte" type="paramList:sw3" divider="1" unit="" default="0"/>
<symbol name="stopSwitchTimeout" storage="ubyte" type="value" divider="50" unit="s" default="0" min="0" max="255"/>
<symbol name="newOne" storage="ubyte" type="value" divider="1" unit="" default="3"/>
<paramlist name="inputs"><list name="Disable" value="0"/><list name="Analog input 1 (B31)" value="7"/>
 <list name="User switch 2" value="5"/></paramlist>
<paramlist name="sw3"><list name="CAN switch 1" value="1"/><list name="Latching switch 3 B" value="99"/>
 <list name="Always active" value="255"/></paramlist>
<paramlist name="pidDebug"><list name="No debug" value="0"/></paramlist>
</variables><tables>
<symbol name="warmupTbl" storage="ubyte" width="2" height="1" divider="1" unit="%" offset="-100" min="0" max="255" default="0"/>
<symbol name="idleCrankingDC" storage="ubyte" width="4" height="1" divider="1" unit="%" xBins="cltBins4" default="0"/>
</tables></memorymap><configuration/></project>"""


class MigrationGroupsTest(unittest.TestCase):
    def test_option_key_and_hint(self):
        k = tool.option_key
        self.assertEqual(k("Analog input #1 (B31)"), k("Analog input 1 (B31)"))
        self.assertEqual(k("CAN SW1"), k("CAN switch 1"))
        self.assertEqual(k("noDebug"), k("No debug"))
        self.assertEqual(k("None"), k("Disable"))
        self.assertNotEqual(k("Always active"), k("Disable"))
        self.assertNotEqual(k("Analog input #3 (B17)"), k("User switch 2"))
        pl = ed.Paramlist("x", [ed.Option(99, "Latching switch 3 B"), ed.Option(255, "Always active")])
        self.assertEqual(tool.text_hint(pl, "Always active", 99), "; V3 has 'Always active' at 255 (text match, not a rule)")
        self.assertEqual(tool.text_hint(pl, "Nothing", 99), "")

    def test_groups(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "version2_175.xml", Path(d) / "version3_061.xml"
            a.write_text(MIG_V2)
            b.write_text(MIG_V3)
            proj = Path(d) / "p.emub"
            proj.write_text('<project version="2.175"><variables>'
                            '<symbol name="oilPressureInput" value="5" storage="ubyte" type="paramList"/>'
                            '<symbol name="tcActivationSwitch" value="99" storage="ubyte" type="paramList"/>'
                            '<symbol name="pidDebug" value="0" storage="ubyte" type="paramList"/>'
                            '<symbol name="spKey1Id" value="1" storage="ubyte" type="paramList"/>'
                            '<symbol name="gone" value="7" storage="ubyte" type="paramList"/>'
                            '<symbol name="idleCrankingDC" value="80" storage="ubyte" type="value"/>'
                            '<symbol name="stopSwitchTimeout" value="100" storage="ubyte" type="value"/>'
                            '</variables><tables><symbol name="warmupTbl" storage="ubyte" width="2" height="1" '
                            'data="64 8C "/></tables></project>')
            m = tool.migration(ed.Defs(a), ed.Defs(b), ed.open_project(proj))
        self.assertEqual(texts(m, "meaning"), ["oilPressureInput = 5: V2 'Analog input #3 (B17)', V3 'User switch 2'",
                                     "tcActivationSwitch = 99: V2 'Always active', V3 'Latching switch 3 B'; V3 has "
                                     "'Always active' at 255 (text match, not a rule)"])
        self.assertEqual(texts(m, "reworded"), ["pidDebug = 0: V2 'noDebug', V3 'No debug'",
                                      "spKey1Id = 1: V2 'CAN SW1', V3 'CAN switch 1'"])
        self.assertEqual(m.gone, ["gone"])
        self.assertIn("idleCrankingDC = 80 % in V2; in V3 a 4 x 1 table of the same name over cltBins4",
                      texts(m, "to_table")[0])
        self.assertEqual(texts(m, "scaled"), ["stopSwitchTimeout: stored 100; V2 shows 100 ms (file value), V3 shows "
                                             "2.00 s (file / 50)"])
        self.assertEqual(len(texts(m, "based")), 1)
        self.assertIn("warmupTbl: cells 100..140 % in this file", texts(m, "based")[0])
        self.assertIn("a stored 100..140 would mean +100..+140 % in V3", texts(m, "based")[0])
        self.assertEqual(m.new, ["newOne"])


class CheckTest(ToolCase):
    def test_clean_project(self):
        code, out = self.run_tool("check", self.project("a.emub3"), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("0 errors", out)
        self.assertIn("max below the highest option of 2 drop-downs", out)

    def test_planted_faults(self):
        xml = project_xml(fueling=7, rpm=900).replace('name="enableBaro" value="1"', 'name="enableBaro" value="3"')
        xml = xml.replace('data="14 32 64 "', 'data="14 64 32 "').replace('name="crankRpm" value="400"',
                                                                           'name="crankRpm" value="200"')
        xml = xml.replace('name="fanOutput" value="0"', 'name="fanOutput" value="1"')
        xml = xml.replace('<symbol name="veTable" storage="u12" width="3" height="2"',
                          '<symbol name="veTable" storage="u12" width="2" height="3"')
        code, out = self.run_tool("check", self.project("f.emub3", xml), "--client", self.client)
        self.assertEqual(code, 1, out)
        self.assertIn("fuelingType: 7 is not an option of fuelingType", out)
        self.assertIn("rpmLimit: 900 rpm is outside 1500 .. 20000 rpm", out)
        self.assertIn("enableBaro: a switch holds 3", out)
        self.assertIn("mapBins: axis falls somewhere", out)
        self.assertIn("veto rule 'Cranking threshold' lte 'Engine stall rev limit'", out)
        self.assertIn("Aux 1: assigned 2 times: aux1Output, fanOutput", out)
        self.assertIn("error: veTable: size 2 x 3 in the file, 3 x 2 in the definition", out)

    def test_cell_count_without_client(self):
        code, out = self.run_tool("check", self.project("a.emub3", project_xml(ve="1 2 3 ")))
        self.assertEqual(code, 1)
        self.assertIn("data holds 3 values for 3 x 2 cells", out)

    def test_pins_group_by_identity(self):
        xml = project_xml().replace('name="fanOutput" value="0"', 'name="fanOutput" value="7"').replace(
            'name="ignCyl1" value="1"', 'name="ignCyl1" value="4"')
        code, out = self.run_tool("pins", self.project("p.emub3", xml), "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("Aux 1 (5A, G21)", out)
        self.assertIn("warn: Ignition output 4 is assigned 2 times", out)
        self.assertIn("the vendor's texts disagree for ignition output 4", out)
        code, out = self.run_tool("pins", self.project("p.emub3"))
        self.assertEqual(code, 2)


class ApplyTest(ToolCase):
    def test_empty_change_list_is_byte_identical(self):
        src = self.project("a.emub3")
        out = self.dir / "o.emub3"
        code, text = self.run_tool("apply", src, self.changes([]), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(out.read_bytes(), Path(src).read_bytes())
        self.assertIn("byte-identical", text)
        self.assertIn("left as stored", text)

    def test_changes(self):
        src = self.project("a.emub3")
        out = self.dir / "o.emub3"
        changes = [{"name": "rpmLimit", "value": 7200}, {"name": "Fueling type", "value": "Alpha-N"},
                   {"name": "veTable", "cells": [{"row": 1, "col": 2, "value": 55.5}]},
                   {"name": "overrunFuel", "values": [0, -50, -100]}, {"name": "shiftRpm", "value": 5500},
                   {"name": "enableBaro", "value": False}]
        code, text = self.run_tool("apply", src, self.changes(changes), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        p = ed.open_project(out)
        self.assertEqual((p.raw("rpmLimit"), p.raw("fuelingType"), p.raw("shiftRpm"), p.raw("enableBaro")),
                         (7200, 1, 220, 0))
        self.assertEqual(p.tables["veTable"].values[5], 555)
        self.assertIn('data="0 -32 -64 "', out.read_text())
        self.assertIn('data="190 1A4 1B8 1C2 1D6 22B "', out.read_text())
        self.assertIn("rpmLimit: 6600 rpm -> 7200 rpm", text)
        self.assertIn('value="27918"', out.read_text())   # checksum left as stored

    def test_refusals(self):
        src = self.project("a.emub3")
        cases = [
            ([{"name": "rpmLimit", "value": 900}], "outside"),
            ([{"name": "rpmLimit", "value": "NaN"}], "not finite"),
            ([{"name": "fuelingType", "value": 7}], "not an option number"),
            ([{"name": "fuelingType", "value": "Turbo"}], "not an option of fuelingType"),
            ([{"name": "veTable", "cells": [{"row": 5, "col": 0, "value": 1}]}], "not a whole number"),
            ([{"name": "veTable", "cells": [{"row": 0, "col": 0, "value": 42.85}]}], "halfway between two stored"),
            ([{"name": "userFunctions", "values": [0, 0, 0, 0]}], "byte block"),
            ([{"name": "variablesChecksum", "value": 1}], "left as stored"),
            ([{"name": "iatSensorCal", "value": 1}], "a struct"),
            ([{"name": "nothing", "value": 1}], "no such symbol"),
        ]
        for n, (changes, message) in enumerate(cases):
            out = self.dir / f"r{n}.emub3"
            code, text = self.run_tool("apply", src, self.changes(changes, f"c{n}.json"), "-o", str(out),
                                       "--client", self.client)
            self.assertEqual(code, 2, (changes, text))
            self.assertIn(message, text)
            self.assertFalse(out.exists())
        bad = self.dir / "bad.json"
        bad.write_text('{"changes": [{"name": "rpmLimit", "value": NaN}]}', encoding="utf-8")
        code, text = self.run_tool("apply", src, str(bad), "-o", str(self.dir / "x.emub3"), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("NaN is not allowed", text)

    def test_option_text_that_looks_like_a_number_is_read_as_text(self):
        # knockSensorGain has texts "2.00" = 0, "1.00" = 14: a text must not be taken as an option number
        defs = Path(self.client) / "XML/Project/version3_057.xml"
        defs.write_text(defs.read_text(encoding="utf-8").replace(
            '<list name="20" value="1"/>', '<list name="20" value="1"/><list name="1.00" value="2"/>'), encoding="utf-8")
        src = self.project("a.emub3", project_xml().replace('name="boostDelay" value="1"', 'name="boostDelay" value="0"'))
        for value, raw in (("1.00", 2), ("20", 1), ("1", 1), (1, 1)):
            out = self.dir / f"o{raw}{value!r}.emub3"
            code, text = self.run_tool("apply", src, self.changes([{"name": "boostDelay", "value": value}]),
                                       "-o", str(out), "--client", self.client)
            self.assertEqual(code, 0, text)
            self.assertEqual(ed.open_project(out).raw("boostDelay"), raw, value)
        for value in ("1.0", 1.0):   # a respelt text must not be written as option number 1
            code, text = self.run_tool("apply", src, self.changes([{"name": "boostDelay", "value": value}]),
                                       "-o", str(self.dir / "bad.emub3"), "--client", self.client)
            self.assertEqual(code, 2, (value, text))
            self.assertIn("is not an option", text)

    def test_missing_setting_cannot_be_added(self):
        src = self.project("b.emub3", project_xml().replace(
            '<symbol name="stallRpm" value="300" storage="word" type="value"/>', ""))
        code, text = self.run_tool("apply", src, self.changes([{"name": "stallRpm", "value": 350}]), "-o",
                                   str(self.dir / "o.emub3"), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("does not add settings", text)

    def test_ignore_limits_and_storage(self):
        src = self.project("a.emub3")
        code, _ = self.run_tool("apply", src, self.changes([{"name": "rpmLimit", "value": 900}]), "-o",
                                str(self.dir / "o.emub3"), "--ignore-limits", "--client", self.client)
        self.assertEqual(code, 0)
        code, text = self.run_tool("apply", src, self.changes([{"name": "rpmLimit", "value": 70000}], "d.json"), "-o",
                                   str(self.dir / "o2.emub3"), "--ignore-limits", "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("does not fit the storage", text)

    def test_hex_setting_takes_the_text_show_prints(self):
        for f in (Path(self.client) / "XML/Project").glob("version3_*.xml"):
            f.write_text(f.read_text().replace(
                '<symbol name="rpmLimit"',
                '<symbol name="canFrame600" storage="word" type="value" radix="16" divider="1" unit="" '
                'default="1536" min="64" max="2040"/>\n      <symbol name="rpmLimit"'))
        src = self.project("a.emub3", project_xml(extra='\n    <symbol name="canFrame600" value="1536" '
                                                         'storage="word" type="value"/>'))
        out = self.dir / "o.emub3"
        code, text = self.run_tool("apply", src, self.changes([{"name": "canFrame600", "value": "0x700"}]),
                                   "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertEqual(ed.open_project(out).raw("canFrame600"), 0x700)
        for i, bad in enumerate((600, 1536, "600", "0x9999")):
            code, text = self.run_tool("apply", src, self.changes([{"name": "canFrame600", "value": bad}], f"b{i}.json"),
                                       "-o", str(self.dir / f"b{i}.emub3"), "--client", self.client)
            self.assertEqual(code, 2, (bad, text))
            self.assertIn("outside" if bad == "0x9999" else '"0x600"', text)

    def test_change_count_is_settings_not_report_lines(self):
        src = self.project("a.emub3")
        changes = [{"name": "rpmLimit", "value": 7200},
                   {"name": "veTable", "cells": [{"row": 0, "col": 0, "value": 50}, {"row": 1, "col": 2, "value": 55.5}]}]
        code, text = self.run_tool("apply", src, self.changes(changes), "-o", str(self.dir / "o.emub3"),
                                   "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertIn(": 2 settings changed", text)

    def test_never_overwrites(self):
        src = self.project("a.emub3")
        code, text = self.run_tool("apply", src, self.changes([]), "-o", src, "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("never overwrites", text)
        code, text = self.run_tool("apply", src, self.changes([]), "-o", str(self.dir / "o.emub"), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("does not convert", text)
        code, text = self.run_tool("apply", src, self.changes([]), "-o", str(self.dir / "o.txt"), "--client", self.client)
        self.assertEqual(code, 2)

    def test_apply_needs_client(self):
        code, text = self.run_tool("apply", self.project("a.emub3"), self.changes([]), "-o", str(self.dir / "o.emub3"))
        self.assertEqual(code, 2)
        self.assertIn("needs --client", text)


class HelpTest(ToolCase):
    def test_help_has_examples(self):
        for cmd in ("info", "show", "explain", "diff", "check", "origin", "pins", "apply", "migrate"):
            with self.assertRaises(SystemExit):
                run_tool(tool.main, cmd, "--help")
        self.assertIn("X runs fastest", tool.build_parser().format_help())


class ReviewFixTest(ToolCase):
    def test_huge_numbers_are_bad_input(self):
        src = self.project("a.emub3")
        out = self.dir / "o.emub3"
        code, text = self.run_tool("apply", src, self.changes([{"name": "rpmLimit", "value": 10 ** 400}]),
                                   "-o", str(out), "--client", self.client)
        self.assertEqual(code, 2, text)
        self.assertIn("rpmLimit: value is too large to be a number", text)
        code, text = self.run_tool("apply", src, self.changes([{"name": "veTable", "cells": [
            {"row": 0, "col": 0, "value": 1e308}]}]), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 2, text)
        self.assertIn("does not fit the storage", text)
        digits = self.dir / "digits.json"
        digits.write_text('{"changes": [{"name": "rpmLimit", "value": ' + "9" * 5000 + "}]}", encoding="utf-8")
        code, text = self.run_tool("apply", src, str(digits), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 2, text)
        self.assertIn("not valid JSON", text)
        self.assertFalse(out.exists())

    def test_ctx_for_a_project_in_memory(self):
        p = ed.open_project(self.project("a.emub3"))
        ctx = tool.Ctx(p, None)
        self.assertEqual((ctx.notes, ctx.states(), ctx.label("rpmLimit")), ([], {}, ""))

    def test_origin_missing_maps_path(self):
        code, text = self.run_tool("origin", self.project("a.emub3"), "--maps", str(self.dir / "none"))
        self.assertEqual(code, 2, text)
        self.assertIn("none: no such folder or file (--maps)", text)


MIG3_V2 = """<project><memorymap><variables>
<symbol name="boostControlType" storage="ubyte" type="paramList:bct" divider="1" unit="" default="0"/>
<symbol name="acActivation" storage="ubyte" type="paramList:inp" divider="1" unit="" default="0"/>
<symbol name="rw" storage="ubyte" type="paramList:rw" divider="1" unit="" default="0"/>
<symbol name="dbwCANControlID" storage="word" type="value" divider="1" unit="" default="1639" min="1639" max="1639"/>
<symbol name="stopTimeout" storage="ubyte" type="value" divider="1" unit="ms" default="100" min="0" max="255"/>
<symbol name="sameShown" storage="ubyte" type="value" divider="2" unit="s" default="20" min="0" max="255"/>
<symbol name="oldA" storage="ubyte" type="value" divider="1" unit="" default="3" min="0" max="255"/>
<symbol name="oldB" storage="ubyte" type="value" divider="1" unit="" default="3" min="0" max="255"/>
<symbol name="oldC" storage="ubyte" type="value" divider="1" unit="" default="3" min="0" max="255"/>
<paramlist name="bct"><list name="Open loop" value="0"/><list name="Closed loop" value="1"/></paramlist>
<paramlist name="inp"><list name="None" value="0"/><list name="Analog input #4" value="4"/></paramlist>
<paramlist name="rw"><list name="None" value="0"/></paramlist>
</variables><tables></tables></memorymap><configuration>
<item name="Fueling"><paramblock name="Fuel cut"><param name="Old A" variable="oldA"/><param name="Old B" variable="oldB"/>
</paramblock></item><item name="Idle"><paramblock name="Parameters"><param name="Old C" variable="oldC"/></paramblock></item>
</configuration></project>"""
MIG3_V3 = """<project><memorymap><variables>
<symbol name="boostControlType" storage="ubyte" type="paramList:bct" divider="1" unit="" default="0"/>
<symbol name="acActivation" storage="ubyte" type="paramList:inp" divider="1" unit="" default="0"/>
<symbol name="rw" storage="ubyte" type="paramList:rw" divider="1" unit="" default="0"/>
<symbol name="dbwCANControlID" storage="word" type="value" divider="1" unit="" default="1639" min="50" max="2047"/>
<symbol name="stopTimeout" storage="ubyte" type="value" divider="50" unit="ms" default="100" min="0" max="255"/>
<symbol name="sameShown" storage="ubyte" type="value" divider="4" unit="s" default="40" min="0" max="255"/>
<paramlist name="bct"><list name="Disable" value="0"/><list name="Open loop" value="1"/></paramlist>
<paramlist name="inp"><list name="None" value="0"/><list name="User switch 1" value="4"/></paramlist>
<paramlist name="rw"><list name="Disable" value="0"/></paramlist>
</variables><tables></tables></memorymap><configuration/></project>"""

CLASSIC_DEF = """<project><memorymap><variables>
<symbol name="fuelStrategy" storage="ubyte" type="paramList:fuelStrategy" divider="1" unit="" default="0"/>
<symbol name="rpmLimit" storage="word" type="value" divider="1" unit="RPM" default="6000" min="1500" max="18000"/>
<symbol name="revLimit" storage="word" type="value" divider="1" unit="RPM" default="5000" min="1000" max="18000"/>
<symbol name="enableSoftRevLimiter" storage="ubyte" type="bool" divider="1" unit="" default="0" min="0" max="1"/>
<paramlist name="fuelStrategy"><list name="Basic (AFR)" value="0"/><list name="Basic (Lambda)" value="1"/></paramlist>
</variables><tables>
<symbol name="afrTable" storage="ubyte" width="2" height="1" divider="10" unit="" min="50" max="200" default="147"/>
<symbol name="afrTable2" storage="ubyte" width="2" height="1" divider="10" unit="" min="50" max="200" default="147"/>
</tables></memorymap><configuration><item name="Fueling">
<table name="AFR/Lambda #1" variable="afrTable" wndClass="eTable3DWithLoadAFR" wndParam1="fuelStrategy"/>
<table name="AFR/Lambda #2" variable="afrTable2" wndClass="eTable3DWithLoadAFR" wndParam1="fuelStrategy"/>
<paramblock name="General"><param name="RPM Limit" variable="rpmLimit"/></paramblock></item>
<item name="Ignition"><paramblock name="Soft Rev Limiter"><param name="Enable soft rev limiter" variable="enableSoftRevLimiter"/>
<param name="Rev limit" variable="revLimit"/></paramblock></item></configuration></project>"""


def classic_project(version: str = "1.227", rev: int = 7200, soft: int = 1, afr2: str = "93 93 ") -> str:
    return (f'<project version="{version}"><variables>'
            '<symbol name="fuelStrategy" value="1" storage="ubyte" type="paramList"/>'
            '<symbol name="rpmLimit" value="7200" storage="word" type="value"/>'
            f'<symbol name="revLimit" value="{rev}" storage="word" type="value"/>'
            f'<symbol name="enableSoftRevLimiter" value="{soft}" storage="ubyte" type="bool"/>'
            '</variables><tables>'
            '<symbol name="afrTable" storage="ubyte" width="2" height="1" data="5A 55 "/>'
            f'<symbol name="afrTable2" storage="ubyte" width="2" height="1" data="{afr2}"/>'
            '</tables></project>')


class BlindTest2FixesTest(ToolCase):
    """Second blind test: migrate never hides a changed meaning at the V2 default, groups the settings with
    no V3 counterpart, names a fixed V2 range; check, show and apply on Classic; explain FILE; guess note."""

    def migrate_block(self) -> str:
        a, b = self.dir / "version2_175.xml", self.dir / "version3_061.xml"
        a.write_text(MIG3_V2, encoding="utf-8")
        b.write_text(MIG3_V3, encoding="utf-8")
        p = self.dir / "m.emub"
        p.write_text('<project version="2.175"><variables>'
                     + "".join(f'<symbol name="{n}" value="{v}" storage="{st}" type="{t}"/>' for n, v, st, t in (
                         ("boostControlType", 0, "ubyte", "paramList"), ("acActivation", 4, "ubyte", "paramList"),
                         ("rw", 0, "ubyte", "paramList"), ("dbwCANControlID", 0, "word", "value"),
                         ("stopTimeout", 100, "ubyte", "value"), ("sameShown", 20, "ubyte", "value"),
                         ("oldA", 5, "ubyte", "value"), ("oldB", 3, "ubyte", "value"), ("oldC", 7, "ubyte", "value")))
                     + '</variables><tables></tables></project>', encoding="utf-8")
        m = tool.migration(ed.Defs(a), ed.Defs(b), ed.open_project(p))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            tool.print_project_block(m, False)
        return buf.getvalue()

    def test_meaning_at_the_v2_default_is_listed(self):
        out = self.migrate_block()
        self.assertIn("    acActivation = 4: V2 'Analog input #4', V3 'User switch 1'\n"
                      "    at the V2 default in this file, and the stored number still names another option in V3:\n"
                      "      boostControlType = 0: V2 'Open loop', V3 'Disable'; V3 has 'Open loop' at 1 (text match, "
                      "not a rule)\n    2 listed, 0 not listed\n", out)

    def test_every_category_prints_its_count_line(self):
        out = self.migrate_block()
        self.assertIn("drop-downs, same number, reworded only: 1\n    0 listed, 1 not listed: 1 at the V2 default "
                      "(--all lists them)", out)
        self.assertIn("      stopTimeout: stored 100; V2 shows 100 ms (file value), V3 shows 2.00 ms (file / 50)\n"
                      "    1 listed, 1 not listed: 1 at the V2 default, and the V3 default shows the same value", out)
        self.assertNotIn("sameShown", out)
        heads = [i for i, line in enumerate(out.splitlines()) if line.startswith("  ") and not line.startswith("   ")]
        counts = [line for line in out.splitlines() if " listed, " in line]
        self.assertEqual(len(heads), len(counts))

    def test_gone_grouped_by_menu_and_fixed_range(self):
        out = self.migrate_block()
        self.assertIn("    Fueling (1):\n      oldA = 5 (V2 default 3)\n    Idle (1):\n      oldC = 7 (V2 default 3)\n"
                      "    2 listed, 1 not listed: 1 at the V2 default (--all lists them)", out)
        self.assertIn("dbwCANControlID: V2 file value 0 is outside the V3 range of file values 50..2047; the V2 range "
                      "is fixed in the V2 definition (min = max = 1639)", out)
        a, b = ed.Defs(self.dir / "version2_175.xml"), ed.Defs(self.dir / "version3_061.xml")
        diffs = tool.symbol_diffs(a, b, a.symbol("dbwCANControlID"), b.symbol("dbwCANControlID"))
        self.assertEqual(diffs, ["range fixed in the V2 definition (min = max = 1639) -> 50..2047 (file values)"])

    def classic(self, version: str = "1.227", rev: int = 7200) -> tuple:
        client = self.dir / "classic"
        (client / "XML/Project").mkdir(parents=True)
        (client / "XML/Project/version1_227.xml").write_text(CLASSIC_DEF, encoding="utf-8")
        return str(client), self.project("car.emu", classic_project(version, rev))

    def test_check_rev_limit_and_second_target(self):
        client, p = self.classic()
        code, out = self.run_tool("check", p, "--client", client)
        self.assertIn("warn: revLimit: soft rev limiter revLimit 7200 RPM is at or above rpmLimit 7200 RPM "
                      "(enableSoftRevLimiter on): only the rpmLimit fuel cut limits RPM", out)
        self.assertIn("info: afrTable2: afrTable2 holds the definition default (147 = AFR 14.7 on the AFR scale); "
                      "under this fuel strategy it would read as lambda 1.47: rewrite it before table 2 is used", out)
        self.assertNotIn("warn: afrTable2", out)
        self.assertNotIn("warn: afrTable:", out)
        edited = self.project("edited.emu", classic_project(afr2="93 94 "))
        code, out = self.run_tool("check", edited, "--client", client)
        self.assertIn("warn: afrTable2: fuelStrategy = 'Basic (Lambda)'", out)
        off = self.project("off.emu", classic_project(soft=0))
        code, out = self.run_tool("check", off, "--client", client)
        self.assertIn("info: revLimit: the soft rev limiter is off (enableSoftRevLimiter off): only the rpmLimit "
                      "fuel cut 7200 RPM limits RPM", out)
        self.assertNotIn("warn: revLimit", out)
        client2, p2 = client, self.project("ok.emu", classic_project(rev=7000))
        code, out = self.run_tool("check", p2, "--client", client2)
        self.assertNotIn("revLimit", out)

    def test_show_and_apply_point_at_the_second_table(self):
        client, p = self.classic()
        pointer = "afrTable2 does not fit this scale: see show afrTable2"
        code, out = self.run_tool("show", p, "afrTable", "--client", client)
        self.assertEqual(out.rstrip().splitlines()[-1], pointer)
        code, out = self.run_tool("show", p, "afrTable", "afrTable2", "--client", client)
        self.assertNotIn(pointer, out)
        code, out = self.run_tool("apply", p, self.changes([{"name": "afrTable", "cells": [
            {"row": 0, "col": 0, "value": 0.88}]}]), "-o", str(self.dir / "o.emu"), "--client", client)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(pointer), 1)

    def test_explain_refuses_a_file(self):
        client, p = self.classic()
        code, out = self.run_tool("explain", p, "rpmLimit", "--client", client)
        self.assertEqual(code, 2, out)
        self.assertIn("explain takes setting names; give the project with --project FILE", out)

    def test_explain_tries_a_bare_name_before_a_file(self):
        import os
        client, p = self.classic()
        old = os.getcwd()
        os.chdir(self.dir)
        try:
            (self.dir / "rpmLimit").write_text("x")
            code, out = self.run_tool("explain", "rpmLimit", "--version", "1.227", "--client", client)
            self.assertEqual(code, 0, out)
            self.assertNotIn("a file", out)
            code, out = self.run_tool("explain", "./rpmLimit", "--client", client)
            self.assertEqual(code, 2, out)
        finally:
            os.chdir(old)

    def test_apply_guess_note_once_and_short(self):
        for version in ("0.000", "1.0"):
            client, p = self.classic(version) if version == "0.000" else (str(self.dir / "classic"), self.project(
                "v1.emu", classic_project(version)))
            code, out = self.run_tool("apply", p, self.changes([{"name": "rpmLimit", "value": 7300}]),
                                      "-o", str(self.dir / f"o{version}.emu"), "--client", client)
            self.assertEqual(code, 0, out)
            notes = [line for line in out.splitlines() if "guess" in line]
            self.assertEqual(len(notes), 1, out)
            self.assertIn("chosen by symbol names, a guess (names and scaling may be off; `info` gives the evidence)",
                          notes[0])
            self.assertNotIn("fit equally well", out)


if __name__ == "__main__":
    unittest.main()


REN_V2 = """<project><memorymap><variables>
<symbol name="VSSFilter" storage="ubyte" type="paramList:ignInputFilter" divider="1" unit="" default="0"/>
<symbol name="alsMaxDuration" storage="ubyte" type="value" divider="4" unit="sec" default="20" min="4" max="100"/>
<symbol name="atDefault" storage="ubyte" type="paramList:ignInputFilter" divider="1" unit="" default="1"/>
<symbol name="boostTarget1" storage="ubyte" type="value" divider="-2" offset="50" unit="kPa" default="50" min="0" max="600"/>
<paramlist name="ignInputFilter"><list name="None" value="0"/><list name="Low" value="1"/><list name="High" value="2"/></paramlist>
</variables><tables>
<symbol name="fuelIATCorr" storage="ubyte" width="2" height="1" divider="1" unit="%" min="50" max="150" default="100"/>
</tables></memorymap><configuration/></project>"""
REN_V3 = """<project><memorymap><variables>
<symbol name="VSSInputFilter" storage="ubyte" type="paramList:ignInputFilter" divider="1" unit="" default="0"/>
<symbol name="alsMaxDurationTime" storage="ubyte" type="value" divider="10" unit="s" default="30" min="5" max="150"/>
<symbol name="atDefault" storage="ubyte" type="paramList:ignInputFilter2" divider="1" unit="" default="1"/>
<symbol name="boostTarget1" storage="u12" type="value" divider="1" unit="kPa g" default="20" min="0" max="1000"/>
<paramlist name="ignInputFilter"><list name="None" value="0"/><list name="High" value="1"/><list name="Low" value="3"/></paramlist>
<paramlist name="ignInputFilter2"><list name="None" value="0"/><list name="Other" value="1"/></paramlist>
</variables><tables>
<symbol name="fuelIATCorr" storage="ubyte" width="2" height="1" divider="1" unit="%" offset="-100" min="0" max="200" default="0"/>
</tables></memorymap><configuration/></project>"""


class BlindTestFixesTest(ToolCase):
    """Changes after the blind tests: migrate's project block, renames and sentences; apply rounding;
    origin and diff headers; explain of a list; the short guess note."""

    def defs(self) -> tuple:
        a, b = self.dir / "version2_175.xml", self.dir / "version3_061.xml"
        a.write_text(REN_V2, encoding="utf-8")
        b.write_text(REN_V3, encoding="utf-8")
        p = self.dir / "r.emub"
        p.write_text('<project version="2.175"><variables>'
                     '<symbol name="VSSFilter" value="1" storage="ubyte" type="paramList"/>'
                     '<symbol name="alsMaxDuration" value="80" storage="ubyte" type="value"/>'
                     '<symbol name="atDefault" value="1" storage="ubyte" type="paramList"/>'
                     '<symbol name="boostTarget1" value="138" storage="ubyte" type="value"/>'
                     '</variables><tables><symbol name="fuelIATCorr" storage="ubyte" width="2" height="1" '
                     'data="58 64 "/></tables></project>', encoding="utf-8")
        return ed.Defs(a), ed.Defs(b), ed.open_project(p)

    def test_migrate_lists_every_100_based_table(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        xml = project_xml(version="2.175").replace('name="overrunFuel" storage="ubyte" width="3" height="1" '
                                                   'data="0 -3C -64 "', 'name="overrunFuel" storage="ubyte" '
                                                   'width="3" height="1" data="64 64 64 "')
        self.assertIn('data="64 64 64 "', xml)
        p = self.project("n.emub", xml)
        code, out = self.run_tool("migrate", p, "--client", self.client, "--client", str(v2))
        self.assertEqual(code, 0, out)
        head = out.split("== ABOUT THE DEFINITIONS")[0]
        self.assertIn("    at 100 in every cell, neutral in V2 and +100 % in V3 if copied unconverted: overrunFuel\n",
                      head)
        self.assertNotIn("overrunFuel: cells", head)
        self.assertNotIn(" based", head.split("not listed")[-1] if "not listed" in head else "")

    def test_migrate_first_below_zero(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        p = self.project("a.emub", project_xml(version="2.175"))
        code, out = self.run_tool("migrate", p, "--client", self.client, "--client", str(v2), "--first", "-1")
        self.assertEqual(code, 2, out)
        self.assertIn("--first -1: give 0 or more", out)

    def test_rename_table_is_section_2_only_and_verified(self):
        self.assertEqual(len(tool.RENAMES), 12)
        self.assertNotIn("secTrigerType", tool.RENAMES)     # section 3 of migration-names.md: not a rename
        self.assertEqual(tool.RENAMES["VSSFilter"][0], "VSSInputFilter")

    def test_renamed_dropdown_in_use(self):
        m = tool.migration(*self.defs())
        lines = texts(m, "renamed", True)
        self.assertIn("VSSFilter = 1 'Low' (V2) -> V3 VSSInputFilter: 1 is 'High'; the V2 text is at 3 in V3 ('Low') "
                      "(text match, not a rule); rename per the migration reference (migration-names.md section 2)",
                      lines[0])
        self.assertIn("alsMaxDuration: stored 80; V2 shows 20.0 sec (file / 4), V3 alsMaxDurationTime shows 8.0 s "
                      "(file / 10)", lines[1])
        self.assertNotIn("VSSInputFilter", m.new)
        self.assertNotIn("VSSFilter", m.gone)

    def test_divider_and_reference_sentence(self):
        m = tool.migration(*self.defs())
        line = next(x for x in texts(m, "scaled") if x.startswith("boostTarget1"))
        self.assertEqual(line, "boostTarget1: stored 138; V2 shows 276 kPa (file x 2), V3 shows 138 kPa g (file value); "
                               "offset 50 -> 0 shifts the bounds only (the file holds the displayed value before "
                               "scaling); V2 absolute, V3 gauge per the references (boost.md section 1)")
        self.assertFalse(any("the file value in both" in x.text for x in m.items))

    def test_based_table_shows_the_file_range(self):
        m = tool.migration(*self.defs())
        self.assertEqual(texts(m, "based"), ["fuelIATCorr: cells 88..100 % in this file; a stored 88..100 would mean "
                                            "+88..+100 % in V3 (0 = no correction there)"])

    def test_default_values_are_counted_not_listed(self):
        m = tool.migration(*self.defs())
        self.assertEqual(texts(m, "meaning", False), ["atDefault = 1: V2 'Low', V3 'Other'"])
        self.assertEqual(texts(m, "meaning", True), [])

    def test_migrate_layout_and_all(self):
        v2 = build_client(self.dir / "v2client", line="V2")
        p = self.project("a.emub", project_xml(version="2.175", fueling=1))
        code, out = self.run_tool("migrate", p, "--client", self.client, "--client", str(v2), "--first", "1")
        self.assertEqual(code, 0, out)
        head = out.split("== ABOUT THE DEFINITIONS")[0]
        self.assertIn("== IN THIS PROJECT: ", head)
        self.assertIn("fuelingType = 1: V2 'Alpha N old', V3 'Alpha-N'", head)
        self.assertIn("not this file's values: counts and the first 1 of each (--all lists everything)", out)
        self.assertIn("  same name, something in the definition differs: 2\n    fuelingType", out)
        self.assertIn("... 1 more (--all)", out)
        code, full = self.run_tool("migrate", p, "--client", self.client, "--client", str(v2), "--all")
        self.assertNotIn("more (--all)", full)

    def test_apply_rounds_to_the_nearest_stored_value(self):
        s = ed.Symbol("gearRatio1", "variable", "word", "value", divider=128, minimum=0, maximum=65535)
        rounded: list = []
        self.assertEqual(tool.file_value(s, "gearRatio1", 8.1484, False, rounded), 1043)
        self.assertEqual(tool.file_value(s, "gearRatio1", 8.148, False, rounded), 1043)
        self.assertEqual(tool.file_value(s, "gearRatio1", 8.1484375, False, rounded), 1043)
        self.assertFalse(hasattr(tool, "ROUNDED"))
        self.assertEqual(rounded, ["gearRatio1: 8.1484 stored as file value 1043 = 8.1484375 (the nearest step of "
                                        "0.0078125)", "gearRatio1: 8.148 stored as file value 1043 = 8.1484375 (the "
                                        "nearest step of 0.0078125)"])
        with self.assertRaises(ed.ToolError):
            tool.file_value(s, "gearRatio1", 1043.5 / 128, False)       # halfway: refused

    def test_table_cells_as_shown_read_back_to_the_same_file_value(self):
        # divider 128 with prec 2: file 89 (0.6953) printed as 0.70 would be stored back as 90
        s = ed.Symbol("wboLambdaTable", "table", "ubyte", divider=128, prec=2, width=1, height=1,
                      minimum=0, maximum=255)
        self.assertEqual(tool.fmt_cell(s, 89), "0.6953125")
        self.assertEqual(tool.fmt_cell(s, 128), "1.00")
        for v in range(256):
            self.assertEqual(tool.file_value(s, s.name, float(tool.fmt_cell(s, v)), False), v, v)

    def test_apply_prints_the_exact_stored_value(self):
        src = self.project("a.emub3")
        out = self.dir / "o.emub3"
        code, text = self.run_tool("apply", src, self.changes([{"name": "veTable", "cells": [
            {"row": 0, "col": 0, "value": 42.86}]}]), "-o", str(out), "--client", self.client)
        self.assertEqual(code, 0, text)
        self.assertIn("veTable r0 c0: 42.86 stored as file value 429 = 42.9 % (the nearest step of 0.1 %)", text)

    def test_origin_dedupes_by_content(self):
        maps = self.dir / "maps"
        maps.mkdir()
        bm = Path(self.client) / "Base maps"
        bm.mkdir()
        for folder in (maps, bm):
            (folder / "base.emub3").write_text(project_xml(rpm=6000), encoding="utf-8")
        code, out = self.run_tool("origin", self.project("a.emub3"), "--maps", str(maps), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("1 base maps compared", out)
        self.assertIn(f"base.emub3 (same file in {maps} and {bm})", out)

    def test_diff_header(self):
        code, out = self.run_tool("diff", self.project("a.emub3"), self.project("b.emub3", project_xml(rpm=7000)),
                                  "--client", self.client)
        self.assertEqual(out.splitlines()[0], "A is the first file, B the second; each line reads 'A value -> B value'")
        self.assertIn("rpmLimit: 6600 rpm -> 7000 rpm", out)

    def test_explain_a_list_name(self):
        code, out = self.run_tool("explain", "pupdList", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("pupdList  (option list, not a setting; version3_061.xml)", out)
        self.assertIn("list used by: primTrigPullup", out)
        self.assertIn("    4 = Pulldown 4K7", out)

    def test_guess_note_short_except_info(self):
        p = self.project("old.emub3", project_xml(version="0.000"))
        code, out = self.run_tool("show", p, "rpmLimit", "--client", self.client)
        notes = [x for x in out.splitlines() if x.startswith("note:")]
        self.assertEqual(len(notes), 1, out)
        self.assertIn("chosen by symbol names, a guess (names and scaling may be off; `info` gives the evidence)",
                      notes[0])
        code, out = self.run_tool("info", p, "--client", self.client)
        self.assertIn("by symbol names and table sizes: ", out)
        self.assertIn("fit equally well", out)


class CaseRunFixesTest(ToolCase):
    """Found while running the blind-test cases: diff units and repeated changes; a V3 0-based table at 100."""

    def test_diff_table_unit_and_repeated_changes(self):
        b = self.project("b.emub3", project_xml(ve="258 258 258 258 258 258 "))
        code, out = self.run_tool("diff", self.project("a.emub3"), b, "--client", self.client)
        self.assertIn("veTable  [Fueling / VE table]: 6 of 6 cells differ, %", out)
        c = self.project("d.emub3", project_xml().replace('data="190 1A4 1B8 1C2 1D6 1EA "',
                                                         'data="190 190 190 190 190 1EA "'))
        e = self.project("e.emub3", project_xml().replace('data="190 1A4 1B8 1C2 1D6 1EA "',
                                                         'data="258 258 258 258 258 1EA "'))
        code, out = self.run_tool("diff", c, e, "--client", self.client)
        self.assertIn("  40.0 -> 60.0 in 5 cell(s): r0 c0, r0 c1, r0 c2, r1 c0, r1 c1", out)

    def test_check_v3_zero_based_table_full_of_100(self):
        p = self.project("a.emub3", project_xml().replace('data="0 -3C -64 "', 'data="64 64 64 "'))
        code, out = self.run_tool("check", p, "--client", self.client)
        self.assertIn("warn: overrunFuel: every cell is 100 %: in V3 this table is 0-based (offset -100, 0 = no "
                      "correction), so 100 adds 100 %", out)
        code, out = self.run_tool("check", self.project("b.emub3"), "--client", self.client)
        self.assertNotIn("every cell is 100", out)


NEAR_V2 = REN_V2.replace('<paramlist name="ignInputFilter">', '<symbol name="secTrigerType" storage="ubyte" '
                         'type="paramList" divider="1" unit="" default="0"/>\n<paramlist name="secTrigerType"><list '
                         'name="Do not use cam sync" value="0"/><list name="N+1 60%" value="12"/></paramlist>\n'
                         '<paramlist name="ignInputFilter">')
NEAR_V3 = REN_V3.replace('<paramlist name="ignInputFilter">', '<symbol name="secTrigerPattern" storage="ubyte" '
                         'type="paramList" divider="1" unit="" default="0"/>\n<paramlist name="secTrigerPattern"><list '
                         'name="Do not use" value="0"/><list name="N+1 60%" value="9"/><list name="Lancer EVO / Mazda '
                         'MX - 5 2 teeth" value="12"/></paramlist>\n<paramlist name="ignInputFilter">')


class NearestTest(unittest.TestCase):
    def test_nearest_dropdown_pair_in_use(self):
        self.assertEqual(tool.NEAREST["secTrigerType"][0], "secTrigerPattern")
        self.assertNotIn("etcEnable", tool.NEAREST)      # a bool in V2: not a drop-down pair
        with tempfile.TemporaryDirectory() as d:
            a, b, p = Path(d) / "version2_175.xml", Path(d) / "version3_061.xml", Path(d) / "n.emub"
            a.write_text(NEAR_V2, encoding="utf-8")
            b.write_text(NEAR_V3, encoding="utf-8")
            p.write_text('<project version="2.175"><variables><symbol name="secTrigerType" value="12" storage="ubyte" '
                         'type="paramList"/></variables><tables/></project>', encoding="utf-8")
            m = tool.migration(ed.Defs(a), ed.Defs(b), ed.open_project(p))
        self.assertEqual(texts(m, "meaning", True), [
            "secTrigerType = 12 'N+1 60%' in V2; secTrigerPattern 12 is 'Lancer EVO / Mazda MX - 5 2 teeth' in V3; the "
            "V2 text is at 9 in V3 ('N+1 60%') (text match, not a rule); " + tool.NEAREST_LABEL])
        self.assertEqual(texts(m, "gone", True), [])

    def test_nearest_pair_with_the_same_text_is_not_a_meaning_change(self):
        with tempfile.TemporaryDirectory() as d:
            a, b, p = Path(d) / "version2_175.xml", Path(d) / "version3_061.xml", Path(d) / "n.emub"
            a.write_text(NEAR_V2, encoding="utf-8")
            b.write_text(NEAR_V3.replace('name="Lancer EVO / Mazda MX - 5 2 teeth" value="12"',
                                         'name="N+1 60%" value="12"'), encoding="utf-8")
            p.write_text('<project version="2.175"><variables><symbol name="secTrigerType" value="12" storage="ubyte" '
                         'type="paramList"/></variables><tables/></project>', encoding="utf-8")
            m = tool.migration(ed.Defs(a), ed.Defs(b), ed.open_project(p))
        self.assertEqual(texts(m, "meaning"), [])
        self.assertEqual(texts(m, "gone"), [])
        self.assertEqual(texts(m, "nearest_same", True), ["secTrigerType = 12 'N+1 60%' in V2; secTrigerPattern 12 "
                                                          "is 'N+1 60%' in V3"])

    def test_nearest_pair_reworded_only_uses_the_option_key(self):
        with tempfile.TemporaryDirectory() as d:
            a, b, p = Path(d) / "version2_175.xml", Path(d) / "version3_061.xml", Path(d) / "n.emub"
            a.write_text(NEAR_V2, encoding="utf-8")
            b.write_text(NEAR_V3.replace('name="Lancer EVO / Mazda MX - 5 2 teeth" value="12"',
                                         'name="n+1 60 %" value="12"'), encoding="utf-8")
            p.write_text('<project version="2.175"><variables><symbol name="secTrigerType" value="12" storage="ubyte" '
                         'type="paramList"/></variables><tables/></project>', encoding="utf-8")
            m = tool.migration(ed.Defs(a), ed.Defs(b), ed.open_project(p))
        self.assertEqual(texts(m, "meaning"), [])
        self.assertEqual(texts(m, "reworded", True), [
            "secTrigerType = 12 'N+1 60%' in V2; secTrigerPattern 12 is 'n+1 60 %' in V3; " + tool.NEAREST_LABEL])
