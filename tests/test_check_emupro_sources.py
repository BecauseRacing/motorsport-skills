"""The emu-pro citation checker, on a synthetic client folder and a synthetic skill."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_emupro_sources as tool
from test_emupro_defs import build_client

SOURCES = """# EMU PRO: sources

| Key | Title | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `guide` | Guide | [PDF](https://example.invalid/files/Guide.pdf) | 1 | 2026-12-18 |
| `zipped` | In a zip | [ZIP](https://example.invalid/files/Pack.zip) | | 2026-12-18 |
"""


class CheckEmuProSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        base = Path(cls.temp.name)
        cls.client = build_client(base / "client")
        cls.pdf = base / "txt"
        cls.pdf.mkdir()
        (cls.pdf / "Guide.txt").write_text("page one\fpage two\fpage three\f", encoding="utf-8")
        cls.datamaster = base / "dm"
        (cls.datamaster / "Xml").mkdir(parents=True)
        (cls.datamaster / "Xml/defaultMath.dmmath").write_text("x", encoding="utf-8")
        cls.skill = base / "skill"
        (cls.skill / "references").mkdir(parents=True)
        (cls.skill / "references/sources.md").write_text(SOURCES, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_check(self, text: str, name: str = "topic.md") -> tool.Result:
        path = self.skill / "references" / name
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return tool.check(self.client, self.pdf, self.datamaster, skill=self.skill)

    def test_array_numbers_beyond_the_count(self):
        res = self.run_check("[def: engine/firingOrder[12]] [def: engine/firingOrder[0]] [def: sensors/lambda2]\n"
                             "[def: engine/firingOrder[13]] [def: sensors/lambda3] [def: sensors/lambda[3]/input]\n")
        self.assertEqual(len(res.errors), 3, res.errors)
        for bad in ("engine/firingOrder[13]", "sensors/lambda3", "sensors/lambda[3]/input"):
            self.assertTrue(any(bad in e for e in res.errors), (bad, res.errors))

    def test_good_citations_count_per_kind(self):
        res = self.run_check(
            "[help: engine#displacement] [help: fuel#eRailType] [help: fuel#lambdaTarget/base, fuel#rail1/type]\n"
            "[def: engine/rpmLimiter/targetBase] [def: struct eInjSetup] [def: quotas] [def: engine/rpm]\n"
            "[enum: eCutMode] [enum: eRunState] [client: Xml/PRO/Project] [pdf: guide p2, p3] [pdf: guide p1-3]\n"
            "[maps: Test Four] [maps: A_Base] [preset: TEST123] [logdef: header]\n"
            "[pdf: guide p1; client: Xml/PRO/Project]\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.warnings, [])
        self.assertEqual([res.counts[k] for k in ("help", "def", "enum", "client", "pdf", "maps", "preset")],
                         [4, 4, 2, 2, 4, 2, 1])

    def test_each_error_kind(self):
        cases = {
            "[help: nofile#x]": "no help file",
            "[help: engine#nothere]": "no help item",
            "[def: engine/nothere]": "not in project0",
            "[def: struct eNothing]": "not in project0",
            "[enum: eNothing]": "no paramlist",
            "[client: Xml/PRO/missing.xml]": "no file or folder",
            "[pdf: other p1]": "unknown PDF key",
            "[pdf: guide p4]": "page out of range",
            "[pdf: guide p0]": "page out of range",
            "[pdf: guide pages]": "cannot read page",
            "[maps: No Such Map]": "no base map",
            "[preset: 999]": "no injector preset",
        }
        for marker, message in cases.items():
            with self.subTest(marker=marker):
                res = self.run_check(marker + "\n")
                self.assertEqual(len(res.errors), 1, res.errors)
                self.assertIn(message, res.errors[0])

    def test_lenient_forms_are_counted(self):
        res = self.run_check("[def: engine/*] [def: engine/rpmLimiter/*] [maps: Test] [def: <id> per row]\n"
                             "[def: resources/injectors/testingEnabled] [def: engine/firingOrder[2]]\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.forms["def: trailing /*"], 2)
        self.assertEqual(res.forms["maps: name starts a base map name"], 1)
        self.assertEqual(res.skipped["placeholders"], 1)

    def test_data_master_paths_use_their_own_folder(self):
        res = self.run_check("[client: Xml/defaultMath.dmmath]\n", "shared-data-master.md")
        self.assertEqual(res.errors, [])
        res = self.run_check("[client: Xml/defaultMath.dmmath]\n")
        self.assertEqual(len(res.errors), 1)

    def test_pdf_pages_unchecked_without_text(self):
        res = self.run_check("[pdf: zipped p99]\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.skipped["pdf pages (no text file for key)"], 1)

    def test_warnings(self):
        res = self.run_check("See [topic](topic.md) and [gone](gone.md#x) and `engine/rpmLimiter/targetBase` and "
                             "`engine/rpmLimiter/missing` and `ms/rev`.\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(len(res.warnings), 2, res.warnings)
        self.assertIn("gone.md", res.warnings[0])
        self.assertIn("engine/rpmLimiter/missing", res.warnings[1])

    def test_main_reports_a_folder_that_is_not_a_client(self):
        self.assertEqual(tool.main(["--client", self.temp.name]), 1)


if __name__ == "__main__":
    unittest.main()
