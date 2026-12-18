#!/usr/bin/env python3
"""Check the citations of the emu-pro skill against a local copy of its sources.

Not part of CI, because the sources belong to the vendor. You need the EMU PRO client
program folder (the one that holds Xml and Resources) and, for page numbers, a folder
with the PDF manuals as text made by `pdftotext -layout`:

    python tools/check_emupro_sources.py --client <EMU PRO folder> [--pdf <folder>] [--datamaster <folder>]

Errors:
  [help: file#id]    file or item id (or variableEnum / channelEnum name) not in help family 261
  [def: path]        path not in project0_261_05.xml (also `struct X`, `quotas`)
  [enum: name]       no <paramlist> of that name in the Project or Log definition
  [client: path]     path does not exist (paths in shared-data-master.md are looked up under
                     --datamaster, and skipped when that option is missing)
  [pdf: key pN]      key not in sources.md, or page beyond the page count (form feeds in the text)
  [maps: name]       no base map and no project, part or folder inside one has that name
  [preset: pn]       no injector preset with that part number
Warnings: links between reference files that do not exist; id-like paths in backticks
(`scope/sub/id`) that resolve nowhere.

Forms accepted beyond the exact one are counted and listed at the end: a trailing `/*`,
a [n] array index (as written, or 1-based as the reader takes it), and a `[maps:]` name that
is the start of a base map name.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from repo import ROOT, ConfigError, report

SKILL = ROOT / "plugins/ecu/skills/emu-pro"
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder
sys.path.insert(0, str(SKILL / "scripts"))

KINDS = ("help", "def", "enum", "logdef", "client", "pdf", "maps", "preset")
CITATION = re.compile(r"\[(" + "|".join(KINDS) + r"):\s*((?:[^\[\]]|\[\d+\])+)\]")
PREFIX = re.compile(r"\s*(" + "|".join(KINDS) + r"):\s*")
SOURCE_ROW = re.compile(r"^\| `([a-z0-9-]+)` \|.*\((\S+?)\) \|", re.MULTILINE)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
ID_LIKE = re.compile(r"`([a-z][A-Za-z0-9]*(?:\[\d+\])?(?:/[A-Za-z0-9_$]+(?:\[\d+\])?)+(?:/\*)?)`")
PAGE = re.compile(r"^p(\d+)(?:(?:-| to )p?(\d+))?$")
VERSION_SUFFIX = re.compile(r"[ _]v\d+(?:\.\d+)*$")
DATAMASTER_FILE = "shared-data-master.md"
DEFINITION = "261_05"
HELP_FAMILY = "261"


def split_items(value: str) -> list[str]:
    """Split on commas and semicolons that are not inside parentheses."""
    parts, depth, current = [], 0, ""
    for char in value:
        depth += char == "("
        depth -= char == ")" and depth > 0
        if char in ",;" and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    return [*parts, current]


def norm(name: str) -> str:
    return re.sub(r"[\s/_-]+", " ", name.lower()).strip()


class Sources:
    """The client folder, read once."""

    def __init__(self, client: Path, pdf: Path | None, datamaster: Path | None):
        import emupro_defs as ed

        self.client, self.datamaster = client, datamaster
        self.defs = ed.load(client, DEFINITION)
        self.root = ET.parse(self.defs.project_file).getroot()
        self.top_tags = {child.tag for child in self.root}
        self.help_dir = client / "Resources/Help/Content" / HELP_FAMILY
        self._help: dict[str, set[str]] = {}
        self._raw: set[str] | None = None
        self._log_tags: set[str] | None = None
        self.map_names: dict[str, str] = {}
        self.presets: set[str] = set()
        self._read_content(client / "Resources/Content")
        self.pdf_pages = self._pdf_pages(pdf)
        self.scopes = {p.split("/")[0] for p in self.defs.items}

    # ------------------------------------------------------------------ help

    def help_ids(self, name: str) -> set[str] | None:
        """Item ids and variableEnum / channelEnum ids of one help file, None if no such file."""
        if name not in self._help:
            path = self.help_dir / f"{name}.xml"
            if not path.is_file():
                return None
            root = ET.parse(path).getroot()
            ids = {e.get("id", "") for e in root.iter("item") if e.get("id")}
            ids |= {e.get("id", "") for tag in ("variableEnum", "channelEnum") for e in root.iter(tag)}
            self._help[name] = ids
        return self._help[name]

    # ------------------------------------------------------------------ base maps, presets

    def _read_content(self, content: Path) -> None:
        for path in sorted((content / "BASE_MAPS").glob("*.emupro-basemap")) if content.is_dir() else []:
            self.map_names[norm(re.sub(r" - v[\d.]+$", "", path.stem))] = path.name
            try:
                with zipfile.ZipFile(path) as z:
                    members = z.namelist()
            except zipfile.BadZipFile:
                continue
            for member in members:
                member = member.rstrip("/")
                if not member or member.startswith(("Help/", "gatewayLite/")):
                    continue
                for part in Path(member).parts:
                    stem = VERSION_SUFFIX.sub("", Path(part).stem if "." in part else part)
                    self.map_names.setdefault(norm(stem), path.name)
        for path in content.glob("*.emupropreset-Injector") if content.is_dir() else []:
            self.presets.add(path.name.split(" - ")[0])
            match = re.search(r'<description[^>]*\bpn="([^"]*)"', path.read_text("utf-8", "replace"))
            if match:
                self.presets.add(match[1])

    def map_exists(self, name: str) -> str | None:
        """"exact", "prefix" (the name starts a base map name at a word boundary) or None."""
        key = norm(VERSION_SUFFIX.sub("", name.strip()))
        if key in self.map_names:
            return "exact"
        if any(known.startswith(key + " ") for known in self.map_names):
            return "prefix"
        return None

    # ------------------------------------------------------------------ definition paths

    def def_exists(self, path: str) -> str | None:
        """"exact", or the name of the lenient form that resolved the path, or None."""
        path = path.strip()
        if path.startswith("struct "):
            return "exact" if path.split(None, 1)[1].strip() in self.defs.structs else None
        if path == "quotas" or path.startswith("quotas/"):
            return "exact" if path == "quotas" or path.split("/", 1)[1] in self.defs.quotas else None
        if self._resolves(path):
            return "exact"
        if path.endswith("/*") and self._resolves(path[:-2]):
            return "trailing /*"
        if "[" in path and self._resolves(re.sub(r"\[\d+\]", "", path)) and self._indices_fit(path):
            return "array index"
        if "$" in path and self._resolves(path.replace("$", "")):
            return "$ kept from the XML id"
        number = re.compile(r"(?<=[a-z])(?:N|\d+)(?=[A-Z/]|$)")
        if number.search(path) and self._numbers_fit(path, number) \
                and any(self._resolves(number.sub(r, path)) for r in ("1", "", "$")):
            return "array number written in the name"
        if path in self.raw_paths() or self._in_struct(path):
            return "XML nesting the reader flattens"
        return None

    def _count(self, array_path: str) -> int:
        item = self.defs.items.get(array_path)
        return item.count if item is not None else 0

    def _indices_fit(self, path: str) -> bool:
        """Every [n] is an element of its array: 0..count-1 as written in the XML or 1..count as the
        reader numbers them, so 0..count."""
        plain = []
        for part in path.split("/"):
            m = re.fullmatch(r"(.*?)\[(\d+)\]", part)
            plain.append(m[1] if m else part)
            count = self._count("/".join(plain)) if m else 0
            if m and count and int(m[2]) > count:
                return False
        return True

    def _numbers_fit(self, path: str, number: re.Pattern) -> bool:
        """A number glued to a name ('lambda9', 'rail2') is within the count of that array, or names
        an element that exists ('rail2' when the definition has a rail2 scope)."""
        for m in number.finditer(path):
            if m[0] == "N":
                continue
            head = re.sub(r"\[\d+\]", "", path[:m.start()])
            count = self._count(head)
            if count and int(m[0]) > count:
                return False
            if not count and not any(k.startswith(head + m[0]) for k in self.defs.items):
                return False
        return True

    def _resolves(self, path: str) -> bool:
        if path in self.top_tags:
            return True
        return bool(self.defs.items.get(path) or self.defs.item(path) or self.defs.channel(path)
                    or path in self.defs.groups or path in self.defs.structs)

    @staticmethod
    def _chains(top: ET.Element | None) -> set[str]:
        """Every id chain below `top` as the XML nests it: an element with an id extends the chain,
        one without (a <group>) does not. The reader flattens variables nested in variables."""
        chains: set[str] = set()
        stack = [(top, "")] if top is not None else []
        while stack:
            element, prefix = stack.pop()
            for child in element:
                ident = child.get("id")
                path = f"{prefix}/{ident}".lstrip("/") if ident and child.tag != "control" else prefix
                if path != prefix:
                    chains.add(path)
                stack.append((child, path))
        return chains

    def raw_paths(self) -> set[str]:
        if self._raw is None:
            self._raw = self._chains(self.root.find("configuration"))
        return self._raw

    def _in_struct(self, path: str) -> bool:
        """An array of a struct type followed by a chain inside that struct."""
        parts = path.split("/")
        for cut in range(len(parts) - 1, 0, -1):
            item = self.defs.items.get("/".join(parts[:cut]))
            struct = self.defs.structs.get(item.type) if item else None
            if struct is not None:
                return "/".join(parts[cut:]) in self._chains(struct)
        return False

    def log_def_exists(self, path: str) -> bool:
        if self._log_tags is None:
            log_file = self.defs.log_file
            self._log_tags = {e.tag for e in ET.parse(log_file).getroot()} if log_file.is_file() else set()
        return path.split("/")[0] in self._log_tags or path.split("/")[0] == "header"

    # ------------------------------------------------------------------ client files

    def client_exists(self, path: str, datamaster: bool) -> bool | None:
        """None when the check cannot be made."""
        base = self.datamaster if datamaster else self.client
        if base is None:
            return None
        if "*" in path:
            return next(base.glob(path), None) is not None
        return (base / path).exists()

    # ------------------------------------------------------------------ pdf

    def _pdf_pages(self, folder: Path | None) -> dict[str, int]:
        if folder is None:
            return {}
        return {p.stem: p.read_text("utf-8", "replace").count("\f") for p in folder.glob("*.txt")}


def source_keys(text: str) -> dict[str, str]:
    """PDF key -> file stem of its link, for the rows of sources.md."""
    keys = {}
    for key, link in SOURCE_ROW.findall(text):
        keys[key] = re.sub(r"\.(pdf|zip)$", "", link.rsplit("/", 1)[-1])
    return keys


class Result:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.counts: Counter[str] = Counter()
        self.forms: Counter[str] = Counter()
        self.skipped: Counter[str] = Counter()


def check_item(src: Sources, kind: str, part: str, res: Result, datamaster: bool) -> str | None:
    """The error text for one item of a marker, or None."""
    if re.search(r"<[^>]*>|\.\.\.", part):  # a placeholder such as <id> or "..."
        res.skipped["placeholders"] += 1
        return None
    if kind == "help":
        name, _, ident = part.partition("#")
        ids = src.help_ids(name.strip())
        if ids is None:
            return f"no help file '{name.strip()}.xml' in family {HELP_FAMILY}"
        if ident and ident.strip() not in ids:
            return f"no help item or variableEnum '{ident.strip()}' in {name.strip()}.xml"
    elif kind == "def":
        form = src.def_exists(part)
        if form is None:
            return f"'{part}' is not in project0_{DEFINITION}.xml"
        if form != "exact":
            res.forms[f"def: {form}"] += 1
    elif kind == "enum":
        if src.defs.paramlist(part) is None:
            return f"no paramlist '{part}'"
    elif kind == "logdef":
        if not src.log_def_exists(part):
            return f"'{part}' is not in log0_{DEFINITION}.xml"
    elif kind == "client":
        if part.startswith(("...", "…")):
            return None
        found = src.client_exists(part, datamaster)
        if found is None:
            res.skipped["client (Data Master folder not given)"] += 1
        elif not found:
            return f"no file or folder '{part}'" + (" under the Data Master folder" if datamaster else "")
    elif kind == "maps":
        form = src.map_exists(part)
        if form is None:
            return f"no base map or project '{part}'"
        if form != "exact":
            res.forms["maps: name starts a base map name"] += 1
    elif kind == "preset":
        if part not in src.presets:
            return f"no injector preset '{part}'"
    return None


def check_pdf(src: Sources, key: str, rest: str, keys: dict[str, str], res: Result) -> str | None:
    if key not in keys:
        return f"unknown PDF key '{key}'"
    rest = rest.strip()
    if not rest:
        return None
    match = PAGE.match(rest)
    if not match:
        return f"cannot read page '{rest}' of '{key}'"
    low, high = int(match[1]), int(match[2] or match[1])
    total = src.pdf_pages.get(keys[key])
    if total is None:
        res.skipped["pdf pages (no text file for key)"] += 1
    elif low < 1 or high > total or low > high:
        return f"page out of range in '{key} {rest}' ({total} pages)"
    return None


def check(client: Path, pdf: Path | None = None, datamaster: Path | None = None,
          skill: Path = SKILL) -> Result:
    import emupro_defs as ed

    try:
        src = Sources(client, pdf, datamaster)
    except (ed.DefsError, OSError) as error:
        raise ConfigError(str(error)) from error
    if not src.help_dir.is_dir():
        raise ConfigError(f"{client}: no help family {HELP_FAMILY} (Resources/Help/Content/{HELP_FAMILY})")
    sources_md = skill / "references/sources.md"
    keys = source_keys(sources_md.read_text(encoding="utf-8")) if sources_md.is_file() else {}
    res = Result()
    files = sorted([*skill.rglob("*.md"), *skill.rglob("*.py")])
    for path in files:
        if path.name == "sources.md":
            continue  # shows the marker format
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(skill)
        for match in CITATION.finditer(text):
            kind = match[1]
            line = text.count("\n", 0, match.start()) + 1
            value = re.sub(r"\s*\n\s*(?:#\s*)?", " ", match[2])
            key = ""
            for part in split_items(value):
                if prefix := PREFIX.match(part):  # [pdf: datamaster p19; client: Xml/x]
                    kind, part = prefix[1], part[prefix.end():]
                part = part.strip().strip("`").strip()
                if not part:
                    continue
                res.counts[kind] += 1
                if kind == "pdf":
                    if not PAGE.match(part):  # 'guide p3, p7' continues the same document
                        key, _, part = part.partition(" ")
                    error = check_pdf(src, key, part, keys, res)
                else:
                    error = check_item(src, kind, part, res, path.name == DATAMASTER_FILE)
                if error:
                    res.errors.append(f"{where}:{line}: [{kind}] {error}")
        if path.suffix != ".md":
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for target in LINK.findall(line):
                name = target.split("#")[0]
                if name and not re.match(r"[a-z]+:", target) and not (path.parent / name).exists():
                    res.warnings.append(f"{where}:{number}: link to missing file '{name}'")
            for ident in ID_LIKE.findall(line):
                if is_unresolved_id(src, ident, skill, path):
                    res.warnings.append(f"{where}:{number}: `{ident}` resolves nowhere")
    return res


def is_unresolved_id(src: Sources, ident: str, skill: Path, path: Path) -> bool:
    """Id-like text counts only when it starts at a definition scope or has three or more segments."""
    first = ident.split("/")[0].split("[")[0]
    if first not in src.scopes and ident.count("/") < 2:
        return False
    if src.def_exists(ident) or src.def_exists(re.sub(r"\[\d+\]", "", ident)):
        return False
    if (skill / ident).exists() or (path.parent / ident).exists() or (src.client / ident).exists():
        return False
    if src.client_exists(ident, False) or ident.split("/", 1)[-1] in (src.help_ids(first) or ()):
        return False
    return first in src.scopes or first[0].islower() and ident.count("/") >= 2 and "." not in ident \
        and not ident.startswith(("sensors.", "usr"))


def summary(res: Result) -> str:
    counts = ", ".join(f"{kind} {res.counts[kind]}" for kind in KINDS)
    lines = [f"emu-pro skill: {sum(res.counts.values())} citations ({counts})"]
    for form, n in sorted(res.forms.items()):
        lines.append(f"accepted form: {form}: {n}")
    for what, n in sorted(res.skipped.items()):
        lines.append(f"not checked: {what}: {n}")
    lines.append(f"{len(res.warnings)} warning(s)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--client", type=Path, required=True, help="EMU PRO client program folder")
    parser.add_argument("--pdf", type=Path, help="PDF manuals converted with pdftotext -layout")
    parser.add_argument("--datamaster", type=Path, help="Data Master program folder, for [client:] in shared-data-master.md")
    args = parser.parse_args(argv)
    try:
        res = check(args.client, args.pdf, args.datamaster)
    except (ConfigError, OSError) as error:
        return report([str(error)], "")
    for warning in res.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if res.errors:
        print(summary(res))
    return report(res.errors, summary(res))


if __name__ == "__main__":
    raise SystemExit(main())
