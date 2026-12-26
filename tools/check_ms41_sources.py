#!/usr/bin/env python3
"""Check the citations of the bmw-ms41 skill against a local copy of its sources.

Not part of CI, because the sources are not ours to publish. You need one folder:

    wiki/       ms4x.net article text, one `<Page_Title>.wiki` per page (spaces as underscores)
    wikifiles/  files from the wiki; may be empty for this skill
    git/, git41/  clones named `<owner>__<repo>`, in either folder; at least ms4x-net__ms41 (XDF),
                Rustle333__Siemens-MS41, Diolum__Siemens-MS41-definitive-definitions,
                CAATZ__BimmerStein-ECU-Tool (logger definition), jjshoots__e36cli (car captures)
                and every repository a [repo:] marker names
    inv41/images.tsv        one image per line, tab separated, the key in the first column
    web41/pdf/st055_ms41.txt  the BMW training document as text (`pdftotext -layout`)

    python tools/check_ms41_sources.py --sources <folder>

Errors (file:line):
  [wiki: Page#Heading]    no such page, or no such heading on it
  [xdf: name]             no item of that title in the 1429861 XDF
  [dio: ID60/title]       no such table of that family in Diolum's definition
  [rr: ID60/title]        no such table of that family in Rustle's definition (SHINDE1: MS41.3)
  [bin: ID12-M3]          key not in images.tsv
  [train: 27] [train: 27-29]  no such page
  [log: car-coldstart.csv]    no such file in e36cli car/captures/
  [ldef: Engine Load]     no such parameter name in the BimmerStein logger definition
  [repo: owner/repo/p]    no such file, a source that must not be cited, or a repository that is
                          not about MS41
  [web: key]              key not in references/sources.md
  and every marker that cannot be read, has an unknown kind or mixes kinds, and a citation
  written inside [assumed: ...] without its own brackets. `*` is a wildcard in all but wiki,
  train and web. Titles in dio and rr markers may stand in double quotes.
  Names in backticks (`ip_...`, `c_...`, `ldpm_...`) that the XDF does not have (a warning in
  from-ms43.md, which names items of the other DMEs), and anything that looks like a VIN.
  A dio or rr marker `*/title` where a family lacks the table, an [assumed: ...] that never closes, and
  a citation such as `xdf: name` without any bracket.
Warnings: a title in double quotes that lacks its "(new)" or differs in case from Diolum's, or
that looks like a title (" - ", "(new)") and is in no definition; markers holding a placeholder,
the fields of an f-string included.

If the source folder lacks git41/, inv41/ or web41/ as a whole, the markers that need it are
skipped and counted, not reported as errors.

In scripts, comments and strings are read. In references/sources.md the table under
"Citation markers" shows the format and is not checked; the rest is.
"""

from __future__ import annotations

import io
import re
import tokenize
from collections import Counter
from pathlib import Path

from citations import (Result, SourceFolder, WEB_ROW, check_file_markers, check_names, find_markers, main as run,
                       marker_groups, matches, read_xml)
from repo import ROOT, ConfigError

SKILL = ROOT / "plugins/ecu/skills/bmw-ms41"

XDF = "git/ms4x-net__ms41/definitions/Siemens_MS41_1429861_ENG_24K_v1.0.xdf"
DIOLUM = "git41/Diolum__Siemens-MS41-definitive-definitions/MS41_Diolum_Definitions.xml"
RUSTLE = "git/Rustle333__Siemens-MS41/MS41 ECU Definitions.xml"
LOGGER = "git41/CAATZ__BimmerStein-ECU-Tool/logger_definitions/BimmerStein MS41 Logger Definitions.xml"
CAPTURES = "git41/jjshoots__e36cli/car/captures"
TRAINING = "web41/pdf/st055_ms41.txt"
IMAGES = "inv41/images.tsv"
CLONES = ("git", "git41")
REPOS = ("ms4x-net/ms41/", "ms4x-net/ms4x_flasher/", "Rustle333/Siemens-MS41/", "OpenMS41/pyms41/",
         "Diolum/Siemens-MS41-definitive-definitions/", "CAATZ/BimmerStein-ECU-Tool/",
         "CAATZ/bimmerstein-tuning-suite/", "CAATZ/MS41-BSL-Unbricker/", "gbeaty/ms41-checksum/",
         "jjshoots/e36cli/", "kimfreding/Siemens-MS41-Converter/", "kimfreding/Siemens_MS41_Checksum/",
         "VAMOTORSPORT/MS41-Updates/")
KINDS = ("wiki", "xdf", "dio", "rr", "bin", "train", "log", "ldef", "repo", "web")

# Anything that looks like the start of a marker, so that a wrong one is reported, not passed over.
_KIND = r"(?:wiki|xdf|dio|rr|bin|train|log|ldef|repo|web|adx|pdf|patch)(?:\d\w*)?"
OPENING = re.compile(rf"\[[ \t]*(?:{_KIND}(?=[\s:;,\]])|(?!assumed\b)[a-z]\w*:(?=\s))", re.IGNORECASE)
ASSUMED = re.compile(r"\[[ \t]*assumed\b((?:[^\[\]]|\[[^\[\]]*\])*)\]", re.IGNORECASE)
UNCLOSED = re.compile(r"\[[ \t]*assumed\b[ \t]*:", re.IGNORECASE)
BARE = re.compile(rf"(?<![\w/-]){_KIND}:\s*\S+", re.IGNORECASE)
NO_BRACKET = re.compile(r"(?<![\w/-])(?:xdf|dio|rr|ldef|train):[ \t]*[\w\"*]\S*")
# `[dio:ID60/x]` with a misspelt kind and no space; in a script it would be a slice.
TIGHT = re.compile(r"\[(?!assumed\b)([a-z]{2,8}):(?=[A-Za-z0-9])")
FORMAT_TABLE = re.compile(r"^## Citation markers\n(?:(?!## ).*\n)*", re.MULTILINE)
KIND_PREFIX = re.compile(rf"\s*({_KIND})\s*:", re.IGNORECASE)
MIXED = re.compile(rf"[;,]\s*({_KIND})\s*:", re.IGNORECASE)
# ipm, lc, lv, cat ... exist in later DMEs only: such a name was carried over by mistake.
ITEM_NAME = re.compile(r"(?<![\w.*/-])(?:ip|ipm|id|c|lc|ldp|ldpm|lv|cat|kf|acr|uls)_[\w*]*")
# The same names outside backticks, where the double underscore makes them certain.
PLAIN_NAME = re.compile(r"(?<![\w.*/`-])(?:ip|ipm|id|ldpm?)_\w*__\w+")
QUOTED = re.compile(r'"([^"\n]{4,120})"')
# WBA, WBS, WAP ... and 4US, 5US of the cars built in the USA.
VIN = re.compile(r"(?<![A-Za-z0-9])(?:W[A-HJ-NPR-Z0-9]{2}|[45]US)(?=[A-Z]*\d)[A-HJ-NPR-Z0-9]{14}(?![A-Za-z0-9])",
                 re.IGNORECASE)
SHOWS_OTHER_DMES = "from-ms43.md"


def excluded(path: str) -> str | None:
    """Why this repository path (owner/repo/...) may not be cited."""
    lower = path.lower()
    if re.search(r"\.(?:asm|hex|a2l|dam|prg|grp)$", lower) or "/engines/patcher/" in lower + "/":
        return "disassembly or vendor source"
    if "ms42_ms43" in lower:
        return "source about MS42 and MS43"
    if lower.endswith("ms41_diolum_definitions.xml"):
        return "definition with its own marker, [dio:]"
    return None


# What a kind needs. When the top folder is absent the kind is skipped.
NEEDS = {"dio": DIOLUM, "log": CAPTURES, "ldef": LOGGER, "bin": IMAGES, "train": TRAINING}


class Sources(SourceFolder):
    kind_prefix, kinds = KIND_PREFIX, KINDS

    def __init__(self, folder: Path):
        super().__init__(folder)
        self.skipped: Counter[str] = Counter()

    def lacks(self, relative: str) -> bool:
        return not (self.folder / relative.split("/")[0]).is_dir()

    def _once(self, key: str, make) -> set[str]:
        if key not in self._names:
            self._names[key] = make()
        return self._names[key]

    def known_names(self) -> set[str]:
        """Item titles of the XDF, without a trailing note such as `(16x16)`."""
        return self._once("known", lambda: {title.split(" ")[0] for title in self.titles()})

    def titles(self) -> set[str]:
        return self._once(XDF, lambda: {
            title for element in read_xml(self.path(XDF)) if element.tag != "XDFHEADER"
            if (title := (element.findtext("title") or "").strip())})

    def tables(self, relative: str) -> set[str]:
        """`ID60/table name` for every table with an address, inherited ones too."""
        return self._once(relative, lambda: self._read_tables(relative))

    def _read_tables(self, relative: str) -> set[str]:
        by_id, found = {}, set()
        for rom in read_xml(self.path(relative)).iter("rom"):
            own = {(t.get("name") or "").strip() for t in rom.findall("table") if t.get("storageaddress")}
            own |= by_id.get(rom.get("base"), set())
            ident = rom.findtext("romid/xmlid") or ""
            by_id.setdefault(ident, own)
            if rom.findtext("romid/ecuid") == "SHINDE1":
                family = "SHINDE1"
            elif match := re.search(r"\bID(\d\d)", ident) or re.fullmatch(r"(\d\d)", ident):
                family = f"ID{match[1]}"
            else:
                continue
            found |= {f"{family}/{name}" for name in own}
        return found

    def parameters(self) -> set[str]:
        return self._once(LOGGER, lambda: {
            element.get("name", "") for element in read_xml(self.path(LOGGER)).iter()
            if element.tag in ("parameter", "ecuparam", "switch")})

    def images(self) -> set[str]:
        return self._once(IMAGES, lambda: {
            line.split("\t")[0] for line in self.path(IMAGES).read_text("utf-8").splitlines()[1:] if line.strip()})

    def captures(self) -> set[str]:
        return self._once(CAPTURES, lambda: {p.name for p in (self.folder / CAPTURES).glob("*") if p.is_file()})

    def training_pages(self) -> set[str]:
        """pdftotext ends every page with a form feed."""
        return self._once(TRAINING, lambda: {
            str(n) for n in range(1, self.path(TRAINING).read_text("utf-8", "replace").count("\f") + 1)})

    # ------------------------------------------------------------------ one item of a marker

    def check(self, kind: str, item: str) -> str | None:
        """The error text, or None."""
        if kind in NEEDS and self.lacks(NEEDS[kind]):
            self.skipped[kind] += 1
            return None
        if kind == "wiki":
            return self.check_wiki(item)
        if kind == "train":
            return self._check_pages(item)
        if kind == "repo":
            return self._check_repo(item)
        if kind in ("dio", "rr"):
            family, slash, title = item.partition("/")
            title = re.sub(r'^"(.*)"$', r"\1", title)
            if slash and "*" in family:
                return self._check_families(kind, family, title)
            item = family + slash + title
        names, missing = {
            "xdf": (self.titles, "no item '{}' in the 1429861 XDF"),
            "dio": (lambda: self.tables(DIOLUM), "no table '{}' (family/title) in Diolum's definition"),
            "rr": (lambda: self.tables(RUSTLE), "no table '{}' (family/title) in Rustle's definition"),
            "bin": (self.images, "no image key '{}' in images.tsv"),
            "log": (self.captures, "no capture '{}' in e36cli car/captures/"),
            "ldef": (self.parameters, "no parameter '{}' in the BimmerStein logger definition"),
            "web": (lambda: self.web, "web key '{}' is not in references/sources.md"),
        }[kind]
        known = names()
        return None if (item in known if kind == "web" else matches(item, known)) else missing.format(item)

    def _check_families(self, kind: str, pattern: str, title: str) -> str | None:
        """`*/title` says that every family has the table, `ID4*/title` that ID41, ID42 and ID43 do."""
        tables = self.tables(DIOLUM if kind == "dio" else RUSTLE)
        families = sorted(f for f in {name.partition("/")[0] for name in tables} - {"SHINDE1"} if matches(pattern, {f}))
        without = [family for family in families if not matches(f"{family}/{title}", tables)]
        if families and not without:
            return None
        return f"'{pattern}/{title}': not in {', '.join(without)}" if without else f"no family '{pattern}'"

    def _check_pages(self, item: str) -> str | None:
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", item)
        if not match:
            return f"'{item}' is not a page or a page range"
        first, last = match[1], match[2] or match[1]
        if first not in self.training_pages() or last not in self.training_pages() or int(first) > int(last):
            return f"no page {item}: the training document has pages 1-{len(self.training_pages())}"
        return None

    def _check_repo(self, item: str) -> str | None:
        parts = item.rstrip("/").split("/")
        if len(parts) < 3 or "" in parts or any(p.startswith(".") for p in parts):
            return f"'{item}' is not owner/repo/path"
        if why := excluded("/".join(parts)):
            return f"'{item}' is a {why}, do not cite it"
        if not ("/".join(parts) + "/").startswith(REPOS):
            return f"'{item}' is not in a repository about MS41"
        rest = "/".join(parts[2:])
        bases = [self.folder / clones / f"{parts[0]}__{parts[1]}" for clones in CLONES]
        if not any(base.is_dir() for base in bases) and self.lacks("git41"):
            self.skipped["repo"] += 1
            return None
        if not any(any(base.glob(rest)) if "*" in rest else (base / rest).exists() for base in bases):
            return f"no file '{item}' in git/ or git41/"
        return None


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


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


def blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match[0])


def outside_markers(text: str) -> str:
    """The text with every bracket blanked, inner ones first; offsets stay."""
    count = 1
    while count:
        text, count = re.subn(r"\[[^\[\]]*\]", blank, text)
    return text


def check_text(src: Sources, text: str, where: str, markdown: bool, res: Result) -> None:
    for match in ASSUMED.finditer(text):
        if bare := BARE.search(re.sub(r"\[[^\[\]]*\]", "", match[1])):
            res.errors.append(f"{where}:{line_of(text, match.start())}: '{bare[0]}' inside [assumed] is not "
                              "checked: give it its own brackets")
    for match in UNCLOSED.finditer(text):
        if not any(m.start() == match.start() for m in ASSUMED.finditer(text)):
            res.errors.append(f"{where}:{line_of(text, match.start())}: [assumed: ...] is not closed")
    for offset, inner in find_markers(text, OPENING):
        if not inner:
            continue
        flat = " ".join(inner.split())
        kinds = {kind for kind, _ in marker_groups(flat, KIND_PREFIX, KINDS)[0]}
        kinds |= {m[1] for m in MIXED.finditer(flat) if m[1] in KINDS}
        if len(kinds) > 1:
            res.errors.append(f"{where}:{line_of(text, offset)}: mixed kinds in one bracket: {', '.join(sorted(kinds))}")
    check_file_markers(src, text, OPENING, where, markdown, res)

    names = Result()
    check_names(src, ITEM_NAME, text, where, names, "not in the 1429861 XDF")
    (res.warnings if where.endswith(SHOWS_OTHER_DMES) else res.errors).extend(names.warnings)

    for match in VIN.finditer(text):
        res.errors.append(f"{where}:{line_of(text, match.start())}: this looks like a VIN, take it out")
    if markdown:
        for match in TIGHT.finditer(text):
            if match[1] not in KINDS:
                res.errors.append(f"{where}:{line_of(text, match.start())}: unknown marker kind '{match[1]}'")
        plain = re.sub(r"`[^`\n]*`", blank, outside_markers(text))
        for match in NO_BRACKET.finditer(plain):
            res.errors.append(f"{where}:{line_of(text, match.start())}: '{match[0]}' is a citation without brackets")
        for match in PLAIN_NAME.finditer(plain):
            if match[0] not in src.known_names():
                (res.warnings if where.endswith(SHOWS_OTHER_DMES) else res.errors).append(
                    f"{where}:{line_of(text, match.start())}: {match[0]} is not in the 1429861 XDF")
    if markdown and not src.lacks(DIOLUM):
        titles = {name.partition("/")[2] for name in src.tables(DIOLUM)}
        known = titles | src.parameters() | {name.partition("/")[2] for name in src.tables(RUSTLE)}
        folded = {title.lower(): title for title in titles}
        for match in QUOTED.finditer(text):
            if match[1] in titles:
                continue
            if title := folded.get(match[1].lower()) or folded.get(match[1].lower() + " (new)"):
                res.warnings.append(f"{where}:{line_of(text, match.start())}: \"{match[1]}\": the exact title is \"{title}\"")
            elif (" - " in match[1] or match[1].endswith(" (new)")) and match[1] not in known \
                    and "..." not in match[1] and not ("*" in match[1] and matches(match[1], known)):
                res.warnings.append(f"{where}:{line_of(text, match.start())}: \"{match[1]}\" is no title of any definition")


def check(sources: Path, skill: Path = SKILL) -> Result:
    src = Sources(sources)
    if not skill.is_dir():
        raise ConfigError(f"no skill folder {skill}")
    sources_md = skill / "references/sources.md"
    if sources_md.is_file():
        src.web = set(WEB_ROW.findall(sources_md.read_text(encoding="utf-8")))
    res = Result()
    for path in [skill / "SKILL.md", *sorted((skill / "references").glob("*.md")),
                 *sorted((skill / "scripts").glob("*.py"))]:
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
        check_text(src, text, where, path.suffix == ".md", res)
    if missing := [name for name in ("git41", "inv41", "web41") if src.lacks(name)]:
        res.warnings.append(f"the source folder has no {', '.join(missing)}: {sum(src.skipped.values())} markers not checked")
    return res


def summary(res: Result) -> str:
    counts = ", ".join(f"{kind} {res.counts[kind]}" for kind in KINDS if res.counts[kind])
    return (f"bmw-ms41 skill: {sum(res.counts.values())} citations ({counts or 'none'}), "
            f"{res.placeholders} placeholder(s), {len(res.warnings)} warning(s)")


def main(argv: list[str] | None = None) -> int:
    return run(argv, __doc__, SKILL, check, summary)


if __name__ == "__main__":
    raise SystemExit(main())
