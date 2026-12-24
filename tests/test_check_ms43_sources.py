"""The bmw-ms43 citation checker, on synthetic sources and a synthetic skill."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_ms43_sources as tool

WIKI = """Intro.
= Engine Load =
== [[Target|Ignition]] Load, '''Full''' ==
<!--
= Hidden =
-->
"""


def xdf(*titles: str) -> str:
    items = "".join(f"<XDFTABLE><title>{t}</title></XDFTABLE>" for t in titles)
    return f"<XDFFORMAT><XDFHEADER><deftitle>x</deftitle></XDFHEADER>{items}</XDFFORMAT>"


def adx(ident: str, title: str) -> str:
    return f'<ADXFORMAT><ADXVALUE id="{ident}" title="{title}"><desc>lv_ram_flag</desc></ADXVALUE></ADXFORMAT>'


def build_sources(base: Path) -> Path:
    files = {
        "wiki/Siemens_MS43.wiki": WIKI,
        "git/ms4x-net__ms43/README.md": "x",
        "git/ms4x-net__ms43/firmware/Siemens_MS43_TEST_A.bin": "x",
        "git/raph559__MS43_TUNER/docs/firmware/notes.md": "x",
        "git/therudywolf__MS4X/README.md": "x",
        "git/a__b/code.asm": "x",
    }
    for kind, path in tool.XDF.items():
        files[path] = xdf("ip_tib__n__maf", "c_note [No Translation]") if kind == "xdf43" else xdf("c_other")
    for paths in tool.PATCH.values():
        for path in paths:
            files[path] = xdf("[PATCH] Launch Control &amp; Rolling, Anti Lag", "[DATA] Values (2048kg/h)")
    for path in tool.ADX.values():
        files[path] = adx("RPM", "Engine Speed")
    for name, text in files.items():
        target = base / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (base / "wikifiles").mkdir(exist_ok=True)
    return base


class CheckMs43SourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = Path(temp.name)
        cls.sources = build_sources(base / "src")
        cls.skill = base / "skill"
        (cls.skill / "references").mkdir(parents=True)
        (cls.skill / "scripts").mkdir()
        (cls.skill / "references/sources.md").write_text(
            "| Key | URL |\n| --- | --- |\n| `tool-dl` | https://example.invalid/ |\n", encoding="utf-8")

    def run_check(self, text: str, name: str = "references/topic.md") -> tool.Result:
        path = self.skill / name
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return tool.check(self.sources, self.skill)

    def test_good_markers(self):
        res = self.run_check(
            "A [wiki: Siemens MS43#Ignition Load, Full] [wiki: Siemens MS43, Siemens MS43#Engine Load]\n"
            "| c | [xdf43: ip_tib__n__maf, c_note; xdf43x: c_*] |\n"
            "```\ncode\n```\n"
            "[patch43: Launch Control & Rolling, Anti Lag, Values (2048kg/h)] [patch42: Values*]\n"
            "[adx43: RPM, Engine Speed] [adx43x: RPM] [bin: MS43_TEST_*] [web: tool-dl]\n"
            "[repo: ms4x-net/ms43/README.md] [xdf43:\n  ip_tib__n__maf] [assumed: a guess]\n"
            "[web](topic.md) `ip_tib__n__maf` `lv_ram_flag` `ip_tib__*`\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.warnings, [])
        self.assertEqual(res.counts["xdf43"], 3)
        self.assertEqual(res.counts["wiki"], 3)
        self.assertEqual(res.counts["patch43"], 2)

    def test_each_error(self):
        cases = {
            "[wiki: No Page]": "no wiki page",
            "[wiki: Siemens MS43#Hidden]": "no heading",
            "[xdf43: ip_nothing]": "no item",
            "[xdf43x: ip_tib__n__maf]": "no item",
            "[patch43: No Patch]": "no title",
            "[adx42: NOPE]": "no value id",
            "[bin: MS43_NOPE]": "no firmware image",
            "[repo: ms4x-net/ms43/nothing]": "no file",
            "[repo: ms4x-net]": "not owner/repo/path",
            "[repo: raph559/MS43_TUNER/docs/firmware/notes.md]": "disassembly",
            "[repo: therudywolf/MS4X/README.md]": "disassembly",
            "[repo: a/b/code.asm]": "disassembly",
            "[repo: a/b/*]": "disassembly",
            "[repo: KingAiCodeForge/x/README.md]": "AI-written",
            "[web: nokey]": "not in references/sources.md",
            "[xdf44: ip_tib__n__maf]": "unknown marker kind",
            "[wiki Siemens MS43]": "cannot read marker",
            "[XDF43: ip_tib__n__maf]": "unknown marker kind",
            "[xdf43: ip_tib__n__maf": "not closed",
            "[xdf43: ]": "empty item",
            "[web: tool-dl]: text": "hidden by markdown",
        }
        for marker, message in cases.items():
            with self.subTest(marker=marker):
                res = self.run_check("first line\n" + marker + "\n")
                self.assertEqual(len(res.errors), 1, res.errors)
                self.assertIn(message, res.errors[0])
                self.assertTrue(res.errors[0].startswith("references/topic.md:2:"), res.errors[0])

    def test_scripts_comments_and_docstrings(self):
        res = self.run_check('"""Doc.\n\n[xdf43: ip_bad]\n"""\nx = {}\ny = x[bin]  # [bin: NOPE] `c_nope`\n',
                             "scripts/tool.py")
        self.assertEqual(len(res.errors), 2, res.errors)
        self.assertTrue(res.errors[0].startswith("scripts/tool.py:3:"), res.errors)
        self.assertTrue(res.errors[1].startswith("scripts/tool.py:6:"), res.errors)
        self.assertEqual(res.warnings, ["scripts/tool.py:6: `c_nope` is in no definition"])

    def test_warnings(self):
        res = self.run_check("`ip_missing` [xdf43: <name>]\n```\nc_fenced = 1\n```\n")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.placeholders, 1)
        self.assertEqual(len(res.warnings), 3, res.warnings)

    def test_main_reports_a_folder_without_sources(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            self.assertEqual(tool.main(["--sources", str(self.skill)]), 1)
        self.assertIn("no 'wiki' folder", output.getvalue())


if __name__ == "__main__":
    unittest.main()
