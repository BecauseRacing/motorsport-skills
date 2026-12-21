#!/usr/bin/env python3
"""Read EMU Black client definition files and EMU Black / EMU Classic project files. Library.

One code path for three firmware lines of ECUMaster's EMU Black family:
  V3       EMU Black V3 software, projects .emub3, definitions version3_NNN.xml
  V2       EMU Black V2 software, projects .emub,  definitions version2_NNN.xml
  Classic  EMU / EMU Classic,     projects .emu,   definitions version0_NNN.xml and version1_NNN.xml

A client folder (--client DIR, may be repeated; or EMUBLACK_CLIENT with several folders joined by
os.pathsep) is a program folder that holds XML/Project (case is ignored: clients write XML/DBW and
XML/dbw). The program folder, its XML folder or XML/Project itself are accepted. Every
version*_*.xml under XML/Project (subfolders included: the V3 client ships V2/version2_174.xml)
and XML/Log of all given clients is indexed; the first client given wins when two hold the same
file name. Nothing is copied into the skill: names, option texts and scaling are read at run time.

Public API (other scripts import this module)
  DefsError, ProjectError, EncryptedError, ToolError   one-line errors (EncryptedError < ProjectError)
  find_client(path) -> Path                    normalise one --client value to the program folder
  clients_from_args(values) -> list[Path]      --client values, else $EMUBLACK_CLIENT (os.pathsep list)
  line_of_version("3.057") -> "V3"             "V3", "V2", "Classic" or "" (also line_of_suffix(path))
  version_key("3.057") -> "3_057"              definition file key; None for "1.0" and the like
  definition_index(clients, kind) -> {key: Path}   kind "Project" or "Log"
  list_versions(clients, kind="Project", line="") -> list[str]   "3.061" style, oldest first
  line_keys(clients, kind="Project", line="") -> list[str]       "3_061" style, oldest first (last = newest)
  pick_definition(clients, version, symbols=None, suffix="", kind="Project") -> (key, Path, notes)
                                               symbols: names or Project.shape() (used for "1.0"/"0.000")
  load_definition(path) -> Defs                one Project definition file (cached)
  defs_for(clients, project) -> (Defs | None, notes)   the definition of a project's version
  load_log_definition(path) -> LogDef          one Log definition file (cached)
  log_defs_for(clients, version, symbols=None, suffix="") -> (LogDef | None, notes)
  open_project(path) -> Project                .emub3 / .emub / .emu (plain XML); EncryptedError for
                                               the encrypted zip form (.members: zip member names) and
                                               anything that is not XML
  read_project_bytes(path), project_from_bytes(data, path)   open_project in two steps (read once)
  project_files(path) -> list[Path]            a project file, or the ones under a folder (no symlinked
                                               folders, at most MAX_PROJECT_FILES)
  Defs.symbol(name) -> Symbol | None           variable or table by exact name (the <memorymap> one when
                                               the menu tree defines it again: Defs.duplicates)
  Defs.find(pattern) -> list[Symbol]           exact name, display name or menu path; glob or substring
  Defs.paramlist_of(sym) -> Paramlist | None   the drop-down list bound to a variable
  Defs.option_text(sym, value) / Defs.option_value(sym, text)   drop-down text <-> number
  Paramlist.text(value), .value_of(text), .bits(value), .set_names(value), .bit_rule   bit-field lists (bitfield="1", log definitions):
                                               option N is bit 2^(N-1); documented or assumed per list
  Defs.refs(name) -> list[Ref]                 every place the menu tree shows a symbol (display name, path)
  Defs.rules_for(name) -> list[Rule]           <rule>s of the paramblocks that name the symbol
  Defs.rule_states(values) -> {name: (state, why)}   what the rules make of given file values
  Symbol.display(file_value) / Symbol.to_file(shown) / Symbol.file_range() / Symbol.default_values()
  LogChannel.display(raw) / display_alt(raw) / offset_settled   log scaling, both readings of offset
  LogDef.channels (frame order), LogDef.channel(name), LogDef.paramlists, LogDef.bitfields,
  LogDef.groups, LogDef.presets, frame_layout(channels) -> (fields, size)
  parse_hex_words(text, where) -> list[int]    table data ("-1E A 3E8 ")
  format_hex_word(value) -> str                the form the client writes ("-32", "3E8")
  read_xml(source, label) -> Element           tolerant vendor XML reader (no DTDs, size cap)
Shared by the command-line scripts
  die(msg), run_main(build_parser, argv), add_client_arg(parser), clients_of(args), clean(obj),
  fmt_number(v, decimals)

Format facts this reader relies on (checked on the base maps in ecumaster.com/base-maps and the
client folders 3.061, 2.175 and 1.227; "inferred" where no document says so):
  * A project is plain XML: <project version="3.057"> with <variables> (<symbol name value storage
    type>), <tables> (<symbol name storage width height data>), <userNames>, <userFunctions>.
  * Values in the project are "file values". displayed = file / divider; a negative divider
    multiplies (divider="-25" on dsgUpShiftTargetRpm: file 200 = 5000 rpm); divider 0 counts as 1.
    [inferred: VE, ignition, lambda, axis bins of the base maps are plausible only this way]
  * offset="-100" (or -40) on a project symbol does not enter the displayed value: the file already
    holds it, and the ECU byte is file - offset. overrunFuel holds -100 (= -100 %, full cut) in a
    ubyte, warmupTbl holds 0..57 (%), TPSScaleTbl 0 .. -100. min and max of the definition bound the ECU byte
    (file - offset); default is a file value (veTable default 400 at divider 10 = 40 %).
    [inferred: -100 cannot be stored in a ubyte, and with min/max on the file value the shipped
    overrunFuel -100 would be below min="0"]. The one symbol with an offset and a divider other
    than 1 is V2 boostTarget1/2 (divider -2, offset 50): shown as file x 2 (all-50 tables = 100
    kPa), the offset only shifts the bounds; not documented.
  * For a paramList symbol the option list decides what is valid, not min/max: several symbols
    declare max below their own highest option (oxygenSensorType max 1, a base map holds 2).
  * Log channels: displayed = raw / divider + offset (see LogChannel.display).
  * A variable of type "paramList" uses the <paramlist> named like the variable; "paramList:NAME"
    names the list. Every such binding in 1.227, 2.175 and 3.061 resolves.
  * storage "ubyte:N" (and "word:N") is a field of N bits: values 0 .. 2^N-1; the project writes
    storage="ubyte". "u12" holds 0..4095. "char" (definition string16/string32) holds text.
  * A negative divider multiplies: V2 dsgUpShiftTargetRpm 200 x 25 = 5000 rpm and
    dsgDownShiftTargetRpm 120 x 25 = 3000 rpm, V3 shift timeouts 200 x 2 = 400 ms, V3
    engineTorqueNm max 248 x 5 = 1240 Nm. maxEngineTrqNmINV (unit Nm-1, divider -10) is an
    inverse whose scaling no file settles; it is shown as file x 10 and flagged.
  * Duplicates: 3_061 defines 15 symbols a second time inside the menu tree (ewpCLT*, ewpEnable,
    downshiftPostshift*, gearShiftTorqueCutType, psOutputType, psXAPHighPower), some with another
    default, max or divider. The <memorymap> definition is used; Defs.alternates keeps the others.
  * A bool may carry a divider (cruiseControlEnable): it is shown as its state, not scaled.
  * A struct variable (storage="eTmpSensorCal") is written with value="0" only; the fields of the
    struct are not in the project file.
  * Table data is hexadecimal, negative values with a minus sign, X runs fastest: the first
    `width` words are row 0 (the first yBins value). [inferred: in every base map the VE table
    rises and the lambda target falls along each such row, i.e. with MAP]. Defaults in the
    definition: a list is hexadecimal (with or without defHex="1"), a single value is decimal
    unless defHex="1", and a single value fills every cell.
  * xBins / yBins name the axis tables (bins="1"); logdep names the log channel that moves on
    the axis.
  * Projects shipped as presets (XML/DBW) or old base maps carry version="1.0" or "0.000"; no
    definition file has those numbers. pick_definition chooses by symbol names and says so.
"""

from __future__ import annotations

import fnmatch
import io
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NoReturn, Optional, Sequence, Tuple

MAX_BYTES = 64 * 1024 * 1024
ENV = "EMUBLACK_CLIENT"
LINES = {"V3": (3,), "V2": (2,), "Classic": (0, 1)}
SUFFIX_LINE = {".emub3": "V3", ".emub": "V2", ".emu": "Classic"}
LINE_SUFFIX = {v: k for k, v in SUFFIX_LINE.items()}
LINE_NAMES = tuple(LINES)                       # ("V3", "V2", "Classic")
PROJECT_SUFFIXES = tuple(SUFFIX_LINE)           # (".emub3", ".emub", ".emu")
STORAGE_RANGE = {"ubyte": (0, 255), "sbyte": (-128, 127), "word": (0, 65535), "sword": (-32768, 32767),
                 "u12": (0, 4095), "dword": (0, 2**32 - 1), "sdword": (-2**31, 2**31 - 1)}
STORAGE_BYTES = {"ubyte": 1, "sbyte": 1, "word": 2, "sword": 2, "u12": 2, "dword": 4, "sdword": 4}
DEF_FILE = re.compile(r"version(\d+)_(\d+)\.xml$", re.IGNORECASE)


def name_match(text: str, pattern: str) -> bool:
    """One rule for every name filter: a glob when the pattern holds * ? or [, else a case-insensitive
    substring; a glob that matches nothing falls back to the substring; '|' separates alternatives."""
    t = text.lower()
    for p in (a.strip() for a in pattern.lower().split("|")):
        if p and ((any(ch in p for ch in "*?[") and fnmatch.fnmatchcase(t, p)) or p in t):
            return True
    return False


class DefsError(ValueError):
    """A client folder or definition file is not usable."""


class ProjectError(ValueError):
    """A project file cannot be read."""


class EncryptedError(ProjectError):
    """The project is encrypted. This reader never decrypts. members: the zip member names (empty
    when the file is not a zip)."""

    def __init__(self, msg: str, members: Sequence[str] = ()):
        super().__init__(msg)
        self.members = list(members)


class ToolError(Exception):
    """Bad command-line input; run_main() prints it as one line and returns 2."""


def die(msg: str) -> NoReturn:
    raise ToolError(msg)


# --------------------------------------------------------------------------- small helpers


def number(text) -> Optional[float]:
    try:
        v = float(str(text).strip())
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def integer(text) -> Optional[int]:
    v = number(text)
    return int(v) if v is not None and v == int(v) else None


def fmt_number(v: float, decimals: Optional[int] = None) -> str:
    if decimals is not None:
        text = f"{v:.{max(decimals, 0)}f}"
    else:
        text = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") or re.fullmatch(r"-0\.?0*", text) else text


def parse_hex_words(text: str, where: str, error: type = ProjectError) -> List[int]:
    """'-1E A 3E8 ' -> [-30, 10, 1000]. Any other token is an error naming it."""
    out = []
    for token in (text or "").split():
        try:
            out.append(int(token, 16))
        except ValueError:
            raise error(f"{where}: '{token}' is not a hexadecimal number") from None
    return out


def format_hex_word(value: int) -> str:
    """The form the client writes in table data: upper-case hex, '-' for negative, no padding."""
    return f"-{-value:X}" if value < 0 else f"{value:X}"


def ci_child(folder: Path, name: str) -> Optional[Path]:
    """The child of folder whose name equals name, case ignored."""
    exact = folder / name
    if exact.exists():
        return exact
    try:
        for child in folder.iterdir():
            if child.name.lower() == name.lower():
                return child
    except OSError:
        return None
    return None


def ci_path(folder: Path, *parts: str) -> Optional[Path]:
    p: Optional[Path] = folder
    for part in parts:
        p = ci_child(p, part) if p is not None else None
    return p


def read_xml(source, label: str = "", error: type = DefsError) -> ET.Element:
    """Parse vendor XML: BOM, XML declaration, no DTDs, size cap. A stray '&' or '<' in attribute
    text is escaped and parsing retried once."""
    if isinstance(source, (str, Path)):
        label = label or str(source)
        try:
            raw = Path(source).read_bytes()
        except OSError as e:
            raise error(f"{label}: {e.strerror or e}") from e
    else:
        raw = bytes(source)
    if len(raw) > MAX_BYTES:
        raise error(f"{label}: larger than {MAX_BYTES // 2**20} MB")
    if b"<!DOCTYPE" in raw[:4096] or b"<!ENTITY" in raw:
        raise error(f"{label}: DTDs are not accepted")
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    text = re.sub(r"^\s*<\?xml.*?\?>", "", text, count=1, flags=re.DOTALL)
    try:
        return ET.fromstring(text)
    except ET.ParseError as first:
        repaired = re.sub(r"&(?!(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]\w*);)", "&amp;", text)
        repaired = re.sub(r'="([^"]*)"', lambda m: '="' + m.group(1).replace("<", "&lt;") + '"', repaired)
        try:
            return ET.fromstring(repaired)
        except ET.ParseError:
            raise error(f"{label}: not well-formed XML ({first})") from first


# --------------------------------------------------------------------------- versions and clients


def line_of_version(version: str) -> str:
    m = re.fullmatch(r"\s*(\d+)\.\d+\s*", version or "")
    if not m:
        return ""
    major = int(m.group(1))
    return next((line for line, majors in LINES.items() if major in majors), "")


def line_of_suffix(path) -> str:
    """Line of a file name or of a bare suffix such as '.emub' (Path('.emub').suffix is '')."""
    text = str(path).lower()
    return SUFFIX_LINE.get(text) or SUFFIX_LINE.get(Path(text).suffix, "")


def version_key(version: str) -> Optional[str]:
    """'3.057' -> '3_057'. None for placeholders such as '1.0' and '0.000' (no definition file has
    them) and for anything that is not major.minor with three digits."""
    m = re.fullmatch(r"\s*(\d+)\.(\d{3})\s*", version or "")
    if not m or (int(m.group(1)) == 0 and int(m.group(2)) == 0):
        return None
    return f"{int(m.group(1))}_{m.group(2)}"


def key_version(key: str) -> str:
    major, _, minor = key.partition("_")
    return f"{major}.{minor}"


def key_tuple(key: str) -> Tuple[int, int]:
    major, _, minor = key.partition("_")
    return int(major), int(minor)


def key_line(key: str) -> str:
    return line_of_version(key_version(key))


def find_client(path) -> Path:
    """The program folder for a --client value: the folder holding XML/Project, its XML folder, or
    XML/Project itself (case ignored)."""
    p = Path(path).expanduser()
    if not p.is_dir():
        raise DefsError(f"{path}: no such folder")
    candidates = [p]
    if p.name.lower() == "xml":
        candidates.append(p.parent)
    if p.name.lower() == "project" and p.parent.name.lower() == "xml":
        candidates.append(p.parent.parent)
    for c in candidates:
        project = ci_path(c, "XML", "Project")
        if project is not None and project.is_dir():
            return c
    raise DefsError(f"{path}: no XML/Project folder here; give the EMU Black or EMU Classic client "
                    f"program folder")


def clients_from_args(values: Optional[Sequence[str]]) -> List[Path]:
    """--client values (each may itself hold several folders joined by os.pathsep), else the
    folders in $EMUBLACK_CLIENT. Duplicates are dropped, order kept."""
    raw: List[str] = []
    for v in values or []:
        raw += [x for x in str(v).split(os.pathsep) if x.strip()]
    if not raw:
        raw = [x for x in os.environ.get(ENV, "").split(os.pathsep) if x.strip()]
    out: List[Path] = []
    for v in raw:
        c = find_client(v)
        if c.resolve() not in [o.resolve() for o in out]:
            out.append(c)
    return out


_INDEX: Dict[Tuple[str, Tuple[str, ...]], Dict[str, Path]] = {}


def definition_index(clients: Sequence[Path], kind: str = "Project") -> Dict[str, Path]:
    """{key: file} of every version*_*.xml under XML/<kind> of the clients (subfolders included).
    The first client given wins for a key that several hold."""
    cache_key = (kind, tuple(str(c) for c in clients))
    if cache_key in _INDEX:
        return _INDEX[cache_key]
    out: Dict[str, Path] = {}
    for c in clients:
        folder = ci_path(c, "XML", kind)
        if folder is None or not folder.is_dir():
            continue
        for f in sorted(folder.rglob("*")):
            m = DEF_FILE.fullmatch(f.name)
            if m and f.is_file():
                out.setdefault(f"{int(m.group(1))}_{m.group(2)}", f)
    _INDEX[cache_key] = out
    return out


def line_keys(clients: Sequence[Path], kind: str = "Project", line: str = "") -> List[str]:
    """Definition keys of a line ('' = every line), oldest first: the last is the newest."""
    return [k for k in sorted(definition_index(clients, kind), key=key_tuple) if not line or key_line(k) == line]


def list_versions(clients: Sequence[Path], kind: str = "Project", line: str = "") -> List[str]:
    return [key_version(k) for k in line_keys(clients, kind, line)]


SYMBOL_RX = re.compile(rb'<symbol\s[^>]*>')
NAME_RX = re.compile(rb'\bname\s*=\s*"([^"]*)"')
SIZE_RX = re.compile(rb'\b(width|height)\s*=\s*"\s*(\d+)\s*"')


def _scan(raw: bytes) -> Dict[str, Optional[Tuple[int, int]]]:
    """{name: (width, height) for tables, None for variables} of the <symbol> tags in text."""
    out: Dict[str, Optional[Tuple[int, int]]] = {}
    for m in SYMBOL_RX.finditer(raw):
        tag = m.group(0)
        n = NAME_RX.search(tag)
        if not n:
            continue
        size = dict(SIZE_RX.findall(tag))
        name = n.group(1).decode("latin-1")
        if name not in out:
            out[name] = (int(size[b"width"]), int(size.get(b"height", b"1"))) if b"width" in size else None
    return out


_NAMES: Dict[Path, Dict[str, Optional[Tuple[int, int]]]] = {}


def _symbol_names(path: Path) -> Dict[str, Optional[Tuple[int, int]]]:
    """Variables and tables of a definition file (struct fields left out), by a fast text scan."""
    if path in _NAMES:
        return _NAMES[path]
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise DefsError(f"{path}: {e.strerror or e}") from e
    raw = re.sub(rb"<structures>.*?</structures>", b"", raw, flags=re.DOTALL)
    raw = re.sub(rb"<!--.*?-->", b"", raw, flags=re.DOTALL)
    _NAMES[path] = _scan(raw)
    return _NAMES[path]


def ranges_text(keys: Iterable[str]) -> str:
    """['2_108', '2_109', '2_175'] -> '2.108 to 2.109, 2.175' (runs of consecutive versions)."""
    out: List[str] = []
    run: List[Tuple[int, int]] = []
    for t in sorted({key_tuple(k) for k in keys}) + [(-1, -1)]:
        if run and (t[0] != run[-1][0] or t[1] != run[-1][1] + 1):
            a, b = run[0], run[-1]
            out.append(f"{a[0]}.{a[1]:03d}" + (f" to {b[0]}.{b[1]:03d}" if b != a else ""))
            run = []
        run.append(t)
    return ", ".join(out)


def guess_by_symbols(index: Dict[str, Path], symbols, line: str = "") -> Tuple[str, str]:
    """(key, note) of the definition that fits the project best: most project names known, then
    most tables of the same width and height; among those that fit equally well, the fewest
    definition names the project lacks, then the newest. symbols: names, or {name: (width,
    height) or None} as Project.shape() gives. A partial file (a preset with a few symbols) fits
    many definitions; then the newest of the equal fits is taken. The note names every
    definition that fits equally well and the one used."""
    shape = dict(symbols) if isinstance(symbols, dict) else {n: None for n in symbols}
    wanted = set(shape)
    keys = [k for k in index if not line or key_line(k) == line] or list(index)
    if not wanted or not keys:
        key = max(keys, key=key_tuple)
        return key, f"no symbols to compare; using the newest definition {index[key].name}"
    scored = []
    for k in keys:
        names = _symbol_names(index[k])
        known = len(wanted & set(names))
        sizes = sum(1 for n, s in shape.items() if s is not None and names.get(n) == s)
        scored.append((known, sizes, -len(set(names) - wanted), key_tuple(k), k))
    scored.sort(reverse=True)
    top = [s for s in scored if s[:2] == scored[0][:2]]
    partial = len(wanted) < 0.5 * min(len(_symbol_names(index[s[4]])) for s in top)
    same = [s[4] for s in top if partial or s[2] == top[0][2]]
    pick = max(same, key=key_tuple)
    known, sizes = top[0][0], top[0][1]
    equal = (f"{len(top)} definition(s) fit equally well ({known} of {len(wanted)} project symbols known, {sizes} "
             f"table sizes match): {ranges_text(s[4] for s in top)}")
    if partial:
        how = f"a partial file ({len(wanted)} symbols); {equal}; used the newest, {index[pick].name}"
    elif len(same) < len(top):
        how = (f"{equal}; of those, {ranges_text(same)} define(s) the fewest symbols the file lacks; used "
               f"{index[pick].name}" + (" (the newest of them)" if len(same) > 1 else ""))
    else:
        how = f"{equal}; used {index[pick].name}" + (" (the newest)" if len(top) > 1 else "")
    return pick, f"{how}. This is a guess: names and scaling may be off"


def pick_definition(clients: Sequence[Path], version: str, symbols=None,
                    suffix: str = "", kind: str = "Project") -> Tuple[str, Path, List[str]]:
    """(key, file, notes) for a project version. The exact file when it exists. A real version
    without its file: the nearest version of the same line (a note says which and that names may
    be off). A placeholder version ('1.0', '0.000', missing): chosen by symbol names when symbols
    are given, else the newest file of the line the suffix implies."""
    index = definition_index(clients, kind)
    if not index:
        raise DefsError(f"no version*_*.xml under XML/{kind} of " + ", ".join(str(c) for c in clients))
    key = version_key(version)
    if key and key in index:
        return key, index[key], []
    line = line_of_version(version) if key else ""
    line = line or line_of_suffix(suffix)
    if key:
        same = [k for k in index if key_line(k) == line]
        if same:
            want = key_tuple(key)
            pick = min(same, key=lambda k: (abs(key_tuple(k)[0] * 1000 + key_tuple(k)[1] - want[0] * 1000 - want[1]),
                                            key_tuple(k)))
            return pick, index[pick], [f"no {kind} definition for version {version} ({'version' + key}.xml) in the "
                                       f"client folders; using the nearest of the same line, {index[pick].name}: "
                                       f"names, options and scaling may be off"]
        raise DefsError(f"no {kind} definition of the {line or 'same'} line for version {version}; the client "
                        f"folders hold " + (", ".join(sorted({key_line(k) for k in index})) or "none"))
    what = f"version=\"{version}\"" if version else "no version attribute"
    if symbols is not None and kind == "Project":
        pick, note = guess_by_symbols(index, symbols, line)
        return pick, index[pick], [f"{what} matches no definition file; by symbol names and table sizes: {note}"]
    keys = [k for k in index if not line or key_line(k) == line] or list(index)
    pick = max(keys, key=key_tuple)
    return pick, index[pick], [f"{what} matches no {kind} definition file; using {index[pick].name}, the newest "
                               f"{'of the ' + line + ' line' if line else 'found'}. This is a guess"]


# --------------------------------------------------------------------------- definitions


@dataclass
class Option:
    value: int
    name: str
    init_mask: str = ""


# Masks the V3 help prints (Functions.xml, items Fn 1..12) that the V3 Log list of the same name lacks:
# Trigger error 'CAM SYNC ERROR **4**', 'CAM SYNC ERROR, TOOTH OUT OF RANGE **8**'; Check engine 'DSG **4096**'.
# Applied to V3 Log definitions only (V2 and Classic ignError is a plain list; their checkEngine has DSG or not).
HELP_ONLY_BITS = {"ignError": {4: "CAM SYNC ERROR", 8: "CAM SYNC ERROR, TOOTH OUT OF RANGE"},
                  "checkEngine": {4096: "DSG"}}

# Bit-field lists whose masks the V3 help prints (Resources/Help/EN/Functions.xml, items Fn 1..12:
# "Fuel cut source 1 Bitfield: TC 1, Idle 2, LC 4, Rev limiter 8 ..."): option N is bit 2^(N-1).
HELP_BITFIELDS = frozenset({
    "injCutSrc", "injCutSrc2", "sparkCutSrc", "engineProtection", "checkEngine", "injOutputs", "auxOutputs",
    "ignError", "knockCylindersBits", "paddleShiftStates", "paddleHoldSwitches", "dbwHWState", "dbwOverride",
    "activeTimers"})


UNKNOWN_BITS = "unknown bits 0x"
PER_HELP = " (per help, not in the definition)"


def option_mask(option: int) -> int:
    """Mask of option N (N > 0) of a bit-field list: bit 2^(N-1)."""
    return 1 << (option - 1)


@dataclass
class Paramlist:
    name: str
    options: List[Option]
    export: str = ""
    bitfield: bool = False          # <paramlist bitfield="1">: a value can hold several options
    help_bits: Dict[int, str] = field(default_factory=dict)   # masks the V3 help prints, not in the list

    def text(self, value: int) -> Optional[str]:
        """Option text of a number; for a bit-field list the names of the set bits joined by ' + '
        (see set_names), and for 0 the list's option 0 or 'none set'."""
        if self.bitfield:
            if value == 0:
                zero = next((o.name for o in self.options if o.value == 0), None)
                return zero if zero is not None else "none set"
            return " + ".join(self.set_names(value))
        o = next((o for o in self.options if o.value == value), None)
        return o.name if o else None

    def set_names(self, value: int) -> List[str]:
        """Names of the set bits (bits), then 'unknown bits 0x..' for set bits no option names."""
        names, rest = self.bits(value)
        return names + ([f"{UNKNOWN_BITS}{rest:X}"] if rest else [])

    def bits(self, value: int) -> Tuple[List[str], int]:
        """(names of the set bits, set bits no option names). Option N is bit 2^(N-1): printed by
        the V3 help for the lists in HELP_BITFIELDS, assumed by analogy for the others (see
        bit_rule). Masks only the help prints (help_bits) are named '... (per help, not in the
        definition)'. Each list has its own masks: the same cause has other masks in other lists
        (Overrun is 8192 in injCutSrc, 512 in sparkCutSrc)."""
        names, known = [], 0
        for o in self.options:
            if o.value > 0 and o.name.strip():     # blank names (V2 miscFlags) count as unknown bits
                mask = option_mask(o.value)
                known |= mask
                if value & mask:
                    names.append(o.name)
        for mask, text in sorted(self.help_bits.items()):
            if value & mask & ~known:
                names.append(f"{text}{PER_HELP}")
                known |= mask
        return names, value & ~known

    def value_of(self, text: str) -> Optional[int]:
        """Number of a bit-field text, the reverse of text(): one option, or set_names parts joined
        by ' + ' (also , ; | when typed by hand)."""
        v = self.lookup(text)
        if v is not None:
            if v < 0:
                return None
            return option_mask(v) if v else 0
        if " ".join(text.split()).lower() == "none set":
            return 0
        # '+' first: it is what text() joins with, and some option names hold a comma.
        for sep in (r"\+", r"[,;|+]"):
            parts = [p.strip() for p in re.split(sep, text) if p.strip()]
            masks = [self._part_mask(p) for p in parts]
            if parts and all(m is not None for m in masks):
                total = 0
                for m in masks:
                    total |= m
                return total
        return None

    def _part_mask(self, part: str) -> Optional[int]:
        """Mask of one set_names part: an option, a help-only mask, or 'unknown bits 0x..'."""
        v = self.lookup(part)
        if v is not None:
            return option_mask(v) if v > 0 else None
        if part.startswith(UNKNOWN_BITS):
            try:
                return int(part[len(UNKNOWN_BITS):], 16) or None
            except ValueError:
                return None
        if part.endswith(PER_HELP):
            hits = [m for m, t in self.help_bits.items() if t == part[:-len(PER_HELP)]]
            return hits[0] if len(hits) == 1 else None
        return None

    @property
    def bit_rule(self) -> str:
        if not self.bitfield:
            return ""
        return ("documented (V3 help, Functions: option N = bit 2^(N-1))" if self.name in HELP_BITFIELDS
                else "assumed by analogy with the lists the V3 help prints (option N = bit 2^(N-1))")

    def values(self) -> List[int]:
        return [o.value for o in self.options]

    def lookup(self, text: str) -> Optional[int]:
        """Option number of a text: exact, then case and blanks ignored."""
        for o in self.options:
            if o.name == text:
                return o.value
        squash = " ".join(text.split()).lower()
        hits = [o.value for o in self.options if " ".join(o.name.split()).lower() == squash]
        return hits[0] if len(set(hits)) == 1 else None


@dataclass
class Symbol:
    """A <symbol> of the definition: a variable, a table or a struct field."""
    name: str
    kind: str                       # "variable", "table", "field"
    storage: str                    # as written: "ubyte:1", "u12", "eTmpSensorCal", "string16"
    type: str = ""                  # "value", "bool", "paramList", "paramList:NAME", "struct", "" (tables)
    divider: float = 1.0            # as written; see scale
    offset: float = 0.0
    unit: str = ""
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    default: str = ""
    def_hex: bool = False
    width: int = 0
    height: int = 0
    xbins: str = ""
    ybins: str = ""
    is_bins: bool = False
    logdep: str = ""
    radix: int = 10
    prec: Optional[int] = None
    init_mask: str = ""
    desc: str = ""
    struct: str = ""                # owner struct of a field
    attrs: Dict[str, str] = field(default_factory=dict)

    @property
    def base(self) -> str:
        """Storage without the bit count: 'ubyte:3' -> 'ubyte'."""
        return self.storage.split(":", 1)[0].strip()

    @property
    def bits(self) -> Optional[int]:
        _, _, b = self.storage.partition(":")
        return integer(b) if b else None

    @property
    def is_text(self) -> bool:
        return self.base.startswith("string") or self.base == "char"

    @property
    def is_struct(self) -> bool:
        return self.type == "struct"

    @property
    def paramlist_name(self) -> str:
        if not self.type.startswith("paramList"):
            return ""
        _, _, named = self.type.partition(":")
        return named.strip() or self.name

    @property
    def cells(self) -> int:
        return max(self.width, 1) * max(self.height, 1) if self.kind == "table" else 1

    def scale(self) -> Tuple[str, float]:
        """('div', d) or ('mul', m): displayed = file / d, or file * m for a negative divider."""
        d = self.divider
        if d < 0:
            return "mul", -d
        return "div", d if d > 0 else 1.0

    def display(self, file_value: float) -> float:
        how, k = self.scale()
        return file_value * k if how == "mul" else file_value / k

    def to_file_exact(self, shown: float) -> float:
        how, k = self.scale()
        return shown / k if how == "mul" else shown * k

    def to_file(self, shown: float) -> Tuple[int, float]:
        """(file integer, displayed value it gives back)."""
        f = int(round(self.to_file_exact(shown)))
        return f, self.display(f)

    def step(self) -> float:
        how, k = self.scale()
        return k if how == "mul" else 1.0 / k

    def decimals(self) -> int:
        if self.prec is not None:
            return max(self.prec, 0)
        how, k = self.scale()
        if how == "mul" or k <= 1:
            return 0
        return max(1, min(6, math.ceil(math.log10(k) - 1e-9)))

    def file_for(self, shown: float) -> Optional[int]:
        """File integer of a displayed value: an exact step, or the value as the scripts print the
        nearest one (decimals()); None when it is neither."""
        f, back = self.to_file(shown)
        if abs(back - shown) <= self.step() * 1e-6 + 1e-9:
            return f
        if abs(float(fmt_number(back, self.decimals())) - shown) <= 1e-9 * max(1.0, abs(shown)):
            return f
        return None

    def text_of(self, file_value: int) -> str:
        """Displayed value with enough digits that file_for() gives the file value back."""
        if self.radix == 16:
            return f"0x{file_value:X}" if file_value >= 0 else f"-0x{-file_value:X}"
        for digits in range(self.decimals(), 10):
            t = fmt_number(self.display(file_value), digits)
            if self.file_for(float(t)) == file_value:
                return t
        return fmt_number(self.display(file_value))

    def storage_range(self) -> Optional[Tuple[int, int]]:
        """Range of the ECU value (file - offset) the storage can hold; None for text and structs."""
        if self.bits:
            return 0, (1 << self.bits) - 1
        return STORAGE_RANGE.get(self.base)

    def _readings(self) -> Optional[Tuple[Tuple[int, int], Tuple[int, int], bool, bool]]:
        """(reading A, reading B, A fits the storage, B fits the storage) of min/max as file values.
        A: min/max bound the ECU value file - offset (the base maps support it: overrunFuel -100 in
        a ubyte with offset -100). B: min/max bound the file value itself. Both are cut to what the
        storage holds."""
        st = self.storage_range()
        lo = self.minimum if self.minimum is not None else (st[0] if st else None)
        hi = self.maximum if self.maximum is not None else (st[1] if st else None)
        if lo is None or hi is None:
            return None
        off = self.offset or 0
        if st:
            a = (max(lo, st[0]) + off, min(hi, st[1]) + off)
            b = (max(lo, st[0] + off), min(hi, st[1] + off))
            a_fits = st[0] <= lo and hi <= st[1]
            b_fits = st[0] + off <= lo and hi <= st[1] + off
        else:
            a, b, a_fits, b_fits = (lo + off, hi + off), (lo, hi), True, True
        return ((int(math.ceil(a[0])), int(math.floor(a[1]))), (int(math.ceil(b[0])), int(math.floor(b[1]))),
                a_fits, b_fits)

    def bounds_uncertain(self) -> str:
        """'' when min/max read one way; else why the bound is uncertain. With an offset the two
        readings differ; A is used unless the declared min/max do not fit the storage under A (V3
        customTemperatureFailSafe1: ubyte, offset -40, min -40, max 250 fits neither reading)."""
        r = self._readings()
        if r is None or not self.offset:
            return ""
        a, b, a_fits, b_fits = r
        if a == b or a_fits:
            return ""
        return (f"bounds uncertain: min {fmt_number(self.minimum or 0)} / max {fmt_number(self.maximum or 0)} with offset "
                f"{fmt_number(self.offset)} give file values {a[0]}..{a[1]} if they bound file - offset, {b[0]}..{b[1]} "
                f"if they bound the file value" + ("" if b_fits else "; neither reading fits the storage") +
                "; the wider range is used")

    def file_range(self) -> Optional[Tuple[int, int]]:
        """Allowed file values: min/max of the definition (read as bounds of file - offset), cut to
        what the storage holds, shifted by offset. Where bounds_uncertain() says so, the union of
        both readings, so that no value is refused for one reading. None when nothing is known."""
        r = self._readings()
        if r is None:
            return None
        a, b, _, _ = r
        if self.bounds_uncertain():
            return min(a[0], b[0]), max(a[1], b[1])
        return a

    def default_values(self) -> List[int]:
        """Default as file values: one value, or one per cell for a table (a single value fills
        every cell). A list of several values is hexadecimal whether defHex="1" is set or not; a
        single value is decimal unless defHex="1". [inferred: tpsBinsAirCharge, no defHex,
        "0 5 10 20 30 40 50 64" ends at 100 % only as hex and the base maps hold the same words;
        lambdaTable "100" = 1.00 at divider 100; flexFuelRPMLimit defHex "3e80" = 16000 rpm].
        [] when the text cannot be read."""
        tokens = (self.default or "").split()
        if not tokens:
            return []
        as_hex = self.def_hex or len(tokens) > 1
        out = []
        for token in tokens:
            try:
                out.append(int(token, 16) if as_hex else int(round(float(token))))
            except (ValueError, OverflowError):
                return []
        if self.kind == "table" and len(out) == 1 and self.cells > 1:
            out = out * self.cells
        return out


@dataclass
class Ref:
    """One place the menu tree (<configuration>) shows a symbol."""
    name: str                       # display name
    path: Tuple[str, ...]           # item / group / paramblock names above it
    tag: str                        # "param" or "table"
    block: int = -1                 # index into Defs.blocks of the paramblock it sits in
    init_mask: str = ""
    attrs: Dict[str, str] = field(default_factory=dict)

    @property
    def menu(self) -> str:
        return " / ".join(self.path)

    @property
    def full(self) -> str:
        return " / ".join(self.path + (self.name,))


@dataclass
class Rule:
    """<rule arg1 cond1 arg2 action atrgtN> of a paramblock. Names are display names in it."""
    block: int
    arg1: str
    cond: str
    arg2: str
    action: str
    targets: List[str]

    def text(self) -> str:
        arg2 = "" if not self.arg2 else f" {self.arg2}" if number(self.arg2) is not None else f" '{self.arg2}'"
        return f"'{self.arg1}' {self.cond}{arg2} -> {self.action} {', '.join(repr(t) for t in self.targets)}".strip()


@dataclass
class Block:
    path: Tuple[str, ...]
    params: Dict[str, str]          # display name -> symbol name
    rules: List[Rule] = field(default_factory=list)


@dataclass
class Wizard:
    name: str
    path: Tuple[str, ...]
    window: str
    params: List[str]


class Defs:
    """One Project definition file (version*_*.xml)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        m = DEF_FILE.fullmatch(self.path.name)
        self.key = f"{int(m.group(1))}_{m.group(2)}" if m else ""
        self.version = key_version(self.key) if self.key else ""
        self.line = key_line(self.key) if self.key else ""
        root = read_xml(self.path)
        mm = root.find("memorymap")
        if root.tag != "project" or mm is None:
            raise DefsError(f"{self.path}: not an EMU Black project definition (no <memorymap>)")
        self.symbols: Dict[str, Symbol] = {}
        self.structs: Dict[str, List[Symbol]] = {}
        self.paramlists: Dict[str, Paramlist] = {}
        self.descriptions: List[Tuple[str, Dict[str, str], List[Tuple[str, str]]]] = []
        self.duplicates: Dict[str, List[str]] = {}   # name -> attributes a second definition changes
        self.alternates: Dict[str, List[Symbol]] = {}  # name -> the later definitions of a duplicate
        for s in mm.iter("struct"):
            self.structs[s.get("name", "")] = [self._symbol(x, "field", s.get("name", "")) for x in s.iter("symbol")]
        tables = mm.find("tables")
        for s in (tables.iter("symbol") if tables is not None else []):
            self._add(self._symbol(s, "table"))
        variables = mm.find("variables")
        previous = ""
        for e in (list(variables) if variables is not None else []):
            if e.tag == "symbol":
                self._add(self._symbol(e, "variable"))
            elif e.tag == "paramlist":
                self._paramlist(e)
                previous = e.get("name", "")
            elif e.tag == "description":
                self.descriptions.append((previous, {k: v for k, v in e.attrib.items()},
                                          [(x.get("name", ""), x.get("userName", "")) for x in e]))
        for p in root.iter("paramlist"):  # lists outside <variables>, if any
            if p.get("name", "") not in self.paramlists:
                self._paramlist(p)
        self.refs: Dict[str, List[Ref]] = {}
        self.blocks: List[Block] = []
        self.wizards: List[Wizard] = []
        conf = root.find("configuration")
        if conf is not None:
            self._walk(conf, ())
        self._by_display: Optional[Dict[str, List[str]]] = None

    # ----------------------------------------------------------------- parsing

    def _symbol(self, e: ET.Element, kind: str, struct: str = "") -> Symbol:
        a = {k: (v or "").strip() for k, v in e.attrib.items()}
        div = number(a.get("divider"))
        return Symbol(
            name=a.get("name", ""), kind=kind, storage=a.get("storage", ""), type=a.get("type", ""),
            divider=div if div is not None else 1.0, offset=number(a.get("offset")) or 0.0,
            unit=a.get("unit", ""), minimum=number(a.get("min")), maximum=number(a.get("max")),
            default=a.get("default", ""), def_hex=a.get("defHex") == "1",
            width=integer(a.get("width")) or 0, height=integer(a.get("height")) or (1 if kind == "table" else 0),
            xbins=a.get("xBins", ""), ybins=a.get("yBins", ""), is_bins=a.get("bins") == "1",
            logdep=a.get("logdep", ""), radix=integer(a.get("radix")) or 10, prec=integer(a.get("prec")),
            init_mask=a.get("initMask", ""), desc=a.get("desc", ""),
            struct=struct, attrs=a)

    def _add(self, s: Symbol) -> None:
        if not s.name:
            return
        if s.name in self.symbols:
            first = self.symbols[s.name].attrs
            self.duplicates[s.name] = sorted(k for k in set(first) | set(s.attrs) if first.get(k) != s.attrs.get(k))
            self.alternates.setdefault(s.name, []).append(s)
            return
        self.symbols[s.name] = s

    def _paramlist(self, e: ET.Element) -> None:
        name = e.get("name", "")
        opts = []
        for x in e:
            v = integer(x.get("value"))
            if x.tag == "list" and v is not None:
                opts.append(Option(v, (x.get("name") or "").strip(), x.get("initMask", "")))
        if name and name not in self.paramlists:
            self.paramlists[name] = Paramlist(name, opts, e.get("export", ""), e.get("bitfield") == "1")

    def _walk(self, e: ET.Element, path: Tuple[str, ...], block: int = -1) -> None:
        for c in e:
            tag = c.tag
            if tag in ("item", "group"):
                self._walk(c, path + ((c.get("name") or "").strip(),), block)
            elif tag == "paramblock":
                b = len(self.blocks)
                self.blocks.append(Block(path + ((c.get("name") or "").strip(),), {}))
                self._walk(c, self.blocks[b].path, b)
            elif tag in ("param", "table"):
                var = (c.get("variable") or "").strip()
                name = (c.get("name") or "").strip()
                ref = Ref(name, path, tag, block, c.get("initMask", ""), dict(c.attrib))
                self.refs.setdefault(var, []).append(ref)
                if block >= 0:
                    self.blocks[block].params.setdefault(name, var)
            elif tag == "rule" and block >= 0:
                targets = [v.strip() for k, v in sorted(c.attrib.items(), key=lambda kv: integer(kv[0][5:]) or 0)
                           if k.startswith("atrgt") and v.strip()]
                self.blocks[block].rules.append(Rule(block, (c.get("arg1") or "").strip(), c.get("cond1", ""),
                                                     (c.get("arg2") or "").strip(), c.get("action", ""), targets))
            elif tag == "wizard":
                params = [c.get(f"wndParam{n}", "").strip() for n in (1, 2, 3)]
                self.wizards.append(Wizard((c.get("name") or "").strip(), path, c.get("wndClass", ""),
                                           [p for p in params if p]))
                self._walk(c, path + ((c.get("name") or "").strip(),), block)
            elif tag == "symbol":  # a few variables are defined (again) inside the menu tree
                s = self._symbol(c, "table" if c.get("width") else "variable")
                self._add(s)
            elif tag == "paramlist":
                self._paramlist(c)

    # ----------------------------------------------------------------- lookups

    def symbol(self, name: str, kind: str = "") -> Optional[Symbol]:
        """The symbol of a name; with kind ("variable" or "table") the one of that kind, for the
        names a definition holds both as a variable and as a table (V2 2_081 'dummy')."""
        s = self.symbols.get(name)
        if not kind or s is None or s.kind == kind:
            return s
        return next((a for a in self.alternates.get(name, []) if a.kind == kind), None)

    def table_scale(self, sym: Symbol, values: Dict[str, int], cells: Sequence[int] = ()) -> Tuple[Symbol, str]:
        """(symbol to scale the cells with, note) for a table whose window takes the fuel strategy
        (<table wndClass="eTable3DWithLoadAFR" wndParam1="fuelStrategy">, Classic afrTable). The
        definition gives divider 10 (AFR x 10); under a strategy whose option text names Lambda
        the cells are read as lambda x 100 [inferred: the Classic help (Fuelling_AFRLambda_1.html)
        says the strategy chooses an AFR or a lambda target; every Classic base map with a Lambda
        strategy holds 75..100 there]. A note also says when the cells do not fit the scale used.
        Other tables: (sym, '')."""
        param = next((r.attrs.get("wndParam1", "") for r in self.refs_of(sym.name)
                      if r.attrs.get("wndClass") == "eTable3DWithLoadAFR"), "")
        strat = self.symbols.get(param) if param else None
        lam_cells = bool(cells) and all(75 <= c <= 110 for c in cells)
        afr_cells = bool(cells) and all(c > 110 for c in cells)
        if strat is None or not strat.paramlist_name or sym.kind != "table":
            if sym.name.startswith("afrTable") and sym.divider == 10 and lam_cells:
                return sym, (f"{sym.name}: this definition has no AFR/lambda choice for the table (AFR x 10), but every "
                             f"cell is 75..110, which looks like lambda x 100")
            return sym, ""
        v = values.get(param)
        text = self.option_text(strat, v) if v is not None else None
        if text is None:
            note = (f"{sym.name}: {param} is not stored, so AFR or lambda is not known; read as the definition "
                    f"says (divider {fmt_number(sym.divider)})")
            if lam_cells:
                note += "; the cells (75..110) look like lambda x 100"
            return sym, note
        if "lambda" in text.lower():
            alt = replace(sym, divider=100.0, unit="λ", prec=2)
            note = (f"{sym.name}: {param} = '{text}': cells read as lambda x 100 (divider 100, not the definition's "
                    f"{fmt_number(sym.divider)}) [inferred from the help and the base maps]")
            if afr_cells:
                note += "; but every cell is above 110, which looks like AFR x 10"
            return alt, note
        note = f"{sym.name}: {param} = '{text}': cells read as AFR x {fmt_number(sym.divider)}"
        if lam_cells:
            note += (f"; but every cell is 75..110, which looks like lambda x 100 (a lambda target under an AFR "
                     f"strategy): check {param}")
        return sym, note

    def paramlist_of(self, sym: Symbol) -> Optional[Paramlist]:
        n = sym.paramlist_name
        return self.paramlists.get(n) if n else None

    def option_text(self, sym: Symbol, value: int) -> Optional[str]:
        p = self.paramlist_of(sym)
        return p.text(value) if p else None

    def value_text(self, sym: Symbol, n: int, unit: bool = True) -> str:
        """A file value as the scripts print it: 'Option text (n)' for a drop-down, 'on (1)' for
        a switch, else the displayed value with its unit."""
        if sym.paramlist_name:
            o = self.option_text(sym, n)
            return f"{o} ({n})" if o is not None else f"{n} (not an option of {sym.paramlist_name})"
        if sym.type == "bool":
            return {0: "off (0)", 1: "on (1)"}.get(n, f"{n} (not 0 or 1)")
        t = sym.text_of(n)
        return f"{t} {sym.unit}".rstrip() if unit else t

    def option_value(self, sym: Symbol, text: str) -> Optional[int]:
        p = self.paramlist_of(sym)
        return p.lookup(text) if p else None

    def refs_of(self, name: str) -> List[Ref]:
        return self.refs.get(name, [])

    def display_name(self, name: str) -> str:
        r = self.refs.get(name)
        if r:
            return r[0].name
        s = self.symbols.get(name)
        return s.desc if s is not None and s.kind == "table" and s.desc else ""

    def menu_path(self, name: str) -> str:
        r = self.refs.get(name)
        return r[0].full if r else ""

    def by_display(self) -> Dict[str, List[str]]:
        if self._by_display is None:
            out: Dict[str, List[str]] = {}
            for var, refs in self.refs.items():
                for r in refs:
                    for key in (r.name.lower(), r.full.lower()):
                        if var not in out.setdefault(key, []):
                            out[key].append(var)
            self._by_display = out
        return self._by_display

    def find(self, pattern: str, kinds: Iterable[str] = ("variable", "table")) -> List[Symbol]:
        """Symbols by exact name, exact display name or menu path ('Ignition / Ignition table'),
        else a glob (* ? [) or a case-insensitive substring of the name, display names and menu
        paths."""
        kinds = set(kinds)
        pat = pattern.strip()
        if pat in self.symbols and self.symbols[pat].kind in kinds:
            return [self.symbols[pat]]
        exact = [self.symbols[n] for n in self.by_display().get(" ".join(pat.split()).lower(), [])
                 if n in self.symbols and self.symbols[n].kind in kinds]
        if exact:
            return exact
        out = []
        for name, s in self.symbols.items():
            if s.kind not in kinds:
                continue
            texts = [name] + [t for r in self.refs.get(name, []) for t in (r.name, r.full)]
            if any(name_match(t, pat) for t in texts):
                out.append(s)
        return out

    def rules_for(self, name: str) -> List[Rule]:
        """Rules of the paramblocks that show `name`, where it is arg1, arg2 or a target."""
        out = []
        for r in self.refs.get(name, []):
            if r.block < 0:
                continue
            b = self.blocks[r.block]
            for rule in b.rules:
                if r.name in rule.targets or rule.arg1 == r.name or (rule.action == "veto" and rule.arg2 == r.name):
                    if rule not in out:
                        out.append(rule)
        return out

    def rule_holds(self, rule: Rule, values: Dict[str, int]) -> Optional[bool]:
        """Whether a rule's condition holds for file values (None when a value is missing).
        eq/neq/lt/lte/gt/gte compare the file value of arg1 with arg2, a number or, for veto
        rules, another setting of the block (then displayed values are compared); true / false
        test for non-zero / zero."""
        block = self.blocks[rule.block]
        var = block.params.get(rule.arg1)
        if var is None or var not in values:
            return None
        a: float = values[var]
        cond = rule.cond
        if cond == "true":
            return a != 0
        if cond == "false":
            return a == 0
        b = number(rule.arg2)
        if b is None:
            other = block.params.get(rule.arg2)
            if other is None or other not in values:
                return None
            sa, sb = self.symbols.get(var), self.symbols.get(other)
            a = sa.display(a) if sa else a
            b = sb.display(values[other]) if sb else values[other]
        ops: Dict[str, Callable[[float, float], bool]] = {
            "eq": lambda x, y: x == y, "neq": lambda x, y: x != y, "lt": lambda x, y: x < y,
            "lte": lambda x, y: x <= y, "gt": lambda x, y: x > y, "gte": lambda x, y: x >= y}
        f = ops.get(cond)
        return f(a, b) if f else None

    def rule_states(self, values: Dict[str, int]) -> Dict[str, Tuple[str, str]]:
        """{symbol name: (state, why)} for the targets of enable/disable/gray rules, state
        "disabled" or "grayed". Rules are applied in file order and the last one whose condition
        holds decides [inferred: the definition pairs 'eq 1 enable' with 'neq 1 disable' and lists
        several values per target this way; not documented]. 'control' and 'veto' rules do not
        change the state."""
        out: Dict[str, Tuple[str, str]] = {}
        for block in self.blocks:
            state: Dict[str, Tuple[str, str]] = {}
            for rule in block.rules:
                if rule.action not in ("enable", "disable", "gray"):
                    continue
                if self.rule_holds(rule, values) is not True:
                    continue
                for t in rule.targets:
                    var = block.params.get(t)
                    if var:
                        state[var] = ("enabled" if rule.action == "enable" else
                                      "disabled" if rule.action == "disable" else "grayed", rule.text())
            for var, st in state.items():
                if st[0] != "enabled":
                    out.setdefault(var, st)
        return out

    def wizards_for(self, name: str) -> List[Wizard]:
        return [w for w in self.wizards if name in w.params]


_DEFS: Dict[Path, Defs] = {}


def load_definition(path) -> Defs:
    p = Path(path)
    if p not in _DEFS:
        _DEFS[p] = Defs(p)
    return _DEFS[p]


# --------------------------------------------------------------------------- log definitions


@dataclass
class LogChannel:
    name: str
    storage: str                    # "ubyte", "word:3", "percent7" as written
    type: str = ""
    divider: float = 1.0
    offset: float = 0.0
    unit: str = ""
    group: str = ""
    user_name: str = ""
    attrs: Dict[str, str] = field(default_factory=dict)

    @property
    def base(self) -> str:
        b = self.storage.split(":", 1)[0].strip()
        return "ubyte" if b == "percent7" else b

    @property
    def bits(self) -> Optional[int]:
        if self.storage.strip() == "percent7":
            return 7
        _, _, b = self.storage.partition(":")
        return integer(b) if b else None

    @property
    def size(self) -> int:
        """Bytes of the storage unit (a bit field shares its unit with neighbours)."""
        return STORAGE_BYTES.get(self.base, 0)

    @property
    def signed(self) -> bool:
        return self.base in ("sbyte", "sword", "sdword")

    @property
    def paramlist_name(self) -> str:
        if not self.type.startswith("paramList"):
            return ""
        _, _, named = self.type.partition(":")
        return named.strip() or self.name

    def scaled(self, raw: float) -> float:
        d = self.divider
        return raw * -d if d < 0 else raw / (d if d > 0 else 1.0)

    def display(self, raw: float) -> float:
        """raw / divider + offset (a negative divider multiplies). [inferred: V2 lambdaErrorMult,
        sbyte, divider 200, offset 1, gauge 0.5..1.5, gives 0.93..1.03 in the sample logs this way
        and -0.07..0.03 the other way; canEGT, divider -4, offset 200, gives 200..1220 °C]. The V3
        log has no sample: see offset_settled and display_alt."""
        return self.scaled(raw) + self.offset

    def display_alt(self, raw: float) -> float:
        """The other reading, (raw + offset) / divider, for channels where it is not settled."""
        return self.scaled(raw + self.offset)

    @property
    def offset_settled(self) -> bool:
        """True when both readings agree (no offset, or divider 1 / 0)."""
        return not self.offset or self.divider in (0.0, 1.0)


@dataclass
class LogDef:
    path: Path
    key: str
    channels: List[LogChannel]
    paramlists: Dict[str, Paramlist]
    bitfields: Dict[str, List[Tuple[str, int]]]
    groups: Dict[str, List[str]]
    presets: Dict[str, List[str]]

    def channel(self, name: str) -> Optional[LogChannel]:
        return next((c for c in self.channels if c.name == name), None)

    def paramlist_of(self, ch: LogChannel) -> Optional[Paramlist]:
        n = ch.paramlist_name
        return self.paramlists.get(n) if n else None


def frame_layout(channels: Sequence[LogChannel]) -> Tuple[List[Tuple[LogChannel, int, Optional[int], int]], int]:
    """([(channel, byte offset, bit offset or None, bits)], frame size) with the channels packed
    in order: a plain storage takes its bytes; consecutive bit fields of one base storage share a
    unit while their bits fit, low bits first. [inferred, not documented: on the two V2 sample logs
    this packing makes 2.108 to 2.175 decode plausibly (RPM, MAP, Batt, CLT, lambda against its
    target, fuelUsed rising and resetting at the ECU restart), while byte-per-field layouts fail.
    The 2.116 to 2.175 definitions give 291 bytes; the samples' 308-byte frames add 13 zero bytes
    and a 4-byte tail no definition names. emublack_log.py checks the fit per file]"""
    out = []
    off = 0
    unit: Optional[Tuple[str, int]] = None
    used = 0
    for ch in channels:
        size = ch.size
        if not size:
            continue
        bits = ch.bits
        if bits:
            if unit and unit[0] == ch.base and used + bits <= size * 8:
                out.append((ch, unit[1], used, bits))
                used += bits
            else:
                unit, used = (ch.base, off), bits
                out.append((ch, off, 0, bits))
                off += size
        else:
            unit = None
            out.append((ch, off, None, size * 8))
            off += size
    return out, off


def load_log_definition(path) -> LogDef:
    p = Path(path)
    if p in _LOGS:
        return _LOGS[p]
    root = read_xml(p)
    if root.tag != "log":
        raise DefsError(f"{p}: not an EMU Black log definition (root <{root.tag}>)")
    frame = root.find("frameData")
    variables = frame.find("variables") if frame is not None else None
    channels: List[LogChannel] = []
    lists: Dict[str, Paramlist] = {}
    for e in (list(variables) if variables is not None else []):
        if e.tag == "symbol" and e.get("storage"):
            a = {k: (v or "").strip() for k, v in e.attrib.items()}
            div = number(a.get("divider"))
            channels.append(LogChannel(a.get("name", ""), a.get("storage", ""), a.get("type", ""),
                                       div if div is not None else 1.0, number(a.get("offset")) or 0.0,
                                       a.get("unit", ""), a.get("group", ""), a.get("userName", ""), a))
    for pl in root.iter("paramlist"):
        name = pl.get("name", "")
        opts = [Option(v, (x.get("name") or "").strip()) for x in pl
                if x.tag == "list" and (v := integer(x.get("value"))) is not None]
        lists.setdefault(name, Paramlist(name, opts, pl.get("export", ""), pl.get("bitfield") == "1"))
    m = DEF_FILE.fullmatch(p.name)
    key = f"{int(m.group(1))}_{m.group(2)}" if m else ""
    if key and key_line(key) == "V3":
        for name, masks in HELP_ONLY_BITS.items():
            pl = lists.get(name)
            if pl is not None and pl.bitfield:
                pl.help_bits = dict(masks)
    bitfields = {b.get("name", ""): [((x.get("name") or "").strip(), integer(x.get("value")) or 0)
                                     for x in b if x.tag == "bitfield"] for b in root.iter("bitfields")}
    groups: Dict[str, List[str]] = {}
    lg = root.find("logGroups")
    for g in (list(lg) if lg is not None else []):
        groups[g.get("name", "")] = [x.get("name", "") for x in g]
    presets: Dict[str, List[str]] = {}
    pr = root.find("presets")
    for g in (list(pr) if pr is not None else []):
        presets[g.get("name", "")] = [x.get("name", "") for x in g]
    _LOGS[p] = LogDef(p, key, channels, lists, bitfields, groups, presets)
    return _LOGS[p]


_LOGS: Dict[Path, LogDef] = {}


def log_defs_for(clients: Sequence[Path], version: str, symbols=None, suffix: str = "") -> Tuple[Optional[LogDef], List[str]]:
    """The Log definition for a firmware version (same rules as pick_definition)."""
    if not clients:
        return None, ["no client folder: log channel names, sizes and scaling unknown"]
    key, path, notes = pick_definition(clients, version, None, suffix, "Log")
    return load_log_definition(path), notes


# --------------------------------------------------------------------------- projects


@dataclass
class PVar:
    name: str
    value: str                      # as written (raw text)
    storage: str
    type: str
    span: Tuple[int, int]           # byte span of the value attribute text
    order: int

    @property
    def int_value(self) -> Optional[int]:
        return integer(self.value) if self.storage != "char" else None


@dataclass
class PTable:
    name: str
    storage: str
    width: int
    height: int
    values: List[int]
    tokens: List[str]
    span: Tuple[int, int]           # byte span of the data attribute text
    order: int

    def rows(self) -> List[List[int]]:
        w = max(self.width, 1)
        return [self.values[r * w:(r + 1) * w] for r in range(max(self.height, 1))]


@dataclass
class Project:
    path: Path
    xml: bytes
    version: str
    variables: Dict[str, PVar]
    tables: Dict[str, PTable]
    root: ET.Element
    duplicates: List[str] = field(default_factory=list)

    @property
    def line(self) -> str:
        return line_of_version(self.version) if version_key(self.version) else line_of_suffix(self.path)

    @property
    def line_from(self) -> str:
        return "version" if version_key(self.version) and line_of_version(self.version) else "file suffix"

    def label(self) -> str:
        return self.path.name

    def raw(self, name: str) -> Optional[int]:
        v = self.variables.get(name)
        return v.int_value if v else None

    def values(self) -> Dict[str, int]:
        return {n: v.int_value for n, v in self.variables.items() if v.int_value is not None}

    def symbols(self) -> List[str]:
        return list(dict.fromkeys(list(self.variables) + list(self.tables)))

    def shape(self) -> Dict[str, Optional[Tuple[int, int]]]:
        """{name: (width, height) for tables, None for variables} (input of pick_definition)."""
        out: Dict[str, Optional[Tuple[int, int]]] = {n: None for n in self.variables}
        out.update({n: (t.width, t.height) for n, t in self.tables.items()})
        return out

    def user_names(self) -> List[Dict[str, str]]:
        un = self.root.find("userNames")
        return [dict(e.attrib, tag=e.tag) for e in (list(un) if un is not None else [])]

    def user_functions(self) -> Tuple[List[Dict[str, str]], List[Dict[str, str]], Dict[str, str]]:
        uf = self.root.find("userFunctions")
        if uf is None:
            return [], [], {}
        return ([dict(e.attrib) for e in uf if e.tag == "function"],
                [dict(e.attrib) for e in uf if e.tag == "operator"], dict(uf.attrib))


ATTR_RX = re.compile(rb'([A-Za-z_][\w:.-]*)\s*=\s*"([^"]*)"')
TAG_RX = re.compile(rb"<symbol\b[^>]*>")


def _attrs(tag: bytes, start: int) -> Dict[str, Tuple[str, Tuple[int, int]]]:
    out = {}
    for m in ATTR_RX.finditer(tag):
        out[m.group(1).decode("latin-1")] = (m.group(2).decode("utf-8", "replace"),
                                             (start + m.start(2), start + m.end(2)))
    return out


def parse_project(data: bytes, label: str, path: Path) -> Project:
    root = read_xml(data, label, ProjectError)
    if root.tag != "project":
        raise ProjectError(f"{label}: root element is <{root.tag}>, not <project>")
    if root.find("variables") is None and root.find("tables") is None:
        raise ProjectError(f"{label}: no <variables> or <tables>; not an EMU Black project")
    variables: Dict[str, PVar] = {}
    tables: Dict[str, PTable] = {}
    dups: List[str] = []
    for n, m in enumerate(TAG_RX.finditer(data)):
        a = _attrs(m.group(0), m.start())
        name = a.get("name", ("", (0, 0)))[0]
        if not name:
            continue
        if name in (tables if "data" in a else variables):  # a name may be a variable and a table (2_081 dummy)
            dups.append(name)
            continue
        if "data" in a:
            text, span = a["data"]
            vals = parse_hex_words(text, f"{label}: table {name}")
            tables[name] = PTable(name, a.get("storage", ("", 0))[0], integer(a.get("width", ("0",))[0]) or 0,
                                  integer(a.get("height", ("1",))[0]) or 1, vals, text.split(), span, n)
        elif "value" in a:
            text, span = a["value"]
            variables[name] = PVar(name, text, a.get("storage", ("", 0))[0], a.get("type", ("", 0))[0], span, n)
    return Project(path, data, root.get("version", ""), variables, tables, root, dups)


def read_project_bytes(path) -> bytes:
    """The bytes of a project file, at most MAX_BYTES (ProjectError otherwise)."""
    path = Path(path)
    label = str(path)
    try:
        if path.stat().st_size > MAX_BYTES:
            raise ProjectError(f"{label}: larger than {MAX_BYTES // 2**20} MB")
        return path.read_bytes()
    except OSError as e:
        raise ProjectError(f"{label}: {e.strerror or e}") from e


def open_project(path) -> Project:
    """Read a .emub3, .emub or .emu (plain XML). The encrypted form (a zip holding *.crypted
    members, as some base maps from ecumaster.com are) and any file that is neither XML nor such a
    zip raise EncryptedError / ProjectError: they cannot be read, and this reader never decrypts."""
    return project_from_bytes(read_project_bytes(path), path)


def project_from_bytes(data: bytes, path) -> Project:
    """open_project for bytes already read (read_project_bytes); path labels errors."""
    path = Path(path)
    label = str(path)
    if data[:2] == b"PK":
        try:
            names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        except zipfile.BadZipFile as e:
            raise ProjectError(f"{label}: a damaged zip archive ({e})") from e
        crypted = [n for n in names if n.lower().endswith(".crypted")]
        if crypted:
            raise EncryptedError(f"{label}: encrypted, cannot be read (zip holding {', '.join(crypted)}). This "
                                 f"reader never decrypts; ask for the plain project exported from the client", names)
        raise EncryptedError(f"{label}: a zip archive ({', '.join(names[:4]) or 'empty'}), not a plain project; "
                             f"cannot be read", names)
    if not data.strip():
        raise ProjectError(f"{label}: empty file")
    if data.lstrip(b"\xef\xbb\xbf \t\r\n")[:1] != b"<":
        raise EncryptedError(f"{label}: neither XML nor zip: encrypted or not a project, cannot be read")
    return parse_project(data, label, path)


MAX_PROJECT_FILES = 5000


def project_files(path, what: str = "--maps") -> List[Path]:
    """Project files at a path: the file itself, or every .emub3 / .emub / .emu under a folder
    (recursive, folders sorted, symlinked folders not followed), at most MAX_PROJECT_FILES.
    ToolError when the path does not exist or the folder holds more."""
    p = Path(path).expanduser()
    if p.is_file():
        return [p]
    if not p.is_dir():
        die(f"{path}: no such folder or file ({what})")
    out: List[Path] = []
    for dirpath, dirs, files in os.walk(p, followlinks=False):
        dirs.sort()
        for f in sorted(files):
            if f.lower().endswith(PROJECT_SUFFIXES):
                out.append(Path(dirpath) / f)
                if len(out) > MAX_PROJECT_FILES:
                    die(f"{p}: more than {MAX_PROJECT_FILES} project files")
    return out


GUESS_RX = re.compile(r"^(version=\"[^\"]*\"|no version attribute) matches no definition file; by symbol names and "
                      r"table sizes: .*?used (?:the newest, )?(version\d+_\d+\.xml)")


def brief_note(note: str) -> str:
    """The one-line form of the 'chosen by symbol names' guess (the full text with its evidence is for
    `info`); any other note unchanged."""
    m = GUESS_RX.match(note)
    if not m:
        return note
    return (f"{m.group(1)} matches no definition file; {m.group(2)} chosen by symbol names, a guess (names and "
            f"scaling may be off; `info` gives the evidence)")


def defs_for(clients: Sequence[Path], project: Project, full: bool = False) -> Tuple[Optional[Defs], List[str]]:
    """The definition of a project's version, and notes (fallbacks and guesses). The guess by symbol
    names is one short line unless full (info prints the whole evidence)."""
    if not clients:
        return None, ["no client folder (--client DIR or EMUBLACK_CLIENT): raw names and file values only; "
                      "display names, units, scaling, option texts and limits could not be looked up"]
    key, path, notes = pick_definition(clients, project.version, project.shape(), str(project.path))
    if not full:
        notes = [brief_note(n) for n in notes]
    defs = load_definition(path)
    if project.line and defs.line and project.line != defs.line:
        notes.append(f"the project looks like {project.line} (by {project.line_from}) but the definition used "
                     f"is {defs.line}")
    return defs, notes


# --------------------------------------------------------------------------- command-line helpers


def add_client_arg(parser) -> None:
    parser.add_argument("--client", metavar="DIR", action="append",
                        help="client program folder holding XML/Project (repeat for several; or set "
                             "EMUBLACK_CLIENT, folders joined by the path separator)")


def clients_of(args, needed: str = "") -> List[Path]:
    clients = clients_from_args(getattr(args, "client", None))
    if not clients and needed:
        die(f"needs --client DIR (or EMUBLACK_CLIENT): {needed}")
    return clients


def clean(o, digits: Optional[int] = None):
    """JSON-safe copy: NaN and infinities become null, floats rounded to `digits` when given."""
    if isinstance(o, float):
        if not math.isfinite(o):
            return None
        return round(o, digits) if digits is not None else o
    if isinstance(o, dict):
        return {k: clean(v, digits) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v, digits) for v in o]
    return o


def parse_args_any_order(parser, argv=None):
    """parse_args that also takes positionals after options ('channels LOG --client DIR lambda').
    Python before 3.12 settles an optional positional ('?', '*') with the first run of positionals, so
    the later ones come back unrecognized; they are given to that positional here."""
    args, extra = parser.parse_known_args(argv)
    if extra and not any(s.startswith("-") for s in extra):
        sub = next((a.choices.get(getattr(args, a.dest, None)) for a in parser._actions
                    if isinstance(a.choices, dict)), None)
        late = [a for a in (sub or parser)._actions if not a.option_strings and a.nargs in ("?", "*", "+")]
        if len(late) == 1:
            a, have = late[0], getattr(args, late[0].dest)
            if a.nargs == "?" and have is None and len(extra) == 1:
                setattr(args, a.dest, extra[0])
                extra = []
            elif a.nargs != "?" and isinstance(have, list):
                have.extend(extra)
                extra = []
    if extra:
        parser.error("unrecognized arguments: " + " ".join(extra))
    return args


def run_main(build_parser: Callable, argv=None) -> int:
    """Parse, run args.func and map errors to exit codes: bad input 2, a closed pipe 0, Ctrl-C 130
    (no traceback), anything unexpected 3 with a one-line 'internal error'."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # units such as λ and °
    except (AttributeError, ValueError):
        pass
    args = parse_args_any_order(build_parser(), argv)
    try:
        code = args.func(args)
        sys.stdout.flush()
        return code
    except (ToolError, DefsError, ProjectError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"error: {e.filename}: exists; this tool never overwrites", file=sys.stderr)
        return 2
    except BrokenPipeError:
        try:  # stop the flush at exit from failing again
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError):
            pass
        return 0
    except KeyboardInterrupt:
        return 130
    except OSError as e:
        print(f"error: {e.filename or ''}: {e.strerror or e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - last resort: one line, not a traceback
        print(f"internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 3
