#!/usr/bin/env python3
"""Fail if `npx skills add . --list` does not find every SKILL.md under plugins/.

The skills CLI drops duplicates and unreadable skills without an error, so the
count is compared here. Needs Node.js and network access.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

from repo import ROOT, report, skill_files

SKILLS_CLI = "skills@1.11.0"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
FOUND = re.compile(r"Found (\d+) skills?\b")


def parse_count(output: str) -> int | None:
    match = FOUND.search(ANSI.sub("", output))
    return int(match[1]) if match else None


def run_cli(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["npx", "--yes", SKILLS_CLI, "add", ".", "--list"],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
    )


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    result = run_cli(root)
    expected, found = len(skill_files(root)), parse_count(result.stdout)
    errors = []
    if result.returncode != 0 or found is None:
        errors.append(f"could not read the skill count (exit {result.returncode})")
    elif found != expected:
        errors.append(f"found {found} skills, but plugins/ has {expected} SKILL.md files")
    if errors:
        print(ANSI.sub("", result.stdout + result.stderr))
    return report(errors, f"{SKILLS_CLI}: found all {expected} skills")


if __name__ == "__main__":
    raise SystemExit(main())
