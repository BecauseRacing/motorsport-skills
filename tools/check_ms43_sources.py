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

import argparse
import html
import io
import re
import sys
import tokenize
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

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
PLACEHOLDER = re.compile(r"<[^>]*>|\.\.\.|…|\{[^}]*\}")
WEB_ROW = re.compile(r"^\|\s*`([A-Za-z0-9_-]+)`\s*\|.*https?://", re.MULTILINE)
SPAN = re.compile(r"(`+)(.+?)\1")
ITEM_NAME = re.compile(r"(?<![\w.*/-])(?:ip|id|c|ldp|ldpm|lc|lv|cat|t|k|cal|schw|kf|acr|uls|tab)_[\w*]*")
FENCE = re.compile(r"^\s*(```|~~~)")


def wiki_key(title: str) -> str:
    """The file stem a page title is saved under."""
    return re.sub(r"[^\w.-]", "_", title.strip())


def heading_key(text: str) -> str:
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", text)
    text = html.unescape(re.sub(r"<[^>]*>|'{2,}", "", text))
    return " ".join(text.replace("_", " ").split())


def glob_re(pattern: str) -> re.Pattern:
    """Only `*` is a wildcard: titles hold brackets and question marks."""
    return re.compile(".*".join(map(re.escape, pattern.split("*"))), re.DOTALL)


def matches(pattern: str, names: set[str]) -> bool:
    if "*" not in pattern:
        return pattern in names
    regex = glob_re(pattern)
    return any(regex.fullmatch(name) for name in names)


def read_xml(path: Path) -> ET.Element:
    data = path.read_bytes()
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        return ET.fromstring(data.decode("cp1252", "replace"))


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


class Sources:
    """The source folder. Each file is read once, when first cited."""

    def __init__(self, folder: Path):
        for name in ("wiki", "git", "wikifiles"):
            if not (folder / name).is_dir():
                raise ConfigError(f"{folder}: no '{name}' folder")
        self.folder = folder
        self.pages = {p.stem: p for p in (folder / "wiki").glob("*.wiki")}
        self._headings: dict[str, set[str]] = {}
        self._names: dict[str, set[str]] = {}
        self._known: set[str] | None = None
        self.bins = {p.stem.removeprefix("Siemens_") for p in (folder / "git").rglob("*.bin")}
        self.web: set[str] = set()

    def path(self, relative: str) -> Path:
        path = self.folder / relative
        if not path.is_file():
            raise ConfigError(f"missing source file {path}")
        return path

    def headings(self, stem: str) -> set[str]:
        if stem not in self._headings:
            text = self.pages[stem].read_text("utf-8", "replace")
            text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
            found = re.findall(r"^(={1,6})[ \t]*(.+?)[ \t]*\1[ \t]*$", text, re.MULTILINE)
            self._headings[stem] = {heading_key(title) for _, title in found}
        return self._headings[stem]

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


class Result:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.counts: Counter[str] = Counter()
        self.placeholders = 0


def split_parts(value: str) -> list[str]:
    """Split at commas and semicolons outside parentheses, keeping the separators (odd places)."""
    parts, depth, current = [], 0, ""
    for char in value:
        depth += char == "("
        depth -= char == ")" and depth > 0
        if char in ",;" and depth == 0:
            parts += [current, char]
            current = ""
        else:
            current += char
    return [*parts, current]


def marker_groups(inner: str) -> tuple[list[tuple[str, str]], list[str]]:
    """(kind, items text) for each `kind:` in a marker, and what cannot be read."""
    groups: list[list[str]] = []
    errors: list[str] = []
    bad = False
    for index, segment in enumerate(inner.split(";")):
        prefix = KIND_PREFIX.match(segment)
        if prefix:
            bad = prefix[1] not in KINDS
            if bad:
                errors.append(f"unknown marker kind '{prefix[1]}'")
            else:
                groups.append([prefix[1], segment[prefix.end():]])
        elif index == 0:
            return [], [f"cannot read marker '[{inner}]'"]
        elif not bad:
            groups[-1][1] += ";" + segment  # a semicolon inside a title
    return [(kind, items) for kind, items in groups], errors


def find_markers(text: str):
    """(offset, inner text or None when it never closes) for each marker."""
    for match in OPENING.finditer(text):
        start = match.start()
        if start and text[start - 1] == "\\":
            continue  # an escaped bracket, as in a regular expression
        depth, end = 0, None
        for index in range(start, len(text)):
            if text[index] == "[":
                depth += 1
            elif text[index] == "]":
                depth -= 1
                if not depth:
                    end = index
                    break
            elif text[index] == "\n" and re.match(r"[ \t]*(\n|$)", text[index + 1:index + 200]):
                break
        if end is None:
            yield start, None
            continue
        inner = text[start + 1:end]
        if ":" not in inner and text[end + 1:end + 2] == "(":
            continue  # a markdown link such as [web](x.md)
        yield start, inner


def script_text(text: str) -> str:
    """The comments and strings of a script, each on its own line number; code is blanked."""
    lines = [""] * (text.count("\n") + 1)
    wanted = {tokenize.COMMENT, tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", -1)}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in wanted:
            for offset, part in enumerate(token.string.split("\n")):
                lines[token.start[0] - 1 + offset] += " " + re.sub(r"^\s*#\s?", "", part)
    return "\n".join(lines)


def check_marker(src: Sources, inner: str, where: str, res: Result) -> None:
    inner = re.sub(r"\s*\n[ \t>]*", " ", inner)
    inner = re.sub(r"\\([_*|#])", r"\1", inner).replace("`", "")
    groups, errors = marker_groups(inner)
    res.errors += [f"{where}: {error}" for error in errors]
    for kind, text in groups:
        parts = split_parts(text)
        index = 0
        while index < len(parts):
            # A title or heading may hold a comma: take the longest run that resolves.
            for last in range(len(parts) - 1, index - 1, -2):
                item = "".join(parts[index:last + 1]).strip()
                if item and not PLACEHOLDER.search(item) and src.check(kind, item) is None:
                    res.counts[kind] += 1
                    break
            else:
                last = index
                item = parts[index].strip()
                if not item:
                    res.errors.append(f"{where}: [{kind}] empty item")
                elif PLACEHOLDER.search(item):
                    res.placeholders += 1
                    res.warnings.append(f"{where}: [{kind}] placeholder '{item}' not checked")
                else:
                    res.counts[kind] += 1
                    res.errors.append(f"{where}: [{kind}] {src.check(kind, item)}")
            index = last + 2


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
        for offset, inner in find_markers(text):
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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sources", type=Path, required=True, help="folder with wiki/, git/ and wikifiles/")
    parser.add_argument("--skill", type=Path, default=SKILL, help="skill folder (default: %(default)s)")
    args = parser.parse_args(argv)
    try:
        res = check(args.sources, args.skill)
    except (ConfigError, ET.ParseError, OSError) as error:
        return report([str(error)], "")
    for warning in res.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if res.errors:
        print(summary(res))
    return report(res.errors, summary(res))


if __name__ == "__main__":
    raise SystemExit(main())
