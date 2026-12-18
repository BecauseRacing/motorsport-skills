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

import emupro_project as tool  # noqa: E402
from test_emupro_defs import PROJECT, build_client, run_tool, zip_project  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
