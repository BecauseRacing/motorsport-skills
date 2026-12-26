"""The bmw-ms45 citation checker, on synthetic sources and a synthetic skill."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from support import REPO  # noqa: F401  (puts tools/ on the path)

import check_ms45_sources as tool

RR_REPO = "pazi88/Siemens_ms45_RR-definitions"


def build_sources(base: Path) -> Path:
    git = "git/pazi88__Siemens_ms45_RR-definitions/"
    files = {
        "wiki/Siemens_MS45.wiki": "= Engine Load =\n",
        "wikifiles/MS45.X_Pinout_v1.0.pdf": "x",
        git + "README.md": "x",
        git + ".git/config": "x",
        git + "Other files/Vendor/notes.a2l": "x",
        git + "Other files/XDF definitions/a.xdf": "x",
        git + "Other files/MS45 Prototypes/readme.txt": "x",
        "git/aybGhzz__BMW_ECUs/MS45_data/a.txt": "x",
        "git/aybGhzz__BMW_ECUs/ME9/a.txt": "x",
        "git/ms4x-net__ms43/README.md": "x",
        tool.RR: '<roms><rom base="b"><romid><xmlid>4560BO00</xmlid></romid><table name="Fuel"/></rom></roms>',
    }
    for path, name in zip(tool.XDF.values(), ("ip_zero", "ip_one")):
        files[path] = f"<XDFFORMAT><XDFTABLE><title>{name}</title></XDFTABLE></XDFFORMAT>"
    for path in tool.ADX:
        files[path] = '<ADXFORMAT><ADXVALUE id="PVS" title="Pedal"/></ADXFORMAT>'
    for name, text in files.items():
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        (base / name).write_text(text, encoding="utf-8")
    for ident in ("4560BO00S0LA2B", "45200D30S10000"):
        (base / git / f"{ident}.bin").write_bytes(b"\xff" * 0x10 + b"004" + ident.encode() + b"\xff" * (0x1D000 - 0x21))
    return base


class CheckMs45SourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.sources = build_sources(Path(temp.name) / "src")
        cls.skill = Path(temp.name) / "skill"
        (cls.skill / "references").mkdir(parents=True)

    def errors(self, text: str, name: str = "topic.md") -> list[str]:
        path = self.skill / "references" / name
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return tool.check(self.sources, self.skill).errors

    def test_good_markers(self):
        self.assertEqual(self.errors(
            "[wiki: Siemens MS45#Engine Load] [xdf450: ip_zero; xdf451: ip_*] [rr: 4560BO00/Fuel] [adx: PVS]\n"
            f"[bin: 4560BO00*] [pdf: MS45.X_Pinout_v1.0] [repo: {RR_REPO}/README.md] [repo: {RR_REPO}/Other files/XDF definitions/*]\n"
            "[repo: aybGhzz/BMW_ECUs/MS45_data/a.txt] [assumed: a guess / a log would confirm it [bin: 4560BO00S0LA2B]] [web](x.md)\n"), [])

    def test_each_error(self):
        cases = {
            "[xdf451; ip_one]": "cannot read marker",
            "[xdf451, ip_one]": "cannot read marker",
            "[log: x]": "cannot read marker",
            "[xdf450: ip_one]": "no item",
            "[assumed: see bin: 4560BO00S0ZZZZ]": "its own brackets",
            "[assumed: see [bin: 4560BO00S0ZZZZ]]": "no firmware image",
            "[bin: 45200D30S10000]": "no firmware image",
            "[pdf: nosuchdir/MS45.X_Pinout_v1.0]": "in wikifiles/",
            f"[repo: {RR_REPO}]": "not owner/repo/path",
            f"[repo: {RR_REPO}/.git/config]": "not owner/repo/path",
            f"[repo: {RR_REPO}/Other files/Vendor]": "vendor file",
            f"[repo: {RR_REPO}/Other files/MS45 Prototypes]": "prototype",
            "[repo: aybGhzz/BMW_ECUs/ME9/a.txt]": "not in a repository about MS45",
            "[repo: ms4x-net/ms43/README.md]": "not in a repository about MS45",
        }
        for marker, message in cases.items():
            with self.subTest(marker=marker):
                errors = self.errors("first line\n" + marker + "\n")
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])
                self.assertTrue(errors[0].startswith("references/topic.md:2:"), errors[0])

    def test_sources_page_is_checked_but_for_its_format_table(self):
        errors = self.errors("# x\n\n## Citation markers\n\n| `[adx: SHOWN]` | example |\n\nText [adx: BAD1]\n\n"
                             "## Wiki\n\n| a | [adx: BAD2] |\n", "sources.md")
        self.assertEqual([e.split(":")[1] for e in errors], ["7", "11"], errors)


if __name__ == "__main__":
    unittest.main()
