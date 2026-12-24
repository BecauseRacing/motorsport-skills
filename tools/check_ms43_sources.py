#!/usr/bin/env python3
"""Check the citations of the bmw-ms43 skill against a local copy of its sources.

Not part of CI, because the sources are not ours to publish. You need one folder that holds
`wiki/` (ms4x.net article text, one `<Page_Title>.wiki` per page), `git/` (clones named
`<owner>__<repo>`) and `wikifiles/` (patchlists and log definitions from the wiki):

    python tools/check_ms43_sources.py --sources <folder>

Errors (file:line):
  [wiki: Page#Heading]  no such page, or no such heading on it
  [xdf43: name]         no item of that title (also xdf43x, xdf42, xdf43ext, xdf37/55/56/64/66)
  [patch43: title]      no such title in the community patchlist (patch42 for MS42)
  [adx43: id]           no value with that id or title in the log definition (adx43x, adx42)
  [bin: name]           no firmware image of that name
  [repo: owner/repo/p]  no such file, or a source that must not be cited (disassembly, AI text)
  [web: key]            key not in references/sources.md
  and every marker that cannot be read. `*` is a wildcard in xdf, patch, adx, bin and repo.
Warnings: item names in backticks (`ip_...`, `c_...`, `ldpm_...`) that no definition has;
markers holding a placeholder.

In scripts, comments and strings are read.
"""

from __future__ import annotations

import re
import tokenize
from pathlib import Path
from xml.etree import ElementTree as ET

from citations import (FENCE, Result, SPAN, SourceFolder, WEB_ROW, check_marker, find_markers, heading_key, matches,
                       read_xml, script_text, wiki_key, main as run)
from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/bmw-ms43"

_MS43 = "git/ms4x-net__ms43/definitions/Siemens_MS43_MS4300{}_ENG_512K_v1.16.xdf"
XDF = {
    "xdf43": _MS43.format("69"),
    "xdf43x": "git/ms4x-net__MS43X-Custom-Firmware/MS43X001/definitions/Siemens_MS43_MS43X001_512K.xdf",
    "xdf42": "git/ms4x-net__ms42/definitions/Siemens_MS42_0110C6_ENG_512K_v1.3.xdf",
    "xdf43ext": _MS43.format("69_ExtendedLoad"),
    **{f"xdf{v}": _MS43.format(v) for v in ("37", "55", "56", "64", "66")},
}
# The first file is the one the marker means; the others only add to it.
PATCH = {
    "patch43": ["wikifiles/Siemens_MS43_MS430069_Community_Patchlist_v2.9.2.xdf",
                "wikifiles/Siemens_MS43_MS430069_Community_Patchlist_v2.9.2_Load_Extend.xdf"],
    "patch42": ["wikifiles/Siemens_MS42_0110C6_Community_Patchlist_v1.7.1.xdf"],
}
ADX = {
    "adx43": "wikifiles/Siemens_MS43_Extended_Log_v2.9_M54B30.adx",
    "adx43x": "git/ms4x-net__MS43X-Custom-Firmware/MS43X001/definitions/Siemens_MS43_MS43X001_Logging.adx",
    "adx42": "wikifiles/Siemens_MS42_Extended_Log_v1.7_M52TUB28.adx",
}
KINDS = ("wiki", *XDF, *PATCH, *ADX, "bin", "repo", "web")

# Anything that looks like the start of a marker, so that a wrong one is reported, not passed over.
OPENING = re.compile(r"\[[ \t]*(?:wiki|xdf|patch|adx|bin|repo|web)(?:\d\w*)?(?=[\s:\]])", re.IGNORECASE)
KIND_PREFIX = re.compile(r"\s*((?:wiki|xdf|patch|adx|bin|repo|web)(?:\d\w*)?)\s*:", re.IGNORECASE)
ITEM_NAME = re.compile(r"(?<![\w.*/-])(?:ip|id|c|ldp|ldpm|lc|lv|cat|t|k|cal|schw|kf|acr|uls|tab)_[\w*]*")


def excluded(path: str) -> str | None:
    """Why this repository path (owner/repo/...) may not be cited."""
    lower = path.lower() + "/"
    if lower.startswith("kingaicodeforge/"):
        return "AI-written source"
    if (lower.startswith(("raph559/ms43_tuner/docs/firmware/", "raph559/ms43x001_custom/overlay/",
                          "therudywolf/ms4x/"))
            or ".asm/" in lower or "/asm/" in lower):
        return "disassembly source"
    return None


class Sources(SourceFolder):
    kind_prefix, kinds = KIND_PREFIX, KINDS

    def __init__(self, folder: Path):
        super().__init__(folder)
        self.bins = {p.stem.removeprefix("Siemens_") for p in (folder / "git").rglob("*.bin")}

    def titles(self, relative: str) -> set[str]:
        """Item titles of an XDF or patchlist, also without a [PATCH] prefix or a trailing note."""
        if relative not in self._names:
            names = set()
            for element in read_xml(self.path(relative)):
                title = (element.findtext("title") or "").strip()
                if title and element.tag != "XDFHEADER":
                    bare = re.sub(r"^\[(?:PATCH|DATA)\]\s*", "", title)
                    names |= {title, bare, re.sub(r"\s+\[[^\]]*\]$", "", bare)}
            self._names[relative] = names
        return self._names[relative]

    def values(self, relative: str) -> set[str]:
        if relative not in self._names:
            names = set()
            for element in read_xml(self.path(relative)).iter():
                if element.tag in ("ADXVALUE", "ADXBITMASK"):
                    names |= {element.get("id", ""), element.get("title", "")} - {""}
            self._names[relative] = names
        return self._names[relative]

    def known_names(self) -> set[str]:
        """Every item-like name any definition has, for the backtick check."""
        if self._known is None:
            texts: set[str] = set()
            for relative in (*XDF.values(), *(f for files in PATCH.values() for f in files)):
                texts |= self.titles(relative)
            for relative in ADX.values():
                texts |= self.values(relative)
                texts |= {(e.text or "") for e in read_xml(self.path(relative)).iter("desc")}
            self._known = {name for text in texts for name in re.findall(r"\w+", text)}
        return self._known

    # ------------------------------------------------------------------ one item of a marker

    def check(self, kind: str, item: str) -> str | None:
        """The error text, or None."""
        if kind == "wiki":
            title, mark, heading = item.partition("#")
            stem = wiki_key(title)
            if stem not in self.pages:
                return f"no wiki page '{title.strip()}'"
            if mark and heading_key(heading) not in self.headings(stem):
                return f"no heading '{heading.strip()}' on wiki page '{title.strip()}'"
        elif kind in XDF:
            if not matches(item, self.titles(XDF[kind])):
                return f"no item '{item}' in {Path(XDF[kind]).name}"
        elif kind in PATCH:
            if not any(matches(item, self.titles(f)) for f in PATCH[kind]):
                return f"no title '{item}' in {Path(PATCH[kind][0]).name}"
        elif kind in ADX:
            if not matches(item, self.values(ADX[kind])):
                return f"no value id or title '{item}' in {Path(ADX[kind]).name}"
        elif kind == "bin":
            if not matches(item, self.bins):
                return f"no firmware image '{item}'"
        elif kind == "repo":
            return self._check_repo(item)
        elif kind == "web":
            if item not in self.web:
                return f"web key '{item}' is not in references/sources.md"
        return None

    def _check_repo(self, item: str) -> str | None:
        parts = item.rstrip("/").split("/")
        if len(parts) < 2 or ".." in parts or "" in parts:
            return f"'{item}' is not owner/repo/path"
        if why := excluded("/".join(parts)):
            return f"'{item}' is a {why}, do not cite it"
        base = self.folder / "git" / f"{parts[0]}__{parts[1]}"
        rest = "/".join(parts[2:])
        if "*" in rest:
            found = [p.relative_to(base).as_posix() for p in base.glob(rest)]
        else:
            found = [rest] if (base / rest).exists() else []
        if not found:
            return f"no file '{item}' in git/"
        for path in found:
            if why := excluded(f"{parts[0]}/{parts[1]}/{path}"):
                return f"'{item}' matches a {why}, do not cite it"
        return None


def check_names(src: Sources, text: str, where: str, res: Result) -> None:
    fenced = False
    for number, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        for span in [line] if fenced else [m[2] for m in SPAN.finditer(line)]:
            for name in ITEM_NAME.findall(span.replace("\\", "")):
                if not matches(name, src.known_names()):
                    res.warnings.append(f"{where}:{number}: `{name}` is in no definition")


def check(sources: Path, skill: Path = SKILL) -> Result:
    src = Sources(sources)
    if not skill.is_dir():
        raise ConfigError(f"no skill folder {skill}")
    sources_md = skill / "references/sources.md"
    if sources_md.is_file():
        src.web = set(WEB_ROW.findall(sources_md.read_text(encoding="utf-8")))
    res = Result()
    files = [skill / "SKILL.md", *sorted((skill / "references").glob("*.md")),
             *sorted((skill / "scripts").glob("*.py"))]
    for path in files:
        if path.name == "sources.md" or not path.is_file():
            continue  # sources.md shows the marker format
        where = path.relative_to(skill).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".py":
            try:
                text = script_text(text)
            except (tokenize.TokenError, SyntaxError) as error:
                res.errors.append(f"{where}:1: cannot read the script: {error}")
                continue
        for offset, inner in find_markers(text, OPENING):
            line = text.count("\n", 0, offset) + 1
            here = f"{where}:{line}"
            if inner is None:
                res.errors.append(f"{here}: marker is not closed")
                continue
            before = text[text.rfind("\n", 0, offset) + 1:offset]
            if path.suffix == ".md" and not before.strip() and text[offset + len(inner) + 2:].startswith(":"):
                res.errors.append(f"{here}: a line starting with a marker and a colon is hidden by markdown")
            check_marker(src, inner, here, res)
        check_names(src, text, where, res)
    return res


def summary(res: Result) -> str:
    counts = ", ".join(f"{kind} {res.counts[kind]}" for kind in KINDS if res.counts[kind])
    return (f"bmw-ms43 skill: {sum(res.counts.values())} citations ({counts or 'none'}), "
            f"{res.placeholders} placeholder(s), {len(res.warnings)} warning(s)")


def main(argv: list[str] | None = None) -> int:
    return run(argv, __doc__, SKILL, check, summary)


if __name__ == "__main__":
    raise SystemExit(main())
