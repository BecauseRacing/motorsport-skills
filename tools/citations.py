"""Citation markers and source files, shared by the MS41, MS43 and MS45 source checkers."""

from __future__ import annotations

import argparse
import html
import io
import re
import sys
import tokenize
from collections import Counter
from pathlib import Path
from typing import Callable
from xml.etree import ElementTree as ET

from repo import ConfigError, report

PLACEHOLDER = re.compile(r"<[^>]*>|\.\.\.|…|\{[^}]*\}")
WEB_ROW = re.compile(r"^\|\s*`([A-Za-z0-9_-]+)`\s*\|.*https?://", re.MULTILINE)
SPAN = re.compile(r"(`+)(.+?)\1")
FENCE = re.compile(r"^\s*(```|~~~)")
ASSUMED = re.compile(r"\[[ \t]*assumed\b((?:[^\[\]]|\[[^\[\]]*\])*)\]", re.IGNORECASE)
FORMAT_TABLE = re.compile(r"^## Citation markers\n(?:(?!## ).*\n)*", re.MULTILINE)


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


def repo_matches(base: Path, rest: str) -> list[str]:
    """The paths under `base` that a cited path or glob stands for, with what its folders hold."""
    if "*" in rest:
        found = [p.relative_to(base).as_posix() for p in base.glob(rest)]
    else:
        found = [rest] if (base / rest).exists() else []
    return found + [p.relative_to(base).as_posix() for path in found if (base / path).is_dir() for p in (base / path).rglob("*")]


def read_xml(path: Path) -> ET.Element:
    data = path.read_bytes()
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        return ET.fromstring(data.decode("cp1252", "replace"))


class SourceFolder:
    """The source folder. Each file is read once, when first cited. A checker adds `check(kind, item)`."""

    kind_prefix: re.Pattern  # `kind:` at the start of a marker segment
    kinds: tuple[str, ...]

    def __init__(self, folder: Path):
        for name in ("wiki", "git", "wikifiles"):
            if not (folder / name).is_dir():
                raise ConfigError(f"{folder}: no '{name}' folder")
        self.folder = folder
        self.pages = {p.stem: p for p in (folder / "wiki").glob("*.wiki")}
        self._headings: dict[str, set[str]] = {}
        self._names: dict[str, set[str]] = {}
        self._known: set[str] | None = None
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

    def check_wiki(self, item: str) -> str | None:
        """The error text for a `Page#Heading` item, or None."""
        title, mark, heading = item.partition("#")
        stem = wiki_key(title)
        if stem not in self.pages:
            return f"no wiki page '{title.strip()}'"
        if mark and heading_key(heading) not in self.headings(stem):
            return f"no heading '{heading.strip()}' on wiki page '{title.strip()}'"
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


def marker_groups(inner: str, prefix_re: re.Pattern, kinds: tuple[str, ...]) -> tuple[list[tuple[str, str]], list[str]]:
    """(kind, items text) for each `kind:` in a marker, and what cannot be read."""
    groups: list[list[str]] = []
    errors: list[str] = []
    bad = False
    for index, segment in enumerate(inner.split(";")):
        prefix = prefix_re.match(segment)
        if prefix:
            bad = prefix[1] not in kinds
            if bad:
                errors.append(f"unknown marker kind '{prefix[1]}'")
            else:
                groups.append([prefix[1], segment[prefix.end():]])
        elif index == 0:
            return [], [f"cannot read marker '[{inner}]'"]
        elif not bad:
            groups[-1][1] += ";" + segment  # a semicolon inside a title
    return [(kind, items) for kind, items in groups], errors


def find_markers(text: str, opening: re.Pattern):
    """(offset, inner text or None when it never closes) for each marker."""
    for match in opening.finditer(text):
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
    """The comments and strings of a script on their own lines, each f-string field as `{}`.

    Before Python 3.12 an f-string is one token and keeps its fields; after it they are separate tokens.
    """
    lines = [""] * (text.count("\n") + 1)
    fields: list[bool] = []  # per open f-string: has this field been marked?
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        name, part = tokenize.tok_name[token.type], None
        if name == "FSTRING_START":
            fields.append(False)
            lines[token.start[0] - 1] += " "
        elif name == "FSTRING_END":
            fields.pop()
        elif name == "FSTRING_MIDDLE":
            fields[-1] = False
            part = token.string
        elif fields and not fields[-1]:
            fields[-1] = True
            part = "{}"
        elif not fields and name in ("COMMENT", "STRING"):
            part = " " + token.string
        for offset, line in enumerate(part.split("\n") if part else ()):
            lines[token.start[0] - 1 + offset] += re.sub(r"^\s*#\s?", " ", line)
    return "\n".join(lines)


def check_marker(src: SourceFolder, inner: str, where: str, res: Result) -> None:
    inner = re.sub(r"\s*\n[ \t>]*", " ", inner)
    inner = re.sub(r"\\([_*|#])", r"\1", inner).replace("`", "")
    groups, errors = marker_groups(inner, src.kind_prefix, src.kinds)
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


def check_file_markers(src: SourceFolder, text: str, opening: re.Pattern, where: str, markdown: bool,
                       res: Result) -> None:
    """Every marker of one file."""
    for offset, inner in find_markers(text, opening):
        here = f"{where}:{text.count(chr(10), 0, offset) + 1}"
        if inner is None:
            res.errors.append(f"{here}: marker is not closed")
            continue
        before = text[text.rfind("\n", 0, offset) + 1:offset]
        if markdown and not before.strip() and text[offset + len(inner) + 2:].startswith(":"):
            res.errors.append(f"{here}: a line starting with a marker and a colon is hidden by markdown")
        check_marker(src, inner, here, res)


def check_names(src: SourceFolder, pattern: re.Pattern, text: str, where: str, res: Result, missing: str) -> None:
    """Warn about names in backticks or code blocks that `src.known_names()` lacks."""
    fenced = False
    for number, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        for span in [line] if fenced else [m[2] for m in SPAN.finditer(line)]:
            for name in pattern.findall(span.replace("\\", "")):
                if not matches(name, src.known_names()):
                    res.warnings.append(f"{where}:{number}: `{name}` is {missing}")


def main(argv: list[str] | None, doc: str, skill: Path, check: Callable[[Path, Path], Result],
         summary: Callable[[Result], str]) -> int:
    """The command line both checkers share."""
    parser = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sources", type=Path, required=True, help="folder with wiki/, git/ and wikifiles/")
    parser.add_argument("--skill", type=Path, default=skill, help="skill folder (default: %(default)s)")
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
