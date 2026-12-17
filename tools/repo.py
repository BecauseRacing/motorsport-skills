"""Helpers shared by the repository tools."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ConfigError(Exception):
    """A config file is missing something or contradicts the repository."""


def skill_files(root: Path) -> list[Path]:
    """Every SKILL.md under plugins/, including misplaced ones."""
    return sorted((root / "plugins").rglob("SKILL.md"))


def skill_dirs(root: Path) -> list[Path]:
    """Skill folders in the expected place: plugins/<plugin>/skills/<skill>/."""
    return sorted(p.parent for p in (root / "plugins").glob("*/skills/*/SKILL.md"))


def report(errors: list[str], ok: str) -> int:
    """Print the result of a check and return the exit code."""
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        print(f"{len(errors)} error(s)", file=sys.stderr)
        return 1
    print(ok)
    return 0
