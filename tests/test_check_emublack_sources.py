"""The emu-black citation checker, on synthetic client folders, PDF texts and a synthetic skill."""

from __future__ import annotations

import argparse
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_emublack_sources as tool

PROJECT = """<project><memorymap><structures><struct name="eSens"><symbol name="member"/></struct></structures>
<variables><symbol name="rpmLimit"/><symbol name="fuelType" type="paramList"/>
<paramlist name="fuelingType"><list name="A" value="0"/></paramlist></variables>
<tables><symbol name="veTable"/></tables></memorymap>
<configuration>
 <item name="Fueling"><group name="General"><paramblock name="Limits">
   <param name="Rev limit" variable="rpmLimit"/><rule/><param name="Pullup/Pulldown" variable="x"/></paramblock>
   <table name="VE" variable="veTable"/></group>
  <wizard name="Injectors wizard"><param name="Inner"/></wizard><function name="Fn 1"/></item>
 <item name="CAN, Serial"><group name="IAT, CLT"><param name="Mode"/></group></item>
</configuration></project>"""
LOG = """<log><frameData><variables><symbol name="analogIn4" group="Analog"/></variables>
<paramlist name="logStates"><list name="Off" value="0"/></paramlist></frameData>
<presets><preset name="Basic"/></presets></log>"""
HELP = '<content><items><item id="Fueling"/><item id="Fueling/General"/></items></content>'
SOURCES = """# Sources

| Key | Title | Link |
| --- | --- | --- |
| `guide3` | Guide | [PDF](https://example.invalid/files/Guide%20Three.pdf) |
| `manual-black` | Manual | [PDF](https://example.invalid/files/Manual.pdf) |
| `nolink` | No file | none |

| Marker | Means |
| --- | --- |
| `[help: Fueling#x]` | example |
"""
LINE_START = "[def: example]: not a link\n"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def build_client(base: Path, version: str, help_xml: bool) -> Path:
    write(base / f"XML/Project/version{version}.xml", PROJECT)
    write(base / f"XML/Log/version{version}.xml", LOG)
    if help_xml:
        write(base / "Resources/Help/EN/Fueling.xml", HELP)
        write(base / "Base maps/Starter_Map.emub3", "x")
    else:
        write(base / "Help/EN/Fuelling_Basics.html", '<html><a name="top"></a><h1 id="sec">x</h1></html>')
    write(base / "XML/Sensors.xml", "<s/>")
    return base


class CheckEmuBlackSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        base = Path(cls.temp.name)
        cls.black3 = build_client(base / "b3", "3_061", True)
        cls.black2 = build_client(base / "b2", "2_175", False)
        cls.classic = build_client(base / "c1", "1_227", False)
        write(base / "txt/Guide Three.txt", "one\ftwo\fthree\f")
        write(base / "txt/Manual.txt", "one\ftwo")
        cls.pdf = base / "txt"
        write(base / "dm/Xml/EMU_BLACK_V3/log.xml", "x")
        cls.dm = base / "dm"
        write(base / "maps/sub/Car_Map_V1.emub", "x")
        cls.maps = base / "maps"
        write(base / "samples/Dyno/Dyno.emublog", "x")
        cls.samples = base / "samples"
        cls.emupro = base / "emupro"
        cls.skill = base / "skill"
        for name in tool.SHARED:
            write(cls.emupro / f"references/shared-{name}.md", f"shared {name}\n")
            write(cls.skill / f"references/shared-{name}.md", f"shared {name}\n")
        write(cls.skill / "references/sources.md", SOURCES)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def args(self, **given) -> argparse.Namespace:
        names = dict(black3=self.black3, black2=self.black2, classic=self.classic, pdf=self.pdf,
                     datamaster=self.dm, maps=self.maps, samples=self.samples)
        names.update(given)
        return argparse.Namespace(**{k: names.get(k) for k in
                                     ("black3", "black2", "classic", "pdf", "datamaster", "maps", "samples")})

    def run_check(self, text: str, name: str = "references/topic.md", **given) -> tool.FileResult:
        path = write(self.skill / name, text)
        self.addCleanup(path.unlink, missing_ok=True)
        results, _ = tool.run(self.args(**given), self.skill, self.emupro)
        return next(r for r in results if r.name == name)

    def test_every_kind_passes(self):
        res = self.run_check(
            "[help: Fueling#Fueling/General] [help: Fueling] [help2: Fuelling_Basics.html#sec] [help1: Fuelling_Basics.html]\n"
            "[def: rpmLimit] [def: veTable] [def: struct eSens] [def2: rpmLimit] [def1: veTable]\n"
            "[menu: Fueling/General/Limits/Rev limit] [menu: Fueling/General] [menu: Fueling/Injectors wizard/Inner]\n"
            "[menu: Fueling/Fn 1] [menu2: Fueling/General/VE] [menu1: Fueling]\n"
            "[enum: fuelingType] [enum: logStates] [enum2: fuelingType] [enum1: logStates]\n"
            "[logdef: analogIn4] [logdef: Basic] [logdef2: analogIn4] [logdef1: logStates]\n"
            "[client: XML/Sensors.xml] [client2: XML/Sensors.xml] [client1: Help/EN/Fuelling_Basics.html]\n"
            "[dm: Xml/EMU_BLACK_V3/log.xml] [pdf: guide3 p3] [maps: Starter_Map] [maps: Car_Map_V1] [sample: Dyno.emublog]\n"
            "[sample: Dyno]\n")
        self.assertEqual(res.failures, [])
        self.assertEqual((res.checked, sum(res.skipped.values())), (32, 0))

    def test_every_kind_fails(self):
        cases = {
            "[help: Nope#x]": "no help file", "[help: Fueling#missing]": "no help item id",
            "[help2: fuelling_basics.html]": "no V2 help file", "[help2: Fuelling_Basics.html#nope]": "no id or name",
            "[help1: Nope.html]": "no Classic help file",
            "[def: member]": "no variable or table symbol", "[def2: nothere]": "no variable or table symbol",
            "[def: struct eNone]": "no <struct", "[def1: struct eSens2]": "no <struct",
            "[menu: General/Limits]": "no menu path", "[menu: Fueling/Limits]": "no menu path",
            "[menu: Fueling/General/Rev limit]": "no menu path", "[menu2: Fueling/Nothing]": "no menu path",
            "[menu1: fueling]": "no menu path",
            "[enum: nothing]": "no paramlist", "[enum2: nothing]": "no paramlist", "[enum1: nothing]": "no paramlist",
            "[logdef: nothing]": "no element", "[logdef2: nothing]": "no element", "[logdef1: nothing]": "no element",
            "[client: xml/Sensors.xml]": "no file or folder", "[client2: XML/Nope.xml]": "no file or folder",
            "[dm: Xml/none.xml]": "no 'Xml/none.xml'", "[maps: Nope]": "no base map", "[sample: Nope.emublog]": "no sample",
            "[pdf: guide3 p4]": "page out of range", "[pdf: guide3 p0]": "page out of range",
            "[pdf: guide3 p3-5]": "page out of range", "[pdf: other p1]": "unknown PDF key",
            "[pdf: guide3 pages]": "cannot read page", "[pdf: guide3 p3-p2]": "page out of range",
            "[help3: x]": "unknown marker kind", "[pdf2: guide3 p1]": "unknown marker kind",
            "[def: ]": "empty marker", "[pdf: p3]": "page without a PDF key",
        }
        for marker, message in cases.items():
            with self.subTest(marker=marker):
                res = self.run_check(f"text {marker} text\n")
                self.assertEqual(res.failed, 1, res.failures)
                self.assertIn(message, res.failures[0])
                self.assertIn(":1:", res.failures[0])

    def test_multi_item_markers_and_kind_changes(self):
        res = self.run_check("[def: rpmLimit, veTable, nothere1, nothere2]\n"
                             "[pdf: guide3 p1, p2; def: rpmLimit; menu: Fueling/General; enum: fuelingType]\n"
                             "[pdf: guide3 p1, manual-black p2, p2]\n"
                             "[menu: Fueling/General/Limits/Rev limit, Fueling/General/VE]\n")
        self.assertEqual(res.failed, 2, res.failures)
        self.assertIn("nothere1", res.failures[0])
        self.assertIn("nothere2", res.failures[1])
        self.assertEqual(res.checked, 2 + 5 + 3 + 2, res.failures)

    def test_page_forms(self):
        res = self.run_check("[pdf: guide3 p1-3] [pdf: guide3 p1 to p3] [pdf: guide3 p2 to 3] [pdf: guide3]\n"
                             "[pdf: guide3 p1, p3-p3] [pdf: manual-black p2] [pdf: manual-black p3]\n")
        self.assertEqual(res.checked, 7)
        self.assertEqual(res.failed, 1, res.failures)
        self.assertIn("2 pages", res.failures[0])

    def test_menu_names_with_commas_and_slashes(self):
        res = self.run_check("[menu: CAN, Serial/IAT, CLT/Mode] [menu: Fueling/General/Limits/Pullup/Pulldown]\n"
                             "[menu: CAN, Serial/IAT, CLT/Mode, Fueling/General]\n")
        self.assertEqual((res.failed, res.checked), (0, 4), res.failures)

    def test_skipped_when_the_source_is_not_given(self):
        res = self.run_check("[def: x] [def2: x] [help1: x.html] [dm: x] [maps: x] [sample: x] [pdf: guide3 p9]\n",
                             black3=None, black2=None, classic=None, pdf=None, datamaster=None, maps=None,
                             samples=None)
        self.assertEqual((res.checked, res.failed, sum(res.skipped.values())), (0, 0, 7), res.failures)
        res = self.run_check("[def: nothere] [def2: rpmLimit]\n", black3=None)
        self.assertEqual((res.checked, res.failed, sum(res.skipped.values())), (1, 0, 1), res.failures)
        res = self.run_check("[maps: Starter_Map]\n", maps=None)
        self.assertEqual((res.checked, res.failed), (1, 0))

    def test_pdf_key_must_be_listed_even_without_pdf_folder(self):
        res = self.run_check("[pdf: nolink p1] [pdf: nokey p1]\n", pdf=None)
        self.assertEqual(res.failed, 1, res.failures)
        self.assertIn("nokey", res.failures[0])
        res = self.run_check("[pdf: nolink p1]\n")
        self.assertEqual((res.failed, sum(res.skipped.values())), (0, 1))

    def test_builtin_key_table_until_sources_md_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            skill = Path(temp)
            write(skill / "SKILL.md", "[pdf: guide3 p3] [pdf: guide3 p4] [pdf: pnp-nissan76 p1] [pdf: nokey p1]\n")
            for name in tool.SHARED:
                write(skill / f"references/shared-{name}.md", f"shared {name}\n")
            write(Path(temp) / "txt/EMU_BLACK_V3_Software_Guide.txt", "a\fb\fc\f")
            write(Path(temp) / "txt/Nissan_76_Pin_Interconnector_Foo.txt", "a\f")
            args = self.args(pdf=Path(temp) / "txt")
            results, source = tool.run(args, skill, self.emupro)
        self.assertEqual(source, "built-in table")
        res = next(r for r in results if r.name == "SKILL.md")
        self.assertEqual((res.checked, res.failed), (2, 2), res.failures)

    def test_non_markers_are_ignored(self):
        res = self.run_check(
            "- [x] done [ ] open [assumed] [assumed: needs a test] [documented] [measured]\n"
            "A [def: rpmLimit](file.md) link and [text](references/other.md) and [1] and `[def: nothere]`.\n"
            "```\n[def: nothere]\n[pdf: other p1]\n```\n"
            "``a `[menu: x]` b``\n")
        self.assertEqual((res.checked, res.failed), (0, 0), res.failures)

    def test_marker_may_wrap_lines(self):
        res = self.run_check("a\n[def: rpmLimit,\n veTable]\n")
        self.assertEqual((res.checked, res.failed), (2, 0))
        res = self.run_check("a\nb [def: rpmLimit,\n nothere]\n")
        self.assertIn(":2:", res.failures[0])

    def test_line_start_rule(self):
        for line in ("[def: rpmLimit]: text", "   [pdf: guide3 p1]: text", "[assumed]: text", "[documented]: x",
                     "[measured]: x", "[assumed: why]: x"):
            with self.subTest(line=line):
                res = self.run_check(f"fine\n{line}\n")
                self.assertTrue(any(":2:" in f and "starts with a marker" in f for f in res.failures), res.failures)
        res = self.run_check("text [def: rpmLimit]: text\n- [def: rpmLimit]: text\n    [def: rpmLimit]: code\n")
        self.assertEqual(res.failed, 0, res.failures)

    def test_sources_md_shows_markers_but_line_start_rule_applies(self):
        path = self.skill / "references/sources.md"
        self.addCleanup(write, path, SOURCES)
        results, _ = tool.run(self.args(), self.skill, self.emupro)
        res = next(r for r in results if r.name == "references/sources.md")
        self.assertEqual((res.checked, res.failed), (0, 0), "the example table is not resolved")
        write(path, SOURCES + LINE_START)
        results, _ = tool.run(self.args(), self.skill, self.emupro)
        res = next(r for r in results if r.name == "references/sources.md")
        self.assertEqual(res.failed, 1, res.failures)

    def test_shared_files_must_be_identical(self):
        path = self.skill / "references/shared-sensors.md"
        original = path.read_bytes()
        self.addCleanup(path.write_bytes, original)
        results, _ = tool.run(self.args(), self.skill, self.emupro)
        self.assertEqual([r.failed for r in results if r.name.startswith("references/shared-")], [0] * 5)
        path.write_bytes(original + b"[def: nothere]\n")
        results, _ = tool.run(self.args(), self.skill, self.emupro)
        bad = [r for r in results if r.failed]
        self.assertEqual([r.name for r in bad], ["references/shared-sensors.md"])
        self.assertIn("not byte-identical", bad[0].failures[0])
        path.unlink()
        results, _ = tool.run(self.args(), self.skill, self.emupro)
        self.assertIn("missing", next(r for r in results if r.failed).failures[0])

    def test_main_output_and_exit_code(self):
        def run(*extra: str) -> int:
            return tool.main(["--skill", str(self.skill), "--emupro", str(self.emupro),
                              "--black3", str(self.black3), *extra])

        write(self.skill / "SKILL.md", "[def: rpmLimit]\n")
        self.addCleanup((self.skill / "SKILL.md").unlink, missing_ok=True)
        self.assertEqual(run(), 0)
        write(self.skill / "SKILL.md", "[def: nothere]\n")
        self.assertEqual(run(), 1)

    def test_main_reports_a_folder_that_is_not_a_client(self):
        self.assertEqual(tool.main(["--skill", str(self.skill), "--black3", self.temp.name]), 1)
        self.assertEqual(tool.main(["--skill", self.temp.name + "/none"]), 1)


class NotUtf8Test(unittest.TestCase):
    def test_reference_and_sources_md_that_are_not_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            skill, emupro = Path(d) / "skill", Path(d) / "emupro"
            for name in tool.SHARED:
                write(emupro / f"references/shared-{name}.md", "x\n")
                write(skill / f"references/shared-{name}.md", "x\n")
            bad = skill / "references/topic.md"
            bad.write_bytes(b"caf\xe9\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(tool.main(["--skill", str(skill), "--emupro", str(emupro)]), 1)
            self.assertIn("topic.md: not UTF-8 (byte 3", err.getvalue())
            bad.unlink()
            (skill / "references/sources.md").write_bytes(b"| `k` | \xff |\n")
            with self.assertRaisesRegex(tool.ConfigError, "sources.md: not UTF-8"):
                tool.run(argparse.Namespace(black3=None, black2=None, classic=None, pdf=None, datamaster=None,
                                            maps=None, samples=None), skill, emupro)


if __name__ == "__main__":
    unittest.main()
