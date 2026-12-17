#!/usr/bin/env python3
"""Check the rusefi skill against local copies of the rusEFI firmware and wiki.

Not part of CI, because it needs those repositories. The firmware checkout also
needs its libfirmware and wideband submodules, or pass their paths. Run it after editing the
skill, and after moving it to a newer firmware commit:

    python tools/check_rusefi_sources.py --firmware ../rusefi --wiki ../rusefi_documentation

Errors: citations of files, lines or wiki pages that do not exist.
Warnings: names in backticks that occur nowhere in the firmware. A human decides
whether such a name is a typo, an example or an invention.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/rusefi"
CITATION = re.compile(r"\[(fw|lib|repo|wbo|wiki):\s*([^\]]+)\]")
IDENTIFIER = re.compile(r"`([A-Za-z_][A-Za-z0-9_]{3,})`")
WORD = re.compile(rb"[A-Za-z_][A-Za-z0-9_]{3,}")
SOURCE_TYPES = {".txt", ".ini", ".cpp", ".h", ".hpp", ".c", ".yaml", ".input", ".lua", ".dbc", ".md", ".java", ".inc", ".sh", ".env"}


def path_errors(value: str, root: Path) -> list[str]:
    """One marker may hold several citations: 'a.cpp:1, a.cpp:5-9, :12'."""
    errors, current = [], None
    for part in re.split(r"[,;]\s*", value.strip()):
        path, _, lines = part.strip().partition(":")
        path = path.strip("` ")
        if path.isdigit() or re.fullmatch(r"\d+-\d+", path):
            path, lines = "", path
        if path:
            current = root / path
        if current is None or not current.exists():
            errors.append(f"no such path '{part}'")
            continue
        if lines and current.is_file():
            total = len(current.read_bytes().splitlines())
            numbers = [int(n) for n in re.findall(r"\d+", lines)]
            if any(n < 1 or n > total for n in numbers):
                errors.append(f"line out of range in '{part}' ({total} lines)")
    return errors


def firmware_words(root: Path) -> set[str]:
    words: set[bytes] = set()
    for folder in ("firmware", "java_console", "simulator", "java_tools"):
        for path in (root / folder).rglob("*"):
            if path.suffix in SOURCE_TYPES and not any(part.startswith("ChibiOS") for part in path.parts) and path.is_file():
                words.update(WORD.findall(path.read_bytes()))
    return {word.decode() for word in words}


def check(
    firmware: Path, wiki: Path, libfirmware: Path, wideband: Path
) -> tuple[list[str], int]:
    """Return the errors and the number of citations; print warnings."""
    for path in (firmware / "firmware", wiki, libfirmware / "util", wideband / "for_rusefi"):
        if not path.is_dir():
            raise ConfigError(f"{path} not found (check out the submodules, or pass --libfirmware and --wideband)")
    bases = {
        "fw": firmware / "firmware",
        "lib": libfirmware,
        "repo": firmware,
        "wbo": wideband,
    }
    words = firmware_words(firmware)
    errors, count = [], 0
    for path in sorted([*SKILL.rglob("*.md"), *SKILL.rglob("*.py")]):
        if path.name == "sources.md":
            continue  # shows the marker format with invented paths
        text = path.read_text(encoding="utf-8")
        # Match the whole file, not line by line: a marker may wrap onto the next line.
        for match in CITATION.finditer(text):
            kind = match.group(1)
            value = re.sub(r"\s*\n\s*(?:#\s*)?", " ", match.group(2))  # join wrapped lines, drop comment marks
            if value == "path:line":
                continue  # explains the format
            count += 1
            where = f"{path.relative_to(SKILL)}:{text.count(chr(10), 0, match.start()) + 1}"
            if kind in bases:
                errors += [f"{where}: {e}" for e in path_errors(value, bases[kind])]
            else:
                errors += [
                    f"{where}: no such wiki page '{page}'"
                    for page in re.split(r"[,;]\s*", value.strip())
                    if not (wiki / f"{page.split('#')[0].strip()}.md").exists()
                ]
        if path.suffix == ".md":
            for number, line in enumerate(text.splitlines(), 1):
                where = f"{path.relative_to(SKILL)}:{number}"
                for name in IDENTIFIER.findall(line):
                    if name not in words:
                        print(f"warning: {where}: `{name}` does not occur in the firmware", file=sys.stderr)
    return errors, count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--firmware", type=Path, required=True, help="rusefi/rusefi checkout")
    parser.add_argument("--wiki", type=Path, required=True, help="rusefi_documentation checkout")
    parser.add_argument("--libfirmware", type=Path, help="default: the submodule in --firmware")
    parser.add_argument("--wideband", type=Path, help="default: the submodule in --firmware")
    args = parser.parse_args(argv)
    submodules = args.firmware / "firmware"
    try:
        errors, count = check(
            args.firmware,
            args.wiki,
            args.libfirmware or submodules / "libfirmware",
            args.wideband or submodules / "controllers/can/wideband_firmware",
        )
    except (ConfigError, OSError) as error:
        return report([str(error)], "")
    return report(errors, f"rusefi skill: {count} citations resolve")


if __name__ == "__main__":
    raise SystemExit(main())
