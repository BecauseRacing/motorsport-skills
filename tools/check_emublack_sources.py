#!/usr/bin/env python3
"""Check the citations of the emu-black skill against local copies of its sources.

Not part of CI, because the sources belong to the vendor. Every source is optional; a
marker kind whose source was not given is counted as skipped, not failed:

    python tools/check_emublack_sources.py [--black3 DIR] [--black2 DIR] [--classic DIR]
        [--pdf DIR] [--datamaster DIR] [--maps DIR] [--samples DIR]

What each marker kind checks (suffix none = V3, 2 = V2, 1 = Classic):
  [help: File#id]      V3: Resources/Help/EN/File.xml exists and has <item id="id"> (no #id: file only)
  [help2: f.html]      V2/Classic: Help/EN/f.html exists, case-sensitive (f.html#a: id or name "a" in it)
  [def: name]          <symbol name> under <variables> or <tables> of XML/Project/version3_061.xml
                       (2_175, 1_227); `struct NAME` is a <struct name>. Struct members do not count
  [menu: A/B/C]        a chain of name attributes from a top-level <item> through <item>, <group>,
                       <paramblock> to a <param>, <table>, <wizard> or <function>. Levels may not be
                       skipped and the path may not start below the top level. Names may contain "/"
                       and ",": the whole text is tried first, a comma split only when that fails
  [enum: name]         <paramlist name> in the Project or the Log definition of that line
  [logdef: name]       any element with that name attribute in XML/Log/version3_061.xml (2_175, 1_227)
  [client: path]       the path exists below the client folder, case-sensitive ("*" is a glob)
  [dm: path]           the path exists below --datamaster
  [pdf: key pN]        key is a row of references/sources.md (built-in table until that file exists)
                       and, with --pdf, page N (N, N-M, N to M) exists in the text of the file of the key
  [maps: stem]         a file or folder with that stem below --maps or <black3>/Base maps
  [sample: name]       a file with that name or stem below --samples
Several items share a marker (`a, b`); a semicolon starts a new kind (`pdf: guide3 p12; def: x`).
[assumed], [assumed: ...], [documented] and [measured] are legal non-source tags. Code spans and
fences are not scanned and neither is sources.md (it shows the marker format, but the line-start rule
applies to it); a line starting with a marker and a colon fails. references/shared-*.md must be
byte-identical to the emu-pro copy and their markers are not resolved.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

from repo import ROOT, ConfigError

SKILL = ROOT / "plugins/ecu/skills/emu-black"
EMUPRO = ROOT / "plugins/ecu/skills/emu-pro"
SHARED = ("data-master", "can-modules", "can-io", "pmu-adu", "sensors")
BASES = ("help", "def", "menu", "enum", "logdef", "client")
VALID = [f"{b}{s}" for b in BASES for s in ("", "1", "2")] + ["dm", "pdf", "maps", "sample"]
KIND_RE = "|".join(sorted(VALID, key=len, reverse=True))
MARKER = re.compile(rf"\[({KIND_RE})[ \t]*:([^\[\]]*)\](?!\()")
MARKER_ANY = re.compile(rf"\[({KIND_RE})[ \t]*:([^\[\]]*)\]")
ANY_KIND = re.compile(r"\[(" + "|".join(BASES + ("dm", "pdf", "maps", "sample")) + r")(\d*)[ \t]*:")
PREFIX = re.compile(rf"\s*({KIND_RE})\s*:\s*")
LINE_START = re.compile(
    rf"^ {{0,3}}\[(?:(?:{KIND_RE})[ \t]*:[^\[\]]*|assumed(?:[ \t]*:[^\[\]]*)?|documented|measured)\]:")
PAGE = re.compile(r"^p(\d+)(?:\s*(?:-|\u2013|to)\s*p?(\d+))?$")
CLIENT_FILES = {"": "3_061", "2": "2_175", "1": "1_227"}
OPTION = {"": "--black3", "2": "--black2", "1": "--classic"}
FALLBACK_PDF = {
    "guide3": ["EMU_BLACK_V3_Software_Guide"], "migration": ["EMU_BLACK_Migration_Guide_to_V3_Software"],
    "manual-black": ["EMU_BLACK_manual"], "changelog3": ["EMU_BLACK_V3_changeLog"],
    "changelog2": ["EMU_BLACK_V2_changeLog_2_169"], "changelog1": ["EMU_Classic_changeLog"],
    "howto-trigger": ["How-to_Configure_Trigger_in_EMU_BLACK"], "howto-files": ["How-to_Prepare_Files_in_EMU_BLACK"],
    "wiring-black": ["Wiring_Diagram_Example_4_cylinders_EMU_BLACK"], "pinout-black": ["EMU_Black_pinout"],
    "pinout-classic": ["EMU_Classic_pinout"], "spec-black": ["EMU-Black"], "booklet": ["black_booklet"],
    "manual-classic": ["EMU_Classic_MANUAL_EN"], "can-classic": ["emuCanBusManual"], "dbw-module": ["dbwManual"],
    "dbw-en": ["dbw_en"], "mux-black": ["black_mux_wiringv1"], "mux-classic": ["classic_mux_wiringv1"],
    "adu-black": ["ADU_AN_emuBlack"], "adu-classic-can": ["ADU_AN_emuClassicCAN"],
    "adu-classic-serial": ["ADU_AN_emuClassicSerial"], "edl1": ["EDL1_Manual"], "edl1-sd": ["EDL_1_SD_Cards"],
    "bt-android": ["Bluetooth-CAN-BUS", "bluetooth-manual"], "pnp-r53": ["miniR53_pnp_manual"],
    "pnp-r53-old": ["manual_R53"], "pnp-nissan76": ["Nissan_76_Pin_Interconnector_"], "pnp-3sgte": ["manuaL_3sgte_II"],
    "pnp-abarth": ["manual_abarth500"], "pnp-aan": ["manual_AUDI_AAN_3B"], "pnp-evo": ["manual_evo4-8"],
    "pnp-sr20": ["manuaL_sr20det_EU"], "pnp-bub": ["BUB-Pinout-spreadsheet-v2"], "pnp-bfh": ["BFH-pinout-spreadsheet-v2"],
    "pnp-bam": ["BAM-pp-extension-plug-pinout"], "pnp-ext": ["Extension-wiring-pinout"],
    "comparison": ["emu_comparison_np_v2-2"], "catalogue": ["ECUMASTER_CATALOGUE_2026_WEB"],
    "datamaster": ["DataMasterManual"], "datamaster-changelog": ["DataMasterChangelog"],
    "datamaster-export": ["How-to_Automate_Log_Export_in_Data_Master"],
}


def squash(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def split_top(value: str, seps: str) -> list[str]:
    """Split on separators that are not inside parentheses."""
    parts, depth, current = [], 0, ""
    for char in value:
        depth += char == "("
        depth -= char == ")" and depth > 0
        if char in seps and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    return [*parts, current]


def blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match[0])


def mask_code(text: str) -> str:
    """Blank out fenced code and code spans, keeping every newline so line numbers stay."""
    out, fence = [], ""
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if fence:
            out.append(re.sub(r"[^\n]", " ", line))
            if stripped.startswith(fence) and not stripped[len(fence):].strip(" `~\r\n"):
                fence = ""
        elif re.match(r"(`{3,}|~{3,})", stripped) and len(line) - len(stripped) < 4:
            fence = re.match(r"`{3,}|~{3,}", stripped)[0]
            out.append(re.sub(r"[^\n]", " ", line))
        else:
            out.append(line)
    return re.sub(r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", blank, "".join(out), flags=re.S)


class Client:
    """One client program folder: Project and Log definitions, help."""

    def __init__(self, folder: Path, suffix: str):
        self.folder, self.suffix = folder, suffix
        version = CLIENT_FILES[suffix]
        self.project_file = folder / f"XML/Project/version{version}.xml"
        self.log_file = folder / f"XML/Log/version{version}.xml"
        for path in (self.project_file, self.log_file):
            if not path.is_file():
                raise ConfigError(f"{folder}: no {path.relative_to(folder)}")
        try:
            project, log = ET.parse(self.project_file).getroot(), ET.parse(self.log_file).getroot()
        except ET.ParseError as error:
            raise ConfigError(f"{folder}: {error}") from error
        memory = project.find("memorymap")
        self.symbols: set[str] = set()
        self.structs: set[str] = set()
        if memory is not None:
            for section in ("variables", "tables"):
                for part in memory.iter(section):
                    self.symbols |= {e.get("name", "") for e in part.iter("symbol")}
            self.structs = {e.get("name", "") for e in memory.iter("struct")}
        self.enums = {e.get("name", "") for root in (project, log) for e in root.iter()
                      if e.tag.lower() == "paramlist" and e.get("name")}
        self.logdefs = {e.get("name", "") for e in log.iter() if e.get("name")}
        self.menu = self._menu_paths(project.find("configuration"))
        self.help_dir = folder / ("Resources/Help/EN" if suffix == "" else "Help/EN")
        self._help_ids: dict[str, set[str] | None] = {}
        self._help_files: set[str] | None = None

    @staticmethod
    def _menu_paths(config: ET.Element | None) -> set[str]:
        nodes = {"item", "group", "paramblock", "param", "table", "wizard", "function"}
        paths: set[str] = set()

        def walk(element: ET.Element, chain: tuple[str, ...], top: bool) -> None:
            for child in element:
                if child.tag in nodes and child.get("name") is not None and (not top or child.tag == "item"):
                    here = (*chain, child.get("name", "").strip())
                    paths.add("/".join(here))
                    walk(child, here, False)
                elif child.tag not in nodes:
                    walk(child, chain, top)  # <rule> and similar wrappers do not add a level

        if config is not None:
            walk(config, (), True)
        return paths

    def help_files(self) -> set[str]:
        if self._help_files is None:
            self._help_files = {p.name for p in self.help_dir.iterdir()} if self.help_dir.is_dir() else set()
        return self._help_files

    def help_ids(self, name: str) -> set[str] | None:
        """Ids of <item> in the V3 help file `name`.xml; None when there is no such file."""
        if name not in self._help_ids:
            if f"{name}.xml" not in self.help_files():
                self._help_ids[name] = None
            else:
                try:
                    root = ET.parse(self.help_dir / f"{name}.xml").getroot()
                    self._help_ids[name] = {e.get("id", "") for e in root.iter("item") if e.get("id")}
                except ET.ParseError:
                    self._help_ids[name] = set()
        return self._help_ids[name]

    def html_anchors(self, name: str) -> set[str]:
        text = (self.help_dir / name).read_text("utf-8", "replace")
        return set(re.findall(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""", text))


def read_md(path: Path) -> str:
    """A Markdown file as UTF-8; ConfigError naming the file and the byte when it is not."""
    try:
        return path.read_text("utf-8")
    except UnicodeDecodeError as error:
        raise ConfigError(f"{path}: not UTF-8 (byte {error.start}: {error.reason})") from error


def pdf_keys(text: str) -> dict[str, list[str]]:
    """Key -> file stems named in the row of sources.md that starts with that key."""
    keys: dict[str, list[str]] = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        if len(cells) < 2:
            continue
        found = re.findall(r"`([a-z0-9][a-z0-9-]*)`", cells[0])
        if not found or re.sub(r"`[a-z0-9][a-z0-9-]*`|[\s,/]|\bor\b|\band\b", "", cells[0]):
            continue
        rest = " ".join(cells[1:])
        stems = [Path(unquote(t)).stem for t in re.findall(r"\]\(([^)\s]+)\)", rest)]
        stems += [Path(t).stem for t in re.findall(r"([\w.%()\-]+\.(?:pdf|zip))\b", rest, re.I)]
        for key in found:
            keys[key] = [s for s in dict.fromkeys(stems) if s]
    return keys


class Sources:
    def __init__(self, args: argparse.Namespace, skill: Path):
        self.clients: dict[str, Client | None] = {
            "": Client(args.black3, "") if args.black3 else None,
            "2": Client(args.black2, "2") if args.black2 else None,
            "1": Client(args.classic, "1") if args.classic else None,
        }
        self.datamaster: Path | None = args.datamaster
        self.pdf_pages: dict[str, int] | None = None
        if args.pdf:
            self.pdf_pages = {}
            for path in args.pdf.glob("*.txt"):
                parts = path.read_text("utf-8", "replace").split("\f")
                self.pdf_pages[squash(path.stem)] = len(parts) - (not parts[-1].strip())
        sources_md = skill / "references/sources.md"
        self.fallback = not sources_md.is_file()
        self.keys = dict(FALLBACK_PDF) if self.fallback else pdf_keys(read_md(sources_md))
        roots = [p for p in (args.maps, args.black3 / "Base maps" if args.black3 else None) if p]
        self.maps: set[str] | None = None
        if roots:
            self.maps = set()
            for root in roots:
                for path in root.rglob("*"):
                    self.maps |= {path.stem, path.name}
        self.samples: set[str] | None = None
        if args.samples:
            self.samples = {n for p in args.samples.rglob("*") if p.is_file() for n in (p.name, p.stem)}


class Outcome:
    """Result of one item: ok, skipped (the option that was not given) or an error text."""

    def __init__(self, error: str | None = None, skip: str | None = None):
        self.error, self.skip = error, skip


OK = Outcome()


def check_item(src: Sources, kind: str, item: str, state: dict) -> Outcome:
    suffix = kind[-1] if kind[-1] in "12" else ""
    base = kind[:-1] if suffix else kind
    label = {"": "V3", "2": "V2", "1": "Classic"}[suffix]
    if base == "pdf":
        return check_pdf(src, item, state)
    if base == "dm":
        if src.datamaster is None:
            return Outcome(skip="--datamaster")
        return OK if (src.datamaster / item).exists() else Outcome(f"no '{item}' under the Data Master folder")
    if base == "maps":
        if src.maps is None:
            return Outcome(skip="--maps")
        return OK if item in src.maps else Outcome(f"no base map or folder with the stem '{item}'")
    if base == "sample":
        if src.samples is None:
            return Outcome(skip="--samples")
        return OK if item in src.samples else Outcome(f"no sample file '{item}'")
    client = src.clients[suffix]
    if client is None:
        return Outcome(skip=OPTION[suffix])
    if base == "def":
        if item.startswith("struct "):
            name = item[7:].strip()
            return OK if name in client.structs else Outcome(f"no <struct name='{name}'> in {client.project_file.name}")
        return OK if item in client.symbols else Outcome(f"no variable or table symbol in {client.project_file.name}")
    if base == "menu":
        return OK if item in client.menu else Outcome(f"no menu path in {client.project_file.name}")
    if base == "enum":
        return OK if item in client.enums else Outcome(f"no paramlist in the {label} Project or Log definition")
    if base == "logdef":
        return OK if item in client.logdefs else Outcome(f"no element with that name in {client.log_file.name}")
    if base == "client":
        found = next(client.folder.glob(item), None) is not None if "*" in item else (client.folder / item).exists()
        return OK if found else Outcome(f"no file or folder in the {label} client folder")
    name, _, ident = item.partition("#")  # help
    name, ident = name.strip(), ident.strip()
    if suffix == "":
        ids = client.help_ids(name)
        if ids is None:
            return Outcome(f"no help file '{name}.xml'")
        return OK if not ident or ident in ids else Outcome(f"no help item id '{ident}' in {name}.xml")
    if name not in client.help_files():
        return Outcome(f"no {label} help file '{name}'")
    return OK if not ident or ident in client.html_anchors(name) else Outcome(f"no id or name '{ident}' in {name}")


def check_pdf(src: Sources, item: str, state: dict) -> Outcome:
    item = item.strip()
    if PAGE.match(item):
        key, pages = state.get("key"), item
        if key is None:
            return Outcome("page without a PDF key")
    else:
        key, _, pages = item.partition(" ")
        state["key"] = key
        pages = pages.strip()
    if key not in src.keys:
        return Outcome(f"unknown PDF key '{key}'" + ("" if src.fallback else " (no row in references/sources.md)"))
    if not pages:
        return OK
    match = PAGE.match(pages)
    if not match:
        return Outcome(f"cannot read page '{pages}' of '{key}'")
    low, high = int(match[1]), int(match[2] or match[1])
    if src.pdf_pages is None:
        return Outcome(skip="--pdf")
    stems = [squash(s) for s in src.keys[key] or FALLBACK_PDF.get(key, [])]
    files = [f for s in stems for f in src.pdf_pages if f == s]
    if not files and (src.fallback or not src.keys[key]):
        files = [f for s in stems for f in src.pdf_pages if f.startswith(s)]
    if not files:
        return Outcome(skip="no text file for the PDF key")
    total = max(src.pdf_pages[f] for f in files)
    if low < 1 or low > high or high > total:
        return Outcome(f"page out of range in '{key} {pages}' ({total} pages)")
    return OK


def split_items(kind: str, chunk: str, src: Sources) -> list[str]:
    """Items of one chunk. A menu path may contain commas: join pieces while the join is a known path."""
    pieces = [p.strip() for p in split_top(chunk, ",") if p.strip()]
    client = src.clients.get(kind[4:]) if kind.startswith("menu") else None
    if client is None:
        return pieces
    items, i = [], 0
    while i < len(pieces):
        j = next((j for j in range(len(pieces), i + 1, -1) if ", ".join(pieces[i:j]) in client.menu), i + 1)
        items.append(", ".join(pieces[i:j]))
        i = j
    return items


class FileResult:
    def __init__(self, name: str):
        self.name = name
        self.checked = self.failed = 0
        self.skipped: Counter[str] = Counter()
        self.failures: list[str] = []

    def fail(self, line: int, marker: str, reason: str) -> None:
        self.failed += 1
        self.failures.append(f"{self.name}:{line}: {marker}: {reason}")


def line_start_failures(res: FileResult, masked: str) -> None:
    for number, line in enumerate(masked.splitlines(), 1):
        if LINE_START.match(line):
            res.fail(number, line.strip()[:60], "line starts with a marker followed by a colon")


def check_text(name: str, text: str, src: Sources) -> FileResult:
    res = FileResult(name)
    masked = mask_code(text)
    line_start_failures(res, masked)
    valid_starts = {m.start() for m in MARKER_ANY.finditer(masked)}
    for match in ANY_KIND.finditer(masked):
        if match.start() not in valid_starts:
            res.fail(masked.count("\n", 0, match.start()) + 1, match[0] + "...]",
                     f"unknown marker kind '{match[1]}{match[2]}'")
    for match in MARKER.finditer(masked):
        line = masked.count("\n", 0, match.start()) + 1
        kind, state = match[1], {}
        for chunk in split_top(re.sub(r"\s*\n\s*", " ", match[2]), ";"):
            if prefix := PREFIX.match(chunk):
                kind, chunk, state = prefix[1], chunk[prefix.end():], {}
            items = split_items(kind, chunk.strip(), src)
            if not items:
                res.fail(line, f"[{kind}:]", "empty marker or empty item list")
            for item in items:
                item = item.strip("` ")
                outcome = check_item(src, kind, item, state)
                if outcome.error:
                    res.fail(line, f"[{kind}: {item}]", outcome.error)
                elif outcome.skip:
                    res.skipped[f"{kind} ({outcome.skip} not given)" if outcome.skip.startswith("--")
                                else f"{kind} ({outcome.skip})"] += 1
                else:
                    res.checked += 1
    return res


def check_shared(skill: Path, emupro: Path) -> list[FileResult]:
    folder = skill / "references"
    names = {f"shared-{n}.md" for n in SHARED} | {p.name for p in folder.glob("shared-*.md")}
    results = []
    for name in sorted(names):
        res = FileResult(f"references/{name}")
        ours, theirs = folder / name, emupro / "references" / name
        if not ours.is_file():
            res.fail(0, name, "missing")
        elif not theirs.is_file():
            res.fail(0, name, f"no emu-pro copy at {theirs}")
        elif ours.read_bytes() != theirs.read_bytes():
            res.fail(0, name, "not byte-identical to the emu-pro copy")
        else:
            res.checked = 1
        results.append(res)
    return results


def run(args: argparse.Namespace, skill: Path = SKILL, emupro: Path = EMUPRO) -> tuple[list[FileResult], str]:
    if not skill.is_dir():
        raise ConfigError(f"{skill}: no such skill folder")
    src = Sources(args, skill)
    files = [p for p in [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]
             if p.is_file() and p.name != "sources.md" and not p.name.startswith("shared-")]
    results = [check_text(str(p.relative_to(skill)), read_md(p), src) for p in files]
    sources_md = skill / "references/sources.md"
    if sources_md.is_file():  # its tables show the marker format: only the line-start rule applies
        res = FileResult("references/sources.md")
        line_start_failures(res, mask_code(read_md(sources_md)))
        results.append(res)
    return results + check_shared(skill, emupro), "built-in table" if src.fallback else "references/sources.md"


def render(results: list[FileResult], key_source: str) -> tuple[str, int]:
    lines: list[str] = []
    checked = skipped = failed = 0
    reasons: Counter[str] = Counter()
    for res in sorted(results, key=lambda r: r.name):
        count = sum(res.skipped.values())
        lines.append(f"{res.name}: checked {res.checked}, skipped {count}, failed {res.failed}")
        lines += [f"  {f}" for f in res.failures]
        checked, skipped, failed = checked + res.checked, skipped + count, failed + res.failed
        reasons.update(res.skipped)
    lines += [f"not checked: {reason}: {n}" for reason, n in sorted(reasons.items())]
    lines.append(f"total: checked {checked}, skipped {skipped}, failed {failed} (PDF keys from {key_source})")
    return "\n".join(lines), 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name, text in (("black3", "EMU Black V3 client program folder (holds XML and Resources)"),
                       ("black2", "EMU Black V2 client program folder (holds XML and Help)"),
                       ("classic", "EMU Classic client program folder (holds XML and Help)"),
                       ("pdf", "folder of PDFs as text made by pdftotext -layout"),
                       ("datamaster", "Data Master program folder, for [dm:]"),
                       ("maps", "folder searched recursively for base maps, for [maps:]"),
                       ("samples", "folder of sample logs, for [sample:]"),
                       ("skill", "skill folder to check (default: the emu-black skill of this repository)"),
                       ("emupro", "emu-pro skill folder holding the originals of references/shared-*.md")):
        parser.add_argument(f"--{name}", type=Path, help=text)
    args = parser.parse_args(argv)
    try:
        results, key_source = run(args, args.skill or SKILL, args.emupro or EMUPRO)
    except (ConfigError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    text, code = render(results, key_source)
    print(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
