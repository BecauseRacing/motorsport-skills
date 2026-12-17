#!/usr/bin/env python3
"""Validate every skill under plugins/.

Follows https://agentskills.io/specification plus the rules in CONTRIBUTING.md.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import unquote

import yaml

from repo import ROOT, report, skill_dirs, skill_files

MAX_LINES = 500  # SKILL.md must stay under this
MAX_REFERENCE_LINES = 450  # each references/*.md must stay under this
MAX_REFERENCE_BYTES = 36_000
CONTENTS_FROM = 100  # references this long need a contents list near the top
CONTENTS_WITHIN = 10  # lines from the top where the contents list must start
REQUIRED = ("name", "description", "license")
ALLOWED = {*REQUIRED, "compatibility", "metadata"}
MAX_LENGTH = {"name": 64, "description": 1024, "compatibility": 500}
STATUSES = {"draft", "stable"}

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
FRONTMATTER = re.compile(r"---\n(.*?\n)---(?:\n|$)", re.DOTALL)
TODO = re.compile(r"\bTODO\b")
CODE_BLOCK = re.compile(r"^(`{3,}|~{3,}).*?^\1", re.DOTALL | re.MULTILINE)
CODE_SPAN = re.compile(r"`[^`\n]+`")
INLINE_LINK = re.compile(r"\]\(\s*(?:<([^>]+)>|([^)\s]+))[^)]*\)")
REFERENCE_LINK = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)", re.MULTILINE)
BUNDLED_PATH = re.compile(r"`((?:references|scripts|assets)/[\w./-]+)`")
PARENT_PATH = re.compile(r"(?<![\w./-])(?:\.\.?/)*\.\./[\w./-]*")
SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:", re.IGNORECASE)
CONTENTS = re.compile(r"^Contents\b", re.MULTILINE)
SECTION = re.compile(r"^## (.+)$", re.MULTILINE)


def frontmatter_errors(data: dict, folder: str) -> list[str]:
    errors = [f"frontmatter: missing '{key}'" for key in REQUIRED if key not in data]
    errors += [f"frontmatter: '{key}' is not allowed" for key in data if key not in ALLOWED]
    for key in sorted((ALLOWED - {"metadata"}) & data.keys()):
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            errors.append(f"frontmatter: '{key}' must be a non-empty string")
        elif len(value) > MAX_LENGTH.get(key, len(value)):
            errors.append(f"frontmatter: '{key}' is longer than {MAX_LENGTH[key]} characters")

    name = data.get("name")
    if isinstance(name, str):
        if not NAME.fullmatch(name):
            errors.append(f"name '{name}' must be lowercase letters, digits and single hyphens")
        if name != folder:
            errors.append(f"name '{name}' does not match folder '{folder}'")

    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict) or not all(
        isinstance(item, str) for pair in metadata.items() for item in pair
    ):
        errors.append("frontmatter: 'metadata' must map strings to strings (quote the values)")
        return errors
    if metadata.get("status", "stable") not in STATUSES:
        errors.append(f"metadata.status must be one of: {', '.join(sorted(STATUSES))}")
    if "internal" in metadata:
        errors.append("metadata.internal hides the skill from installers; remove it")
    return errors


def link_errors(path: Path, text: str, skill: Path) -> list[str]:
    """Check that local paths in one file exist and stay inside the skill."""
    errors = []
    root = skill.resolve()

    def check(target: str, base: Path) -> None:
        resolved = (base / target).resolve()
        if target.startswith(("/", "~")) or not resolved.is_relative_to(root):
            errors.append(f"'{target}' points outside the skill folder")
        elif not resolved.exists():
            errors.append(f"broken link '{target}'")

    # Parent paths are checked in every text file, scripts and code included.
    # Only escaping the skill matters here; a script may build the rest.
    for match in PARENT_PATH.finditer(text):
        if not (path.parent / match[0]).resolve().is_relative_to(root):
            errors.append(f"'{match[0]}' points outside the skill folder")

    if path.suffix.lower() == ".md":
        prose = CODE_BLOCK.sub("", text)
        for match in BUNDLED_PATH.finditer(prose):
            check(match[1], skill)  # the spec writes these from the skill root
        prose = CODE_SPAN.sub("", prose)
        targets = [a or b for a, b in INLINE_LINK.findall(prose)]
        targets += REFERENCE_LINK.findall(prose)
        for target in targets:
            if target.lower().startswith("file:"):
                errors.append(f"'{target}' points outside the skill folder")
            elif not SCHEME.match(target) and not target.startswith(("#", "//")):
                check(unquote(target.split("#")[0].split("?")[0]), path.parent)
    return list(dict.fromkeys(errors))


def reference_errors(text: str) -> list[str]:
    """Keep a reference cheap to load: bounded size and a contents list to jump from."""
    errors = []
    lines = text.splitlines()
    if len(lines) >= MAX_REFERENCE_LINES:
        errors.append(f"{len(lines)} lines, must be under {MAX_REFERENCE_LINES}; split the file")
    if (size := len(text.encode("utf-8"))) >= MAX_REFERENCE_BYTES:
        errors.append(f"{size} bytes, must be under {MAX_REFERENCE_BYTES}; split the file")
    if len(lines) < CONTENTS_FROM:
        return errors
    if not CONTENTS.search("\n".join(lines[:CONTENTS_WITHIN])):
        errors.append(f"no 'Contents' list in the first {CONTENTS_WITHIN} lines")
        return errors
    listed = set(re.findall(r"^- (.+)$", text, re.MULTILINE))
    errors += [
        f"section '{heading}' is missing from the contents list"
        for heading in SECTION.findall(CODE_BLOCK.sub("", text))
        if heading not in listed
    ]
    return errors


def skill_errors(skill: Path) -> tuple[str | None, list[str]]:
    """Return the declared name of a skill and its errors, prefixed by file."""
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    errors: list[str] = []
    data: dict = {}
    match = FRONTMATTER.match(text)
    if not match:
        errors.append("SKILL.md: no YAML frontmatter between '---' lines at the top")
    else:
        try:
            loaded = yaml.safe_load(match[1])
        except yaml.YAMLError as error:
            errors.append(f"SKILL.md: frontmatter is not valid YAML: {' '.join(str(error).split())}")
        else:
            if isinstance(loaded, dict):
                data = loaded
                errors += [f"SKILL.md: {e}" for e in frontmatter_errors(data, skill.name)]
            else:
                errors.append("SKILL.md: frontmatter must be a mapping")

    if (lines := len(text.splitlines())) >= MAX_LINES:
        errors.append(f"SKILL.md: {lines} lines, must be under {MAX_LINES}")

    metadata = data.get("metadata")
    draft = isinstance(metadata, dict) and metadata.get("status") == "draft"
    for path in sorted(skill.rglob("*")):
        rel = path.relative_to(skill)
        if not path.resolve().is_relative_to(skill.resolve()):
            errors.append(f"{rel}: symlink points outside the skill folder")
            continue
        if path.is_dir():
            if rel.parts[0] == "references" and len(rel.parts) > 1:
                errors.append(f"{rel}: references/ must be one level deep")
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary asset
        errors += [f"{rel}: {e}" for e in link_errors(path, content, skill)]
        if rel.parts[0] == "references" and path.suffix.lower() == ".md":
            errors += [f"{rel}: {e}" for e in reference_errors(content)]
        if not draft:
            errors += [
                f"{rel}:{number}: TODO in a skill that is not marked draft"
                for number, line in enumerate(content.splitlines(), 1)
                if TODO.search(line)
            ]
    name = data.get("name")
    return (name if isinstance(name, str) else None), errors


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    skills = skill_dirs(root)
    if not skills:
        errors.append("no skills found under plugins/")
    for path in skill_files(root):
        if path.parent not in skills:
            errors.append(
                f"{path.relative_to(root)}: must be at plugins/<plugin>/skills/<skill>/SKILL.md"
            )
    for folder in sorted((root / "plugins").glob("*/skills/*/")):
        if folder.is_dir() and folder not in skills:
            errors.append(f"{folder.relative_to(root)}: no SKILL.md")

    seen: dict[str, Path] = {}
    for skill in skills:
        rel = skill.relative_to(root)
        name, found = skill_errors(skill)
        errors += [f"{rel}/{error}" for error in found]
        if name in seen:
            errors.append(f"{rel}/SKILL.md: name '{name}' is already used by {seen[name]}")
        elif name:
            seen[name] = rel
    return errors


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    return report(validate(root), f"skills: {len(skill_dirs(root))} valid")


if __name__ == "__main__":
    raise SystemExit(main())
