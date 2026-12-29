"""The link-g4x-g5 citation checker, on synthetic sources and a synthetic skill."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_link_sources as tool

SOURCES_MD = (
    "## Sources\n\n| Key | Source |\n| --- | --- |\n"
    "| `wire-in` | Manual | [PDF](https://example.com/a.pdf) |\n"
    "| `forum-csv` | A forum post |\n"
)


class CheckLinkSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = Path(temp.name)
        files = {
            "help/fuelsetup.htm": "x",
            "help/injector_setup.htm": "x",
            "help/pins.png": "x",
            "pclink/DefaultParameterConfig.rtcr": "x",
            "pclink/Sample Maps/Xtreme default map.pclx": "x",
            "pdf/wire-in.txt": "one\ftwo\fthree\f",
            "skill/references/sources.md": SOURCES_MD + "[help: no_such_page] shows the format\n",
        }
        for name, text in files.items():
            (base / name).parent.mkdir(parents=True, exist_ok=True)
            (base / name).write_text(text, encoding="utf-8")
        cls.base, cls.skill = base, base / "skill"

    def sources(self, **passed: bool) -> tool.Sources:
        folder = lambda name: self.base / name if passed.get(name, True) else None  # noqa: E731
        return tool.Sources(folder("help"), folder("pclink"), folder("pdf"), tool.source_keys(self.skill))

    def errors(self, text: str, **passed: bool) -> list[str]:
        path = self.skill / "references" / "topic.md"
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return tool.check(self.skill, self.sources(**passed))[0]

    def test_good_markers(self):
        self.assertEqual(self.errors(
            "[help: fuelsetup] [help: fuelsetup, injector_setup.htm] [img: pins.png]\n"
            "[pclink: DefaultParameterConfig.rtcr] [pclink: Sample Maps/Xtreme default map.pclx]\n"
            "[pdf: wire-in p1, p3] [pdf: wire-in p2-3] [help: fuelsetup; pdf: wire-in p2] [web: forum-csv]\n"
            "[assumed: not stated] [link](other.md) [help: <page>]\n"), [])

    def test_each_error(self):
        cases = {
            "[help: nosuch]": "no help page 'nosuch'",
            "[help: fuelsetup, nosuch2]": "no help page 'nosuch2'",
            "[img: other.png]": "no help image",
            "[pclink: ECU.xml]": "no PCLink file",
            "[pdf: nokey p1]": "unknown PDF key",
            "[pdf: wire-in p4]": "page out of range",
            "[pdf: wire-in p1, p9]": "page out of range",
            "[pdf: p2]": "without a PDF key",
            "[web: nokey]": "unknown web key",
            "[pdf: forum-csv p1]": "no text file for PDF key",
            "[help: nosuch, <page>]": "no help page 'nosuch'",
        }
        for text, expected in cases.items():
            with self.subTest(text):
                errors = self.errors(text + "\n")
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(expected, errors[0])
                self.assertTrue(errors[0].startswith("references/topic.md:1: "))

    def test_line_number_and_wrapped_marker(self):
        errors = self.errors("line one\n\ntext [help: fuelsetup,\n  nosuch] more\n")
        self.assertEqual(errors, ["references/topic.md:3: no help page 'nosuch'"])

    def test_sources_not_passed_are_skipped(self):
        text = "[help: nosuch] [img: other.png] [pclink: ECU.xml] [pdf: wire-in p99]\n"
        self.assertEqual(self.errors(text, help=False, pclink=False, pdf=False), [])
        # Keys are in the skill itself, so they are always checked.
        self.assertEqual(len(self.errors("[pdf: nokey p1] [web: nokey]\n", help=False, pclink=False, pdf=False)), 2)

    def test_sources_md_is_not_checked_and_counts(self):
        path = self.skill / "references" / "topic.md"
        path.write_text("[help: fuelsetup, injector_setup] [pdf: wire-in p1, p2]\n", encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        errors, count = tool.check(self.skill, self.sources())
        self.assertEqual((errors, count), ([], 4))

    def test_main_reports_bad_folder(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = tool.main(["--help-dir", str(self.base / "missing")], skill=self.skill)
        self.assertEqual(code, 1)
        self.assertIn("not a folder", output.getvalue())

    def test_main_says_what_was_not_checked(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = tool.main(["--help-dir", str(self.base / "help")], skill=self.skill)
        self.assertEqual(code, 0)
        self.assertIn("(not checked: PCLink files, PDF pages)", output.getvalue())


if __name__ == "__main__":
    unittest.main()
