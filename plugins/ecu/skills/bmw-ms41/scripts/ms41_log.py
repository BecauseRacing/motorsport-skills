#!/usr/bin/env python3
"""Read and analyse datalogs of Siemens MS41.0, MS41.1 and MS41.2.

Offline, Python 3.9+, standard library only; needs ms41_defs.py next to it. Never talks to an ECU, never writes a file.

Logs read (comma, semicolon or tab; the first column is the time)
  e36cli CSV        t,rpm,maf,inj_pw?,...          a "?" marks a channel its author did not verify
  BimmerStein CSV   Time,Datetime,Engine RPM,...   the unit stands in [brackets] when it is not the usual one
  other CSV         Name (unit) or Name [unit]     RomRaider and joined files. No RomRaider log of an MS41 was at hand

Subcommands
  summary   channels, rate, gaps, joined logs, dropped samples, dead and frozen channels, trims at a limit
  show      the corrected channels as a short table
  fuel      correction per cell of the base fuel map, or per meter voltage (--by maf), from the trims or from a wideband
  maps      logged injection time and spark against the maps of the image that was running (--def and --bin)
  duty      injector duty cycle by engine speed
  limiter   where the fuel is cut at open throttle, by gear or road speed, against the limits of the image
  spark     ignition angle by cell and the correction channel
  idle      speed, load, spark and trims at idle, against the target table with --def and --bin
  warmup    injection time per mg of air, spark and lambda control by coolant temperature

Columns are matched by name. A unit that is missing or unknown is never guessed: the column is left out and the output
says so. Set it by hand:  --map maf="Air flow"  --unit maf=g/s
Keys: rpm maf mafv load tps tpsv clt iat vs vb ti st1 st2 lt1 lt2 add1 add2 o1 o2 e989 e98d e9d9 vanos isa wb evap target

Corrected or refused before any analysis, each named in the output [measured on one car with a 1429373 DME]:
  spark      0xE989 "Ignition Advance" that stands at raw 128 is no angle; 0xE98D "Knock Retard" is then the angle.
             When both move the script does not choose: --spark e989 or --spark e98d
  load       is compared with air mass / speed. One that does not fit is replaced by air mass x 5555.6 / rpm. One that is off by
             the same factor at every load is kept: then the unit of the air mass is wrong, or the meter runs in 2048 kg/h mode
  long trim  near -43 % is the total fuel factor in the wrong scale. The total factor already holds the controller: the
             short trim is not added to it. Otherwise correction = short trim + long trim. --lt says which it is
  lambda     front sensors are of the 5 V type: high is lean. A sensor that stands still near 4.9 V is open or dead
             and looks lean; its bank counts as open loop
fuel leaves out rows with a cold engine, overrun, a transient, a frozen channel, open loop or a controller at its limit. It
gives no correction when only one bank is left or the banks disagree (--bank 1 or 2 shows one bank alone), when joined
recordings disagree, when the controller was at its limit in part of a cell, or when the image does not fit the log.
At steady throttle of 50 % and more (full_tps) a moving engine speed is no transient: a pull in one gear counts, with the number
of such rows. Below that the speed must be steady too.
A correction of +5 % means: multiply the cell by 1.05. fuel decides at each meter voltage whether an error is one of the meter curve
or of map cells, and with --def and --bin prints start values for the curve. Curve first, then a new log, then the map.

Every threshold is [assumed] and printed with the result: --set name=value changes it.
Exit codes: 0 ok; 1 a problem was found or a result was withheld; 2 bad input; 3 internal error (a bug here).
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import json
import math
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple

sys.dont_write_bytecode = True  # set before ms41_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms41_defs as md  # noqa: E402

MAX_LOG = 64 * 2 ** 20              # the lists of a log take about 40 times its size in memory
NAN = math.nan
ADD_RPM = 800                       # rpm at which the additive adaptation acts with its own size
TPS_DEG = 1.195                     # degrees per % of the throttle byte: 100 % = 119.5 deg
VOLTS_PER_CELL = 4 * 5 / 1023       # of the meter curve: 256 points over a 10 bit input
Col = List[float]                   # one number per row, NaN where the log has none
Mask = List[bool]

THRESHOLDS = {
    "min_rpm": (400, "rpm, slower counts as off or cranking"), "warm": (80, "C coolant, colder is left out"),
    "steady_rpm": (8, "% speed change within 0.5 s or to the next row"), "steady_maf": (12, "% air mass change, the same way"),
    "steady_tps": (2, "% throttle change, the same way"), "pull_step": (0.6, "s between rows, slower cannot follow a pull"), "settle": (1.0, "s left out after overrun and gaps"),
    "overrun": (1300, "rpm with closed throttle"), "gap": (2.0, "s without rows, at least 3 steps"),
    "min_rows": (5, "rows per cell"), "min_time": (3.0, "s of data per cell"),
    "min_pull": (0.4, "s per cell at full load"), "split": (2, "% inside a voltage or a cell that counts as a difference"),
    "leak": (4, "% additive part that is worth a cause"),
    "frozen_rows": (8, "equal rows while the engine changes"), "frozen_time": (4.0, "s of equal rows"),
    "still": (0.06, "V a lambda sensor must move by"), "bank_diff": (6, "% between the banks"),
    "join_diff": (3, "% between joined recordings"),
    "load_fit": (15, "% between logged load and air mass / speed"), "full_tps": (50, "% throttle byte, above it is full load"),
    "wb_cut": (1.25, "lambda a wideband must pass in a fuel cut"), "wb_closed": (0.06, "lambda off 1 in closed loop"),
    "wb_off": (0.015, "lambda off 1 that is named"),
    "curve_gap": (0.3, "V between two decided voltages that may be joined"),
    "rival": (50, "% of the error's variation that rpm or load must explain to count beside the voltage"),
    "support": (0.15, "V within which a curve error seen at only two speeds must show again"),
    "cut": (50, "% less injection time per load than just before counts as a cut"), "limit_fit": (100, "rpm around a limit that still fit it"),
    "map_diff": (8, "% injection time off the map"), "spark_diff": (3, "deg off the map"), "duty": (85, "% duty cycle"), "wide": (75, "deg of throttle from which a plateau counts as full throttle"),
    "idle_rpm": (100, "rpm off the target")}


class LogError(md.ToolError):
    """Bad input: one line, exit code 2."""


# ============================================================================ names and units

class Channel(NamedTuple):
    unit: str                       # the unit the analyses use, and the usual one of both MS41 tools
    names: Tuple[str, ...]          # e36cli, BimmerStein, others; lower case, "_" as a space
    text: str


CHANNELS: Dict[str, Channel] = {
    "rpm": Channel("rpm", ("rpm", "engine rpm", "engine speed"), "engine speed"),
    "maf": Channel("kg/h", ("maf", "mass air flow", "mass airflow"), "air mass"),
    "mafv": Channel("V", ("maf volts", "maf sensor voltage", "maf voltage"), "meter voltage"),
    "load": Channel("mg/stk", ("load", "engine load"), "load"),
    "tps": Channel("%", ("tps", "throttle position"), "throttle"),
    "tpsv": Channel("V", ("tps volts", "throttle voltage"), "throttle voltage"),
    "clt": Channel("C", ("coolant temp", "coolant temperature"), "coolant"),
    "iat": Channel("C", ("iat", "intake air temp", "intake air temperature"), "intake air"),
    "vs": Channel("km/h", ("vss", "vehicle speed"), "road speed"),
    "vb": Channel("V", ("battery", "battery voltage"), "battery"),
    "ti": Channel("ms", ("inj pw", "injector pw", "injection time", "injector pulse width"), "injection time"),
    "st1": Channel("%", ("stft b1", "fuel trim st", "fuel trim st b1"), "short trim 1"),
    "st2": Channel("%", ("stft b2", "fuel trim st b2"), "short trim 2"),
    "lt1": Channel("%", ("lambda integrator b1", "ltft b1", "fuel trim lt", "fuel trim lt b1"), "long trim 1"),
    "lt2": Channel("%", ("lambda integrator b2", "ltft b2", "fuel trim lt b2"), "long trim 2"),
    "add1": Channel("ms", ("add b1", "fuel trim additive", "fuel trim additive b1"), "additive trim 1"),
    "add2": Channel("ms", ("add b2", "fuel trim additive b2"), "additive trim 2"),
    "o1": Channel("V", ("o2 front b1", "front o2 b1 voltage"), "lambda sensor 1"),
    "o2": Channel("V", ("o2 front b2", "front o2 b2 voltage"), "lambda sensor 2"),
    "e989": Channel("deg", ("ignition advance",), "0xE989"),
    "e98d": Channel("deg", ("ignition angle", "knock retard"), "0xE98D"),
    "e9d9": Channel("deg", ("knock retard global", "knock retard (global)"), "0xE9D9"),
    "vanos": Channel("deg", ("vanos angle", "vanos measured angle"), "0xE9E6"),
    "isa": Channel("%", ("idle valve", "idle valve pos"), "idle controller"),
    "wb": Channel("", ("wideband", "wideband afr", "wideband lambda", "afr", "lambda"), "wideband"),
    "evap": Channel("%", ("evap duty", "evap purge duty"), "tank vent"),
    "target": Channel("", ("afr target", "lambda target"), "target"),
}
ALIASES = {name: key for key, c in CHANNELS.items() for name in c.names}
UNIT_WORDS = {"rpm": "rpm 1/min min-1", "kg/h": "kg/h kg/hr", "g/s": "g/s g/sec", "lb/min": "lb/min", "V": "v volt volts", "mV": "mv",
              "%": "% percent", "C": "c degc", "F": "f degf", "km/h": "km/h kmh kph", "mph": "mph", "ms": "ms msec", "s": "s sec seconds",
              "us": "us", "deg": "deg degrees btdc degbtdc", "mg/stk": "mg/stk mg/st mg/str mg/stroke", "AFR": "afr", "lambda": "lambda"}
UNITS = {word: unit for unit, words in UNIT_WORDS.items() for word in words.split()}
SWITCH = {**dict.fromkeys(("active", "on", "yes", "true", "enabled"), 1.0), **dict.fromkeys(("inactive", "off", "no", "false", "disabled"), 0.0)}
# (logged unit, wanted unit) -> conversion
CONVERT: Dict[Tuple[str, str], Callable[[float], float]] = {
    ("F", "C"): lambda v: (v - 32) / 1.8, ("mph", "km/h"): lambda v: v * 1.609344, ("mV", "V"): lambda v: v / 1000,
    ("g/s", "kg/h"): lambda v: v * 3.6, ("lb/min", "kg/h"): lambda v: v * 27.21554, ("us", "ms"): lambda v: v / 1000, ("s", "ms"): lambda v: v * 1000}
ONLY = {("tps", "deg"): lambda v: v / TPS_DEG,
        ("o1", "%"): lambda v: 5 - v / 20, ("o2", "%"): lambda v: 5 - v / 20}   # newer e36cli files: 100 % = 0 V = rich


def norm(text: str) -> str:
    return " ".join(text.replace("\ufeff", "").strip().rstrip("?").replace("_", " ").lower().split())


def unit_word(text: str) -> str:
    """The unit as this script spells it, '' when unknown."""
    t = text.strip().lower().replace("\u00b0", "deg").replace("\u00ba", "deg").replace(" ", "")
    return UNITS.get(t, "")


def heading(text: str) -> Tuple[str, str]:
    """(name, unit text) of a column. The brackets of 'Knock Retard (Global)' are part of the name."""
    s = text.strip()
    if norm(s) in ALIASES:
        return norm(s), ""
    s = re.sub(r"(\))\s*\[[A-Za-z]{1,3}\d+\w*\]$", r"\1", s)    # 'Engine RPM (RPM) [P8]': the last one is an id
    m = re.fullmatch(r"(.+?)\s*[\[(]([^\[\]()]*)[\])]", s)
    return (norm(m.group(1)), m.group(2).strip()) if m else (norm(s), "")


# ============================================================================ reading

class Log:
    def __init__(self, path: str):
        self.path, self.style = path, ""
        self.t: Col = []
        self.step = NAN                     # s, the usual time between rows
        self.near: List[Tuple[int, int]] = []       # per row the window [a, b) of nearby()
        self.moving: Optional[Mask] = None  # filled by transient()
        self.blank: Sequence[float] = ()    # a channel that is not logged
        self.cols: Dict[str, Col] = {}
        self.raw: Dict[str, Col] = {}       # the same as logged, before the channel rules
        self.source: Dict[str, str] = {}
        self.breaks: List[int] = [0]        # rows that start a new stretch: gaps and joined recordings
        self.joins: List[int] = []          # rows that start another recording
        self.gaps: List[Tuple[float, float]] = []
        self.joined = self.dropped = self.empty = 0
        self.unused: List[str] = []
        self.notes: List[str] = []          # how it was read
        self.corrected: List[str] = []      # what the channel rules changed
        self.problems: List[str] = []
        self.held: List[str] = []
        self.total = {1: False, 2: False}   # does lt hold the total factor
        self.wb_unit = self.target_unit = ""
        self.disputed = False               # load and air mass differ by a plain factor

    @property
    def n(self) -> int:
        return len(self.t)

    def added(self, bank: int, i: int) -> float:
        """ms the additive trim adds in this row. The adaptation acts as adaptation x 800 / rpm; the word beside the total
        factor holds that product already [measured at idle on one 1429373]."""
        v = self[f"add{bank}"][i]
        return v if self.total[bank] else v * ADD_RPM / self["rpm"][i] if self["rpm"][i] > 0 else NAN

    def factor(self, bank: int, i: int) -> float:
        """What the DME multiplies the map with, 1.08 for +8 %; NaN when a part of it is not logged."""
        return 1 + (self[f"lt{bank}"][i] + (0 if self.total[bank] else self[f"st{bank}"][i])) / 100

    def __contains__(self, key: str) -> bool:
        return key in self.cols

    def __getitem__(self, key: str) -> Col:
        return self.cols.get(key, self.blank)


def number(cell: str, comma: bool) -> float:
    try:
        v = float(cell.replace(",", ".") if comma else cell)
    except ValueError:
        return SWITCH.get(cell.strip().lower(), NAN)
    return v if math.isfinite(v) else NAN


def pairs(items: Sequence[str], what: str, keys) -> Dict[str, str]:
    out = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or key.strip() not in keys or not value.strip():
            raise LogError(f"--{what} {item!r}: write KEY=VALUE with KEY one of {', '.join(keys)}")
        out[key.strip()] = value.strip()
    return out


def read_log(path: str, args) -> Log:
    log = Log(path)
    raw = md.read_file(path, MAX_LOG, "a CSV log")
    if b"\0" in raw[:4096]:
        raise LogError(f"{path}: not a text file, expected a CSV log")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
        log.notes.append("not UTF-8, read as Latin-1")
    if text.lstrip()[:1] == "{":
        raise LogError(f"{path}: JSON lines, not CSV; record or export CSV")
    first = next((line for line in text.splitlines() if line.strip()), "")
    sep = max(",;\t", key=first.count)
    try:
        rows = [r for r in csv.reader(io.StringIO(text.replace("\r\n", "\n").replace("\r", "\n")), delimiter=sep) if any(c.strip() for c in r)]
    except csv.Error as error:
        raise LogError(f"{path}: not a readable CSV: {error}") from None
    if any("\n" in c for r in rows for c in r):
        raise LogError(f"{path}: a quotation mark is not closed: rows would be lost")
    if len(rows) < 2 or len(rows[0]) < 2:
        raise LogError(f"{path}: needs a header line and rows with at least two columns")
    head = [c.strip() for c in rows[0]]
    if len(set(head)) != len(head):
        raise LogError(f"{path}: column names repeat: {', '.join(k for k, n in Counter(head).items() if n > 1)}")
    split_time = heading(head[0])
    if split_time[0] not in ("t", "time", "timestamp", "seconds"):
        raise LogError(f"{path}: the first column must be the time (t, Time, Time (msec)), it is {head[0]!r}")
    bracketed = any(re.search(r"\([^()]*\)", c) and norm(c) not in ALIASES for c in head)
    log.style = "e36cli" if head[0] == "t" else "BimmerStein" if head[0] == "Time" and not bracketed else "other CSV"
    table, stamps, comma = [], [], sep != ","
    for r in rows[1:]:
        cells = [c.strip() for c in r]
        if cells == head:
            log.joined += 1
            stamps.append(None)
        elif len(cells) == len(head) and abs(when := number(cells[0], comma)) < 1e15:
            values = [when, *(v if abs(v) < 1e6 else NAN for v in (number(c, comma) for c in cells[1:]))]
            stamps.append(when)
            table.append(values)
        elif sum(heading(c)[0] in ALIASES for c in cells) > 1:
            log.notes.append(f"another header with other columns after {len(table)} rows: what follows is not read")
            log.problems.append("the file joins logs with different columns; split it")
            break
        else:
            log.dropped += 1
    if len(table) < 2:
        raise LogError(f"{path}: fewer than two readable rows")
    build_time(log, stamps, split_time[1], args)
    match(log, head, table, args)
    settle_channels(log, args)
    return log


def build_time(log: Log, stamps: Sequence[Optional[float]], unit: str, args) -> None:
    steps = sorted(b - a for a, b in zip(stamps, stamps[1:]) if a is not None and b is not None and b > a)
    if not steps:
        raise LogError(f"{log.path}: the time does not advance")
    step = steps[len(steps) // 2]
    known = unit_word(unit)
    if unit and known not in ("s", "ms"):
        raise LogError(f"{log.path}: time unit {unit!r} is not known; name the column Time (s) or Time (msec)")
    if not known:                   # 9600 baud: a row takes 20 ms at least, so a step of 20 and more is not seconds
        known = "ms" if step >= 20 else "s"
        if log.style != "e36cli":
            log.notes.append(f"time read as {known}: the usual step is {fmt(step)}")
    f = 0.001 if known == "ms" else 1.0
    gap = max(args.th("gap"), 3 * step * f)
    before, shift, new = None, 0.0, False
    for s in stamps:
        if s is None:
            new = True
            continue
        now = s * f
        if before is not None and (new or now < before):
            log.joined += not new
            shift += before - now + gap
            log.breaks.append(len(log.t))
            log.joins.append(len(log.t))
        elif before is not None and now - before > gap:
            log.gaps.append((before + shift, now - before))
            log.breaks.append(len(log.t))
        log.t.append(now + shift)
        before, new = now, False
    log.step = median(b - a for a, b in zip(log.t, log.t[1:]))
    log.blank = (NAN,) * log.n
    log.near = nearby(log)


def match(log: Log, head: List[str], table: List[Col], args) -> None:
    by_hand = pairs(args.map, "map", CHANNELS)
    units = pairs(args.unit, "unit", CHANNELS)
    for name in by_hand.values():
        if name not in head[1:]:
            raise LogError(f"--map: no column {name!r}; the log has {', '.join(head[1:])}")
    named = {}
    for i, c in enumerate(head[1:], 1):
        name = heading(c)[0]
        named.setdefault(name, i)
    # a file of a newer e36cli has the front sensors in % rich: known by its other names, or by a value no 5 V input gives. The
    # number of the analog channel, when left in, gives 80 V and more, and 117 V and more at these two inputs
    front = [r[i] for r in table for i in (named.get("o2 front b1"), named.get("o2 front b2")) if i]
    percent = bool({"ignition angle", "lambda integrator b1", "lambda integrator b2"} & set(named)) or any(5.05 < v <= 100.5 for v in front)
    used = set()
    for key, ch in CHANNELS.items():
        i = head.index(by_hand[key], 1) if key in by_hand else next((named[n] for n in ch.names if n in named), 0)
        if not i or (key not in by_hand and head[i] in by_hand.values()):
            continue
        name, text = heading(head[i])
        unit = unit_word(units.get(key) or text)
        if key in units and not unit:
            raise LogError(f"--unit {key}={units[key]}: unknown unit; known are {', '.join(UNIT_WORDS)}")
        why = ""
        if text and not unit:
            why = f"unit {text!r} is not known"
        elif key in ("wb", "target"):
            unit = unit or ("AFR" if "afr" in name.split() else "lambda" if "lambda" in name.split() else "")
            if unit not in ("AFR", "lambda", "V") and not (key == "wb" and args.wb_unit):
                why = "no unit: AFR, lambda or V?"
        elif not unit:
            if log.style == "e36cli" and key in ("o1", "o2") and key not in by_hand:
                unit = "%" if percent else "V"
            elif (log.style != "other CSV" and key not in by_hand) or key == "rpm":
                unit = ch.unit
            else:
                why = "the heading has no unit"
        if not why and key not in ("wb", "target") and unit != ch.unit and (unit, ch.unit) not in CONVERT and (key, unit) not in ONLY:
            why = f"unit {unit} does not fit {ch.text} ({ch.unit})"
        if why:
            message = f"column {head[i]!r}: {why}. Set it with --unit {key}=UNIT"
            if key in by_hand or key in units:
                raise LogError(message)
            log.problems.append(message + "; left out")
            continue
        change = ONLY.get((key, unit)) or CONVERT.get((unit, ch.unit)) or (lambda v: v)
        col = [change(r[i]) for r in table]
        used.add(i)
        if all(math.isnan(v) for v in col):
            log.problems.append(f"column {head[i]!r} is empty")
            continue
        log.cols[key] = col
        log.source[key] = f"{head[i]} [{unit}]" if unit else head[i]
        if key == "wb":
            log.wb_unit = unit
        elif key == "target":
            log.target_unit = unit
        elif key[:2] == "lt" and name.startswith("lambda integrator"):
            log.total[int(key[2])] = True
    log.raw = dict(log.cols)
    log.unused = [c for i, c in enumerate(head) if i and i not in used and c != "Datetime"]
    log.empty = sum(all(math.isnan(v) for v in r[1:]) for r in table)
    if "rpm" not in log:
        raise LogError(f"{log.path}: no engine speed found. Columns: {', '.join(head)}. Name one with --map rpm=\"COLUMN\"")


# ============================================================================ helpers

def fmt(v: Optional[float], digits: int = 3) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{v:.0f}"


def plus(v: float, digits: int = 1) -> str:
    return "-" if not math.isfinite(v) else f"{v:+.{digits}f}"


def median(values) -> float:
    s = sorted(v for v in values if math.isfinite(v))
    return NAN if not s else (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2


def mean(values) -> float:
    s = [v for v in values if math.isfinite(v)]
    return sum(s) / len(s) if s else NAN


def spread(values) -> float:
    s = [v for v in values if math.isfinite(v)]
    mid = mean(s)
    return math.sqrt(mean([(v - mid) ** 2 for v in s])) if s else NAN


def runs(mask: Sequence[bool], breaks: Sequence[int] = ()) -> List[Tuple[int, int]]:
    """[a, b) of every stretch that is true throughout; a break in the log ends it."""
    out, a, cuts = [], None, set(breaks)
    for i, on in enumerate(list(mask) + [False]):
        if a is not None and (not on or i in cuts):
            out.append((a, i))
            a = None
        if on and a is None:
            a = i
    return out


def on_grid(values: Sequence[float], step: float, offset: float = 0.0) -> bool:
    """Do at least four different values all sit on multiples of a step that is not finer than their rounding?"""
    seen = {v for v in values if math.isfinite(v) and abs(v) > 1e-9}
    if step < 0.1 and all(abs(v - round(v, 1)) < 1e-6 for v in seen):
        return False                    # logged with one decimal: too coarse to show the step
    return len(seen) >= 4 and all(abs((v - offset) / step - round((v - offset) / step)) < 0.1 + 0.0005 * max(1, abs(v)) / step for v in seen)


def running(log: Log, args) -> Mask:
    return [v >= args.th("min_rpm") for v in log["rpm"]]


def nearby(log: Log) -> List[Tuple[int, int]]:
    """For each row [a, b): the rows beside it and those within 0.5 s, 50 at most to a side, not across a break."""
    out, t = [], log.t
    for lo, hi in zip(log.breaks, [*log.breaks[1:], log.n]):
        a = b = lo
        for i in range(lo, hi):
            while i - a > 50 or t[i] - t[a] > 0.5:
                a += 1
            while b < hi and b - i <= 50 and t[b] - t[i] <= 0.5:
                b += 1
            out.append((min(a, max(i - 1, lo)), max(b, min(i + 2, hi))))
    return out


def pulling(log: Log, args) -> Mask:
    """Rows at wide throttle in a log fast enough for a pull: there a moving speed is normal, only throttle and load must stand."""
    fast = log.step <= args.th("pull_step")
    return [fast and "maf" in log and v >= args.th("full_tps") for v in log["tps"]]


def unsteady(log: Log, key: str, col: Col, limit: float) -> Mask:
    out = []
    for now, (a, b) in zip(col, log.near):
        v = [x for x in col[a:b] if math.isfinite(x)]
        out.append(bool(v) and max(v) - min(v) > (limit if key == "tps" else limit / 100 * max(abs(now), 1e-9)))
    return out


def transient(log: Log, args) -> Mask:
    if log.moving is not None:
        return log.moving
    speed, air, throttle = (unsteady(log, k, log[k], args.th(f"steady_{k}")) for k in ("rpm", "maf", "tps"))
    load = unsteady(log, "load", [m / r if r > 0 else NAN for m, r in zip(log["maf"], log["rpm"])], args.th("steady_maf"))
    log.moving = [t or (q if pull else s or a) for s, a, t, q, pull in zip(speed, air, throttle, load, pulling(log, args))]
    return log.moving


def level(log: Log, col: Col, rows: float, time: float = 0.0) -> List[Tuple[int, int]]:
    """Stretches in which a column repeats one number for that many rows and seconds."""
    cuts = sorted(set(log.breaks) | {i for i in range(1, log.n) if col[i] != col[i - 1]})
    return [(a, b) for a, b in runs([math.isfinite(v) for v in col], cuts) if b - a >= rows and log.t[b - 1] - log.t[a] >= time]


def frozen(log: Log, args, key: str) -> List[Tuple[int, int]]:
    """Stretches in which a channel repeats one number while what it depends on changes. In a pull load, injection time and
    mixture may stand still with a rising speed, so speed alone does not convict them."""
    run, built = running(log, args), [m / r if r > 0 else NAN for m, r in zip(log["maf"], log["rpm"])]
    other = {"rpm": log["maf"], "load": built, "ti": built, "wb": log["tps"]}.get(key, log["rpm"])
    if not any(map(math.isfinite, other)):
        other = log["rpm"]
    # load and injection time: values of one row are read one after the other, which alone moves air mass / speed by 10 % in a pull
    limit = (lambda v: args.th("steady_tps")) if key == "wb" else lambda v: (0.25 if key in ("load", "ti") else 0.1) * abs(v)
    out = []
    for a, b in level(log, [v if on else NAN for v, on in zip(log[key], run)], args.th("frozen_rows"), args.th("frozen_time")):
        seen = [v for v in other[a:b] if math.isfinite(v)]
        if seen and max(seen) - min(seen) > limit(mean(seen)):
            out.append((a, b))
    return out


# ============================================================================ channel rules

def settle_channels(log: Log, args) -> None:
    """What was proven on the one car about addresses and scalings, applied to every log by its numbers."""
    run = running(log, args)
    if sum(run) < 2:
        log.problems.append("the engine does not run in this log: nothing to analyse but resting values")
    for key in ("o1", "o2", "mafv"):
        if key in log and max((v for v in log[key] if math.isfinite(v)), default=0) > 5.05:
            log.cols[key] = [v if math.isnan(v) else (round(v * 204.6) & 1023) / 204.6 for v in log[key]]
            log.corrected.append(f"{CHANNELS[key].text}: above 5 V, the channel number in the top 4 bits was not removed; done here")
    spark_rule(log, args, run)
    load_rule(log, args, run)
    vb = median(v for v, on in zip(log["vb"], run) if on)
    if vb < 6:                      # no DME runs from that
        log.cols.pop("vb")
        log.corrected.append(f"battery reads {fmt(vb)} V with the engine running: wrong address. The published 0xFB47 is wrong for part number 1429373, "
                             "there 0xFB45 is right. Voltage is left out of every calculation")
    elif vb < 12.5 or vb > 15:
        log.problems.append(f"battery {fmt(vb)} V in the middle of the running rows")
    elif vb > 0:
        log.held.append(f"battery {fmt(vb, 1)} V running")
    for bank in (1, 2):
        trim_rule(log, args, bank, run)


def spark_rule(log: Log, args, run: Mask) -> None:
    if "e98d" in log:               # raw 0 means no value
        log.cols["e98d"] = [NAN if v <= -47.9 else v for v in log["e98d"]]
    a, b = log["e989"], log["e98d"]
    seen_a, seen_b = ([v for v, on in zip(c, run) if on and math.isfinite(v)] for c in (a, b))
    still_a = bool(seen_a) and sum(abs(v - 24.144) < 0.2 for v in seen_a) >= 0.9 * len(seen_a)
    still_b = bool(seen_b) and sum(abs(v) < 0.2 for v in seen_b) >= 0.9 * len(seen_b)
    choice, why = args.spark, "--spark"
    if choice == "auto":
        choice = ""
        if still_a:
            log.corrected.append("0xE989 (Ignition Advance) stands at 24.1 = raw 128: this is no angle")
            choice, why = ("e98d", "0xE989 stands still") if seen_b and not still_b else ("", "")
        elif seen_a and (still_b or not seen_b):
            choice, why = "e989", "as published; not confirmed on a car"
        elif seen_b and not seen_a and ("ignition_angle" in log.source["e98d"] or median(seen_b) > 5):
            choice, why = "e98d", "a retard cannot be this far above 0" if median(seen_b) > 5 else "its name"
        elif seen_a and seen_b:
            log.problems.append("0xE989 and 0xE98D both move: which one is the ignition angle is not proven for this part number. Compare with the "
                                "idle map at warm idle, then say --spark e989 or --spark e98d")
    if choice and choice not in log:
        raise LogError(f"--spark {choice}: the log has no such channel")
    if choice:
        log.cols["spark"] = b if choice == "e98d" else a
        retard = choice == "e98d" and "knock" in log.source["e98d"].lower()
        log.corrected.append(f"ignition angle taken from 0x{choice.upper()} ({why})" + (
            f": the column {log.source['e98d'].split(' [')[0]!r} is the ignition angle, as on a 1429373. This log holds no knock retard" if retard else ""))
        if choice == "e98d" and "e989" in log:                   # (raw - 128) x 0.375
            log.cols["corr"] = [(round((v + 23.6) / 0.373) - 128) * 0.375 if math.isfinite(v) else NAN for v in a]
        elif choice == "e989" and "e98d" in log:
            log.cols["corr"] = b


def load_rule(log: Log, args, run: Mask) -> None:
    rpm, maf, load = log["rpm"], log["maf"], log["load"]
    if "maf" not in log:
        if "load" in log:
            log.problems.append("load could not be checked: air mass is not logged")
        return
    built = [m * md.STROKE / r if on and r > 0 else NAN for m, r, on in zip(maf, rpm, run)]
    moving = transient(log, args)
    rows = [i for i in range(log.n) if run[i] and not moving[i] and maf[i] > 0 and math.isfinite(load[i])]
    if args.load == "log":
        return
    why = "asked for with --load maf" if args.load == "maf" else "load is not logged"
    if args.load == "auto" and "load" in log:
        if len(rows) < 3:
            log.problems.append("load could not be checked: fewer than 3 steady rows with air mass")
            return
        off = median(load[i] / built[i] for i in rows)
        per_air = [load[i] / maf[i] for i in rows]
        factor = median(per_air)
        scatter = spread(per_air) / mean(per_air) if factor else 0.0
        copy = next((text for f, text in ((0.08478, "the air mass once more, 0xFAFC on a 1429373"), (7.0, "the air mass x 1.75, a wrong fit of e36cli"))
                     if abs(factor / f - 1) < 0.06 and scatter < 0.12 and scatter < spread(load[i] / built[i] for i in rows) / abs(off)), "")
        if not copy and abs(off - 1) * 100 <= args.th("load_fit"):
            log.held.append(f"load fits air mass / speed: ratio {fmt(off, 2)} over {len(rows)} steady rows")
            return
        ratio = [load[i] / built[i] for i in rows]
        if not copy and max(built[i] for i in rows) > 1.5 * min(built[i] for i in rows) and spread(ratio) < 0.1 * abs(off):
            log.problems.append(f"the logged load is {fmt(off, 2)} times air mass / speed at every load. A wrong address does not do that: the unit of the air mass "
                                "is wrong (3.6: g/s) or the meter runs in 2048 kg/h mode (2). Settle it with --load log or --load maf; until then the logged load stands")
            log.disputed = True
            return
        why = f"the logged load is {copy or f'{fmt(off, 2)} times air mass / speed'}"
        log.cols["load_logged"] = load
    log.cols["load"] = built
    log.corrected.append(f"load rebuilt as air mass x 5555.6 / rpm: {why}")


def drop_zero_factor(log: Log, bank: int, run: Mask) -> None:
    """-100 % is raw 0 of the total factor: no value, and nothing can be divided by it."""
    lt = f"lt{bank}"
    gone = [v <= -99.9 for v in log[lt]]
    if not any(gone):
        return
    left = [NAN if g else v for g, v in zip(gone, log[lt])]
    if any(map(math.isfinite, left)):
        log.cols[lt] = left
    else:
        log.cols.pop(lt)
    running_rows = sum(g and on for g, on in zip(gone, run))
    if running_rows:
        log.problems.append(f"long trim {bank} reads -100 % (raw 0) in {running_rows} of {sum(run)} running rows: no value, a dead or wrong address. " +
                            ("Left out there" if lt in log else "Not used"))
    else:
        log.corrected.append(f"long trim {bank} reads -100 % (raw 0) with the engine off: no value, left out")


def trim_rule(log: Log, args, bank: int, run: Mask) -> None:
    st, lt, add = f"st{bank}", f"lt{bank}", f"add{bank}"
    if st in log:
        if max((abs(v) for v in log[st] if math.isfinite(v)), default=0) > 35:
            log.problems.append(f"short trim {bank} passes 35 %, more than the controller can do (28): wrong address or byte order. Not used")
            log.cols.pop(st)
        elif on_grid(log[st], 100 / 256):
            log.corrected.append(f"short trim {bank} was read as its high byte: steps of 0.39 %, always rounded down")
    drop_zero_factor(log, bank, run)
    if lt in log:
        seen = [v for v in log[lt] if math.isfinite(v)]
        if args.lt != "adaptation" and -50 < median(seen) < -30:
            log.cols[lt] = [(v * 655.35 + 32768) / 40.96 - 100 for v in log[lt]]
            log.total[bank] = True
            log.corrected.append(f"long trim {bank} near {fmt(median(seen), 1)} %: the total fuel factor (1/4096) in the scale of the adaptation, as on a "
                                 "1429373. Rescaled")
            drop_zero_factor(log, bank, run)        # raw 0 reads -50 % in the other scale
        elif args.lt != "auto":
            log.total[bank] = args.lt == "total"
        elif not log.total[bank]:           # the adaptation learns slowly, the total factor moves with the controller
            jumps = sum(abs(b - a) > 0.5 for a, b in zip(log[lt], log[lt][1:]))
            log.total[bank] = on_grid(seen, 100 / 4096, -100) or jumps >= max(3, 0.02 * len(seen))
        if log.total[bank]:
            log.corrected.append(f"long trim {bank} is the total fuel factor: it holds the controller, the short trim is not added")
        elif max(map(abs, seen)) > 30:
            log.problems.append(f"long trim {bank} reaches {fmt(max(seen, key=abs), 1)} %, the adaptation stops at +12 and -8: wrong address or byte order. Not used")
            log.cols.pop(lt)
    if add in log and -176.5 < median(log[add]) < -173:
        log.cols[add] = [v + 32768 * 0.00534 for v in log[add]]
        log.corrected.append(f"additive trim {bank} near -175 ms: a value without offset, as on a 1429373. 174.98 ms added")


# ============================================================================ image

class Ecu:
    def __init__(self, definition: str, image: str):
        self.image = md.open_image(image)
        md.need_family(self.image)
        self.defs = md.load_defs(definition, self.image)
        ok, reason = self.defs.fit()
        if ok is False:
            raise LogError(f"{definition} does not fit {image}: {reason}")
        self.fit = reason
        self.cache: Dict[Tuple[str, ...], Optional[Tuple[Col, Col, Col]]] = {}
        self.meter: Optional[Tuple[Optional[md.Item], Col]] = None

    def __str__(self) -> str:
        return f"{self.image.path.name}: {self.image.family} {self.image.variant}, definition {self.fit}"

    def table(self, *names: str) -> Optional[Tuple[Col, Col, Col]]:
        """(x axis, y axis, cells) of the first name that exists and reads well."""
        if names not in self.cache:
            self.cache[names] = None
            item = next((i for i in map(self.defs.only, names) if i), None)
            if item:
                axes = []
                for which, count in (("x", item.cols), ("y", item.rows)):
                    view = self.defs.axis(item, which, self.image.mem) if count > 1 else None
                    axes.append(view.values if view and view.rises else [0.0] if count == 1 else [])
                cells = self.defs.values(item, self.image.mem)
                if all(axes) and None not in cells:
                    self.cache[names] = (axes[0], axes[1], cells)
        return self.cache[names]

    def at(self, x: float, y: float, *names: str) -> float:
        """Interpolated, held at the ends as in the DME; NaN without the table."""
        t = self.table(*names)
        return md.grid(*t, x, y) if t and not math.isnan(x + y) else NAN

    def enrichment(self, rpm: float) -> float:
        """The full load enrichment as a fraction. Rustle's RomRaider file gives it in percent."""
        item = self.defs.only(*FULL_FUEL)
        return self.at(0, rpm, *FULL_FUEL) / (100 if item and "%" in item.unit() else 1)

    def beside(self, y: float, *names: str) -> Col:
        """The cells of a curve at the breakpoints around y, one or two: for tables that may be read without interpolation."""
        t = self.table(*names)
        if not t or math.isnan(y) and len(t[1]) > 1:
            return []
        return [t[2][j] for j, _ in md.weights(t[1], y)]

    def constant(self, name: str, default: float) -> float:
        t = self.table(name)
        return t[2][0] if t else default

    def curve(self) -> Tuple[Optional[md.Item], Col]:
        """The meter curve: its item and 256 values."""
        if self.meter is None:
            item = self.defs.only(md.MAF_CURVE) or self.defs.only("MAF")
            self.meter = (item, self.defs.values(item, self.image.mem)) if item and item.cells == 256 else (None, [])
        return self.meter

    def air(self, volts: float) -> float:
        cells = self.curve()[1]
        return md.grid(range(256), [0.0], cells, volts / VOLTS_PER_CELL, 0) if cells and not math.isnan(volts) else NAN


BASE, VANOS = ("ip_tib__n__maf",), ("ip_ti_ivvt__n__maf",)
FULL_FUEL, FULL_TPS = ("ip_ti_fl__n",), ("id_pvs_fl__n",)
SPARK, IDLE_SPARK, SPARK_VANOS = ("ip_igab__n__maf",), ("ip_igab_is__n__maf",), ("ip_iga_ivvt__n__maf",)


def open_ecu(log: Log, args, need: bool = False) -> Optional[Ecu]:
    if bool(args.defs) != bool(args.bin) or need and not args.bin:
        raise LogError("give both --def and --bin: the definition and the image that was running")
    if not args.bin:
        return None
    ecu = Ecu(args.defs, args.bin)
    log.notes += ecu.defs.cautions()
    return ecu


# ============================================================================ state of the engine and its sensors

# reasons that hint() answers with a tip
AT_LIMIT, OPEN, MOVING, COOLANT = "controller at its limit", "open loop", "transient", "coolant"
CLOSED, NO_TRIMS = "closed loop: the DME holds lambda 1, use the trims", "trims not logged: closed loop cannot be excluded"
PART_LOAD, FULL_LOAD = "part load, the target is for full load", "full load, the target is for part load"


class State:
    """Which rows can be used for what. Every row left out carries one reason."""

    def __init__(self, log: Log, args, ecu: Optional[Ecu] = None):
        self.log, self.args, self.ecu = log, args, ecu
        self.run = running(log, args)
        self.moving = transient(log, args)
        self.sweeping = [p and v for p, v in zip(pulling(log, args), unsteady(log, "rpm", log["rpm"], args.th("steady_rpm")))]
        self.top, self.low, self.ctop, self.clow = (ecu.constant(k, default=d) if ecu else d for k, d in (
            ("c_ti_ad_fac_max", 12.0), ("c_ti_ad_fac_min", -8.0), ("c_lam_max", 28.0), ("c_lam_min", -28.0)))
        self.closed_throttle()
        self.sensors()
        self.overrun()
        self.stuck()
        self.loops()

    def closed_throttle(self) -> None:
        log = self.log
        low = min((v for v in log["tps"] if math.isfinite(v)), default=NAN)
        self.shut: Optional[Mask] = [v <= low + 1 for v in log["tps"]] if low <= 3 else None
        if "tps" in log and self.shut is None:
            log.problems.append(f"the throttle never reads below {fmt(low, 1)} %: closed throttle, idle and overrun are not recognised")

    def at_idle(self, i: int) -> bool:
        """Closed throttle below the overrun limit; without a usable throttle channel any speed below 1000 rpm."""
        rpm = self.log["rpm"][i]
        return rpm < self.args.th("overrun") and (self.shut[i] if self.shut is not None else rpm < 1000)

    def at_limit(self, bank: int, i: int) -> bool:
        """The controller stands at an end of its range; the total factor then stands at the end of both.

        Limits of 0 switch a trim off (wideband mapping): it has no end to stand at."""
        st, lt = self.log[f"st{bank}"][i], self.log[f"lt{bank}"][i]
        top, low = self.top + self.ctop, self.low + self.clow
        return (self.ctop > self.clow and (st >= self.ctop - 0.5 or st <= self.clow + 0.5)
                or self.log.total[bank] and top > low and (lt >= top - 0.5 or lt <= low + 0.5))

    def sensors(self) -> None:
        """A front sensor in closed loop switches between about 0.5 and 4.8 V. One that never does regulates nothing."""
        log, still = self.log, self.args.th("still")
        live = [i for i in range(log.n) if self.run[i]]
        self.sensor: Dict[int, str] = {}
        self.still: Dict[int, Mask] = {1: [False] * log.n, 2: [False] * log.n}
        seen = {b: [log[f"o{b}"][i] for i in live if math.isfinite(log[f"o{b}"][i])] for b in (1, 2)}
        width = {b: max(v) - min(v) if len(v) >= 5 else NAN for b, v in seen.items()}
        for bank in (1, 2):
            if math.isnan(width[bank]):
                self.sensor[bank] = "not logged" if f"o{bank}" not in log else "too few rows"
                continue
            mid, top = median(seen[bank]), max(seen[bank])
            if width[bank] < 1:             # c_vls_dif_max_min_diag, the smallest swing the DME accepts, is 1.0 V
                self.still[bank] = [True] * log.n
                self.sensor[bank] = "dead" if width[bank] < still else "never switches"
                what = f"stands still at {fmt(mid, 2)} V" if width[bank] < still else f"never switches ({fmt(min(seen[bank]), 2)} to {fmt(top, 2)} V)"
                if sum(self.at_limit(bank, i) for i in live) > len(live) / 2:
                    self.sensor[bank] = "at one end"
                    kind = "the controller is at its limit, so the mixture is really off, or an exhaust leak or a wrong type of sensor makes it look so"
                elif mid > 4.6:
                    kind = "open circuit, dead or still cold; it looks lean but measures nothing"
                elif top < 1:
                    kind = "steadily rich, short to ground, dead, or a zirconia sensor (0.1 to 0.9 V)"
                else:
                    kind = "no signal of a sensor"
                # a pull at full load alone has no switching either: a fault only when it stands still or the other bank switches
                (log.problems if width[bank] < still or width[3 - bank] >= 1 else log.notes).append(
                    f"lambda sensor {bank} {what} in {len(seen[bank])} running rows: {kind}. Its bank counts as open loop")
                continue
            self.sensor[bank] = "swings" if min(seen[bank]) < 1.5 and top > 3.5 else "moves"
            self.standing(bank, log[f"o{bank}"], still)
            if self.sensor[bank] == "swings":
                log.held.append(f"lambda sensor {bank} swings from {fmt(min(seen[bank]), 2)} to {fmt(top, 2)} V (high = lean)")

    def standing(self, bank: int, col: Col, band: float) -> None:
        """Marks stretches of 6 s within the band; an empty cell does not end one."""
        log, cuts = self.log, set(self.log.breaks)
        a, low, high = 0, math.inf, -math.inf
        for b in range(log.n + 1):
            v = col[b] if b < log.n else NAN
            if b == log.n or b in cuts or max(high, v) - min(low, v) >= band:
                if b - a >= self.args.th("frozen_rows") and log.t[b - 1] - log.t[a] >= 6:
                    self.still[bank][a:b] = [True] * (b - a)
                a, low, high = b, math.inf, -math.inf
            if math.isfinite(v):
                low, high = min(low, v), max(high, v)

    def overrun(self) -> None:
        log, limit = self.log, self.args.th("overrun")
        rpm, ti = log["rpm"], log["ti"]
        if self.shut is not None:
            self.over = [on and s and r > limit for on, s, r in zip(self.run, self.shut, rpm)]
        else:
            self.over = [on and r > limit and v < 90 for on, r, v in zip(self.run, rpm, log["load"])]
            log.notes.append("no closed throttle to go by: overrun is taken from injection time 0 or a load under 90 mg/stk [assumed]")
        alive = [b for b in (1, 2) if self.sensor[b] in ("swings", "moves")]
        self.cut = []
        for i in range(log.n):
            no_fuel = self.run[i] and ti[i] <= 0.01
            self.over[i] = self.over[i] or no_fuel
            lean = [log[f"o{b}"][i] > 4.6 for b in alive]
            self.cut.append(no_fuel or self.over[i] and bool(lean) and all(lean))
        self.after = [False] * log.n
        since, starts = -math.inf, set(log.breaks[1:])
        for i in range(log.n):
            if self.over[i] or i in starts:
                since = log.t[i]
            self.after[i] = not self.over[i] and log.t[i] - since <= self.args.th("settle")

    def stuck(self) -> None:
        log = self.log
        self.frozen: Dict[str, Mask] = {}
        for key in ("rpm", "maf", "mafv", "ti", "load", "wb"):
            if key not in log or key == "load" and "maf" in log and "load_logged" not in log and "load" not in log.source:
                continue
            hits = [(a, b) for a, b in frozen(log, self.args, key) if not all(self.over[a:b])]
            mask = [False] * log.n
            for a, b in hits:
                mask[a:b] = [True] * (b - a)
                log.problems.append(f"{CHANNELS[key].text} repeats {fmt(log[key][a])} from {fmt(log.t[a], 1)} to {fmt(log.t[b - 1], 1)} s while the engine "
                                    "changes: frozen, these rows are not used")
            if hits:
                self.frozen[key] = mask

    def loops(self) -> None:
        """Where each bank is in open loop, and whether its adaptation stands at the limit."""
        log = self.log
        self.open: Dict[int, Mask] = {}
        self.adapted: Dict[int, str] = {}
        for bank in (1, 2):
            st, lt, total = log[f"st{bank}"], log[f"lt{bank}"], log.total[bank] and f"lt{bank}" in log
            rest = [f"st{bank}" not in log and not total] * log.n
            # the controller rests: short trim exactly 0, or a total factor that does not move. The short trim beside a total factor
            # keeps its last value in open loop, so it cannot show that alone
            hits = level(log, [0.0 if abs(v) < 0.004 else NAN for v in st], 3) + (level(log, lt, 3, 0.8) if total else [])
            if not total:                   # one that stands at another number is a dead channel
                for a, b in level(log, [NAN if o else v for v, o in zip(st, self.over)], self.args.th("frozen_rows"), self.args.th("frozen_time")):
                    if abs(st[a]) >= 0.004 and not self.at_limit(bank, a):
                        hits.append((a, b))
                        log.problems.append(f"short trim {bank} stands at {plus(st[a])} % from {fmt(log.t[a], 1)} to {fmt(log.t[b - 1], 1)} s: frozen, counted as open loop")
            for a, b in hits:
                rest[a:b] = [True] * (b - a)
            self.open[bank] = [r or s for r, s in zip(rest, self.still[bank])]
            # adaptation alone: as logged, or the total factor where the controller stands at 0 or holds in a fuel cut
            warm = [v >= 60 or math.isnan(v) and self.cut[i] for i, v in enumerate(log["clt"])]
            alone = [v for i, v in enumerate(lt) if math.isfinite(v) and (not total or (rest[i] or self.cut[i]) and warm[i])
                     and not (total and self.at_limit(bank, i))]
            value = median(alone)
            if self.top > self.low and len(alone) >= 2 and (value >= self.top - 0.1 or value <= self.low + 0.1):
                self.adapted[bank] = f"adaptation of bank {bank} stands at {plus(value)} %, its limit: the error is at least this big, the rest is in the controller"
                log.problems.append(self.adapted[bank])

    def factor(self, bank: int, i: int) -> Tuple[float, str]:
        """(fuel correction of the trims in %, reason why there is none)."""
        log, total = self.log, (self.log.factor(bank, i) - 1) * 100
        why = ("long trim not logged or refused" if f"lt{bank}" not in log
               else "short trim not logged or refused" if not log.total[bank] and f"st{bank}" not in log
               else AT_LIMIT if self.at_limit(bank, i)
               else "lambda sensor stands still" if self.still[bank][i]
               else OPEN if self.open[bank][i]
               else "empty cell" if math.isnan(total) else "")
        return (NAN, f"bank {bank}: {why}") if why else (total, "")

    def reason(self, i: int, warm: bool = True) -> str:
        """Why a row says nothing about a map, '' when it does."""
        log = self.log
        if math.isnan(log["rpm"][i]):
            return "no data"
        if not self.run[i]:
            return "engine off or cranking"
        stuck = next((k for k, m in self.frozen.items() if m[i] and k != "wb"), "")
        if stuck:
            return f"{CHANNELS[stuck].text} frozen"
        if warm and self.args.th("warm") > 0 and not log["clt"][i] >= self.args.th("warm"):
            return f"{COOLANT} not logged" if math.isnan(log["clt"][i]) else f"{COOLANT} under {fmt(self.args.th('warm'))} C"
        if self.over[i]:
            return "overrun"
        if self.after[i]:
            return "just after overrun or a gap"
        if self.moving[i]:
            return MOVING
        if log["mafv"][i] > 4.9:
            return "air meter at its end"
        return "" if math.isfinite(log["load"][i]) else "no load"


# ============================================================================ wideband and target

def scale(v: float, unit: str, args) -> float:
    return v / args.stoich if unit == "AFR" else v


def wideband(state: State, args) -> Col:
    """Lambda per row. Raises LogError when the column cannot be a sound wideband."""
    log = state.log
    if "wb" not in log:
        raise LogError("no wideband column: name it with --map wb=\"COLUMN\" (and --unit wb=AFR, lambda or V)")
    unit, col, name = log.wb_unit, log["wb"], log.source["wb"]
    if unit == "V" or args.wb_volts:
        if unit not in ("V", "") or not args.wb_volts or not args.wb_unit:
            raise LogError(f"{name}: a wideband in volts needs --wb-volts A,B (value = A + B x volts) and --wb-unit AFR or lambda; other units must not have it")
        col, unit = [args.wb_volts[0] + args.wb_volts[1] * v for v in col], args.wb_unit
    elif args.wb_unit and unit and args.wb_unit != unit:
        raise LogError(f"{name} is in {unit}, --wb-unit says {args.wb_unit}")
    unit = unit or args.wb_unit
    seen = [v for i, v in enumerate(col) if state.run[i] and not state.over[i] and math.isfinite(v)]
    if len(seen) < 5:
        raise LogError(f"{name}: fewer than 5 values with the engine running")
    mid, (low, high) = median(seen), (0.6, 1.6) if unit == "lambda" else (8.5, 24)
    if not low <= mid <= high:
        raise LogError(f"{name}: read as {unit}, but the usual value is {fmt(mid)}; {unit} lies between {low} and {high}. Wrong unit or no signal")
    if max(seen) - min(seen) < (0.005 if unit == "lambda" else 0.07):
        raise LogError(f"{name}: stands still at {fmt(mid)} while the engine runs: no signal")
    lam = [scale(v, unit, args) for v in col]
    if any(state.frozen.get("wb", ())):
        lam = [NAN if m else v for v, m in zip(lam, state.frozen["wb"])]
    rows = [delayed(log, i, args) for i in range(log.n) if state.cut[i] and i and state.cut[i - 1]]
    in_cut = [lam[j] for j in rows if j is not None and state.cut[j] and math.isfinite(lam[j])]
    closed = [lam[i] for i in range(log.n) if not state.reason(i) and not state.open[1][i] and not state.open[2][i] and math.isfinite(lam[i])]
    if len(in_cut) >= 3:
        if median(in_cut) < args.th("wb_cut"):
            raise LogError(f"{name}: reads lambda {fmt(median(in_cut), 2)} in {len(in_cut)} rows of fuel cut, where only air passes: dead, late or in another unit")
        log.held.append(f"wideband goes lean in the fuel cut ({fmt(median(in_cut), 2)}, {len(in_cut)} rows)")
    if len(closed) >= 5:
        level_1 = mean(closed)          # the mixture swings around 1: a median would sit on one side
        if abs(level_1 - 1) > args.th("wb_closed"):
            raise LogError(f"{name}: reads lambda {fmt(level_1, 3)} in {len(closed)} warm closed loop rows, where the DME holds 1: wrong unit, AFR scale "
                           f"(--stoich, now {fmt(args.stoich)}{f', the gauge shows {fmt(level_1 * args.stoich, 2)}' if unit == 'AFR' else ''}) or an air leak at the sensor")
        off = level_1 - 1
        if unit == "AFR" and abs(off) > args.th("wb_off"):
            log.notes.append(f"in closed loop the gauge shows AFR {fmt(level_1 * args.stoich, 2)}. If it is sound, that is lambda 1 on its scale: --stoich {fmt(level_1 * args.stoich, 1)}")
        said = f"wideband reads {fmt(1 + off, 3)} in closed loop ({len(closed)} rows)"
        if abs(off) > args.th("wb_off"):
            log.problems.append(f"{said}, where the DME holds 1: every correction here is off by about {plus(off * 100)} %. Not corrected: gauge offset, --stoich or exhaust leak?")
        else:
            log.held.append(said)
    if len(in_cut) < 3 and len(closed) < 5:
        log.problems.append("the wideband is not proven: the log has neither 3 rows of fuel cut nor 5 of warm closed loop to test it")
    return [v if 0.6 < v < 1.5 else NAN for v in lam]


def delayed(log: Log, i: int, args) -> Optional[int]:
    """The row nearest to the moment the gas of row i reaches the sensor."""
    k = bisect.bisect_right(log.breaks, i)
    hi = log.breaks[k] if k < len(log.breaks) else log.n
    j = min(bisect.bisect_left(log.t, log.t[i] + args.delay, i, hi), hi - 1)
    if j > i and log.t[j] - log.t[i] - args.delay > log.t[i] + args.delay - log.t[j - 1]:
        j -= 1
    return j if abs(log.t[j] - log.t[i] - args.delay) <= 1.0 else None


def target_of(state: State, args) -> Tuple[Callable[[int], float], str]:
    log, ecu = state.log, state.ecu
    if args.target:
        m = re.fullmatch(r"\s*(\d*\.?\d+)\s*(afr|lambda)?\s*", args.target, re.I)
        if not m:
            raise LogError(f"--target {args.target!r}: write 0.87lambda or 12.8AFR")
        value, unit = float(m.group(1)), {"afr": "AFR", "lambda": "lambda", "": ""}[(m.group(2) or "").lower()]
        looks = "lambda" if 0.6 <= value <= 1.3 else "AFR" if 8.5 <= value <= 20 else ""
        logged = args.wb_unit or log.wb_unit
        if not looks or unit and unit != looks:
            raise LogError(f"--target {args.target}: not a possible {unit or 'lambda or AFR'} target")
        if not unit and looks != logged:
            raise LogError(f"--target {args.target} looks like {looks}, but the wideband is logged in {logged}. Write {fmt(value)}{looks} if that is meant")
        lam = scale(value, looks, args)
        return lambda i: lam, f"lambda {fmt(lam)} from --target {args.target}"
    if "target" in log:
        return lambda i: scale(log["target"][i], log.target_unit, args), f"the log, {log.source['target']}"
    if ecu and ecu.table(*FULL_FUEL):
        return lambda i: 1 / (1 + ecu.enrichment(log["rpm"][i])), "1 / (1 + ip_ti_fl__n) of the image [assumed: the base map gives lambda 1]"
    raise LogError("no target: give --target 0.87lambda, or --def and --bin for the full load table; --source trims leaves the wideband aside")


# ============================================================================ commands

class Out:
    """Collects a result; prints it as text or JSON with what was checked and what was not."""

    def __init__(self, log: Log, args, ecu: Optional[Ecu] = None):
        self.log, self.args, self.ecu = log, args, ecu
        self.lines: List[str] = []
        self.data: dict = {}
        self.withheld: List[str] = []

    def add(self, text: str) -> None:
        self.lines.append(text)

    def table(self, header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
        width = [max(len(r[k]) for r in [header, *rows]) for k in range(len(header))]
        self.lines += ["  ".join(c.rjust(w) for c, w in zip(r, width)).rstrip() for r in [header, *rows]]

    def excluded(self, why: Counter, used: int) -> None:
        why.pop("", None)
        self.data.update(used=used, rows=self.log.n, excluded=dict(why))
        self.add(f"rows used: {used} of {self.log.n}" + ("; left out: " + ", ".join(f"{n} {k}" for k, n in why.most_common()) if why else ""))

    def finish(self) -> int:
        log, args = self.log, self.args
        unique = {k: list(dict.fromkeys(v)) for k, v in (("notes", log.notes), ("corrected", log.corrected), ("problems", log.problems), ("held", log.held))}
        used = {k: args.th(k) for k in THRESHOLDS if k in args.used}
        if args.json:
            blob = {"file": log.path, "style": log.style, "rows": log.n, **self.data, **unique, "withheld": self.withheld, "thresholds_assumed": used}
            if self.ecu:
                blob["image"] = str(self.ecu)
            print(json.dumps(clean(blob), indent=1, ensure_ascii=False))
        else:
            print(f"{log.path}: {log.style}, {log.n} rows, {fmt(log.t[-1] - log.t[0], 1)} s, {fmt(1 / log.step, 1) if log.step else '?'} rows/s")
            if self.ecu:
                print(f"image {self.ecu}")
            print("\n".join(self.lines))
            for title, items in (("WITHHELD", self.withheld), ("problems", unique["problems"]), ("corrected in this log", unique["corrected"]),
                                 ("checked and held", unique["held"]), ("how it was read", unique["notes"])):
                if items:
                    print(f"\n{title}:")
                    print("\n".join(f"  - {t}" for t in items))
            print("\nthresholds [assumed], --set changes them: " + "; ".join(f"{k} {fmt(v)} ({THRESHOLDS[k][1]})" for k, v in used.items()))
        return 1 if self.withheld or unique["problems"] else 0


def clean(o):
    if isinstance(o, float):
        return round(o, 4) if math.isfinite(o) else None
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    return [clean(v) for v in o] if isinstance(o, (list, tuple)) else o


def cmd_summary(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    out, state = Out(log, args, ecu), State(log, args, ecu)
    learning(state)
    rows, facts = [], {}
    for key in [*CHANNELS, "spark"]:
        if key not in log:
            continue
        col, raw = log[key], log.raw.get(key, ())
        changed = raw is not col and any(a != b for a, b in zip(col, raw) if math.isfinite(a) and math.isfinite(b))
        was = [v for v in raw if math.isfinite(v)] if changed else []
        seen = [v for v in col if math.isfinite(v)]
        live = [v for v, on in zip(col, state.run) if on and math.isfinite(v)]
        constant = len(live) >= 5 and max(live) == min(live)
        if constant and key in ("maf", "mafv", "ti", "rpm", "e9d9", "vanos"):
            doubtful = key in ("e9d9", "vanos")
            (log.notes if doubtful else log.problems).append(f"{CHANNELS[key].text} never changes with the engine running ({fmt(live[0])}): " +
                                                             ("meaning open, do not use it as a measurement" if doubtful else "dead or wrong address"))
        rows.append([key, "chosen above" if key == "spark" else log.source.get(key, "rebuilt"), *(fmt(f(seen), 2) if seen else "-" for f in (min, median, max)),
                     str(log.n - len(seen)), ", ".join(filter(None, ("constant" if constant else "", f"corrected, logged {fmt(min(was), 2)} to {fmt(max(was), 2)}" if changed else "")))])
        facts[key] = {"column": log.source.get(key, ""), "min": min(seen, default=NAN), "median": median(seen), "max": max(seen, default=NAN), "missing": log.n - len(seen),
                      "constant": constant, "logged": [min(was), median(was), max(was)] if changed else None}
    out.table(["key", "column", "min", "median", "max", "missing", ""], rows)
    out.add("the values are those used in every calculation; corrected = the channel rules below changed what was logged")
    full_throttle(state, out)
    if log.unused:
        out.add(f"columns without a use here: {', '.join(log.unused)}")
    out.add(f"\nengine running in {sum(state.run)} rows; gaps {len(log.gaps)}; joined recordings {log.joined}; unreadable rows dropped {log.dropped}; "
            f"rows without any value {log.empty}")
    for at, length in log.gaps[:8]:
        out.add(f"  gap of {fmt(length, 1)} s after {fmt(at, 1)} s")
    if log.empty or log.dropped or log.gaps or log.joined:
        log.problems.append("the log has holes or joins: the engine may be in another state behind each")
    keys = [k for k in log.source if k in log]
    same = sum(state.run[i] and all(log[k][i] == log[k][i - 1] for k in keys) for i in range(1, log.n))
    if same and len(keys) >= 5:
        log.problems.append(f"{same} running rows repeat the row before in every channel: the logger wrote old data")
    if log.step > 0.3:
        log.notes.append(f"a row every {fmt(log.step, 2)} s, collected value by value: do not judge throttle movements or a pull from it")
    for bank in (1, 2):
        if f"st{bank}" in log or f"lt{bank}" in log:
            live = [i for i in range(log.n) if state.run[i]]
            loop = sum(not state.open[bank][i] for i in live)
            out.add(f"bank {bank}: closed loop in {loop} of {len(live)} running rows; lambda sensor {state.sensor[bank]}")
            facts[f"bank{bank}"] = {"closed_loop_rows": loop, "running_rows": len(live), "sensor": state.sensor[bank]}
    check_curve(state)
    out.data.update({"channels": facts, "gaps": log.gaps, "joined": log.joined, "dropped": log.dropped, "empty": log.empty, "unused": log.unused})
    return out.finish()


def check_curve(state: State) -> bool:
    """Meter voltage through the curve of the image against the logged air mass; True when another curve was in the DME."""
    log, ecu = state.log, state.ecu
    if not ecu or "mafv" not in log or "maf" not in log:
        return False
    got = [log["maf"][i] / ecu.air(log["mafv"][i]) for i in range(log.n)
           if state.run[i] and not state.moving[i] and ecu.air(log["mafv"][i]) > 5 and math.isfinite(log["maf"][i])]
    ratio, mode = median(got), ecu.image.maf_scale
    twice = mode == 2048 and ratio > 1.41           # the definition shows the curve in the 1024 kg/h format
    if len(got) < 5:
        log.notes.append("the meter curve of the image could not be tested: fewer than 5 steady rows")
    elif abs(ratio / (2 if twice else 1) - 1) > 0.05:
        log.problems.append(f"air mass is {fmt(ratio, 2)} times what the meter curve of the image gives: another curve was in the DME, so not this image" +
                            ("" if 0.525 < ratio < 1.905 or mode == 2048 else
                             ", for example one with a program in 2048 kg/h mode (the program of this image is set to 1024)" if mode else
                             ", or the meter runs in 2048 kg/h mode (the mode byte of this image cannot be read)"))
        return True
    else:
        log.held.append(f"meter voltage and air mass fit the curve of the image (ratio {fmt(ratio, 3)}, {len(got)} rows)" +
                        ("" if mode != 2048 else ": its program is set to 2048 kg/h, twice what the definition shows" if twice else
                         ", but its program is set to 2048 kg/h: the real air mass is twice the logged one"))
    return False


def check_pulse(state: State) -> bool:
    """Injection time against the fuel map of the image in closed loop; True when it does not fit."""
    log, ecu = state.log, state.ecu
    off: List[Tuple[float, float]] = []
    zero = 0
    for i in range(log.n) if ecu and "ti" in log else ():
        if not state.reason(i) and not state.open[1][i]:
            pulse = (log["ti"][i] - (log.added(1, i) if "add1" in log else 0)) / log.factor(1, i)
            base, cam = (ecu.at(log["load"][i], log["rpm"][i], *name) for name in (BASE, VANOS))
            if base <= 0:
                zero += 1
                continue
            off.append((pulse / base, pulse / (base + (cam if math.isfinite(cam) else 0))))
    if zero:
        log.problems.append(f"the fuel map of the image is 0 in {zero} closed loop rows: a wiped or damaged image")
    if len(off) < 5:
        return False
    ratio = min((median(v) for v in zip(*off)), key=lambda v: abs(v - 1))
    if not abs(ratio - 1) * 100 > state.args.th("map_diff"):
        if math.isfinite(ratio):
            idle = all(not on or r < state.args.th("overrun") for on, r in zip(state.run, log["rpm"]))
            log.held.append(f"injection time is {fmt(ratio, 2)} times the fuel map of the image x trims" +
                            (": idle only, where images of several families are alike, so this proves no image" if idle else ""))
        return False
    log.problems.append(f"injection time is {fmt(ratio, 2)} times the fuel map of the image x trims: another image was running, or the channel is wrong")
    return True


def throttle_facts(state: State) -> dict:
    """How far the throttle opens and whether it stands there; empty when it is not logged. The value must stand for three rows: one
    bad row is no throttle angle."""
    log = state.log
    seen = [v if on and math.isfinite(v) else -math.inf for v, on in zip(log["tps"], state.run)]
    peak = max(seen, default=-math.inf)
    if peak == -math.inf:
        return {}
    cuts = set(log.breaks)
    top = max((min(seen[i:i + 3]) for i in range(log.n - 2) if not cuts & {i + 1, i + 2}), default=-math.inf)
    top = top if top > -math.inf else peak
    there = [v >= top - 1 for v in seen]
    held = max(runs(there, log.breaks), key=lambda r: log.t[r[1] - 1] - log.t[r[0]])
    time, th = log.t[held[1] - 1] - log.t[held[0]], state.args.th
    short = ("" if top >= th("full_tps") and held[1] - held[0] >= 3 and time >= 0.5 else
             f"below {fmt(th('full_tps'))} %" if top < th("full_tps") else f"no plateau: it stands there for {fmt(time, 1)} s, 3 rows and 0.5 s are needed")
    narrow = "" if short or top * TPS_DEG >= th("wide") else f"it stands there, but below {fmt(th('wide'))} deg [assumed]"
    return {"max_percent": top, "max_deg": top * TPS_DEG, "rows": sum(there), "longest": time, "plateau": not short, "full": not (short or narrow),
            "why_not": short or narrow, "single_rows_to": peak if peak > top + 1 else None}


def opened(facts: dict) -> str:
    return f"{fmt(facts['max_percent'], 1)} % = {fmt(facts['max_deg'], 1)} deg" + (
        f" (single rows up to {fmt(facts['single_rows_to'], 1)} % do not count)" if facts["single_rows_to"] else "")


FULLY_OPEN = "a plateau there is the fully open plate [assumed: the sensor ends below 100 %]"


def full_throttle(state: State, out: Out) -> None:
    """Does the log reach full throttle, and what does the full load detection of the image make of it?"""
    log, ecu, facts = state.log, state.ecu, throttle_facts(state)
    if not facts:
        return
    stood = f", {facts['rows']} rows within 1 % of it, longest stretch {fmt(facts['longest'], 1)} s"
    out.add(f"this log reaches full throttle: {opened(facts)}, x {TPS_DEG}{stood}; {FULLY_OPEN}" if facts["full"] else
            f"no full throttle in this log: highest {opened(facts)}, x {TPS_DEG}{stood}; {facts['why_not']}")
    if ecu and ecu.table(*FULL_TPS):
        coolant, speed = (ecu.constant(name, default=NAN) for name in ("c_tco_min_fl", "c_vs_min_fl"))
        above = between = ready = open_question = 0
        for i in range(log.n):
            need = ecu.beside(log["rpm"][i], *FULL_TPS) if state.run[i] else []
            angle = log["tps"][i] * TPS_DEG
            if not need or not angle >= min(need):
                continue
            if angle < max(need):
                between += 1
                continue
            above += 1
            # below the coolant limit the road speed must be passed, above it the speed does not matter
            warm, fast = log["clt"][i] >= coolant, log["vs"][i] >= speed or speed == 0
            ready += warm or fast
            open_question += not (warm or fast) and math.isnan(log["clt"][i] + log["vs"][i] + coolant + speed)
        facts.update(above_table=above, between_points=between, coolant_or_speed_met=ready, coolant_or_speed_unknown=open_question)
        out.add(f"full load detection of the image: {above} running rows above the angle for their speed" + (
            f", {between} more only above one of the two breakpoints beside them" if between else "") + (
            f"; the other condition (coolant from {fmt(coolant)} C or road speed from {fmt(speed)} km/h) holds in {ready} of them" + (
                f", cannot be tested in {open_question}" if open_question else "") if above and math.isfinite(coolant + speed) else ""))
    out.data["throttle"] = facts


def cmd_show(log: Log, args) -> int:
    out = Out(log, args)
    keys = [k.strip() for k in args.channels.split(",")] if args.channels else [k for k in ("rpm", "load", "maf", "tps", "clt", "ti", "spark", "st1", "lt1", "st2", "lt2",
                                                                                           "o1", "o2", "wb") if k in log]
    bad = [k for k in keys if k not in log]
    if bad:
        raise LogError(f"not in this log: {', '.join(bad)}; there are {', '.join(log.cols)}")
    rows = [i for i in range(log.n) if args.start <= log.t[i] <= args.end]
    every = max(1, math.ceil(len(rows) / args.max_rows))
    out.table(["t", *keys], [[fmt(log.t[i], 1), *(fmt(log[k][i], 2) for k in keys)] for i in rows[::every]])
    out.data = {"table": [{"t": log.t[i], **{k: log[k][i] for k in keys}} for i in rows[::every]]}
    if every > 1:
        out.add(f"every row number {every} of {len(rows)}")
    return out.finish()


class Cells:
    """Rows sorted into the nearest breakpoint of a map, or of a plain grid without an image."""

    def __init__(self, log: Log, ecu: Optional[Ecu], names: Sequence[str]):
        t = ecu.table(*names) if ecu else None
        self.name = names[0] if t else ""
        self.x, self.y = (t[0], t[1]) if t else ([50.0 * k for k in range(1, 29)], [500.0 * k for k in range(1, 15)])
        self.log = log

    def beyond(self, i: int) -> bool:
        return self.log["load"][i] > self.x[-1] or self.log["rpm"][i] > self.y[-1]

    def of(self, i: int) -> Tuple[int, int]:
        load, rpm = self.log["load"][i], self.log["rpm"][i]
        return tuple(min(range(len(a)), key=lambda k: abs(a[k] - v)) for a, v in ((self.y, rpm), (self.x, load)))

    def label(self, cell: Tuple[int, int]) -> List[str]:
        r, c = cell
        return [*([str(r), str(c)] if self.name else []), fmt(self.y[r], 0), fmt(self.x[c], 0)]

    @property
    def header(self) -> List[str]:
        return [*(["row", "col"] if self.name else []), "rpm", "mg/stk"]

    def said(self) -> str:
        return (f"cells of {self.name}, nearest breakpoint" if self.name else "a plain grid of 500 rpm and 50 mg/stk; --def and --bin give the cells of the map")


def seconds(log: Log, rows: Sequence[int]) -> float:
    return sum(min(log.t[i] - log.t[i - 1], 2 * log.step) if i else log.step for i in rows)


def cmd_fuel(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state = State(log, args, ecu)
    out = Out(log, args, ecu)
    learning(state)
    source = args.source if args.source != "auto" else "wideband" if "wb" in log else "trims"
    if args.by == "maf" and "mafv" not in log:
        raise LogError("--by maf needs the meter voltage (mafv)")
    if source == "trims" and not any(k in log for k in ("st1", "st2", "lt1", "lt2")):
        raise LogError("no fuel trims in this log, and no wideband was named")
    grid = Cells(log, ecu, BASE)
    lam: Col = []
    target: Callable[[int], float] = lambda i: NAN
    if source == "wideband":
        lam = wideband(state, args)
        target, text = target_of(state, args)
        out.add(f"correction from the wideband ({log.source['wb']}); target {text}")
        scales(out, log, args)
    else:
        out.add("correction from the fuel trims")
    banks = (args.bank,) if args.bank else (1, 2)
    out.add(sign_line(log, source, banks))
    why: Counter = Counter()
    lone: Counter = Counter()
    lone_rows: List[Tuple[int, Dict[int, float]]] = []
    capped: Counter = Counter()
    cells: Dict[object, List[Tuple[int, Dict[int, float], float]]] = {}
    other_image = bool(ecu) and any([check_curve(state), check_pulse(state)])
    foreign = bool(grid.name) and args.by == "map" and other_image
    for i in range(log.n):
        reason = state.reason(i)
        key = None if reason else round(log["mafv"][i] * 10) if args.by == "maf" and math.isfinite(log["mafv"][i]) else grid.of(i) if args.by == "map" else None
        if not reason and key is None:
            reason = "no meter voltage"
        got: Dict[int, float] = {}
        if not reason and source == "trims":
            texts = []
            for b in banks:
                v, text = state.factor(b, i)
                texts += [text] if text else []
                if not text:
                    got[b] = v
            if len(got) < len(banks):
                reason = "; ".join(texts)
                lone.update(got.keys())
                lone_rows += [(i, got)] if got else []
                capped[key] += AT_LIMIT in reason
        elif not reason:
            reason, got = wideband_row(state, args, lam, target, i, banks)
        why[reason] += 1
        if reason:
            continue
        extra = mean(additive(log, b, i) for b in banks) if source == "trims" else NAN
        cells.setdefault(key, []).append((i, got, extra))
    used = why.pop("", 0)
    out.excluded(why, used)
    lame = max(lone, key=lone.get) if lone and not used else None       # the one bank left when the other one is dead
    if lame:
        b = lame
        out.withheld.append(f"only bank {b} has usable trims ({lone[b]} rows). One bank cannot correct a map that serves both; see it with --bank {b}" +
                            ("" if f"o{3 - b}" in log or f"lt{3 - b}" in log else ". A car with one front sensor: that bank is all there is"))
    if foreign:
        out.withheld.append("the log does not fit the image, so the cells may be those of another map. Without --def and --bin the result stands on a plain grid")
    records, table, small, compared, torn = [], [], 0, 0, False
    load_open = log.disputed and args.by == "map"
    if load_open:
        out.withheld.append("load and air mass disagree by a plain factor, so the load of each cell is open: --load log or --load maf")
    for key in sorted(cells):
        rows = [r[0] for r in cells[key]]
        if len(rows) < args.th("min_rows") or seconds(log, rows) < args.th("min_time" if source == "trims" else "min_pull"):
            small += 1
            continue
        per_bank = {b: mean(r[1][b] for r in cells[key]) for b in banks}
        values = [mean(r[1].values()) for r in cells[key]]
        extra = mean(r[2] for r in cells[key])
        apart = max(per_bank.values()) - min(per_bank.values())
        total = mean(values) + (extra if math.isfinite(extra) else 0)
        by_part: Dict[int, Col] = {}
        for i, value in zip(rows, values):
            by_part.setdefault(bisect.bisect_right(log.joins, i), []).append(value)
        parts = [mean(v) for v in by_part.values() if len(v) >= args.th("min_rows")]
        compared += len(parts) > 1
        faults = [text for bad, text in (
            (apart > args.th("bank_diff"), f"the banks are {fmt(apart, 1)} % apart, a fault of one bank and not of the map"),
            (len(parts) > 1 and max(parts) - min(parts) > args.th("join_diff"),
             f"the joined recordings give {' and '.join(plus(v) for v in parts)} %: another calibration or fault between them, split the file"),
            (capped[key] > 0.1 * len(rows), f"the controller was at its limit in {capped[key]} more rows, so the mean of the rest is too small")) if bad]
        torn |= apart > args.th("bank_diff") or len(parts) > 1 and max(parts) - min(parts) > args.th("join_diff")
        ok = not (faults or foreign or load_open)
        place = {"volts": key / 10} if args.by == "maf" else {**({"row": key[0], "col": key[1]} if grid.name else {}), "rpm": grid.y[key[0]], "load": grid.x[key[1]]}
        records.append({**place, "rows": len(rows), "seconds": seconds(log, rows), **{f"bank{b}": v for b, v in per_bank.items()}, "additive": extra,
                        "spread": spread(values), "correction": total if ok else None})
        table.append([*([fmt(key / 10, 1)] if args.by == "maf" else grid.label(key)), str(len(rows)), *(plus(v) for v in per_bank.values()),
                      *([plus(extra)] if source == "trims" else []), fmt(spread(values), 1), plus(total) if ok else "withheld"])
        out.withheld += [f"cell {', '.join(f'{k} {fmt(v)}' for k, v in place.items())}: {text}" for text in faults]
    out.data.update(source=source, map=grid.name, banks=list(banks), cells=records, small_cells=small)
    if table:
        out.add("per 0.1 V of meter voltage" if args.by == "maf" else grid.said())
        out.table([*(["volts"] if args.by == "maf" else grid.header), "rows", *(f"bank {b} %" for b in banks), *(["additive %"] if source == "trims" else []), "spread",
                   "correction %"], table)
    if small:
        out.add(f"{small} cells with too few rows are not shown ({sum(len(v) for v in cells.values()) - sum(r['rows'] for r in records)} rows)")
    if not table and not out.withheld:
        out.withheld.append(f"no cell has {fmt(args.th('min_rows'))} usable rows: repeat the pull or the steady state, or log fewer channels" if used
                            else "no usable row is left, see the reasons above" + hint(state, source, why))
    everything = [(r[0], mean(r[1].values())) for v in cells.values() for r in v]
    sweep = [i for i, _ in everything if state.sweeping[i]]
    if sweep:
        rate = median(abs(log["rpm"][i] - log["rpm"][i - 1]) / (log.t[i] - log.t[i - 1]) for i in sweep if i and log.t[i] > log.t[i - 1])
        out.data["moving_rpm_rows"] = len(sweep)
        out.add(f"{len(sweep)} of {used} used rows come from a moving engine speed (a pull, about {fmt(rate, 0)} rpm/s): within one row the engine moves "
                f"{fmt(rate * log.step, 0)} rpm" + (f", and {fmt(rate * args.delay, 0)} rpm until the gas is measured (--delay {fmt(args.delay)}, allowed for)" if source == "wideband" else ""))
    seen = everything if records else [(i, got[lame]) for i, got in lone_rows if lame in got]
    apart = abs(mean(r[1][1] for v in cells.values() for r in v) - mean(r[1][2] for v in cells.values() for r in v)) if records and len(banks) > 1 else 0.0
    at = spots_of(log, grid, seen, args.th("min_rows")) if seen and "mafv" in log else {}
    found = decide(grid, at, args) if at else None
    extra = source == "trims" and any(abs(additive(log, b, i)) >= 0.05 for i, _ in seen for b in ((lame,) if lame else banks))
    follows = say_trend(state, out, grid, seen, at, found, args, args.bank or lame, extra) if at and not torn and apart <= args.th("bank_diff") else set()
    if found and records:
        explain(out, found, grid, follows)
        open_at = sorted({v for v, _ in [*found.lonely, *found.alone, *found.unsettled, *((v, e) for v, e, _ in found.curve if found.rival and abs(e) >= args.th("split"))]} - set(found.not_curve))
        for bad, text in ((found.not_curve, "map cells are wrong"), (open_at, "the error is not proven voltage by voltage" if follows else "curve or map cells is undecided")) if args.by == "maf" else ():
            if bad:
                log.problems.append(f"{text} at {', '.join(fmt(v, 2) for v in bad[:8])}{' and more' if len(bad) > 8 else ''} V: do not put the numbers of these voltages into the meter curve")
        if ecu and (found.meter or found.rival):
            doubts = [text for bad, text in (
                (found.rival, f"the error fits the {RIVALS.get(found.rival)} as well as the meter voltage"),
                (args.bank, "one bank alone does not show an error of the meter"),
                (other_image, "the log does not fit the image"),
                (log.disputed, "load and air mass disagree"),
                (apart > args.th("bank_diff"), "the banks disagree"),
                (any(n > 0.1 * len(cells.get(key, ())) for key, n in capped.items()), "the controller was at its limit, so part of the error is not seen"),
                (log.joins and not compared, "the joined recordings share no cell"),
                (out.withheld, "a part of the result above is withheld")) if bad]
            if doubts:
                out.withheld.append("start values for the meter curve: " + "; ".join(doubts))
            else:
                curve_start(state, out, found.curve, args)
    if log.joins and table:
        (log.notes if compared else log.problems).append(
            f"{len(log.joins) + 1} joined recordings" + (f" agree in {compared} common cells" if compared and not any("joined" in w for w in out.withheld) else
                                                         ": see the withheld cells" if compared else " share no cell: whether they belong together cannot be seen"))
    if source == "trims" and "evap" in log:
        open_rows = sum(log["evap"][r[0]] > 5 for v in cells.values() for r in v)
        if open_rows:
            log.notes.append(f"tank vent open in {open_rows} of {used} used rows: its vapour is in the trims, compare with a drive with the hose clamped")
    beyond = sum(grid.beyond(i) for i, _ in everything) if args.by == "map" else 0
    fuel_notes(state, out, records, source, args, beyond)
    return out.finish()


def learning(state: State) -> None:
    """A long trim that never changes over a log with closed loop."""
    log = state.log
    for bank in (1, 2):
        seen = {v for v in log[f"lt{bank}"] if math.isfinite(v)}
        rows = [i for i in range(log.n) if state.run[i] and not state.open[bank][i] and not state.over[i]]
        if not log.total[bank] and len(seen) == 1 and len(rows) > 4 and seconds(log, rows) >= 10:
            log.notes.append(f"long trim {bank} stands at exactly {plus(seen.pop(), 2)} % over {fmt(seconds(log, rows), 0)} s of closed loop: no learning seen in this log. That does not prove it is switched off")


def sign_line(log: Log, source: str, banks: Sequence[int]) -> str:
    """What a positive number means and which trims are in it."""
    if source == "trims":
        held = "is in the number (the logged total factor holds it)" if all(log.total[b] for b in banks) else "is in the number (short + long)"
        text = "the DME adds fuel to its map"
    else:
        held = ("is in the number (it still acts in open loop)" if all(f"lt{b}" in log for b in banks) else "is not logged for every bank: what it adds is missing from the number")
        text = "leaner than the target, the map needs more fuel"
    return f"positive = {text}; factor for the map = 1 + correction / 100. The long trim {held}"


def scales(out: Out, log: Log, args) -> None:
    """Which stoichiometric AFR was assumed, and what another one does to the result."""
    gauge = (args.wb_unit or log.wb_unit) == "AFR"
    if args.target:
        value = float(re.match(r"\s*([\d.]+)", args.target).group(1))       # target_of has checked it
        target = value > 5
    else:
        target = "target" in log and log.target_unit == "AFR"
    if not gauge and not target:
        return
    out.data["stoich"] = args.stoich
    text = f"AFR is converted with {fmt(args.stoich)} for lambda 1 [assumed, --stoich]: it must be the number the gauge itself uses, whatever the fuel is. "
    if gauge and target:
        out.add(text + "Gauge and target are both AFR, so a wrong number cancels out, if both are on the same scale")
    else:
        other = 14.1 if abs(args.stoich - 14.1) > 0.05 else 14.7
        change = ((args.stoich / other if gauge else other / args.stoich) - 1) * 100
        out.add(text + f"With {fmt(other)} (E10 14.1, petrol 14.7) every factor 1 + correction would be {plus(change)} % different")


class Spot(NamedTuple):
    """One map cell at one step of the meter voltage."""
    cell: Tuple[int, int]
    speed: int                      # equal for cells that were held at nearly the same rpm
    volts: float
    error: float
    rpm: float
    load: float


@dataclass
class Verdict:
    """What decide() found; every number in % and V."""
    seen: int = 0                   # steps of 0.1 V, and how many of them were held at two speeds
    shared: int = 0
    curve: List[Tuple[float, float, int]] = field(default_factory=list)     # (volts, error, speeds) of every decided voltage
    factor: Optional[float] = None  # the same error at every decided voltage
    meter: List[dict] = field(default_factory=list)
    cells: List[dict] = field(default_factory=list)
    blocks: List[dict] = field(default_factory=list)
    lonely: List[Tuple[float, float]] = field(default_factory=list)         # two speeds agree, nothing beside confirms it
    alone: List[Tuple[float, float]] = field(default_factory=list)          # one speed only
    unsettled: List[Tuple[float, Col]] = field(default_factory=list)        # the speeds disagree
    not_curve: List[float] = field(default_factory=list)                    # voltages whose error is one of map cells
    rival: str = ""                 # "rpm" or "load" when it explains the errors of the curve as well as the voltage does; then
    either: List[dict] = field(default_factory=list)                        # the ranges stand here and not in meter

    @property
    def kind(self) -> Optional[str]:
        """'meter', 'map', 'both' or None."""
        curve, cells = bool(self.meter), bool(self.cells or self.blocks)
        return "both" if curve and cells else "meter" if curve else "map" if cells else None


def speeds(spots: Iterable[Spot]) -> int:
    return len({s.speed for s in spots})


def spots_of(log: Log, grid: Cells, rows: Sequence[Tuple[int, float]], least: float) -> Dict[int, List[Spot]]:
    """The means per 0.1 V and map cell. Two rows of the map are two speeds only when half their distance lies between the rpm:
    one speed in the middle between two rows falls into both."""
    seen: Dict[int, Dict[Tuple[int, int], List[Tuple[float, float, float, float]]]] = {}
    for i, value in rows:
        volts = log["mafv"][i]
        if math.isfinite(volts):
            seen.setdefault(round(volts * 10), {}).setdefault(grid.of(i), []).append((log["rpm"][i], volts, value, log["load"][i]))
    out = {}
    for k in sorted(seen):
        found = sorted((mean(p[0] for p in v), c, *(mean(p[n] for p in v) for n in (1, 2, 3))) for c, v in seen[k].items() if len(v) >= least)
        spots, first, speed = [], None, 0
        for rpm, cell, volts, error, load in found:
            if first is None:
                first = (rpm, cell[0])
            elif cell[0] != first[1] and rpm - first[0] >= abs(grid.y[cell[0]] - grid.y[first[1]]) / 2:
                first, speed = (rpm, cell[0]), speed + 1
            spots.append(Spot(cell, speed, volts, error, rpm, load))
        if spots:
            out[k] = spots
    return out


def between(levels: Dict[int, float], volts: Dict[int, float], k: int, near: float) -> Tuple[Optional[int], Optional[int], float]:
    """(decided voltage below, above, error interpolated between them) of voltage k; NaN when one side has none near enough."""
    low = max((j for j in levels if j < k and volts[k] - volts[j] <= near), default=None)
    high = min((j for j in levels if j > k and volts[j] - volts[k] <= near), default=None)
    if low is None or high is None:
        return low, high, NAN
    return low, high, levels[low] + (levels[high] - levels[low]) * (volts[k] - volts[low]) / (volts[high] - volts[low])


def steepest(levels: Dict[int, float], volts: Dict[int, float], k: int, near: float) -> float:
    """The largest change of the error per volt from voltage k to those beside it."""
    return max((abs(levels[j] - levels[k]) / abs(volts[j] - volts[k]) for j in levels if j != k and abs(volts[j] - volts[k]) <= near), default=0.0)


def shared_error(spots: Sequence[Spot], limit: float) -> List[Spot]:
    """The largest group of speeds that agree at one voltage; empty without a majority of at least two."""
    spots, best, a = sorted(spots, key=lambda s: s.error), [], 0
    for b in range(len(spots)):
        while spots[b].error - spots[a].error > limit:
            a += 1
        if speeds(spots[a:b + 1]) > speeds(best):
            best = spots[a:b + 1]
    inside = {s.speed for s in best}
    return best if len(inside) > max(1, len({s.speed for s in spots} - inside)) else []


def weak_support(at: Dict[int, List[Spot]], volts: Dict[int, float], agreed: Dict[int, List[Spot]], torn: Iterable[int], curve: Dict[int, Tuple[float, int]],
                 limit: float, beside: float) -> Tuple[Set[int], Set[int]]:
    """Voltages whose error only two speeds show and nothing beside them confirms: (more likely a block of map cells, open).
    A sensor curve is smooth: its error does not stand at one voltage alone. Two neighbouring rows of the map that are wrong by one
    amount give such a voltage, or a few in a row, beside which the speeds disagree."""
    weak = {k: e for k, (e, n) in curve.items() if n == 2 and abs(e) >= limit}
    weak.update({k: mean(s.error for s in agreed[k]) for k in torn if speeds(agreed[k]) == 2})
    hit = {k: [s for s in at[k] if abs(s.error - weak[k]) <= limit] for k in weak}
    near = {k: [j for j in at if j != k and abs(volts[j] - volts[k]) <= beside and speeds(at[j]) > 1] for k in weak}

    middle = {k: mean(s.error for s in spots) for k, spots in at.items()}

    def alike(a: float, b: float) -> bool:
        return a * b > 0 and abs(b) >= limit and abs(a - b) <= max(limit, max(abs(a), abs(b)) / 2)

    def disagree(j: int) -> Tuple[bool, bool]:
        """(more than the slope of the errors around j explains, at all): on a flank two speeds 0.05 V apart differ on a right map too."""
        slope = steepest(middle, volts, j, beside)
        apart = [(abs(p.error - q.error), abs(p.volts - q.volts)) for p in at[j] for q in at[j]]
        return any(e - slope * v >= limit for e, v in apart), any(e >= limit for e, _ in apart)

    def smooth_step(k: int, j: int) -> bool:
        return abs(middle[j] - weak[k]) < limit

    def same_side(k: int, j: int) -> bool:
        """Every speed of voltage j is off in the direction of voltage k."""
        return all(s.error * weak[k] > 0 and abs(s.error) >= limit for s in at[j])

    block, open_ = set(), set()
    left = set(weak)
    while left:
        chain, new = set(), {left.pop()}
        while new:                      # weak voltages that hold each other up
            chain |= new
            new = {j for k in new for j in near[k] if j in left and alike(weak[k], weak[j])}
            left -= new
        around = {j for k in chain for j in near[k]} - chain
        # confirmed by an error of about its size beside it, or as the flank of a larger one
        if any(j in curve and weak[k] * curve[j][0] > 0 and (alike(weak[k], curve[j][0]) or abs(curve[j][0]) > abs(weak[k])) for k in chain for j in near[k] if j in around):
            continue
        rows = {s.cell[0] for k in chain for s in hit[k]}
        doubt = {j: disagree(j) for j in around}
        split = any(real for real, _ in doubt.values())
        flank = any(not real and (some or smooth_step(k, j) or same_side(k, j)) for k in chain for j, (real, some) in doubt.items())
        pair = max(rows) - min(rows) == 1
        if pair and (split or len(chain) == 1 and around and not flank):
            block |= chain
        elif len(chain) == 1 or all(k in torn for k in chain):
            open_ |= chain
    return block, open_


def line_slope(points: Sequence[Tuple[float, float]]) -> float:
    """Slope of the least squares line."""
    x, y = mean(p[0] for p in points), mean(p[1] for p in points)
    width = sum((p[0] - x) ** 2 for p in points)
    return sum((p[0] - x) * (p[1] - y) for p in points) / width if width else 0.0


def left_over(shared: Iterable[Sequence[Spot]], axis: str, slope: float) -> Col:
    """Differences between the speeds of each voltage that the slope over this axis (a field of Spot) leaves."""
    return [abs((p.error - q.error) - slope * (getattr(p, axis) - getattr(q, axis))) for spots in shared for p in spots for q in spots]


def rival_of(shared: Sequence[Sequence[Spot]], every: Sequence[Spot], least: float) -> str:
    """"rpm" or "load" when a line over it leaves no larger differences at the shared voltages than one over the voltage, and explains at
    least that % of the variation of all errors; else empty. With speeds near each other a wrong map looks like a wrong curve."""
    middle = mean(s.error for s in every)
    total = sum((s.error - middle) ** 2 for s in every)
    apart = {}
    for axis in ("volts", "rpm", "load"):
        slope, centre = line_slope([(getattr(s, axis), s.error) for s in every]), mean(getattr(s, axis) for s in every)
        rest = sum((s.error - middle - slope * (getattr(s, axis) - centre)) ** 2 for s in every)
        if axis == "volts" or total and 1 - rest / total >= least / 100:
            apart[axis] = mean(left_over(shared, axis, slope))
    best = min(apart, key=lambda axis: (apart[axis], axis == "volts"))
    return "" if best == "volts" else best


def decide(grid: Cells, at: Dict[int, List[Spot]], args) -> Optional[Verdict]:
    """Is an error one of the meter curve or of map cells? Decided at each meter voltage: a wrong curve hits every speed there, a wrong
    map cell differs from the other speeds. at: from spots_of(). None when there is nothing to separate."""
    limit, near = args.th("split"), args.th("curve_gap")
    every = [s.error for spots in at.values() for s in spots]
    if len(every) < 2 or max(every) - min(every) < limit:
        return None                     # the same everywhere: a factor, neither of the two
    shared = [k for k in at if speeds(at[k]) > 1]
    if not shared:
        return Verdict(seen=len(at))
    volts = {k: mean(s.volts for s in spots) for k, spots in at.items()}
    agreed = {k: shared_error(at[k], limit) for k in shared}
    # speeds that agree on an error while another one is right: two wrong cells, or a wrong curve and a cell that hides it
    torn = {k for k in shared if agreed[k] and abs(mean(s.error for s in agreed[k])) >= limit and any(abs(s.error) < limit and s not in agreed[k] for s in at[k])}

    def settle(doubted: Set[int]) -> Tuple[Dict[int, Tuple[float, int]], Dict[int, float]]:
        """(error of the curve and number of speeds that show it, the error against which the cells are judged) per decided voltage."""
        curve = {k: (mean(s.error for s in agreed[k]), speeds(agreed[k])) for k in shared if agreed[k] and k not in torn and k not in doubted}
        base = {k: v[0] for k, v in curve.items()}
        before = -1
        while len(base) > before:       # a tie goes to the speeds that continue the decided voltages beside it
            before = len(base)
            for k in [k for k in shared if k not in base and k not in doubted]:
                low, high, value = between(base, volts, k, near)
                right = any(abs(s.error) < limit for s in at[k])
                if math.isnan(value):
                    side = base[high if low is None else low] if low is not None or high is not None else NAN
                    if math.isfinite(side) and not (right and abs(side) >= limit):
                        value = side
                    elif math.isnan(side) and k not in torn:
                        value = 0.0     # one speed is right
                fits = [s for s in at[k] if abs(s.error - value) < limit]
                if fits:
                    base[k] = mean(s.error for s in fits)
                    if speeds(fits) > 1:
                        curve[k] = (base[k], speeds(fits))
        return curve, base

    blocks: Set[int] = set()
    lonely: Set[int] = set()
    shown: Dict[int, List[Spot]] = {}   # the speeds behind a voltage in blocks or lonely
    while True:
        curve, base = settle(blocks | lonely)
        block, open_ = weak_support(at, volts, agreed, [k for k in torn if k not in base and k not in blocks | lonely], curve, limit, args.th("support"))
        if not block | open_:
            break
        # settle() may have put a voltage into the curve by those beside it, without speeds that agree by themselves
        shown.update({k: agreed[k] or [s for s in at[k] if abs(s.error - curve[k][0]) <= limit] for k in block | open_})
        blocks |= block
        lonely |= open_
    decided = {k: v[0] for k, v in curve.items()}
    for k in blocks:                    # against the curve as the voltages beside it show it
        value = between(decided, volts, k, near)[2]
        base[k] = 0.0 if math.isnan(value) else value

    off: Dict[Tuple[int, int], Dict[int, float]] = {}
    sound: Counter = Counter()
    steep: Set[int] = set()             # a difference that only the change towards undecided voltages explains
    means = {k: mean(s.error for s in spots) for k, spots in at.items()}
    for k, level_there in base.items():
        slope, slope_all = steepest(base, volts, k, near), steepest(means, volts, k, args.th("support"))
        fitting = [s.volts for s in at[k] if abs(s.error - level_there) < limit] or [volts[k]]
        for s in at[k]:
            rest = ((1 + s.error / 100) / (1 + level_there / 100) - 1) * 100
            if abs(rest) < limit:
                sound[s.cell] += 1
            elif abs(rest) - slope * abs(s.volts - mean(fitting)) >= limit:     # on a flank of the curve other volts are another error
                if abs(rest) - slope_all * abs(s.volts - mean(fitting)) >= limit:
                    off.setdefault(s.cell, {})[k] = rest
                else:
                    steep.add(k)
    wrong = {c: v for c, v in off.items() if len(v) > sound[c]}

    out = Verdict(seen=len(at), shared=len(shared), lonely=[(volts[k], mean(s.error for s in shown[k])) for k in sorted(lonely)])
    middle = median(decided.values())
    if len(decided) > 2 and abs(middle) >= limit > max(abs(v - middle) for v in decided.values()):
        out.factor = middle
    else:
        out.curve = [(volts[k], *curve[k]) for k in sorted(curve)]
        out.meter = curve_ranges(out.curve, limit, near)
        sound_at = {k: [s for s in spots if s.cell not in wrong] for k, spots in at.items() if k not in blocks}
        both = [sound_at[k] for k in curve if speeds(sound_at[k]) > 1]
        out.rival = rival_of(both, [s for spots in sound_at.values() for s in spots], args.th("rival")) if out.meter and both else ""
        if out.rival:
            out.meter, out.either = [], out.meter
    out.cells = [{**({"row": c[0], "col": c[1]} if grid.name else {}), "rpm": grid.y[c[0]], "load": grid.x[c[1]], "error": mean(v.values()), "low": min(v.values()), "high": max(v.values()),
                  "volts": [volts[k] for k in v], "only_in_block": blocks.issuperset(v)} for c, v in sorted(wrong.items())]
    out.blocks = map_blocks({k: shown[k] for k in sorted(blocks)}, volts, grid, near)
    # what a known wrong cell explains at a voltage of one speed is not open any more
    known = {c: mean(v.values()) for c, v in wrong.items()}
    out.alone = [(volts[k], s.error) for k in at if k not in shared for s in at[k] if abs(((1 + s.error / 100) / (1 + known.get(s.cell, 0.0) / 100) - 1) * 100) >= limit]
    out.unsettled = [(volts[k], [s.error for s in at[k]]) for k in shared if k not in blocks | lonely and (k not in base or k in steep or any(k in v for c, v in off.items() if c not in wrong))]
    out.not_curve = sorted(volts[k] for k in blocks | {k for v in wrong.values() for k in v})
    return out


def curve_ranges(curve: Sequence[Tuple[float, float, int]], limit: float, near: float) -> List[dict]:
    """Decided voltages side by side with an error of one sign."""
    out, last = [], None
    for v, e, n in curve:
        if abs(e) < limit:
            last = None
            continue
        if last and v - last["to"] <= near and e * last["low"] > 0:
            last.update(to=v, low=min(last["low"], e), high=max(last["high"], e), voltages=last["voltages"] + 1, speeds=min(last["speeds"], n))
        else:
            last = {"from": v, "to": v, "low": e, "high": e, "voltages": 1, "speeds": n}
            out.append(last)
    return out


def map_blocks(found: Dict[int, List[Spot]], volts: Dict[int, float], grid: Cells, near: float) -> List[dict]:
    """Voltages of the same two rows side by side are one block."""
    parts: List[Tuple[List[int], Set[Tuple[int, int]], Col]] = []
    for k, spots in found.items():
        cells = {s.cell for s in spots}
        if parts and volts[k] - volts[parts[-1][0][-1]] <= near and {c[0] for c in parts[-1][1]} == {c[0] for c in cells}:
            parts[-1][0].append(k)
            parts[-1][1].update(cells)
            parts[-1][2].extend(s.error for s in spots)
        else:
            parts.append(([k], cells, [s.error for s in spots]))
    return [{"from": volts[at[0]], "to": volts[at[-1]], "error": mean(errors), "rpm": sorted({grid.y[c[0]] for c in cells}), "load": sorted({grid.x[c[1]] for c in cells}),
             "cells": [{"row": c[0], "col": c[1]} for c in sorted(cells)] if grid.name else []} for at, cells, errors in parts]


def trend(at: Dict[int, List[Spot]], args) -> Optional[dict]:
    """The error over the whole range of the meter voltage, when it follows that alone: it changes steadily, and every voltage that was
    held at several speeds shows one error at all of them. None when anything contradicts, or when engine speed or load explains the
    voltages held at several speeds as well."""
    limit = args.th("split")
    points = [(mean(s.volts for s in spots), mean(s.error for s in spots)) for spots in at.values()]
    shared = [spots for spots in at.values() if speeds(spots) > 1]
    if len(points) < 4 or len(shared) < 2:
        return None
    x, y, slope = mean(v for v, _ in points), mean(e for _, e in points), line_slope(points)
    rise = slope * (points[-1][0] - points[0][0])
    top, back = -math.inf, 0.0          # how far the error goes against its direction
    for _, e in points:
        top = max(top, math.copysign(1, slope) * e)
        back = max(back, top - math.copysign(1, slope) * e)

    apart = max(left_over(shared, "volts", slope))
    held = [mean(s.error for s in spots) for spots in shared]
    if (abs(rise) < limit or max(held) - min(held) < limit or apart > limit or back > limit
            or max(abs(e - y - slope * (v - x)) for v, e in points) > max(limit, abs(rise) / 4)):
        return None
    every = [s for spots in at.values() for s in spots]
    if any(max(left_over(shared, axis, line_slope([(getattr(s, axis), s.error) for s in every]))) <= apart for axis in ("rpm", "load")):
        return None
    return {"from_volts": points[0][0], "to_volts": points[-1][0], "from": points[0][1], "to": points[-1][1], "voltages": len(points), "at_two_speeds": len(shared), "apart": apart}


def say_trend(state: State, out: Out, grid: Cells, rows: Sequence[Tuple[int, float]], at: Dict[int, List[Spot]], found: Optional[Verdict], args,
              bank: Optional[int], extra: bool) -> Set[int]:
    """The sentence for the whole log; idle is left out when only it does not follow. at, found: spots_of() and decide() of these rows;
    bank: the only one with usable trims; extra: there is an additive part. Returns the steps of 0.1 V the sentence stands on, empty
    without one."""
    def follows(at: Dict[int, List[Spot]], verdict: Callable[[], Optional[Verdict]]) -> Optional[dict]:
        r = trend(at, args)
        found = verdict() if r else None
        return None if found and (found.cells or found.blocks or found.rival) else r

    r, no_idle = follows(at, lambda: found), False
    if not r:
        driving = [(i, v) for i, v in rows if not state.at_idle(i)]
        if len(driving) == len(rows):
            return set()
        at, no_idle = spots_of(state.log, grid, driving, args.th("min_rows")), True
        r = follows(at, lambda: decide(grid, at, args))
    if not r:
        return set()
    out.data["follows_voltage"] = {**r, "idle_left_out": no_idle, "bank": bank, "without_additive": extra}
    out.add(f"meter curve or map cells? The error follows the meter voltage: from {plus(r['from'])} % at {fmt(r['from_volts'], 2)} V to {plus(r['to'])} % at {fmt(r['to_volts'], 2)} V over {r['voltages']} voltages"
            + (", without the additive part" if extra else "")
            + f". {r['at_two_speeds']} of them were held at two speeds or more, which differ by {fmt(r['apart'], 1)} % at most beyond the change with voltage: nothing seen contradicts it"
            + ("; idle does not follow and is left out" if no_idle else "") + (f". Only bank {bank} supports it" if bank else "")
            + ". So check the air meter, the intake path and the fuel pressure before any map cell")
    return set(at)


RIVALS = {"rpm": "engine speed", "load": "load"}


def explain(out: Out, found: Verdict, grid: Cells, follows: Set[int]) -> None:
    """Prints a verdict and puts it into the JSON. follows: the steps of 0.1 V whose error the sentence of say_trend() explains."""
    if not found.shared:            # then there is no trend either
        out.add("meter curve or map cells? The log cannot separate them: no meter voltage was held at two speeds. Hold the same voltage at another speed")
        return

    def list_of(items: Sequence[Tuple[float, object]], n: int = 8) -> str:
        texts = [f"{fmt(v, 2)} V ({' / '.join(map(plus, e)) if isinstance(e, list) else plus(e)} %)" for v, e in items]
        return ", ".join(texts[:n]) + (f" and {len(texts) - n} more" if len(texts) > n else "")

    unproven = sorted({v for v, _ in [*found.alone, *found.lonely, *found.unsettled] if round(v * 10) in follows})
    alone, lonely, unsettled = ([x for x in some if x[0] not in unproven] for some in (found.alone, found.lonely, found.unsettled))
    out.data["meter_or_map"] = {
        "fits": found.kind, "factor": found.factor, "meter": found.meter, "map": found.cells, "map_block": found.blocks,
        "fits_as_well": found.rival or None, "curve_or_map": found.either, "unconfirmed": [{"volts": v, "error": e} for v, e in found.lonely], "one_speed": [{"volts": v, "error": e} for v, e in found.alone],
        "undecided": [{"volts": v, "errors": e} for v, e in unsettled]}
    out.add(f"{'proven voltage by voltage' if follows else 'meter curve or map cells? Decided at each meter voltage'}; {found.shared} of {found.seen} were held at two speeds or more:")
    lines = []
    if found.factor is not None:
        lines.append(f"a factor: {plus(found.factor)} % at all decided voltages. Look at fuel pressure, injectors and the scale of the meter, not at single points of the curve")
    for r in found.meter or found.either:
        place = f"{fmt(r['from'], 2)} V" if r["voltages"] == 1 else f"{fmt(r['from'], 2)} to {fmt(r['to'], 2)} V"
        lines.append(f"{'open, curve or map' if found.rival else 'meter curve'}, {place}: {plus(r['low'])}{' to ' + plus(r['high']) if r['high'] - r['low'] >= 0.1 else ''} %, the same at {r['speeds']} speeds"
                     + (" or more" if r["voltages"] > 1 else "") + (". Two speeds are weak support: two map cells wrong by the same amount look like this" if r["speeds"] == 2 and not found.rival else ""))
    if found.rival:
        lines.append(f"there the error fits the {RIVALS[found.rival]} as well as the voltage, so it can be the map as well as the curve. Hold the same voltage at clearly different speeds, far more apart than here")
    for r in found.blocks:
        lines.append(f"map block more likely than the curve, {fmt(r['from'], 2)}{' to ' + fmt(r['to'], 2) if r['to'] > r['from'] else ''} V: {' and '.join(fmt(v, 0) for v in r['rpm'])} rpm, "
                     f"{fmt(r['load'][0], 0)}{' to ' + fmt(r['load'][-1], 0) if len(r['load']) > 1 else ''} mg/stk, {plus(r['error'])} %. Only these two neighbouring rows show it, "
                     "and the voltages beside it do not confirm it as a smooth curve would")
    named = [r for r in found.cells if not r["only_in_block"]]      # the others stand in the lines above
    for r in named[:12]:
        lines.append(f"map cell {'r%d c%d, ' % (r['row'], r['col']) if grid.name else ''}{fmt(r['rpm'], 0)} rpm, {fmt(r['load'], 0)} mg/stk: {plus(r['error'])} % against the other speeds at "
                     + ", ".join(fmt(v, 2) for v in r["volts"][:4]) + " V")
    if len(named) > 12:
        lines.append(f"... {len(named) - 12} more map cells (--json)")
    if unproven:
        lines.append(f"{len(unproven)} voltages from {fmt(unproven[0], 2)} to {fmt(unproven[-1], 2)} V are not proven by themselves (one speed, or two that nothing beside them confirms)")
    if alone:
        lines.append(f"undecided, seen at one speed only: {list_of(alone, 10)}. Hold these voltages at another speed")
    if unsettled:
        lines.append(f"undecided, the speeds disagree and none stands out: {list_of(unsettled)}")
    if lonely:
        lines.append(f"undecided, two speeds agree and no voltage beside them confirms it: {list_of(lonely)}. Log the voltages beside it, or a third speed")
    for text in lines or ["no error of the curve or of a cell at these voltages"]:
        out.add("  " + text)


def curve_start(state: State, out: Out, curve: Sequence[Tuple[float, float, int]], args) -> None:
    """Start values for the meter curve of the image between the decided voltages."""
    ecu, limit = state.ecu, args.th("split")
    item, old = ecu.curve()
    if not item:
        out.add("no start values: the definition has no meter curve of 256 points")
        return
    new, cells = list(old), []
    for (v0, e0, n0), (v1, e1, n1) in zip(curve, curve[1:]):
        if v1 - v0 > args.th("curve_gap") or max(abs(e0), abs(e1)) < limit:
            continue
        for k in range(math.ceil(v0 / VOLTS_PER_CELL), min(math.floor(v1 / VOLTS_PER_CELL), 255) + 1):
            if new[k] == old[k]:
                change = e0 + (e1 - e0) * (k * VOLTS_PER_CELL - v0) / (v1 - v0)
                new[k] = old[k] * (1 + change / 100)
                cells.append({"row": k // item.cols, "col": k % item.cols, "volts": k * VOLTS_PER_CELL, "old": old[k], "value": round(new[k], 3), "support": min(n0, n1)})
    if not cells:
        out.add(f"no start values for the curve: they need two decided voltages not more than {fmt(args.th('curve_gap'))} V apart")
        return
    change = {"changes": [{"name": item.name, "cells": [{k: c[k] for k in ("row", "col", "value")} for c in cells]}]}
    falls = [k * VOLTS_PER_CELL for k in range(1, 256) if new[k] < new[k - 1] and old[k] >= old[k - 1]]
    out.data["curve_start"] = {"item": item.name, "cells": cells, "falls_at": falls, **({} if falls else change)}
    out.add(f"\nstart values for the active meter curve \"{item.name}\", kg/h as the definition shows it" + (" (the program runs in 2048 kg/h mode: twice that)" if ecu.image.maf_scale == 2048 else "")
            + "; interpolated between the decided voltages, nothing outside them; support = speeds that show it, 2 is weak:")
    out.table(["row", "col", "volts", "old", "new", "%", "support"], [[str(c["row"]), str(c["col"]), fmt(c["volts"], 3), fmt(c["old"], 2), fmt(c["value"], 2), plus((c["value"] / c["old"] - 1) * 100) if c["old"] else "-",
                                                                     f"{c['support']} weak" if c["support"] == 2 else str(c["support"])]
                                                          for c in cells])
    if falls:
        out.withheld.append(f"the line for ms41_bin.py apply: with these values the curve falls at {', '.join(fmt(v, 2) for v in falls[:8])}{' and more' if len(falls) > 8 else ''} V, "
                            "a meter curve must rise. Measure more voltages there, or smooth it by hand")
    else:
        out.add("for a changes file of ms41_bin.py apply:\n" + json.dumps(change))
    ends = [f"{fmt(v, 2)} V ({plus(e)} %)" for v, e, _ in curve if abs(e) >= limit and not (any(0 < w - v <= args.th("curve_gap") for w, _, _ in curve)
                                                                                         and any(0 < v - w <= args.th("curve_gap") for w, _, _ in curve))]
    if ends:
        out.add(f"the error does not end inside the measured range: at {', '.join(ends)} the new curve steps back to the old one. Measure beyond, or blend by hand")
    out.add("Order: 1. the curve, 2. a new log, 3. the map. The cell corrections of this log hold the error of the curve too, and a changed curve moves the load, so other cells are read")


def hint(state: State, source: str, why: Counter) -> str:
    """What could still give a result, by the reasons that cost most rows."""
    log, tips = state.log, []
    trims = any(not log.total[b] and f"st{b}" in log or log.total[b] for b in (1, 2)) and ("lt1" in log or "lt2" in log)
    for reason, _ in why.most_common(3):
        for part, tip in ((CLOSED, "--source trims" if trims else ""), (PART_LOAD, "--source trims for part load" if trims else ""),
                          (OPEN, "--source wideband with --target" if source == "trims" and "wb" in log else ""),
                          (MOVING, "steady throttle for the length of a pull, or a wider --set steady_tps, steady_maf (load too), steady_rpm"),
                          (COOLANT, "a warm engine, or --set warm=N with warm-up fuel inside the numbers"),
                          (FULL_LOAD, "a target for full load (--target)"), (NO_TRIMS, "the fuel trims in the log")):
            if part in reason and tip and tip not in tips:
                tips.append(tip)
    if log.step > state.args.th("pull_step") and any(m and v >= state.args.th("full_tps") for m, v in zip(state.moving, log["tps"])):
        tips.append(f"fewer channels: a row every {fmt(log.step, 1)} s is too slow for a pull, {fmt(state.args.th('pull_step'))} s is the limit")
    return ". What could still help: " + "; ".join(tips) if tips else ""


def additive(log: Log, bank: int, i: int) -> float:
    """What the additive trim adds, in % of the map's part of the pulse. The logged pulse is that of bank 1."""
    part = (log["ti"][i] - log.added(1, i)) / log.factor(1, i)
    return log.added(bank, i) / part * 100 if part > 0.1 else NAN


def wideband_row(state: State, args, lam: Col, target: Callable[[int], float], i: int, banks: Sequence[int]) -> Tuple[str, Dict[int, float]]:
    log = state.log
    j, want = delayed(log, i, args), target(i)
    full = log["tps"][i] >= args.th("full_tps")
    if not 0.65 <= want <= 1.2:
        return "no possible target", {}
    if j is None or math.isnan(lam[j]):
        return "wideband frozen, empty or out of range", {}
    if state.over[j] or state.moving[j]:
        return f"{MOVING} before the gas arrives", {}
    logged = [b for b in (1, 2) if f"st{b}" in log or log.total[b] and f"lt{b}" in log]
    if not logged:      # throttle from which every image asks for full load; under 3600 rpm those of ID41 and ID59 never do
        need = state.ecu.at(0, log["rpm"][i], *FULL_TPS) if state.ecu else NAN
        full = log["tps"][i] * TPS_DEG >= (need if math.isfinite(need) else 73 if log["rpm"][i] >= 3600 else 120)
        if full and abs(lam[j] - 1) < 0.03 < abs(want - 1):
            return "lambda 1 at full load without trims logged: probably closed loop", {}
    if (want < 0.97) != full:
        return FULL_LOAD if want >= 0.97 else PART_LOAD if logged else NO_TRIMS, {}
    if any(not state.open[b][i] for b in logged):
        return CLOSED, {}
    if not logged and not full:
        return NO_TRIMS, {}
    out = {}
    for b in banks:                 # what the adaptation adds in open loop belongs to the error of the map
        held = log[f"lt{b}"][i] if f"lt{b}" in log else 0.0
        out[b] = ((1 + held / 100) * lam[j] / want - 1) * 100
    return ("empty cell", {}) if any(math.isnan(v) for v in out.values()) else ("", out)


def fuel_notes(state: State, out: Out, records: List[dict], source: str, args, beyond: int) -> None:
    log = state.log
    good = [r["correction"] for r in records if r["correction"] is not None]
    if records and args.th("warm") < THRESHOLDS["warm"][0]:
        log.problems.append("the coolant limit was lowered: warm-up fuel (to about 85 C in the stock maps) may be inside these numbers" if "clt" in log
                            else "coolant is not logged and not tested: warm-up fuel may be inside these numbers")
    limit = state.ecu.constant("c_ti_ad_add_max", default=0.5) if state.ecu else 0.5
    for b in (1, 2):
        shift = median(log[f"add{b}"][i] * (log["rpm"][i] / ADD_RPM if log.total[b] else 1) for i in range(log.n) if state.run[i])
        if limit > 0.01 and abs(shift) > limit - 0.01:
            log.problems.append(f"additive trim {b} stands at its limit ({plus(shift, 2)} ms): the error is at least this big")
        if source == "trims" and log.total[b] and f"lt{b}" in log and b not in state.adapted:
            log.notes.append(f"bank {b}: only the total factor is logged, so an adaptation at its limit (+12 or -8 %) cannot be seen here; the total still holds")
    if args.bank and records:
        log.problems.append(f"bank {args.bank} alone: this shows the bank, it is not a correction for the map")
    if len(good) >= 3 and max(good) - min(good) < 3 and abs(mean(good)) > 2:
        out.add(f"the correction is nearly the same in all {len(good)} cells ({plus(mean(good))} %): look at fuel pressure, injector factor and meter before single cells")
    extra = max((r["additive"] for r in records if math.isfinite(r["additive"])), key=abs, default=0.0)
    if source == "trims" and extra:
        limit = args.th("leak")
        out.add(f"additive part: {plus(extra)} % at most; it fades with engine speed. " +
                (f"Under {fmt(limit)} % it says nothing about a cause" if abs(extra) < limit else
                 "That is what air behind the meter does, or a wrong dead time at idle; the same load at twice the speed tells them apart" if extra > 0 else
                 "Too much fuel at idle: tank vent, dripping injector or a dead time that is too long"))
    if source == "trims" and records and not all(f"add{b}" in log and "ti" in log for b in (1, 2)):
        log.problems.append("additive trim or injection time not logged: the correction holds only the factor")
    if source == "wideband" and records and not all(f"lt{b}" in log for b in (1, 2)):
        log.problems.append("long trims not logged: up to +12 or -8 % of adaptation may hide in the result")
    if source == "wideband" and records and any(f"add{b}" in log for b in (1, 2)):
        log.notes.append("the additive trim is not part of this correction")
    if beyond:
        out.add(f"{beyond} rows lie beyond the last breakpoint and count for the edge cell")
    if records and args.by == "map" and state.ecu and state.ecu.table(*VANOS):
        out.add("the pulse comes from the base map plus ip_ti_ivvt__n__maf: where that is not 0, scale both by the same factor")


def cmd_maps(log: Log, args) -> int:
    ecu = open_ecu(log, args, need=True)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    if "load" not in log:
        raise LogError("no load and no air mass in this log: no operating point")
    check_curve(state)
    grid = Cells(log, ecu, BASE)
    if not grid.name:
        raise LogError("the definition has no readable base fuel map (ip_tib__n__maf)")
    why: Counter = Counter()
    beyond: List[Tuple[int, float, float]] = []
    cells: Dict[Tuple[int, int, bool], List[dict]] = {}
    for i in range(log.n):
        reason = state.reason(i)
        if not reason and ecu.at(log["load"][i], log["rpm"][i], *BASE) <= 0:
            reason = "the fuel map of the image is 0 there"
        why[reason] += 1
        if reason:
            continue
        rpm, load = log["rpm"][i], log["load"][i]
        base, cam = ecu.at(load, rpm, *BASE), ecu.at(load, rpm, *VANOS)
        full = log["tps"][i] * TPS_DEG >= ecu.at(0, rpm, *FULL_TPS)
        rich = 1 + ecu.enrichment(rpm) if full else 1.0
        f = log.factor(1, i)                                    # the pulse is that of bank 1
        known = math.isfinite(f)
        f = f if known else 1.0
        add = log.added(1, i) if "add1" in log else 0.0
        idle = state.shut is not None and state.at_idle(i)
        angle = ecu.at(load, rpm, *(IDLE_SPARK if idle else SPARK))
        turn = ecu.at(load, rpm, *SPARK_VANOS)
        there = {
            "ti": log["ti"][i], "map": base * rich * f + add, "with_cam": (base + cam) * rich * f + add, "enrichment": rich, "idle": idle,
            "spark": log["spark"][i], "angle": angle, "angle_cam": angle + turn, "known": known}
        cells.setdefault((*grid.of(i), full), []).append(there)
        if grid.beyond(i):
            beyond.append((i, there["ti"] / there["map"], there["ti"] / there["with_cam"]))
    out.excluded(why, why.pop("", 0))
    records, table = [], []
    for key in sorted(cells):
        rows = cells[key]
        if len(rows) < args.th("min_rows"):
            continue
        m = {k: mean(float(r[k]) for r in rows) for k in rows[0]}
        off = {k: (m["ti"] / m[k] - 1) * 100 for k in ("map", "with_cam")}
        turn = {k: m["spark"] - m[k] for k in ("angle", "angle_cam")}
        records.append({"row": key[0], "col": key[1], "rpm": grid.y[key[0]], "load": grid.x[key[1]], "full_load": key[2], "rows": len(rows), "ti": m["ti"], "ti_map": m["map"],
                        "ti_map_vanos": m["with_cam"], "ti_off": off["map"], "ti_off_vanos": off["with_cam"], "enrichment": m["enrichment"] - 1, "spark": m["spark"],
                        "spark_map": m["angle"], "spark_map_vanos": m["angle_cam"], "idle_map": m["idle"] > 0.5})
        table.append([*grid.label(key[:2]), str(len(rows)), "full" if key[2] else "idle" if m["idle"] > 0.5 else "", fmt(m["ti"], 2), fmt(m["map"], 2), fmt(m["with_cam"], 2),
                      plus(min(off.values(), key=abs)), fmt(m["spark"], 1), fmt(m["angle"], 1), fmt(m["angle_cam"], 1), plus(min(turn.values(), key=abs))])
        where = f"at {fmt(grid.y[key[0]], 0)} rpm, {fmt(grid.x[key[1]], 0)} mg/stk"
        if min(map(abs, off.values())) > args.th("map_diff"):
            log.problems.append(f"injection time {plus(min(off.values(), key=abs))} % off the map {where}: another image, another address, or an enrichment that is not in this sum")
        if min(map(abs, turn.values())) > args.th("spark_diff"):
            log.problems.append(f"spark {plus(min(turn.values(), key=abs))} deg off the map {where}")
    if table:
        out.add(f"{grid.said()}, values interpolated row by row; +cam = with the VANOS correction; off = to the nearer of the two")
        out.table([*grid.header, "rows", "", "ti", "map", "+cam", "off %", "spark", "map", "+cam", "off"], table)
        good = [r for r in records if min(abs(r["ti_off"]), abs(r["ti_off_vanos"])) <= args.th("map_diff")]
        if good:
            log.held.append(f"injection time fits the fuel map of the image in {len(good)} of {len(records)} cells: map x trims of bank 1 + additive trim, without dead time")
        if any(math.isfinite(r["spark"]) and min(abs(r["spark"] - r["spark_map"]), abs(r["spark"] - r["spark_map_vanos"])) <= args.th("spark_diff") for r in records):
            log.held.append("the ignition angle lies near the spark map of the image")
        if not all(r["known"] for rows in cells.values() for r in rows):
            log.problems.append("trims of bank 1 not logged: the difference to the map holds them too")
        if "tps" not in log or math.isnan(ecu.at(0, 3000, *FULL_TPS)):
            log.problems.append("full load could not be told apart: no throttle in the log or no detection table in the definition")
        elif not any(r["full_load"] for r in records):
            out.add("the full load enrichment was not reached in a cell with enough rows")
        if all(r["idle_map"] for r in records):
            log.problems.append("only idle cells: stock images of several families are alike there, so a fit does not prove that this image was running")
        if beyond:
            ratio = min((median(v) for v in list(zip(*beyond))[1:]), key=lambda v: abs(v - 1))
            log.problems.append(f"{len(beyond)} rows lie beyond the last breakpoint, up to {fmt(max(log['load'][i] for i, _, _ in beyond), 0)} mg/stk and "
                                f"{fmt(max(log['rpm'][i] for i, _, _ in beyond), 0)} rpm. Measured there: the injection time is {fmt(ratio, 2)} times the edge cell x trims, so it "
                                f"{'fits' if abs(ratio - 1) * 100 <= args.th('map_diff') else 'does not fit'} the edge cell; no more than that")
    else:
        out.withheld.append("no cell has enough steady, warm rows")
    out.data["cells"] = records
    return out.finish()


def cmd_duty(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    if "ti" not in log:
        raise LogError("no injection time in this log")
    why: Counter = Counter()
    bins: Dict[int, List[Tuple[float, float, float, int]]] = {}
    curve = bool(ecu and ecu.table("ip_ti_add_dly__vb") and "vb" in log and args.dead_time is None)
    fixed = 0.55 if args.dead_time is None else args.dead_time
    odd, stuck = [], state.frozen.get("ti", [False] * log.n)
    usual = ecu.at(0, median(v for v, on in zip(log["vb"], state.run) if on), "ip_ti_add_dly__vb") if curve and ecu else NAN
    usual, no_volts = usual if math.isfinite(usual) else fixed, 0
    for i in range(log.n):
        ti, rpm, load = log["ti"][i], log["rpm"][i], log["load"][i]
        reason = ("engine off or cranking" if not state.run[i] else "empty cell" if math.isnan(ti) else "frozen" if stuck[i]
                  else "no injection" if ti <= 0.01 else "")
        why[reason] += 1
        if reason:
            continue
        if not state.moving[i] and load > 60 and log["clt"][i] >= args.th("warm"):
            odd.append(ti / load)
        dead = ecu.at(0, log["vb"][i], "ip_ti_add_dly__vb") if curve and ecu else fixed
        if math.isnan(dead):            # a NaN would hide the highest row of its band
            dead, no_volts = usual, no_volts + 1
        bins.setdefault(int(rpm // 500) * 500, []).append((ti * rpm / 1200, (ti + dead) * rpm / 1200, ti, i))
    out.excluded(why, why.pop("", 0))
    if not bins:
        out.withheld.append("no row with injection time")
        return out.finish()
    out.add("dead time is NOT in the logged value [measured on one 1429373]. Added here: " +
            ("ip_ti_add_dly__vb of the image at the logged battery voltage" if curve else f"{fmt(fixed)} ms" + (" [assumed: stock curve at 14 V; --dead-time]" if args.dead_time is None else "")))
    if no_volts:
        out.add(f"battery voltage missing in {no_volts} of the used rows: {fmt(usual)} ms used there, the dead time at the middle voltage of the log")
    out.add("duty % = (injection time + dead time) x rpm / 1200, highest row of each speed band")
    table, records = [], []
    for low in sorted(bins):
        bare, full, ti, i = max(bins[low], key=lambda r: r[1])
        table.append([f"{low}-{low + 499}", str(len(bins[low])), fmt(ti, 2), fmt(log["load"][i], 0), fmt(bare, 1), fmt(full, 1)])
        records.append({"rpm": low, "rows": len(bins[low]), "ti": ti, "load": log["load"][i], "duty_logged": bare, "duty": full, "t": log.t[i]})
    out.table(["rpm", "rows", "ti ms", "mg/stk", "without %", "with dead time %"], table)
    worst = max(records, key=lambda r: r["duty"])
    out.data.update(bands=records, dead_time="image" if curve else fixed)
    if worst["duty"] > args.th("duty"):
        log.problems.append(f"duty {fmt(worst['duty'], 1)} % at {fmt(worst['t'], 1)} s")
    top = max(v for v, on in zip(log["rpm"], state.run) if on)
    out.add(f"highest speed in the log {fmt(top, 0)} rpm; more load or speed than logged needs more")
    if "lt1" in log and "lt2" in log:
        more = median((100 + b) / (100 + a) for a, b in zip(log["lt1"], log["lt2"])) if log.total[1] == log.total[2] else NAN
        if more > 1.02:
            out.add(f"the channel is bank 1. Bank 2 gets about {fmt((more - 1) * 100, 1)} % more by its long trim, so its duty is higher by that")
    if odd and not 0.01 < median(odd) < 0.06:
        log.problems.append(f"{fmt(median(odd), 4)} ms per mg/stk; the stock maps have about 0.024: other injectors, or a wrong address")
    elif odd:
        log.held.append(f"injection time per load {fmt(median(odd), 4)} ms per mg/stk, in the range of the stock maps (0.024)")
    return out.finish()


def gears(log: Log, state: State) -> Tuple[List[Optional[int]], Col]:
    """(number of the gear per row, rpm per km/h of each): speeds and rpm in one ratio within 5 %, at least 5 rows, highest first."""
    ratio = [math.log(r / v) if on and v >= 20 and not (state.shut and state.shut[i]) else NAN
             for i, (r, v, on) in enumerate(zip(log["rpm"], log["vs"], state.run))]
    left, found = sorted(v for v in ratio if math.isfinite(v)), []
    while len(left) >= 5 and len(found) < 10:
        a, best = 0, (0, 0)
        for b in range(len(left)):
            while left[b] - left[a] > 0.1:
                a += 1
            best = max(best, (b + 1 - a, a))
        if best[0] < 5:
            break
        group = left[best[1]:best[1] + best[0]]
        mid = median(group)
        if all(abs(mid - other) > 0.14 for other in found):         # what is nearer is a shift or a slipping clutch
            found.append(mid)
        left = left[:best[1]] + left[best[1] + best[0]:]
    found.sort(reverse=True)
    return [next((k for k, mid in enumerate(found) if abs(v - mid) <= 0.05), None) for v in ratio], [math.exp(v) for v in found]


def cuts(log: Log, state: State, args) -> Tuple[Mask, List[Tuple[int, int]], int]:
    """(rows at open throttle, stretches [a, b) of them in which the fuel went away, how many were only a throttle that just opened or closed).
    The channels of a row are read one after the other: beside a throttle movement an injection time of 0 belongs to the closed throttle."""
    high = [on and v >= args.th("full_tps") for v, on in zip(log["tps"], state.run)]
    cut, starts, last, share = [False] * log.n, set(log.breaks), [], 1 - args.th("cut") / 100
    for i, (ti, load) in enumerate(zip(log["ti"], log["load"])):
        if not high[i] or i in starts:
            last = []
        if high[i] and math.isfinite(ti):
            pulse = ti / load if load > 0 else NAN
            # both the time itself and the time per load: when the throttle opens, the load of a row may be older than its pulse
            cut[i] = ti <= 0.01 or bool(last) and ti < share * median(t for t, _ in last) and not pulse >= share * median(p for _, p in last)
            if not cut[i]:
                last = [*last[-4:], (ti, pulse)]
    events, moved = [], 0
    for a, b in runs(cut, log.breaks):
        fed = a not in starts and high[a - 1]
        if fed and (b - a > 1 or b < log.n and high[b] and b not in starts):
            events.append((a, b))
        else:
            moved += 1
    return high, events, moved


def reach(values: Iterable[float]) -> Tuple[float, float]:
    seen = [v for v in values if math.isfinite(v)]
    return min(seen, default=NAN), max(seen, default=NAN)


def cut_levels(log: Log, events: Sequence[Tuple[int, int]], fit: float) -> List[List[Tuple[int, int, float]]]:
    """Cuts [a, b) with the rpm at which each starts, split where these lie further apart than one row can explain.
    A cut starts between the last row with fuel and the first without: the higher of the two counts, since rpm falls in a cut."""
    room = max(fit, median(abs(log["rpm"][a] - log["rpm"][a - 1]) for a, _ in events)) if events else fit
    out: List[List[Tuple[int, int, float]]] = []
    for rpm, a, b in sorted((max(log["rpm"][a - 1:a + 1]), a, b) for a, b in events):
        if out and rpm - out[-1][-1][2] <= room:
            out[-1].append((a, b, rpm))
        else:
            out.append([(a, b, rpm)])
    return out


def cut_start(log: Log, ecu: Optional[Ecu], cuts_: Sequence[Tuple[int, int, float]]) -> dict:
    low, high = reach(log["vs"][a] for a, _, _ in cuts_)
    return {"rpm": cuts_[(len(cuts_) - 1) // 2][2], "lowest": cuts_[0][2], "highest": cuts_[-1][2], "cuts": len(cuts_), "cut_rows": sum(b - a for a, b, _ in cuts_),
            "row_step": median(abs(log["rpm"][a] - log["rpm"][a - 1]) for a, _, _ in cuts_), "speed_from": low, "speed_to": high,
            "limits": limits_at(ecu, low, high) if ecu else []}


def cmd_limiter(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    for key in ("ti", "tps"):
        if key not in log:
            raise LogError(f"no {CHANNELS[key].text} in this log: a fuel cut at open throttle cannot be seen")
    high, events, moved = cuts(log, state, args)
    gear, ratios = gears(log, state)

    def group(i: int) -> Tuple[int, float]:
        v = log["vs"][i]
        return (0, gear[i]) if gear[i] is not None else (2, 0) if math.isnan(v) else (1, v // 20 * 20)

    rows: Dict[Tuple[int, float], List[int]] = {}
    for i in range(log.n):
        if high[i]:
            rows.setdefault(group(i), []).append(i)
    if not rows:
        out.withheld.append(f"no running row with {fmt(args.th('full_tps'))} % throttle or more")
        return out.finish()
    begun: Dict[Tuple[int, float], List[Tuple[int, int]]] = {}
    for a, b in events:
        begun.setdefault(group(a), []).append((a, b))
    cutting = {i for a, b in events for i in range(a, b)}
    records, table = [], []
    for key in sorted(rows):
        starts = [cut_start(log, ecu, part) for part in cut_levels(log, begun.get(key, []), args.th("limit_fit"))]
        r = {"gear_ratio": ratios[int(key[1])] if key[0] == 0 else None, "rows": len(rows[key]), "cuts": len(begun.get(key, [])), "starts": starts,
             "fuel_to": max((log["rpm"][i] for i in rows[key] if i not in cutting), default=NAN), "highest": max(log["rpm"][i] for i in rows[key]),
             "limits": limits_at(ecu, *reach(log["vs"][i] for i in rows[key])) if ecu else []}
        records.append(r)
        first = [fmt(r["gear_ratio"], 1), str(r["rows"]), fmt(r["fuel_to"], 0), fmt(r["highest"], 0)]
        for x in starts or [{}]:
            low, high = (x["speed_from"], x["speed_to"]) if x else reach(log["vs"][i] for i in rows[key])
            table.append([*first, fmt(low, 0) if low == high or math.isnan(low) else f"{fmt(low, 0)}-{fmt(high, 0)}", str(x.get("cuts", 0)), str(x.get("cut_rows", 0)), fmt(x.get("rpm"), 0),
                          *(["; ".join(map(limit_text, x.get("limits", r["limits"]))) or "-"] if ecu else [])])
            first = [""] * 4
    out.add(f"rows at {fmt(args.th('full_tps'))} % throttle and more; a cut = injection time 0 or {fmt(args.th('cut'))} % less per load than just before")
    out.table(["rpm per km/h", "rows", "fuel up to", "highest rpm", "km/h", "cuts", "cut rows", "cut from rpm", *(["limits hard/immediate"] if ecu else [])], table)
    out.add("one block per gear (a fixed rpm per km/h), else per 20 km/h; one line per speed at which cuts begin: cut from = the middle one of them, km/h = where they begin")
    if moved:
        out.add(f"{moved} times no fuel in the moment the throttle opens or closes: not counted")
    out.data.update(groups=records, throttle_moved=moved)
    judge_cuts(state, out, records, args)
    if log.step > 0.3:
        log.notes.append(f"a row every {fmt(log.step, 2)} s: the start of a cut is only known between two rows")
    return out.finish()


def limits_at(ecu: Ecu, low: float, high: float) -> List[dict]:
    """Hard and immediate limit of each gearbox the image knows, as (lowest, highest) cell from one road speed to another."""
    out = []
    for box, hard, now in md.LIMITS:
        found = []
        for names in (hard, now):
            t = ecu.table(*names)
            values = [] if not t else [*ecu.beside(low, *names), *ecu.beside(high, *names), *(c for y, c in zip(t[1], t[2]) if low < y < high)]
            found.append([min(values), max(values)] if values else None)
        if all(found):
            out.append({"gearbox": box, "hard": found[0], "immediate": found[1]})
    return out


def limit_text(x: dict) -> str:
    return "/".join(fmt(a, 0) if a == b else f"{fmt(a, 0)}..{fmt(b, 0)}" for a, b in (x["hard"], x["immediate"])) + (f" {x['gearbox']}" if x["gearbox"] else "")


def judge_cuts(state: State, out: Out, records: List[dict], args) -> None:
    log, ecu, fit = state.log, state.ecu, args.th("limit_fit")
    cut = [r for r in records if r["cuts"]]
    if not cut:
        facts = throttle_facts(state)
        out.add(f"no cut seen; highest speed at open throttle {fmt(max(r['highest'] for r in records), 0)} rpm. " + (
            f"Full throttle was reached, {opened(facts)}: {FULLY_OPEN}" if facts and facts["full"] else f"No full throttle, highest {opened(facts)}: {facts['why_not']}" if facts else "The throttle is not logged"))
        if any(x["hard"][1] + fit < r["highest"] for r in records for x in r["limits"][:1]):
            log.problems.append("the engine passes the hard limit of the image and the logged injection time shows no cut: another image was running, or single cylinders were cut, which this "
                                "channel need not show [assumed]")
        return
    in_gear = sorted((x["rpm"], n) for n, r in enumerate(cut) if r["gear_ratio"] for x in r["starts"])
    if len({n for _, n in in_gear}) > 1:
        levels: List[List[Tuple[float, int]]] = []
        for rpm, n in in_gear:
            if levels and rpm - levels[-1][0][0] <= fit:
                levels[-1].append((rpm, n))
            else:
                levels.append([(rpm, n)])
        common = [v for v in levels if len({n for _, n in v}) > 1]
        out.data["same_rpm_in_gears"] = bool(common)
        for v in common:
            out.add(f"a cut starts at the same rpm in {len({n for _, n in v})} gears ({fmt(v[0][0], 0)} to {fmt(v[-1][0], 0)} rpm): a limit of engine speed, not of road speed")
        if not common:
            out.add(f"the cuts start at different rpm in {len({n for _, n in in_gear})} gears ({', '.join(fmt(rpm, 0) for rpm, _ in in_gear[:8])})")
    elif not ecu:
        out.add("a cut in one gear alone does not tell a limit of engine speed from one of road speed or a fault: log a second gear, or give --def and --bin")
    top_speed = ecu.constant("c_vs_max", default=NAN) if ecu else NAN
    fault = ecu.constant("c_n_max_vs_diag", default=NAN) if ecu else NAN
    for r in [x for r in cut for x in r["starts"]] if ecu else ():
        at = f"{fmt(r['rpm'], 0)} rpm" + (f" at {fmt(r['speed_to'], 0)} km/h" if math.isfinite(r["speed_to"]) else "")
        if not r["limits"]:
            log.problems.append(f"cut from {at}: no speed limit of the image can be read for it (road speed not logged, or not in the definition)")
            continue
        room = max(fit, r["row_step"])          # the engine moves that far between two rows
        fits = [x for x in r["limits"] if x["hard"][0] - room <= r["rpm"] <= x["immediate"][1] + room]
        if fits:
            log.held.append(f"cut from {at}: fits the limits of the image, {'; '.join(map(limit_text, fits))}")
            continue
        off = min((r["rpm"] - (x["hard"][0] if r["rpm"] < x["hard"][0] else x["immediate"][1]) for x in r["limits"]), key=abs)
        why = " above the immediate limit: another image was running" if off > 0 else " below the hard limit"
        if off < 0:
            still = [v for v, on in zip(log["vs"], state.run) if on and math.isfinite(v)]
            if top_speed < 255 and r["speed_to"] >= top_speed - 5:
                why += f"; the road speed is at the limit of the image (c_vs_max {fmt(top_speed)} km/h)"
            elif abs(r["rpm"] - fault) <= room and still and max(still) < 5:
                why += f"; it is the limit for a speed signal fault (c_n_max_vs_diag {fmt(fault, 0)} rpm), and the logged road speed stays at 0"
            else:
                why += ". This log does not say why"
        log.problems.append(f"cut from {at}: {fmt(abs(off), 0)} rpm{why}")


def cmd_spark(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    if "spark" in log and "load" in log:
        grid = Cells(log, ecu, SPARK)
        why: Counter = Counter()
        cells: Dict[Tuple[int, int], List[int]] = {}
        for i in range(log.n):
            reason = state.reason(i, warm=False) or ("" if math.isfinite(log["spark"][i]) else "no angle")
            why[reason] += 1
            if not reason:
                cells.setdefault(grid.of(i), []).append(i)
        out.excluded(why, why.pop("", 0))
        out.add(grid.said())
        records = [{"rpm": grid.y[k[0]], "load": grid.x[k[1]], **({"row": k[0], "col": k[1]} if grid.name else {}), "rows": len(v),
                    **{n: f([log["spark"][i] for i in v]) for n, f in (("min", min), ("mean", mean), ("max", max))}, "coolant": mean(log["clt"][i] for i in v)}
                   for k, v in sorted(cells.items())]
        out.table([*grid.header, "rows", "min", "mean", "max", "coolant"],
                  [[*grid.label(k), str(r["rows"]), *(fmt(r[n], 1) for n in ("min", "mean", "max")), fmt(r["coolant"], 0)] for k, r in zip(sorted(cells), records)])
        out.data["cells"] = records
        if ecu:
            out.add("against the maps: command maps")
    else:
        out.withheld.append("no ignition angle that can be trusted in this log")
    corr = log["corr"]
    live = [(i, v) for i, v in enumerate(corr) if state.run[i] and math.isfinite(v)]
    if not live:
        out.add("\ncorrection: not available")
        log.problems.append("knock cannot be judged: no correction channel")
    else:
        hits = runs([state.run[i] and v < -0.5 for i, v in enumerate(corr)], log.breaks)
        events = [{"from": log.t[a], "to": log.t[b - 1], "lowest": min(corr[a:b]), "rpm": log["rpm"][a], "load": log["load"][a]} for a, b in hits]
        out.data["corrections"] = events
        name = "0xE989" if log["spark"] is log["e98d"] else "0xE98D"
        out.add(f"\ncorrection channel {name}: below 0 in {sum(b - a for a, b in hits)} of {len(live)} running rows")
        for e in sorted(events, key=lambda e: e["lowest"])[:10]:
            out.add(f"  {fmt(e['from'], 1)} s: {fmt(e['lowest'], 1)} deg at {fmt(e['rpm'], 0)} rpm, {fmt(e['load'], 0)} mg/stk")
        if events:
            log.problems.append(f"{len(events)} stretches with a retard; knock or a load change correction, the channel does not say which")
        else:
            log.notes.append("no retard was logged. That is no proof of no knock: the channel stood still, rows are far apart, and its meaning rests on one event")
    if "e9d9" in log:
        log.notes.append("0xE9D9 (global knock) is not judged: its offset is open")
    return out.finish()


def cmd_idle(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    if state.shut is None:
        raise LogError("idle needs a throttle channel that reaches its closed stop")
    why: Counter = Counter()
    rows = []
    for i in range(log.n):
        reason = ("engine off or cranking" if not state.run[i] else "throttle open" if not state.shut[i] else "speed above idle" if not state.at_idle(i)
                  else "car moves" if log["vs"][i] > 0 else "just after overrun or a gap" if state.after[i] else "")
        why[reason] += 1
        if not reason:
            rows.append(i)
    out.excluded(why, len(rows))
    if len(rows) < args.th("min_rows"):
        out.withheld.append("too few idle rows")
        return out.finish()
    if "vs" not in log:
        log.notes.append("road speed not logged: coasting in gear could count as idle")
    records = []
    for low in sorted({int(log["clt"][i] // 20) * 20 for i in rows if math.isfinite(log["clt"][i])} or {-999}):
        part = [i for i in rows if low == -999 or log["clt"][i] // 20 * 20 == low]
        want = mean(ecu.at(0, log["clt"][i], "ip_n_sp_is__tco", "Nominal Idle Speed") for i in part) if ecu else NAN
        if ecu and math.isnan(want):
            want = mean(ecu.at(log["clt"][i], 0, "ip_n_sp_is__tco", "Nominal Idle Speed") for i in part)
        r = {"coolant": None if low == -999 else low, "rows": len(part), "target": want, "rpm_min": min(log["rpm"][i] for i in part), "rpm_max": max(log["rpm"][i] for i in part)}
        r.update({k: mean(log[k][i] for i in part) for k in ("rpm", "load", "ti", "spark", "isa", "vb")})
        for b in (1, 2):
            got = [state.factor(b, i) for i in part]
            ok = [v for v, text in got if not text]
            r[f"trim{b}"], r[f"trim{b}_rows"] = (mean(ok) if len(ok) >= args.th("min_rows") else NAN), len(ok)
        records.append(r)
        if len(part) >= args.th("min_rows") and math.isfinite(want):
            if abs(r["rpm"] - want) > args.th("idle_rpm"):
                log.problems.append(f"idle {fmt(r['rpm'], 0)} rpm at {low} to {low + 20} C, the target table has {fmt(want, 0)} (raised targets for heating or voltage are not in it)")
            else:
                log.held.append(f"idle {fmt(r['rpm'], 0)} rpm near the target {fmt(want, 0)} at {low} to {low + 20} C")
        if r["rpm"] - r["rpm_min"] > 1.5 * args.th("idle_rpm"):
            log.problems.append(f"idle dips to {fmt(r['rpm_min'], 0)} rpm from a mean of {fmt(r['rpm'], 0)}")
    out.table(["coolant", "rows", "rpm", "min", "max", "target", "mg/stk", "ti ms", "spark", "trim 1 %", "trim 2 %", "idle ctrl %", "battery"],
              [[fmt(r["coolant"], 0), str(r["rows"]), *(fmt(r[k], 0) for k in ("rpm", "rpm_min", "rpm_max", "target", "load")), fmt(r["ti"], 2), fmt(r["spark"], 1),
                plus(r["trim1"]), plus(r["trim2"]), fmt(r["isa"], 1), fmt(r["vb"], 1)] for r in records])
    out.add("trim = factor of the closed loop rows only; - where the bank was not in closed loop often enough. idle ctrl is a controller term, not a valve opening")
    out.data["bands"] = records
    return out.finish()


def cmd_warmup(log: Log, args) -> int:
    ecu = open_ecu(log, args)
    state, out = State(log, args, ecu), Out(log, args, ecu)
    if "clt" not in log:
        raise LogError("no coolant temperature in this log")
    start = next((i for i in range(log.n) if state.run[i]), None)
    if start is None:
        raise LogError("the engine does not run in this log")
    why: Counter = Counter()
    bands: Dict[int, List[int]] = {}
    for i in range(log.n):
        reason = state.reason(i, warm=False) or ("" if math.isfinite(log["clt"][i]) else "coolant not logged")
        why[reason] += 1
        if not reason:
            bands.setdefault(int(log["clt"][i] // 10) * 10, []).append(i)
    out.excluded(why, why.pop("", 0))
    records, zero = [], 0
    for low in sorted(bands):
        rows = bands[low]
        r = {"coolant": low, "rows": len(rows), "rpm": mean(log["rpm"][i] for i in rows), "load": mean(log["load"][i] for i in rows),
             "ti_per_100mg": mean(100 * log["ti"][i] / log["load"][i] for i in rows if log["load"][i] > 0), "spark": mean(log["spark"][i] for i in rows)}
        if ecu and "lt1" in log:
            extra = []
            for i in rows:
                add = log.added(1, i) if "add1" in log else 0.0
                base = ecu.at(log["load"][i], log["rpm"][i], *BASE)
                if base <= 0:
                    zero += 1
                    continue
                extra.append(((log["ti"][i] - add) / log.factor(1, i) / base - 1) * 100)
            r["over_map"] = mean(extra)
        for b in (1, 2):
            r[f"closed{b}"] = sum(not state.open[b][i] for i in rows)
        records.append(r)
    if zero:
        log.problems.append(f"the fuel map of the image is 0 in {zero} rows: a wiped or damaged image")
    out.table(["coolant", "rows", "rpm", "mg/stk", "ti per 100 mg", "over map %", "spark", "closed 1", "closed 2"],
              [[f"{r['coolant']}-{r['coolant'] + 9}", str(r["rows"]), fmt(r["rpm"], 0), fmt(r["load"], 0), fmt(r["ti_per_100mg"], 2), plus(r.get("over_map", NAN)), fmt(r["spark"], 1),
                str(r["closed1"]), str(r["closed2"])] for r in records])
    out.add("over map: injection time beyond base map x trims of bank 1, that is warm-up, after-start and heating enrichment together (needs --def, --bin and trims)")
    seen_off = any(not on and math.isfinite(v) for on, v in zip(state.run[:start], log["rpm"]))
    for b in (1, 2):
        first = next((i for i in range(start, log.n) if not state.open[b][i] and state.run[i]), None)
        if f"st{b}" in log or f"lt{b}" in log:
            when = f"{fmt(log.t[first] - log.t[start], 0)} s after the {'start' if seen_off else 'first running row (the start is not in the log)'}" if first is not None else ""
            out.add(f"bank {b}: " + (f"closed loop from {when}, coolant {fmt(log['clt'][first], 0)} C" if first is not None else "no closed loop in this log"))
            out.data[f"closed_loop_bank{b}"] = None if first is None else log.t[first] - log.t[start]
    out.data["bands"] = records
    if not records:
        out.withheld.append("no steady rows")
    return out.finish()


# ============================================================================ command line

def two(text: str) -> Tuple[float, float]:
    try:
        a, b = (float(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("write A,B") from None
    return a, b


def positive(text: str) -> float:
    try:
        v = float(text)
    except ValueError:
        v = NAN
    if not 0 < v < math.inf:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number above 0")
    return v


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ms41_log.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def command(name, fn, text, image=True):
        p = sub.add_parser(name, help=text, description=text)
        p.set_defaults(fn=fn, defs=None, bin=None)
        p.add_argument("log", help="CSV log")
        p.add_argument("--map", action="append", default=[], metavar='KEY="COLUMN"', help="take this column for a channel key")
        p.add_argument("--unit", action="append", default=[], metavar="KEY=UNIT", help="unit of a channel whose heading has none")
        p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="change a threshold: " + ", ".join(f"{k} {v[0]}" for k, v in THRESHOLDS.items()).replace("%", "%%"))
        p.add_argument("--spark", choices=["auto", "e989", "e98d"], default="auto", help="which channel is the ignition angle")
        p.add_argument("--load", choices=["auto", "log", "maf"], default="auto", help="load as logged, or air mass / speed")
        p.add_argument("--lt", choices=["auto", "total", "adaptation"], default="auto", help="what the long trim channel holds")
        p.add_argument("--wb-unit", choices=["AFR", "lambda"], default="", help="unit of the wideband, or of A + B x volts")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        if image:
            p.add_argument("--def", dest="defs", metavar="FILE", help="TunerPro XDF or RomRaider XML of the software")
            p.add_argument("--bin", metavar="FILE", help="the image that was running")
        return p

    command("summary", cmd_summary, "channels, rate, gaps, health of the channels")
    p = command("show", cmd_show, "corrected channels as a table", image=False)
    p.add_argument("--channels", help="comma-separated keys; also spark, corr, load_logged")
    p.add_argument("--from", dest="start", type=float, default=-math.inf, help="s")
    p.add_argument("--to", dest="end", type=float, default=math.inf, help="s")
    p.add_argument("--max-rows", type=positive, default=40)
    p = command("fuel", cmd_fuel, "fuel correction per cell from the trims or a wideband")
    p.add_argument("--source", choices=["auto", "trims", "wideband"], default="auto", help="default: the wideband when there is one")
    p.add_argument("--by", choices=["map", "maf"], default="map", help="cells of the fuel map, or 0.1 V steps of the meter voltage")
    p.add_argument("--bank", type=int, choices=[1, 2], help="one bank alone; not a correction for the map")
    p.add_argument("--target", metavar="VALUE", help="0.87lambda or 12.8AFR; without it the target channel or the full load table")
    p.add_argument("--stoich", type=positive, default=14.7, help="AFR at lambda 1 on the scale of the wideband (default 14.7)")
    p.add_argument("--wb-volts", type=two, metavar="A,B", help="wideband in volts: value = A + B x volts, in --wb-unit")
    p.add_argument("--delay", type=float, default=0.3, help="s from injection to the wideband (default 0.3) [assumed]")
    command("maps", cmd_maps, "injection time and spark against the maps of the image")
    p = command("duty", cmd_duty, "injector duty cycle")
    p.add_argument("--dead-time", type=positive, metavar="MS", help="instead of the curve of the image or 0.55")
    command("limiter", cmd_limiter, "fuel cut at open throttle against the speed limits")
    command("spark", cmd_spark, "ignition angle and corrections")
    command("idle", cmd_idle, "idle by coolant temperature")
    command("warmup", cmd_warmup, "warm-up by coolant temperature")
    return ap


def thresholds(args) -> None:
    values = {k: float(v[0]) for k, v in THRESHOLDS.items()}
    for key, text in pairs(args.set, "set", THRESHOLDS).items():
        v = number(text, False)
        if not v >= 0:
            raise LogError(f"--set {key}={text}: not a number of 0 or more")
        values[key] = v
    args.used = set()

    def th(name: str) -> float:
        args.used.add(name)
        return values[name]
    args.th = th


def silence() -> None:
    """Sends what is left in the buffer nowhere: Python writes it once more at exit."""
    try:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except (OSError, ValueError):
        pass


def main(argv: Optional[List[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        thresholds(args)
        code = args.fn(read_log(args.log, args), args)
        sys.stdout.flush()
        return code
    except md.ToolError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        silence()
        return 0
    except KeyboardInterrupt:
        return 130
    except OSError as error:
        silence()
        print(f"error: {f'{error.filename}: ' if error.filename else ''}{error.strerror or error}", file=sys.stderr)
        return 2
    except Exception as error:  # noqa: BLE001 - last resort: one line, not a traceback
        if os.environ.get("MS41_TRACE"):
            raise
        print(f"internal error: {type(error).__name__}: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
