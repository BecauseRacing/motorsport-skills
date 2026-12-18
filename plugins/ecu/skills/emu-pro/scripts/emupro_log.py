#!/usr/bin/env python3
"""Analyse an EMU PRO log exported to CSV by Data Master or by the EMU PRO client. Offline, read only.

UNTESTED: no exported CSV and no .emuprolog was available when this was written, and no manual
describes the CSV header layout. The reader therefore guesses the layout and `info` prints every
guess. Check it before trusting any number.

Subcommands
  info      FILE                    what the reader detected and assumed: encoding, column separator,
                                    decimal mark, header and unit rows, time column, raw or shown
                                    values, matched and unmatched columns, empty cells
  channels  FILE [PATTERN]          columns matched to definition ids, with unit, enum and min/mean/max
  stats     FILE [-c CH,..] [--where EXPR]
                                    min, mean, percentiles of channels where a condition holds
  show      FILE [--at T] [--from T --to T] [--where EXPR] [--every S] [-c CH,..]
                                    rows around a time, in a time window or where a condition holds
                                    (the conditions combine); --every thins them to one row per S s
  events    FILE                    state changes and flags behind a cut or fault: RPM limiter state,
                                    cylinder cut source, fuel cut source, protection states, sync state
                                    and sync loss counter, check light source, DBW and sensor error
                                    flags, ECU reset cause, plus cut episodes with their decoded sources
  clipped   FILE [--project P]      channels flat at a definition limit, the sensor fail-safe value or
                                    the end of the calibration table (--all adds channels resting at
                                    their own minimum or maximum: end stops, standstill)
  ve        FILE --project P        VE correction per cell of the project's VE table (lambda.md
                                    section 11), and a changes JSON for emupro_project.py apply;
                                    leaves out samples with a clipped MAP, load or RPM beyond the
                                    table, or fuel delivery at a limit (duty, rail pressure, trims)
  decode    ENUM VALUE [--project P]
                                    text of a value of a drop-down list or channel (no log needed); the
                                    definition comes from the project's version, else --version, else
                                    the newest, and is printed
  match     FILE --project P        does this log plausibly come from this project

Examples
  emupro_log.py info run3.csv --client ~/EMU_PRO/app
  emupro_log.py stats run3.csv -c engine/rpm,sensors/map --where '"engine/rpm" > 3000' --client DIR
  emupro_log.py show run3.csv --at 812.4 --window 1.5 -c rpm,map,lambda1 --client DIR
  emupro_log.py events run3.csv --client DIR --project car.emupro
  emupro_log.py clipped run3.csv --client DIR --project car.emupro
  emupro_log.py ve run3.csv --project car.emupro --client DIR --out ve_changes.json
  emupro_log.py decode eFuelCutSource 130 --client DIR
  emupro_log.py decode fuel/cutSource 130 --client DIR
  emupro_log.py match run3.csv --project car.emupro --client DIR

A binary .emuprolog is not read: its layout is not documented. Export it to CSV first: in Data
Master, Graph Log, Export to CSV (separator "." / "," is the safest choice) [pdf: datamaster p41],
or DATA_MASTER.exe -csv-export "<config>" "<logs>" with a config from the Auto Export Wizard
[pdf: datamaster p69].

What the CSV reader accepts (every choice is reported by `info`):
  * Encoding UTF-8 (with or without BOM), UTF-16 with BOM, else Windows-1252.
  * Column separator ',', ';' or tab: the one giving the most rows with the same column count.
    Decimal mark '.' or ',' (',' only with ';' or tab separators, chosen by counting cells).
    Data Master offers "system / ;" and "." / "," [pdf: datamaster p41].
  * Lines before the header are skipped. The header is the first row of mostly text followed by
    rows of mostly numbers; one row of units between header and data is taken as a unit row.
    The "Raw output" preview of Data Master shows the file text [pdf: datamaster p41]; text
    pasted from it reads the same way (quotes and padding spaces are stripped).
  * Channel names: id paths with '/', '|' or '.' between ids ('engine/rpm', 'engine|rpm',
    'sensors.lambda1'), array elements as 'lambda1' or 'lambda[1]', or display names as the
    definition writes them ('Engine / RPM', 'RPM', 'Lambda 1'); a unit in [] or () after the name
    is used. A display name is matched only when it is unique among the channels of the project's
    log list and the client's default log preset. User channels match by their project name.
  * Time: a column named time/timestamp (s, ms, us or h:mm:ss); else --rate Hz.
  * Values: shown values by default. --values raw scales by the definition (raw x multiplier /
    divider + offset); auto picks raw only when lambda columns hold numbers above 50.
  * A unit in the CSV that differs from the definition unit is converted with the client's
    Xml/PRO/Units table (value x multiplier x 10^exponent - offset gives the quantity's base unit)
    [inferred from the table: it gives the textbook C, F, K and psi conversions].
  * Enum cells as numbers or as option texts (texts mapped back through the paramlist; bitfield
    texts split at , ; | +).
  * Empty cells (channels at different rates, "Same as channel" export): kept empty for stats and
    events; where a row needs every channel (filters, ve) the last value is held, for at most
    --hold seconds (default 1).

Filters (--where): a small expression language, never eval. Channels by quoted id or name
("engine/rpm", "Lambda 1") or a short alias (rpm, map, load, tps, clt, iat, lambda1..4, ve, stt1,
stt2, target); operators and or not < <= > >= == != + - * / ( ); functions abs(x), bit(x, n),
min(a, b), max(a, b), d(x) (rate per second).
  --where 'rpm > 3000 and map > 150'      --where 'bit("fuel/cutSource", 1)'

All channel and option names are read from the client at run time (--client DIR or
EMUPRO_CLIENT; the definition picked by --project's version, else --version, else the newest).
Without a client only id-path columns are matched and nothing is decoded.

Exit codes: 0 ok, 1 found problems (events: an error flag, a diagnostics error or a counter rise;
clipped: a clipped channel; match: the log does not fit the project), 2 bad input, 3 internal error
(a bug: please report the command).
"""

from __future__ import annotations

import argparse
import bisect
import codecs
import csv
import io
import json
import math
import re
import statistics
import sys
from array import array
from itertools import compress
from operator import and_, itemgetter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_defs as ed  # noqa: E402

UNTESTED = ("log support is untested against a real file: no Data Master or client CSV export and no "
            ".emuprolog were available; check what `info` detected and assumed")
MAX_LOG = 1024 * 1024 * 1024
NAN = float("nan")
ALIASES = {
    "rpm": "engine/rpm", "map": "sensors/map", "load": "engine/efficiencyLoad", "tps": "sensors/tps1",
    "aps": "sensors/aps", "clt": "sensors/clt", "iat": "sensors/iat", "ve": "engine/volumetricEff",
    "lambda1": "sensors/lambda1", "lambda2": "sensors/lambda2", "lambda3": "sensors/lambda3",
    "lambda4": "sensors/lambda4", "stt1": "fuel/shortTermTrim/correction1",
    "stt2": "fuel/shortTermTrim/correction2", "target": "fuel/lambdaTarget", "ign": "ignition/angle",
    "vbat": "ecu/batteryVoltage", "state": "engine/state",
}


LogError = ed.ToolError
die = ed.die


def truth(v: float) -> bool:
    """A --where value as a condition: an empty (NaN) cell is false, never true."""
    return bool(v) and finite(v)


def not_(v: float) -> float:
    """--where 'not': an empty (NaN) cell stays empty, so neither 'x' nor 'not x' selects it."""
    return v if v != v else (0.0 if v else 1.0)


def cmp_(f, a: float, b: float) -> float:
    """--where comparison: empty (NaN) if either side is empty, so 'not' cannot turn it true."""
    return NAN if (a != a or b != b) else float(f(a, b))


def and_(a: float, b: float) -> float:
    """--where 'and': false if either side is false; else empty if either side is empty."""
    if (a == a and not a) or (b == b and not b):
        return 0.0
    return NAN if (a != a or b != b) else 1.0


def or_(a: float, b: float) -> float:
    """--where 'or': true if either side is true; else empty if either side is empty."""
    if truth(a) or truth(b):
        return 1.0
    return NAN if (a != a or b != b) else 0.0


def finite(v: float) -> bool:
    return v == v and v not in (math.inf, -math.inf)


def fmt(v, digits: int = 4) -> str:
    if v is None or (isinstance(v, float) and not finite(v)):
        return "-"
    if isinstance(v, float):
        return ed.fmt_number(round(v, digits)) if abs(v) >= 10 ** -digits or v == 0 else f"{v:.3g}"
    return str(v)


def glued(path: str) -> str:
    """'sensors/lambda[1]/diagnostics' -> 'sensors/lambda1/diagnostics' (the log preset form)."""
    return re.sub(r"\[(\d+)\]", r"\1", path)


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^0-9a-zA-Zλ%°]+", " ", text.lower()).split())


# ============================================================================ units


@dataclass
class Unit:
    name: str
    quantity: str
    multiplier: float
    exponent: int
    offset: float


class Units:
    """Xml/PRO/Units/units0_<key>.xml of the client."""

    def __init__(self, client: Optional[Path], key: str):
        self.by_text: Dict[str, List[Unit]] = {}
        if client is None:
            return
        files = sorted((client / "Xml/PRO/Units").glob("units0_*.xml"))
        want = client / "Xml/PRO/Units" / f"units0_{key}.xml"
        path = want if want.is_file() else (files[-1] if files else None)
        if path is None:
            return
        try:
            root = ed.read_xml(path)
        except ed.DefsError:
            return
        for q in root.iter("quantity"):
            for u in q.iter("unit"):
                unit = Unit(u.get("name", ""), q.get("name", ""), ed.number(u.get("multiplier")) or 1.0,
                            int(ed.number(u.get("exponent")) or 0), ed.number(u.get("offset")) or 0.0)
                for text in {u.get("name", ""), u.get("displayName", "")} - {""}:
                    self.by_text.setdefault(text, []).append(unit)

    def find(self, text: str, quantity: str = "") -> Optional[Unit]:
        hits = self.by_text.get(text) or [u for k, us in self.by_text.items() if k.lower() == text.lower() for u in us]
        if quantity:
            hits = [u for u in hits if u.quantity == quantity] or []
        return hits[0] if hits else None

    def converter(self, have: str, want: str) -> Optional[Callable[[float], float]]:
        w = self.find(want)
        if w is None:
            return None
        h = self.find(have, w.quantity)
        if h is None or h.name == w.name:
            return None
        def conv(v: float, h=h, w=w) -> float:
            base = v * h.multiplier * 10 ** h.exponent - h.offset
            return (base + w.offset) / (w.multiplier * 10 ** w.exponent)
        return conv


# ============================================================================ context: client, definition, project


@dataclass
class Context:
    client: Optional[Path]
    defs: Optional[ed.Defs]
    project: Optional[ed.Project]
    units: Units
    catalogue: Dict[str, Tuple[str, Optional[ed.Item]]]   # canonical id -> (project key or "", item)
    names: Dict[str, List[Tuple[int, str]]]               # normalised display key -> (tier, canonical id)
    user: Dict[str, str]                                  # normalised user channel name -> canonical id
    notes: List[str] = field(default_factory=list)

    def item(self, cid: str) -> Optional[ed.Item]:
        hit = self.catalogue.get(cid)
        if hit is not None:
            return hit[1]
        return self.defs.channel(cid) if self.defs else None

    def paramlist(self, cid: str) -> Optional[ed.Paramlist]:
        it = self.item(cid)
        return self.defs.paramlist(it.type) if (self.defs and it is not None and it.type) else None

    def project_key(self, cid: str) -> str:
        hit = self.catalogue.get(cid)
        return hit[0] if hit else ""


def preset_ids(client: Path) -> List[str]:
    path = client / "Resources/LogPresets/default.emuprologpreset"
    if not path.is_file():
        return []
    try:
        root = ed.read_xml(path)
    except ed.DefsError:
        return []
    return [c.get("id", "") for c in root.iter("channel") if c.get("id")]


def make_context(args) -> Context:
    client = ed.client_of(args)
    project = ed.open_selected(args.project, client) if getattr(args, "project", None) else None
    defs = None
    notes: List[str] = [project.resolved] if project is not None and project.resolved else []
    if client is not None:
        if project is not None:
            defs, more = ed.defs_for(client, project)
        else:
            if getattr(args, "version", None):
                version = args.version
            else:
                version = ed.newest_key(client)
                notes.append(f"no --project: definition {version} (the newest) used for names and scaling; "
                             f"give --project or --version when the log is from another firmware")
            defs = ed.load(client, version)
            more = defs.notes
        notes += more
    else:
        notes.append("no --client: only columns named by id path are matched; no units, scaling or option texts")
    ctx = Context(client, defs, project, Units(client, defs.key if defs else ""), {}, {}, {}, notes)
    ids: Dict[str, str] = {}
    if project is not None:
        for key in project.channels:
            ids.setdefault(glued(key), key)
    if client is not None:
        for pid in preset_ids(client):
            ids.setdefault(glued(pid), "")
    for cid, key in ids.items():
        it = defs.channel(cid) if defs else None
        if it is None and key and defs:
            it = defs.channel(key)
        ctx.catalogue[cid] = (key, it)
        if it is not None:
            names = [n for n in it.names if n]
            if names and names[-1] in ("Value",) and len(names) > 1:
                names = names[:-1]
            for k in range(len(names)):  # tier 0 full display path, 1 without the scope, 2.. shorter
                ctx.names.setdefault(norm(" ".join(names[k:])), []).append((k, cid))
    if project is not None:
        for key in project.channels:
            if key.startswith("custom/"):
                e = project.entries.get(key + "/name")
                if e is not None and e.value:
                    ctx.user[norm(e.value)] = glued(key)
                    ctx.catalogue.setdefault(glued(key), (key, None))
    return ctx


# ============================================================================ CSV reading


@dataclass
class Column:
    header: str
    unit: str = ""
    cid: str = ""                # canonical id when matched
    item: Optional[ed.Item] = None
    how: str = ""                # how it was matched
    values: array = field(default_factory=lambda: array("d"))
    texts_mapped: int = 0
    texts_unknown: int = 0
    converted: str = ""
    empty: int = 0

    @property
    def label(self) -> str:
        return self.cid or self.header


@dataclass
class Log:
    path: str
    encoding: str = ""
    delimiter: str = ""
    decimal: str = "."
    header_row: int = 0
    unit_row: bool = False
    skipped_lines: int = 0
    bad_rows: int = 0
    time_header: str = ""
    time_note: str = ""
    values_mode: str = ""
    columns: List[Column] = field(default_factory=list)
    time: List[float] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    by_id: Dict[str, Column] = field(default_factory=dict)
    _held: Dict[int, Tuple[Column, List[float]]] = field(default_factory=dict)  # by id() of the column
    hold_s: float = 1.0

    @property
    def n(self) -> int:
        return len(self.time)

    def held(self, col: Column) -> List[float]:
        """Values with empty cells filled by the last value, for at most hold_s seconds."""
        hit = self._held.get(id(col))
        if hit is None or hit[0] is not col:
            out, last, last_t = [], NAN, -math.inf
            for t, v in zip(self.time, col.values):
                if v - v == 0:  # finite
                    last, last_t = v, t
                    out.append(v)
                else:
                    out.append(last if t - last_t <= self.hold_s else NAN)
            hit = self._held[id(col)] = (col, out)
        return hit[1]


def binary_message(path: str) -> str:
    return (f"{path}: a binary log (.emuprolog or other). Its layout is not documented, so this script does not "
            f"read it. Export it to CSV first: Data Master, open the log, Graph Log toolbar, Export to CSV "
            f"[pdf: datamaster p41]; or DATA_MASTER.exe -csv-export \"<config>\" \"<log>\" with a config made by "
            f"the Auto Export Wizard [pdf: datamaster p69]. Then run this script on the .csv. Note: {UNTESTED}")


NUM = re.compile(r"^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$")
CLOCK = re.compile(r"^(\d+):(\d{1,2})(?::(\d{1,2}))?([.,]\d+)?$")


def is_num(cell: str) -> bool:
    return bool(NUM.match(cell.strip()))


def to_float(cell: str, decimal: str) -> float:
    c = cell.strip()
    if not c:
        return NAN
    if decimal == ",":
        c = c.replace(",", ".")
    try:
        return float(c)
    except ValueError:
        m = CLOCK.match(c)
        if m:
            h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
            frac = float("0." + m.group(4)[1:]) if m.group(4) else 0.0
            return (h * 3600 + mi * 60 + s + frac) if m.group(3) is not None else (h * 60 + mi + frac)
        return NAN


def split_rows(text: str, delim: str) -> List[List[str]]:
    reader = csv.reader(io.StringIO(text), delimiter=delim, quotechar='"', skipinitialspace=True)
    return [[c.strip() for c in row] for row in reader]


def sniff(lines: List[str]) -> Tuple[str, int]:
    best = (",", 1, -1.0)
    for delim in (";", "\t", ","):
        counts = [len(r) for r in split_rows("\n".join(lines), delim) if any(c for c in r)]
        if not counts:
            continue
        mode = max(set(counts), key=counts.count)
        score = counts.count(mode) / len(counts) * (mode > 1) + (mode > 1) * 0.001 * min(mode, 500)
        if score > best[2]:
            best = (delim, mode, score)
    return best[0], best[1]


HEADER_UNIT = re.compile(r"^(.*?)\s*[\[(]([^\])]*)[\])]\s*$")


def split_unit(header: str) -> Tuple[str, str]:
    if re.search(r"\S\[\d+\]$", header.strip()):
        return header.strip(), ""  # 'sensors/lambda[1]': an array index, not a unit
    m = HEADER_UNIT.match(header)
    if m and m.group(1):
        return m.group(1).strip(), m.group(2).strip()
    return header.strip(), ""


TIME_NAMES = {"time", "t", "timestamp", "time s", "log time", "logtime", "czas", "zeit", "seconds"}


def match_column(ctx: Context, name: str) -> Tuple[str, str]:
    """(canonical id, how) or ('', why not)."""
    text = name.strip().strip('"')
    if re.fullmatch(r"[A-Za-z][\w$\[\]]*(?:[/|.][\w$\[\]]+)+", text):
        path = glued(text.replace("|", "/").replace(".", "/"))
        if path in ctx.catalogue:
            return path, "id path"
        if ctx.defs is not None and ctx.defs.channel(path) is not None:
            ctx.catalogue[path] = ("", ctx.defs.channel(path))
            return path, "id path"
        if ctx.defs is None and "/" in path:
            ctx.catalogue[path] = ("", None)
            return path, "id path (not checked: no --client)"
        if path.startswith("custom/"):
            return path, "id path (user element)"
    key = norm(text)
    if key in ctx.user:
        return ctx.user[key], "user channel name"
    tiers = ctx.names.get(key, [])
    for tier in sorted({t for t, _ in tiers}):
        hits = sorted({cid for t, cid in tiers if t == tier})
        if len(hits) == 1:
            return hits[0], "display name"
        return "", f"ambiguous: {', '.join(hits[:4])}{' ...' if len(hits) > 4 else ''}"
    return "", "no channel of this name"


CHUNK_ROWS = 2048  # data rows parsed per column at a time


def parse_column(cells: Sequence[str], decimal: str, pl: Optional[ed.Paramlist], col: Column) -> array:
    """Cells of one column -> floats. A block of plain numbers goes through float() in one call;
    otherwise each cell is read as to_float() reads it: empty -> NaN (counted), h:mm:ss, option
    texts of the column's drop-down list (counted), anything else NaN (counted)."""
    fast = [c.replace(",", ".") for c in cells] if decimal == "," else cells
    try:
        out = array("d", map(float, fast))
        if math.isfinite(sum(out)):
            return out
    except ValueError:
        pass
    out = array("d")
    for x in cells:
        try:
            v = float(x)
            if v - v == 0:  # finite
                out.append(v)
                continue
        except ValueError:
            pass
        c = x.strip()
        if not c:
            out.append(NAN)
            col.empty += 1
            continue
        v = to_float(c, decimal)
        if not finite(v) and pl is not None:
            v = text_to_value(pl, c)
            if finite(v):
                col.texts_mapped += 1
            else:
                col.texts_unknown += 1
        elif not finite(v):
            col.texts_unknown += 1
        out.append(v)
    return out


def open_text(path: str, encoding: str):
    errors = "strict" if encoding == "utf-8" else "replace"
    return open(path, encoding=encoding, errors=errors, newline="")


def read_log(path: str, ctx: Context, rate: Optional[float], values: str, hold: float) -> Log:
    """Read a CSV export row by row into one array('d') per column (about 8 bytes per cell)."""
    p = Path(path)
    try:
        size = p.stat().st_size
        if size > MAX_LOG:
            die(f"{path}: larger than {MAX_LOG // 2**30} GB")
        with open(p, "rb") as fh:
            head = fh.read(4096)
    except OSError as error:
        die(f"{path}: {error.strerror or error}")
    if p.suffix.lower() == ".emuprolog" or (b"\x00" in head and not head.startswith((codecs.BOM_UTF16_LE,
                                                                                    codecs.BOM_UTF16_BE))):
        die(binary_message(path))
    if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        tries = [("utf-16", "UTF-16")]
    elif head.startswith(codecs.BOM_UTF8):
        tries = [("utf-8-sig", "UTF-8 with BOM")]
    else:
        tries = [("utf-8", "UTF-8"), ("cp1252", "Windows-1252")]
    for n, (encoding, label) in enumerate(tries):
        try:
            with open_text(path, encoding) as fh:
                return _read_rows(fh, path, label, ctx, rate, values, hold)
        except UnicodeDecodeError as error:
            if n == len(tries) - 1:
                die(f"{path}: not readable as {label} ({error.reason} at byte {error.start})")
        except OSError as error:
            die(f"{path}: {error.strerror or error}")
    raise AssertionError("unreachable")


def _read_rows(fh, path: str, encoding: str, ctx: Context, rate: Optional[float], values: str,
               hold: float) -> Log:
    log = Log(path, encoding=encoding, hold_s=hold)
    lines = []
    for _ in range(200):
        line = fh.readline()
        if not line:
            break
        lines.append(line)
    probe = [ln for ln in "".join(lines).splitlines()[:200] if ln.strip()][:60]
    if not probe:
        die(f"{path}: empty file")
    delim, ncols = sniff(probe)
    if ncols < 2:
        die(f"{path}: found no ',', ';' or tab separated columns; is this a CSV export?")
    log.delimiter = {",": "comma", ";": "semicolon", "\t": "tab"}[delim]
    fh.seek(0)
    reader = csv.reader(fh, delimiter=delim, quotechar='"', skipinitialspace=True)
    rows: List[List[str]] = []  # the first rows, stripped: header, unit row and a sample of the data

    def buffer(upto: int) -> None:
        while len(rows) < upto:
            row = next(reader, None)
            if row is None:
                return
            rows.append([c.strip() for c in row])

    buffer(206)
    header_at = None
    for i, row in enumerate(rows[:200]):
        cells = [c for c in row if c]
        if len(row) < max(2, int(ncols * 0.8)) or not cells:
            continue
        textish = sum(not is_num(c) for c in cells) / len(cells)
        nxt = [r for r in rows[i + 1:i + 6] if any(r)]
        numeric_after = [sum(is_num(c) for c in r if c) / max(1, len([c for c in r if c])) for r in nxt]
        if textish >= 0.5 and numeric_after and max(numeric_after) >= 0.5:
            header_at = i
            break
    if header_at is None:
        die(f"{path}: no header row (a row of names followed by rows of numbers) in the first 200 rows")
    log.header_row = header_at + 1
    log.skipped_lines = sum(1 for r in rows[:header_at] if any(r))
    header = rows[header_at]
    data_start = header_at + 1
    units = [""] * len(header)
    nxt = rows[data_start] if data_start < len(rows) else []
    cells = [c for c in nxt if c]
    if cells and sum(not is_num(c) for c in cells) / len(cells) >= 0.6 and all(len(c) <= 16 for c in cells):
        log.unit_row = True
        units = [c.strip("[]() ") for c in nxt] + [""] * (len(header) - len(nxt))
        data_start += 1
    decimal = "."
    if delim != ",":
        sample: List[str] = []
        k = data_start
        while True:  # the first 300 data rows
            buffer(k + 1)
            if k >= len(rows) or len(sample) >= 300:
                break
            if any(rows[k]):
                sample.append(rows[k])
            k += 1
        cells = [c for r in sample for c in r if c]
        commas = sum(bool(re.fullmatch(r"[+-]?\d+,\d+", c)) for c in cells)
        dots = sum(bool(re.fullmatch(r"[+-]?\d+\.\d+", c)) for c in cells)
        decimal = "," if commas > dots else "."
    log.decimal = decimal
    for i, h in enumerate(header):
        name, unit = split_unit(h)
        log.columns.append(Column(name or f"column {i + 1}", unit or (units[i] if i < len(units) else "")))
    width = len(log.columns)
    # time column
    t_idx = None
    for i, c in enumerate(log.columns):
        unit_is_time = c.unit.lower() in ("s", "ms", "us", "h:mm:ss")
        if norm(c.header) in TIME_NAMES or (unit_is_time and "time" in norm(c.header)):
            t_idx = i
            break
    for i, c in enumerate(log.columns):
        if i == t_idx:
            continue
        c.cid, c.how = match_column(ctx, c.header)
        if c.cid:
            c.item = ctx.item(c.cid)
            log.by_id.setdefault(c.cid, c)
    lists = [ctx.paramlist(c.cid) if (c.cid and i != t_idx) else None for i, c in enumerate(log.columns)]
    # data rows: the buffered ones, then the rest of the file, CHUNK_ROWS at a time
    chunk: List[List[str]] = []
    nrows = 0

    def flush() -> None:
        for c, pl, cells in zip(log.columns, lists, zip(*chunk)):
            c.values.extend(parse_column(cells, decimal, pl, c))
        chunk.clear()

    # h:mm:ss time cells are already seconds once parsed: never read them as ms below
    t_clock = t_idx is not None and any(len(r) > t_idx and CLOCK.match(r[t_idx]) for r in rows[data_start:])
    for source in (rows[data_start:], reader):
        for r in source:
            if not r or not (r[0].strip() or any(c.strip() for c in r)):
                continue
            if len(r) != width:
                log.bad_rows += 1
                r = (r + [""] * width)[:width]
            chunk.append(r)
            if len(chunk) >= CHUNK_ROWS:
                nrows += len(chunk)
                flush()
    nrows += len(chunk)
    if chunk:
        flush()
    del rows[:]
    if t_idx is not None:
        tc = log.columns[t_idx]
        t = tc.values
        scale = {"ms": 1e-3, "us": 1e-6, "min": 60.0, "h": 3600.0}.get(tc.unit.lower(), 1.0)
        good = [x for x in t if finite(x)]
        steps = sorted(b - a for a, b in zip(good, good[1:]) if b > a)
        guess = ""
        if t_clock:
            scale, guess = 1.0, ", h:mm:ss clock time"
        elif not tc.unit and steps and steps[len(steps) // 2] >= 1 and all(x == int(x) for x in good[:500]):
            scale, guess = 1e-3, ", no unit: whole numbers with steps of 1 or more read as ms [assumed]"
        log.time = [x * scale for x in t]
        log.time_header = tc.header
        log.time_note = f"column '{tc.header}'" + (guess or (f", unit {tc.unit} converted to s" if scale != 1 else
                                                             f", unit {tc.unit or 'none: seconds assumed'}"))
        good = [x for x in log.time if finite(x)]
        if len(good) > 2 and any(b < a for a, b in zip(good, good[1:])):
            log.notes.append("time column is not increasing everywhere (joined logs or a clock jump?)")
        for k in range(len(log.time)):
            if not finite(log.time[k]):
                log.time[k] = log.time[k - 1] if k else 0.0
        del log.columns[t_idx]
    else:
        hz = rate or 10.0
        log.time = [k / hz for k in range(nrows)]
        log.time_note = f"no time column found: {hz:g} Hz {'(--rate)' if rate else 'assumed (give --rate)'}"
    # raw or shown values
    mode = values
    if mode == "auto":
        lam = [c for c in log.columns if (c.item is not None and c.item.unit == "λ")
               or re.fullmatch(r"sensors/lambda\d", c.cid)]
        vals = [v for c in lam for v in c.values[:500] if finite(v)]
        if vals and statistics.median(vals) > 50:
            mode, log.values_mode = "raw", "raw (auto: lambda columns hold numbers above 50)"
        else:
            mode = "shown"
            log.values_mode = "shown values (auto: " + ("lambda columns look like λ)" if vals else
                                                        "no lambda column to test; assumed)")
    else:
        log.values_mode = f"{mode} (--values)"
    for c in log.columns:
        pl = ctx.paramlist(c.cid) if c.cid else None
        if mode == "raw" and c.item is not None and c.item.scaled() and pl is None:
            c.values = array("d", (c.item.display(v) if finite(v) else v for v in c.values))
            c.converted = "raw scaled by the definition"
        elif c.item is not None and c.unit and c.item.unit and c.unit != c.item.unit and pl is None:
            conv = ctx.units.converter(c.unit, c.item.unit)
            if conv is not None:
                c.values = array("d", (conv(v) if finite(v) else v for v in c.values))
                c.converted = f"{c.unit} -> {c.item.unit}"
            elif ctx.units.find(c.unit) is None or ctx.units.find(c.item.unit) is None or \
                    ctx.units.find(c.unit).quantity != ctx.units.find(c.item.unit).quantity:
                c.converted = f"unit '{c.unit}' differs from the definition '{c.item.unit}'; not converted"
    if not log.time:
        die(f"{path}: header found but no data rows")
    return log


def text_to_value(pl: ed.Paramlist, text: str) -> float:
    t = text.strip().strip('"').lower()

    def find(name: str) -> List[int]:
        return [v for v, o in pl.options.items() if o.name.lower() == name or o.label().lower() == name]

    if not pl.bitfield:
        hit = find(t)
        return float(hit[0]) if hit else NAN
    # bit field: option keys are bit numbers; one name or several give the sum of their bits
    hit = [b for b in find(t) if b >= 0]
    if hit:
        return float(1 << hit[0])
    parts = [x.strip() for x in re.split(r"[,;|+]", t) if x.strip()]
    total = 0
    for part in parts:
        hit = [b for b in find(part) if b >= 0]
        if not hit:
            return NAN
        total |= 1 << hit[0]
    return float(total) if parts else NAN


# ============================================================================ helpers


def load(args, need_client: bool = False, need_project: bool = False) -> Tuple[Context, Log]:
    ctx = make_context(args)
    if need_client and ctx.defs is None:
        die("needs --client DIR (or EMUPRO_CLIENT): names, scaling and option texts come from the client")
    if need_project and ctx.project is None:
        die("needs --project FILE: the project the log was recorded with (table axes and settings)")
    log = read_log(args.file, ctx, getattr(args, "rate", None), getattr(args, "values", "auto"),
                   getattr(args, "hold", 1.0))
    return ctx, log


def resolve(ctx: Context, log: Log, key: str) -> Optional[Column]:
    k = key.strip().strip('"').strip("'")
    if k in log.by_id:
        return log.by_id[k]
    alias = ALIASES.get(k.lower())
    if alias and alias in log.by_id:
        return log.by_id[alias]
    path = glued(k.replace("|", "/"))
    if path in log.by_id:
        return log.by_id[path]
    for c in log.columns:
        if c.header == k or norm(c.header) == norm(k):
            return c
    hits = sorted({cid for _, cid in ctx.names.get(norm(k), []) if cid in log.by_id})
    return log.by_id[hits[0]] if len(hits) == 1 else None


def col(log: Log, cid: str) -> Optional[Column]:
    return log.by_id.get(cid)


def rate(log: Log, vals: Sequence[float], window: float = 0.1) -> List[float]:
    out, t = [], log.time
    j = 0
    for i in range(len(vals)):
        while j < i and t[i] - t[j] > window:
            j += 1
        k = j if j < i else max(0, i - 1)
        dt = t[i] - t[k]
        out.append((vals[i] - vals[k]) / dt if dt > 0 and finite(vals[i]) and finite(vals[k]) else NAN)
    return out


def running(ctx: Context, log: Log, min_rpm: float) -> List[bool]:
    st = col(log, "engine/state")
    pl = ctx.paramlist("engine/state") if st else None
    run_val = next((v for v, o in pl.options.items() if o.name.lower() == "running"), None) if pl else None
    if st is not None and run_val is not None:
        h = log.held(st)
        return [v == run_val for v in h]
    rpm = col(log, "engine/rpm")
    if rpm is None:
        return [True] * log.n
    return [finite(v) and v >= min_rpm for v in log.held(rpm)]


def runs(mask: Sequence[bool]) -> List[Tuple[int, int]]:
    out, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(mask) - 1))
    return out


def pct(vals: List[float], p: float) -> float:
    if not vals:
        return NAN
    s = sorted(vals)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (k - lo)


def table(rows: List[List[str]], header: List[str]) -> str:
    widths = [max(len(str(x)) for x in col_) for col_ in zip(header, *rows)] if rows else [len(h) for h in header]
    lines = ["  ".join(str(h).ljust(w) for h, w in zip(header, widths))]
    lines += ["  ".join(str(x).ljust(w) for x, w in zip(r, widths)) for r in rows]
    return "\n".join(lines)


def value_text(ctx: Context, cid: str, v: float) -> str:
    if not finite(v):
        return "-"
    pl = ctx.paramlist(cid) if cid else None
    if pl is not None and v == int(v):
        t = pl.text(int(v))
        return f"{int(v)} {t}" if t else f"{int(v)} (not in {pl.name})"
    it = ctx.item(cid) if cid else None
    return fmt(v, it.decimals() if (it is not None and it.decimals() is not None) else 4)


class Out:
    """Text lines and a JSON object; prints the untested note once."""

    def __init__(self, args, log: Optional[Log] = None):
        self.args, self.lines, self.data = args, [f"note: {UNTESTED}"], {"untested": UNTESTED}
        self.tail: List[str] = []   # printed after the notes (a verdict that must come last)
        if log is not None:
            self.lines.append(f"log: {log.path}, {log.n} rows, {fmt(log.time[-1] - log.time[0], 2)} s, "
                              f"{len(log.columns)} channel columns")

    def done(self, ctx: Optional[Context] = None, log: Optional[Log] = None) -> None:
        notes = (ctx.notes if ctx else []) + (log.notes if log else [])
        if self.args.json:
            self.data["notes"] = notes
            print(json.dumps(ed.clean(self.data, 6), indent=1, ensure_ascii=False))
        else:
            print("\n".join(self.lines + [f"note: {n}" for n in dict.fromkeys(notes)] + self.tail))


# ============================================================================ filter expressions


_TOK = re.compile(r"""\s*(?:(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<str>"[^"]*"|'[^']*')|
    (?P<op><=|>=|==|!=|[<>()+\-*/,])|(?P<name>[A-Za-z_][A-Za-z0-9_]*))""", re.X)


class Expr:
    """Compile a filter to a function row -> float. Never uses eval."""

    def __init__(self, text: str, ctx: Context, log: Log):
        self.ctx, self.log, self.toks, self.p = ctx, log, [], 0
        s, pos = text.strip(), 0
        while pos < len(s):
            m = _TOK.match(s, pos)
            if not m or m.end() == pos:
                die(f"cannot read the filter near {s[pos:pos + 20]!r}")
            pos = m.end()
            kind, val = m.lastgroup, m.group(m.lastgroup)
            if kind == "str":
                kind, val = "name", val[1:-1]
            elif kind == "name" and val.lower() in ("and", "or", "not"):
                kind, val = "op", val.lower()
            self.toks.append((kind, val))
            while pos < len(s) and s[pos].isspace():
                pos += 1
        if not self.toks:
            die("empty filter")
        self.fn = self._or()
        if self.p != len(self.toks):
            die(f"unexpected {self.toks[self.p][1]!r} in the filter")

    def _peek(self):
        return self.toks[self.p] if self.p < len(self.toks) else ("eof", "")

    def _take(self, val=None):
        tok = self._peek()
        if val is not None and tok[1] != val:
            die(f"expected {val!r} in the filter, found {tok[1] or 'the end'!r}")
        self.p += 1
        return tok

    def _binary(self, sub, ops, make):
        a = sub()
        while self._peek()[0] == "op" and self._peek()[1] in ops:
            op = self._take()[1]
            a = make(op, a, sub())
        return a

    def _or(self):
        return self._binary(self._and, ("or",), lambda o, a, b: lambda i: or_(a(i), b(i)))

    def _and(self):
        return self._binary(self._not, ("and",), lambda o, a, b: lambda i: and_(a(i), b(i)))

    def _not(self):
        if self._peek() == ("op", "not"):
            self._take()
            a = self._not()
            return lambda i: not_(a(i))
        return self._cmp()

    def _cmp(self):  # a comparison with an empty (NaN) side is empty, not false
        cmp = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y,
               ">=": lambda x, y: x >= y, "==": lambda x, y: abs(x - y) < 1e-9, "!=": lambda x, y: abs(x - y) >= 1e-9}
        return self._binary(self._sum, tuple(cmp), lambda o, a, b: lambda i: cmp_(cmp[o], a(i), b(i)))

    def _sum(self):
        return self._binary(self._prod, ("+", "-"),
                            lambda o, a, b: (lambda i: a(i) + b(i)) if o == "+" else (lambda i: a(i) - b(i)))

    def _prod(self):
        return self._binary(self._unary, ("*", "/"), lambda o, a, b: (lambda i: a(i) * b(i)) if o == "*"
                            else (lambda i: a(i) / b(i) if b(i) else NAN))

    def _unary(self):
        if self._peek() == ("op", "-"):
            self._take()
            a = self._unary()
            return lambda i: -a(i)
        return self._atom()

    def _atom(self):
        kind, val = self._take()
        if kind == "num":
            v = float(val)
            return lambda i: v
        if (kind, val) == ("op", "("):
            a = self._or()
            self._take(")")
            return a
        if kind == "name":
            if val.lower() in ("abs", "d", "bit", "min", "max") and self._peek() == ("op", "("):
                return self._func(val.lower())
            c = self._channel(val)
            return lambda i: c[i]
        die(f"unexpected {val!r} in the filter")

    def _channel(self, key: str) -> List[float]:
        c = resolve(self.ctx, self.log, key)
        if c is None:
            die(f"filter: no column for {key!r} (see `channels`)")
        return self.log.held(c)

    def _func(self, name: str):
        self._take("(")
        if name == "d":
            kind, val = self._take()
            if kind != "name":
                die("d() takes a channel")
            dc = rate(self.log, self._channel(val))
            self._take(")")
            return lambda i: dc[i]
        fargs = [self._or()]
        while self._peek() == ("op", ","):
            self._take()
            fargs.append(self._or())
        self._take(")")
        if name == "abs":
            return lambda i: abs(fargs[0](i))
        if name == "bit":
            if len(fargs) != 2:
                die("bit() takes (channel, bit number)")
            a, b = fargs

            def bit(i: int) -> float:
                x, n = a(i), b(i)
                return float(int(x) >> int(n) & 1) if finite(x) and finite(n) else NAN
            return bit
        f = min if name == "min" else max

        def pick(i: int) -> float:
            vals = [x(i) for x in fargs]
            return NAN if any(v != v for v in vals) else f(vals)
        return pick

    def mask(self) -> List[bool]:
        out = []
        for i in range(self.log.n):
            try:
                v = self.fn(i)
            except (ValueError, OverflowError, TypeError, ZeroDivisionError):
                v = 0.0
            out.append(truth(v))
        return out


def select(ctx: Context, log: Log, args) -> List[bool]:
    m = [True] * log.n
    t0, t1 = getattr(args, "t_from", None), getattr(args, "t_to", None)
    if t0 is not None or t1 is not None:
        m = [(t0 is None or t >= t0) and (t1 is None or t <= t1) for t in log.time]
    if getattr(args, "where", None):
        m = [a and b for a, b in zip(m, Expr(args.where, ctx, log).mask())]
    return m


def pick(ctx: Context, log: Log, spec: Optional[str], default: Sequence[str]) -> List[Column]:
    if not spec:
        return [c for c in (col(log, d) for d in default) if c is not None] or log.columns[:8]
    out = []
    for key in [k for k in spec.split(",") if k.strip()]:
        c = resolve(ctx, log, key)
        if c is None:
            die(f"no column for '{key.strip()}' (see `channels`)")
        out.append(c)
    return out


CORE = ("engine/rpm", "sensors/map", "engine/efficiencyLoad", "sensors/tps1", "sensors/lambda1",
        "fuel/lambdaTarget", "ignition/angle", "sensors/clt")


# ============================================================================ info, channels, stats, show


def cmd_info(args) -> int:
    ctx, log = load(args)
    o = Out(args, log)
    matched = [c for c in log.columns if c.cid]
    unmatched = [c for c in log.columns if not c.cid]
    steps = [b - a for a, b in zip(log.time, log.time[1:]) if b > a]
    step = statistics.median(steps) if steps else NAN
    detected = [
        ("encoding", log.encoding), ("column separator", log.delimiter), ("decimal mark", repr(log.decimal)),
        ("header row", f"line {log.header_row} of the CSV rows ({log.skipped_lines} line(s) before it skipped)"),
        ("unit row", "yes" if log.unit_row else "no"), ("time", log.time_note),
        ("median time step", f"{fmt(step, 4)} s ({fmt(1 / step, 1) if finite(step) and step else '-'} Hz)"),
        ("values", log.values_mode),
        ("rows with another column count", str(log.bad_rows)),
        ("columns matched", f"{len(matched)} of {len(log.columns)}"),
    ]
    o.lines += ["detected and assumed:"] + [f"  {k}: {v}" for k, v in detected]
    empties = [(c, c.empty / max(1, log.n)) for c in log.columns if c.empty]
    if empties:
        o.lines.append(f"  empty cells: {len(empties)} column(s) have some (channels at lower rates, 'Same as channel' "
                       f"export [assumed]); held for up to {fmt(log.hold_s)} s where a row needs every channel")
    conv = [c for c in log.columns if c.converted]
    for c in conv:
        o.lines.append(f"  {c.label}: {c.converted}")
    texts = [c for c in log.columns if c.texts_mapped or c.texts_unknown]
    for c in texts:
        o.lines.append(f"  {c.label}: {c.texts_mapped} option texts mapped to numbers, {c.texts_unknown} cells not "
                       f"readable")
    hows = {}
    for c in matched:
        hows[c.how] = hows.get(c.how, 0) + 1
    if hows:
        o.lines.append("  matched by: " + ", ".join(f"{k} {v}" for k, v in hows.items()))
    if unmatched:
        o.lines.append("unmatched columns (not used by any analysis):")
        o.lines += [f"  '{c.header}': {c.how}" for c in unmatched[:args.limit]]
        if len(unmatched) > args.limit:
            o.lines.append(f"  ... {len(unmatched) - args.limit} more")
    o.data.update({"file": log.path, "rows": log.n, "detected": dict(detected),
                   "matched": {c.header: c.cid for c in matched}, "unmatched": {c.header: c.how for c in unmatched},
                   "converted": {c.label: c.converted for c in conv}})
    o.done(ctx, log)
    return 0


def cmd_channels(args) -> int:
    ctx, log = load(args)
    o = Out(args, log)
    rows, data = [], []
    rx = re.compile(args.pattern, re.I) if args.pattern else None
    for c in log.columns:
        it = c.item
        name = it.display_path if it is not None else ""
        if rx and not (rx.search(c.header) or rx.search(c.cid) or rx.search(name)):
            continue
        vals = [v for v in c.values if finite(v)]
        pl = ctx.paramlist(c.cid) if c.cid else None
        unit = (it.unit if it is not None else "") or c.unit
        enum = f"{pl.name}{' (bits)' if pl.bitfield else ''}" if pl else ""
        lo, hi = (min(vals), max(vals)) if vals else (NAN, NAN)
        rows.append([c.header[:34], c.cid or "-", unit or "-", enum or "-",
                     value_text(ctx, c.cid, lo), fmt(statistics.fmean(vals)) if vals and not pl else "-",
                     value_text(ctx, c.cid, hi), f"{100 * c.empty / max(1, log.n):.0f}%"])
        data.append({"header": c.header, "id": c.cid, "name": name, "unit": unit, "enum": enum, "min": lo,
                     "max": hi, "empty_share": c.empty / max(1, log.n), "matched_by": c.how})
    o.lines.append(table(rows, ["column", "id", "unit", "enum", "min", "mean", "max", "empty"]))
    o.data["channels"] = data
    o.done(ctx, log)
    return 0


def cmd_stats(args) -> int:
    ctx, log = load(args)
    cols = pick(ctx, log, args.channels, CORE)
    mask = select(ctx, log, args)
    o = Out(args, log)
    o.lines.append(f"rows selected: {sum(mask)} of {log.n}" + (f" where {args.where}" if args.where else ""))
    rows, data = [], []
    for c in cols:
        vals = [v for v, m in zip(c.values, mask) if m and finite(v)]
        if not vals:
            rows.append([c.label, "0", "-", "-", "-", "-", "-", "-"])
            continue
        r = [c.label, str(len(vals)), fmt(min(vals)), fmt(pct(vals, 5)), fmt(statistics.fmean(vals)),
             fmt(pct(vals, 50)), fmt(pct(vals, 95)), fmt(max(vals))]
        rows.append(r)
        data.append(dict(zip(["channel", "n", "min", "p5", "mean", "median", "p95", "max"],
                             [c.label, len(vals), min(vals), pct(vals, 5), statistics.fmean(vals), pct(vals, 50),
                              pct(vals, 95), max(vals)])))
    o.lines.append(table(rows, ["channel", "n", "min", "p5", "mean", "median", "p95", "max"]))
    o.data["stats"] = data
    o.done(ctx, log)
    return 0


def every(time: Sequence[float], idx: List[int], step: Optional[float]) -> List[int]:
    """The first row in each step-wide slot counted from the first selected row. Slots, not the gap
    to the last kept row: with a gap test, float sums (36.2 + 0.1 > 36.3) drop rows and the kept
    rows drift off the requested grid."""
    if not step or step <= 0 or not idx:
        return idx
    t0, kept, last = time[idx[0]], [], -1
    for i in idx:
        slot = math.floor((time[i] - t0) / step + 1e-6)
        if slot > last:
            kept.append(i)
            last = slot
    return kept


def cmd_show(args) -> int:
    if args.every is not None and not (math.isfinite(args.every) and args.every > 0):
        die(f"--every {fmt(args.every)}: give a step of more than 0 s")
    ctx, log = load(args)
    cols = pick(ctx, log, args.channels, CORE)
    mask = select(ctx, log, args)
    if args.at is not None:
        mask = [m and abs(t - args.at) <= args.window for m, t in zip(mask, log.time)]
    idx = every(log.time, [i for i, m in enumerate(mask) if m], args.every)
    o = Out(args, log)
    span = [f"{fmt(log.time[idx[0]], 3)} to {fmt(log.time[idx[-1]], 3)} s"] if idx else []
    if args.every:
        span.append(f"one row per {fmt(args.every)} s")
    o.lines.append(f"rows: {len(idx)}" + (f" ({', '.join(span)})" if span else "")
                   + (f"; first {args.max_rows} shown (--max-rows)" if len(idx) > args.max_rows else ""))
    rows, data = [], []
    for i in idx[:args.max_rows]:
        cells = [value_text(ctx, c.cid, c.values[i]) if finite(c.values[i]) else "." for c in cols]
        rows.append([fmt(log.time[i], 3)] + cells)
        data.append({"t": log.time[i], **{c.label: c.values[i] for c in cols}})
    o.lines.append(table(rows, ["t s"] + [c.label for c in cols]))
    o.lines.append("'.' = empty cell (channel not sampled in that row)")
    o.data["rows"] = data
    o.done(ctx, log)
    return 0


# ============================================================================ events

EVENT_TYPES = [  # kind, regex on the paramlist name of a logged channel
    ("cut", r"^e(RpmLimiterState|CylindersCutSource|FuelCutSource|OverboostProtectionState)$"),
    ("protection", r"^eEngProt\w*State$"),
    ("sync", r"^eSyncState$"),
    ("checklight", r"^eCheckLightSource$"),
    ("errors", r"(Diagnostics|DiagFlags|DiagnosticFlags|ErrorFlags|Errors|SystemDiagnostic\d*|FlagsDetails\d*)$"),
    ("ecu", r"^e(ResetCause|FlashDriveState)$"),
]
COUNTERS = re.compile(r"(syncLostCount|resetCount|cpuOverruns|overruns|transmissionErrors|receptionErrors|"
                      r"ErrorsCounter|rejectedSpikes)$")


def bit_names(pl: ed.Paramlist, v: int) -> List[str]:
    named, rest = pl.bits(v)
    return [o.name for _, o in named] + ([f"unknown bits 0x{rest:x}"] if rest else [])


def is_problem(text: str) -> bool:
    low = text.lower()
    return "error" in low and "no error" not in low


def cmd_events(args) -> int:
    ctx, log = load(args, need_client=True)
    kinds = set(k.strip() for k in args.kind.split(",")) if args.kind else None
    o = Out(args, log)
    found, problem = [], False
    for c in log.columns:
        pl = ctx.paramlist(c.cid) if c.cid else None
        kind = None
        if pl is not None:
            kind = next((k for k, rx in EVENT_TYPES if re.search(rx, pl.name)), "all")
        elif c.cid and COUNTERS.search(c.cid):
            kind = "counter"
        elif c.cid == "engine/checkLight":
            kind = "checklight"
        if kind is None or (kind == "all" and not (kinds and "all" in kinds)) \
                or (kinds and "all" not in kinds and kind not in kinds):
            continue
        prev, changes, total = None, [], 0  # changes: the first --per-channel only; total: all of them
        for t, v in zip(log.time, c.values):
            if not finite(v):
                continue
            if prev is not None and v != prev:
                text = None
                if kind == "counter":
                    if v > prev:
                        text = f"{fmt(prev)} -> {fmt(v)} (+{fmt(v - prev)})"
                        problem = True
                elif pl is not None and pl.bitfield:
                    a, b = int(prev), int(v)
                    on, off = bit_names(pl, b & ~a), bit_names(pl, a & ~b)
                    text = " ".join([f"+{x}" for x in on] + [f"-{x}" for x in off])
                    if kind == "errors" and on:
                        problem = True
                else:
                    now = value_text(ctx, c.cid, v)
                    text = f"{value_text(ctx, c.cid, prev)} -> {now}"
                    if kind in ("errors", "sync") and is_problem(now):
                        problem = True
                if text is not None:
                    total += 1
                    if len(changes) < args.per_channel:
                        changes.append((t, text))
            prev = v
        if total:
            found.append((c, kind, changes, total))
    o.lines.append(f"channels with changes: {len(found)} (kinds: cut, protection, sync, checklight, errors, ecu, "
                   f"counter; --kind all adds every other enum channel)")
    data = []
    for c, kind, changes, total in found:
        o.lines.append(f"{kind}: {c.label} ({c.item.display_path if c.item else c.header}), {total} change(s)")
        for t, text in changes:
            o.lines.append(f"  {fmt(t, 3):>10} s  {text}")
        if total > len(changes):
            o.lines.append(f"  ... {total - len(changes)} more")
        data.append({"channel": c.label, "kind": kind, "count": total,
                     "changes": [{"t": t, "text": x} for t, x in changes]})
    episodes = cut_episodes(ctx, log)
    if episodes:
        o.lines.append(f"cut episodes ({len(episodes)}): cylinder cut % or fuel cut source not zero")
        for e in episodes[:args.limit]:
            o.lines.append(f"  {fmt(e['start'], 3)} s for {fmt(e['duration'], 3)} s, RPM max {fmt(e['rpm_max'], 0)}: "
                           f"{'; '.join(e['sources']) or 'source not logged'}")
    o.data.update({"events": data, "cut_episodes": episodes})
    o.done(ctx, log)
    return 1 if problem else 0


def cut_episodes(ctx: Context, log: Log) -> List[dict]:
    cut, fcs = col(log, "engine/cylinderCut"), col(log, "fuel/cutSource")
    if cut is None and fcs is None:
        return []
    hc = log.held(cut) if cut else [0.0] * log.n
    hf = log.held(fcs) if fcs else [0.0] * log.n
    mask = [(finite(a) and a > 0) or (finite(b) and b != 0) for a, b in zip(hc, hf)]
    rpm = log.held(col(log, "engine/rpm")) if col(log, "engine/rpm") else [NAN] * log.n
    srcs = [x for x in (col(log, "engine/cylinderCutSource"), fcs, col(log, "engine/rpmLimiter/state")) if x]
    out = []
    for a, b in runs(mask):
        texts = []
        for s in srcs:
            vals = {v for v in log.held(s)[a:b + 1] if finite(v) and v != 0}
            texts += [f"{s.label} = {value_text(ctx, s.cid, v)}" for v in sorted(vals)]
        rp = [v for v in rpm[a:b + 1] if finite(v)]
        out.append({"start": log.time[a], "duration": log.time[b] - log.time[a], "rpm_max": max(rp) if rp else NAN,
                    "sources": texts})
    return out


# ============================================================================ clipped


def project_value(ctx: Context, path: str) -> Optional[float]:
    if ctx.project is None or ctx.defs is None:
        return None
    raw = ctx.project.raw(path)
    it = ctx.defs.item_by_id(path)
    return it.display(raw) if (raw is not None and it is not None) else None


def sensor_limits(ctx: Context, cid: str) -> List[Tuple[str, float]]:
    """Fail-safe values and calibration table ends of the sensor behind a channel, from the project."""
    key = ctx.project_key(cid)
    if not key or ctx.project is None or ctx.defs is None:
        return []
    out = []
    for p, e in ctx.project.entries.items():
        if not p.startswith(key + "/") or p.count("/") - key.count("/") > 2:
            continue
        last = p.rsplit("/", 1)[-1]
        if last.startswith("failSafe") and e.kind == "variable":
            v = project_value(ctx, p)
            if v is not None:
                out.append((f"fail-safe value ({p})", v))
        if last == "calibration" and e.table is not None and e.table.values:
            it = ctx.defs.item_by_id(p)
            if it is not None:
                vals = [it.display(x) for x in e.table.values]
                out += [(f"calibration table minimum ({p})", min(vals)),
                        (f"calibration table maximum ({p})", max(vals))]
    return out


OWN_LIMITS = ("its maximum", "its minimum")


def flat_runs(idx: Sequence[int], vals: Sequence[float], level: float, tol: float) -> Tuple[int, List[Tuple[int, int]]]:
    """Samples within tol of level, and the runs of them on consecutive rows (a row that is not
    running or not sampled ends a run): (count, [(first row, last row)])."""
    lo, hi = level - tol, level + tol
    hits = list(compress(idx, map(and_, map(lo.__le__, vals), map(hi.__ge__, vals))))
    out, start, prev = [], -2, -2
    for i in hits:
        if i != prev + 1:
            if start >= 0:
                out.append((start, prev))
            start = i
        prev = i
    if start >= 0:
        out.append((start, prev))
    return len(hits), out


def cmd_clipped(args) -> int:
    ctx, log = load(args)
    run = running(ctx, log, args.min_rpm)
    o = Out(args, log)
    found = []
    running_rows = [i for i, r in enumerate(run) if r]
    chosen = pick(ctx, log, args.channels, ()) if args.channels else [
        c for c in log.columns if c.cid.startswith(("sensors/", "resources/")) or (not c.cid and not args.no_unmatched)]
    for c in chosen:
        if c.cid and ctx.paramlist(c.cid) is not None:
            continue
        it = c.item
        if it is not None and it.type in ("bool",):
            continue
        if len(running_rows) < 10:
            break
        vals = list(itemgetter(*running_rows)(c.values))
        idx = running_rows
        if not math.isfinite(sum(vals)):  # empty cells: keep the sampled rows only
            idx = [i for i, x in zip(running_rows, vals) if x - x == 0]
            vals = [x for x in vals if x - x == 0]
        if len(idx) < 10:
            continue
        distinct = set(vals)
        if len(distinct) <= args.min_distinct:  # too few values to be a live signal next to a flat level
            continue
        lo, hi = min(vals), max(vals)
        ordered = sorted(vals)
        step = (it.multiplier / it.divider) if it is not None else 0.0
        tol = max(step / 2, 1e-9)
        checks = [("its maximum", hi), ("its minimum", lo)]
        if it is not None and it.maximum is not None:
            checks.append(("the definition maximum", it.display(it.maximum)))
        if it is not None and it.minimum is not None:
            checks.append(("the definition minimum", it.display(it.minimum)))
        checks += sensor_limits(ctx, c.cid) if c.cid else []
        for what, level in checks:
            if bisect.bisect_right(ordered, level + tol) - bisect.bisect_left(ordered, level - tol) < 2:
                continue  # one sample or none at this level: no run
            count, flat = flat_runs(idx, vals, level, tol)
            long = [(a, b) for a, b in flat if log.time[b] - log.time[a] >= args.min_time]
            if not long:
                continue
            live = len({round(x, 6) for x in distinct if abs(x - level) > tol})
            if live < args.min_distinct:
                continue
            if what in OWN_LIMITS and any(abs(level - x[1]) <= tol for x in checks[2:]):
                continue  # reported under the named limit
            found.append({"channel": c.label, "level": level, "what": what, "runs": len(long),
                          "seconds": sum(log.time[b] - log.time[a] for a, b in long), "share": count / len(idx),
                          "first": log.time[long[0][0]], "range_end": what not in OWN_LIMITS})
    o.lines.append(f"criteria: sensor and input channels (sensors/, resources/, unmatched columns; or --channels), "
                   f"engine running, runs of at least {fmt(args.min_time)} s at exactly a definition limit, the "
                   f"project's fail-safe value or a calibration table end (or, with --all, the column's own max or "
                   f"min), while the channel takes {args.min_distinct} or more other values elsewhere [assumed "
                   f"thresholds]")
    flagged = [f for f in found if f["range_end"]]
    own = [f for f in found if not f["range_end"]]
    for f in flagged + (own if args.all else []):
        if not f["range_end"]:
            meaning = ("resting at the end of its own range: an end stop (throttle closed or wide open, standstill) "
                       "or a sensor out of range; compare with channels that should move with it")
        elif "max" in f["what"] or "min" in f["what"]:
            meaning = ("the sensor or its calibration has run out of range: the true value is beyond this, the flat "
                       "line is not a stable reading")
        else:
            meaning = "the ECU substitutes this when the sensor fails: not a reading"
        o.lines.append(f"{f['channel']}: at {fmt(f['level'])} = {f['what']} for {fmt(f['seconds'], 2)} s in "
                       f"{f['runs']} run(s), first at {fmt(f['first'], 3)} s ({100 * f['share']:.1f} % of running "
                       f"samples); {meaning}")
    if not flagged:
        o.lines.append("no clipped channel found")
    if own and not args.all:
        o.lines.append(f"{len(own)} flat run(s) at a channel's own minimum or maximum (end stops, standstill: "
                       f"{', '.join(dict.fromkeys(f['channel'] for f in own))}) not listed; --all lists them")
    o.data["clipped"] = flagged
    o.data["at_own_limit"] = own
    o.done(ctx, log)
    return 1 if flagged else 0


# ============================================================================ ve


@dataclass
class VeSetup:
    table_path: str
    mode: str
    lam: Column
    stt: Optional[Column]
    ve_used: Column
    target: Column
    target_delayed: bool


def load_sensor_clipped(ctx: Context, log: Log, load_type: Optional[str], warn: List[str]) -> List[bool]:
    """Rows where sensors/map sits at a calibration table end, a definition limit or its fail-safe
    value (the levels clipped checks). Only for a MAP based efficiency load."""
    no = [False] * log.n
    if load_type is not None and not re.search(r"map|pressure", load_type, re.I):
        return no
    c = col(log, "sensors/map")
    if c is None:
        warn.append("sensors/map not logged: samples with a clipped load sensor not removed")
        return no
    it = c.item
    levels = [level for _, level in sensor_limits(ctx, c.cid)]
    if it is not None:
        levels += [it.display(x) for x in (it.minimum, it.maximum) if x is not None]
    if not levels:
        warn.append("no calibration table, limit or fail-safe value known for sensors/map: clipping not checked")
        return no
    tol = max((it.multiplier / it.divider) / 2 if it is not None else 0.0, 1e-9)
    return [finite(v) and any(abs(v - level) <= tol for level in levels) for v in log.held(c)]


def delivery_masks(ctx: Context, log: Log, args, warn: List[str]) -> List[Tuple[str, Optional[List[bool]]]]:
    """(reason, rows) where the fuel system is at a limit: injector duty near 100 %, a fuel correction
    source bit that names a limit ('too long'), rail pressure well below its target, or a short term
    trim state at its maximum or minimum. Texts are read from the client's lists. A None mask: the
    check could not run (its channel is not logged)."""
    H, out = log.held, []
    duty = [c for c in log.columns if re.fullmatch(r"fuel/rail\d+/injDutyCycle\w*", c.cid)]
    for c in duty:
        out.append((f"injector duty {fmt(args.max_duty)} % or more ({c.cid}) [assumed]",
                    [finite(v) and v >= args.max_duty for v in H(c)]))
    if not duty:
        out.append((f"injector duty {fmt(args.max_duty)} % or more (fuel/railN/injDutyCycleAvg or Max not logged)",
                    None))
    src, pl = col(log, "fuel/corrections/source"), ctx.paramlist("fuel/corrections/source")
    bits = {b: o.name for b, o in pl.options.items() if re.search(r"too long|limit", o.name, re.I)} if pl else {}
    if src is not None and bits:
        mask = sum(1 << b for b in bits)
        out.append((f"fuel correction source {', '.join(bits.values())} [enum: eFuelCorrectionSource]",
                    [finite(v) and int(v) & mask != 0 for v in H(src)]))
    rails = 0
    for n in range(1, 5):
        target, actual = col(log, f"fuel/rail{n}/highPressTarget"), col(log, f"sensors/fuelHighPress{n}")
        if target is None or actual is None:
            continue
        rails += 1
        out.append((f"rail {n} pressure more than {fmt(args.rail_drop)} % below its target [assumed]",
                    [finite(t) and finite(a) and t > 0 and a < t * (1 - args.rail_drop / 100)
                     for t, a in zip(H(target), H(actual))]))
    for k in (1, 2):
        cid = f"fuel/shortTermTrim/state{k}"
        st, spl = col(log, cid), ctx.paramlist(cid)
        at_limit = {v for v, o in spl.options.items() if re.search(r"\b(maximum|minimum)\b", o.name, re.I)} \
            if spl else set()
        if st is not None and at_limit:
            out.append((f"short term trim {k} at its limit [enum: eShortTermFuelTrimState]",
                        [finite(v) and int(v) in at_limit for v in H(st)]))
    if not duty and not rails and src is None:
        warn.append("injector duty, rail pressure and fuel/corrections/source not logged: fuel delivery limits "
                    "not checked")
    return out


def setting_list(defs: ed.Defs, path: str) -> Optional[ed.Paramlist]:
    """The drop-down list of a project setting, named by the definition item's type."""
    it = defs.item_by_id(path)
    return defs.paramlist(it.type) if (it is not None and it.type) else None


def option_value(pl: Optional[ed.Paramlist], *names: str) -> Optional[int]:
    if pl is None:
        return None
    for v, o in pl.options.items():
        if o.name.lower() in [n.lower() for n in names]:
            return v
    return None


VE_TEXT = """VE_new = VE_used x (lambda_measured / lambda_target) x (1 + STT/100) x (1 + LTT/100)
(lambda.md section 11)
Every step is [assumed]: the vendor documents the inputs, not the fuel equation.
  1 fuel ~ 1/target. Test: trims off, change a target cell by 5 % at a steady point; fuel/volume changes by 1/1.05.
  2 air mass linear in VE (load types 0-2 only). Test: engine/intakeAirMass / engine/volumetricEff constant at fixed
    MAP, charge temperature and RPM.
  3 trims as factors (1 + STT/100)(1 + LTT/100), positive = more fuel. Test: log correction1 against
    sensors/lambda1 - fuel/shortTermTrim/lambdaTarget; use --stt-sign -1 if a positive trim removes fuel.
  4 logged VE does not include the trims; LTT should be off or cleared before logging (VE Tuner how-to)."""


def cmd_ve(args) -> int:
    ctx, log = load(args, need_client=True, need_project=True)
    defs, proj = ctx.defs, ctx.project
    o = Out(args, log)
    o.lines += VE_TEXT.splitlines()
    warn: List[str] = []
    load_type = proj.raw("engine/efficiencyLoadType")
    lt_pl = setting_list(defs, "engine/efficiencyLoadType")
    lt_text = lt_pl.text(load_type) if (lt_pl and load_type is not None) else None
    if lt_text and "air mass" in lt_text.lower():
        die(f"efficiency load type is '{lt_text}': VE is not used with this load type "
            f"[help: engine#efficiencyLoadType]")
    mode_raw = proj.raw("engine/volumetricEff/bank2Mode")
    mode_pl = setting_list(defs, "engine/volumetricEff/bank2Mode")
    mode = mode_pl.text(mode_raw) if (mode_pl and mode_raw is not None) else None
    if mode is None:
        why = ("the project has no engine/volumetricEff/bank2Mode value" if mode_raw is None else
               f"the bank 2 mode list of engine/volumetricEff/bank2Mode is not in {defs.project_file.name}"
               if mode_pl is None else f"bank 2 mode value {mode_raw} is not an option of {mode_pl.name}")
        if args.bank == 2:
            die(f"--bank 2: {why}; cannot tell which table bank 2 uses")
        warn.append(f"{why}: bank 2 mode taken as Disabled (VE_used from engine/volumetricEff)")
        mode = "Disabled"
    base_v, corr_v = option_value(mode_pl, "Bank 2 base"), option_value(mode_pl, "Bank 2 correction")
    if args.bank == 2 and base_v is None and corr_v is None:
        die(f"--bank 2: {mode_pl.name} has no 'Bank 2 base' or 'Bank 2 correction' option; cannot tell which "
            f"table bank 2 uses")
    if args.bank == 1:
        table_path = "engine/volumetricEff/base"
    elif mode_raw == base_v:
        table_path = "engine/volumetricEff/bank2Base"
    elif mode_raw == corr_v:
        table_path = "engine/volumetricEff/bank2Corr"
    else:
        die(f"--bank 2 but the bank 2 table mode is '{mode}': both banks use the base table; use --bank 1 "
            f"(with --lambda avg or the sensor of the bank you want)")
    n = args.lambda_sensor or str(args.bank)
    lam = col(log, "sensors/lambda1" if n == "avg" else f"sensors/lambda{n}")
    if n == "avg":
        l1, l2 = col(log, "sensors/lambda1"), col(log, "sensors/lambda2")
        if not (l1 and l2):
            die("--lambda avg needs sensors/lambda1 and sensors/lambda2 in the log")
        lam = Column("lambda 1&2 average", cid="lambda_avg")
        lam.values = array("d", [(a + b) / 2 for a, b in zip(log.held(l1), log.held(l2))])
    if lam is None:
        die(f"no column sensors/lambda{n} in the log")
    stt = col(log, "fuel/shortTermTrim/correctionAverage" if n == "avg" else f"fuel/shortTermTrim/correction{n}")
    ve_id = f"engine/volumetricEff/bank{args.bank}" if mode != "Disabled" else "engine/volumetricEff"
    ve_used = col(log, ve_id)
    if ve_used is None:
        die(f"no column {ve_id} in the log (VE_used; bank1/bank2 exist only when bank 2 mode is not Disabled "
            f"[def: engine/volumetricEff/bank1])")
    target = col(log, "fuel/shortTermTrim/lambdaTarget")
    delayed = target is not None
    if target is None:
        target = col(log, "fuel/lambdaTarget")
        if target is None:
            die("no lambda target column (fuel/shortTermTrim/lambdaTarget or fuel/lambdaTarget)")
    entry = proj.get(table_path)
    if entry is None or entry.table is None:
        die(f"{table_path}: not in the project")
    tbl = entry.table
    item = defs.item(table_path)
    ax_x, ax_y = tbl.axes.get("x"), tbl.axes.get("y")
    if ax_x is None or ax_y is None:
        die(f"{table_path}: needs X and Y axes")
    xcol, ycol = col(log, glued(ax_x.channel)), col(log, glued(ax_y.channel))
    if xcol is None or ycol is None:
        die(f"axis channels {ax_x.channel} and {ax_y.channel} must be in the log")
    xit, yit = defs.channel(ax_x.channel), defs.channel(ax_y.channel)
    xs = [xit.display(v) if xit else v for v in ax_x.values]
    ys = [yit.display(v) if yit else v for v in ax_y.values]
    stt_on = proj.raw("fuel/shortTermTrim/enable") == 1
    # --- per-row inputs (held values for slower channels)
    H = log.held
    lamv, tgt, vev = H(lam) if lam.cid != "lambda_avg" else list(lam.values), H(target), H(ve_used)
    x_l, y_l = H(xcol), H(ycol)
    sttv = H(stt) if stt else [0.0] * log.n
    if stt_on and stt is None:
        warn.append("short term trim is enabled in the project but its correction is not logged: trims ignored")
    ltt = col(log, "fuel/longTermTrim/correction")
    lttv = H(ltt) if ltt else [0.0] * log.n
    if ltt is not None and any(finite(v) and abs(v) > 0.05 for v in ltt.values):
        warn.append("long term trim correction is not zero in the log: the VE Tuner how-to asks for LTT to be applied "
                    "or cleared before logging [pdf: howto-ve p6]; its factor is applied here")
    elif proj.raw("fuel/longTermTrim/enable") == 1 and ltt is None:
        warn.append("long term trim is enabled in the project and its correction is not logged: results are biased "
                    "by the learned values [pdf: howto-ve p6]")
    # --- filters, each with its basis
    excluded: Dict[str, int] = {}       # rows a check removed that no earlier check had removed
    flagged: Dict[str, Optional[int]] = {}   # rows a check flags on its own; None: not checked
    keep = [True] * log.n

    def drop(name: str, mask: Optional[Sequence[bool]]) -> Optional[Sequence[bool]]:
        """Remove the rows of mask; None (the check could not run) is listed as not checked."""
        if mask is None:
            flagged.setdefault(name, None)
            excluded.setdefault(name, 0)
            return None
        cnt = alone = 0
        for i, bad in enumerate(mask):
            if bad:
                alone += 1
                if keep[i]:
                    keep[i] = False
                    cnt += 1
        excluded[name] = excluded.get(name, 0) + cnt
        flagged[name] = (flagged.get(name) or 0) + alone
        return mask

    def enum_filter(cid: str, name: str, ok: Callable[[int], bool], missing: str = "") -> None:
        c = col(log, cid)
        if c is None:
            if missing:
                warn.append(missing)
            drop(name, None)
            return
        drop(name, [not (finite(v) and ok(int(v))) for v in H(c)])

    st = col(log, "engine/state")
    run_val = option_value(ctx.paramlist("engine/state"), "Running")
    drop("engine not Running (cranking, stopped) [enum: eEngineState]",
         [v != run_val for v in H(st)] if st is not None and run_val is not None else None)
    # load and RPM beyond the VE table: the edge cells would absorb an error they do not cause
    high = xs[0] + 0.75 * (xs[-1] - xs[0])  # high load: the top quarter of the load axis [assumed]
    high_rows = [i for i in range(log.n) if keep[i] and finite(x_l[i]) and x_l[i] >= high]
    clipped_rows = drop("load sensor at a calibration end, definition limit or fail-safe value (clipped: true load "
                        "unknown) [assumed, see clipped]", load_sensor_clipped(ctx, log, lt_text, warn))
    beyond = drop("load or RPM beyond the ends of the VE table axes",
                  [not (finite(a) and finite(b) and xs[0] <= a <= xs[-1] and ys[0] <= b <= ys[-1])
                   for a, b in zip(x_l, y_l)])
    lost = sum(1 for i in high_rows if beyond[i] or (clipped_rows is not None and clipped_rows[i]))
    if high_rows and lost / len(high_rows) >= 0.2:
        warn.append(f"{lost} of {len(high_rows)} high-load samples (load {fmt(high)} or more) removed because the "
                    f"load sensor is clipped or the load is beyond the table: the fuel error at high load cannot be "
                    f"attributed to VE from this log")
    limited = [(name, drop(name, mask)) for name, mask in delivery_masks(ctx, log, args, warn)]
    hits = {name: (excluded[name], flagged[name]) for name, mask in limited if mask is not None and flagged[name]}
    if hits:
        warn.append(f"fuel delivery at a limit in {sum(r for r, _ in hits.values())} sample(s) the VE estimate would "
                    f"otherwise use ({'; '.join(f'{k}: {r} removed, {f} flagged' for k, (r, f) in hits.items())}): "
                    f"excluded, the fuel error there is not a VE error")
    lam_ids = [1, 2] if n == "avg" else [int(n)]
    for k in lam_ids:
        ok = option_value(ctx.paramlist(f"sensors/lambda{k}/diagnostics"), "OK")
        enum_filter(f"sensors/lambda{k}/diagnostics", f"lambda {k} diagnostics not OK [enum: eLambdaDiagnostics]",
                    lambda v, ok=ok: v == ok, f"sensors/lambda{k}/diagnostics not logged: fail-safe or warm-up "
                    f"samples cannot be removed")
        src = proj.raw(f"sensors/lambda[{k}]/source")
        src_pl = setting_list(defs, f"sensors/lambda[{k}]/source")
        src_text = src_pl.text(src) if (src_pl and src is not None) else ""
        m = re.search(r"Internal controller (\d)", src_text or "")
        if m:
            cid = f"resources/lambdaControllers{m.group(1)}/heaterState"
            reg = option_value(ctx.paramlist(cid), "Regulation")
            enum_filter(cid, f"controller {m.group(1)} heater not in Regulation [assumed, lambda.md section 2]",
                        lambda v, reg=reg: v == reg, f"{cid} not logged: heater state not checked")
    stt_state = col(log, f"fuel/shortTermTrim/state{1 if n == 'avg' else n}")
    pl = ctx.paramlist(f"fuel/shortTermTrim/state{1 if n == 'avg' else n}")
    if stt_on:
        active = {v for v, o_ in (pl.options.items() if pl else []) if not re.match(r"(Blocked|Suspended|Disabled)",
                                                                                   o_.name)}
        enum_filter(f"fuel/shortTermTrim/state{1 if n == 'avg' else n}",
                    "short term trim not trimming (blocked, suspended) [enum: eShortTermFuelTrimState]",
                    lambda v: v in active, "short term trim state not logged: blocked or suspended samples kept")
    elif stt_state is not None:
        off = option_value(pl, "Disabled")
        drop("short term trim state not Disabled while off in the project",
             [finite(v) and v != off for v in H(stt_state)])
    film_off = option_value(ctx.paramlist("fuel/film/state"), "Disabled")
    film = col(log, "fuel/film/state")
    film_corr = [c for c in log.columns if re.fullmatch(r"fuel/film/correctionCyl\d+", c.cid)]
    if film is not None:
        fc = [H(c) for c in film_corr]
        drop("fuel film active and film corrections not near 0 [enum: eFuelFilmState]",
             [not (v == film_off or (fc and all(finite(x[i]) and abs(x[i]) <= args.film_tol for x in fc)))
              for i, v in enumerate(H(film))])
    else:
        warn.append("fuel/film/state not logged: film transients not removed")
        drop("fuel film active and film corrections not near 0 [enum: eFuelFilmState]", None)
    for cid, name in (("engine/cylinderCut", "cylinders cut"), ("fuel/cutSource", "fuel cut [enum: eFuelCutSource]")):
        c = col(log, cid)
        if c is None:
            warn.append(f"{cid} not logged: {name} samples not removed")
            drop(name, None)
        else:
            drop(name, [not finite(v) or v != 0 for v in H(c)])
    src = col(log, "fuel/corrections/source")
    spl = ctx.paramlist("fuel/corrections/source")
    if src is not None and spl is not None:
        allowed = {b for b, o_ in spl.options.items() if o_.name in ("Short term trim", "Long term trim")
                   or (args.allow_ethanol and o_.name == "Ethanol content")}
        mask_ok = sum(1 << b for b in allowed)
        drop("other fuel corrections active (after-start, warm-up, knock, launch ...) [enum: eFuelCorrectionSource]",
             [not finite(v) or int(v) & ~mask_ok != 0 for v in H(src)])
    else:
        warn.append("fuel/corrections/source not logged: samples with other fuel corrections are kept")
        drop("other fuel corrections active (after-start, warm-up, knock, launch ...) [enum: eFuelCorrectionSource]",
             None)
    vsrc = col(log, "engine/volumetricEff/correctionsSource")
    if vsrc is not None:
        drop("VE corrections active (switched VVT adder is inside the logged VE) [assumed, lambda.md section 11]",
             [finite(v) and v != 0 for v in H(vsrc)])
    clt = col(log, "sensors/clt")
    drop(f"coolant below {fmt(args.min_clt)} C [assumed]",
         [not finite(v) or v < args.min_clt for v in H(clt)] if clt is not None else None)
    # transients: rates within the trim limits, then the recovery delay
    rpm_rate_max = project_value(ctx, "fuel/shortTermTrim/engRpmRateMax") if args.rpm_rate is None else args.rpm_rate
    load_rate_max = (project_value(ctx, "fuel/shortTermTrim/engLoadRateMax") if args.load_rate is None
                     else args.load_rate)
    recovery = project_value(ctx, "fuel/shortTermTrim/recoveryDelay") if args.recovery is None else args.recovery
    rr = col(log, "engine/rpmRate")
    lr = col(log, "engine/efficiencyLoadRate")
    rpm_rate = H(rr) if rr else rate(log, H(col(log, "engine/rpm")) if col(log, "engine/rpm") else y_l)
    load_rate = H(lr) if lr else rate(log, x_l)
    trans = [(finite(a) and rpm_rate_max is not None and abs(a) > rpm_rate_max) or
             (finite(b) and load_rate_max is not None and abs(b) > load_rate_max) for a, b in zip(rpm_rate, load_rate)]
    last_bad, settle = -math.inf, []
    for i, bad in enumerate(trans):
        if bad:
            last_bad = log.time[i]
        settle.append(bad or log.time[i] - last_bad < (recovery or 0))
    drop(f"transient: |RPM rate| > {fmt(rpm_rate_max)} rpm/s or |load rate| > {fmt(load_rate_max)} %/s, plus "
         f"{fmt(recovery)} s recovery (project trim limits)", settle)
    drop("lambda outside --lambda-min/--lambda-max or inputs missing",
         [not (finite(a) and finite(b) and finite(c_) and b > 0 and args.lambda_min <= a <= args.lambda_max)
          for a, b, c_ in zip(lamv, tgt, vev)])
    # --- delay alignment when only the undelayed target is logged
    shift = 0.0
    if not delayed:
        shift = args.delay
        warn.append(f"fuel/shortTermTrim/lambdaTarget not logged: fuel/lambdaTarget used and lambda read "
                    f"{fmt(shift)} s "
                    f"later (--delay) [pdf: howto-ve p5]")
    times = log.time
    later = [bisect.bisect_left(times, t + shift) for t in times] if shift else list(range(log.n))
    if shift:
        drop(f"lambda {fmt(shift)} s later (--delay) past the end of the log, not a number or outside "
             f"--lambda-min/--lambda-max",
             [j >= log.n or not (finite(lamv[j]) and args.lambda_min <= lamv[j] <= args.lambda_max)
              for j in later])
    weights = [(cell_weights(xs, a), cell_weights(ys, b)) for a, b in zip(x_l, y_l)]
    drop("no VE table cell for the load or RPM (not a number)", [cx is None or cy is None for cx, cy in weights])
    # --- accumulate per cell (bilinear weights)
    rows_n, cols_n = len(ys), len(xs)
    wsum = [[0.0] * cols_n for _ in range(rows_n)]
    fsum = [[0.0] * cols_n for _ in range(rows_n)]
    used = 0
    for i in range(log.n):
        if not keep[i]:
            continue
        lm = lamv[later[i]]
        stt_v = sttv[i] if finite(sttv[i]) else 0.0
        ltt_v = lttv[i] if finite(lttv[i]) else 0.0
        factor = (lm / tgt[i]) * (1 + args.stt_sign * stt_v / 100) * (1 + ltt_v / 100)
        cx, cy = weights[i]
        used += 1
        for r, wr in cy:
            for cc, wc in cx:
                w = wr * wc
                wsum[r][cc] += w
                fsum[r][cc] += w * factor
    o.lines.append(f"table: {table_path} ({mode if args.bank == 2 else 'base'}), {rows_n} x {cols_n}, X "
                   f"{ax_x.channel}, Y {ax_y.channel}; lambda {n}, STT {stt.cid if stt else 'not logged'}, VE_used "
                   f"{ve_id}, target {target.cid}{' (delayed by the trim lambda delay)' if delayed else ''}")
    o.lines.append(f"samples: {log.n} rows, {used} used. Exclusions, each counted separately: 'flagged' = rows the "
                   f"check flags on its own, 'removed' = rows no earlier check had removed; '-' = not checked:")
    o.lines.append(f"  {'flagged':>7}  {'removed':>7}  exclusion")
    o.lines += [f"  {'-' if flagged.get(name) is None else flagged[name]:>7}  "
                f"{'-' if flagged.get(name) is None else cnt:>7}  {name}" for name, cnt in excluded.items()]
    layers, _, _ = tbl.shape
    if layers > 1:
        warn.append(f"{table_path} has {layers} layers; only layer z=0 is proposed")
    o.lines += [f"warning: {w}" for w in warn]
    cells, rows_out = [], []
    thin = small = 0
    for r in range(rows_n):
        for cc in range(cols_n):
            w = wsum[r][cc]
            if w < args.min_samples:
                thin += w > 0
                continue
            f = fsum[r][cc] / w
            cur = item.display(tbl.cell(0, r, cc)) if item else tbl.cell(0, r, cc)
            if table_path.endswith("bank2Corr"):
                new_v = ((1 + cur / 100) * f - 1) * 100
                change = new_v - cur
                cap = args.max_step
                new_v = cur + max(-cap, min(cap, change))
                pct_change = new_v - cur
            else:
                new_v = cur * f
                lim = cur * args.max_step / 100
                new_v = cur + max(-lim, min(lim, new_v - cur))
                pct_change = (new_v / cur - 1) * 100 if cur else NAN
            if abs(pct_change) < args.min_change:
                small += 1
                continue
            raw, shown = item.raw_value(new_v) if item else (round(new_v), new_v)
            cells.append({"row": r, "col": cc, "z": 0, "value": round(shown, 6)})
            rows_out.append([f"r{r} {fmt(ys[r])}", f"c{cc} {fmt(xs[cc])}", fmt(w, 1), fmt(cur), fmt(cur * f if not
                             table_path.endswith("bank2Corr") else ((1 + cur / 100) * f - 1) * 100), fmt(shown),
                             f"{pct_change:+.1f}"])
    o.lines.append(f"cells changed: {len(cells)} (min weighted samples {fmt(args.min_samples)}, step cap "
                   f"{fmt(args.max_step)} % [assumed defaults], smaller changes than {fmt(args.min_change)} % left)")
    if rows_out:
        o.lines.append(table(rows_out, ["Y (row)", "X (col)", "samples", "current", "computed", "proposed",
                                        "change" if not table_path.endswith("bank2Corr") else "change pts"]))
    changes = {"title": f"VE from {Path(log.path).name} (emupro_log.py ve, untested reader)",
               "changes": [{"path": table_path, "cells": cells,
                            "reason": "lambda / target x trims, lambda.md section 11; every step assumed"}]}
    if args.out:
        out = Path(args.out)
        if out.exists():
            die(f"{out}: exists; this tool never overwrites")
        if out.resolve() in (Path(log.path).resolve(), Path(ed.split_selector(args.project)[0]).resolve()):
            die("--out must differ from the inputs")
        with open(out, "x", encoding="utf-8") as fh:
            json.dump(changes, fh, indent=1)
        o.lines.append(f"wrote {out}: emupro_project.py apply {args.project} {out} -o NEW.emupro --client DIR")
    if cells:
        verdict = f"verdict: {len(cells)} cells changed"
    else:
        why = [f"{small} cell(s) with enough samples changed less than {fmt(args.min_change)} %"] if small else []
        why += [f"{thin} cell(s) with fewer than {fmt(args.min_samples)} weighted samples"] if thin else []
        verdict = "verdict: no usable VE change in this log" + (f" ({'; '.join(why)})" if why else
                                                                 " (no samples left after the exclusions)")
    o.tail.append(verdict)
    o.data.update({"table": table_path, "used": used, "excluded": excluded, "flagged": flagged, "warnings": warn,
                   "changes": changes, "cells_below_min_change": small, "cells_below_min_samples": thin,
                   "verdict": verdict})
    o.done(ctx, log)
    return 0


def cell_weights(axis: List[float], v: float) -> Optional[List[Tuple[int, float]]]:
    if not finite(v) or not axis:
        return None
    if len(axis) == 1 or v <= axis[0]:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    k = bisect.bisect_right(axis, v) - 1
    span = axis[k + 1] - axis[k]
    f = (v - axis[k]) / span if span else 0.0
    return [(k, 1 - f), (k + 1, f)]


# ============================================================================ decode


def cmd_decode(args) -> int:
    client = ed.client_of(args, "option texts are read from the client's definition files")
    if args.project and args.version:
        die("give --project or --version, not both")
    if args.project:
        project = ed.open_selected(args.project, client)
        defs, notes = ed.defs_for(client, project)
        notes = ([project.resolved] if project.resolved else []) + notes
        why = (f"from project version {project.version} of {project.label()}" if project.version
               else f"the newest; {project.label()} has no version attribute")
    else:
        defs = ed.load(client, args.version or ed.newest_key(client))
        notes = list(defs.notes)
        why = (f"from --version {args.version}" if args.version else
               "the newest in the client; give --project or --version for a log from older firmware")
    name = args.enum
    pl = defs.paramlist(name)
    where = name
    if pl is None:
        it = defs.channel(glued(name.replace("|", "/"))) or defs.item(name)
        if it is None or not it.type or defs.paramlist(it.type) is None:
            die(f"'{name}' is neither a drop-down list name nor a channel with one")
        pl, where = defs.paramlist(it.type), f"{name} ({it.display_path}, list {it.type})"
    try:
        v = int(float(args.value))
    except (ValueError, OverflowError):
        die(f"value '{args.value}' is not a number")
    kind = "bit field" if pl.bitfield else "list"
    lines = [f"note: {UNTESTED}"] + [f"note: {n}" for n in dict.fromkeys(notes)]
    lines += [f"definition used: project0_{defs.key}.xml ({why})", f"{where}, {kind}"]
    data: dict = {"untested": UNTESTED, "list": pl.name, "value": v, "definition": f"project0_{defs.key}.xml",
                  "definition_source": why, "notes": list(dict.fromkeys(notes))}
    if pl.bitfield:
        named, rest = pl.bits(v)
        bits = [(b, o.name) for b, o in named]
        lines.append(f"{v} = 0x{v:X}" + (": none set" if not v else ", bits set:"))
        lines += [f"  bit {b}: {t}" for b, t in bits]
        if rest:
            lines.append(f"  unknown bits 0x{rest:X}")
        data["bits"] = {b: t for b, t in bits}
    else:
        o = pl.get(v)
        lines.append(f"{v} = {o.label() if o else 'not in the list'}")
        data["text"] = o.label() if o else None
    if args.json:
        print(json.dumps(ed.clean(data, 6), indent=1, ensure_ascii=False))
    else:
        print("\n".join(lines))
    return 0


# ============================================================================ match


def interp(xs: List[float], ys_: List[float], grid: List[List[float]], x: float, y: float) -> float:
    cx, cy = cell_weights(xs, x), cell_weights(ys_, y)
    if cx is None or cy is None:
        return NAN
    return sum(wr * wc * grid[r][c] for r, wr in cy for c, wc in cx)


def cmd_match(args) -> int:
    ctx, log = load(args, need_client=True, need_project=True)
    defs, proj = ctx.defs, ctx.project
    o = Out(args, log)
    run = running(ctx, log, args.min_rpm)
    dur = max(1e-9, log.time[-1] - log.time[0])
    against, ok_points = 0, 0
    # 1. logged channels versus the project's log rates
    off, rate_rows, absent = [], [], []
    counts = {c.label: log.n - c.empty for c in log.columns if c.cid}
    fixed_rate = len(set(counts.values())) <= 1
    for c in log.columns:
        if not c.cid:
            continue
        key = ctx.project_key(c.cid)
        if not key or key not in proj.channels:
            continue
        base, custom = proj.channels[key]
        rates = [ed.number(x) for x in (base, custom) if ed.number(x)]
        if not rates:
            off.append(c.cid)
            continue
        if not fixed_rate:
            est = counts[c.label] / dur
            if not any(r / 1.6 <= est <= r * 1.6 for r in rates):
                rate_rows.append(f"{c.cid}: about {fmt(est, 1)} Hz in the log, {base or 'off'}/{custom or 'off'} Hz "
                                 f"in the project")
    for key, (base, _custom) in proj.channels.items():
        if (ed.number(base) or 0) >= 25 and glued(key) not in log.by_id:
            absent.append(glued(key))
    matched = len([c for c in log.columns if c.cid and ctx.project_key(c.cid)])
    o.lines.append(f"channels: {matched} logged columns are in the project's channel list; {len(off)} of them have "
                   f"no log rate in the project (Base and Custom empty)")
    o.lines += [f"  logged but off in the project: {x}" for x in off[:15]]
    against += 1
    ok_points += not off
    if fixed_rate:
        o.lines.append("  all columns have the same number of values: a fixed-rate export, rates not compared")
    else:
        against += 1
        ok_points += len(rate_rows) <= max(1, matched // 10)
        o.lines += [f"  rate differs: {x}" for x in rate_rows[:15]]
    if absent:
        o.lines.append(f"  {len(absent)} channels logged at 25 Hz or more in the project are not in the CSV (an "
                       f"export of selected channels only?)")
    # 2. tables whose own channel is logged with its axes: the log should follow the table
    for path, e in proj.entries.items():
        if e.table is None or glued(path) not in log.by_id:
            continue
        t = e.table
        ax = [t.axes.get("x"), t.axes.get("y")]
        if ax[0] is None or len(t.axes) > 2 or t.shape[0] > 1:
            continue
        it = defs.item(path)
        if it is None:
            continue
        cols_ = [col(log, glued(a.channel)) if a else None for a in ax]
        if cols_[0] is None or (ax[1] is not None and cols_[1] is None):
            continue
        xit = defs.channel(ax[0].channel)
        xs = [xit.display(v) if xit else v for v in ax[0].values]
        if ax[1] is not None:
            yit = defs.channel(ax[1].channel)
            ys_ = [yit.display(v) if yit else v for v in ax[1].values]
        else:
            ys_ = [0.0]
        _, rows_n, cols_n = t.shape
        grid = [[it.display(t.cell(0, r, c)) for c in range(cols_n)] for r in range(rows_n)]
        logged = log.by_id[glued(path)]
        hx = log.held(cols_[0])
        hy = log.held(cols_[1]) if cols_[1] else [0.0] * log.n
        diffs = []
        for i in range(log.n):
            if run[i] and finite(logged.values[i]):
                exp = interp(xs, ys_, grid, hx[i], hy[i])
                if finite(exp):
                    diffs.append(abs(logged.values[i] - exp))
        if len(diffs) < 20:
            continue
        span = max(max(map(max, grid)) - min(map(min, grid)), it.multiplier / it.divider)
        tol = max(it.multiplier / it.divider, 0.02 * span)
        share = sum(d <= tol for d in diffs) / len(diffs)
        against += 1
        ok_points += share >= 0.8
        o.lines.append(f"table {path}: logged value within {fmt(tol)} of the project table at the logged axes in "
                       f"{100 * share:.0f} % of {len(diffs)} samples "
                       f"(median difference {fmt(statistics.median(diffs))})")
    # 3. axis ranges of the main tables
    for path in ("engine/volumetricEff/base", "fuel/lambdaTarget/base", "ignition/angle/base"):
        e = proj.get(path)
        if e is None or e.table is None:
            continue
        for name, ax in e.table.axes.items():
            c = col(log, glued(ax.channel))
            it = defs.channel(ax.channel)
            if c is None or not ax.values:
                continue
            lo, hi = (it.display(ax.values[0]), it.display(ax.values[-1])) if it else (ax.values[0], ax.values[-1])
            vals = [v for v, r in zip(c.values, run) if r and finite(v)]
            if not vals:
                continue
            out = sum(not (lo <= v <= hi) for v in vals) / len(vals)
            o.lines.append(f"axis {path} {name} ({ax.channel}) {fmt(lo)}..{fmt(hi)}: "
                           f"log {fmt(min(vals))}..{fmt(max(vals))}, "
                           f"{100 * out:.1f} % of running samples outside")
    verdict = "cannot tell (nothing to compare)" if against == 0 else \
        "fits" if ok_points == against else "does not fit" if ok_points <= against / 2 else "partly fits"
    o.lines.append(f"verdict: {verdict} ({ok_points} of {against} checks agree) [assumed thresholds]")
    o.data.update({"verdict": verdict, "checks": against, "agree": ok_points, "logged_but_off": off,
                   "rate_differs": rate_rows})
    o.done(ctx, log)
    return 1 if verdict == "does not fit" else 0


# ============================================================================ main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emupro_log.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    common.add_argument("--json", action="store_true", help="machine-readable output")
    logargs = argparse.ArgumentParser(add_help=False)
    logargs.add_argument("file", help="CSV exported by Data Master or the EMU PRO client")
    logargs.add_argument("--project", metavar="FILE",
                         help="project the log was recorded with (#TEXT inside a base map); with --client a "
                              "shipped base map name or a unique part of it (S54B32) also works")
    logargs.add_argument("--version", help="definition version when there is no --project (0.261.5 or 261_05)")
    logargs.add_argument("--rate", type=float, help="Hz to assume when there is no time column (default 10)")
    logargs.add_argument("--values", choices=("auto", "shown", "raw"), default="auto",
                         help="cells hold shown values or raw integers (default auto, see --help)")
    logargs.add_argument("--hold", type=float, default=1.0,
                         help="hold a value over empty cells for at most s (default 1)")
    logargs.add_argument("--min-rpm", type=float, default=400, help="RPM counted as running when engine/state is not "
                         "logged (default 400) [assumed]")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, helptext, example, func):
        p = sub.add_parser(name, parents=[common, logargs], help=helptext, description=f"{helptext}. {UNTESTED}.",
                           epilog=f"example: {example}")
        p.set_defaults(func=func)
        return p

    p = add("info", "what the reader detected and assumed", "emupro_log.py info run.csv --client DIR", cmd_info)
    p.add_argument("--limit", type=int, default=40, help="unmatched columns listed (default 40)")
    p = add("channels", "columns with id, unit, enum, min/mean/max",
            "emupro_log.py channels run.csv lambda --client DIR",
            cmd_channels)
    p.add_argument("pattern", nargs="?", help="regular expression on header, id or display name")
    for name, helptext, example, func in (
            ("stats", "min, percentiles, mean of channels where a condition holds",
             "emupro_log.py stats run.csv -c rpm,map --where 'rpm > 3000' --client DIR", cmd_stats),
            ("show", "rows around a time or where a condition holds",
             "emupro_log.py show run.csv --at 812.4 -c rpm,map,lambda1 --client DIR", cmd_show)):
        p = add(name, helptext, example, func)
        p.add_argument("--channels", "-c", help="comma-separated ids, names or aliases (default: a core set)")
        p.add_argument("--where", help="filter expression (see --help of the script)")
        p.add_argument("--from", dest="t_from", type=float, help="start time s")
        p.add_argument("--to", dest="t_to", type=float, help="end time s")
        if name == "show":
            p.add_argument("--at", type=float, help="time s to show rows around (combined with --from, --to and --where)")
            p.add_argument("--window", type=float, default=1.0, help="s either side of --at (default 1)")
            p.add_argument("--every", type=float, help="one row per this many s, on a grid from the first selected row")
            p.add_argument("--max-rows", type=int, default=60)
    p = add("events", "state changes and flags behind cuts and faults, decoded from the client's lists",
            "emupro_log.py events run.csv --client DIR", cmd_events)
    p.add_argument("--kind", help="comma-separated: cut, protection, sync, checklight, errors, ecu, counter, all")
    p.add_argument("--per-channel", type=int, default=12, help="changes listed per channel (default 12)")
    p.add_argument("--limit", type=int, default=40, help="cut episodes listed (default 40)")
    p = add("clipped", "channels flat at a limit, a fail-safe value or a calibration end",
            "emupro_log.py clipped run.csv --project car.emupro --client DIR", cmd_clipped)
    p.add_argument("--min-time", type=float, default=0.5, help="s at one value to count (default 0.5) [assumed]")
    p.add_argument("--min-distinct", type=int, default=10, help="other values the channel must take, so that it is "
                   "a live signal (default 10) [assumed]")
    p.add_argument("--channels", "-c", help="check these channels instead (ids, names or aliases)")
    p.add_argument("--no-unmatched", action="store_true", help="skip columns not matched to a definition id")
    p.add_argument("--all", action="store_true", help="also list channels resting at their own minimum or maximum "
                   "(end stops such as a closed throttle, standstill)")
    p = add("ve", "VE correction per cell from lambda, target and trims (lambda.md section 11; all steps assumed)",
            "emupro_log.py ve run.csv --project car.emupro --client DIR --out ve.json", cmd_ve)
    p.add_argument("--bank", type=int, choices=(1, 2), default=1, help="VE table: 1 base, 2 the bank 2 table of the "
                   "project's bank 2 mode (default 1)")
    p.add_argument("--lambda", dest="lambda_sensor", choices=("1", "2", "3", "4", "avg"),
                   help="sensor (default: the bank number); avg = mean of 1 and 2 with Correction average")
    p.add_argument("--min-samples", type=float, default=20, help="weighted samples per cell (default 20) [assumed]")
    p.add_argument("--max-step", type=float, default=10, help="cap per cell, %% (default 10) [assumed]")
    p.add_argument("--min-change", type=float, default=0.5, help="leave cells that change less, %% (default 0.5)")
    p.add_argument("--min-clt", type=float, default=70, help="coolant C (default 70) [assumed]")
    p.add_argument("--rpm-rate", type=float, help="rpm/s transient limit (default: project fuel/shortTermTrim/"
                   "engRpmRateMax)")
    p.add_argument("--load-rate", type=float, help="%%/s transient limit (default: project engLoadRateMax)")
    p.add_argument("--recovery", type=float, help="s after a transient (default: project recoveryDelay)")
    p.add_argument("--delay", type=float, default=0.5, help="s from fuel to sensor, used only when the delayed "
                   "trim target is not logged (default 0.5) [assumed]")
    p.add_argument("--lambda-min", type=float, default=0.6, help="ignore lambda below (default 0.6)")
    p.add_argument("--lambda-max", type=float, default=1.5, help="ignore lambda above (default 1.5)")
    p.add_argument("--max-duty", type=float, default=95, help="injector duty %%: samples at or above are excluded "
                   "as a delivery limit (default 95) [assumed]")
    p.add_argument("--rail-drop", type=float, default=10, help="%% below the rail pressure target counted as a "
                   "delivery limit (default 10) [assumed]")
    p.add_argument("--film-tol", type=float, default=0.1,
                   help="uL: film corrections counted as 0 (default 0.1) [assumed]")
    p.add_argument("--allow-ethanol", action="store_true", help="keep samples with the Ethanol content correction "
                   "(only when ethanol content is steady)")
    p.add_argument("--stt-sign", type=float, choices=(1.0, -1.0), default=1.0,
                   help="-1 if the lambda.md section 6 test shows a positive trim removes fuel")
    p.add_argument("--out", help="write a changes JSON for emupro_project.py apply (never overwrites)")
    p = add("match", "does this log plausibly come from this project",
            "emupro_log.py match run.csv --project car.emupro --client DIR", cmd_match)
    p = sub.add_parser("decode", parents=[common], help="text of a value of a drop-down list or channel",
                       description=f"Text of a value of a drop-down list or channel. {UNTESTED}.",
                       epilog="example: emupro_log.py decode eFuelCutSource 130 --client DIR")
    p.add_argument("enum", help="list name (eFuelCutSource) or channel id (fuel/cutSource)")
    p.add_argument("value")
    p.add_argument("--project", metavar="FILE", help="take the definition version from this project (FILE or "
                   "BASEMAP#NAME), as the other subcommands do")
    p.add_argument("--version", help="definition version (default the newest)")
    p.set_defaults(func=cmd_decode)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
