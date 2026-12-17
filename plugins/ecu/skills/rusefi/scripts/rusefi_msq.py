"""Read rusEFI TunerStudio files: .msq tunes and .ini definitions.

Library module shared by the rusefi_*.py scripts. Python 3.9+, standard library only.

Contract (other scripts depend on it):
    load_msq(path) -> Tune;  parse_msq(data: bytes) -> Tune
    Tune.signature: str;  Tune.constants: dict[str, Constant]
    Constant: name, units, digits (int|None), rows, cols (int|None), value
      value is float | str | list[list[float]]   (rows x cols, in file order; curves are N x 1)
    load_ini(path) -> Ini
    class FileError(Exception)   one-line, user-facing message

How a .msq stores data (checked on tunes from 2020 to 2026):
  * Every setting is <constant name=..> (or <pcVariable> for TunerStudio-side values) with the
    value in DISPLAY units, already scaled. Enums and pins are quoted labels: "1-3-4-2".
  * Arrays carry rows= and cols=. A 1-D array (axis or curve) is rows=N cols=1.
  * A 2-D table [Y x X] in the .ini is written rows=Y, cols=X. For rusEFI tables the Y axis is
    load (yBins) and X is RPM (xBins). Row 0 in the file is the FIRST yBins value, i.e. the
    LOWEST load; TunerStudio shows it flipped, with the highest load at the top.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Union

Value = Union[float, str, List[List[float]]]


class FileError(Exception):
    """Bad or unreadable input. The message is shown to the user as is."""


# Units. A .msq `units` attribute may hold an unevaluated .ini expression such as
# "{bitStringValue(pressureUnitsLabels, useMetricOnInterface)}", so never decide units from it:
# use is_imperial() / is_afr(), which read the interface flags stored in the tune.
KPA_TO_PSI = 0.145038
# lambdaTable is stored as lambda; its AFR view is always lambda x 14.7, whatever
# stoichRatioPrimary is (ini display scale 0.147 on the 0.01-lambda raw value).
LAMBDA_TABLE_STOICH = 14.7


# --------------------------------------------------------------------------- .msq


@dataclass
class Constant:
    name: str
    units: str = ""
    digits: Optional[int] = None
    rows: Optional[int] = None
    cols: Optional[int] = None
    value: Value = 0.0
    tag: str = "constant"            # "constant" or "pcVariable"
    page: Optional[str] = None       # page number attribute as written, if any
    span: Tuple[int, int] = (0, 0)   # character span of the whole element in Tune.text
    body_span: Tuple[int, int] = (0, 0)  # span of the text between the tags

    @property
    def is_table(self) -> bool:
        return isinstance(self.value, list)

    def flat(self) -> List[float]:
        if isinstance(self.value, list):
            return [v for row in self.value for v in row]
        return []


@dataclass
class Tune:
    signature: str = ""
    firmware_info: str = ""
    constants: Dict[str, Constant] = field(default_factory=dict)
    path: Optional[str] = None
    text: str = ""
    encoding: str = "utf-8"
    author: str = ""
    write_date: str = ""

    def get(self, name: str, default=None):
        c = self.constants.get(name)
        return default if c is None else c.value

    def num(self, name: str, default: Optional[float] = None) -> Optional[float]:
        v = self.get(name)
        return v if isinstance(v, float) else default

    def get_str(self, name: str, default: Optional[str] = None) -> Optional[str]:
        v = self.get(name)
        return v if isinstance(v, str) else default

    str = get_str  # short alias kept for callers; prefer get_str


_ELEM = re.compile(
    r"<(constant|pcVariable)\b([^>]*?)(/>|>(.*?)</\1\s*>)", re.S)
_ATTR = re.compile(r'([\w:.-]+)\s*=\s*"([^"]*)"')
_ENTITIES = {"&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'", "&amp;": "&"}


def xml_unescape(s: str) -> str:
    def rep(m):
        t = m.group(0)
        if t in _ENTITIES:
            return _ENTITIES[t]
        try:
            if t.startswith("&#x"):
                return chr(int(t[3:-1], 16))
            if t.startswith("&#"):
                return chr(int(t[2:-1]))
        except ValueError:
            pass
        return t
    return re.sub(r"&#?\w+;", rep, s)


def xml_escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _num(s: str) -> float:
    return float(s)


# Text (ini "string") settings. TunerStudio writes them unquoted, so "350" would otherwise read as a
# number [ini: rusefi_uaefi.ini, Constants entries of type string].
TEXT_CONSTANTS = frozenset(
    ["luaScript", "engineMake", "engineCode", "vehicleName", "vinNumber"]
    + [f"gpPwmNote{i}" for i in range(1, 5)] + [f"scriptCurveName{i}" for i in range(1, 7)]
    + [f"scriptTableName{i}" for i in range(1, 5)] + [f"scriptSettingName{i}" for i in range(1, 9)])


def parse_value(body: str, rows: Optional[int], cols: Optional[int], text: bool = False) -> Value:
    """Turn the text of a <constant> into a float, str or rows x cols list. text=True keeps an
    unquoted body as a string."""
    t = xml_unescape(body).strip()
    if t.startswith('"'):
        return t[1:-1] if t.endswith('"') and len(t) >= 2 else t[1:]
    if text:
        return t
    if rows is not None or cols is not None:
        parts = t.split()
        r = rows or 1
        c = cols or 1
        try:
            nums = [_num(p) for p in parts]
        except ValueError:
            return t
        if len(nums) != r * c:
            # Keep what is there; shape mismatch is reported by callers that care.
            c = c if len(nums) % c == 0 else 1
            r = len(nums) // c if c else 0
        return [nums[i * c:(i + 1) * c] for i in range(r)]
    if t == "":
        return ""
    try:
        return _num(t)
    except ValueError:
        return t


def _int_attr(attrs: Dict[str, str], key: str) -> Optional[int]:
    v = attrs.get(key)
    if v is None or v == "":
        return None
    try:
        return int(float(v))
    except (ValueError, OverflowError):
        return None


def parse_msq(data: bytes, path: Optional[str] = None) -> Tune:
    """Parse .msq bytes. Raises FileError on anything that is not a TunerStudio tune."""
    head = data[:200].decode("ascii", "replace")
    m = re.search(r'encoding="([\w-]+)"', head)
    enc = (m.group(1) if m else "utf-8").lower()
    try:
        text = data.decode(enc)
    except (LookupError, UnicodeDecodeError):
        enc = "latin-1"
        text = data.decode(enc)
    where = path or "input"
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, ValueError, LookupError) as e:
        raise FileError(f"{where}: not a valid .msq (XML error: {e})")
    if not root.tag.endswith("msq"):
        raise FileError(f"{where}: not a TunerStudio .msq file (root element is <{root.tag}>)")
    tune = Tune(path=path, text=text, encoding=enc)
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag == "versionInfo":
            tune.signature = el.get("signature", "")
            tune.firmware_info = el.get("firmwareInfo", "")
        elif tag == "bibliography":
            tune.author = el.get("author", "")
            tune.write_date = el.get("writeDate", "")
    page = None
    page_re = re.compile(r'<page\b([^>]*)>')
    page_marks = [(pm.start(), dict(_ATTR.findall(pm.group(1))).get("number")) for pm in page_re.finditer(text)]
    pi = 0
    for em in _ELEM.finditer(text):
        while pi < len(page_marks) and page_marks[pi][0] < em.start():
            page = page_marks[pi][1]
            pi += 1
        attrs = {k: xml_unescape(v) for k, v in _ATTR.findall(em.group(2))}
        name = attrs.get("name")
        if not name:
            continue
        rows, cols = _int_attr(attrs, "rows"), _int_attr(attrs, "cols")
        body = em.group(4) if em.group(4) is not None else ""
        bstart = em.start(4) if em.group(4) is not None else em.end()
        bend = em.end(4) if em.group(4) is not None else em.end()
        c = Constant(name=name, units=attrs.get("units", ""), digits=_int_attr(attrs, "digits"),
                     rows=rows, cols=cols, value=parse_value(body, rows, cols, name in TEXT_CONSTANTS), tag=em.group(1),
                     page=page, span=(em.start(), em.end()), body_span=(bstart, bend))
        # A real constant wins over a pcVariable of the same name.
        if name in tune.constants and tune.constants[name].tag == "constant" and c.tag != "constant":
            continue
        tune.constants[name] = c
    if not tune.constants:
        raise FileError(f"{where}: .msq contains no <constant> elements")
    return tune


KIND_MSQ, KIND_INI = "a TunerStudio tune (.msq)", "a TunerStudio .ini definition"


def sniff_kind(data: bytes, name: str = "") -> str:
    """Name what a file is from its first bytes: tune, .ini, log, changes file, or unknown."""
    head = data[:16384]
    if head.startswith(b"MLVLG"):
        return "a binary TunerStudio log (.mlg)"
    text = head.decode("latin-1", "replace").lstrip("\ufeff \t\r\n")
    low = text.lower()
    if text.startswith("<"):
        if "<msq" in low:
            return KIND_MSQ
        return "an XML file that is not a TunerStudio tune"
    if text.startswith("{") or text.startswith("["):
        if re.match(r"\[\w+\]", text):
            pass
        elif '"changes"' in text:
            return "a changes file (JSON)"
        else:
            return "a JSON file"
    # .ini markers first: an .ini header comment can look like a log ("time", commas).
    if re.search(r"^\s*\[(MegaTune|TunerStudio|Constants|SettingGroups|OutputChannels|Datalog|Menu)\]", text, re.M) \
            or re.search(r"^\s*(#define\s+\w+\s*=|signature\s*=|queryCommand\s*=)", text, re.M) \
            or name.lower().endswith(".ini"):
        return KIND_INI
    first = text.splitlines()[0] if text else ""
    if name.lower().endswith((".csv", ".msl", ".log")) or ("time" in low[:400] and ("," in first or "\t" in first)):
        return "a text log (.csv/.msl)"
    if name.lower().endswith((".lua",)) or "function " in text[:2000] and "end" in text:
        return "a Lua script"
    return "unknown file"


def describe_kind(path) -> str:
    try:
        with open(path, "rb") as f:
            return sniff_kind(f.read(16384), str(path))
    except OSError:
        return "unknown file"


def load_msq(path) -> Tune:
    p = Path(path)
    try:
        data = p.read_bytes()
    except OSError as e:
        raise FileError(f"{path}: cannot read ({e.strerror or e})")
    kind = sniff_kind(data, str(path))
    if kind not in (KIND_MSQ, "unknown file"):
        raise FileError(f"{path}: this is {kind}, not a tune (.msq)")
    return parse_msq(data, str(path))


def format_number(v: float, digits: Optional[int]) -> str:
    if digits is None:
        return repr(float(v)) if v != int(v) else f"{v:.1f}"
    if digits <= 0:
        return str(int(round(v)))
    return f"{v:.{digits}f}"


def signature_parts(sig: str) -> Dict[str, str]:
    """Split 'rusEFI master.2026.12.16.f407-discovery.2597940351' into parts."""
    out = {"raw": sig, "branch": "", "date": "", "board": "", "hash": ""}
    m = re.match(r"rusEFI\s+(.*)$", sig.strip())
    if not m:
        return out
    rest = m.group(1)
    m2 = re.match(r"(?P<branch>[^.]+)\.(?P<y>\d{4})\.(?P<m>\d{2})\.(?P<d>\d{2})\.(?P<board>.+)\.(?P<hash>\d+)$", rest)
    if m2:
        out.update(branch=m2.group("branch"), date=f"{m2.group('y')}-{m2.group('m')}-{m2.group('d')}",
                   board=m2.group("board"), hash=m2.group("hash"))
    else:
        out["branch"] = rest
    return out


# --------------------------------------------------------------------------- .ini


@dataclass
class IniConstant:
    name: str
    kind: str                      # scalar | array | bits | string
    type: str = ""                 # U08 S16 F32 ASCII ...
    page: Optional[int] = None     # None for [PcVariables]
    offset: Optional[int] = None
    shape: Tuple[int, ...] = ()    # () scalar, (n,) 1-D, (rows, cols) 2-D; ini [AxB] = B rows of A cols
    units: str = ""                # raw: "RPM" or an {expression}
    scale: str = "1"
    translate: str = "0"
    lo: str = ""
    hi: str = ""
    digits: str = ""
    bit_range: Optional[Tuple[int, int]] = None
    options: List[Tuple[int, str]] = field(default_factory=list)   # (index, label), INVALID dropped
    options_ref: str = ""          # $macro the option list came from, e.g. output_pin_e_list
    flags: List[str] = field(default_factory=list)
    help: str = ""
    label: str = ""
    dialog: str = ""
    dialog_title: str = ""
    menu_paths: List[str] = field(default_factory=list)
    visible: str = ""              # field enable/visibility condition(s), raw
    length: Optional[int] = None   # strings
    line: int = 0

    @property
    def pc(self) -> bool:
        return self.page is None

    def shape_rc(self) -> Tuple[Optional[int], Optional[int]]:
        """(rows, cols) as written in a .msq."""
        if len(self.shape) == 1:
            return self.shape[0], 1
        if len(self.shape) == 2:
            return self.shape[0], self.shape[1]
        return None, None

    def option_labels(self) -> List[str]:
        return [lab for _, lab in self.options]

    def option_index(self, label: str) -> Optional[int]:
        for i, lab in self.options:
            if lab == label:
                return i
        return None


@dataclass
class TableDef:
    id: str
    map_id: str
    title: str
    x: str = ""
    y: str = ""
    z: str = ""
    x_channel: str = ""
    y_channel: str = ""
    xy_labels: str = ""


@dataclass
class CurveDef:
    id: str
    title: str
    x: str = ""
    ys: List[str] = field(default_factory=list)
    x_channel: str = ""
    labels: str = ""


@dataclass
class DatalogEntry:
    channel: str
    label: str
    type: str = ""
    format: str = ""
    condition: str = ""


@dataclass
class OutputChannel:
    name: str
    kind: str            # scalar | bits | array | expr
    type: str = ""
    offset: Optional[int] = None
    units: str = ""
    scale: str = "1"
    translate: str = "0"
    expr: str = ""
    options: List[str] = field(default_factory=list)


@dataclass
class DialogItem:
    kind: str        # field | panel | table | other
    label: str = ""
    target: str = ""  # constant name or panel/dialog name
    conditions: List[str] = field(default_factory=list)


@dataclass
class Dialog:
    name: str
    title: str = ""
    items: List[DialogItem] = field(default_factory=list)
    help: List[str] = field(default_factory=list)


@dataclass
class Ini:
    path: Optional[str] = None
    signature: str = ""
    constants: Dict[str, IniConstant] = field(default_factory=dict)
    defines: Dict[str, str] = field(default_factory=dict)
    tables: Dict[str, TableDef] = field(default_factory=dict)
    curves: Dict[str, CurveDef] = field(default_factory=dict)
    datalog: Dict[str, DatalogEntry] = field(default_factory=dict)
    output_channels: Dict[str, OutputChannel] = field(default_factory=dict)
    dialogs: Dict[str, Dialog] = field(default_factory=dict)
    menu: Dict[str, List[Tuple[str, str]]] = field(default_factory=dict)  # target -> [(path, condition)]
    requires_power_cycle: List[str] = field(default_factory=list)
    default_values: Dict[str, str] = field(default_factory=dict)
    maintained: Dict[str, str] = field(default_factory=dict)  # maintainConstantValue expressions

    def axes_for(self, name: str) -> Optional[Tuple[str, str]]:
        """(xBins, yBins) for a table, (xBins, '') for a curve's y array, or None."""
        for t in self.tables.values():
            if t.z == name:
                return t.x, t.y
        for c in self.curves.values():
            if name in c.ys:
                return c.x, ""
        return None

    def editors_for(self, name: str) -> List[str]:
        """Table/curve editor ids that show this constant (as z, y or an axis)."""
        out = []
        for t in self.tables.values():
            if name in (t.z, t.x, t.y):
                out.append(t.id)
                if t.map_id:
                    out.append(t.map_id)
        for c in self.curves.values():
            if name == c.x or name in c.ys:
                out.append(c.id)
        return out


def split_top(s: str, sep: str = ",") -> List[str]:
    """Split on sep outside quotes, braces and brackets."""
    out, buf, depth, q = [], [], 0, False
    i = 0
    while i < len(s):
        ch = s[i]
        if q:
            buf.append(ch)
            if ch == "\\" and i + 1 < len(s):
                buf.append(s[i + 1])
                i += 1
            elif ch == '"':
                q = False
        elif ch == '"':
            q = True
            buf.append(ch)
        elif ch in "{[(":
            depth += 1
            buf.append(ch)
        elif ch in "}])":
            depth -= 1
            buf.append(ch)
        elif ch == sep and depth == 0:
            out.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    out.append("".join(buf).strip())
    return out


def strip_comment(line: str) -> str:
    """Remove a ';' comment that is outside quotes and braces."""
    q, depth = False, 0
    for i, ch in enumerate(line):
        if q:
            if ch == '"':
                q = False
        elif ch == '"':
            q = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif ch == ";" and depth <= 0:
            return line[:i]
    return line


def unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    return s


def _ts_unescape(s: str) -> str:
    return s.replace("\\n", "\n").replace('\\"', '"').replace("\\t", "\t")


def _expand_macros(s: str, defines: Dict[str, str]) -> str:
    def rep(m):
        return defines.get(m.group(1), m.group(0))
    return re.sub(r"\$(\w+)", rep, s)


def _parse_options(parts: List[str]) -> List[Tuple[int, str]]:
    opts: List[Tuple[int, str]] = []
    idx = 0
    for p in parts:
        p = p.strip()
        if not p:
            continue
        km = re.match(r'^(\d+)\s*=\s*"(.*)"$', p)
        if km:
            lab = km.group(2)
            if lab != "INVALID":
                opts.append((int(km.group(1)), lab))
            continue
        if not p.startswith('"'):
            continue  # flags or junk
        lab = unquote(p)
        if lab != "INVALID" and lab != "":
            opts.append((idx, lab))
        idx += 1
    return opts


def _shape(s: str) -> Tuple[int, ...]:
    m = re.match(r"\[\s*(\d+)\s*(?:x\s*(\d+))?\s*\]", s.strip())
    if not m:
        return ()
    # TunerStudio [A x B]: A = columns (x), B = rows (y). A .msq writes rows=B cols=A.
    if m.group(2):
        return (int(m.group(2)), int(m.group(1)))
    return (int(m.group(1)),)


_FLAG_WORDS = {"noMsqSave", "noLocalUpdate", "controllerPriority", "noSizeMutation"}


def preprocess(lines: List[str], settings: Optional[Dict[str, bool]] = None) -> List[Tuple[int, str]]:
    """Resolve #if/#elif/#else/#endif. Unknown symbols are false (TunerStudio default)."""
    settings = settings or {}
    out: List[Tuple[int, str]] = []
    stack: List[Tuple[bool, bool]] = []  # (active, any_branch_taken)

    def active() -> bool:
        return all(a for a, _ in stack)

    for n, raw in enumerate(lines, 1):
        s = raw.strip()
        if s.startswith("#if"):
            sym = s[3:].strip()
            v = bool(settings.get(sym, False))
            stack.append((v, v))
            continue
        if s.startswith("#elif"):
            if stack:
                _, taken = stack[-1]
                v = (not taken) and bool(settings.get(s[5:].strip(), False))
                stack[-1] = (v, taken or v)
            continue
        if s.startswith("#else"):
            if stack:
                _, taken = stack[-1]
                stack[-1] = (not taken, True)
            continue
        if s.startswith("#endif"):
            if stack:
                stack.pop()
            continue
        if active():
            out.append((n, raw))
    return out


def parse_ini_text(text: str, path: Optional[str] = None,
                   settings: Optional[Dict[str, bool]] = None) -> Ini:
    ini = Ini(path=path)
    section = ""
    page: Optional[int] = None
    cur_table: Optional[TableDef] = None
    cur_curve: Optional[CurveDef] = None
    cur_dialog: Optional[Dialog] = None
    menu_stack: List[str] = ["", ""]  # menu, groupMenu
    help_map: Dict[str, str] = {}

    for n, raw in preprocess(text.splitlines(), settings):
        s = raw.strip()
        if not s or s.startswith(";"):
            continue
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
            cur_table = cur_curve = cur_dialog = None
            page = None
            continue
        if s.startswith("#define"):
            m = re.match(r"#define\s+(\w+)\s*=\s*(.*)$", s)
            if m:
                ini.defines[m.group(1)] = m.group(2).strip()
            continue
        if s.startswith("#"):
            continue
        line = strip_comment(s).strip()
        if "=" not in line:
            continue
        key, _, rest = line.partition("=")
        key, rest = key.strip(), rest.strip()

        if section == "TunerStudio" and key == "signature":
            ini.signature = unquote(rest)
        elif section in ("Constants", "PcVariables"):
            if key == "page":
                try:
                    page = int(rest)
                except ValueError:
                    page = None
                continue
            parts = split_top(rest)
            kind = parts[0].strip()
            if kind not in ("scalar", "array", "bits", "string"):
                continue
            c = IniConstant(name=key, kind=kind, line=n, page=page if section == "Constants" else None)
            p = parts[1:]
            c.type = p[0] if p else ""
            p = p[1:]
            if section == "Constants" and kind != "string" and p and re.match(r"^\d+$", p[0]):
                c.offset = int(p[0])
                p = p[1:]
            elif section == "Constants" and kind == "string" and p:
                try:
                    c.offset = int(p[0])
                except ValueError:
                    pass
                p = p[1:]
            if kind == "string":
                if p:
                    try:
                        c.length = int(p[0])
                    except ValueError:
                        pass
            elif kind == "bits":
                if p:
                    m = re.match(r"\[(\d+):(\d+)\]", p[0])
                    if m:
                        c.bit_range = (int(m.group(1)), int(m.group(2)))
                    rest_opts = ",".join(p[1:])
                    mref = re.match(r"\s*\$(\w+)", rest_opts)
                    c.options_ref = mref.group(1) if mref else ""
                    expanded = _expand_macros(rest_opts, ini.defines)
                    c.options = _parse_options(split_top(expanded))
                    c.flags = [x.strip() for x in split_top(expanded) if x.strip() in _FLAG_WORDS]
            else:
                if kind == "array" and p:
                    c.shape = _shape(p[0])
                    p = p[1:]
                fields = (p + [""] * 6)[:6]
                c.units, c.scale, c.translate, c.lo, c.hi, c.digits = [x.strip() for x in fields]
                c.units = unquote(c.units) if c.units.startswith('"') else c.units
                c.flags = [x.strip() for x in p[6:] if x.strip()]
            ini.constants[key] = c
        elif section == "SettingContextHelp":
            help_map[key] = _ts_unescape(unquote(rest))
        elif section == "ConstantsExtensions":
            if key == "requiresPowerCycle":
                ini.requires_power_cycle.append(rest.strip())
            elif key == "defaultValue":
                nm, _, val = rest.partition(",")
                ini.default_values[nm.strip()] = val.strip()
            elif key == "maintainConstantValue":
                nm, _, val = rest.partition(",")
                ini.maintained[nm.strip()] = val.strip()
        elif section == "TableEditor":
            parts = split_top(rest)
            if key == "table":
                cur_table = TableDef(id=parts[0], map_id=parts[1] if len(parts) > 1 else "",
                                     title=unquote(parts[2]) if len(parts) > 2 else "")
                ini.tables[cur_table.id] = cur_table
            elif cur_table is not None:
                if key == "xBins":
                    cur_table.x = parts[0]
                    cur_table.x_channel = parts[1] if len(parts) > 1 else ""
                elif key == "yBins":
                    cur_table.y = parts[0]
                    cur_table.y_channel = parts[1] if len(parts) > 1 else ""
                elif key == "zBins":
                    cur_table.z = parts[0]
                elif key == "xyLabels":
                    cur_table.xy_labels = rest
        elif section == "CurveEditor":
            parts = split_top(rest)
            if key == "curve":
                cur_curve = CurveDef(id=parts[0], title=unquote(parts[1]) if len(parts) > 1 else "")
                ini.curves[cur_curve.id] = cur_curve
            elif cur_curve is not None:
                if key == "xBins":
                    cur_curve.x = parts[0]
                    cur_curve.x_channel = parts[1] if len(parts) > 1 else ""
                elif key == "yBins":
                    cur_curve.ys.append(parts[0])
                elif key == "columnLabel":
                    cur_curve.labels = rest
        elif section == "Datalog":
            if key == "entry":
                parts = split_top(rest)
                if len(parts) >= 2:
                    ini.datalog[parts[0]] = DatalogEntry(
                        channel=parts[0], label=unquote(parts[1]),
                        type=parts[2] if len(parts) > 2 else "",
                        format=unquote(parts[3]) if len(parts) > 3 else "",
                        condition=parts[4] if len(parts) > 4 else "")
        elif section == "OutputChannels":
            if rest.startswith("{"):
                ini.output_channels[key] = OutputChannel(name=key, kind="expr", expr=rest.strip("{} "),
                                                         units="")
                continue
            parts = split_top(rest)
            kind = parts[0]
            if kind not in ("scalar", "bits", "array"):
                continue
            oc = OutputChannel(name=key, kind=kind, type=parts[1] if len(parts) > 1 else "")
            try:
                oc.offset = int(parts[2])
            except (IndexError, ValueError):
                pass
            if kind == "bits":
                oc.options = [lab for _, lab in _parse_options(split_top(_expand_macros(",".join(parts[4:]), ini.defines)))]
            else:
                q = parts[3:] if kind == "scalar" else parts[4:]
                q = (q + ["", "1", "0"])[:3]
                oc.units, oc.scale, oc.translate = unquote(q[0]), q[1] or "1", q[2] or "0"
            ini.output_channels[key] = oc
        elif section == "Menu":
            parts = split_top(rest)
            if key == "menu":
                menu_stack = [unquote(parts[0]).replace("&", ""), ""]
            elif key == "groupMenu":
                menu_stack[1] = unquote(parts[0])
            elif key in ("subMenu", "groupChildMenu"):
                target = parts[0]
                if target == "std_separator":
                    continue
                label = unquote(parts[1]) if len(parts) > 1 else target
                if key == "subMenu":
                    menu_stack[1] = ""
                conds = [x for x in parts[2:] if x.startswith("{")]
                path_s = " > ".join(x for x in (menu_stack[0], menu_stack[1], label) if x)
                ini.menu.setdefault(target, []).append((path_s, " ; ".join(conds)))
        elif section == "UserDefined":
            parts = split_top(rest)
            if key == "dialog":
                cur_dialog = Dialog(name=parts[0], title=unquote(parts[1]) if len(parts) > 1 else "")
                ini.dialogs[cur_dialog.name] = cur_dialog
            elif cur_dialog is not None:
                if key == "field":
                    label = _ts_unescape(unquote(parts[0])) if parts else ""
                    target = parts[1] if len(parts) > 1 else ""
                    conds = [x for x in parts[2:] if x.startswith("{")]
                    cur_dialog.items.append(DialogItem("field", label, target, conds))
                elif key == "panel":
                    conds = [x for x in parts[1:] if x.startswith("{")]
                    cur_dialog.items.append(DialogItem("panel", "", parts[0], conds))
                elif key in ("topicHelp", "webHelp", "help"):
                    cur_dialog.help.append(unquote(parts[0]))

    for name, text_ in help_map.items():
        if name in ini.constants:
            ini.constants[name].help = text_
    _link_dialogs(ini)
    return ini


def _link_dialogs(ini: Ini) -> None:
    """Give each constant its dialog label, dialog title, visibility and menu paths."""
    parents: Dict[str, List[Tuple[str, List[str]]]] = {}
    for d in ini.dialogs.values():
        for it in d.items:
            if it.kind == "panel":
                parents.setdefault(it.target, []).append((d.name, it.conditions))

    def menu_paths(dialog: str, seen=None) -> List[Tuple[str, List[str]]]:
        seen = seen or set()
        if dialog in seen:
            return []
        seen = seen | {dialog}
        res: List[Tuple[str, List[str]]] = []
        for path_s, cond in ini.menu.get(dialog, []):
            res.append((path_s, [cond] if cond else []))
        for parent, conds in parents.get(dialog, []):
            for path_s, pconds in menu_paths(parent, seen):
                res.append((path_s, pconds + conds))
        return res

    def title_of(dialog: str) -> str:
        d = ini.dialogs.get(dialog)
        if d and d.title:
            return d.title
        for parent, _ in parents.get(dialog, []):
            t = title_of(parent)
            if t:
                return t
        return ""

    for d in ini.dialogs.values():
        for it in d.items:
            if it.kind != "field" or it.target not in ini.constants:
                continue
            c = ini.constants[it.target]
            if c.dialog:
                continue  # first appearance wins
            c.label = it.label
            c.dialog = d.name
            c.dialog_title = title_of(d.name)
            mp = menu_paths(d.name)
            c.menu_paths = sorted({p for p, _ in mp})
            conds = list(it.conditions)
            for _, cs in mp[:1]:
                conds = cs + conds
            c.visible = " ; ".join(x for x in conds if x)
    # Tables and curves: reachable through their editor id, directly or as a dialog panel.
    for name, c in ini.constants.items():
        if c.menu_paths:
            continue
        for eid in ini.editors_for(name):
            for path_s, conds in menu_paths(eid):
                if path_s not in c.menu_paths:
                    c.menu_paths.append(path_s)
                if conds and not c.visible:
                    c.visible = " ; ".join(conds)
            if eid in ini.tables and not c.dialog_title:
                c.dialog_title = ini.tables[eid].title
            if eid in ini.curves and not c.dialog_title:
                c.dialog_title = ini.curves[eid].title


def load_ini(path, settings: Optional[Dict[str, bool]] = None) -> Ini:
    p = Path(path)
    try:
        data = p.read_bytes()
    except OSError as e:
        raise FileError(f"{path}: cannot read ({e.strerror or e})")
    kind = sniff_kind(data, str(path))
    if kind not in (KIND_INI, "unknown file"):
        raise FileError(f"{path}: this is {kind}, not a TunerStudio .ini")
    text = data.decode("utf-8", "replace") if not data.startswith(b"\xff") else data.decode("latin-1")
    ini = parse_ini_text(text, str(path), settings)
    if not ini.constants:
        raise FileError(f"{path}: no [Constants] found; not a TunerStudio .ini")
    return ini


# --------------------------------------------------------------------------- expressions


class ExprError(Exception):
    pass


_TOK = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+(?:[eE][-+]?\d+)?|0x[0-9a-fA-F]+)|(\w+)|(\"[^\"]*\")|"
                  r"(&&|\|\||==|!=|<=|>=|<<|>>|[-+*/%!~<>?:(),&|^]))")


def _tokenize(s: str) -> List[Tuple[str, str]]:
    toks, pos = [], 0
    s = s.strip()
    while pos < len(s):
        m = _TOK.match(s, pos)
        if not m or m.end() == pos:
            raise ExprError(f"cannot parse expression near '{s[pos:pos + 10]}'")
        pos = m.end()
        if m.group(1):
            toks.append(("num", m.group(1)))
        elif m.group(2):
            toks.append(("id", m.group(2)))
        elif m.group(3):
            toks.append(("str", m.group(3)[1:-1]))
        else:
            toks.append(("op", m.group(4)))
    return toks


_BIN = {"||": 1, "&&": 2, "|": 3, "^": 4, "&": 5, "==": 6, "!=": 6, "<": 7, ">": 7, "<=": 7, ">=": 7,
        "<<": 8, ">>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10}


def eval_expr(expr: str, lookup: Callable[[str], Union[float, str]],
              functions: Optional[Dict[str, Callable]] = None):
    """Evaluate a TunerStudio {expression}. lookup(name) returns a number or raises ExprError."""
    s = expr.strip()
    if s.startswith("{") and s.endswith("}"):
        s = s[1:-1]
    toks = _tokenize(s)
    pos = [0]
    functions = functions or {}

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else ("eof", "")

    def take():
        t = peek()
        pos[0] += 1
        return t

    def primary():
        k, v = take()
        if k == "num":
            return float(int(v, 16)) if v.startswith("0x") else float(v)
        if k == "str":
            return v
        if k == "id":
            if peek() == ("op", "("):
                take()
                args = []
                if peek() != ("op", ")"):
                    while True:
                        if not args and peek()[0] == "id" and pos[0] + 1 < len(toks) \
                                and toks[pos[0] + 1][1] in (",", ")"):
                            args.append(take()[1])  # first argument: a bare list name
                        else:
                            args.append(ternary())
                        if peek() == ("op", ","):
                            take()
                            continue
                        break
                if take() != ("op", ")"):
                    raise ExprError("missing )")
                if v not in functions:
                    raise ExprError(f"unknown function {v}")
                return functions[v](*args)
            return lookup(v)
        if (k, v) == ("op", "("):
            r = ternary()
            if take() != ("op", ")"):
                raise ExprError("missing )")
            return r
        if k == "op" and v in ("!", "-", "~", "+"):
            x = primary()
            if v == "!":
                return 0.0 if _truth(x) else 1.0
            if v == "-":
                return -float(x)
            if v == "~":
                return float(~int(x))
            return float(x)
        raise ExprError(f"unexpected token {v!r}")

    def binary(minp):
        left = primary()
        while True:
            k, v = peek()
            if k != "op" or v not in _BIN or _BIN[v] < minp:
                return left
            take()
            right = binary(_BIN[v] + 1)
            left = _apply(v, left, right)

    def ternary():
        c = binary(1)
        if peek() == ("op", "?"):
            take()
            a = ternary()
            if take() != ("op", ":"):
                raise ExprError("missing : in ?:")
            b = ternary()
            return a if _truth(c) else b
        return c

    r = ternary()
    if pos[0] != len(toks):
        raise ExprError(f"trailing tokens in {expr!r}")
    return r


def _truth(x) -> bool:
    return bool(x) if not isinstance(x, str) else x != ""


def _apply(op, a, b):
    if op == "&&":
        return 1.0 if _truth(a) and _truth(b) else 0.0
    if op == "||":
        return 1.0 if _truth(a) or _truth(b) else 0.0
    if op in ("==", "!="):
        eq = a == b if isinstance(a, str) or isinstance(b, str) else float(a) == float(b)
        return 1.0 if eq == (op == "==") else 0.0
    a, b = float(a), float(b)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b == 0:
            raise ExprError("division by zero")
        return a / b
    if op == "%":
        return float(int(a) % int(b)) if int(b) else 0.0
    if op == "<":
        return 1.0 if a < b else 0.0
    if op == ">":
        return 1.0 if a > b else 0.0
    if op == "<=":
        return 1.0 if a <= b else 0.0
    if op == ">=":
        return 1.0 if a >= b else 0.0
    if op == "&":
        return float(int(a) & int(b))
    if op == "|":
        return float(int(a) | int(b))
    if op == "^":
        return float(int(a) ^ int(b))
    if op == "<<":
        return float(int(a) << int(b))
    if op == ">>":
        return float(int(a) >> int(b))
    raise ExprError(f"bad operator {op}")


class Resolver:
    """Evaluate .ini expressions against a tune: names resolve to tune values (enum labels to
    their option index). A name with an .ini maintainConstantValue expression uses that first:
    TunerStudio recomputes it, so a stored copy (e.g. the load-axis unit index pcVariable) can
    be stale. Names still unresolved fall back to the .ini defaultValue, else ExprError."""

    def __init__(self, ini: Ini, tune: Optional[Tune] = None, overrides: Optional[Dict[str, float]] = None):
        self.ini, self.tune = ini, tune
        self.overrides = overrides or {}
        self.functions = {"bitStringValue": self._bit_string_value}
        self._maintaining = set()  # guards against expressions that refer to themselves

    def value(self, name: str):
        if name in self.overrides:
            return self.overrides[name]
        ic = self.ini.constants.get(name)
        if self.tune is not None and name in self.ini.maintained and name not in self._maintaining:
            self._maintaining.add(name)
            try:
                return float(self.eval(self.ini.maintained[name]))
            except (ExprError, ValueError, TypeError):
                pass
            finally:
                self._maintaining.discard(name)
        v = self.tune.get(name) if self.tune else None
        if v is None and name in self.ini.default_values:
            try:
                v = float(self.ini.default_values[name].split()[0])
            except ValueError:
                v = None
        if v is None:
            raise ExprError(f"unknown name {name}")
        if isinstance(v, str):
            if ic and ic.options:
                idx = ic.option_index(v)
                if idx is not None:
                    return float(idx)
            try:
                return float(v)
            except ValueError:
                raise ExprError(f"cannot use {name}={v!r} as a number")
        if isinstance(v, list):
            raise ExprError(f"{name} is an array")
        return float(v)

    def _bit_string_value(self, list_name, idx):
        ic = self.ini.constants.get(list_name) if isinstance(list_name, str) else None
        if not ic:
            raise ExprError(f"unknown list {list_name}")
        i = int(float(idx))
        for k, lab in ic.options:
            if k == i:
                return lab
        return ""

    def eval(self, expr: str):
        return eval_expr(expr, self.value, self.functions)

    def number(self, raw: str) -> Optional[float]:
        """A limit/scale field: a plain number or an {expression}. None if unresolvable."""
        raw = (raw or "").strip()
        if raw == "":
            return None
        try:
            return float(raw)
        except ValueError:
            pass
        try:
            r = self.eval(raw)
            return float(r)
        except (ExprError, ValueError, TypeError):
            return None

    def text(self, raw: str) -> str:
        """Units field: a quoted string or an {expression}; falls back to the raw text."""
        raw = (raw or "").strip()
        if raw.startswith("{"):
            try:
                return str(self.eval(raw))
            except ExprError:
                return raw
        return unquote(raw)


# --------------------------------------------------------------------------- axes without an .ini

# Tables/curves whose axes do not follow the naming rules in builtin_axes(). Taken from
# [TableEditor]/[CurveEditor] of rusefi_uaefi.ini at firmware commit 57e686f (Dec 2026).
# Other firmware versions may differ: pass the matching .ini when you have it.
AXES_EXCEPTIONS: Dict[str, Tuple[str, str]] = {
    "ALSFuelAdjustment": ("alsFuelAdjustmentrpmBins", "alsFuelAdjustmentLoadBins"),
    "ALSIgnSkipTable": ("alsIgnSkiprpmBins", "alsIgnSkipLoadBins"),
    "ALSTimingRetardTable": ("alsIgnRetardrpmBins", "alsIgnRetardLoadBins"),
    "baroCorrTable": ("baroCorrRpmBins", "baroCorrPressureBins"),
    "boostTableClosedLoop": ("boostRpmBins", "boostClosedLoopLoadBins"),
    "boostTableOpenLoop": ("boostRpmBins", "boostOpenLoopLoadBins"),
    "burstKnockRetardTable": ("burstKnockRpmBins", "burstKnockTpsRateBins"),
    "cltIdleCorrTable": ("cltIdleCorrBins", "rpmIdleCorrBins"),
    "crankingCycleBaseFuel": ("crankingCycleBins", "crankingCycleFuelCltBins"),
    "crankingFuelFlexTable": ("crankingFuelBins", "crankingFuelFlexBins"),
    "dwellVoltageCorrValues": ("dwellVoltageCorrVoltBins", ""),
    "fan1PwmValues": ("fan1TempBins", ""),
    "fan2PwmValues": ("fan2TempBins", ""),
    "flexAeMult": ("flexTransientCltBins", "flexTransientEthanolBins"),
    "flexWwBetaMult": ("flexTransientCltBins", "flexTransientEthanolBins"),
    "flexWwTauMult": ("flexTransientCltBins", "flexTransientEthanolBins"),
    "fuelPumpBaseDutyTable": ("fuelPumpBaseDutyRpmBins", "fuelPumpBaseDutyFpBins"),
    "gearBasedOpenLoopBoostAdder": ("gearCountArray", ""),
    "hpfpDeadtimeMS": ("hpfpDeadtimeVoltsBins", ""),
    "hpfpFuelMassCompensation": ("hpfpFuelMassCompensationFuelMass", "hpfpFuelMassCompensationFuelPressure"),
    "hpfpLobeProfileAngle": ("hpfpLobeProfileQuantityBins", ""),
    "iacCoasting": ("iacCoastingRpmBins", ""),
    "idleFlowEstimatePosition": ("idleFlowEstimateFlow", ""),
    "ignitionCltCorrTable": ("ignitionCltCorrTempBins", "ignitionCltCorrLoadBins"),
    "ignitionIatCorrTable": ("ignitionIatCorrTempBins", "ignitionIatCorrLoadBins"),
    "injectionPhase": ("injPhaseRpmBins", "injPhaseLoadBins"),
    "injectorFlowLinearization": ("injectorFlowLinearizationFuelMassBins", "injectorFlowLinearizationPressureBins"),
    "injectorSecondary_battLagCorrTable": ("injectorSecondary_battLagCorrBattBins", "injectorSecondary_battLagCorrPressBins"),
    "injector_battLagCorrTable": ("injector_battLagCorrBattBins", "injector_battLagCorrPressBins"),
    "knockBaseNoise": ("knockNoiseRpmBins", ""),
    "ltft_table_bank1": ("veRpmBins", "veLoadBins"),
    "ltft_table_bank2": ("veRpmBins", "veLoadBins"),
    "mapEstimateTable": ("mapEstimateRpmBins", "mapEstimateTpsBins"),
    "pedalToTpsTable": ("pedalToTpsRpmBins", "pedalToTpsPedalBins"),
    "postCrankingFactor": ("postCrankingDurationBins", "postCrankingCLTBins"),
    "primeFlexTable": ("primeBins", "primeFlexBins"),
    "rainTimingAdjustment": ("rainTimingRpmBins", "rainTimingPpsBins"),
    "sparkDwellValues": ("sparkDwellRpmBins", ""),
    "targetMixtureAdder1Display": ("targetAfrBlends1_rpmBins", "targetAfrBlends1_loadBins"),
    "targetMixtureAdder2Display": ("targetAfrBlends2_rpmBins", "targetAfrBlends2_loadBins"),
    "tcuSolenoidTable": ("gearCountArray", "solenoidCountArray"),
    "throttle2TrimTable": ("throttle2TrimRpmBins", "throttle2TrimTpsBins"),
    "tmfTable": ("tmfRatioBins", "tmfOpeningBins"),
    "torqueReductionIgnitionCutTable": ("torqueReductionCutXBins", "torqueReductionCutGearBins"),
    "torqueReductionIgnitionRetardTable": ("torqueReductionIgnitionRetardXBins", "torqueReductionIgnitionRetardGearBins"),
    "torqueReductionTimeTable": ("torqueReductionTimeXBins", "torqueReductionTimeGearBins"),
    "tpsTpsAccelTable": ("tpsTpsAccelFromRpmBins", "tpsTpsAccelToRpmBins"),
    "tractionControlEtbDrop": ("tractionControlSpeedBins", "tractionControlSlipBins"),
    "tractionControlIgnitionSkip": ("tractionControlSpeedBins", "tractionControlSlipBins"),
    "tractionControlTimingDrop": ("tractionControlSpeedBins", "tractionControlSlipBins"),
    "vrThreshold1_values": ("vrThreshold1_rpmBins", ""),
    "vrThreshold2_values": ("vrThreshold2_rpmBins", ""),
    "vvtAdvDutyExhaust": ("vvtAdvOilPressureBinsExhaust", ""),
    "vvtAdvDutyIntake": ("vvtAdvOilPressureBinsIntake", ""),
    "vvtAdvPFactorExhaust": ("vvtAdvDistanceBinsExhaust", ""),
    "vvtAdvPFactorIntake": ("vvtAdvDistanceBinsIntake", ""),
    "wotEnrichmentAfrAdder": ("wotEnrichmentTimeBins", ""),
    "wueAfrTargetOffset": ("cltFuelCorrBins", ""),
    "wueAnalRecommend": ("cltFuelCorrBins", ""),
    "wueAnalyzeCltFuelCorr": ("cltFuelCorrBins", ""),
    "wueAnalyzeTargetTable": ("lambdaRpmBins", "lambdaLoadBins"),
    "wwBetaCltValues": ("wwCltBins", ""),
    "wwBetaMapValues": ("wwMapBins", ""),
    "wwTauCltValues": ("wwCltBins", ""),
    "wwTauMapValues": ("wwMapBins", ""),
}


def builtin_axes(name: str, names) -> Optional[Tuple[str, str]]:
    """Guess (xBins, yBins) for a table or (xBins, '') for a curve when no .ini is given.
    names: the set of constant names available (e.g. tune.constants)."""
    if name in AXES_EXCEPTIONS:
        x, y = AXES_EXCEPTIONS[name]
        if x in names and (not y or y in names):
            return x, y
    stems = [name]
    for suf in ("_table", "Table", "Values", "Corr", "Map", "Ratio", "Coef"):
        if name.endswith(suf):
            stems.append(name[:-len(suf)])
    stems += [re.sub(r"\d+$", "", s) for s in stems if re.search(r"\d+$", s)]
    stems += [s[:-1] for s in stems if s.endswith("s")]
    for s in stems:
        for a, b in (("RpmBins", "LoadBins"), ("_rpmBins", "_loadBins"), ("rpmBins", "LoadBins")):
            if s + a in names and s + b in names:
                return s + a, s + b
    for s in stems:
        if s + "Bins" in names and s + "Bins" != name:
            return s + "Bins", ""
    return None


# --------------------------------------------------------------------------- tune flags / changes


def _flag(tune: "Tune", name: str) -> str:
    v = tune.get(name)
    return v.strip().strip('"').lower() if isinstance(v, str) else ""


def is_imperial(tune: "Tune") -> bool:
    """True when useMetricOnInterface = "Imperial": pressures psi, temperatures deg F in the .msq."""
    return _flag(tune, "useMetricOnInterface").startswith("imperial")


def is_afr(tune: "Tune") -> bool:
    """True when useLambdaOnInterface = "AFR" (also the default when the flag is missing):
    lambda-type tables such as lambdaTable hold AFR = lambda x LAMBDA_TABLE_STOICH in the .msq."""
    return _flag(tune, "useLambdaOnInterface") != "lambda"


def write_changes(path, title: str, changes: list, force: bool = False, inputs=()) -> None:
    """Write a changes file ({"title", "changes"}) for `rusefi_tune.py apply`.
    Never overwrites one of `inputs`; refuses an existing file unless force. FileError on failure."""
    p = Path(path)
    try:
        target = p.resolve()
        for inp in inputs:
            if inp and Path(inp).resolve() == target:
                raise FileError(f"{path}: refusing to overwrite an input file")
        data = json.dumps({"title": title, "changes": changes}, indent=1) + "\n"
        mode = "w" if force else "x"
        with open(p, mode, encoding="utf-8") as f:
            f.write(data)
    except FileExistsError:
        raise FileError(f"{path}: exists; refusing to overwrite (choose a new name or use --force)")
    except OSError as e:
        raise FileError(f"{path}: cannot write ({e.strerror or e})")


# --------------------------------------------------------------------------- shared tune facts


def parse_bool(v) -> Optional[bool]:
    """Boolean setting from a .msq label ("yes"/"enabled"/"enable"/"true"/"on"/"1" and the negatives),
    or a number. None when the label is not boolean."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v != 0
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        low = v.strip().strip('"').lower()
        if low in ("yes", "enabled", "enable", "true", "on", "1"):
            return True
        if low in ("no", "disabled", "disable", "false", "off", "0", ""):
            return False
    return None


def load_axis_is_map(tune: "Tune", prefix: str) -> bool:
    """True when the ve/ign/afr load axis is MAP, so Imperial tunes store it in psi. Otherwise it is
    TPS %, pedal % or Lua load at scale 1. Mirrors the .ini scale expression
    `{prefix}OverrideMode == 1 || ({prefix}OverrideMode == 0 && fuelAlgorithm == 0)`; a missing
    fuelAlgorithm counts as its default, Speed Density."""
    mode = _flag(tune, prefix + "OverrideMode")
    alg = _flag(tune, "fuelAlgorithm")
    return mode == "map" or (mode in ("", "none") and (alg == "" or alg.startswith("speed density")))


def to_metric(tune: "Tune", value: float, units: str) -> float:
    """Display value -> firmware unit (kPa, deg C). Converts only on Imperial tunes, using the units
    text: an evaluated label ("psi", "F", "°F") or the raw .ini expression it came from."""
    if not is_imperial(tune) or value is None:
        return value
    u = (units or "").strip().strip('"').lower()
    load = re.search(r"\b(ve|ign|afr)loadunitlabels", u)
    if load:
        return value / KPA_TO_PSI if load_axis_is_map(tune, load.group(1)) else value
    if "pressureunitslabels" in u or u == "psi":
        return value / KPA_TO_PSI
    if "unitslabels" in u or u in ("f", "°f", "deg f", "degf"):
        return (value - 32.0) / 1.8
    return value


# MAP sensor presets as TunerStudio names them: (v1, kPa1, v2, kPa2) [fw: init/sensor/init_map.cpp:47-79]
MAP_SENSORS: Dict[str, Tuple[float, float, float, float]] = {
    "DENSO183": (0, -6.64, 5, 182.78),
    "MPX4100": (0.306, 20, 4.897, 105),
    "MPX4250": (0.204, 20, 4.896, 250),
    "MPX4250A": (0.204, 20, 4.896, 250),
    "NEON_2003": (0.4, 15.34, 4.5, 100),
    "22012AA090": (0, 0, 5, 200),
    "GM 3 Bar": (0.631, 40, 4.914, 304),
    "GM 2 Bar": (0, 8.8, 5, 208),
    "GM 1 Bar": (0, 10, 5, 105),
    "Toyota 89420-02010": (1.7, 33.32, 3.7, 100),
    "Mazda1Bar": (0, 2.5, 5, 117),
    "Bosch 2.5": (0.4, 20, 4.65, 250),
    "MPXH6400": (0.2, 20, 4.8, 400),
    "MPXH6300": (1.0, 60, 4.5, 270),
    "Bosch 3 Bar": (0.39, 11, 4.65, 310),
}
# Presets whose firmware calibration cannot be trusted: treated as unknown.
MAP_SENSOR_UNKNOWN = {
    "HONDA3BAR": "the firmware's HONDA3BAR calibration (0.5 V = 91.4 kPa, 3.0 V = 0 kPa) falls with voltage "
                 "and looks wrong [fw: init/sensor/init_map.cpp:54-55]; range treated as unknown, use Custom",
}
MAP_USABLE_V = (0.2, 4.8)  # [assumed] usable output range of a 5 V sensor


def map_line_top(v1: float, p1: float, v2: float, p2: float) -> float:
    """Highest pressure of a linear sensor over the usable voltage range (line extrapolated)."""
    slope = (p2 - p1) / (v2 - v1)
    return max(p1 + slope * (MAP_USABLE_V[1] - v1), p1 + slope * (MAP_USABLE_V[0] - v1))


def map_sensor_max(tune: "Tune") -> Tuple[Optional[float], str]:
    """(highest kPa the configured MAP sensor reports, how that was found). None when unknown."""
    typ = tune.get("map_sensor_type")
    typ = typ.strip().strip('"') if isinstance(typ, str) else ""
    if typ in MAP_SENSOR_UNKNOWN:
        return None, MAP_SENSOR_UNKNOWN[typ]
    if typ == "Custom":
        lo, hi = tune.num("map_sensor_lowValue"), tune.num("map_sensor_highValue")
        v1, v2 = tune.num("mapLowValueVoltage"), tune.num("mapHighValueVoltage")
        if hi is None:
            return None, "Custom MAP sensor without map_sensor_highValue"
        u = lambda n: tune.constants[n].units if n in tune.constants else "pressureUnitsLabels"
        hi_k = to_metric(tune, hi, u("map_sensor_highValue"))
        lo_k = to_metric(tune, lo, u("map_sensor_lowValue")) if lo is not None else None
        if lo_k is not None and v1 is not None and v2 is not None and v1 != v2:
            top = map_line_top(v1, lo_k, v2, hi_k)
            return top, (f"Custom MAP {lo_k:g} kPa at {v1:g} V, {hi_k:g} kPa at {v2:g} V; "
                         f"about {top:.0f} kPa at {MAP_USABLE_V[1]:g} V [assumed usable top]")
        return hi_k, f"Custom MAP, map_sensor_highValue {hi_k:g} kPa (voltages unknown)"
    if typ in MAP_SENSORS:
        top = map_line_top(*MAP_SENSORS[typ])
        return top, f"map_sensor_type {typ}, about {top:.0f} kPa at {MAP_USABLE_V[1]:g} V [assumed usable top]"
    return None, f"MAP sensor type {typ or '?'} has no known range"
