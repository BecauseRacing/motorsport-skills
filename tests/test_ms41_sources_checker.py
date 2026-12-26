"""The bmw-ms41 citation checker, on synthetic sources and a synthetic skill."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_ms41_sources as tool


def rom(xmlid: str, *tables: str, base: str = "", ecuid: str = "") -> str:
    names = "".join(f'<table name="{t}" storageaddress="0x10"/>' for t in tables)
    return (f'<rom base="{base}"><romid><xmlid>{xmlid}</xmlid><ecuid>{ecuid}</ecuid></romid>{names}'
            '<table name="No Address"/></rom>')


def build_sources(base: Path) -> Path:
    files = {
        "wiki/Siemens_MS41.wiki": "= Ignition =\n",
        "wikifiles/x": "",
        tool.XDF: "<XDFFORMAT><XDFTABLE><title>ip_igab__n__maf</title></XDFTABLE>"
                  "<XDFTABLE><title>id_maf_tab (16x16)</title></XDFTABLE></XDFFORMAT>",
        tool.DIOLUM: "<roms>" + rom("partial 24ko MS41.1 ID60 Diolum", "Ignition Timing - Base", "Knock (new)",
                                    "DTC 57, 59 - Step (new)") + rom("partial 24ko MS41.2 ID12 Diolum", "M3 Only") + "</roms>",
        tool.RUSTLE: "<roms>" + rom("ID12_BASE", "Load Limit") + rom("12", "Byte 4", base="ID12_BASE")
                     + rom("SS1v2", "Boost", ecuid="SHINDE1") + "</roms>",
        tool.LOGGER: '<logger><ecuparam name="Engine Load"/></logger>',
        tool.CAPTURES + "/car-revtest.csv": "x",
        tool.TRAINING: "one\ftwo\fthree\f",
        tool.IMAGES: "key\tfile\nID12-M3\ta.bin\nID60-328i\tb.bin\n",
        "git41/jjshoots__e36cli/research/a.md": "x",
        "git41/jjshoots__e36cli/.git/config": "x",
        "git/OpenMS41__pyms41/README.md": "x",
        "git41/CAATZ__BimmerStein-ECU-Tool/engines/patcher/a.asm": "x",
        "git41/Diolum__MS41-Simulator-M52/README.md": "x",
    }
    for name, text in files.items():
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        (base / name).write_text(text, encoding="utf-8")
    return base


class CheckMs41SourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.sources = build_sources(Path(temp.name) / "src")
        cls.skill = Path(temp.name) / "skill"
        (cls.skill / "references").mkdir(parents=True)

    def check(self, text: str, name: str = "topic.md"):
        path = self.skill / "references" / name
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return tool.check(self.sources, self.skill)

    def test_good_markers(self):
        res = self.check(
            "`ip_igab__n__maf` (\"Ignition Timing - Base\") [wiki: Siemens MS41#Ignition] [xdf: ip_igab__*]\n"
            "[dio: ID60/Ignition Timing - Base, ID12/M3 Only] [dio: ID60/*] [dio: ID1*/M3 Only] [dio: ID60/\"Knock (new)\"]\n"
            "[dio: ID60/DTC 57, 59 - Step (new)] [rr: ID12/Load Limit, ID12/Byte 4] [rr: SHINDE1/Boost]\n"
            "[bin: ID12-M3, ID60-*] [train: 1] [train: 2-3, 1] [log: car-revtest.csv] [ldef: Engine Load]\n"
            "[repo: jjshoots/e36cli/research/a.md] [repo: OpenMS41/pyms41/README.md] `id_maf_tab`\n"
            "[assumed: a guess / a log would confirm it [bin: ID12-M3]] [web](x.md)\n")
        self.assertEqual((res.errors, res.warnings), ([], []))
        self.assertEqual(res.counts["dio"], 6)

    def test_each_error(self):
        cases = {
            "[xdf; ip_igab__n__maf]": "cannot read marker",
            "[pdf: x]": "unknown marker kind",
            "[xdf: ip_iga_wrong]": "no item",
            "[dio: ID60/M3 Only]": "no table",
            "[dio: ID12/No Address]": "no table",
            "[dio: ID59/Knock (new)]": "no table",
            "[dio: ID12/Knock*]": "no table",
            "[dio: ID60/]": "no table",
            "[dio: */M3 Only]": "not in ID60",
            "[rr: MS413/Boost]": "no table",
            "[dio: ID7*/M3 Only]": "no family",
            "[dio: ID60/M3 Only, ID12/*]": "no table",
            "[bin: ]": "empty item",
            "[bin: ID12-M3, ]": "empty item",
            "[bin: ID12-M3,, ID60-328i]": "empty item",
            "[train: 0]": "no page",
            "[train: 2-9]": "no page",
            "[bni:ID12-M3]": "unknown marker kind 'bni'",
            "[assumed: why / what": "not closed",
            "as in dio: ID60/M3 Only": "without brackets",
            "Set ip_iga__wrong to 0.": "not in the 1429861 XDF",
            "Set `ldpm_n__wrong` to 0.": "not in the 1429861 XDF",
            "Car 4USXX0000AB000000 idles.": "VIN",
            "Car wbaxx0000ab000000 idles.": "VIN",
            "[dio: Ignition Timing - Base]": "no table",
            "[rr: ID60/Byte 4]": "no table",
            "[bin: ID59]": "no image key",
            "[train: 4]": "no page",
            "[train: 3-2]": "no page",
            "[train: p. 2]": "not a page",
            "[log: car-other.csv]": "no capture",
            "[ldef: Engine load]": "no parameter",
            "[web: nokey]": "not in references/sources.md",
            "[wiki: Siemens MS41#Nope]": "no heading",
            "[assumed: see bin: ID12-M3]": "its own brackets",
            "[bin: ID12-M3; xdf: ip_igab__n__maf]": "mixed kinds",
            "[repo: jjshoots/e36cli]": "not owner/repo/path",
            "[repo: jjshoots/e36cli/.git/config]": "not owner/repo/path",
            "[repo: CAATZ/BimmerStein-ECU-Tool/engines/patcher/a.asm]": "do not cite it",
            "[repo: Diolum/Siemens-MS41-definitive-definitions/MS41_Diolum_Definitions.xml]": "do not cite it",
            "[repo: Diolum/MS41-Simulator-M52/README.md]": "not in a repository about MS41",
            "[repo: CAATZ/BimmerStein-ECU-Tool/engines]": "matches a disassembly or vendor source",
            "[repo: CAATZ/BimmerStein-ECU-Tool/eng*]": "matches a disassembly or vendor source",
            "Set `ip_iga_wrong` to 0.": "not in the 1429861 XDF",
            "Car WBAXX0000AB000000 idles.": "VIN",
        }
        for marker, message in cases.items():
            with self.subTest(marker=marker):
                errors = self.check("first line\n" + marker + "\n").errors
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])
                self.assertTrue(errors[0].startswith("references/topic.md:2:"), errors[0])

    def test_mixed_kinds_after_a_comma(self):
        errors = self.check("[bin: ID12-M3, xdf: ip_igab__n__maf]\n").errors
        self.assertTrue(any("mixed kinds" in e for e in errors), errors)

    def test_names_of_other_dmes_only_warn_in_from_ms43(self):
        res = self.check("MS43 has `ip_iga_wrong`.\n", "from-ms43.md")
        self.assertEqual((len(res.errors), len(res.warnings)), (0, 1))

    def test_near_miss_of_a_title_warns(self):
        res = self.check('Lower "Knock" and "ignition timing - base", not "some words".\n')
        self.assertEqual(res.errors, [])
        self.assertEqual(len(res.warnings), 2, res.warnings)

    def test_an_invented_title_warns(self):
        res = self.check('Lower "Ignition Timing - Bse", not "Ignition Timing - ..." or "Ignition Timing*".\n')
        self.assertEqual((res.errors, len(res.warnings)), ([], 1), res.warnings)
        self.assertIn("no title of any definition", res.warnings[0])

    def check_script(self, text: str):
        folder = self.skill / "scripts"
        folder.mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, folder)
        (folder / "a.py").write_text(text, encoding="utf-8")
        return tool.check(self.sources, self.skill)

    def test_f_string_fields_are_placeholders(self):
        res = self.check_script('x = f"[dio: ID60/{name}] [xdf: {n!r:>4}]"\ny = f"{a}{b[1]} {f\'{c}\'}"\n')
        self.assertEqual((res.errors, res.placeholders), ([], 2), res.warnings)

    def test_the_fixed_part_of_an_f_string_is_checked(self):
        errors = self.check_script('x = 1\ny = f"{x} [bin: ID59] {x}"  # [train: 9]\n').errors
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all(e.startswith("scripts/a.py:2:") for e in errors), errors)

    def test_folders_that_are_absent_are_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            old = build_sources(Path(temp))
            for name in ("git41", "inv41", "web41"):
                shutil.rmtree(old / name)
            page = self.skill / "references/topic.md"
            page.write_text('"Knock" [dio: ID60/x] [bin: x] [train: 9] [log: x] [ldef: x] [xdf: ip_igab__n__maf]\n'
                            "[repo: jjshoots/e36cli/research/a.md] [repo: OpenMS41/pyms41/README.md]\n")
            self.addCleanup(page.unlink)
            res = tool.check(old, self.skill)
            self.assertEqual((res.errors, len(res.warnings)), ([], 1), res.warnings)
            self.assertIn("git41, inv41, web41: 6 markers not checked", res.warnings[0])
            page.write_text("[repo: OpenMS41/pyms41/nope.md] [rr: ID12/nope] [dio: */x]\n")
            self.assertEqual(len(tool.check(old, self.skill).errors), 2)

    def test_the_vin_is_not_repeated(self):
        self.assertNotIn("WBAXX", " ".join(self.check("WBAXX0000AB000000\n").errors))

    def test_sources_page_is_checked_but_for_its_format_table(self):
        errors = self.check("# x\n\n## Citation markers\n\n| `[ldef: SHOWN]` | example |\n\nText [ldef: BAD1]\n\n"
                            "## Web keys\n\n| `good` | https://example.org |\n| a | [ldef: BAD2] [web: good] |\n",
                            "sources.md").errors
        self.assertEqual([e.split(":")[1] for e in errors], ["7", "12"], errors)


if __name__ == "__main__":
    unittest.main()
