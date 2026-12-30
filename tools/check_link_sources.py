#!/usr/bin/env python3
"""Check the citations of the link-g4x-g5 skill against a local copy of its sources.

Not part of CI, because the sources belong to the vendor. You need the help that PCLink
installs, unpacked from `Help_File_ENG.chm` (for example with `7z x`), and the PCLink
program folder. For page numbers, add a folder with the PDF manuals as text made by
`pdftotext -layout`, each named `<key>.txt` after its key in `references/sources.md`:

    python tools/check_link_sources.py --help-dir <unpacked help> --pclink <PCLink folder> --pdf <folder>

Errors: citations of help pages, help images, PCLink files, PDF keys, PDF pages or web keys
that do not exist. Citations of a source you do not pass are skipped, not failed.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from citations import PLACEHOLDER
from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/link-g4x-g5"
KINDS = "help|img|pclink|pdf|web"
CITATION = re.compile(rf"\[({KINDS}):\s*([^\]]+)\]")
PREFIX = re.compile(rf"\s*({KINDS}):\s*")
KEY_ROW = re.compile(r"^\| `([a-z0-9][a-z0-9.-]*)` \|", re.MULTILINE)
PAGE_ITEM = re.compile(r"p?\d+(?:\s*(?:-|to)\s*p?\d+)?")


class Sources:
    """The local sources. A source that was not passed is None, and its citations are skipped."""

    def __init__(self, help_dir: Path | None, pclink: Path | None, pdf: Path | None, keys: set[str]):
        self.pages: set[str] | None = None
        self.images: set[str] | None = None
        if help_dir is not None:
            if not help_dir.is_dir():
                raise ConfigError(f"{help_dir}: not a folder")
            files = [p for p in help_dir.iterdir() if p.is_file()]
            self.pages = {p.stem.lower() for p in files if p.suffix.lower() in (".htm", ".txt")}
            self.images = {p.name.lower() for p in files if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif")}
            if not self.pages:
                raise ConfigError(f"{help_dir}: no help pages (.htm or .txt)")
        if pclink is not None and not pclink.is_dir():
            raise ConfigError(f"{pclink}: not a folder")
        self.pclink = pclink
        self.pdf_pages: dict[str, int] | None = None
        if pdf is not None:
            if not pdf.is_dir():
                raise ConfigError(f"{pdf}: not a folder")
            if not any(pdf.glob("*.txt")):
                raise ConfigError(f"{pdf}: no .txt files")
            self.pdf_pages = {p.stem: p.read_bytes().count(b"\f") for p in pdf.glob("*.txt")}
        self.keys = keys

    def error(self, kind: str, item: str, state: dict) -> str | None:
        """Why one cited item does not resolve, or None. `state` carries the PDF key between items."""
        if kind == "help":
            page = item.split("#")[0].strip().lower().removesuffix(".htm")
            if self.pages is not None and page not in self.pages:
                return f"no help page '{page}'"
        elif kind == "img":
            if self.images is not None and item.lower() not in self.images:
                return f"no help image '{item}'"
        elif kind == "pclink":
            if self.pclink is not None and not (self.pclink / item).exists():
                return f"no PCLink file or folder '{item}'"
        elif kind == "web":
            if item not in self.keys:
                return f"unknown web key '{item}'"
        elif kind == "pdf":
            if not PAGE_ITEM.fullmatch(item):  # 'ecu p3, p7' continues the same document
                key, _, item = item.partition(" ")
                state["pdf"] = key
                if key not in self.keys:
                    return f"unknown PDF key '{key}'"
            key = state.get("pdf", "")
            if not key:
                return f"page '{item}' without a PDF key"
            if item.strip() and not PAGE_ITEM.fullmatch(item.strip()):
                return f"cannot read the pages in '{key} {item.strip()}'"
            numbers = [int(n) for n in re.findall(r"\d+", item)]
            if self.pdf_pages is None or not numbers:
                return None
            if key not in self.pdf_pages:
                return f"no text file for PDF key '{key}'"
            total = self.pdf_pages[key]
            if any(n < 1 or n > total for n in numbers):
                return f"page out of range in '{key} {item.strip()}' ({total} pages)"
        return None


def source_keys(skill: Path) -> set[str]:
    sources = skill / "references/sources.md"
    return set(KEY_ROW.findall(sources.read_text(encoding="utf-8"))) if sources.exists() else set()


def check(skill: Path, sources: Sources) -> tuple[list[str], int]:
    errors, count = [], 0
    for path in sorted([*skill.rglob("*.md"), *skill.rglob("*.py")]):
        if path.name == "sources.md":
            continue  # shows the marker format
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(skill)
        for match in CITATION.finditer(text):
            kind, value = match[1], re.sub(r"\s*\n\s*(?:#\s*)?", " ", match[2])
            line = text.count("\n", 0, match.start()) + 1
            state: dict = {}
            for part in re.split(r"[,;]", value):
                # One marker may change its kind: [help: page; pdf: key p3].
                if prefix := PREFIX.match(part):
                    kind, part = prefix[1], part[prefix.end():]
                part = part.strip().strip("`")
                if not part or PLACEHOLDER.search(part):
                    continue
                count += 1
                if error := sources.error(kind, part, state):
                    errors.append(f"{where}:{line}: {error}")
    return errors, count


def main(argv: list[str] | None = None, skill: Path = SKILL) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--help-dir", type=Path, help="unpacked Help_File_ENG.chm (.htm pages and images)")
    parser.add_argument("--pclink", type=Path, help="PCLink program folder")
    parser.add_argument("--pdf", type=Path, help="PDF manuals as text, named <key>.txt")
    args = parser.parse_args(argv)
    try:
        sources = Sources(args.help_dir, args.pclink, args.pdf, source_keys(skill))
        errors, count = check(skill, sources)
        skipped = [name for name, source in (("help pages and images", sources.pages), ("PCLink files", sources.pclink),
                                             ("PDF pages", sources.pdf_pages)) if source is None]
    except (ConfigError, OSError) as error:
        return report([str(error)], "")
    note = f" (not checked: {', '.join(skipped)})" if skipped else ""
    return report(errors, f"link-g4x-g5 skill: {count} citations read{note}")


if __name__ == "__main__":
    raise SystemExit(main())
