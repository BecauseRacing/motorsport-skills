#!/usr/bin/env python3
"""Check the citations of the maxxecu skill against a local copy of its sources.

Not part of CI, because the sources belong to the vendor. You need the files that
MTune installs (its program folder, or the unpacked installer) and, for page
numbers, a folder with the PDF manuals as text made by `pdftotext -layout`:

    python tools/check_maxxecu_sources.py --mtune <MTune folder> --pdf <folder>

Errors: citations of help pages, PDF keys, PDF pages or CAN IDs that do not exist,
and MTune folders that do not exist.
Warnings: names in backticks that look like settings or channels but occur nowhere in the MTune files.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/maxxecu"
CITATION = re.compile(r"\[(help|pdf|dbc|maps|mtune):\s*([^\]]+)\]")
PDF_KEY = re.compile(r"^\| `([a-z0-9-]+)` \|.*\((\S+\.pdf)\) \|", re.MULTILINE)
NAME = re.compile(r'<(?:ECUSettingsItem|DynamicTable|MiniScript|ECUSetting|HelpDef|ECURealtimeDataItem) name="([^"]+)"')
# Two or more words starting with a capital, as in `Revlimit RPM`.
LIKE_NAME = re.compile(r"`([A-Z][A-Za-z0-9]*(?: [A-Za-z0-9{}]+)+)`")
PROTOCOL_IDS = range(0x520, 0x543)


def generic(name: str) -> str:
    """Numbers and {n} compare equal: `GPO {n} Function` matches 'GPO 4 Function'."""
    name = re.sub(r"\{\w+\}|\d+|\b[Nn]\b", "#", name.strip().strip("`").rstrip("*").strip())
    return re.sub(r" data$", "", name).lower()


def tune_names(mtune: Path) -> set[str]:
    names: set[str] = set()
    for path in [*(mtune / "BaseMaps").rglob("*"), *mtune.glob("*Definitions.xml"), mtune / "helpDef.eng.xml"]:
        names.add(generic(path.stem))
        if path.is_file():
            names.update(generic(n) for n in NAME.findall(path.read_text("latin-1")))
    return names


def pdf_pages(folder: Path | None) -> dict[str, int]:
    """Pages per PDF, by the letters and digits of the file name."""
    if folder is None:
        return {}
    return {re.sub(r"[^a-z0-9]", "", p.stem.lower()): p.read_text("utf-8", "replace").count("\f")
            for p in folder.glob("*.txt")}


def check(mtune: Path, pdf: Path | None) -> tuple[list[str], int]:
    help_folder = mtune / "webhelp"
    if not help_folder.is_dir() or not (mtune / "BaseMaps").is_dir():
        raise ConfigError(f"{mtune}: needs the folders webhelp and BaseMaps")
    names, pages = tune_names(mtune), pdf_pages(pdf)
    keys = dict(PDF_KEY.findall((SKILL / "references/sources.md").read_text(encoding="utf-8")))
    errors, count = [], 0

    def pdf_error(key: str, rest: str) -> str | None:
        if key not in keys:
            return f"unknown PDF key '{key}'"
        total = next((n for stem, n in pages.items() if key_matches(key, stem)), 0)
        numbers = [int(n) for n in re.findall(r"\d+", rest)]
        if total and any(n < 1 or n > total for n in numbers):
            return f"page out of range in '{key} {rest.strip()}' ({total} pages)"
        return None

    for path in sorted([*SKILL.rglob("*.md"), *SKILL.rglob("*.py"), *SKILL.rglob("*.json")]):
        if path.name == "sources.md":
            continue  # shows the marker format
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(SKILL)
        for match in CITATION.finditer(text):
            kind, value = match[1], re.sub(r"\s*\n\s*(?:#\s*)?", " ", match[2])
            line = text.count("\n", 0, match.start()) + 1
            key = ""
            for part in re.split(r"[,;]", value):
                # One marker may change its kind: [help: page; maps: Setting].
                if prefix := re.match(r"\s*(help|pdf|dbc|maps|mtune|log):\s*", part):
                    kind, part = prefix[1], part[prefix.end():]
                part = part.strip().strip("`")
                if part in ("", "log") or (mtune / part).is_file():
                    count += bool(part)
                    continue
                count += 1
                error = None
                if kind == "help":
                    page = part.split("#")[0].removesuffix(".html").strip()
                    if page != "page" and not (help_folder / f"{page}.html").exists():
                        error = f"no help page '{page}'"
                elif kind == "mtune" and not (mtune / part).exists():
                    error = f"no MTune file or folder '{part}'"
                elif kind == "dbc" and (ids := re.findall(r"0x([0-9A-Fa-f]+)", part)):
                    if any(int(i, 16) not in PROTOCOL_IDS for i in ids):
                        error = f"'{part}' is not in the default protocol"
                elif kind == "pdf":
                    if not re.match(r"p?\d", part):  # 'race p3, p7' continues the same document
                        key = part.split()[0]
                        part = part[len(key):]
                    error = pdf_error(key, part)
                if error:
                    errors.append(f"{where}:{line}: {error}")
        if path.suffix == ".md":
            for number, line in enumerate(text.splitlines(), 1):
                for name in LIKE_NAME.findall(line):
                    if generic(name) not in names:
                        print(f"warning: {where}:{number}: `{name}` is not in the MTune files", file=sys.stderr)
    return errors, count


def key_matches(key: str, stem: str) -> bool:
    words = {"race-gen2": "gen2race", "sport-gen2": "gen2sport", "track-gen2": "gen2track",
             "v1": "v1handbook", "pwm-can": "pwmcan", "quickstart": "quickstart"}
    return stem.startswith(words.get(key, f"wiring{key}"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mtune", type=Path, required=True, help="MTune program folder")
    parser.add_argument("--pdf", type=Path, help="PDF manuals converted with pdftotext -layout")
    args = parser.parse_args(argv)
    try:
        errors, count = check(args.mtune, args.pdf)
    except (ConfigError, OSError) as error:
        return report([str(error)], "")
    return report(errors, f"maxxecu skill: {count} citations resolve")


if __name__ == "__main__":
    raise SystemExit(main())
