#!/usr/bin/env python3
"""Check the citations of the bmw-ms45 skill against a local copy of its sources.

Not part of CI, because the sources are not ours to publish. You need one folder:

    wiki/       ms4x.net article text, one `<Page_Title>.wiki` per page (spaces as underscores)
    wikifiles/  from the wiki: Siemens_MS450_456BO02S_1024K.xdf, Siemens_MS451_457LO02S_1024K.xdf,
                MS45.X_Pinout_v1.0.pdf; optional: the Siemens_MS451_*.zip archives of images
    git/        clones named `<owner>__<repo>`, at least pazi88__Siemens_ms45_RR-definitions
                (RomRaider definition, images), Rustle333__Siemens-MS45.1 (log definitions) and
                every repository a [repo:] marker names

    python tools/check_ms45_sources.py --sources <folder>

Errors (file:line):
  [wiki: Page#Heading]    no such page, or no such heading on it
  [xdf450: name]          no item of that title in the MS45.0 definition (xdf451: MS45.1)
  [rr: family/table]      no such table of that software family in the RomRaider definition
  [adx: id]               no value with that id or title in the two log definitions
  [bin: 4560BO00S0LA2B]   no image with that calibration id (without its leading 004)
                          of families 4560xxxx and 4570xxxx
  [pdf: name]             no such PDF in wikifiles/
  [repo: owner/repo/p]    no such file, a source that must not be cited (vendor file or a folder
                          that holds one, prototype, disassembly, AI text), or a repository that
                          is not about MS45
  [web: key]              key not in references/sources.md
  and every marker that cannot be read or has an unknown kind, and a citation written inside
  [assumed: ...] without its own brackets. `*` is a wildcard in xdf, rr, adx, bin and repo.
Warnings: item names in backticks (`ip_...`, `c_...`, `lc_...`) that neither XDF has;
markers holding a placeholder.

In scripts, comments and strings are read. In references/sources.md the table under
"Citation markers" shows the format and is not checked; the rest is.
"""

from __future__ import annotations

import re
import tokenize
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from citations import (FENCE, Result, SPAN, SourceFolder, WEB_ROW, check_marker, find_markers, heading_key, matches,
                       read_xml, script_text, wiki_key, main as run)
from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/bmw-ms45"

XDF = {
    "xdf450": "wikifiles/Siemens_MS450_456BO02S_1024K.xdf",
    "xdf451": "wikifiles/Siemens_MS451_457LO02S_1024K.xdf",
}
RR = "git/pazi88__Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml"
ADX = ("git/Rustle333__Siemens-MS45.1/BMW MS45 - 125000 baud.adx",
       "git/Rustle333__Siemens-MS45.1/BMW MS45 - 125000 baud - periodic.adx")
# Repositories about MS45; of a collection, the MS45 folder.
REPOS = ("pazi88/Siemens_ms45_RR-definitions/", "Rustle333/Siemens-MS45.1/", "terraphantm/MS45-Flasher/",
         "aybGhzz/BMW_ECUs/MS45_data/")
KINDS = ("wiki", *XDF, "rr", "adx", "bin", "pdf", "repo", "web")

# Image size -> offset of the calibration id text.
IMAGE_ID = {1048576: 0x40010, 118784: 0x10}
CALIBRATION = re.compile(r"004(45[67]0[0-9A-Z]{4}S[0-9A-Z]{5})")

# Anything that looks like the start of a marker, so that a wrong one is reported, not passed over.
_KIND = r"(?:wiki|xdf|patch|rr|adx|bin|pdf|repo|web)(?:\d\w*)?"
OPENING = re.compile(rf"\[[ \t]*(?:{_KIND}(?=[\s:;,\]])|(?!assumed\b)[a-z]\w*:(?=\s))", re.IGNORECASE)
ASSUMED = re.compile(r"\[[ \t]*assumed\b((?:[^\[\]]|\[[^\[\]]*\])*)\]", re.IGNORECASE)
BARE = re.compile(rf"(?<![\w/-]){_KIND}:\s*\S+", re.IGNORECASE)
FORMAT_TABLE = re.compile(r"^## Citation markers\n(?:(?!## ).*\n)*", re.MULTILINE)
KIND_PREFIX = re.compile(rf"\s*({_KIND})\s*:", re.IGNORECASE)
# The last group has prefixes of MS42 and MS43 only: such a name was carried over by mistake.
ITEM_NAME = re.compile(r"(?<![\w.*/-])(?:ip|ipm|id|c|lc|val|fmy|HKW|KL|TOG|RIN|GENRS0|BNS|SOC"
                       r"|ldp|ldpm|lv|cat|cal|schw|kf|acr|uls)_[\w*]*")


def excluded(path: str) -> str | None:
    """Why this repository path (owner/repo/...) may not be cited."""
    lower = path.lower() + "/"
    if lower.startswith("kingaicodeforge/"):
        return "AI-written source"
    if re.search(r"\.(?:a2l|dr|drh|s19)/|/a2l/", lower):
        return "vendor file"
    if "prototype" in lower:
        return "prototype file"
    if lower.startswith("therudywolf/ms4x/") or ".asm/" in lower or "/asm/" in lower:
        return "disassembly source"
    return None


class Sources(SourceFolder):
    kind_prefix, kinds = KIND_PREFIX, KINDS

    def __init__(self, folder: Path):
        super().__init__(folder)
        self._bins: set[str] | None = None

    def titles(self, relative: str) -> set[str]:
        """Item titles of an XDF."""
        if relative not in self._names:
            self._names[relative] = {
                title for element in read_xml(self.path(relative)) if element.tag != "XDFHEADER"
                if (title := (element.findtext("title") or "").strip())}
        return self._names[relative]

    def tables(self) -> set[str]:
        """`family/table name` of the RomRaider definition; the base entry is no family."""
        if RR not in self._names:
            self._names[RR] = {
                f"{rom.findtext('romid/xmlid', '').strip()}/{table.get('name', '').strip()}"
                for rom in read_xml(self.path(RR)).iter("rom") if rom.get("base")
                for table in rom.findall("table")}
        return self._names[RR]

    def values(self) -> set[str]:
        """Ids and titles of the values in both log definitions."""
        if "adx" not in self._names:
            self._names["adx"] = {
                element.get(key, "") for relative in ADX
                for element in read_xml(self.path(relative)).iter("ADXVALUE")
                for key in ("id", "title")} - {""}
        return self._names["adx"]

    def bins(self) -> set[str]:
        """Calibration ids of all images in git/ and in the archives in wikifiles/."""
        if self._bins is None:
            heads = []
            for path in (self.folder / "git").rglob("*"):
                if path.is_file() and (offset := IMAGE_ID.get(path.stat().st_size)):
                    with path.open("rb") as file:
                        file.seek(offset)
                        heads.append(file.read(17))
            for path in (self.folder / "wikifiles").glob("*MS45*.zip"):
                with zipfile.ZipFile(path) as archive:
                    for info in archive.infolist():
                        if offset := IMAGE_ID.get(info.file_size):
                            with archive.open(info) as file:
                                heads.append(file.read(offset + 17)[offset:])
            found = (CALIBRATION.fullmatch(head.decode("latin-1")) for head in heads)
            self._bins = {match[1] for match in found if match}
        return self._bins

    def known_names(self) -> set[str]:
        """Every item name the two XDFs have, for the backtick check."""
        if self._known is None:
            self._known = {name for relative in XDF.values() for text in self.titles(relative)
                           for name in re.findall(r"\w+", text)}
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
        elif kind == "rr":
            if not matches(item, self.tables()):
                return f"no table '{item}' (family/table name) in {Path(RR).name}"
        elif kind == "adx":
            if not matches(item, self.values()):
                return f"no value id or title '{item}' in the MS45 log definitions"
        elif kind == "bin":
            if not matches(item, self.bins()):
                return f"no firmware image with calibration id '{item}'"
        elif kind == "pdf":
            if "/" in item or not (self.folder / "wikifiles" / f"{item}.pdf").is_file():
                return f"no '{item}.pdf' in wikifiles/"
        elif kind == "repo":
            return self._check_repo(item)
        elif kind == "web":
            if item not in self.web:
                return f"web key '{item}' is not in references/sources.md"
        return None

    def _check_repo(self, item: str) -> str | None:
        parts = item.rstrip("/").split("/")
        if len(parts) < 3 or "" in parts or any(p.startswith(".") for p in parts):
            return f"'{item}' is not owner/repo/path"
        if why := excluded("/".join(parts)):
            return f"'{item}' is a {why}, do not cite it"
        if not ("/".join(parts) + "/").startswith(REPOS):
            return f"'{item}' is not in a repository about MS45"
        base = self.folder / "git" / f"{parts[0]}__{parts[1]}"
        rest = "/".join(parts[2:])
        if "*" in rest:
            found = [p.relative_to(base).as_posix() for p in base.glob(rest)]
        else:
            found = [rest] if (base / rest).exists() else []
        if not found:
            return f"no file '{item}' in git/"
        inside = [p.relative_to(base).as_posix() for path in found if (base / path).is_dir() for p in (base / path).rglob("*")]
        for path in found + inside:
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
                    res.warnings.append(f"{where}:{number}: `{name}` is in neither XDF")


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
        if not path.is_file():
            continue
        where = path.relative_to(skill).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".py":
            try:
                text = script_text(text)
            except (tokenize.TokenError, SyntaxError) as error:
                res.errors.append(f"{where}:1: cannot read the script: {error}")
                continue
        if path.name == "sources.md":  # its first table shows the marker format; keep the line numbers
            text = FORMAT_TABLE.sub(lambda m: re.sub(r"(?m)^\|.*$", "", m[0]), text)
        for match in ASSUMED.finditer(text):
            if bare := BARE.search(re.sub(r"\[[^\[\]]*\]", "", match[1])):
                res.errors.append(f"{where}:{text.count(chr(10), 0, match.start()) + 1}: '{bare[0]}' inside [assumed] is not "
                                  "checked: give it its own brackets")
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
    return (f"bmw-ms45 skill: {sum(res.counts.values())} citations ({counts or 'none'}), "
            f"{res.placeholders} placeholder(s), {len(res.warnings)} warning(s)")


def main(argv: list[str] | None = None) -> int:
    return run(argv, __doc__, SKILL, check, summary)


if __name__ == "__main__":
    raise SystemExit(main())
