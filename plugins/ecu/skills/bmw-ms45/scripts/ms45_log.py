#!/usr/bin/env python3
"""Read and analyse datalogs of Siemens MS45.0 and MS45.1.

Offline, standard library only; needs ms45_defs.py next to it. Never talks to an ECU and never writes a file.
Tested on synthetic logs with the channel names of the two public ADX files. No log from a car was available: every
threshold is [assumed], and each one is an option or named below.

Logs read
  TunerPro RT CSV export: title line and units row optional; comma, semicolon or tab; decimal comma.
  Other CSV files with a header line, such as a DME log joined with an external wideband.
  TunerPro's own recordings (.xdl, .adl) are not read: open them in TunerPro and export CSV.

Subcommands
  info       duration, sample rate, gaps, channel mapping, health of the sensors, full load pulls; with --xdf and
             --bin the software
  channels   every column: key, unit, min/mean/max, constant, stuck
  stats      min/percentiles/mean of channels where --where holds
  show       channels as a downsampled table
  events     lambda off target, trims, knock voltage of one cylinder, timing below the RON maps, load past the map axes,
             air and injection time at full load against the image, injector duty, VANOS, the pulls, throttle closed at full
             pedal, limiter, sensors, battery, overrun, gaps
  trims      short-term trim by rpm and load cell
  histogram  any channel over rpm and load
With --json the cells of trims and histogram carry the row and col that a changes file of ms45_bin.py uses for that map
("map"). Without an image there is no map, and no row and col.

Columns are matched by the ADX value id or title, never by position. Every command says what it matched;
--map key="column name" overrides it (repeatable). --where takes a small expression, never eval:
  rpm > 5000 and pedal > 80    abs(stft1) > 8    d(pedal) > 40    "Load (mg/stk)" > 300

Lambda. AFR-BANK1/2 are taken as measured only on MS45.1, which has wideband sensors before the catalyst. On MS45.0
they are refused: that DME has narrowband sensors, so the number cannot be a measurement of a rich mixture. The
software comes from --bin, or from --variant. An external wideband (--map wb1="column") comes first on both. The target
comes from the image: ip_lamb_fl__n when the pedal is above ip_pv_max_fl__n, ip_lamb_bas_1 elsewhere. The DME does not
log its target, and ip_lamb_cop may ask for more fuel than both.

What is never used for fuel, and is named in the output instead:
  lambda   rows in which a column stands still while rpm moves, fuel cuts aside; a column that does not go lean in a fuel cut,
           copies the setpoint, is in another unit, or is off by one factor in warm closed loop cruise (an AFR scale for another fuel). Without a fuel cut
           or a cruise in the log the column is used with a WARNING that it is not proven.
  trims    rows at the controller limit (c_lam_min/max on MS45.0, c_lam_out_min/max on MS45.1, -25 and 28 % without an
           image), with a bank resting at 0, or with a frozen trim. A cell with rows at the limit shows limit! and no number.
  load     rows after the air meter or load signal fails, with air mass at the end of id_maf_tab, or with a load that
           does not fit air mass / rpm. An air meter voltage that does not fit id_maf_tab means another image was running.
  overrun  rows without injection time, and rows with a released pedal above 1200 rpm.
trims and histogram stop with exit code 2 when a fault covers the log; --anyway shows the numbers with the fault named.
In events, info, trims and the sensor checks an empty cell between two readings up to 1 s apart (three row steps in a
slow log) holds the last one, as for a slower wideband joined with the log. Longer empty stretches are not checked;
events and info name such columns.
A cell such as 3,500 is left out with a WARNING when nothing in the file proves the decimal mark. Learned trims are not
in the log. A file of several joined recordings is read as long as the headers name the same
columns in the same units, in any order; what follows another header is left out.

Exit codes: 0 ok; 1 events found a problem; 2 bad input (the reason, and notes on how the log was read, on
stderr); 3 internal error, a bug in this script; 130 interrupted.
"""

from __future__ import annotations

import argparse
import array
import bisect
import copy
import csv
import datetime
import io
import itertools
import json
import math
import operator
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, NamedTuple, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before ms45_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms45_defs as md  # noqa: E402

MAX_LOG = 256 * 1024 * 1024
NAN = math.nan


class LogError(md.ToolError):
    """Bad input: printed as one line, exit code 2."""


# ============================================================================ channel names

def norm(text: str) -> str:
    """'Engine Speed (rpm)' -> 'engine speed'. Exact comparison only, after this."""
    s = text.replace("\ufeff", "").strip().lower().replace("\u00b0", "")
    s = re.sub(r"\s*\(calculated\)", " calculated", s)  # part of the name, not a unit
    s = re.sub(r"\s*[\(\[][^()\[\]]*[\)\]]\s*$", "", s)
    return re.sub(r"\s+", " ", s).strip()


def unit_of(text: str) -> str:
    """The unit in trailing brackets of a column name, or ''."""
    m = re.search(r"[\(\[]([^()\[\]]*)[\)\]]\s*$", text.strip())
    return m.group(1).strip() if m and m.group(1).strip().lower() != "calculated" else ""

UNIT_WORDS = {"rpm": "rpm 1/min min-1 u/min", "mg/stk": "mg/stk mg/strk mg/str mg/stroke mg/hub", "kg/h": "kg/h kg/hr",
              "%": "% percent", "ms": "ms msec milliseconds", "s": "s sec seconds", "us": "us", "min": "min minutes",
              "V": "v volt volts", "mV": "mv", "lambda": "lambda", "AFR": "afr a/f", "C": "c degc celsius",
              "F": "f degf fahrenheit", "deg": "deg pvs tps crk kw dk", "kPa": "kpa", "hPa": "hpa mbar mb",
              "bar": "bar", "psi": "psi psia", "gauge": "psig barg", "Nm": "nm", "km/h": "km/h kmh", "g/s": "g/s",
              "lb/min": "lb/min lbs/min lbm/min", "lb/h": "lb/h lb/hr lbs/h lbs/hr pph", "kg/min": "kg/min", "g/rev": "g/rev"}
UNITS = {word: unit for unit, words in UNIT_WORDS.items() for word in words.split()}
AIR_UNITS = {"g/s": 3.6, "lb/min": 27.21554, "lb/h": 0.45359237, "kg/min": 60.0}  # kg/h in one of them
# units a channel may be logged in, where that is more than its own
ACCEPT = {"C": ("C", "F"), "lambda": ("lambda", "AFR", "V"), "hPa": ("hPa", "kPa"), "kg/h": ("kg/h", *AIR_UNITS)}


def known_unit(text: str) -> str:
    """The unit as spelled in UNIT_WORDS, or '' when it is missing or unknown."""
    return UNITS.get(text.split(",")[-1].strip(" []()").lower().replace("\u00b0", ""), "")

# key: unit, then id and title of the MS45 ADX files, then common column names. The first name that is present wins,
# unless the column states a unit the channel cannot have.
CHANNELS: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "rpm": ("rpm", ("enginespeed", "engine speed", "rpm", "engine rpm")),
    "load": ("mg/stk", ("load", "engine load")),
    "load_calc": ("%", ("calculatedload", "calculated load")),
    "load_rel": ("%", ("relativeload", "relative load")),
    "maf": ("kg/h", ("massairflow", "mass air flow", "maf")),
    "mafv": ("V", ("mafvoltage", "maf voltage")),
    "amp": ("hPa", ("amp", "ambient pressure")),
    "map": ("kPa", ("manifoldpressu", "manifold pressure")),
    "pedal": ("%", ("pvs", "accelerator pedal")),
    "tps": ("deg", ("throttlepositi", "throttle position")),
    "iga": ("deg", ("ignitiontiming", "ignition timing - cyl 1", "ignition timing")),
    "ti": ("ms", ("injectiontime-", "injection time - cyl 1", "injection time")),
    "stft1": ("%", ("stftbank1", "stft bank 1", "stft1")),
    "stft2": ("%", ("stftbank2", "stft bank 2", "stft2")),
    "afr1": ("AFR", ("afr-bank1", "afr - bank 1")),
    "afr2": ("AFR", ("afr-bank2", "afr - bank 2")),
    "wb1": ("lambda", ("wideband", "wideband 1", "wideband afr", "wideband lambda", "wb1")),
    "wb2": ("lambda", ("wideband 2", "wideband afr 2", "wideband lambda 2", "wb2")),
    "cam_in": ("deg", ("intakevanos", "intake vanos")),
    "cam_ex": ("deg", ("exhaustvanos", "exhaust vanos")),
    "clt": ("C", ("tco", "coolant temp", "coolant temperature")),
    "iat": ("C", ("intakeairtemp", "intake air temp", "intake air temperature")),
    "oil_temp": ("C", ("oiltemperature", "oil temperature")),
    "egt1": ("C", ("egttemp-bank1", "egt temp - bank 1")),
    "egt2": ("C", ("egttemp-bank2", "egt temp - bank 2")),
    "vb": ("V", ("batteryvoltage", "battery voltage")),
    "vs": ("km/h", ("vehiclespeed", "vehicle speed")),
    "gear": ("", ("gear",)),
    "fuelp": ("kPa", ("fuelpressure", "fuel pressure")),
    "dmtl": ("V", ("dmtlvolts", "dmtl volts")),
    "saf": ("V", ("safvolts", "saf volts")),
}
for _n in range(1, 7):
    CHANNELS[f"knkv{_n}"] = ("V", (f"knockvoltage{_n}", f"knock voltage - cyl {_n}"))

ADX_TRIMS = {name for key in ("stft1", "stft2") for name in CHANNELS[key][1][:2]}  # id and title in the ADX files

STATE_TRUE = {"on": 1.0, "off": 0.0, "true": 1.0, "false": 0.0, "yes": 1.0, "no": 0.0}
JOIN_GAP = 2.0  # s between recordings joined in one file, enough to restart every settling time
TIME_NAMES = ("timestamp_utc", "time", "timestamp", "elapsed time", "time elapsed", "logtime", "log time")

# ============================================================================ reading

class Log:
    def __init__(self, path: str):
        self.path, self.fmt = path, ""
        self.names: List[str] = []
        self.units: List[str] = []
        self.cols: List[Sequence[float]] = []
        self.time: List[float] = []
        self.time_source = ""
        self.notes: List[str] = []
        self.keys: Dict[str, int] = {}
        self.used: set = set()
        self.clocks: set = set()  # columns with clock or ISO cells, held in seconds
        self.joins: List[int] = []  # rows where another recording starts
        self.repeats: Dict[int, set] = {}  # column -> rows without a reading of their own, set by filled()

    @property
    def n(self) -> int:
        return len(self.time)

    def has(self, key: str) -> bool:
        return key in self.keys

    def col(self, key: str) -> Optional[List[float]]:
        k = self.keys.get(key)
        if k is None:
            return None
        self.used.add(key)
        return self.cols[k]

    def label(self, key: str) -> str:
        return self.names[self.keys[key]] if key in self.keys else key

    def mapping(self) -> Dict[str, str]:
        """{key: column} of the channels read so far."""
        return {k: self.names[self.keys[k]] for k in sorted(self.used)}


DOT_GROUPS, COMMA_GROUPS = (re.compile(rf"[+-]?[1-9]\d{{0,2}}(?:{c}\d{{3}})+") for c in (r"\.", ","))
DOT_BOTH, COMMA_BOTH = re.compile(DOT_GROUPS.pattern + r",\d+"), re.compile(COMMA_GROUPS.pattern + r"\.\d+")


def decimal_mark(rows: Iterable[Sequence[str]]) -> str:
    """',' or '.' when the cells prove one, "" when they prove none or both. 2.016 alone proves nothing."""
    seen = set()
    for cell in (c.strip() for row in rows for c in row if "," in c or "." in c):
        if DOT_BOTH.fullmatch(cell) or re.fullmatch(r"[+-]?\d+,\d+", cell) and not COMMA_GROUPS.fullmatch(cell):
            seen.add(",")
        elif COMMA_BOTH.fullmatch(cell) or re.fullmatch(r"[+-]?\d+\.\d+", cell) and not DOT_GROUPS.fullmatch(cell):
            seen.add(".")
        elif COMMA_GROUPS.fullmatch(cell) and cell.count(",") > 1:
            seen.add(".")
        elif DOT_GROUPS.fullmatch(cell) and cell.count(".") > 1:
            seen.add(",")
    return seen.pop() if len(seen) == 1 else ""


def unclear(cell: str, sep: str, mark: str) -> bool:
    """3,500 is 3.5 or 3500 when no other cell proves the decimal mark. A point in a comma CSV is a decimal point."""
    s = cell.strip()
    return not mark and bool(COMMA_GROUPS.fullmatch(s) or sep != "," and DOT_GROUPS.fullmatch(s))


def parse_number(cell: str, sep: str, mark: str = "") -> float:
    """mark: the decimal mark of the file. With ',' 2.016 is 2016, with '.' 2,016 is. NaN when that is unclear."""
    s = cell.strip()
    if not s or unclear(s, sep, mark):
        return NAN
    if mark == "." and "," not in s:
        pass  # nothing to regroup
    elif DOT_BOTH.fullmatch(s) or mark == "," and DOT_GROUPS.fullmatch(s):
        s = s.replace(".", "")
    elif COMMA_BOTH.fullmatch(s) or mark == "." and COMMA_GROUPS.fullmatch(s):
        s = s.replace(",", "")
    if "," in s and (sep != "," or re.fullmatch(r"[+-]?\d+,\d+", s)):
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return STATE_TRUE.get(s.lower(), NAN)


def parse_clock(cell: str) -> float:
    """Seconds from an ISO 8601 stamp or [hh:]mm:ss[.f]; NaN for a plain number or anything else."""
    s = cell.strip()
    if ":" not in s:
        return NAN
    if re.match(r"\d{4}-\d\d-\d\d[T ]", s):
        # before Python 3.11 fromisoformat takes a fraction of 3 or 6 digits only
        s = re.sub(r"\.(\d+)", lambda m: "." + m.group(1)[:6].ljust(6, "0"), s.replace("Z", "+00:00").replace(",", "."))
        try:
            stamp = datetime.datetime.fromisoformat(s)
        except ValueError:
            return NAN
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=datetime.timezone.utc)
        return stamp.timestamp()
    m = re.fullmatch(r"(?:(\d+):)?(\d+):(\d+(?:[.,]\d+)?)", s)
    if m:
        return float(m.group(1) or 0) * 3600 + float(m.group(2)) * 60 + float(m.group(3).replace(",", "."))
    return NAN


def text_lines(raw: bytes, path: str) -> Iterator[str]:
    """The lines that are not blank, decoded while they are read."""
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        encoding = encoding if encoding == "utf-16" else "cp1252"
        text = raw.decode(encoding, "replace")
    if "\0" in text:
        raise LogError(f"{path}: binary data, not a CSV log (export CSV from TunerPro)")
    return (ln for ln in io.TextIOWrapper(io.BytesIO(raw), encoding, "replace") if ln.strip())


def find_header(lines: List[str], path: str) -> Tuple[str, int]:
    """(separator, header row index): the separator whose data rows are as wide as the header."""
    best = None
    for sep in ("\t", ";", ","):
        head = list(csv.reader(lines, delimiter=sep))
        for h, row in enumerate(head[:10]):  # a title line above the header may hold separators too
            filled = [c for c in row if c.strip()]
            after = head[h + 1:]
            if len(filled) < 2 or not after:
                continue
            width = len(row)
            while not row[width - 1].strip():
                width -= 1
            fit = sum(width <= len(r) and not any(c.strip() for c in r[width:]) and len(r) > width // 2 for r in after)
            names = sum(bool(re.search("[A-Za-z]", c)) for c in filled)
            score = (fit / len(after) > 0.8, names >= len(filled) / 2, width)
            if best is None or score > best[0]:
                best = (score, sep, h)
    if best is None or not (best[0][0] and best[0][1]):
        raise LogError(f"{path}: no header line with matching data rows (a comma used both as separator and as "
                       "decimal mark cannot be read; export with semicolons or a decimal point)")
    return best[1], best[2]


def read_csv(log: Log, raw: bytes) -> None:
    try:
        parse_csv(log, lambda: text_lines(raw, log.path))
    except csv.Error as error:
        raise LogError(f"{log.path}: {error}") from error


def second_header(log: Log, cells: List[str], table: Iterator[List[str]], sep: str, mark: str) -> \
        Tuple[List[int], Iterator[List[str]], str]:
    """(place of each column of the first header in this one, the rows after it, why they cannot be joined)."""
    while cells and not cells[-1]:
        cells.pop()
    first = next(table, [])
    units = [c.strip() for c in first]
    if any(math.isfinite(parse_number(c, sep, mark)) or math.isfinite(parse_clock(c)) for c in units):
        table, units = itertools.chain([first], table), []
    units = [u or unit_of(n) for n, u in itertools.zip_longest(cells, units[:len(cells)], fillvalue="")]
    names, wanted = [norm(c) for c in cells], [norm(c) for c in log.names]
    if sorted(names) != sorted(wanted) or len(set(names)) != len(names) and names != wanted:
        return [], table, "with other columns"
    order = list(range(len(names))) if names == wanted else [names.index(n) for n in wanted]
    for name, unit, k in zip(log.names, log.units, order):
        if known_unit(unit) != known_unit(units[k]):
            return [], table, f"with {name!r} in {units[k] or 'no stated unit'} instead of {unit or 'no stated unit'}"
    return order, table, ""


def parse_csv(log: Log, read: Callable[[], Iterator[str]]) -> None:
    """Names, units and columns, row by row: a log of an hour does not fit in memory as text cells."""
    lines = read()
    top = list(itertools.islice(lines, 40))
    sep, h = find_header(top, log.path)
    mark = decimal_mark(list(csv.reader(top, delimiter=sep))[h + 1:]) or \
        decimal_mark(itertools.islice(csv.reader(read(), delimiter=sep), h + 1, None))
    table = itertools.islice(csv.reader(itertools.chain(top, lines), delimiter=sep), h, None)
    header = [c.strip() for c in next(table)]
    while header and not header[-1]:
        header.pop()
    width = len(header)
    first = next(table, [])
    units = [""] * width
    if any(math.isfinite(parse_number(c, sep, mark)) or math.isfinite(parse_clock(c)) for c in first[:width]):
        table = itertools.chain([first], table)
    else:
        units = ([c.strip() for c in first] + units)[:width]
    log.names = header
    log.units = [u or unit_of(n) for n, u in zip(header, units)]
    log.units = [unit_of(u) or u for u in log.units]
    log.fmt = {"\t": "tab", ";": "semicolon CSV", ",": "CSV"}[sep]
    if header[0] == "timestamp_utc":
        log.fmt = "CSV with ISO time stamps"
    elif norm(header[0]) == "time" and log.units[0].lower().startswith("msec"):
        log.fmt = "RomRaider CSV"
    log.cols = cols = [array.array("d") for _ in range(width)]
    quoted, bad, order = [False] * width, 0, list(range(width))
    unread, doubtful, titles = [0] * width, [[] for _ in range(width)], {norm(c) for c in header}
    while (row := next(table, None)) is not None:  # not `for`: second_header hands back a new iterator
        cells = [c.strip() for c in row]
        if not any(math.isfinite(parse_number(c, sep, mark)) for c in cells) and sum(norm(c) in titles for c in cells if c) >= 2:
            order, table, why = second_header(log, cells, table, sep, mark)
            at = len(cols[0])
            if why:
                log.notes.append(f"WARNING: another recording starts at row {at}, {why}: everything from there on is left out. Split the "
                                 "file at that header")
                break
            log.notes.append(f"the header repeats at row {at}: two logs joined" +
                             ("" if order == list(range(width)) else "; the columns stand in another order there and were put right"))
            log.joins.append(at)
            continue
        if sep == ",":
            for k, cell in enumerate(row[:width]):
                if "," in cell:
                    quoted[k] = True
        if len(row) < width or any(c.strip() for c in row[width:]):
            bad += 1
            continue
        for k, col in enumerate(cols):
            cell = row[order[k]]
            v = parse_number(cell, sep, mark)
            if not math.isfinite(v):
                v = parse_clock(cell)
                if math.isfinite(v):
                    log.clocks.add(k)
            if cell.strip() and not math.isfinite(v):
                if unclear(cell, sep, mark):
                    doubtful[k].append(cell.strip())
                else:
                    unread[k] += 1
            col.append(v)
    for name, n, col in zip(header, unread, cols):
        if 0 < n < len(col):
            log.notes.append(f"WARNING: {n} cells of {name!r} are no numbers; those rows count as empty there")
    for name, cells in zip(header, doubtful):
        if cells:
            log.notes.append(f"WARNING: {len(cells)} cells of {name!r} such as {cells[0]!r} are left out: nothing in the file shows whether that "
                             "is a decimal mark or a thousands separator. Export without thousands separators")
    if bad:
        log.notes.append(f"{bad} rows with the wrong number of cells skipped")
    quoted = [q and not d for q, d in zip(quoted, doubtful)]
    if any(quoted) and mark != ".":
        log.notes.append(f"quoted commas in {', '.join(n for n, q in zip(header, quoted) if q)} read as decimal commas, "
                         "not as thousands [assumed]")
    if not cols[0]:
        raise LogError(f"{log.path}: no readable data rows")


def match_channels(log: Log, overrides: Sequence[str]) -> None:
    names = [norm(n) for n in log.names]
    known = [known_unit(u) for u in log.units]
    taken = set()

    def fits(key: str, i: int) -> bool:
        unit = CHANNELS[key][0]
        return not known[i] or not unit or known[i] in ACCEPT.get(unit, (unit,))

    for item in overrides:
        key, eq, column = item.partition("=")
        key, column = key.strip().lower(), column.strip().strip("\"'")
        if not eq or key not in list(CHANNELS) + ["time"]:
            raise LogError(f"--map {item!r}: use key=\"column\"; keys: time, {', '.join(sorted(CHANNELS))}")
        hits = [i for i, n in enumerate(log.names) if n == column] or \
               [i for i, n in enumerate(names) if n == norm(column)]
        if not hits:
            raise LogError(f"--map {item!r}: no column {column!r}; run `channels`")
        log.keys[key] = hits[0]
        taken.add(hits[0])
        if key != "time" and not fits(key, hits[0]):
            log.notes.append(f"WARNING: --map {key}: {log.names[hits[0]]!r} is in {log.units[hits[0]]}, "
                             f"{key} is taken as {CHANNELS[key][0]}")
    refused = {}
    for key, (unit, patterns) in CHANNELS.items():
        if key in log.keys:
            continue
        hits = [i for p in patterns for i, n in enumerate(names) if n == p and i not in taken]
        good = [i for i in hits if fits(key, i)]
        if good:
            log.keys[key] = good[0]
            taken.add(good[0])
        for i in hits:
            if not fits(key, i):
                refused[i] = (f"{log.names[i]!r} is not used as {key}: it is in {log.units[i]}, not {unit} "
                              "(--map to force)")
    log.notes += [text for i, text in refused.items() if i not in taken]
    for key, i in log.keys.items():
        unit = CHANNELS[key][0] if key in CHANNELS else ""
        if unit and log.units[i] and not known[i]:
            log.notes.append(f"WARNING: the unit {log.units[i]!r} of {log.names[i]!r} is not known: its numbers are read as {unit}")
        twins = [k for k, n in enumerate(names) if n == names[i] and k != i and repr(log.cols[k]) != repr(log.cols[i])]
        if twins:
            log.notes.append(f"WARNING: {len(twins) + 1} columns are named {log.names[i]!r} and differ; {key} uses the "
                             f"first (column {i + 1}). Rename the other one in the file to use it")


def convert_units(log: Log) -> None:
    """Temperatures to C, ambient pressure to hPa, air mass to kg/h, trims stated as factors to percent."""
    for key in ("iat", "clt", "oil_temp", "egt1", "egt2"):
        k = log.keys.get(key)
        if k is not None and known_unit(log.units[k]) == "F":
            log.cols[k] = [(v - 32) / 1.8 for v in log.cols[k]]
            log.units[k] = "C"
            log.notes.append(f"{log.names[k]!r} converted from F to C")
    k = log.keys.get("maf")
    unit = known_unit(log.units[k]) if k is not None else ""
    if unit in AIR_UNITS:
        log.cols[k], log.units[k] = [v * AIR_UNITS[unit] for v in log.cols[k]], "kg/h"
        log.notes.append(f"{log.names[k]!r} converted from {unit} to kg/h")
    k = log.keys.get("amp")
    if k is not None and known_unit(log.units[k]) == "kPa":
        log.cols[k], log.units[k] = [v * 10 for v in log.cols[k]], "hPa"
    for k in dict.fromkeys(log.keys[key] for key in ("stft1", "stft2") if key in log.keys):
        if norm(log.names[k]) in ADX_TRIMS and not log.units[k]:  # percent by definition: one count, 0.78 %, is no factor
            continue
        vals = [v for v in log.cols[k] if finite(v)]
        if vals and not known_unit(log.units[k]) and min(vals) >= 0.5 and max(vals) <= 1.5:
            log.cols[k], log.units[k] = [(v - 1) * 100 for v in log.cols[k]], "%"
            log.notes.append(f"{log.names[k]!r} read as a factor around 1 and converted to percent, 1.04 = +4% [assumed: from "
                             "the size of its numbers; name the column with (%) if it is percent]")


def build_time(log: Log, rate_hz: float) -> None:
    n = len(log.cols[0])
    k = log.keys.get("time")
    if k is None:
        k = next((i for name in TIME_NAMES for i, c in enumerate(log.names) if norm(c) == name), None)
    if k is None:
        log.time = [i / rate_hz for i in range(n)]
        log.time_source = f"row number at {rate_hz:g} Hz"
        log.notes.append(f"no time column: {rate_hz:g} Hz assumed, so every duration and rate is a guess (--rate)")
        return
    t = log.cols[k]
    blocks: List[List[float]] = []  # [stamp, rows that carry it]
    for v in t:
        if blocks and (v == blocks[-1][0] or not math.isfinite(v)):
            blocks[-1][1] += 1
        elif blocks and not math.isfinite(blocks[-1][0]):  # the log starts with blank stamps
            blocks[-1] = [v, blocks[-1][1] + 1]
        else:
            blocks.append([v, 1])
    pairs = [(b[0] - a[0], a[1]) for a, b in zip(blocks, blocks[1:])]
    if n > 1 and not any(d > 0 for d, _ in pairs):
        raise LogError(f"{log.path}: time column {log.names[k]!r} holds no increasing values")
    step = percentile([d / rows for d, rows in pairs if d > 0], 50) if n > 1 else 1.0
    unit = "s" if k in log.clocks else known_unit(log.units[k])
    scale = {"ms": 0.001, "s": 1.0, "us": 1e-6, "min": 60.0}.get(unit, 1.0)
    if not unit and norm(log.names[k]) != "timestamp_utc":
        scale = 0.001 if step > 5 else 1.0
        log.notes.append(f"time column {log.names[k]!r} has no unit: read as "
                         f"{'ms' if scale < 1 else 's'} [assumed from the step size]")
    log.keys["time"] = k
    out, start, back = [], 0.0, 0
    for (_, rows), (d, _) in zip(blocks, pairs + [(NAN, 0)]):
        inner = min(d / rows, step) if d > 0 else step
        out += [(start + m * inner) * scale for m in range(int(rows))]
        if d > 0:
            start += d
        else:  # the clock went back: another recording follows
            start += (rows - 1) * step + JOIN_GAP / scale
            back += 1
            log.joins.append(len(out))
    log.time, log.time_source = out, f"column {log.names[k]!r}"
    if n > len(blocks):
        log.notes.append(f"{n - len(blocks)} rows repeat the time stamp before them or have none: rows of one stamp "
                         "are spread evenly [assumed]")
    if back > 1:
        log.notes.append(f"the time goes back in {back - 1} place(s), so logs were joined; a gap of {JOIN_GAP:g} s is "
                         "put there")

def read_log(path: str, overrides: Sequence[str] = (), rate_hz: float = 25.0) -> Log:
    p = Path(path)
    if not p.is_file():
        raise LogError(f"{path}: no such file")
    if p.stat().st_size > MAX_LOG:
        raise LogError(f"{path}: larger than {MAX_LOG} bytes")
    if p.suffix.lower() in (".adl", ".xdl"):
        raise LogError(f"{path}: a TunerPro recording is not read; open it in TunerPro and export CSV")
    log = Log(path)
    read_csv(log, p.read_bytes())
    match_channels(log, overrides)
    build_time(log, rate_hz)
    convert_units(log)
    return log


# ============================================================================ definition and image

class Table(NamedTuple):
    """A map with rpm and load axes, whichever way round the definition has them. load is empty for a curve."""
    name: str
    rpm: List[float]
    load: List[float]
    rpm_is_row: bool
    at: Callable[[float, float], float]  # (rpm, load) -> interpolated value


class Ecu:
    """What an analysis reads from an image, through ms45_defs. A definition that does not fit is refused."""

    def __init__(self, definition: str, image: str):
        self.img = md.open_image(image)
        md.need_family(self.img)
        self.defs = md.load_defs(definition, self.img)
        fits, why = self.defs.fit()
        if fits is False:
            raise LogError(f"{definition} does not fit {image}: {why}")
        self.notes = [] if fits else [f"WARNING: {why}; whether it fits the image is not certain"]
        t = self.table("ip_iga_bas_ron_98__n__maf")
        if t and not 400 <= t.load[-1] <= 1000:
            self.notes.append(f"WARNING: the load axis of {t.name} ends at {fmt(t.load[-1])} mg/stk, stock images at 600 or 700: "
                              "rescaled load, or a definition with another scale. Compare load with the log before using "
                              "any cell")

    @property
    def variant(self) -> str:
        return self.img.variant

    def __str__(self) -> str:
        return f"image: {self.img.variant}, {self.img.calibration_id}, {self.img.size_text}"

    def values(self, name: str) -> List[float]:
        """All values of an item, [] when the image has none of this name."""
        item = self.defs.only(name, len(self.img.data))
        out = self.defs.values(item, self.img.data) if item else []
        return [] if None in out else out

    def air_curves(self) -> List[List[float]]:
        """id_maf_tab, lowest end first: the RomRaider definition has it twice at one address, to 1024 and to 2048 kg/h."""
        item, size = self.defs.only("id_maf_tab", len(self.img.data)), len(self.img.data)
        twins = [i for i in self.defs.items if item and i.address == item.address and i.end == item.end and not i.problem and i.end <= size]
        return sorted((v for v in (self.defs.values(i, self.img.data) for i in twins) if None not in v), key=max)

    def constant(self, name: str) -> Optional[float]:
        out = self.values(name)
        return out[0] if out else None

    def raw(self, name: str) -> Optional[int]:
        """The stored number of a constant."""
        item = self.defs.only(name, len(self.img.data))
        return self.defs.raws(item, self.img.data)[0] if item else None

    def over_volts(self, name: str) -> Optional[Callable[[float], float]]:
        """The first column of a table whose rows are battery voltage, as a function of it."""
        item = self.defs.only(name, len(self.img.data))
        view, flat = self.defs.axis(item, "y", self.img.data) if item else None, self.values(name)
        if not flat or not view or known_unit(view.unit) != "V" or not view.rises:
            return None
        return lambda v: sum(w * flat[k * item.cols] for k, w in md.weights(view.values, v))

    def table(self, name: str, need: bool = False) -> Optional[Table]:
        """The map, or None when it is missing or not over rpm (and load); need: an error instead of None."""
        def no(why: str) -> None:
            if need:
                raise LogError(why)
        item = self.defs.only(name, len(self.img.data))
        if item is None:
            return no(self.defs.unknown(name) if not self.defs.find(name) else f"{name}: ambiguous or not readable")
        flat, axes = self.values(name), {}
        for which in "xy":
            view = self.defs.axis(item, which, self.img.data)
            unit = known_unit(view.unit) if view else ""
            if unit in ("rpm", "mg/stk"):
                axes[unit] = (which, view.values)
        rpm, load = axes.get("rpm"), axes.get("mg/stk", ("", []))
        if not flat or not rpm or not load[1] and item.rows > 1 and item.cols > 1 or len(rpm[1]) * max(len(load[1]), 1) != len(flat):
            return no(f"{name} is not a map over rpm and load")
        if load[1] and load[1][-1] is not None and load[1][-1] < 10:
            return no(f"{name}: its load axis ends at {fmt(load[1][-1])} mg/stk: a one-byte axis with the factor of a two-byte one, "
                      "257 times too small; use another map")
        for which, axis in (rpm, load):
            if None in axis:
                return no(f"{name}: the {which} axis is not readable: {self.defs.axis(item, which, self.img.data).note}")
        for axis in (rpm[1], load[1]):
            if any(b <= a for a, b in zip(axis, axis[1:])):
                return no(f"{name}: an axis does not rise; does the definition belong to this image?")

        def at(n: float, m: float) -> float:
            total = 0.0
            for i, a in md.weights(rpm[1], n):
                for j, b in md.weights(load[1], m) if load[1] else [(0, 1.0)]:
                    row, col = (i, j) if rpm[0] == "y" else (j, i)
                    total += a * b * flat[row * item.cols + col]
            return total
        return Table(item.name, rpm[1], load[1], rpm[0] == "y", at)


def open_ecu(log: Log, args) -> Optional[Ecu]:
    """The definition with its image, or None when neither is given; its notes join those of the log."""
    if not args.xdf and not args.bin:
        return None
    if not args.xdf or not args.bin:
        raise LogError("give both --xdf and --bin (the definition and the image that was running)")
    ecu = Ecu(args.xdf, args.bin)
    log.notes += ecu.notes
    return ecu


# ============================================================================ helpers

def option(low: float, above: bool = False, kind: Callable = float) -> Callable[[str], float]:
    """The type of a numeric option: finite and not below low; above: greater than low."""
    def number(text: str) -> float:
        v = kind(text)
        if not math.isfinite(v) or v < low or above and v == low:
            raise argparse.ArgumentTypeError(f"{text}: give a number" + (
                f" {'above' if above else 'of at least'} {low:g}" if math.isfinite(low) else ""))
        return v
    return number


def parse_bins(text: Optional[str]) -> Optional[List[float]]:
    if not text:
        return None
    try:
        return [option(-math.inf)(v) for v in text.split(",")]
    except (ValueError, argparse.ArgumentTypeError) as error:
        raise LogError(f"{text!r}: give numbers separated by commas") from error


def auto_bins(col: Optional[List[float]], step: float) -> List[float]:
    vals = [v for v in col or [] if math.isfinite(v)]
    if not vals:
        raise LogError("no numbers to make bins from (is rpm and load mapped?)")
    lo, hi = math.floor(min(vals) / step), math.ceil(max(vals) / step)
    while hi - lo > 24:
        step *= 2
        lo, hi = math.floor(min(vals) / step), math.ceil(max(vals) / step)
    return [k * step for k in range(lo, hi + 1)]


def nearest(axis: Sequence[float], v: float) -> int:
    i = bisect.bisect_left(axis, v)
    if i <= 0:
        return 0
    if i >= len(axis):
        return len(axis) - 1
    return i if axis[i] - v < v - axis[i - 1] else i - 1


def finite(v) -> bool:
    return v is not None and math.isfinite(v)


def percentile(vals: Sequence[float], p: float) -> float:
    if not vals:
        return NAN
    s = sorted(vals)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (k - lo)


def fmt(v, digits: int = 3) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    if isinstance(v, float):
        if abs(v) >= 1000 or (v == int(v) and abs(v) < 1e9):
            return f"{v:.0f}"
        text = f"{v:.{digits}f}"
        return text.rstrip("0").rstrip(".") if "." in text else text
    return str(v)


def table_text(rows: List[List[str]], header: List[str]) -> str:
    w = [max(len(str(r[k])) for r in rows + [header]) for k in range(len(header))]
    return "\n".join("  ".join(str(c).ljust(w[k]) for k, c in enumerate(r)).rstrip() for r in [header] + rows)


def emit(obj) -> None:
    def clean(o):
        if isinstance(o, float):
            return round(o, 5) if math.isfinite(o) else None
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        return o
    print(json.dumps(clean(obj), indent=1))


def footer(log: Log, notes: Sequence[str] = ()) -> None:
    for note in notes:
        print("note: " + note)
    print("mapped: " + ", ".join(f"{k}={n!r}" for k, n in log.mapping().items()))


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


def peak(col: Sequence[float], a: int, b: int, f=max) -> float:
    vals = [v for v in col[a:b + 1] if finite(v)]
    return f(vals) if vals else NAN


def rate(log: Log, col: Sequence[float], window: float = 0.2) -> List[float]:
    """Change per second over about +/- window s; logged values are held between samples. NaN where an end of
    the window is an empty cell: the rate is unknown there, not 0."""
    t, n = log.time, len(col)
    window = max(window, 1.01 * median_step(t))
    out, j0, j1 = [0.0] * n, 0, 0
    for i in range(n):
        while j0 < i and t[i] - t[j0] > window:
            j0 += 1
        j1 = max(j1, i)
        while j1 + 1 < n and t[j1 + 1] - t[i] <= window:
            j1 += 1
        dt = t[j1] - t[j0]
        if not (finite(col[j0]) and finite(col[j1])):
            out[i] = NAN
        elif dt > 0:
            out[i] = (col[j1] - col[j0]) / dt
    return out


def median(values) -> float:
    """Median of the finite values; NaN without any."""
    return percentile([v for v in values if finite(v)], 50)


def median_step(t: Sequence[float]) -> float:
    return percentile([b - a for a, b in zip(t, t[1:])], 50) if len(t) > 1 else 0.1


def running(log: Log, min_rpm: float) -> List[bool]:
    rpm = log.col("rpm")
    if rpm is None:
        raise LogError("no engine speed column matched (--map rpm=\"column\")")
    return [finite(r) and r >= min_rpm for r in rpm]

def breaks(log: Log) -> set:
    """Rows that do not follow on the row before them: after a gap in the log, or where another recording starts."""
    t = log.time
    wide = [i for i in range(1, log.n) if t[i] - t[i - 1] > 1]
    limit = 3 * median_step(t) if wide else 0.0
    return {i for i in wide if t[i] - t[i - 1] > limit}.union(log.joins)


HOLD_S = 1.0  # s between two readings of a channel over which the first one is held [assumed]
EMPTY = 0.05  # share of rows still without a reading from which a channel is named [assumed]


def filled(log: Log) -> Log:
    """The log with the empty cells between two readings of a mapped channel holding the first one, as a logger that repeats a slow
    channel writes them. Not over more than HOLD_S (three row steps in a slow log) and not over a break: those cells stay empty."""
    out, t, cuts = copy.copy(log), log.time, sorted(breaks(log))
    out.cols, out.repeats, limit = list(log.cols), dict(log.repeats), max(HOLD_S, 3 * median_step(t)) + 1e-6
    for k in {k for key, k in log.keys.items() if key != "time"}:
        if all(map(finite, log.cols[k])):
            continue
        out.cols[k] = col = list(log.cols[k])
        out.repeats[k] = log.repeats.get(k, set()) | {i for i, v in enumerate(col) if not finite(v)}
        last = None
        for i, v in enumerate(log.cols[k]):
            if not finite(v):
                continue
            if last is not None and i - last > 1 and t[i] - t[last] <= limit and bisect.bisect_right(cuts, last) == bisect.bisect_right(cuts, i):
                col[last + 1:i] = [col[last]] * (i - last - 1)
            last = i
    return out


def blank_notes(log: Log, full: Log) -> List[str]:
    """Which channels have empty cells; full: the log from filled()."""
    held_over, bare = [], []
    for key, k in sorted(log.keys.items()):
        if key == "time" or not log.n:
            continue
        before, left = (sum(not finite(v) for v in x.cols[k]) for x in (log, full))
        if left < before:
            held_over.append(repr(log.names[k]))
        if left > EMPTY * log.n:
            bare.append(f"{log.names[k]!r} ({100 * left / log.n:.0f}% of the rows)")
    return ([f"empty cells between readings up to {HOLD_S:g} s apart (three row steps in a slow log) hold the last reading [assumed]: "
             + ", ".join(held_over)] if held_over else []) + \
        ([f"WARNING: no reading in {', '.join(bare)}: nothing is checked there, so no event does not mean no fault"] if bare else [])


def unbroken(log: Log, mask: Sequence[bool]) -> List[Tuple[int, int]]:
    """Runs of the mask, split at the breaks in the log."""
    out, cuts = [], sorted(breaks(log))
    for a, b in runs(mask):
        starts = [a] + cuts[bisect.bisect_right(cuts, a):bisect.bisect_right(cuts, b)]
        out += zip(starts, [i - 1 for i in starts[1:]] + [b])
    return out


def spells(log: Log, mask: Sequence[bool], min_s: float) -> List[Tuple[int, int]]:
    """Runs of the mask that last min_s without a break in the log."""
    return [(a, b) for a, b in unbroken(log, mask) if log.time[b] - log.time[a] >= min_s]


def ratios(a: Optional[Sequence[float]], b: Sequence[float]) -> List[float]:
    return [x / y if finite(x) and finite(y) and y > 0 else NAN for x, y in zip(a or [NAN] * len(b), b)]


CUT_RPM = 1200  # rpm above which a closed pedal is taken as fuel cut when injection time is not logged [assumed]


def fuel_cut(log: Log, min_rpm: float) -> Tuple[List[bool], str]:
    """(rows without fuel, note): no injection time while the engine turns, or a released pedal above CUT_RPM; the DME
    logs no flag."""
    run, pedal, rpm, zero = running(log, min_rpm), log.col("pedal"), log.col("rpm"), no_injection(log, min_rpm)
    if pedal is None:
        return zero or [False] * log.n, "" if zero else "WARNING: no injection time or pedal in the log: overrun is not seen"
    released = [r and p < 1 and n > CUT_RPM for r, p, n in zip(run, pedal, rpm)]
    if zero is None:
        return released, f"no injection time logged: a released pedal above {CUT_RPM} rpm is taken as fuel cut [assumed]"
    extra = sum(r and not z for r, z in zip(released, zero))
    return [r or z for r, z in zip(released, zero)], "" if not extra else \
        f"{extra} rows have a released pedal above {CUT_RPM} rpm but an injection time over 0: taken as overrun too [assumed]"


def no_injection(log: Log, min_rpm: float) -> Optional[List[bool]]:
    """Rows in which the engine turns without injection time; None when that is not logged."""
    ti = log.col("ti")
    if ti is None or not any(v > 0.05 for v in ti if finite(v)):
        return None
    return [r and v <= 0.05 for r, v in zip(running(log, min_rpm), ti)]


CURVE_END = 1024.0  # kg/h, end of id_maf_tab in a stock program, when there is no image


def air_end(log: Log, ecu: Optional[Ecu]) -> Tuple[List[bool], float]:
    """(rows whose air mass is at the end of id_maf_tab: the real one is higher and load is too low; that end)."""
    maf, ends = log.col("maf"), [max(c) for c in ecu.air_curves()] if ecu else []
    most = max((v for v in maf or () if finite(v)), default=0.0)
    end = next((e for e in ends if e >= 0.995 * most), (ends or [CURVE_END])[-1])
    return [finite(v) and v >= 0.995 * end for v in maf] if maf else [False] * log.n, end


CLIP_LOAD = 2000.0  # mg/stk; an air mass at the end of the curve that means more load than this is a failed air meter [assumed]


def clipped(log: Log, ecu: Optional[Ecu], cut: Sequence[bool]) -> List[bool]:
    """Rows at the end of id_maf_tab that a working air meter can reach. A shorted one also stands there, but at low rpm or in fuel cut."""
    top, end = air_end(log, ecu)
    rpm, out, cuts = log.col("rpm"), [False] * log.n, spells(log, cut, 0.5)
    for a, b in runs(top):
        slowest = min((r for r in rpm[a:b + 1] if finite(r)), default=0.0)
        if slowest * CLIP_LOAD >= end * md.STROKE and not any(log.time[min(b, d)] - log.time[max(a, c)] >= 0.5 for c, d in cuts):
            out[a:b + 1] = [True] * (b + 1 - a)
    return out


def blind_notes(log: Log) -> List[str]:
    """What cannot be checked because a channel is missing."""
    return [] if log.has("maf") else [
        "WARNING: air mass is not in the log: whether load is measured, a substitute after an air meter fault or in another unit is not "
        "checked"]


# ============================================================================ sensors and units

FROZEN_S = 3.0  # s without any change while rpm moves by FROZEN_RPM: the channel stands still [assumed]
FROZEN_RPM = 500
FROZEN_TRIM = 20  # equal readings that a trim needs besides: in a slow log a working one repeats its 0.78 % steps [assumed]
LOAD_OFF = 0.25  # share by which load may leave air mass / rpm for LOAD_OFF_S, transients aside [assumed]
LOAD_OFF_S = 2.0
CURVE_OFF = 0.12  # share by which the curve of the image may leave the logged air mass; B25 and B30 curves differ by 25 % [assumed]
HOT = 112.0  # C; more in a column without a unit is more likely Fahrenheit than coolant [assumed]
CUT_LEAN = 1.1  # lambda that a working wideband passes in a fuel cut of CUT_S [assumed]
CUT_S = 1.0
SUBSTITUTES = {"oil_temp": (("c_toil_sub_diag",), (145.0,)), "iat": (("c_tia_sub_tol", "c_tia_sub_bol"), (60.0, 0.0))}


class Fault(NamedTuple):
    first: int
    last: int
    text: str
    fuel: str  # whose fuel numbers these rows spoil: "" none, "1" or "2" the trim of that bank, "12" everything


def stills(log: Log, key: str, skip: Optional[Sequence[bool]] = None) -> List[Tuple[int, int]]:
    """The stretches in which the channel keeps one value while rpm moves. Rows of skip and gaps in the log do not count as proof."""
    col, rpm, t, out, a = log.col(key), log.col("rpm"), log.time, [], 0
    fresh = breaks(log)
    for b in range(1, log.n + 1):
        if b < log.n and col[b] == col[a]:
            continue
        if finite(col[a]) and t[b - 1] - t[a] >= FROZEN_S:
            use = [i for i in range(a, b) if not (skip and skip[i])]
            speeds = [rpm[i] for i in use if finite(rpm[i])]
            span = sum(t[i + 1] - t[i] for i in use if i + 1 < b and i + 1 not in fresh)
            if span >= 0.999 * FROZEN_S and speeds and max(speeds) - min(speeds) >= FROZEN_RPM and min(speeds) > 300:
                out.append((a, b - 1))
        a = b
    return out


def frozen(log: Log, key: str, sound: Sequence[bool]) -> Optional[Tuple[int, int]]:
    """The first of these stretches that is not all sound: rows in which a working channel may stand still."""
    return next(((a, b) for a, b in stills(log, key) if not all(sound[a:b + 1])), None)


def frozen_trims(log: Log, key: str, sound: Sequence[bool]) -> List[Tuple[int, int]]:
    """The stretches in which a trim stands still, each up to the row before its next other reading."""
    out, col, repeats = [], log.col(key), log.repeats.get(log.keys[key], set())
    for a, b in stills(log, key):
        if out and a <= out[-1][1] or all(sound[a:b + 1]) or sum(i not in repeats for i in range(a, b + 1)) < FROZEN_TRIM:
            continue
        out.append((a, next((i for i in range(b + 1, log.n) if finite(col[i]) and col[i] != col[a]), log.n) - 1))
    return out


def health(log: Log, ecu: Optional[Ecu], min_rpm: float) -> List[Fault]:
    """Sensors that are dead, stand still or show a substitute, and columns in a wrong unit."""
    out: List[Fault] = []
    log = filled(log)
    if not log.has("rpm"):
        return out
    end, rpm, run = log.n - 1, log.col("rpm"), running(log, min_rpm)
    cut = fuel_cut(log, min_rpm)[0]
    clip, never = clipped(log, ecu, cut), [False] * log.n
    sound = {"maf": clip, "mafv": clip, "ti": [v <= 0.05 for v in log.col("ti") or []]}  # ti at 0 is fuel cut

    def whole(text: str, fuel: str = "12") -> None:
        out.append(Fault(0, end, text, fuel))

    def live(key: str) -> List[float]:
        return [v for v, r in zip(log.col(key) or [], run) if r and finite(v)]

    top = max((v for v in rpm if finite(v)), default=0.0)
    if 10 < top <= 255:
        whole(f"{log.label('rpm')!r} never passes {top:.0f}: raw counts of 32 rpm?")
    for key in ("rpm", "load", "maf", "mafv", "ti", "iga", "stft1", "stft2", "clt", "pedal", "tps", "vb"):
        if log.has(key) and not any(map(finite, log.col(key))):
            whole(f"{log.label(key)!r} holds no numbers", "12" if key in ("rpm", "load", "maf", "mafv") else "")
    for key in ("load", "maf", "mafv", "ti", "iga"):
        stop = frozen(log, key, sound.get(key, never)) if log.has(key) else None
        if stop:  # what follows is not trusted either
            what = f"{log.label(key)!r} stands at {fmt(log.col(key)[stop[0]])} while rpm moves"
            out.append(Fault(stop[0], end if key != "iga" else stop[1], what + ": dead signal or substitute value",
                             "12" if key != "iga" else ""))

    # air mass, its voltage and load
    maf, load, volts, mid = log.col("maf"), log.col("load"), log.col("mafv"), NAN
    if maf and load:
        should = ratios(load, [m * md.STROKE / n if finite(m) and finite(n) and n > 0 else NAN for m, n in zip(maf, rpm)])
        moving = rate(log, rpm)
        use = [r and finite(s) and finite(d) and abs(d) < 1500 for r, s, d in zip(run, should, moving)]
        mid = median(itertools.compress(should, use))
        if finite(mid) and abs(mid - 1) > LOAD_OFF:
            whole(f"load is {mid:.2f} times air mass x 5556 / rpm over the whole log: wrong unit or scaling of load, air mass or rpm, "
                  "or a load that is not measured")
        elif finite(mid):
            bad = [u and abs(s - 1) > LOAD_OFF for u, s in zip(use, should)]
            for a, _ in spells(log, bad, LOAD_OFF_S)[:1]:
                out.append(Fault(a, end, f"load leaves air mass x 5556 / rpm ({should[a]:.2f} times): one of them is a substitute value or "
                                 "the air meter fails", "12"))
    for key, low, high, name in (("mafv", 0.1, 4.9, "air meter voltage"), ("maf", 0.5, math.inf, "air mass")):
        col = log.col(key)
        if col:
            for a, b in spells(log, [r and finite(v) and not low < v < high and not c for r, v, c in zip(run, col, clip)], 0.5)[:1]:
                out.append(Fault(a, end, f"{name} reads {fmt(col[a])} with the engine running: sensor, plug or supply; load is then a "
                                 "substitute", "12"))

    if load and not finite(mid) and not known_unit(log.units[log.keys["load"]]):
        whole(f"{log.label('load')!r} states no unit and there is no usable air mass to check it with: percent or mg/stk? Name it (mg/stk) if "
              "that is what it is")
    curves = [c for c in ecu.air_curves() if len(c) == 256] if ecu and maf and volts else []
    if curves:
        moving, flow_end = rate(log, rpm), air_end(log, ecu)[1]
        factor, tries = median(ecu.values("ip_fac_maf_kgh_cor") or [1.0]), []
        for curve in curves:
            vals = [curve[min(max(round(v / 0.01953), 0), 255)] / m for v, m, r, d in zip(volts, maf, run, moving)
                    if r and finite(v) and finite(m) and 20 < m < 0.99 * flow_end and finite(d) and abs(d) < 1500]
            tries += [median(vals), median(vals) * factor] if len(vals) >= 50 else [1.0]
        off = min(tries, key=lambda x: abs(x - 1))
        if abs(off - 1) > CURVE_OFF:
            whole(f"the logged air meter voltage through id_maf_tab of this image gives {off:.2f} times the logged air mass: another image or "
                  "curve was running [assumed: the voltage byte is the index of the curve]")

    # temperatures
    for key in ("clt", "iat", "oil_temp"):
        col = log.col(key)
        if not col:
            continue
        lo, hi = (-39.5, 214.5) if key == "oil_temp" else (-47.5, 142.5)
        vals = live(key)
        if vals and median(vals) > hi:
            whole(f"{log.label(key)!r} is about {median(vals):.0f}, more than its byte can hold in C: Fahrenheit?", "12" if key == "clt" else "")
            continue
        if key == "clt" and not known_unit(log.units[log.keys[key]]) and any(HOT < v < hi for v in vals):
            whole(f"{log.label(key)!r} states no unit and goes over {HOT:.0f}: Fahrenheit, or an engine that boils. Name it (F) or (C)")
        for a, b in runs([finite(v) and not lo < v < hi for v in col]):
            out.append(Fault(a, b, f"{log.label(key)!r} reads {col[a]:.0f} C, an end of its range: sensor or wiring open or shorted",
                             "12" if key == "clt" else ""))
        names, stock = SUBSTITUTES.get(key, ((), ()))
        subs = [v for v in map(ecu.constant, names) if v is not None] if ecu else []
        for value in dict.fromkeys(subs or stock):
            for a, b in spells(log, [r and finite(v) and abs(v - value) < 0.3 for r, v in zip(run, col)], 20.0)[:1]:
                out.append(Fault(a, b, f"{log.label(key)!r} stays at {value:.0f} C, the substitute value after a sensor fault", ""))

    # trims
    limits = trim_limits(ecu)
    for key in ("stft1", "stft2"):
        col, vals = log.col(key), live(key)
        if not vals:
            continue
        label = log.label(key)
        if abs(median(vals)) > 40 or min(vals) == max(vals) == -100:
            whole(f"{label!r} is about {median(vals):.0f}: not a trim in percent (raw counts, or no signal)", key[-1])
            continue
        for a, b in runs([finite(v) and (v <= -99.9 or v >= 99.0) for v in col])[:1]:
            out.append(Fault(a, end, f"{label!r} is at an end of its range: no trim", key[-1]))
        # at its limit, and near 0 in open loop, a working trim stands still
        for a, b in frozen_trims(log, key, [at_limit(v, limits) or abs(v) <= 0.8 for v in col]):
            out.append(Fault(a, b, f"{label!r} stands at {col[a]:+.1f}% while rpm moves: frozen, not a trim", key[-1]))

    # what the scaling of the ADX can get wrong
    tps, volt, amp = live("tps"), live("vb"), live("amp")
    if tps and max(tps) > 120:
        whole(f"{log.label('tps')!r} goes to {max(tps):.0f} deg: the scaling is about 4 times too high, or bytes are shifted", "")
    if volt and not 6 <= median(volt) <= 18:
        whole(f"{log.label('vb')!r} is about {median(volt):.1f} V with the engine running: not a battery voltage", "")
    if amp and not 500 <= median(amp) <= 1100:
        whole(f"{log.label('amp')!r} is about {median(amp):.0f} hPa: no ambient pressure", "")

    # a link that repeats its last packet
    cols = [log.cols[i] for i in set(log.keys.values()) - {log.keys.get("time")}]
    if len(cols) >= 5:
        same = [False] + [all(c[i] == c[i - 1] for c in cols) for i in range(1, log.n)]
        for a, b in spells(log, [s and r for s, r in zip(same, run)], 1.0):
            out.append(Fault(a, b, f"no channel changes for {log.time[b] - log.time[a]:.1f} s with the engine running: the log repeats its "
                             "last packet", "12"))
    return sorted(out, key=lambda f: f.first)


def fuel_rows(log: Log, faults: Sequence[Fault], banks: str = "") -> List[bool]:
    """Rows without a fault that spoils fuel numbers; those of the trims only when their banks are given."""
    ok = [True] * log.n
    for f in faults:
        if f.fuel == "12" or f.fuel and f.fuel in banks:
            ok[f.first:f.last + 1] = [False] * (f.last + 1 - f.first)
    return ok


def brief(log: Log, faults: Sequence[Fault], each: int = 3) -> Tuple[List[Fault], str]:
    """(the first faults of each kind, what is said about the others); for messages only, never to choose rows."""
    seen, shown, more = Counter(), [], []
    for f in faults:
        kind = re.sub(r"\d+(?:\.\d+)?", "", f.text)
        seen[kind] += 1
        (shown if seen[kind] <= each else more).append(f)
    return shown, (f"{len(more)} more of the same kind, the last from {log.time[more[-1].first]:.1f} s "
                   "(events --all --kind sensor lists them)" if more else "")


def fault_text(log: Log, faults: Sequence[Fault]) -> str:
    shown, more = brief(log, faults)
    return "; ".join([f"from {log.time[f.first]:.1f} s: {f.text}" for f in shown] + ([more] if more else []))


# ============================================================================ lambda

WHY_NOT_450 = ("MS45.0 has narrowband sensors before the catalyst, so the AFR channels are not a measurement{}. Use an "
               "external wideband")
FULL_PEDAL = 80.0  # % without an image; ip_pv_max_fl__n is 80.1 from 2000 rpm in stock files
FULL_SETTLE = 0.5  # s of full load before lambda is compared with the full load target [assumed]


def variant_of(args, ecu: Optional[Ecu]) -> str:
    """'MS45.0', 'MS45.1' or ''; the image comes before the option."""
    said = {"ms45.0": "MS45.0", "ms45.1": "MS45.1"}.get(args.variant or "", "")
    if ecu and said and ecu.variant != said:
        raise LogError(f"--variant {args.variant}, but the image is {ecu.variant} ({ecu.img.family})")
    return ecu.variant if ecu else said


def as_lambda(log: Log, key: str, args) -> Tuple[List[float], str]:
    """The column as lambda, and how it was read."""
    col, label, stated = log.col(key), log.label(key), known_unit(log.units[log.keys[key]])
    if args.wb_volts and key.startswith("wb"):
        scale = parse_bins(args.wb_volts)
        if len(scale) != 2 or not scale[1] or args.wb_unit == "auto":
            raise LogError("--wb-volts takes two numbers, value at 0 V and change per V, and needs --wb-unit afr or lambda")
        if stated not in ("V", "") or peak(col, 0, log.n - 1) > 5.5:
            raise LogError(f"{label!r} is not a 0 to 5 V signal: leave --wb-volts out")
        col = [scale[0] + scale[1] * v if 0.03 < v < 4.95 else NAN for v in col]
        unit, how = args.wb_unit, f"{scale[0]:g} + {scale[1]:g} x V, 0 V and 5 V left out"
    elif stated == "V":
        raise LogError(f"{label!r} is in volts: give --wb-volts \"value at 0 V,change per V\" from the controller's manual, and "
                       "--wb-unit")
    elif args.wb_unit != "auto" and key.startswith("wb"):
        unit, how = args.wb_unit, "--wb-unit"
    else:  # the size of the numbers decides: lambda and AFR do not overlap, and a header can be wrong
        mid = median(v for v in col if finite(v) and v > 0)
        if not finite(mid):
            raise LogError(f"{label!r} holds no usable reading")
        unit = "lambda" if 0.5 <= mid <= 2.1 else "afr" if 7 <= mid <= 30 else ""
        if not unit:
            raise LogError(f"{label!r} (median {fmt(mid)}) is neither lambda nor AFR")
        if unit == "lambda" and not stated and "lambda" not in label.lower():
            raise LogError(f"{label!r} (median {fmt(mid)}) states no unit and could be lambda or volts: give --wb-unit lambda, or --wb-volts")
        if stated and stated.lower() != unit:
            raise LogError(f"{label!r} says {stated}, its numbers (median {fmt(mid)}) say {unit}: give --wb-unit or correct the header")
        how = "stated" if stated else "from the size of its numbers [assumed]"
    div = 14.7 if key.startswith("afr") else args.wb_stoich
    return [v / div if unit == "afr" else v for v in col], \
        f"{label!r}, {unit}, {how}" + (f", / {div:g}" if unit == "afr" else "")


CRUISE_ROWS = 50
CRUISE_OFF = 0.10  # share by which lambda may leave the target in warm closed loop [assumed]


def resting(log: Log, col: Sequence[float]) -> List[bool]:
    """Rows where a trim stays at exactly 0 for 2 s: open loop [assumed]."""
    out = [False] * log.n
    for a, b in spells(log, [v == 0 for v in col], 2.0):
        out[a:b + 1] = [True] * (b + 1 - a)
    return out


def setpoint_proof(log: Log, key: str, ecu: Optional[Ecu], cut: Sequence[bool]) -> str:
    """What in this log shows that an AFR channel of the DME is no measurement, or ""."""
    col, rpm, rich, said = log.col(key), log.col("rpm"), ecu.table("ip_lamb_fl__n") if ecu else None, []
    if rpm is None or known_unit(log.units[log.keys[key]]) not in ("", "AFR"):
        return ""
    gaps = sorted(abs(v - 14.7 * rich.at(n, 0)) for v, n, f in zip(col, rpm, settled_full(log, ecu))
                  if f and finite(v) and finite(n)) if rich else []
    if len(gaps) >= 20:
        near = max(math.ceil(gaps[math.ceil(0.95 * len(gaps)) - 1] * 100 - 1e-9) / 100, 0.01)
        if near <= 0.1:
            said.append(f"equals the full load table ip_lamb_fl__n within {near:.2f} AFR in {sum(g <= near + 1e-9 for g in gaps)} of {len(gaps)} rows: "
                        "it repeats the setpoint")
    cuts = [[v for v in itertools.islice(col, bisect.bisect_left(log.time, log.time[a] + 0.3), b + 1) if finite(v)]
            for a, b in spells(log, cut, CUT_S)]
    if cuts and all(c and max(c) - min(c) < 0.02 and 7 < c[0] < 14.7 * CUT_LEAN for c in cuts):
        said.append(f"stays at {median(c[0] for c in cuts):.2f} through {len(cuts)} fuel cut(s) of {CUT_S:g} s or more, which no sensor does")
    return ", and it ".join(said)


def not_450(log: Log, key: str, ecu: Optional[Ecu], cut: Sequence[bool]) -> str:
    """Why an AFR channel of MS45.0 is not used, with the proof from this log when there is one."""
    proof = setpoint_proof(log, key, ecu, cut)
    return WHY_NOT_450.format(f". Proof from this log: it {proof}" if proof else " (the setpoint or a constant [assumed])")


def cruise_lambda(log: Log, ecu: Optional[Ecu], lam: Sequence[float], bank: int, cut: Sequence[bool]) -> Tuple[float, int, float]:
    """(median of lambda / target where the pedal is known and not at full load, rows, allowed share). In closed loop the controller holds the target,
    so a constant factor there is the scale of the column. Without trims or coolant twice as much is allowed."""
    rpm, load, clt, trim, pedal = (log.col(k) for k in ("rpm", "load", "clt", f"stft{bank}", "pedal"))
    base, full = ecu.table("ip_lamb_bas_1") if ecu and load else None, full_load(log, ecu)[0]
    limits, rest = trim_limits(ecu), resting(log, trim) if trim else [False] * log.n
    vals = []
    for i, v in enumerate(lam if pedal else ()):
        if finite(v) and v < 1.5 and not cut[i] and finite(pedal[i]) and not full[i] and finite(rpm[i]) and rpm[i] > 1000 and not rest[i] \
                and (not clt or clt[i] >= 70) and (not trim or not at_limit(trim[i], limits)):
            vals.append(v / (base.at(rpm[i], load[i]) if base and finite(load[i]) else 1.0))
    return median(vals), len(vals), CRUISE_OFF * (1 if clt and trim else 2)


def follows_target(log: Log, ecu: Optional[Ecu], lam: Sequence[float]) -> bool:
    """Does lambda equal the full load setpoint to 0.1 AFR in every row, as no sensor does?"""
    rich = ecu.table("ip_lamb_fl__n") if ecu else None
    if not rich:
        return False
    late = settled_full(log, ecu)
    gaps = [abs(v - rich.at(n, 0)) for v, n, f in zip(lam, log.col("rpm"), late) if f and finite(v) and finite(n)]
    return len(gaps) >= 10 and max(gaps) <= 0.1 / 14.7


def measured_lambda(log: Log, args, ecu: Optional[Ecu], cut: Sequence[bool]) -> \
        Tuple[Dict[int, List[float]], List[str], List[Fault]]:
    """({bank: lambda}, notes, faults) from the external wideband, else from the DME's own channels on MS45.1."""
    out, notes, faults = {}, [], []
    keys = {b: f"wb{b}" for b in (1, 2) if log.has(f"wb{b}")}
    keys = keys or {b: f"afr{b}" for b in (1, 2) if log.has(f"afr{b}")}
    variant, own = variant_of(args, ecu), CHANNELS["afr1"][1] + CHANNELS["afr2"][1]
    for bank, key in list(keys.items()):  # also when --map names a channel of the DME as the wideband
        if norm(log.label(key)) in own and variant != "MS45.1":
            text = f"{log.label(key)!r} not used as lambda: " + (not_450(log, key, ecu, cut) if variant else
                    "whether the DME is MS45.0 (narrowband) or MS45.1 (wideband) is not known: give --xdf and --bin, or --variant")
            notes.append(text)
            faults += [Fault(0, log.n - 1, text, "")] if key.startswith("wb") else []
            del keys[bank]
    injected = no_injection(log, args.min_rpm)
    for bank, key in keys.items():
        try:
            lam, how = as_lambda(log, key, args)
        except LogError as error:
            notes.append(f"WARNING: {error}")
            faults.append(Fault(0, log.n - 1, f"lambda bank {bank} not used: {error}", ""))
            continue
        lam = [v if finite(v) and v >= 0.5 else NAN for v in lam]
        dead, seen = "", any(map(finite, lam))
        for a, b in stills(log, key, after(log, cut, AFTER_CUT)):  # in a fuel cut a sensor at the end of its range is right
            faults.append(Fault(a, b, f"{log.label(key)!r} stands at lambda {fmt(lam[a])} from {log.time[a]:.1f} to {log.time[b]:.1f} s while "
                                "rpm moves: not used as lambda there", ""))
            lam[a:b + 1] = [NAN] * (b + 1 - a)
        if seen and not any(finite(v) and not c for v, c in zip(lam, cut)):
            notes.append(f"lambda bank {bank} not checked: {log.label(key)!r} does not move")
            continue
        slow = [(a, b) for a, b in spells(log, injected or cut, CUT_S) if any(map(finite, lam[a:b + 1]))]
        lean = any(peak(lam, a, b) >= CUT_LEAN for a, b in slow)
        level, rows, slack = cruise_lambda(log, ecu, lam, bank, cut)
        copies = norm(log.label(key)) in own and not lean and follows_target(log, ecu, lam)
        if not any(map(finite, lam)):
            dead = "holds no usable reading"
        elif copies:
            dead = "matches ip_lamb_fl__n within 0.1 AFR in every row at full load and no fuel cut shows it lean: a setpoint"
        elif rows >= CRUISE_ROWS and abs(level - 1) > slack:
            dead = (f"reads {level:.2f} times the lambda that the controller holds in cruise ({rows} rows): not a mixture error but the scale. "
                    f"An AFR of a gauge set to another fuel needs its stoich value (--wb-stoich, about 9.8 for ethanol), volts need --wb-volts")
        elif slow and not lean and injected:
            dead = f"never passes lambda {CUT_LEAN:g} in {len(slow)} fuel cut(s) of {CUT_S:g} s or more: a setpoint, or a dead sensor"
        if dead:
            faults.append(Fault(0, log.n - 1, f"{log.label(key)!r} {dead}: not used as lambda", ""))
            continue
        out[bank] = lam
        notes.append(f"lambda bank {bank} from {how}")
        if not lean:
            notes.append(f"WARNING: {log.label(key)!r} is not proven to be a measurement: no fuel cut of {CUT_S:g} s in the log shows it lean. A "
                         "setpoint or a dead sensor would look the same, so no lambda event here does not mean the mixture is right")
        if rows < CRUISE_ROWS:
            notes.append(f"WARNING: the scale of {log.label(key)!r} is not proven: no warm cruise in closed loop to compare with")
    return out, notes, faults


def after(log: Log, mask: Sequence[bool], seconds: float) -> List[bool]:
    """Rows of the mask and those up to so many seconds after one."""
    last, out = -1e18, []
    for t, m in zip(log.time, mask):
        last = t if m else last
        out.append(t - last <= seconds)
    return out


def full_load(log: Log, ecu: Optional[Ecu]) -> Tuple[List[bool], str]:
    """(rows at full load, how that was seen)."""
    pedal, rpm = log.col("pedal"), log.col("rpm")
    if pedal is None or rpm is None:
        return [False] * log.n, "full load is not seen: no pedal in the log"
    need = ecu.table("ip_pv_max_fl__n") if ecu else None
    low = (ecu.constant("c_n_min_fl_dly") if ecu else None) or 1216.0
    return [finite(p) and finite(n) and n >= low and p >= (need.at(n, 0) if need else FULL_PEDAL) for p, n in zip(pedal, rpm)], \
        "pedal above ip_pv_max_fl__n" if need else f"pedal above {FULL_PEDAL:g}% [assumed]"


def settled_full(log: Log, ecu: Optional[Ecu]) -> List[bool]:
    """Rows at full load for FULL_SETTLE or longer."""
    return held(log, full_load(log, ecu)[0], FULL_SETTLE)


def held(log: Log, mask: Sequence[bool], seconds: float) -> List[bool]:
    """Rows where the mask has held for so long without a break in the log."""
    out, since, fresh = [], NAN, breaks(log)
    for i, (t, m) in enumerate(zip(log.time, mask)):
        since = (since if finite(since) and i not in fresh else t) if m else NAN
        out.append(m and t - since >= seconds)
    return out


NO_PEDAL = "no pedal in the log, so full load and part load cannot be told apart (--map pedal=\"column\")"


def target_lambda(log: Log, args, ecu: Optional[Ecu]) -> Tuple[Optional[List[float]], str]:
    """(lambda asked for per row, NaN where that is not known; where it came from)."""
    full, how = full_load(log, ecu)
    settled, pedal = held(log, full, FULL_SETTLE), log.col("pedal")
    if args.target_lambda:
        goal = args.target_lambda
        if not 0.5 <= goal <= 1.5:
            raise LogError(f"--target-lambda {goal:g} is not a lambda; divide the AFR by its stoich value")
        if not pedal:
            return None, NO_PEDAL
        rich = goal < 0.97
        return [goal if (s if rich else finite(p) and not f) else NAN for f, s, p in zip(full, settled, pedal)], \
            f"--target-lambda {goal:g}, compared only {'at' if rich else 'outside'} full load ({how})"
    rich, base = (ecu.table("ip_lamb_fl__n"), ecu.table("ip_lamb_bas_1")) if ecu else (None, None)
    if not rich:
        return None, "no target: give --xdf and --bin, or --target-lambda"
    if not pedal:
        return None, NO_PEDAL
    rpm, load, clt = log.col("rpm"), log.col("load"), log.col("clt")
    warm = [c >= 70 for c in clt] if clt else [False] * log.n
    out = []
    for i in range(log.n):
        n = rpm[i]
        if full[i]:
            out.append(rich.at(n, 0) if settled[i] else NAN)
        else:
            out.append(base.at(n, load[i]) if base and load and warm[i] and finite(pedal[i]) and finite(n) and finite(load[i]) else NAN)
    return out, f"ip_lamb_fl__n at full load ({how}), " + (
        "ip_lamb_bas_1 elsewhere with a warm engine" if clt else
        "nothing elsewhere: without coolant temperature a warm-up cannot be told from a fault") + "; ip_lamb_cop may ask for richer"


def trim_limits(ecu: Optional[Ecu]) -> Tuple[float, float]:
    """(lowest, highest) short-term trim. Without an image the narrowest pair of the stock images counts."""
    low, high = ((ecu.constant(f"c_lam_{k}") if ecu else None) or (ecu.constant(f"c_lam_out_{k}") if ecu else None) for k in ("min", "max"))
    return low or -25.0, high or 28.0


def at_limit(trim: float, limits: Tuple[float, float]) -> bool:
    """Is the trim within 1 % of a controller limit, or past it? A missing value counts too."""
    return not limits[0] + 1 < trim < limits[1] - 1


def trim_reasons(log: Log, ecu: Optional[Ecu], banks: str, good: Sequence[bool], run: Sequence[bool], cut: Sequence[bool],
                 min_clt: float = 70, settle: float = 0.5, max_rate: float = 20, anyway: bool = False) -> Iterator[str]:
    """Per row: why its short-term trims say nothing about the maps, "" when they do."""
    rpm, load, clt, pedal = (log.col(k) for k in ("rpm", "load", "clt", "pedal"))
    cols, full = [log.col(f"stft{b}") for b in banks], full_load(log, ecu)[0]
    limits, (top, end) = trim_limits(ecu), air_end(log, ecu)
    speed, rests, last_bad = rate(log, pedal) if pedal else [0.0] * log.n, [resting(log, c) for c in cols], -1e18
    fresh = breaks(log)
    for i, t in enumerate(log.time):
        reason = ("rpm missing" if not finite(rpm[i]) else "engine not running" if not run[i] else "fuel cut" if cut[i] else
                  "after a gap" if i in fresh else
                  "pedal moving" if not abs(speed[i]) <= max_rate else "")
        idle = [b for b, rest in zip(banks, rests) if rest[i]]
        if reason:
            last_bad = t
        elif t - last_bad < settle:
            reason = "settling"
        elif not good[i] and not anyway:
            reason = "sensor fault"
        elif top[i] and not anyway:
            reason = f"air mass at the end of id_maf_tab ({end:.0f} kg/h)"
        elif clt and not clt[i] >= min_clt:
            reason = f"cold (coolant under {min_clt:g})"
        elif full[i]:
            reason = "full load"
        elif idle:
            reason = f"trim of bank {' and '.join(idle)} rests at 0 (open loop [assumed])"
        elif not (load and finite(load[i]) and all(finite(c[i]) for c in cols)):
            reason = "trim or load missing"
        elif any(at_limit(c[i], limits) for c in cols):
            reason = "trim at the controller limit"
        yield reason


# ============================================================================ filters

_TOK = re.compile(r"""\s*(?:(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<str>"[^"]*"|'[^']*')|
    (?P<op><=|>=|==|!=|[<>()+\-*/])|(?P<name>[A-Za-z_][A-Za-z0-9_]*))""", re.X)


def truth(v: float) -> bool:
    """A filter value as a condition: an empty (NaN) cell is false, never true."""
    return finite(v) and bool(v)


def not_(v: float) -> float:
    """Filter 'not': an empty (NaN) cell stays empty, so neither 'x' nor 'not x' selects it."""
    return v if v != v else (0.0 if v else 1.0)


def cmp_(f, a: float, b: float) -> float:
    """Filter comparison: empty (NaN) if either side is empty, so 'not' cannot turn it true."""
    return NAN if (a != a or b != b) else float(f(a, b))


def and_(a: float, b: float) -> float:
    """Filter 'and': false if either side is false; else empty if either side is empty."""
    if a == 0 or b == 0:
        return 0.0
    return NAN if (a != a or b != b) else 1.0


def or_(a: float, b: float) -> float:
    """Filter 'or': true if either side is true; else empty if either side is empty."""
    if truth(a) or truth(b):
        return 1.0
    return NAN if (a != a or b != b) else 0.0


class Expr:
    """Compile a filter to row -> float. Names are channel keys; quoted text is a column name. No eval."""

    def __init__(self, text: str, log: Log):
        self.log, self.toks, self.p = log, [], 0
        s, pos = text.strip(), 0
        while pos < len(s):
            m = _TOK.match(s, pos)
            if not m:
                raise LogError(f"cannot read the filter near {s[pos:pos + 20]!r}")
            pos = m.end()
            kind, val = m.lastgroup, m.group(m.lastgroup)
            if kind == "str":
                kind, val = "name", val[1:-1]
            elif kind == "name" and val.lower() in ("and", "or", "not"):
                kind, val = "op", val.lower()
            self.toks.append((kind, val))
        if not self.toks or len(self.toks) > 300:
            raise LogError("empty or oversized filter")
        self.fn = self._or()
        if self.p != len(self.toks):
            raise LogError(f"unexpected {self.toks[self.p][1]!r} in the filter")

    def _peek(self):
        return self.toks[self.p] if self.p < len(self.toks) else ("eof", "")

    def _take(self, val=None):
        tok = self._peek()
        if val is not None and tok[1] != val:
            raise LogError(f"expected {val!r} in the filter, found {tok[1] or 'the end'!r}")
        self.p += 1
        return tok

    def _chain(self, sub, ops, make):
        a = sub()
        while self._peek()[0] == "op" and self._peek()[1] in ops:
            op = self._take()[1]
            a = make(op, a, sub())
        return a

    def _or(self):
        return self._chain(self._and, ("or",), lambda o, a, b: lambda i: or_(a(i), b(i)))

    def _and(self):
        return self._chain(self._not, ("and",), lambda o, a, b: lambda i: and_(a(i), b(i)))

    def _not(self):
        if self._peek() == ("op", "not"):
            self._take()
            a = self._not()
            return lambda i: not_(a(i))
        cmp = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
               "==": lambda x, y: abs(x - y) < 1e-9, "!=": lambda x, y: abs(x - y) >= 1e-9}
        a = self._sum()
        if self._peek()[0] != "op" or self._peek()[1] not in cmp:
            return a
        op, b = cmp[self._take()[1]], self._sum()
        if self._peek()[0] == "op" and self._peek()[1] in cmp:
            raise LogError("comparisons cannot be chained in the filter: write 2000 < rpm and rpm < 3000, "
                           "not 2000 < rpm < 3000")
        return lambda i: cmp_(op, a(i), b(i))

    def _sum(self):
        return self._chain(self._prod, ("+", "-"),
                           lambda o, a, b: (lambda i: a(i) + b(i)) if o == "+" else (lambda i: a(i) - b(i)))

    def _prod(self):
        return self._chain(self._atom, ("*", "/"), lambda o, a, b: (lambda i: a(i) * b(i)) if o == "*"
                           else (lambda i: a(i) / b(i) if b(i) else NAN))

    def _atom(self):
        kind, val = self._take()
        if kind == "num":
            v = float(val)
            return lambda i: v
        if (kind, val) == ("op", "-"):
            a = self._atom()
            return lambda i: -a(i)
        if (kind, val) == ("op", "("):
            a = self._or()
            self._take(")")
            return a
        if kind == "name":
            if val in ("abs", "d") and self._peek() == ("op", "("):
                self._take()
                if val == "d":
                    name = self._take()[1]
                    dc = rate(self.log, column(self.log, name))
                    self._take(")")
                    return lambda i: dc[i]
                a = self._or()
                self._take(")")
                return lambda i: abs(a(i))
            c = column(self.log, val)
            return lambda i: c[i]
        raise LogError(f"unexpected {val or 'end'!r} in the filter")

    def mask(self) -> List[bool]:
        out = []
        for i in range(self.log.n):
            out.append(truth(self.fn(i)))
        return out


def column(log: Log, key: str) -> List[float]:
    """A channel key, else an exact column name, else one that differs only in unit or spelling. time is in seconds from the start, as --from and --to are."""
    if key.lower() == "time":
        return log.time
    if key.lower() in log.keys:
        return log.col(key.lower())
    if key in log.names:
        return log.cols[log.names.index(key)]
    for i, n in enumerate(log.names):
        if norm(n) == norm(key):
            return log.cols[i]
    raise LogError(f"unknown channel {key!r}; keys matched: {', '.join(sorted(log.keys))}; or quote a column name")


def select(log: Log, args) -> List[bool]:
    m = [(args.t_from is None or t >= args.t_from) and (args.t_to is None or t <= args.t_to) for t in log.time]
    if args.where:
        try:
            m = [a and b for a, b in zip(m, Expr(args.where, log).mask())]
        except RecursionError as error:
            raise LogError("the filter is nested too deeply") from error
    return m


def pick(log: Log, spec: Optional[str], default: Sequence[str]) -> List[Tuple[str, List[float]]]:
    names = [s.strip() for s in spec.split(",")] if spec else [k for k in default if log.has(k)]
    return [(n, column(log, n)) for n in names]

# ============================================================================ info, channels, stats, show

CORE = ("rpm", "load", "maf", "pedal", "tps", "iga", "ti", "stft1", "stft2", "afr1", "wb1", "iat", "clt")


def cmd_info(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    t, steps = log.time, [b - a for a, b in zip(log.time, log.time[1:])]
    med = median_step(t)
    limit = max(args.gap, 3 * med)
    gaps = [(t[i], s) for i, s in enumerate(steps) if s > limit]
    matched = {k: log.names[i] for k, i in sorted(log.keys.items())}
    unmatched = [n for i, n in enumerate(log.names) if i not in log.keys.values()]
    whole = filled(log)
    log.notes += blank_notes(log, whole)
    log = whole
    run = running(log, args.min_rpm) if log.has("rpm") else [False] * log.n
    faults = health(log, ecu, args.min_rpm)
    log.notes += blind_notes(log)
    variant = variant_of(args, ecu)
    if log.has("afr1") or log.has("afr2"):
        cut = fuel_cut(log, args.min_rpm)[0] if log.has("rpm") else [False] * log.n
        whys = {k: not_450(log, k, ecu, cut) for k in ("afr1", "afr2") if log.has(k)} if variant == "MS45.0" else {
            "": "wideband sensors, taken as measured lambda [assumed]" if variant else "measured on MS45.1 only; give --xdf and --bin, or --variant"}
        log.notes += [f"AFR-BANK1/2: {next(iter(whys.values()))}"] if len(set(whys.values())) == 1 else [
            f"{log.label(k)!r}: {why}" for k, why in whys.items()]
    full = [pull_facts(log, a, b) for a, b in pulls(log, ecu)] if log.has("rpm") and log.has("pedal") else None
    out = {"file": log.path, "format": log.fmt, "rows": log.n, "columns": len(log.names), "duration_s": t[-1] if t else 0.0,
           "rate_hz": 1 / med if med else NAN, "time_source": log.time_source,
           "running_s": sum(s for i, s in enumerate(steps) if run[i] and s <= limit),
           "max_rpm": max((v for v in log.col("rpm") or [] if finite(v)), default=NAN),
           "gaps": [{"at_s": a, "length_s": s} for a, s in gaps[:20]], "gap_count": len(gaps), "full_load_pulls": full, "mapping": matched,
           "unmatched_columns": unmatched, "not_matched": [k for k in CORE if k != "wb1" and not log.has(k)],
           "image": {"family": ecu.img.family, "variant": ecu.variant, "id": ecu.img.calibration_id, "size": ecu.img.size_text}
           if ecu else {}, "faults": [{"from_s": t[f.first], "to_s": t[f.last], "text": f.text} for f in faults], "notes": log.notes}
    if args.json:
        emit(out)
        return 0
    print(f"{log.path}  [{log.fmt}]")
    print(f"rows {log.n}, columns {len(log.names)}, duration {out['duration_s']:.1f} s, {out['rate_hz']:.1f} Hz; "
          f"time from {log.time_source}")
    print(f"engine running (rpm >= {args.min_rpm:g}) {out['running_s']:.1f} s, max rpm {fmt(out['max_rpm'])}")
    if ecu:
        print(ecu)
    print(f"gaps longer than {limit:.2f} s: {len(gaps)}" + "".join(f"\n  at {a:.2f} s: {s:.2f} s" for a, s in gaps[:10]))
    print("full load pulls: " + ("not seen, no engine speed or pedal in the log" if full is None else str(len(full))))
    for facts in full or ():
        print(f"  {facts['from_s']:.2f}-{facts['to_s']:.2f} s: {pull_text(facts)}")
    shown, more = brief(log, faults)
    for f in shown:
        print(f"! {t[f.first]:.2f}-{t[f.last]:.2f} s: {f.text}")
    if more:
        print("! " + more)
    print("mapped:")
    for k, n in matched.items():
        print(f"  {k:12s} {n}")
    if unmatched:
        print("columns not mapped: " + ", ".join(unmatched))
    if out["not_matched"]:
        print("not found (map them if logged under another name): " + ", ".join(out["not_matched"]))
    for note in log.notes:
        print("note: " + note)
    return 0


NO_SENSOR = {"map": (90.0, 110.0), "fuelp": (0.0, 0.0)}  # what the two pressure channels rest at


def stuck(col: Sequence[float], run: Sequence[bool]) -> bool:
    vals = [v for v in itertools.compress(col, run) if math.isfinite(v)]
    return len(vals) > 100 and min(vals) == max(vals)


def cmd_channels(log: Log, args) -> int:
    run = running(log, args.min_rpm) if log.has("rpm") else [True] * log.n
    mask = select(log, args)
    live = [r and m for r, m in zip(run, mask)]
    keys = {i: k for k, i in log.keys.items()}
    out = []
    for i, name in enumerate(log.names):
        vals = [v for v in itertools.compress(log.cols[i], mask) if math.isfinite(v)]
        flags = []
        if not vals:
            flags.append("no numbers")
        elif max(vals) == min(vals):
            flags.append("constant")
        low, high = NO_SENSOR.get(keys.get(i, ""), (1.0, 0.0))
        if vals and max(vals) == min(vals) and low <= vals[0] <= high:
            flags.append("no sensor")
            log.notes.append(f"{name!r} stays at {fmt(vals[0])}: this DME has no such sensor [assumed: no pin in the pinout]. The channel is no "
                             f"measurement, so it says nothing about {'boost' if keys[i] == 'map' else 'rail pressure'}")
        elif stuck(log.cols[i], live):
            flags.append("stuck while running")
        out.append({"column": name, "key": keys.get(i, ""), "unit": log.units[i], "min": min(vals, default=NAN),
                    "mean": sum(vals) / len(vals) if vals else NAN, "max": max(vals, default=NAN), "flags": flags})
    if args.json:
        emit({"channels": out, "notes": log.notes})
        return 0
    print(table_text([[o["column"], o["key"], o["unit"], fmt(o["min"]), fmt(o["mean"]), fmt(o["max"]),
                       "; ".join(o["flags"])] for o in out],
                     ["column", "key", "unit", "min", "mean", "max", "flags"]))
    for note in log.notes:
        print("note: " + note)
    return 0


def cmd_stats(log: Log, args) -> int:
    mask = select(log, args)
    out = []
    for name, col in pick(log, args.channels, CORE):
        vals = [v for v, m in zip(col, mask) if m and finite(v)]
        out.append({"channel": name, "n": len(vals), "min": min(vals, default=NAN), "p5": percentile(vals, 5),
                    "p50": percentile(vals, 50), "mean": sum(vals) / len(vals) if vals else NAN,
                    "p95": percentile(vals, 95), "max": max(vals, default=NAN)})
    if args.json:
        emit({"rows": sum(mask), "stats": out, "mapping": log.mapping()})
        return 0
    print(f"{sum(mask)} of {log.n} rows selected")
    print(table_text([[o["channel"], str(o["n"])] + [fmt(o[k]) for k in ("min", "p5", "p50", "mean", "p95", "max")]
                      for o in out], ["channel", "n", "min", "p5", "p50", "mean", "p95", "max"]))
    footer(log)
    return 0


def cmd_show(log: Log, args) -> int:
    chosen = pick(log, args.channels, ("rpm", "load", "map", "pedal", "iga", "ti", "stft1", "wb1"))
    idx = [i for i, m in enumerate(select(log, args)) if m]
    if args.every:
        keep, last = [], -1e18
        for i in idx:
            if log.time[i] - last >= args.every:
                keep.append(i)
                last = log.time[i]
        idx = keep
    if len(idx) > args.max_rows:
        step = len(idx) / args.max_rows
        idx = [idx[int(k * step)] for k in range(args.max_rows)]
    if args.json:
        emit({"columns": ["t_s"] + [n for n, _ in chosen],
              "rows": [[log.time[i]] + [c[i] for _, c in chosen] for i in idx]})
        return 0
    print(table_text([[f"{log.time[i]:.2f}"] + [fmt(c[i]) for _, c in chosen] for i in idx],
                     ["t s"] + [n for n, _ in chosen]))
    footer(log)
    return 0

# ============================================================================ events

EVENT_KINDS = ("air", "battery", "duty", "fuel-time", "gap", "knock", "lambda", "limiter", "load-axis", "overrun", "pull", "sensor", "throttle", "timing",
               "trim", "vanos")
MAPS = ("ip_iga_bas_ron_98__n__maf", "ip_mff_cor_1")  # ip_lamb_bas_1 ends at 500 or 550, which a stock engine passes at full load
LIMIT_MARGIN = 64  # rpm, two counts of the channel [assumed]
LIMIT_NEAR = 250  # rpm under the limit from which a closing throttle is put down to it [assumed]
END_LEAN, END_TRIM = 0.02, 1.5  # rise of lambda and of the trim (%) past the end of the air meter curve [assumed]
LOUD, LOUD_SPREAD = 1.4, 1.15  # factor of a cylinder over the others, and how far it may change between conditions [assumed]
SLOPE_STOCK, LOAD_STOCK = 0.701, 956.0  # highest cell of ip_eff_vol_slop_max and ip_maf_sp in the stock images of 4560BO and 4570LO
SLOPE_FAR = 1.2  # [assumed]
TREND = 2.0  # % by which the trims of both banks must change between the lowest and the highest quarter of air mass [assumed]
TREND_ROWS = 100  # rows in each quarter
PULL_S, PULL_RPM = 1.0, 500  # shortest full load pull [assumed]
AIR_OFF = 0.12  # share by which full load air may leave the model before it is listed [assumed]
TIME_OFF = 0.07  # the same for injection time against the file: the constant alone may be 4 % off [assumed]
TIME_SPREAD = 0.05  # by which that ratio may change over rpm and still count as one factor [assumed]
AFTER_CUT = 0.5  # s after a fuel cut in which a lambda sensor still sees air [assumed]
KNOCK_ABOVE = 0.3  # V that a cylinder must also stand above its own level [assumed]
KNOCK_OTHERS = 1.3  # the other cylinders stay under this share of their own level [assumed]
CAM_RPM = 1200  # below it other setpoint maps (idle) apply [assumed]
CAM_S = 1.5  # s a cam may need to get there [assumed]


def event_kinds(text: str) -> List[str]:
    """The type of --kind."""
    kinds = [k.strip() for k in text.split(",")]
    wrong = [k for k in kinds if k not in EVENT_KINDS]
    if wrong:
        raise argparse.ArgumentTypeError(f"{', '.join(map(repr, wrong))}: the kinds are {', '.join(EVENT_KINDS)}")
    return kinds


class Events:
    def __init__(self, log: Log):
        self.log, self.list = log, []

    def add(self, kind: str, a: int, b: int, text: str, problem: bool = False, **more):
        self.list.append({"kind": kind, "t0": self.log.time[a], "t1": self.log.time[b], "text": text,
                          "problem": problem, **more})

    def where(self, kind: str, mask: Sequence[bool], text: Callable[[int, int], str], min_s: float = 0.0,
              problem: bool = False):
        for a, b in spells(self.log, mask, min_s):
            self.add(kind, a, b, text(a, b), problem)


def rev_limit(log: Log, args, ecu: Optional[Ecu]) -> Tuple[Optional[Callable[[int], float]], str]:
    """(limit per row, source)"""
    if args.limit_rpm:
        return (lambda i: args.limit_rpm), "--limit-rpm"
    name = f"id_n_max_{args.gearbox}"
    vals = ecu.values(name) if ecu else []
    if not vals:
        return None, ""
    gear = log.col("gear")
    if gear is None:
        return (lambda i: min(vals)), f"lowest value of {name}; gear not logged"
    return (lambda i: vals[min(max(int(gear[i]), 0), len(vals) - 1)] if finite(gear[i]) else min(vals)), name


def knock_columns(log: Log) -> Dict[int, Sequence[float]]:
    """{cylinder: its knock voltage}, those in the log."""
    return {c: log.col(f"knkv{c}") for c in range(1, 7) if log.has(f"knkv{c}")}


def knock_marks(log: Log, args, run: Sequence[bool]) -> Tuple[Dict[int, List[bool]], Callable[[int, int], float]]:
    """({cylinder: rows where its voltage stands out}, its usual level by cylinder and row): against its own median at this rpm and load, others quiet."""
    cols = knock_columns(log)
    if len(cols) < 2:
        return {}, lambda c, i: NAN
    rpm, load = log.col("rpm"), log.col("load")
    where = [(int(n // 500), int(m // 150) if load and finite(m) else 0) if r else None
             for n, m, r in zip(rpm, load or [0.0] * log.n, run)]
    usual: Dict[Tuple, List[float]] = {}
    for i, cell in enumerate(where):
        if cell:
            for c, col in cols.items():
                if finite(col[i]):
                    usual.setdefault((cell, c), []).append(col[i])
    level = {k: median(v) for k, v in usual.items() if len(v) >= 10}
    out = {c: [False] * log.n for c in cols}
    for i, cell in enumerate(where):
        if not cell:
            continue
        share = {c: col[i] / level[cell, c] for c, col in cols.items() if finite(col[i]) and level.get((cell, c), 0) > 0}
        for c, s in share.items():
            out[c][i] = (s >= args.knock and cols[c][i] - level[cell, c] >= KNOCK_ABOVE
                         and median(v for k, v in share.items() if k != c) < KNOCK_OTHERS)  # costly, so last
    return out, lambda c, i: level[where[i], c]


def tps_scale(tps: Sequence[float]) -> float:
    """The throttle channel is in degrees, or 3.98 times too high when it passes what a throttle can reach; see health()."""
    return 3.98 if peak(tps, 0, len(tps) - 1) > 120 else 1.0


def open_rows(log: Log, args, ecu: Optional[Ecu], good: Sequence[bool], top: Sequence[bool]) -> List[int]:
    """Rows of settled full load with an open throttle, sound sensors, an air mass below the end of the curve, off the limiter."""
    rpm, load, tps = log.col("rpm"), log.col("load"), log.col("tps")
    limit, wide = rev_limit(log, args, ecu)[0], args.throttle * tps_scale(tps) if tps else 0.0
    return [i for i, full in enumerate(settled_full(log, ecu))
            if full and good[i] and not top[i] and rpm[i] >= 2000 and finite(load[i])
            and not (tps and not tps[i] >= wide) and not (limit and rpm[i] >= limit(i) - LIMIT_NEAR)]


def trim_trend(log: Log, ecu: Optional[Ecu], cut: Sequence[bool]) -> str:
    """How the short-term trims of both banks change with air mass in closed loop, or "" when they do not or that is not sure."""
    maf, cols = log.col("maf"), [log.col(f"stft{b}") for b in (1, 2)]
    if not maf or None in cols or not log.has("pedal") or not log.has("clt"):
        return ""
    good = fuel_rows(log, [f for f in health(log, ecu, 400) if f.fuel], "12")
    use = sorted((maf[i], i) for i, why in enumerate(trim_reasons(log, ecu, "12", good, running(log, 400), cut)) if not why and finite(maf[i]))
    part = len(use) // 4
    if part < TREND_ROWS:
        return ""
    low, high = use[:part], use[-part:]
    flow = [median(m for m, _ in rows) for rows in (low, high)]
    if flow[1] < 2 * flow[0]:
        return ""
    ends = [[median(col[i] for _, i in rows) for rows in (low, high)] for col in cols]
    said = " and ".join(f"{a:+.1f} to {b:+.1f}%" for a, b in ends) + f" from about {flow[0]:.0f} to {flow[1]:.0f} kg/h in closed loop"
    if all(b - a >= TREND and b >= TREND for a, b in ends):
        return f"the short-term trims of both banks grow with air mass, {said}: as with a meter that reads low, or fuel pressure that falls with flow"
    if all(a - b >= TREND and a >= TREND for a, b in ends):
        return f"the short-term trims of both banks fade with air mass, {said}: as with a leak behind the meter"
    return ""


def full_load_air(log: Log, ecu: Optional[Ecu], rows: Sequence[int], cut: Sequence[bool]):
    """(first row, last row, ratio, text): measured load at full throttle against the full load line of the manifold model,
    ip_eff_vol_slop_max x ambient pressure - ip_eff_vol_ofs_max. Or why that cannot be compared. rows: from open_rows()."""
    slope, offset = (ecu.table(f"ip_eff_vol_{k}_max") if ecu else None for k in ("slop", "ofs"))
    rpm, load, amp = (log.col(k) for k in ("rpm", "load", "amp"))
    if not (slope and load and amp):
        return "full load air not compared with ip_eff_vol_slop_max: needs load, ambient pressure, --bin and an --xdf that has this "\
            "table (the RomRaider file has not)"
    use, bands = {}, {}
    for i in rows:
        n = rpm[i]
        flow = slope.at(n, 0) * amp[i] - (offset.at(n, 0) if offset else 0.0) if finite(amp[i]) and 500 < amp[i] < 1150 else 0.0
        if flow > 0:
            use[i] = load[i] * n / md.STROKE / flow
            bands.setdefault(int(n // 1000), []).append(use[i])
    if len(use) < 20:
        return "full load air not compared with ip_eff_vol_slop_max: under 20 rows with an open throttle, sound sensors and an air mass " \
               "below the end of the curve"
    ratio = median(use.values())
    parts = ", ".join(f"{k * 1000}+ rpm {median(v):.2f}" for k, v in sorted(bands.items()) if len(v) >= 5)
    one = min(use, key=lambda i: abs(use[i] - ratio))
    text = (f"measured load at full throttle is {ratio:.2f} times ip_eff_vol_slop_max x ambient pressure ({parts}; {len(use)} rows at about "
            f"{median(amp[i] for i in use):.0f} hPa), for example {load[one]:.0f} mg/stk measured and {load[one] / use[one]:.0f} expected at "
            f"{rpm[one]:.0f} rpm")
    if abs(ratio - 1) > AIR_OFF:
        trend = trim_trend(log, ecu, cut) if ratio < 1 else ""
        text += ("; an observation, not a finding: both sides can be wrong. The meter may read low, or the engine takes in less (restriction, "
                 "throttle, cams)" if ratio < 1 else "; an observation, not a finding: both sides can be wrong. The meter may read high, or there "
                 "is boost") + (", or the table is not that of this engine. Air temperature is not corrected (about 3 % per 10 C), and the "
                 "line itself is good to about 10 % [assumed]. ") + (f"In this log {trend} [assumed]" if trend else
                 "Trims at the same air mass tell more: fuel added there means the meter reads low")
    return min(use), max(use), ratio, text


def full_load_time(log: Log, ecu: Optional[Ecu], rows: Sequence[int]) -> Optional[Tuple[int, int, float, str]]:
    """(first row, last row, ratio furthest from 1, text): logged injection time at full throttle against load / lambda x the tables of the image,
    both without dead time. None when an item or channel is missing, and on MS45.1, whose controller works at full load too."""
    if not ecu or ecu.variant != "MS45.0" or not rows:
        return None
    rpm, load, ti, vb, clt, trim = (log.col(k) for k in ("rpm", "load", "ti", "vb", "clt", "stft1"))
    lam, cor, dead = ecu.table("ip_lamb_fl__n"), ecu.table("ip_mff_cor_1"), ecu.over_volts("ip_ti_add_dly")
    stoich, constant = ecu.raw("c_mff_fac"), ecu.constant("c_fac_mff_ti_stnd_1")
    if None in (ti, vb, clt, trim, lam, cor, dead, stoich, constant):
        return None
    fixed = stoich / 524288 * constant  # 0.000002 in the definition is 1/524288
    for name in ("c_ti_as", "c_ti_as_cyl[0]", "c_ti_as_cyl"):  # cylinder 1: a constant in the XDF, first cell of a table in RomRaider
        fixed *= ecu.constant(name) or 1.0
    use = {}
    for i in rows:
        if finite(ti[i]) and finite(vb[i]) and clt[i] >= 70 and finite(trim[i]) and load[i] <= cor.load[-1]:
            use[i] = load[i] / lam.at(rpm[i], 0) * cor.at(rpm[i], load[i]) * fixed * (1 + trim[i] / 100)
    if len(use) < 20 or min(use.values()) <= 0:
        return None
    share, bands = {i: (ti[i] - dead(vb[i])) / v for i, v in use.items()}, {}
    for i, v in share.items():
        bands.setdefault(int(rpm[i] // 500), []).append(v)
    levels = {k: median(v) for k, v in sorted(bands.items()) if len(v) >= 5}
    if not levels:
        return None
    low, high = min(levels.values()), max(levels.values())
    worst = max(levels.values(), key=lambda v: abs(v - 1))
    one = min(share, key=lambda i: abs(share[i] - worst))
    span = " to ".join(dict.fromkeys((f"{low:.2f}", f"{high:.2f}")))
    text = (f"injection time at full throttle is {span} times what the file gives for the logged load, dead time and "
            f"short-term trim taken out (" + ", ".join(f"{500 * k}+ rpm {v:.2f}" for k, v in levels.items()) +
            f"; {len(use)} rows), for example {ti[one]:.2f} ms logged and {use[one] + dead(vb[one]):.2f} calculated at {rpm[one]:.0f} rpm; an "
            "observation [assumed]. ")
    if abs(worst - 1) > TIME_OFF:
        text += (f"One factor from {min(rpm[i] for i in use):.0f} to {max(rpm[i] for i in use):.0f} rpm: the size of a learned trim, or of another file in the car. " if high - low <= TIME_SPREAD else
                 "The factor changes with rpm, so one learned trim alone does not explain it. ")
    return min(use), max(use), worst, text + (
        "Limits: the injector constant may be shown up to 4 % too high, the factor for fuel pressure is taken as 1, a richer request such as "
        "ip_lamb_cop is not in it, and the logged time is taken to hold the dead time")


def past_end(log: Log, a: int, b: int, cut: Sequence[bool], wb: Dict[int, List[float]], target: Optional[Sequence[float]],
             late: Sequence[int]) -> str:
    """What lambda and trims do in rows a to b, at the end of id_maf_tab, against the second before. "" with too few rows."""
    t, said, lean, adds = log.time, [], False, False
    start = bisect.bisect_left(t, t[a] - 1.0)
    before = [i for i in range(start, a) if not any(cut[start:a])]
    last = max(3, (b + 1 - a) // 4)
    if len(before) < 5 or b + 1 - a < 2 * last:
        return ""
    for bank, lam in sorted(wb.items()):
        read = [lam[late[i]] for i in range(a, b + 1) if late[i] <= b and finite(lam[late[i]])][-last:]
        old = [lam[i] for i in before if finite(lam[i])]
        if len(read) == last and len(old) >= 5:
            said.append(f"lambda bank {bank} {median(old):.2f} before, {median(read):.2f} at the end of it" + (
                f" (target {target[b]:.2f})" if target and finite(target[b]) else ""))
            lean = lean or median(read) - median(old) >= END_LEAN
    for bank in (1, 2):
        col = log.col(f"stft{bank}")
        if col and all(finite(col[i]) for i in before + list(range(a, b + 1))):
            old, new = median(col[i] for i in before), median(col[b + 1 - last:b + 1])
            said.append(f"short-term trim bank {bank} {old:+.1f} to {new:+.1f}%")
            adds = adds or new - old >= END_TRIM
    if not said:
        return ""
    return "; " + ", ".join(said) + (": it goes lean there" + (" although the controller adds fuel" if adds else "") if lean else
                                     ": the controller adds fuel there" if adds else "")


def louder_cylinder(log: Log, run: Sequence[bool], cut: Sequence[bool], full: Sequence[bool]) -> List[str]:
    """Cylinders whose knock voltage is above the mean of the others by one factor in every condition, fuel cut included."""
    cols = knock_columns(log)
    pedal, rpm, out = log.col("pedal"), log.col("rpm"), []
    if len(cols) < 4 or pedal is None:
        return out
    shares: Dict[Tuple[int, str], List[float]] = {}
    for i, r in enumerate(run):
        kind = "" if not r else "fuel cut" if cut[i] else "full load" if full[i] else "idle" if pedal[i] < 1 and rpm[i] < 1100 else \
            "cruise" if pedal[i] >= 1 and rpm[i] >= CAM_RPM else ""
        if kind and all(finite(col[i]) for col in cols.values()):
            whole = sum(col[i] for col in cols.values())
            for c, col in cols.items():
                if whole - col[i] > 0:
                    shares.setdefault((c, kind), []).append(col[i] * (len(cols) - 1) / (whole - col[i]))
    for c in cols:
        by = {k: median(shares[c, k]) for k in ("idle", "cruise", "full load", "fuel cut") if len(shares.get((c, k), ())) >= 30}
        if "fuel cut" in by and len(by) >= 3 and min(by.values()) >= LOUD and max(by.values()) <= LOUD_SPREAD * min(by.values()):
            out.append(f"cylinder {c} has a higher knock voltage all the time, against the mean of the others: " +
                       ", ".join(f"{k} x {v:.2f}" for k, v in by.items()) + ". The same factor in fuel cut, where there is no combustion: not knock, "
                       "but the sensor, its place or a mechanical noise [assumed]")
    return out


def throttle_by_rpm(log: Log, ecu: Optional[Ecu], shut: Sequence[bool]) -> List[Tuple[int, int, str]]:
    """(first row, last row, text) of the pulls in which a throttle that stays short of open has the same angle at the same rpm
    as in a pull in another gear."""
    tps, rpm, found, out = log.col("tps"), log.col("rpm"), [], []
    for a, b in pulls(log, ecu):
        cells: Dict[int, List[float]] = {}
        for i in range(a, b + 1):
            if shut[i]:
                cells.setdefault(int(rpm[i] // 250), []).append(tps[i])
        gears = pull_facts(log, a, b).get("gears", [])
        if len(gears) == 1 and len(cells) >= 4:
            found.append((a, b, gears[0], {k: median(v) for k, v in cells.items()}))
    for (a1, b1, g1, one), (a2, b2, g2, two) in itertools.combinations(found, 2):
        both = sorted(set(one) & set(two))
        gaps = [abs(one[k] - two[k]) for k in both]
        if g1 != g2 and len(both) >= 4 and percentile(gaps, 90) <= 2.0 * tps_scale(tps):
            text = (f"the same angle at the same rpm in gears {g1} and {g2} (within {max(gaps):.1f} deg, {250 * both[0]} to {250 * both[-1] + 250} "
                    "rpm): follows rpm, not gear: points at the air model against ip_maf_sp, or at a torque limit over rpm, not at an "
                    "intervention [assumed]")
            out += [(a1, b1, text), (a2, b2, text)]
    return out


def raised_model(ecu: Optional[Ecu]) -> str:
    """A full load slope far over the stock images next to load setpoints within them, or ""."""
    slope, asked = (max(ecu.values(k) or [0.0]) if ecu else 0.0 for k in ("ip_eff_vol_slop_max", "ip_maf_sp"))
    if not (slope > SLOPE_FAR * SLOPE_STOCK and 0 < asked <= 1.01 * LOAD_STOCK):
        return ""
    return (f"; in the image ip_eff_vol_slop_max goes up to {slope:.2f} (stock images: at most {SLOPE_STOCK:.2f}) but ip_maf_sp only to "
            f"{asked:.0f} mg/stk, within the stock range: the model was raised, the load setpoints were not")


def pulls(log: Log, ecu: Optional[Ecu]) -> List[Tuple[int, int]]:
    """Stretches at full load of PULL_S or more that gain PULL_RPM, without a break in the log."""
    t, rpm, out, cuts = log.time, log.col("rpm"), [], breaks(log)
    for a, b in unbroken(log, full_load(log, ecu)[0]):
        if out and t[a] - t[out[-1][1]] <= 0.3 and cuts.isdisjoint(range(out[-1][1] + 1, a + 1)):
            a = out.pop()[0]
        out.append((a, b))
    return [(a, b) for a, b in out if t[b] - t[a] >= PULL_S and peak(rpm, a, b) - rpm[a] >= PULL_RPM]


def pull_facts(log: Log, a: int, b: int) -> dict:
    """What describes a pull; gear and speed only when logged."""
    rpm, gear, vs = log.col("rpm"), log.col("gear"), log.col("vs")
    seen = Counter(int(v) for v in gear[a:b + 1] if finite(v)) if gear else {}
    return {"from_s": log.time[a], "to_s": log.time[b], "rpm_from": rpm[a], "rpm_to": peak(rpm, a, b),
            **({"gears": sorted(g for g, k in seen.items() if k >= 0.05 * (b + 1 - a))} if seen else {}),
            **({"speed_from": peak(vs, a, b, min), "speed_to": peak(vs, a, b)} if vs and any(map(finite, vs[a:b + 1])) else {})}


def pull_text(facts: dict) -> str:
    gears = " to ".join(map(str, facts.get("gears", ())))
    return (f"gear {gears}, " if gears else "") + f"{facts['rpm_from']:.0f} to {facts['rpm_to']:.0f} rpm" + (
        f", {facts['speed_from']:.0f} to {facts['speed_to']:.0f} km/h" if "speed_to" in facts else "")


READ_S = 0.5  # s a lambda reading may come after the sensor delay; a log with longer row steps is slow [assumed]


def lambda_rows(t: Sequence[float], delay: float) -> Tuple[List[int], float, List[str]]:
    """(the row where each row's lambda is read, s it may come after the delay, notes): the first row after the delay, in a slow log
    the one nearest to it, as the next row is too late there. The number of rows where the log ends before the reading."""
    step, n = median_step(t), len(t)
    late = [bisect.bisect_left(t, x + delay) for x in t]
    if step <= READ_S:
        return late, READ_S, []
    late = [max(nearest(t, x + delay), i) if x + delay <= t[-1] + step / 2 else n for i, x in enumerate(t)]
    return late, step, [f"slow log, {step:.2g} s per row: lambda is read in the row nearest to the {delay:g} s sensor delay [assumed]"]


def find_events(log: Log, args, ecu: Optional[Ecu]) -> Tuple[List[dict], List[str]]:
    whole = filled(log)
    notes, log = blank_notes(log, whole), whole
    ev, t, n = Events(log), log.time, log.n
    run, rpm = running(log, args.min_rpm), log.col("rpm")
    load, pedal, ti, vb, iga = (log.col(k) for k in ("load", "pedal", "ti", "vb", "iga"))
    cut, note = fuel_cut(log, args.min_rpm)
    notes += ([note] if note else []) + blind_notes(log)
    fired = [r and not c for r, c in zip(run, cut)]
    faults = health(log, ecu, args.min_rpm)
    good = fuel_rows(log, faults)

    def at(i: int) -> str:
        return f"{rpm[i]:.0f} rpm" + (f", load {load[i]:.0f}" if load and finite(load[i]) else "")

    ev.where("overrun", cut, lambda a, b: f"fuel cut from {rpm[a]:.0f} to {rpm[b]:.0f} rpm", 0.3)

    # lambda
    wb, more, dead = measured_lambda(log, args, ecu, cut)
    faults, notes, target = faults + dead, notes + more, None
    late, slack, slow = lambda_rows(t, args.delay)
    if wb:
        target, source = target_lambda(log, args, ecu)
        notes.append(("lambda target from " if target else "lambda not checked: ") + source)
        notes += slow if target else []
        clear = [not c for c in after(log, cut, AFTER_CUT)]
        for bank, lam in sorted(wb.items() if target else ()):
            bad = [fired[i] and good[i] and j < n and clear[j] and t[j] - t[i] <= args.delay + slack and finite(target[i]) and finite(lam[j])
                   and abs(lam[j] / target[i] - 1) * 100 > args.lambda_tol for i, j in enumerate(late)]
            ev.where("lambda", bad, lambda a, b, lam=lam, bank=bank: f"bank {bank} "
                     + ("lean" if median(lam[late[a]:late[b] + 1]) > target[a] else "rich")
                     + f", lambda {peak(lam, late[a], late[b], min):.3f}..{peak(lam, late[a], late[b]):.3f} against {target[a]:.3f} at "
                     f"{at(a)}" + (f", pedal {pedal[a]:.0f}%" if pedal else ""), args.lambda_time, True)
    elif not more:
        notes.append("lambda not checked: no wideband column (--map wb1=\"column\")")

    # trims
    limits = trim_limits(ecu)
    for bank in (1, 2):
        col, sound = log.col(f"stft{bank}"), fuel_rows(log, faults, str(bank))
        if col is None:
            notes.append(f"trim of bank {bank} not checked: not in the log")
            continue
        ev.where("trim", [f and g and finite(v) and (abs(v) > args.trim_tol) for f, g, v in zip(fired, sound, col)],
                 lambda a, b, col=col, bank=bank: f"bank {bank} short-term trim {peak(col, a, b, lambda x: max(x, key=abs)):+.1f}% at {at(a)}"
                 + (", at the limit of the controller: the error is larger" if at_limit(peak(col, a, b), limits) or
                    at_limit(peak(col, a, b, min), limits) else ""), 1.0, True)

    # knock voltage
    marks, usual = knock_marks(log, args, fired)

    def knock_text(a: int, b: int, c: int, col: Sequence[float]) -> str:
        k = max(range(a, b + 1), key=lambda i: col[i])  # marked rows hold numbers
        return (f"cylinder {c} knock voltage {col[k]:.2f} V, usual there {usual(c, k):.2f} V, x {col[k] / usual(c, k):.1f}, the others do not "
                f"follow, at {at(k)}")
    if not marks:
        notes.append("knock voltage not checked: needs the channels of two cylinders or more")
    for c, mark in marks.items():
        col = log.col(f"knkv{c}")
        ev.where("knock", mark, lambda a, b, c=c, col=col: knock_text(a, b, c, col), problem=True)
    notes += louder_cylinder(log, run, cut, full_load(log, ecu)[0])
    knock_low, knock_high = ((ecu.constant(k) if ecu else None) or v for k, v in (("c_nl_min_diag", 0.098), ("c_nl_max_diag", 4.802)))
    for c in range(1, 7):
        col = log.col(f"knkv{c}")
        if col and load:
            ev.where("sensor", [f and rpm[i] >= 2720 and load[i] >= 180 and finite(col[i]) and not knock_low <= col[i] <= knock_high
                                for i, f in enumerate(fired)],
                     lambda a, b, c=c, col=col: f"cylinder {c} knock voltage {col[a]:.2f} V: outside what the DME accepts from a working sensor",
                     0.5, True)

    # timing
    ron98, ron91 = (ecu.table(f"ip_iga_bas_ron_{k}__n__maf") if ecu else None for k in (98, 91))
    if iga and load and ron98 and ron91:
        a98, a91 = ([m.at(r, v) if f and finite(v) and p >= 50 and r >= 1500 else NAN for r, v, f, p in
                     zip(rpm, load, fired, pedal or [100.0] * n)] for m in (ron98, ron91))
        ev.where("timing", [finite(m) and finite(v) and v < m - args.timing_tol for v, m in zip(iga, a91)],
                 lambda a, b: f"cylinder 1 at {iga[a]:.1f} deg, under the RON91 map ({a91[a]:.1f}) at {at(a)}: knock retard on top of octane "
                 "adaptation, temperature correction or a torque intervention", 0.3, True)
        ev.where("timing", [finite(m) and finite(v) and v < m - args.timing_tol and v >= k - args.timing_tol for v, m, k in zip(iga, a98, a91)],
                 lambda a, b: f"cylinder 1 at {iga[a]:.1f} deg, under the RON98 map ({a98[a]:.1f}) at {at(a)}, RON91 map {a91[a]:.1f}: octane "
                 "adaptation, knock retard or a correction", 0.3)
        ev.where("timing", [finite(m) and finite(v) and v > m + args.timing_tol for v, m in zip(iga, a98)],
                 lambda a, b: f"cylinder 1 at {iga[a]:.1f} deg, above the RON98 map ({a98[a]:.1f}) at {at(a)}: is this the image that was "
                 "running?", 1.0, True)
    else:
        notes.append("timing against the RON98 and RON91 maps not checked: needs --xdf, --bin, ignition and load")

    # load axes
    ends: Dict[float, List[str]] = {}
    for name in ([args.table] if args.table else MAPS) if ecu else ():
        m = ecu.table(name, need=bool(args.table))
        if m and m.load:
            ends.setdefault(round(m.load[-1], 1), []).append(name)
    if args.load_max:
        ends = {args.load_max: ["--load-max"]}
    if not ends:
        notes.append("load past the map axes not checked: give --xdf and --bin, or --load-max")
    for last, names in sorted(ends.items()) if load else ():
        ev.where("load-axis", [r and finite(v) and v > last for v, r in zip(load, run)], lambda a, b, last=last, names=names:
                 f"load up to {peak(load, a, b):.0f}, past the last column {last:.0f} of {', '.join(names)}: the end column is used",
                 problem=True)

    top, end = air_end(log, ecu)
    ev.where("load-axis", [a and b for a, b in zip(run, top)], lambda a, b: f"air mass {peak(log.col('maf'), a, b):.0f} kg/h, the end of "
             f"id_maf_tab ({end:.0f}): real flow and load are higher" + past_end(log, a, b, cut, wb, target, late), 0.0, True)

    rows = open_rows(log, args, ecu, good, top) if load and pedal else []
    for kind, allowed, found in (("air", AIR_OFF, full_load_air(log, ecu, rows, cut)), ("fuel-time", TIME_OFF, full_load_time(log, ecu, rows))):
        if isinstance(found, str):
            notes.append(found)
        elif found:
            first, last, ratio, text = found
            if abs(ratio - 1) > allowed:
                ev.add(kind, first, last, text)
            else:
                notes.append(text)

    # injector duty
    if ti:
        duty = [v * r / 1200 if f and finite(v) else NAN for v, r, f in zip(ti, rpm, fired)]

        def duty_text(a: int, b: int) -> str:
            k = max(range(a, b + 1), key=lambda i: duty[i])  # rows over the limit hold numbers
            return f"injector duty up to {duty[k]:.0f}% at {at(k)}, {ti[k]:.1f} ms" + (": injectors stay open" if duty[k] >= 100 else "")
        ev.where("duty", [finite(v) and v >= args.duty for v in duty], duty_text, 0.1, True)
    else:
        notes.append("injector duty not checked: no injection time")

    # VANOS: the cam against the span of all setpoint maps for warm and cold, part and full load
    cam_maps = {}  # {cam: (channel, its two full load maps)}
    for key, side, rest_name in (("cam_in", "in", "c_cam_ini_in"), ("cam_ex", "ex", "c_cam_ini_ex")):
        cam, name = log.col(key), {"in": "intake", "ex": "exhaust"}[side]
        found = [ecu.table(f"ip_cam_sp_{k}_{side}_{kind}") for k in (1, 2) for kind in ("fl__n", "pl__n__maf_ivvt")] if ecu else [None]
        if cam is None or load is None or None in found:
            notes.append(f"{name} VANOS not checked: needs --xdf, --bin, the cam and load channels")
            continue
        off, spans, cam_maps[name] = [], {}, (cam, [found[0], found[2]])
        for i in range(n):
            ok = fired[i] and rpm[i] >= CAM_RPM and finite(cam[i]) and finite(load[i])
            if ok:
                asked = [m.at(rpm[i], load[i]) for m in found]
                spans[i] = min(asked), max(asked)
            off.append(ok and not spans[i][0] - args.cam_tol <= cam[i] <= spans[i][1] + args.cam_tol)
        rest = ecu.constant(rest_name)

        def cam_text(a: int, b: int, cam=cam, spans=spans, name=name, rest=rest) -> str:
            text = f"{name} cam at {cam[b]:.1f} deg, the maps ask for {spans[b][0]:.1f} to {spans[b][1]:.1f} at {at(b)}"
            if peak(cam, a, b) == peak(cam, a, b, min):
                text += "; it does not move"
            if rest is not None and abs(median(cam[a:b + 1]) - rest) < 1:
                text += f"; that is its rest position ({rest_name} {rest:.1f})"
            floor = ecu.constant("c_vb_min_ivvt") or 10.5
            return text + (f"; battery under {floor:.1f} V" if vb and peak(vb, a, b, min) < floor else "")
        ev.where("vanos", off, cam_text, CAM_S, True)

    for a, b in pulls(log, ecu):
        cams, use = [], [i for i in range(a, b + 1) if t[i] - t[a] >= FULL_SETTLE and fired[i] and rpm[i] >= CAM_RPM]
        for name, (cam, maps) in cam_maps.items():
            most = [max(abs(cam[i] - m.at(rpm[i], 0)) for i in use if finite(cam[i])) for m in maps] if any(finite(cam[i]) for i in use) else []
            if most:
                cams.append(f"{name} cam within {math.ceil(min(most))} deg of {maps[most.index(min(most))].name}")
        ev.add("pull", a, b, "full load, " + pull_text(pull_facts(log, a, b)) + (f"; {', '.join(cams)}" if cams else ""))

    # limiter and throttle
    limit, source = rev_limit(log, args, ecu)
    if limit is None:
        notes.append("rev limiter not checked: give --xdf and --bin, or --limit-rpm")
        near = [False] * n
    else:
        near = [finite(v) and v >= limit(i) - LIMIT_MARGIN for i, v in enumerate(rpm)]
        ev.where("limiter", near, lambda a, b: f"{peak(rpm, a, b):.0f} rpm, at the limit {limit(a):.0f} ({source}); the channel has steps of 32 rpm")
    tps, vs = log.col("tps"), log.col("vs")
    if tps and pedal and max((v for v in tps if finite(v)), default=0) > 0:
        scale = tps_scale(tps)
        fast = (ecu.constant("c_vs_max") if ecu else None) or math.inf
        shut = [r and p >= 95 and v < args.throttle * scale and x >= 2000 for r, p, v, x in zip(run, pedal, tps, rpm)]

        shut = [s and h for s, h in zip(shut, held(log, [p >= 95 for p in pedal], 0.3))]
        steady = throttle_by_rpm(log, ecu, [s and not k for s, k in zip(shut, near)])
        raised = raised_model(ecu)

        def cause(a: int, b: int) -> str:
            """A limiter is the cause only when the throttle starts to close at its speed."""
            if limit and finite(rpm[a]) and rpm[a] >= limit(a) - LIMIT_NEAR:
                return "rev limiter"
            if vs and finite(vs[a]) and vs[a] >= fast - 3:
                return "speed limiter"
            why = next((text for first, last, text in steady if first <= a and b <= last), "")
            return (why or "torque limit, gearbox or DSC intervention, or limp mode") + (
                "; not the rev limiter, which is reached only later" if any(near[a:b + 1]) else "") + (
                raised if t[b] - t[a] >= PULL_S else "")  # the image does not explain a short closure
        ev.where("throttle", shut, lambda a, b:
                 f"throttle {peak(tps, a, b, min):.0f} deg at pedal {pedal[a]:.0f}%, {at(a)}: " +
                 cause(a, b) + f"; full throttle reads {80 * scale:.0f} to "
                 f"{90 * scale:.0f}", 0.1, True)
    else:
        notes.append("throttle against pedal not checked: needs both channels")

    # battery
    if vb:
        ev.where("battery", [r and x >= 1000 and finite(v) and v < args.battery for r, x, v in zip(run, rpm, vb)],
                 lambda a, b: f"battery down to {peak(vb, a, b, min):.1f} V with the engine running: dead time and VANOS suffer", 1.0, True)

    for f in faults:
        ev.add("sensor", f.first, f.last, f.text, True)
    limit_s = max(args.gap, 3 * median_step(t))
    joins = set(log.joins)
    for i in range(1, n):
        joined = i in joins
        if joined or t[i] - t[i - 1] > limit_s:
            ev.add("gap", i - 1, i, "another recording starts here: the log is joined" if joined else
                   f"no rows for {t[i] - t[i - 1]:.2f} s", joined)
    if any(f.fuel for f in faults):
        notes.append("lambda and trims are not judged in the rows that a sensor fault covers")
    ev.list.sort(key=lambda e: e["t0"])
    return ev.list, notes


def cmd_events(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    events, notes = find_events(log, args, ecu)
    if args.where or args.t_from is not None or args.t_to is not None:
        keep = [t for t, m in zip(log.time, select(filled(log), args)) if m]  # held readings, as the events are found
        events = [e for e in events if (j := bisect.bisect_left(keep, e["t0"])) < len(keep) and keep[j] <= e["t1"]]
    if args.kind:
        events = [e for e in events if e["kind"] in args.kind]
    counts, shown, per = Counter(e["kind"] for e in events), [], Counter()
    for e in events:
        per[e["kind"]] += 1
        if args.all or per[e["kind"]] <= args.per_kind:
            shown.append(e)
    assumed = (f"thresholds [assumed]: lambda {args.lambda_tol:g}% off target for {args.lambda_time:g} s ({args.delay:g} s sensor delay), "
               f"trim {args.trim_tol:g}%, knock voltage {args.knock:g} times usual, timing {args.timing_tol:g} deg, duty {args.duty:g}%, cam "
               f"{args.cam_tol:g} deg, throttle under {args.throttle:g} deg, battery {args.battery:g} V, gap {args.gap:g} s or 3 steps")
    if args.json:
        emit({"counts": counts, "events": shown, "notes": log.notes + notes, "thresholds": assumed, "mapping": log.mapping()})
    else:
        print(assumed)
        print("counts: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no events"))
        for e in shown:
            when = f"{e['t0']:8.2f}" + (f"-{e['t1']:.2f}" if e["t1"] - e["t0"] > 0.001 else "")
            print(f"{when:18s} {e['kind']:10s} {'! ' if e['problem'] else '  '}{e['text']}")
        if len(shown) < len(events):
            print(f"... {len(events) - len(shown)} more (--all, --kind, --per-kind)")
        footer(log, ([str(ecu)] if ecu else []) + log.notes + notes)
    return 1 if any(e["problem"] for e in events) else 0


# ============================================================================ trims and histogram

class Grid:
    """The rpm and load breakpoints an analysis is grouped by: those of a map, or round bins."""

    def __init__(self, log: Log, args, ecu: Optional[Ecu], default: str):
        self.notes: List[str] = []
        self.map, self.rpm_is_row = "", False
        for key in ("rpm", "load"):
            if not log.has(key):
                raise LogError(f"no {key} column matched (--map {key}=\"column\")")
        if ecu:
            m = ecu.table(args.table or default, need=True)
            if not m.load:
                raise LogError(f"{m.name} has no load axis")
            self.map, self.rpm_is_row = args.table or default, m.rpm_is_row
            self.rpm_axis, self.load_axis, self.source = m.rpm, m.load, f"axes of {m.name}"
        elif args.table:
            raise LogError("--table needs --xdf and --bin")
        else:
            self.rpm_axis = parse_bins(args.rpm_bins) or auto_bins(log.col("rpm"), 500)
            self.load_axis = parse_bins(args.load_bins) or auto_bins(log.col("load"), 50)
            self.source = "--rpm-bins/--load-bins" if args.rpm_bins and args.load_bins else \
                "bins made from the log data, NOT the axes of a map (give --xdf and --bin)"
            if any(b <= a for axis in (self.rpm_axis, self.load_axis) for a, b in zip(axis, axis[1:])):
                raise LogError("bins must rise")

    def place(self, y: int, x: int) -> dict:
        """Load y and rpm x of a cell; with a map also its row and col as ms45_bin.py and its changes file count them."""
        at = {"row": x if self.rpm_is_row else y, "col": y if self.rpm_is_row else x} if self.map else {}
        return {**at, "load": self.load_axis[y], "rpm": self.rpm_axis[x]}

    def cells(self, rows: List[Tuple[float, float, float]]) -> List[List[List[float]]]:
        """Values of (rpm, load, value) rows collected in the nearest breakpoint cell, [load][rpm]."""
        out = [[[] for _ in self.rpm_axis] for _ in self.load_axis]
        for r, load, v in rows:
            out[nearest(self.load_axis, load)][nearest(self.rpm_axis, r)].append(v)
        for what, axis, k in (("rpm", self.rpm_axis, 0), ("load", self.load_axis, 1)):
            past = [row[k] for row in rows if row[k] > axis[-1]]
            if past:
                self.notes.append(f"{len(past)} rows have {what} above the last breakpoint {fmt(axis[-1])} (up to {fmt(max(past), 1)}); "
                                  "they are counted in the end cells")
        return out


def print_grid(grid: Grid, cells: List[List[str]]) -> None:
    rows = [[fmt(grid.load_axis[y], 1)] + cells[y] for y in range(len(grid.load_axis))]
    rows = [r for r in rows if any(c != "." for c in r[1:])] or rows[:1]
    used = [0] + [x + 1 for x in range(len(grid.rpm_axis)) if any(r[x + 1] != "." for r in rows)]
    head = ["load\\rpm"] + [fmt(v, 0) for v in grid.rpm_axis]
    print(table_text([[r[k] for k in used] for r in rows], [head[k] for k in used]))


def cell_records(grid: Grid, cells: List[List[List[float]]], min_samples: float, key: str, fn: Callable) -> List[dict]:
    """One record per cell with enough rows; fn of its values goes under key."""
    return [{**grid.place(y, x), "n": len(c), key: fn(c)}
            for y, line in enumerate(cells) for x, c in enumerate(line) if len(c) >= min_samples]


def average(vals: Sequence[float]) -> float:
    return sum(vals) / len(vals)

PEGGED = 0.05  # share of a cell's rows at the controller limit from which the cell shows no number [assumed]


def cmd_trims(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    grid = Grid(log, args, ecu, "ip_mff_cor_1")
    banks = "".join(b for b in ("12" if args.bank == "avg" else args.bank) if log.has(f"stft{b}"))
    cols = [log.col(f"stft{b}") for b in banks]
    if not cols:
        raise LogError(f"no short-term trim column matched for bank {args.bank} (--map stft1=\"column\")")
    read, log = cols, filled(log)  # what the rows are is seen with held readings, only rows with a reading count
    mask, cols = select(log, args), [log.col(f"stft{b}") for b in banks]
    title = "mean of both banks" if len(cols) == 2 else f"bank {banks} only" + (
        f", bank {3 - int(banks)} is not in the log" if args.bank == "avg" else "")
    rpm, load, clt = (log.col(k) for k in ("rpm", "load", "clt"))
    run, (cut, note) = running(log, args.min_rpm), fuel_cut(log, args.min_rpm)
    notes = ([note] if note else []) + blind_notes(log)
    faults = [f for f in health(log, ecu, args.min_rpm) if f.fuel == "12" or f.fuel and f.fuel in banks]
    good = fuel_rows(log, faults, banks)
    (low, high), (top, end) = trim_limits(ecu), air_end(log, ecu)
    if not log.has("pedal"):
        notes.append("WARNING: pedal not logged: transients and full load are not left out")
    rows, stuck_rows, gaps, why = [], [], [], Counter()
    used, faulty = [], []  # indices of the rows in the table, and of those left out for a sensor fault
    for i, reason in enumerate(trim_reasons(log, ecu, banks, good, run, cut, args.min_clt, args.settle, args.max_pedal_rate, args.anyway)):
        if not mask[i]:
            continue
        if reason in ("", "trim at the controller limit") and not any(finite(c[i]) for c in read):
            reason = "trim or load missing"
        if reason in ("", "trim at the controller limit"):
            used.append(i)
        elif reason == "sensor fault":
            faulty.append(i)
        if not reason:
            rows.append((rpm[i], load[i], sum(c[i] for c in cols) / len(cols)))
            gaps.append(cols[0][i] - cols[-1][i])
            continue
        why[reason] += 1
        if reason == "trim at the controller limit":
            stuck_rows.append((rpm[i], load[i], NAN))

    def said(among: Sequence[int]) -> str:
        """The faults that cover any of these rows."""
        return fault_text(log, [f for f in faults if any(f.first <= i <= f.last for i in among)])

    if not used:
        hint = " (--bank 1 or --bank 2 looks at one bank)" if len(cols) == 2 and any("rests at 0" in k for k in why) else ""
        raise LogError("no usable rows: " + ", ".join(f"{k} {v}" for k, v in why.items()) + hint
                       + (f". {said(range(log.n))} (--anyway shows the numbers)" if faults else ""))
    cells = grid.cells(rows)
    pegged = Counter((nearest(grid.load_axis, m), nearest(grid.rpm_axis, r)) for r, m, _ in stuck_rows)
    data, marked, text = [], set(), [["."] * len(grid.rpm_axis) for _ in grid.load_axis]
    for y, line in enumerate(cells):
        for x, c in enumerate(line):
            stuck_here, n = pegged[y, x], len(c) + pegged[y, x]
            if n < args.min_samples:
                continue
            spoiled = stuck_here >= PEGGED * n or len(c) < args.min_samples
            text[y][x] = f"limit!/{n}" if spoiled else f"{average(c):+.1f}/{len(c)}"
            if spoiled:
                marked.add((y, x))
            data.append({**grid.place(y, x), "n": len(c), "at_limit_rows": stuck_here,
                         "trim": None if spoiled else average(c), "at_limit": spoiled})
    clean = [v for y, line in enumerate(cells) for x, c in enumerate(line) if (y, x) not in marked for v in c]
    verdict = [f"NOT A CORRECTION: {said(used)}"] if not all(good[i] for i in used) else []
    if any(top[i] for i in used):
        verdict.append(f"NOT A CORRECTION: rows with air mass at the end of id_maf_tab ({end:.0f} kg/h) are in it")
    if not clt:
        verdict.append("NOT A CORRECTION: coolant temperature is not in the log, so a cold engine cannot be left out")
    if stuck_rows:
        verdict.append(f"NOT A CORRECTION: {len(stuck_rows)} rows have a trim at the controller limit ({low:.0f} to {high:.0f}%). They are left "
                       f"out, and {len(marked)} of {len(data)} cells show limit! instead of a number: the true error there is larger and unknown. "
                       "Find the cause first")
    if faulty:
        notes.append(f"WARNING: rows left out, {said(faulty)}")
    if any(k.startswith("air mass") for k in why):
        notes.append(f"WARNING: rows left out, air mass at the end of id_maf_tab ({end:.0f} kg/h): real flow is higher, load and trims there are "
                     "wrong")
    if abs(median(gaps)) > 5:
        notes.append(f"WARNING: the banks differ by {median(gaps):+.1f}% (median): the average hides that; look at --bank 1 and --bank 2")
    notes.append("short-term trim only: the learned trims are not in the log, so a cell near 0 does not prove the base map")
    notes = log.notes + grid.notes + notes
    if args.json:
        emit({"image": ecu.img.calibration_id if ecu else "", "banks": title, "axes": grid.source, "map": grid.map, "rpm_axis": grid.rpm_axis,
              "load_axis": grid.load_axis, "rows_used": len(clean), "rejected": why, "cells": data, "verdict": verdict, "notes": notes,
              "mapping": log.mapping()})
        return 0
    if ecu:
        print(ecu)
    print(f"short-term trim (%; + = the ECU adds fuel [assumed]), {title}; {len(clean)} rows, "
          + (f"mean {average(clean):+.1f}%" if clean else "no mean"))
    print(f"axes: {grid.source}; rows counted in the nearest breakpoint; cell = mean/rows")
    print_grid(grid, text)
    for line in verdict:
        print("! " + line)
    print("rejected: " + (", ".join(f"{k} {v}" for k, v in sorted(why.items())) or "none"))
    footer(log, notes)
    return 0


def cmd_histogram(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    grid = Grid(log, args, ecu, MAPS[0])
    col, mask, run = column(log, args.channel), select(log, args), running(log, args.min_rpm)
    faults = [f for f in health(log, ecu, args.min_rpm) if f.fuel == "12"]
    good, (top, end) = fuel_rows(log, faults), air_end(log, ecu)
    rows, left = [], Counter()
    for i, (r, m, v) in enumerate(zip(log.col("rpm"), log.col("load"), col)):
        if mask[i] and run[i] and finite(m) and finite(v):
            why = "sensor fault" if not good[i] else "air mass at the end of id_maf_tab" if top[i] else ""
            left[why] += 1
            if not why or args.anyway:
                rows.append((r, m, v))
    said = fault_text(log, faults)
    del left[""]
    if not rows:
        raise LogError("no rows with the engine running and all three channels" + (f". {said} (--anyway uses them)" if said else ""))
    fn = {"mean": average, "min": min, "max": max, "count": len, "absmax": lambda c: max(c, key=abs)}[args.stat]
    cells = grid.cells(rows)
    notes = ([str(ecu)] if ecu else []) + log.notes + grid.notes + blind_notes(log)
    if left:
        notes.append(f"WARNING: rows {'used although they are doubtful' if args.anyway else 'left out'}: " +
                     ", ".join(f"{k} {v}" for k, v in left.items()) + (f"; {said}" if said else ""))
    if args.channel.lower() in ("afr1", "afr2") or norm(args.channel).startswith("afr"):
        notes.append("AFR-BANK1/2 are a measurement on MS45.1 only; on MS45.0 they are not")
    if args.json:
        emit({"channel": args.channel, "stat": args.stat, "axes": grid.source, "map": grid.map, "rpm_axis": grid.rpm_axis, "load_axis": grid.load_axis,
              "cells": cell_records(grid, cells, args.min_samples, "value", fn), "notes": notes, "mapping": log.mapping()})
        return 0
    print(f"{args.stat} of {args.channel}; axes: {grid.source}; nearest breakpoint; {len(rows)} rows")
    print_grid(grid, [[fmt(fn(c), 2) if len(c) >= args.min_samples else "." for c in line] for line in cells])
    footer(log, notes)
    return 0


# ============================================================================ command line

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ms45_log.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    any_number, from_zero, above_zero = option(-math.inf), option(0), option(0, above=True)

    def base(name, fn, helptext, rows=True):
        p = sub.add_parser(name, help=helptext, description=helptext)
        p.set_defaults(fn=fn)
        p.add_argument("log", help="CSV log")
        p.add_argument("--map", action="append", default=[], metavar='KEY="COLUMN"', help="use this column for a channel key (repeatable)")
        p.add_argument("--rate", type=above_zero, default=25.0, help="Hz when there is no time column (default 25) [assumed]")
        p.add_argument("--min-rpm", type=from_zero, default=400, help="rpm counted as running (default 400) [assumed]")
        if rows:
            p.add_argument("--where", help="filter, e.g. \"rpm > 5000 and pedal > 60\"; time is in seconds from the start")
            p.add_argument("--from", dest="t_from", type=any_number, help="start time s")
            p.add_argument("--to", dest="t_to", type=any_number, help="end time s")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        return p

    def definition(p, table_help=None):
        p.add_argument("--xdf", "--def", dest="xdf", metavar="FILE", help="definition of the software of --bin (TunerPro XDF, or a RomRaider XML that fits)")
        p.add_argument("--bin", help="the image that was running (1024K full or 116K partial)")
        if table_help:
            p.add_argument("--table", help=table_help)

    def variant(p):
        p.add_argument("--variant", choices=["ms45.0", "ms45.1"], type=str.lower, help="the DME, when there is no --bin")

    def grid(p):
        p.add_argument("--rpm-bins", help="without --xdf: rpm breakpoints a,b,c")
        p.add_argument("--load-bins", help="without --xdf: load breakpoints a,b,c")

    p = base("info", cmd_info, "duration, rate, gaps, channel mapping, sensor health", rows=False)
    definition(p)
    variant(p)
    p.add_argument("--gap", type=from_zero, default=0.5, help="s without rows (default 0.5, at least 3 steps) [assumed]")
    base("channels", cmd_channels, "every column with key, unit, range and flags")
    p = base("stats", cmd_stats, "statistics of channels where the filter holds")
    p.add_argument("--channels", "-c", help="comma-separated keys or column names")
    p = base("show", cmd_show, "channels as a downsampled table")
    p.add_argument("--channels", "-c", help="comma-separated keys or column names")
    p.add_argument("--max-rows", type=option(1, kind=int), default=60, help="most rows to print (default 60)")
    p.add_argument("--every", type=above_zero, help="at most one row per this many s")

    p = base("events", cmd_events, "what stands out in the log. Exit code 1: at least one event is a problem (marked !); 0: none; 2: bad input. "
             "All thresholds are [assumed]: no log from a car was available")
    definition(p, "check the load axis of this map only")
    variant(p)
    p.add_argument("--wb-unit", choices=["auto", "lambda", "afr"], default="auto", help="unit of the external wideband")
    p.add_argument("--wb-volts", metavar="A,B", help="wideband logged as volts: value = A + B x volts")
    p.add_argument("--wb-stoich", type=above_zero, default=14.7, help="AFR scale of the external wideband (default 14.7)")
    p.add_argument("--target-lambda", type=above_zero, help="constant target; under 0.97 it is compared at full load only, else outside it")
    p.add_argument("--delay", type=from_zero, default=0.2, help="s from injection to reading (default 0.2) [assumed]")
    p.add_argument("--kind", type=event_kinds, help="comma-separated: " + ", ".join(EVENT_KINDS))
    p.add_argument("--per-kind", type=option(0, kind=int), default=8, help="most events to print per kind (default 8)")
    p.add_argument("--all", action="store_true", help="print every event, whatever --per-kind says")
    p.add_argument("--gearbox", choices=["mt", "at", "amt"], default="mt",
                   help="which limiter curve applies: id_n_max_mt, id_n_max_at or, for SMG, id_n_max_amt (default mt)")
    p.add_argument("--limit-rpm", type=above_zero, help="rev limit, instead of the curve")
    p.add_argument("--load-max", type=above_zero, help="last load breakpoint, instead of the maps")
    p.add_argument("--lambda-tol", type=from_zero, default=5.0, help="%% off target (default 5) [assumed]")
    p.add_argument("--lambda-time", type=from_zero, default=0.3, help="s (default 0.3) [assumed]")
    p.add_argument("--trim-tol", type=from_zero, default=10.0, help="%% short-term trim (default 10) [assumed]")
    p.add_argument("--knock", type=option(1, above=True), default=1.8, help="times the usual voltage of the cylinder (default 1.8) [assumed]")
    p.add_argument("--timing-tol", type=from_zero, default=3.0, help="deg (default 3) [assumed]")
    p.add_argument("--duty", type=above_zero, default=85.0, help="%% injector duty (default 85) [assumed]")
    p.add_argument("--cam-tol", type=from_zero, default=8.0, help="deg outside the setpoint maps (default 8) [assumed]")
    p.add_argument("--throttle", type=above_zero, default=78.0, help="deg under which the throttle is not fully open at full pedal; the setpoint ends at 81, the stop is 90 (default 78) [assumed]")
    p.add_argument("--battery", type=above_zero, default=12.0, help="V with the engine running (default 12) [assumed]")
    p.add_argument("--gap", type=from_zero, default=0.5, help="s without rows (default 0.5) [assumed]")

    p = base("trims", cmd_trims, "short-term trim by rpm and load cell")
    definition(p, "take the axes from this map (default ip_mff_cor_1)")
    grid(p)
    p.add_argument("--bank", choices=["1", "2", "avg"], default="avg", help="one bank, or the mean of both (default avg)")
    p.add_argument("--min-clt", type=any_number, default=70, help="coolant C (default 70) [assumed]")
    p.add_argument("--settle", type=from_zero, default=0.5, help="s skipped after a transient (default 0.5) [assumed]")
    p.add_argument("--max-pedal-rate", type=above_zero, default=20, help="%%/s that counts as transient (default 20) [assumed]")
    p.add_argument("--min-samples", type=above_zero, default=10, help="rows per cell (default 10) [assumed]")
    p.add_argument("--anyway", action="store_true", help="use rows with a sensor fault or clipped air mass too; the result is marked as no correction")

    p = base("histogram", cmd_histogram, "any channel over rpm and load")
    p.add_argument("channel", help="channel key or column name")
    definition(p, f"take the axes from this map (default {MAPS[0]})")
    grid(p)
    p.add_argument("--stat", choices=["mean", "min", "max", "absmax", "count"], default="mean", help="value shown per cell (default mean)")
    p.add_argument("--min-samples", type=above_zero, default=1, help="rows per cell (default 1)")
    p.add_argument("--anyway", action="store_true", help="use rows with a sensor fault or clipped air mass too")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    """Exit codes: events with a problem 1, bad input 2, a closed pipe 0, Ctrl-C 130, anything unexpected 3 in one line."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # units such as a degree sign
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    log = None
    try:
        log = read_log(args.log, args.map, args.rate)
        code = args.fn(log, args)
        sys.stdout.flush()
        return code
    except md.ToolError as error:
        print(f"error: {error}", file=sys.stderr)
        for note in log.notes if log else []:  # a guess or a refused column is often the cause
            print(f"note: {note}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError):
            pass
        return 0
    except KeyboardInterrupt:
        return 130
    except OSError as error:
        print(f"error: {error.filename or ''}: {error.strerror or error}", file=sys.stderr)
        return 2
    except Exception as error:  # noqa: BLE001 - last resort: one line, not a traceback
        print(f"internal error: {type(error).__name__}: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
