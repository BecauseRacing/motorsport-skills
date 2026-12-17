#!/usr/bin/env python3
"""Copy shared scripts into the skills that declare them in shared/scripts.toml.

With --check, change nothing and fail if any copy is missing, different or no
longer declared.
"""

from __future__ import annotations

import argparse
import os
import shutil
import tomllib
from pathlib import Path

from repo import ROOT, ConfigError, report, skill_dirs


def load_plan(root: Path) -> tuple[dict[Path, Path], list[Path]]:
    """Return {copy: source} and the copies that are no longer declared."""
    shared = root / "shared" / "scripts"
    config = tomllib.loads((root / "shared" / "scripts.toml").read_text(encoding="utf-8"))
    declared = config.get("skills", {})
    skills = {path.name: path for path in skill_dirs(root)}
    sources = {p.name: p for p in shared.iterdir() if p.is_file() and p.name != ".gitkeep"}

    copies: dict[Path, Path] = {}
    for skill, scripts in declared.items():
        if skill not in skills:
            raise ConfigError(f"shared/scripts.toml: no skill named '{skill}'")
        if not isinstance(scripts, list):
            raise ConfigError(f"shared/scripts.toml: '{skill}' must be a list of file names")
        for script in scripts:
            if script not in sources:
                raise ConfigError(f"shared/scripts.toml: '{script}' is not in shared/scripts/")
            copies[skills[skill] / "scripts" / script] = sources[script]

    stale = [
        path
        for skill in skills.values()
        for path in sorted((skill / "scripts").glob("*"))
        if path.name in sources and path not in copies
    ]
    return copies, stale


def same(copy: Path, source: Path) -> bool:
    return (
        copy.is_file()
        and copy.read_bytes() == source.read_bytes()
        and os.access(copy, os.X_OK) == os.access(source, os.X_OK)
    )


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if any copy is out of date")
    args = parser.parse_args(argv)

    try:
        copies, stale = load_plan(root)
    except (ConfigError, OSError, tomllib.TOMLDecodeError) as error:
        return report([str(error)], "")

    outdated = [copy for copy, source in copies.items() if not same(copy, source)]
    if args.check:
        errors = [f"{p.relative_to(root)}: missing or differs from shared/scripts/" for p in outdated]
        errors += [f"{p.relative_to(root)}: not declared in shared/scripts.toml" for p in stale]
        if errors:
            errors.append("run: python tools/sync_shared.py")
        return report(errors, f"shared scripts: {len(copies)} copies up to date")

    for copy in outdated:
        copy.parent.mkdir(exist_ok=True)
        shutil.copy(copies[copy], copy)
        print(f"copied {copy.relative_to(root)}")
    for path in stale:
        path.unlink()
        print(f"removed {path.relative_to(root)}")
    return report([], f"shared scripts: {len(copies)} copies up to date")


if __name__ == "__main__":
    raise SystemExit(main())
