#!/usr/bin/env python3
"""Read and analyse datalogs of Siemens MS43, MS43X001 and MS42.

Offline, standard library only; needs ms43_defs.py next to it. Never talks to an ECU and never overwrites an input
file. Tested on synthetic logs built from the formats, not on a log recorded from a car.

Logs read
  TunerPro RT CSV export: title line and units row optional; comma, semicolon or tab; decimal comma.
  RomRaider Logger CSV ("Time (msec)" first column) [assumed: no sample file or format source].
  MS43 Tuner CSV (timestamp_utc, sample_index, ADX value ids, state columns).
  TunerPro .xdl, version 3, with --adx: the recorded packets are decoded with the definition used.

The .xdl layout (command directory, then frames of next offset, ms timestamp, command index, packet
data) was learned from core/xdl.py of handmade0octopus/ms43x-ve-auto-tuner (MIT licence, copyright
2026 sorek.uk), which handles the MS43X001 packet. This is separate code that takes the packet size
and channels from the ADX. For other definitions the layout is [assumed].

Subcommands
  info       duration, sample rate, gaps, engine running time, channel mapping, unmatched columns; with
             --xdf and --bin also whether the channels belong to that software
  channels   every column: key, unit, min/mean/max, constant, stuck
  stats      min/percentiles/mean of channels where --where holds
  show       channels as a downsampled table
  events     overrun, limiter, throttle opening, knock retard, lambda or trim out of range,
             load beyond the last axis value, clipped load, sensor stuck or missing, ECU states, sample gaps;
             MS43X001: probable switch to the throttle table after a MAP sensor fault;
             430069, MS42: calculated MAP at the top of the VO tables, with the load gap by rpm
  trims      fuel trim sums by rpm and load cell; cells at the controller limit are marked
  ve         MS43X001: correction per VE table from measured against target lambda; writes a changes
             file for ms43_bin.py apply
  histogram  any channel over rpm and load

Columns are matched by the ADX value id or title, never by position. Every command says what it
matched; --map key="column name" overrides it (repeatable). --where takes a small expression, never
eval:  rpm > 5000 and pedal > 80    abs(stft1) > 8    d(pedal) > 40    "LOADMG/STK" > 300

Axes come from the ECU definition: --xdf FILE.xdf --bin FILE.bin, taken by info, events, trims,
histogram and ve. Without them trims and histogram need --rpm-bins/--load-bins or group the data into
round bins of their own, and say so. ve needs both. The definition must be made for the version and
the size of the image: --xdf-is 430069 states the version when its title names none. ve refuses a pair
that may not belong together; the other commands warn. Thresholds are options; help marks rules of thumb [assumed].

Exit codes: 0 ok; 1 events found a problem; 2 bad input (the reason, and notes on how the log was read, on
stderr); 3 internal error, a bug in this script; 130 interrupted.
"""

from __future__ import annotations

import argparse
import array
import ast
import bisect
import csv
import datetime
import io
import itertools
import json
import math
import operator
import os
import re
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before ms43_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms43_defs as md  # noqa: E402

MAX_LOG = 256 * 1024 * 1024
MAX_XML = 32 * 1024 * 1024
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
              "bar": "bar", "psi": "psi psia", "gauge": "psig barg", "Nm": "nm", "km/h": "km/h kmh", "g/s": "g/s", "g/rev": "g/rev"}
UNITS = {word: unit for unit, words in UNIT_WORDS.items() for word in words.split()}
PRESSURE = {"kPa": 1.0, "hPa": 0.1, "bar": 100.0, "psi": 6.894757}
# units a channel may be logged in, where that is more than its own
ACCEPT = {"C": ("C", "F"), "kPa": tuple(PRESSURE), "AFR": ("AFR", "lambda"), "lambda": ("lambda", "AFR", "V"),
          "deg": ("deg", "%")}


def known_unit(text: str) -> str:
    """The unit as spelled in UNIT_WORDS, or '' when it is missing or unknown."""
    return UNITS.get(text.split(",")[-1].strip(" []()").lower().replace("\u00b0", ""), "")


# key: unit, then ADX ids and titles of MS43 v2.9, MS43X001 and MS42 v1.7, then common column names.
# The first name that is present wins, unless the column states a unit the channel cannot have.
CHANNELS: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "rpm": ("rpm", ("rpm", "n", "engine speed", "engine rpm")),
    "load": ("mg/stk", ("loadmg/stk", "mafmes", "engine load maf", "engine load", "load")),
    "load_ti": ("mg/stk", ("engineloadti", "mafti", "engine load injection")),
    "load_ign": ("mg/stk", ("engineloadiga", "mafiga", "engine load ignition")),
    "load_ivvt": ("mg/stk", ("engineloadivvt", "mafivvt", "engine load vanos")),
    "load_mmv": ("mg/stk", ("engineloadmmv", "mafmmv", "engine load mmv")),
    "maf": ("kg/h", ("maf", "mass air flow")),
    "map": ("kPa", ("map", "mapcalculated", "manifold air pressure calculated", "manifold pressure",
                    "manifold air pressure")),
    "map_req": ("kPa", ("mapreq", "manifold pressure request")),
    "amp": ("kPa", ("amp", "hpa", "atmospheric pressure")),
    "iat": ("C", ("tia", "intakeairtemp", "intake air temperature", "iat")),
    "clt": ("C", ("tco", "coolanttemp", "coolant temperature", "clt", "ect")),
    "oil_temp": ("C", ("toil", "oiltemp", "oil temperature")),
    "tps": ("deg", ("tps", "throttle body position", "throttle position")),
    "pedal": ("deg", ("pvs", "acceleratorped", "accelerator pedal position")),
    "iga": ("deg", ("igaavg", "ignitionavg", "ignition angle average")),
    "knk": ("deg", ("igaknkavg", "ovigaknkavg", "knock correction average", "knock retard average")),
    "knkv1": ("V", ("knock1volt", "knock voltage 1")),
    "knkv2": ("V", ("knock2volt", "knock voltage 2")),
    "ti": ("ms", ("tiavg", "fuelpulseavg", "injection time average", "injection time")),
    "ti1": ("ms", ("tibank1", "fuelpulse1", "injection time bank 1")),
    "ti2": ("ms", ("tibank2", "fuelpulse2", "injection time bank 2")),
    "duty": ("%", ("injdc", "dutycycle%", "fuel injector duty cycle")),
    "stft1": ("%", ("lam1", "lambda1%", "short term fuel trim bank 1", "stft bank 1", "stft 1", "stft1",
                    "lambda integrator - bank 1")),
    "stft2": ("%", ("lam2", "lambda2%", "short term fuel trim bank 2", "stft bank 2", "stft 2", "stft2",
                    "lambda integrator - bank 2")),
    "ltft1": ("%", ("tiadfac1", "long term fuel trim multiplicative bank 1", "ltft multiplicative bank 1", "ltft 1",
                    "ltft1")),
    "ltft2": ("%", ("tiadfac2", "long term fuel trim multiplicative bank 2", "ltft multiplicative bank 2", "ltft 2",
                    "ltft2")),
    "ltadd1": ("ms", ("tiadadd1", "long term fuel trim additive bank 1", "ltft additive bank 1")),
    "ltadd2": ("ms", ("tiadadd2", "long term fuel trim additive bank 2", "ltft additive bank 2")),
    "af_target": ("AFR", ("aftarget", "air fuel ratio target", "afr target", "target afr", "lambda target",
                          "target lambda")),
    "wb1": ("lambda", ("wideband", "wideband 1", "wideband afr", "wideband afr 1", "wideband lambda",
                       "wideband lambda 1", "wb1", "afr", "afr 1", "afr1", "lambda", "lambda 1")),
    "wb2": ("lambda", ("wideband 2", "wideband afr 2", "wideband lambda 2", "wb2", "afr 2", "afr2", "lambda 2")),
    "dls1": ("lambda", ("lsdowninput1", "downstream lambda sensor input bank 1", "voltagedls1",
                   "downstream lambda sensor voltage - bank 1")),
    "dls2": ("lambda", ("lsdowninput2", "downstream lambda sensor input bank 2", "voltagedls2",
                   "downstream lambda sensor voltage - bank 2")),
    "vetable": ("", ("activeve", "active ve table")),
    "overlap": ("", ("activevalveove", "active valve overlap map")),
    "vb": ("V", ("vb", "batteryvoltage", "battery voltage")),
    "vs": ("km/h", ("vs", "vehiclespeed", "vehicle speed")),
    "gear": ("", ("gear", "current gear", "current gear calculated")),
    "torque": ("Nm", ("tqitqr", "enginetorque", "engine torque", "indexed engine torque")),
    "cam_in": ("deg", ("camavin", "vanosintake", "vanos angle intake", "vanos intake")),
    "cam_ex": ("deg", ("camavex", "vanosexhaust", "vanos angle exhaust", "vanos exhaust")),
    "boost_dc": ("%", ("bcdc", "boost controller duty cycle")),
    "ron": ("", ("ronadfac", "ronadfactor", "ron adaptation factor")),
    "ff": ("%", ("ffblend", "flex fuel blending percentage")),
    # states (0/1); bit names of the three definitions
    "fl": ("", ("flstate", "fd42.2", "full load")),
    "puc": ("", ("pucstate", "fd2c.9", "overrun fuel cut", "trailing throttle fuel cut")),
    "lamctl1": ("", ("lamctrl1", "lambdacontrol1", "lambda control 1")),
    "lamctl2": ("", ("lamctrl2", "lambdacontrol2", "lambda control 2")),
    "misfire": ("", ("misstate", "engine misfire")),
    "misfire_cut": ("", ("misstateoffiv", "engine misfire cylinder cut")),
    "vanos_limp": ("", ("vanoslimphome", "vanos limp home")),
    "overboost": ("", ("obprotstate", "over boost protection")),
    "ff_limp": ("", ("fferrstate", "flex fuel limp home")),
    "mil": ("", ("milstate", "checkenginelig", "check engine light")),
    "eml": ("", ("emlstate", "emllight", "engine malfunction light", "eml light")),
    "asc": ("", ("tqintvasr", "state_tq_intv", "torque intervention asr", "asc/dsc torque intervention")),
}
for _n in range(1, 7):
    CHANNELS[f"iga{_n}"] = ("deg", (f"iga{_n}", f"ignition{_n}", f"ignition angle cyl {_n}"))
    CHANNELS[f"knk{_n}"] = ("deg", (f"igaknk{_n}", f"ovigaknk{_n}", f"knock correction cyl {_n}",
                                    f"knock retard cyl {_n}", f"knock retard cylinder {_n}"))

STATE_TRUE = {"on": 1.0, "off": 0.0, "true": 1.0, "false": 0.0, "yes": 1.0, "no": 0.0}
JOIN_GAP = 2.0  # s between recordings joined in one file, enough to restart every settling time
TIME_NAMES = ("timestamp_utc", "time", "timestamp", "elapsed time", "time elapsed", "logtime", "log time")


# ============================================================================ small safe arithmetic

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.BitAnd: lambda a, b: float(int(a) & int(b))}


def compile_eq(eq: str) -> Callable[[Dict[str, float]], float]:
    """An ADX conversion such as '0.75*X-48' or 'X&8191'. Walks the syntax tree; never eval."""
    if len(eq) > 300:
        raise LogError(f"equation too long: {eq[:40]}...")
    try:
        tree = ast.parse(eq.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError) as error:
        raise LogError(f"cannot read the equation {eq!r}") from error

    def build(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            v = float(node.value)
            return lambda env: v
        if isinstance(node, ast.Name):
            name = node.id
            return lambda env: env[name]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            f, sign = build(node.operand), -1.0 if isinstance(node.op, ast.USub) else 1.0
            return lambda env: sign * f(env)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            a, b, op = build(node.left), build(node.right), _OPS[type(node.op)]
            return lambda env: op(a(env), b(env))
        raise LogError(f"equation {eq!r} uses something other than + - * / &")

    fn = build(tree)

    def run(env):
        try:
            return fn(env)
        except (ZeroDivisionError, OverflowError, ValueError, KeyError):
            return NAN
    return run


# ============================================================================ ADX and XDL

XDL_DIR, XDL_ENTRY, XDL_FRAME = 44, 51, 12
ADX_SHARE = 0.85  # of a CSV's columns that its own ADX names at least [assumed]


class AdxValue(NamedTuple):
    id: str
    title: str
    unit: str
    offset: int
    width: int
    lsb: bool
    signed: bool
    equation: Optional[str]  # None: read through a lookup table, not decoded
    links: Dict[str, str]  # variable -> idhash of another value
    natives: List[str]  # variables that hold this value's own raw number


class Adx:
    def __init__(self, path: str):
        root = md.parse_xml(md.read_file(path, MAX_XML, "an ADX definition"), path)
        if root.tag != "ADXFORMAT":
            raise LogError(f"{path}: not an ADX file")
        d = root.find("ADXHEADER/DEFAULTS")
        lsb = d is not None and d.get("lsbfirst") == "1"
        replies = [c for c in root.findall("ADXCLISTENPACKET") if c.get("id") == "DATAREPLY"]
        if not replies:
            raise LogError(f"{path}: no DATAREPLY packet in this ADX")
        try:
            self.reply_hash = int(replies[0].get("idhash"), 16)
            self.size = int(replies[0].findtext("packetsize"))
            self.values: Dict[str, AdxValue] = {}  # by idhash
            self.bits: List[Tuple[str, int, int, int]] = []
            self.states: List[str] = []  # ids and titles of the bits
            for el in root:
                if el.findtext("parentcmdidhash") is None or int(el.findtext("parentcmdidhash"), 16) != self.reply_hash:
                    continue
                if el.tag == "ADXBITMASK":
                    self.states += [el.get("id") or "", el.get("title") or ""]
                    self.bits.append((el.get("id"), int(el.findtext("packetoffset"), 16),
                                      int(el.findtext("operand"), 16), int(el.findtext("result") or "0", 16)))
                elif el.tag == "ADXVALUE":
                    m = el.find("MATH")
                    flags = int(el.findtext("flags") or "0", 16)
                    links = {v.get("varID"): v.get("linkIDHash") for v in m.findall("VAR") if v.get("type") == "link"}
                    natives = [v.get("varID") for v in m.findall("VAR") if v.get("type") == "native"]
                    width = int(el.findtext("sizeinbits") or "8")
                    if width not in (8, 16, 32):
                        raise ValueError(f"{el.get('id')} is {width} bits wide")
                    self.values[el.get("idhash")] = AdxValue(
                        el.get("id"), el.get("title") or "", unit_of(el.findtext("units") or ""), int(el.findtext("packetoffset") or "0", 16),
                        width // 8, lsb or bool(flags & 2), bool(flags & 1),
                        None if m.get("lookupidhash") else m.get("equation"), links, natives)
            ids = [v.id for v in self.values.values()] + [b[0] for b in self.bits]
            if not 0 <= self.reply_hash < 2 ** 32 or None in ids:
                raise ValueError("an id is missing or out of range")
        except (TypeError, ValueError, AttributeError) as error:
            raise LogError(f"{path}: unreadable ADX entry: {error}") from error

    def decode(self, packets: List[bytes]) -> Tuple[List[str], List[str], List[List[float]]]:
        fns = {h: compile_eq(v.equation) for h, v in self.values.items() if v.equation}

        def usable(h, seen=()):
            return h in fns and h not in seen and all(usable(x, seen + (h,)) for x in self.values[h].links.values())

        keep = [h for h, v in self.values.items() if usable(h) and v.offset + v.width <= self.size]
        cols = [array.array("d") for _ in keep]
        bits = [b for b in self.bits if b[1] < self.size]
        bcols = [array.array("d") for _ in bits]
        for p in packets:
            done: Dict[str, float] = {}

            def value(h):
                if h not in done:
                    v = self.values[h]
                    env = {k: value(x) for k, x in v.links.items()}
                    raw = p[v.offset:v.offset + v.width]
                    env.update(dict.fromkeys(v.natives, float(int.from_bytes(raw, "little" if v.lsb else "big",
                                                                             signed=v.signed))))
                    done[h] = fns[h](env)
                return done[h]

            for col, h in zip(cols, keep):
                col.append(value(h))
            for col, (_, off, operand, result) in zip(bcols, bits):
                col.append(1.0 if p[off] & operand == result else 0.0)
        names = [self.values[h].id for h in keep] + [b[0] for b in bits]
        units = [self.values[h].unit for h in keep] + [""] * len(bits)
        return names, units, cols + bcols


def units_from_adx(log: Log, path: str) -> None:
    """Give the columns of a CSV that state no unit the unit of the ADX value with their id or title. The definitions share
    many names but not the units, so an ADX that misses many columns is not used."""
    named: Dict[str, set] = {}
    adx = Adx(path)
    for value in adx.values.values():
        for name in (value.id, value.title):
            named.setdefault(norm(name), set()).add(value.unit)
    states, added = set(map(norm, adx.states)), {*TIME_NAMES, *CHANNELS["wb1"][1], *CHANNELS["wb2"][1]}
    own = [x for x in map(norm, log.names) if x not in added]  # time and wideband come from elsewhere
    known = sum(x in named or x in states for x in own)
    if known < ADX_SHARE * len(own):
        log.notes.append(f"WARNING: {Path(path).name} names only {known} of {len(own)} columns: not the ADX of this log? Its "
                         "units are not used")
        return
    taken = 0
    for i, name in enumerate(log.names):
        units = named.get(norm(name), ())
        if not log.units[i] and len(units) == 1 and "" not in units:
            log.units[i], = units
            taken += 1
    log.notes.append(f"units of {taken} columns taken from {Path(path).name}")


def read_xdl(raw: bytes, path: str, adx: Adx, notes: List[str]):
    if len(raw) < XDL_DIR:
        raise LogError(f"{path}: too short for a TunerPro .xdl")
    version, header = struct.unpack_from("<II", raw)
    count, = struct.unpack_from("<I", raw, XDL_DIR - 4)
    if version != 3 or header != XDL_DIR + count * XDL_ENTRY or header > len(raw):
        raise LogError(f"{path}: not an XDL version 3 with a command directory; export CSV from TunerPro instead")
    want = struct.pack("<I", adx.reply_hash) + b"DATAREPLY\0"
    index = next((i for i in range(count) if raw.startswith(want, XDL_DIR + i * XDL_ENTRY)), None)
    if index is None:
        raise LogError(f"{path}: the log has no DATAREPLY command with this ADX's id; use the ADX that recorded it")
    packets, times, other, pos = [], [], 0, header
    while pos + XDL_FRAME <= len(raw):
        nxt, ms = struct.unpack_from("<II", raw, pos)
        end = nxt or len(raw)
        short = raw[pos + 8] == index and end == len(raw) and end - pos - XDL_FRAME < adx.size
        if short or not pos + XDL_FRAME <= end <= len(raw):
            notes.append("the last frame is cut off or damaged; rows before it are kept")
            break
        if raw[pos + 8] == index and end - pos - XDL_FRAME == adx.size:
            packets.append(raw[pos + XDL_FRAME:end])
            times.append(float(ms))
        else:
            other += 1
        pos = end
    if not packets:
        raise LogError(f"{path}: no {adx.size}-byte data packets; this ADX is not the one that recorded the log")
    if other:
        notes.append(f"{other} frames of other commands or sizes skipped")
    outside = [v.id for v in adx.values.values() if v.equation and v.offset + v.width > adx.size]
    if outside:
        notes.append(f"left out: {', '.join(outside)} run past the {adx.size}-byte packet of this ADX "
                     "(the MS42 v1.7 and MS43 v2.5 files have such channels)")
    names, units, cols = adx.decode(packets)
    return ["Time"] + names, ["ms"] + units, [times] + cols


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


def parse_number(cell: str, sep: str) -> float:
    s = cell.strip()
    if not s:
        return NAN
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
        raise LogError(f"{path}: binary data, not a CSV log (an .xdl needs --adx)")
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
        parse_csv(log, text_lines(raw, log.path))
    except csv.Error as error:
        raise LogError(f"{log.path}: {error}") from error


def parse_csv(log: Log, lines: Iterator[str]) -> None:
    """Names, units and columns, row by row: a log of an hour does not fit in memory as text cells."""
    top = list(itertools.islice(lines, 40))
    sep, h = find_header(top, log.path)
    table = itertools.islice(csv.reader(itertools.chain(top, lines), delimiter=sep), h, None)
    header = [c.strip() for c in next(table)]
    while header and not header[-1]:
        header.pop()
    width = len(header)
    first = next(table, [])
    units = [""] * width
    if any(math.isfinite(parse_number(c, sep)) or math.isfinite(parse_clock(c)) for c in first[:width]):
        table = itertools.chain([first], table)
    else:
        units = ([c.strip() for c in first] + units)[:width]
    log.names = header
    log.units = [u or unit_of(n) for n, u in zip(header, units)]
    log.units = [unit_of(u) or u for u in log.units]
    log.fmt = {"\t": "tab", ";": "semicolon CSV", ",": "CSV"}[sep]
    if header[0] == "timestamp_utc":
        log.fmt = "MS43 Tuner CSV"
    elif norm(header[0]) == "time" and log.units[0].lower().startswith("msec"):
        log.fmt = "RomRaider CSV"
    log.cols = cols = [array.array("d") for _ in range(width)]
    quoted, bad = [False] * width, 0
    for row in table:
        if sep == ",":
            for k, cell in enumerate(row[:width]):
                if "," in cell:
                    quoted[k] = True
        if len(row) < width or any(c.strip() for c in row[width:]):
            bad += 1
            continue
        if row[0].strip() == header[0] and [c.strip() for c in row[:width]] == header:
            log.notes.append(f"the header repeats at row {len(cols[0])}: two logs joined")
            continue
        for k, (col, cell) in enumerate(zip(cols, row)):
            v = parse_number(cell, sep)
            if not math.isfinite(v):
                v = parse_clock(cell)
                if math.isfinite(v):
                    log.clocks.add(k)
            col.append(v)
    if bad:
        log.notes.append(f"{bad} rows with the wrong number of cells skipped")
    if any(quoted):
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
        twins = [k for k, n in enumerate(names) if n == names[i] and k != i and repr(log.cols[k]) != repr(log.cols[i])]
        if twins:
            log.notes.append(f"WARNING: {len(twins) + 1} columns are named {log.names[i]!r} and differ; {key} uses the "
                             f"first (column {i + 1}). Rename the other one in the file to use it")


def convert_units(log: Log) -> None:
    """Pressures to kPa (the MS43 and MS42 definitions log hPa, MS43X001 kPa), temperatures to C, trims to percent."""
    for key in ("map", "map_req", "amp"):
        k = log.keys.get(key)
        if k is None:
            continue
        live = [v for v in log.cols[k] if math.isfinite(v)]
        unit, why = known_unit(log.units[k]), "from its unit"
        if unit not in PRESSURE:
            if norm(log.names[k]) in ("mapcalculated", "manifold air pressure calculated", "hpa"):
                unit, why = "hPa", "from the ADX id"
            else:
                mid = percentile([v for v in live if v > 0], 50)
                unit = "hPa" if mid > 250 else "bar" if mid < 4 else "kPa"
                why = "from the size of its numbers [assumed]"
        if live and min(live) < 0:
            log.notes.append(f"WARNING: {log.names[k]!r} goes below zero, so it is gauge pressure and not used as "
                             f"{key}: the ECU's axes are absolute")
            del log.keys[key]
            continue
        if unit != "kPa" or "assumed" in why:
            log.cols[k] = [v * PRESSURE[unit] for v in log.cols[k]]
            log.notes.append(f"{log.names[k]!r} read as {unit} ({why})" +
                             ("" if unit == "kPa" else " and converted to kPa"))
        log.units[k] = "kPa"
    for key in ("iat", "clt", "oil_temp"):
        k = log.keys.get(key)
        if k is not None and known_unit(log.units[k]) == "F":
            log.cols[k] = [(v - 32) / 1.8 for v in log.cols[k]]
            log.units[k] = "C"
            log.notes.append(f"{log.names[k]!r} converted from F to C")
    k = log.keys.get("gear")
    if k is not None:  # MS43X001 logs byte / 32: the gear plus the top bits of engine speed as a fraction
        log.cols[k] = [math.floor(v) if math.isfinite(v) else v for v in log.cols[k]]
    # --map can give one column to both banks: convert it once
    trims = list(dict.fromkeys(log.keys[k] for k in ("stft1", "stft2", "ltft1", "ltft2") if k in log.keys))
    vals = [v for k in trims for v in log.cols[k] if math.isfinite(v)]
    named = ", ".join(log.names[k] for k in trims)
    if vals and not any(known_unit(log.units[k]) or norm(log.names[k]) in ("lam1", "lam2", "tiadfac1", "tiadfac2")
                        for k in trims):
        if min(vals) >= 0.5 and max(vals) <= 1.5:
            for k in trims:
                log.cols[k] = [(v - 1) * 100 for v in log.cols[k]]
            log.notes.append(f"{named} read as factors around 1 and converted to percent, 1.04 = +4% (from the size of "
                             "their numbers [assumed]; name the columns with (%) if they are percent)")
        elif 0 < max(map(abs, vals)) <= 0.5:
            log.notes.append(f"WARNING: {named} never pass 0.5 and state no unit; read as percent [assumed]. If they "
                             "are fractions, every trim here is 100 times too small")
    for k in trims:
        ends = sum(v <= -49.99 or v >= 49.6 for v in log.cols[k])
        if ends:  # raw 0 and raw 255 or 65535 of the ADX scaling
            log.cols[k] = [NAN if v <= -49.99 or v >= 49.6 else v for v in log.cols[k]]
            log.notes.append(f"WARNING: {log.names[k]!r} is at an end of its raw range in {ends} rows: no trim; "
                             "ignored")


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
    log.time, log.time_source = out, f"column {log.names[k]!r}"
    if n > len(blocks):
        log.notes.append(f"{n - len(blocks)} rows repeat the time stamp before them or have none: rows of one stamp "
                         "are spread evenly [assumed]")
    if back > 1:
        log.notes.append(f"the time goes back in {back - 1} place(s), so logs were joined; a gap of {JOIN_GAP:g} s is "
                         "put there")


def read_log(path: str, adx: Optional[str] = None, overrides: Sequence[str] = (), rate_hz: float = 25.0) -> Log:
    p = Path(path)
    if not p.is_file():
        raise LogError(f"{path}: no such file")
    if p.stat().st_size > MAX_LOG:
        raise LogError(f"{path}: larger than {MAX_LOG} bytes")
    log, raw = Log(path), p.read_bytes()
    if p.suffix.lower() == ".adl":
        raise LogError(f"{path}: TunerPro .adl is not read; open it in TunerPro and export CSV")
    if p.suffix.lower() == ".xdl":
        if not adx:
            raise LogError(f"{path}: an .xdl holds raw packets; give the ADX that recorded it with --adx")
        log.names, log.units, log.cols = read_xdl(raw, path, Adx(adx), log.notes)
        log.fmt = "TunerPro XDL"
    else:
        read_csv(log, raw)
        if adx:
            units_from_adx(log, adx)
    match_channels(log, overrides)
    build_time(log, rate_hz)
    convert_units(log)
    return log


# ============================================================================ XDF and bin

class Table(NamedTuple):
    """One XDF item with its axes. data[row][col]; rows follow the y axis, columns the x axis."""
    name: str
    x: List[float]
    y: List[float]
    xunit: str
    yunit: str
    xname: str  # title of the linked axis item, or ''
    yname: str
    data: List[List[float]] = []
    scale: float = 0.0  # value of one raw step
    high: Optional[float] = None  # largest value the definition allows


class Xdf:
    """What an analysis reads from an image, through ms43_defs. notes: what does not fit cleanly."""

    def __init__(self, xdf: str, image: str, software: str = "", strict: bool = False):
        self.img = md.open_image(image)
        md.need_family(self.img)
        self.defs = md.load_xdf(xdf, software)
        self.notes = list(self.defs.notes)
        need = f"needed: a definition for {self.img.software}, {self.img.size_text}"
        state = f"if it is for {self.img.software}, add --xdf-is {self.img.software}"
        fits, why = self.defs.fit(self.img)
        if fits is False or fits is None and strict:
            raise LogError(f"{xdf} does not fit {image}: {why}; {need if fits is False else state}")
        if fits is None:
            self.notes.append(f"{why}; only the size was compared with the image ({state})")
        scale = self.defs.load_scale(self.img)
        if scale and strict and not software:
            raise LogError(f"{xdf} may not fit {image}: {scale}. No changes are made from it; {state}")
        if scale:
            self.notes.append(f"WARNING: {scale}")

    def has(self, name: str) -> bool:
        return bool(self.defs.find(name))

    def item(self, name: str) -> md.Item:
        hits = self.defs.find(name)
        if len(hits) != 1:
            raise LogError(self.defs.ambiguous(hits) or self.defs.unknown(name))
        return hits[0]

    def values(self, name: str) -> List[float]:
        """The values of an item, row by row."""
        out = self.defs.values(self.item(name), self.img.data)
        if None in out:
            raise LogError(f"{name}: the definition gives no value for some of its stored numbers")
        return out

    def _axis(self, item: md.Item, which: str) -> Tuple[List[float], str, str]:
        view = self.defs.axis(item, which, self.img.data)
        if view is None:
            return [0.0], "", ""
        if None in view.values:
            axis = getattr(item, which)
            if axis.linked or axis.own:
                raise LogError(f"{item.name}: the {which} axis cannot be read" + (f" ({view.note})" if view.note else ""))
            return [float(k) for k in range(len(view.values))], view.unit, ""  # labels that are text
        return view.values, view.unit, view.name

    def axes(self, name: str) -> Table:
        """A table's axes without its values (some conversions need more than the value itself)."""
        item = self.item(name)
        (x, xunit, xname), (y, yunit, yname) = self._axis(item, "x"), self._axis(item, "y")
        return Table(item.name, x, y, xunit, yunit, xname, yname)

    def table(self, name: str) -> Table:
        item, flat = self.item(name), self.values(name)
        return self.axes(name)._replace(data=[flat[k:k + item.cols] for k in range(0, len(flat), item.cols)],
                                        scale=self.defs.step(item, self.img.data, 0) or 0.0, high=item.high)

    def constant(self, name: str) -> Optional[float]:
        return self.values(name)[0] if self.has(name) else None


def open_xdf(log: Log, args, strict: bool = False) -> Optional[Xdf]:
    """The definition with its image, or None when neither is given; its notes join those of the log. strict: refuse
    a pair that may not belong together."""
    if not args.xdf and not args.bin and not strict:
        return None
    if not args.xdf or not args.bin:
        raise LogError("give both --xdf and --bin (the definition and the image that was running)")
    xdf = Xdf(args.xdf, args.bin, args.xdf_is, strict)
    log.notes += xdf.notes
    return xdf


def axis_kind(unit: str, values: Sequence[float], name: str) -> str:
    u, name = unit.lower(), name.split("__")[0]  # after "__" comes the table the axis belongs to
    if u in ("rpm", "1/min", "u/min") or re.match(r"ldpm?_n(_|$)", name):
        return "rpm"
    if u in ("kpa", "hpa", "mbar") or "_map" in name:
        return "map"
    if u.startswith("mg/st") or "_maf" in name or "_lm_" in name:
        return "maf"
    return "rpm" if values and max(values) > 3000 and min(values) >= 0 else "?"


def axis_in_log_unit(values: Sequence[float], unit: str, kind: str) -> List[float]:
    """The breakpoints in the unit of the log channel: MAP axes to kPa, as convert_units does with the channel."""
    factor = PRESSURE.get(known_unit(unit), 1.0) if kind == "map" else 1.0
    return [v * factor for v in values]


def load_key(log: Log, kind: str, axis_name: str, table: str = "") -> Tuple[str, str]:
    """(channel key, note) for the load axis of a table. The axis name says which load it is, else the table's."""
    if kind == "map":
        if not log.has("map"):
            raise LogError(f"the axis {axis_name or 'kPa'} needs the manifold pressure; none matched (--map map=...)")
        return "map", ""
    wanted = next((key for word, key in (("iga", "load_ign"), ("ivvt", "load_ivvt"), ("mmv", "load_mmv"),
                                         ("mes", "load")) if word in axis_name), "") or \
        next((key for start, key in (("ip_iga", "load_ign"), ("ip_cam", "load_ivvt"), ("ip_ti", "load_ti"),
                                     ("ip_af_target", "load_ti")) if table.startswith(start)), "")
    note = "" if wanted or not axis_name else \
        f"the name of {axis_name} does not say which load it takes: load_ti used [assumed] (--load-channel)"
    wanted = wanted or "load_ti"
    if log.has(wanted):
        return wanted, note
    if log.has("load"):
        return "load", (f"{wanted} not logged: the unfiltered load is used, which differs from the load the ECU looks "
                        "up in transients")
    raise LogError(f"the load axis {axis_name or 'mg/stk'} needs a load channel; none matched (--map {wanted}=...)")


def lookup_table(xdf: Xdf, name: str) -> Table:
    """A table fit for interpolation; refused when an axis does not increase or does not fit the values."""
    t = xdf.table(name)
    if len(t.y) != len(t.data) or any(len(row) != len(t.x) for row in t.data) or \
            any(b <= a for axis in (t.x, t.y) for a, b in zip(axis, axis[1:])):
        raise LogError(f"{name}: an axis is not increasing or does not fit the table; does the XDF belong to this bin?")
    return t


def lookup(t: Table, x: float, y: float) -> float:
    return sum(wx * wy * t.data[r][c] for r, wy in md.weights(t.y, y) for c, wx in md.weights(t.x, x))


def injection_load(log: Log) -> str:
    """The key of the load that fuel is looked up by, or the unfiltered load when only that is logged."""
    return "load_ti" if log.has("load_ti") else "load"


DEFAULT_TABLES = ("ip_map_ve_1__map__n", "ip_ti_tco_2_pl_ivvt_1__n__maf")


class Grid:
    """The rpm and load breakpoints an analysis is grouped by, and the channels on them."""

    def __init__(self, log: Log, args, xdf: Optional[Xdf]):
        self.notes: List[str] = []
        rpm_axis = load_axis = None
        unit = axis_name = name = ""
        if xdf is not None:
            name = args.table or next((t for t in DEFAULT_TABLES if xdf.has(t)), None)
            if args.rpm_axis or args.load_axis:
                name = ""
                if not (args.rpm_axis and args.load_axis):
                    raise LogError("give --rpm-axis and --load-axis together")
                rpm_axis, load_axis = xdf.values(args.rpm_axis), xdf.values(args.load_axis)
                unit, axis_name = xdf.item(args.load_axis).unit(), xdf.item(args.load_axis).name
                self.source = f"{args.rpm_axis} and {args.load_axis}"
            elif name:
                t = xdf.axes(name)
                name = t.name
                kx, ky = axis_kind(t.xunit, t.x, t.xname), axis_kind(t.yunit, t.y, t.yname)
                if (kx == "rpm") == (ky == "rpm") or not {kx, ky} & {"maf", "map"}:
                    raise LogError(f"{name} is not an rpm by load table; give --rpm-axis and --load-axis")
                rpm_axis, load_axis = (t.x, t.y) if kx == "rpm" else (t.y, t.x)
                unit, axis_name = (t.yunit, t.yname) if kx == "rpm" else (t.xunit, t.xname)
                self.source = f"axes of {name}"
            else:
                raise LogError("no default table in this XDF; give --table or --rpm-axis and --load-axis")
            kind = axis_kind(unit, load_axis, axis_name)
            in_file, load_axis = list(load_axis), axis_in_log_unit(load_axis, unit, kind)
            if load_axis != in_file:
                self.notes.append(f"{axis_name} is in {unit} in the definition; its breakpoints are shown in kPa")
        elif args.table or args.rpm_axis or args.load_axis:
            raise LogError("--table and --rpm-axis/--load-axis need --xdf and --bin")
        else:
            kind = "map" if args.load_channel == "map" else "maf"
        if args.load_channel:
            if not log.has(args.load_channel):
                raise LogError(f"--load-channel {args.load_channel}: not in the log")
            self.load_key = args.load_channel
        else:
            self.load_key, note = load_key(log, kind, axis_name, name or "")
            if note:
                self.notes.append(note)
        if rpm_axis is None:
            rpm_axis = parse_bins(args.rpm_bins) or auto_bins(log.col("rpm"), 500)
            load_axis = parse_bins(args.load_bins) or auto_bins(log.col(self.load_key), 10 if kind == "map" else 50)
            self.source = "--rpm-bins/--load-bins" if args.rpm_bins and args.load_bins else \
                "bins made from the log data, NOT the ECU's axes (give --xdf and --bin)"
        self.rpm_axis, self.load_axis = rpm_axis, load_axis
        for axis in (rpm_axis, load_axis):
            if not axis or any(b <= a for a, b in zip(axis, axis[1:])):
                raise LogError("an axis is empty or not increasing; check --xdf, --bin and the bins")

    def cells(self, rows: List[Tuple[float, float, float]]) -> List[List[List[float]]]:
        """Values of (rpm, load, value) rows collected in the nearest breakpoint cell, [load][rpm]."""
        out = [[[] for _ in self.rpm_axis] for _ in self.load_axis]
        for r, load, v in rows:
            out[nearest(self.load_axis, load)][nearest(self.rpm_axis, r)].append(v)
        for what, axis, k in (("rpm", self.rpm_axis, 0), (self.load_key, self.load_axis, 1)):
            n = sum(row[k] > axis[-1] for row in rows)
            if n:
                self.notes.append(f"{n} rows have {what} above the last breakpoint {fmt(axis[-1])} (up to "
                                  f"{fmt(max(row[k] for row in rows), 1)}); they are counted in the end cells")
        return out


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


# ============================================================================ helpers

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


def fuel_cut(log: Log, min_rpm: float) -> Tuple[List[bool], str]:
    """(rows without fuel, note): the ECU's flag, or no injection time while the engine turns."""
    run, puc = running(log, min_rpm), log.col("puc")
    ti = next((c for c in (log.col(k) for k in ("ti", "ti1", "ti2")) if c is not None), None)
    if puc is not None or ti is not None:
        return [r and (puc is not None and puc[i] > 0.5 or ti is not None and ti[i] <= 0.05)
                for i, r in enumerate(run)], ""
    pedal = log.col("pedal")
    low = min((v for v in pedal or [] if finite(v)), default=NAN)
    if not low < 3:
        return [False] * log.n, ("WARNING: no fuel cut flag, injection time or closed pedal in the log: overrun is "
                                 "not seen")
    return [r and pedal[i] <= low + 0.5 and log.col("rpm")[i] > 1500 for i, r in enumerate(run)], \
        "no fuel cut flag or injection time logged: a closed pedal above 1500 rpm is taken as fuel cut [assumed]"


def flat_top(log: Log, key: str) -> List[Tuple[int, int]]:
    """Stretches of 0.5 s at the channel's highest value while rpm moves by 300: a sensor or limit that clips [assumed]."""
    col, rpm = log.col(key), log.col("rpm")
    vals = [v for v in col or [] if finite(v)]
    if not vals or min(vals) == max(vals) or key == "map" and max(vals) <= 105:  # full throttle at ambient is flat
        return []
    top = max(vals)
    return [(a, b) for a, b in runs([v == top for v in col])
            if b - a >= 5 and log.time[b] - log.time[a] >= 0.5 and peak(rpm, a, b) - peak(rpm, a, b, min) >= 300]


def throttle(log: Log) -> Tuple[str, Optional[List[float]]]:
    for key in ("pedal", "tps"):
        c = log.col(key)
        vals = [v for v in c or [] if finite(v)]
        if vals and max(vals) > min(vals):
            return key, c
    return "", None


# ============================================================================ lambda

SUSPECT = 1 / 1.4  # a full load target under this lambda is no tune but a wrong number [assumed]
STOCK_FACTOR = ("Stock files hold 0 to 0.15 on MS42 and 0.08 to 0.22 on MS43; raw MS43 numbers pasted into MS42 read about 0.6 "
                "too high")
RICH = 0.97  # a target under this lambda is an enrichment [assumed]
FULL_SHARE = 0.8  # of the highest throttle in the log, counted as full load when nothing better is logged [assumed]
AFTER_CUT = 0.5  # s after a fuel cut in which the wideband still sees air [assumed]
WB_RANGE = {"lambda": (0.65, 1.35), "AFR": (9.5, 19.8)}


def lambda_or_afr(col: Sequence[float], label: str) -> str:
    """Lambda and AFR numbers do not overlap, so their size tells them apart."""
    mid = percentile([v for v in col if finite(v) and v > 0], 50)
    if 0.5 <= mid <= 1.7:
        return "lambda"
    if 7 <= mid <= 23:
        return "AFR"
    raise LogError(f"{label!r} (median {fmt(mid)}) is neither lambda nor AFR: give --wb-unit, or --wb-volts if it is "
                   "a voltage")


def wideband(log: Log, args, clip: bool = True) -> Tuple[Dict[int, List[float]], List[str]]:
    """{bank: measured lambda per row} from the columns or voltages given. Empty when none. clip drops readings
    outside WB_RANGE, where a wideband is at its end, in free air or not warm."""
    notes, out = [], {}
    volts = parse_bins(args.wb_volts) if args.wb_volts else None
    if volts and (len(volts) != 2 or not volts[1] or args.wb_unit == "auto"):
        raise LogError("--wb-volts takes two numbers, value at 0 V and change per V, and needs --wb-unit afr or lambda")

    def keys(family: str, units: Sequence[str]) -> Dict[int, str]:
        both = ((bank, f"{family}{bank}") for bank in (1, 2))
        return {bank: k for bank, k in both if log.has(k) and known_unit(log.units[log.keys[k]]) in units}

    if volts:
        found = keys("wb", ("V",)) or keys("dls", ("V",)) or keys("wb", ("",)) or keys("dls", ("",))
        if not found and keys("wb", ("lambda", "AFR")):
            raise LogError("the wideband column is already lambda or AFR: leave --wb-volts out")
    else:
        found = keys("wb", ("lambda", "AFR", "V", "")) or keys("dls", ("lambda", "AFR"))
    for bank, key in found.items():
        col, label, stated = log.col(key), log.label(key), known_unit(log.units[log.keys[key]])
        if volts:
            live = [v for v in col if finite(v)]
            if live and (max(live) > 5.5 or not stated and "lambda" in label.lower() and
                         0.6 <= percentile(live, 50) <= 1.6):
                raise LogError(f"{label!r} (median {fmt(percentile(live, 50))}, max {fmt(max(live))}) does not look like a "
                               "0 to 5 V signal: leave --wb-volts out, or add (V) to the column name")
            ends = sum(not 0.03 < v < 4.95 for v in live)
            if ends:
                notes.append(f"WARNING: {label!r} is at 0 V or 5 V in {ends} rows: input open, controller off or at its "
                             "end; those rows are not used")
            col = [volts[0] + volts[1] * v if 0.03 < v < 4.95 else NAN for v in col]
        elif stated == "V":
            raise LogError(f"{label!r} is in volts: give --wb-volts \"value at 0 V,change per V\" "
                           "from the wideband controller's manual, and --wb-unit")
        unit = {"afr": "AFR"}.get(args.wb_unit, args.wb_unit) if args.wb_unit != "auto" else stated
        if not unit:
            unit = lambda_or_afr(col, label)
        how = f"{label!r}, read as {unit}" + (f" = {volts[0]:g} + {volts[1]:g} x V" if volts else "") + \
            ("" if args.wb_unit != "auto" or stated else " from the size of its numbers [assumed]") + \
            (f", / {args.wb_stoich:g} (--wb-stoich)" if unit == "AFR" else "")
        (lo, hi), stoich = WB_RANGE[unit], args.wb_stoich if unit == "AFR" else 1.0
        lam = [v / stoich if finite(v) and (lo <= v <= hi if clip else v > 0) else NAN for v in col]
        if not any(map(finite, lam)):
            notes.append(f"WARNING: wideband bank {bank}, {how}: no usable reading in the whole log, left out")
            continue
        out[bank] = lam
        notes.append(f"wideband bank {bank} from {how}")
        if key == "dls2" and guess_firmware(log).startswith("MS42"):
            notes.append("WARNING: the MS42 v1.7 ADX reads VOLTAGEDLS2 past the end of the packet; do not use it")
    return out, notes


def bank_gap(wb: Dict[int, List[float]]) -> float:
    """Median of bank 1 against bank 2 lambda, as a fraction; 0 with one bank."""
    if len(wb) < 2:
        return 0.0
    gaps = [a / b - 1 for a, b in zip(wb[1], wb[2]) if finite(a) and finite(b)]
    return percentile(gaps, 50) if gaps else 0.0


def curve(xdf: Xdf, name: str) -> Callable[[float], float]:
    """A table with one axis as a function of that axis."""
    t = lookup_table(xdf, name)
    return (lambda v: lookup(t, v, 0.0)) if len(t.x) > 1 else lambda v: lookup(t, 0.0, v)


def full_load(log: Log, xdf: Optional[Xdf]) -> Tuple[Optional[List[bool]], str]:
    """(rows with full load enrichment, how that was seen); None when nothing in the log shows it."""
    flag, pedal, rpm = log.col("fl"), log.col("pedal"), log.col("rpm")
    if flag is not None and any(map(finite, flag)):
        return [v > 0.5 for v in flag], f"flag {log.label('fl')!r}"
    if pedal is not None and rpm is not None and xdf and xdf.has("id_pvs_fl__n") and \
            known_unit(log.units[log.keys["pedal"]]) != "%":
        try:
            need = curve(xdf, "id_pvs_fl__n")
            return [finite(p) and finite(r) and p >= need(r) for p, r in zip(pedal, rpm)], "pedal above id_pvs_fl__n"
        except md.ToolError:
            pass
    key, thr = throttle(log)
    if thr is None:
        return None, ""
    top = peak(thr, 0, log.n - 1)
    return [top >= 50 and v >= FULL_SHARE * top for v in thr], \
        f"{key} at {FULL_SHARE * 100:.0f}% or more of its highest value, if that is 50 or more [assumed]"


def enrichment_lambda(log: Log, xdf: Optional[Xdf]) -> Tuple[Optional[List[float]], str]:
    """(lambda that the full load table asks for, in the full load rows, or None; source or reason). MS43 and MS42."""
    if not (xdf and xdf.has("ip_ti_fl__n") and log.has("rpm")):
        return None, ""
    full, how = full_load(log, xdf)
    if not full or not any(full):
        return None, ""
    if max(xdf.values("ip_ti_fl__n")) >= 1:  # MS42 can hold 0.996 and MS43 0.496
        return None, "ip_ti_fl__n not used as lambda target: this XDF shows it as raw numbers, not as a factor"
    extra = curve(xdf, "ip_ti_fl__n")
    return [1 / max(1 + extra(r), 0.1) if f and finite(r) else NAN for f, r in zip(full, log.col("rpm"))], \
        f"ip_ti_fl__n, 1/(1+x), compared only at full load ({how}); it holds when the base map gives lambda 1 [assumed]"


def target_lambda(log: Log, args, xdf: Optional[Xdf]) -> Tuple[Optional[List[float]], str]:
    """Commanded lambda per row, and where it came from. A constant belongs to one state only: a rich one to full load,
    lambda 1 to the rest; the other rows get no target."""
    if args.target_lambda:
        goal = args.target_lambda
        if not 0.5 <= goal <= 1.5:
            raise LogError(f"--target-lambda {goal:g} is not a lambda; divide the AFR by its stoich value")
        full, how = full_load(log, xdf)
        if full is None:
            return [goal] * log.n, (f"--target-lambda {goal:g}, compared with every row: no full load flag and no pedal or "
                                    "throttle that moves shows where it applies")
        rich = goal < RICH
        return [goal if f == rich else NAN for f in full], \
            f"--target-lambda {goal:g}, compared only {'at' if rich else 'outside'} full load ({how})"
    col = log.col("af_target")
    if col is None:
        return None, ""
    label, stated = log.label("af_target"), known_unit(log.units[log.keys["af_target"]])
    kind = lambda_or_afr(col, label)
    where = f"column {label!r}, read as {kind}" + \
        ("" if stated == kind else " from the size of its numbers [assumed]")
    if kind == "lambda":
        return col, where
    known = args.stoich or (xdf.constant("c_af_stoich_ron98") if xdf else None)
    stoich = known or 14.7
    out = [v / stoich for v in col]
    where += f", / stoich {stoich:g}" + (" (--stoich)" if args.stoich else " (c_af_stoich_ron98)" if known else " [assumed]")
    ff, e85 = log.col("ff"), xdf.constant("c_af_stoich_e85") if xdf else None
    if not args.stoich and ff is not None and e85 and any(finite(v) and v > 0.5 for v in ff):
        out = [v / (stoich + (e85 - stoich) * min(max(f, 0.0), 100.0) / 100.0) if finite(f) else NAN
               for v, f in zip(col, ff)]
        where += f", blended towards {e85:g} by the flex fuel percentage [assumed linear]"
    mid = percentile([v for v in out if finite(v) and v > 0], 50)
    if not 0.7 <= mid <= 1.2:
        raise LogError(f"{where} gives a median target of lambda {mid:.2f}: the stoich value does not belong to this "
                       "fuel; give --stoich")
    return out, where


def bank_cols(log: Log, name: str, bank: str) -> List[List[float]]:
    """The channel of one bank, or of both ("avg"), without a bank that has no numbers."""
    cols = [log.col(name + b) for b in ("12" if bank == "avg" else bank)]
    return [c for c in cols if c is not None and any(map(finite, c))]


def bank_mean(log: Log, name: str, bank: str) -> Optional[List[float]]:
    """Mean of bank_cols; a row where one bank is missing stays empty."""
    cols = bank_cols(log, name, bank)
    return [sum(row) / len(row) for row in zip(*cols)] if cols else None


def closed_loop(log: Log, bank: str) -> Optional[List[bool]]:
    """Rows where every bank asked for is under lambda control; None when that is not logged."""
    cols = bank_cols(log, "lamctl", bank)
    return [all(v > 0.5 for v in row) for row in zip(*cols)] if cols else None


def at_limit(log: Log, bank: str, xdf: Optional[Xdf]) -> Tuple[List[bool], float]:
    """(rows where a short term trim is at an end of the lambda controller, the upper end in percent)."""
    ends = [abs((xdf.constant(name) if xdf else None) or 28.0) for name in ("c_lam_max", "c_lam_min")]
    cols = bank_cols(log, "stft", bank)
    return [any(v >= ends[0] - 0.5 or v <= 0.5 - ends[1] for v in row) for row in zip(*cols)] or [False] * log.n, ends[0]


def trim_total(log: Log, bank: str, xdf: Optional[Xdf]) -> Tuple[Optional[List[float]], List[str]]:
    """Short term plus multiplicative long term trim in percent; positive adds fuel."""
    parts, notes = [], []
    for name, missing in (("stft", "short term trim not logged"),
                          ("ltft", "long term trim not logged: a learned correction is missing from the sum")):
        col = bank_mean(log, name, bank)
        if col is None:
            notes.append(missing)
        else:
            parts.append(col)
    if not parts:
        return None, ["no fuel trim channel matched"]
    total = [sum(row) for row in zip(*parts)]
    pegged, limit = at_limit(log, bank, xdf)
    if any(pegged):
        notes.append(f"WARNING: a short term trim is at its limit of {limit:.3g}% in {sum(pegged)} rows: the true error is "
                     "larger")
    if bank == "avg":
        each = [[v for v in trim_total(log, b, None)[0] or [] if finite(v)] for b in "12"]
        if all(each):
            mean = [sum(c) / len(c) for c in each]
            if abs(mean[0] - mean[1]) > 5:
                notes.append(f"WARNING: the banks differ, bank 1 mean {mean[0]:+.1f}%, bank 2 {mean[1]:+.1f}%: the average "
                             "hides that; look at --bank 1 and --bank 2")
    add = bank_mean(log, "ltadd", bank)
    top = max((abs(v) for v in add or [] if finite(v)), default=0.0)
    if top >= 0.02:
        notes.append(f"additive long term trim up to {top:.3f} ms is not in the percentage; it matters at "
                     "short injection times (idle)")
    return total, notes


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
    """A channel key, else an exact column name. time is in seconds from the start, as --from and --to are."""
    if key.lower() == "time":
        return log.time
    if key.lower() in log.keys:
        return log.col(key.lower())
    for i, n in enumerate(log.names):
        if n == key or norm(n) == norm(key):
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

CORE = ("rpm", "load", "map", "pedal", "iga", "ti", "stft1", "wb1", "iat", "clt")


def guess_firmware(log: Log) -> str:
    if log.has("vetable"):
        return "MS43X001 channels"
    if log.has("knk1") and (log.has("overlap") or log.has("load_ti")):
        return "MS42 extended log (knock retard per cylinder)"
    if log.has("load_ti") and log.has("overlap"):
        return "MS43 extended log (logging patch)"
    return "none of the three known channel sets: stock DS2 logging, a part of a log, or another ECU"


LOAD_SOURCE = {0: "MAP sensor", 1: "MAF sensor", 2: "alpha-N"}


def image_facts(log: Log, xdf: Xdf) -> dict:
    """What info says about the image: its software and load source. Notes a log of another software."""
    software, channels = xdf.img.software, guess_firmware(log)
    usual = {"43X001": "MS43X001", "0110C6": "MS42"}.get(software, "MS43 extended")
    if not channels.startswith(("none", usual)):
        log.notes.append(f"WARNING: the log has {channels}, the image is {software}: they do not belong together")
    conf = xdf.constant("c_conf_load")
    return {"software": software, "size": xdf.img.size_text,
            "load_source": "" if conf is None else f"{LOAD_SOURCE.get(int(conf), 'unknown')} (c_conf_load = {conf:g})"}


def cmd_info(log: Log, args) -> int:
    xdf = open_xdf(log, args)
    image = image_facts(log, xdf) if xdf else {}
    t = log.time
    steps = [b - a for a, b in zip(t, t[1:])]
    med = median_step(t)
    limit = max(args.gap, 3 * med)
    gaps = [(t[i], s) for i, s in enumerate(steps) if s > limit]
    run = running(log, args.min_rpm) if log.has("rpm") else [False] * log.n
    rpm = log.col("rpm")
    matched = {k: log.names[i] for k, i in sorted(log.keys.items())}
    unmatched = [n for i, n in enumerate(log.names) if i not in log.keys.values()]
    missing = [k for k in CORE if not log.has(k)]
    out = {"file": log.path, "format": log.fmt, "rows": log.n, "columns": len(log.names),
           "duration_s": t[-1] if t else 0.0, "rate_hz": 1 / med if med else NAN, "time_source": log.time_source,
           "running_s": sum(s for i, s in enumerate(steps) if run[i] and s <= limit),
           "max_rpm": max((v for v in rpm or [] if finite(v)), default=NAN), "channel_set": guess_firmware(log),
           "gaps": [{"at_s": a, "length_s": s} for a, s in gaps[:20]], "gap_count": len(gaps),
           "mapping": matched, "unmatched_columns": unmatched, "not_matched": missing, "image": image, "notes": log.notes}
    if args.json:
        emit(out)
        return 0
    print(f"{log.path}  [{log.fmt}] {out['channel_set']}")
    print(f"rows {log.n}, columns {len(log.names)}, duration {out['duration_s']:.1f} s, {out['rate_hz']:.1f} Hz; "
          f"time from {log.time_source}")
    print(f"engine running (rpm >= {args.min_rpm:g}) {out['running_s']:.1f} s, max rpm {fmt(out['max_rpm'])}")
    if image:
        print(f"image: {image['software']}, {image['size']}" +
              (f"; load from {image['load_source']}" if image["load_source"] else ""))
    print(f"gaps longer than {limit:.2f} s: {len(gaps)}" + "".join(f"\n  at {a:.2f} s: {s:.2f} s" for a, s in gaps[:10]))
    print("mapped:")
    for k, n in matched.items():
        print(f"  {k:12s} {n}")
    if unmatched:
        print("columns not mapped: " + ", ".join(unmatched))
    if missing:
        print("not found (map them if logged under another name): " + ", ".join(missing))
    for note in log.notes:
        print("note: " + note)
    return 0


def span(col: Sequence[float], rows: Sequence[bool]) -> float:
    """Highest minus lowest value in the rows; 0 when there are none."""
    vals = [v for v, r in zip(col, rows) if r and finite(v)]
    return max(vals) - min(vals) if vals else 0.0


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
        if stuck(log.cols[i], live):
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


# ============================================================================ MAP sensor fault, model ceiling

NEAR_LIMIT = 0.95  # share of c_map_max_diag that counts as close: MAP goes on rising between two rows [assumed]
STEP_LEFT = 0.85  # MAP falls to under this share in one or two rows; no real manifold does with an open throttle [assumed]
LEAVES = 0.25  # change of load / (MAP x VE) that no intake temperature makes at once [assumed]
TABLE_MATCH = 0.2  # how near the load must be to the throttle table's to count as taken from it [assumed]
FOLLOWS = 0.15  # change of load / (MAP x VE) that still counts as following MAP [assumed]
THROTTLE_TABLE = "ip_maf_1_diag__n__tps_av"
VO_TABLE = "ip_maf_vo_1__map__n"
FAULT_BASIS = ("load-fault, [assumed]: modelled, not measured on a car: how many samples the ECU waits, that MAP then shows a "
               "value calculated back from the load, and that the throttle table stays in use until a restart (the engine "
               "at 0 rpm for 1 s). Proof: stored DTC 8")


class Fault(NamedTuple):
    """MAP or load that breaks off: last good row, first row after it, last row concerned. switched: probably on the
    throttle table from there on; otherwise only an event."""
    good: int
    first: int
    last: int
    switched: bool
    text: str


def constant_kpa(xdf: Xdf, name: str) -> Optional[float]:
    v = xdf.constant(name)
    return None if v is None else v * PRESSURE.get(known_unit(xdf.item(name).unit()), 1.0)


def still_open(log: Log, a: int, b: int) -> bool:
    """Neither pedal nor throttle closed from row a to row b, and they were open."""
    cols = [c for c in (log.col("pedal"), log.col("tps")) if c is not None and finite(c[a]) and finite(c[b])]
    return bool(cols) and all(c[a] > 5 and c[b] >= 0.8 * c[a] for c in cols)


def map_step(log: Log, lo: int, hi: int, limit: float, step: float) -> Optional[Tuple[int, int]]:
    """(last row before, first row after) MAP drops at once from near the limit with the throttle still open."""
    t, mp, cut = log.time, log.col("map"), log.col("overboost")
    if not peak(mp, lo, hi) >= NEAR_LIMIT * limit:
        return None
    for b in range(lo + 1, hi + 1):
        for a in (b - 1, b - 2):
            if a < lo or not mp[b] <= STEP_LEFT * mp[a] or t[b] - t[a] > 3 * step * (b - a) or not still_open(log, a, b):
                continue
            before, after = bisect.bisect_left(t, t[a] - 0.5, lo), bisect.bisect_right(t, t[b] + 0.3, b, hi + 1)
            if peak(mp, before, a) >= NEAR_LIMIT * limit and not (cut and peak(cut, a, b) > 0.5) and \
                    median(mp[b:after]) <= 0.9 * mp[a]:
                falling = a == b - 1 and a > lo and mp[a] <= 0.95 * mp[a - 1]  # the drop took two rows
                return a - falling, b
    return None


def ve_ratio(log: Log, xdf: Xdf, vet: Optional[List[float]]) -> Optional[Callable[[int], float]]:
    """Row -> load / (MAP x VE), constant while the load comes from MAP but for the intake temperature. None when the VE
    table in use, a load or the tables are missing."""
    load, rpm, mp = log.col(injection_load(log)), log.col("rpm"), log.col("map")
    if vet is None or load is None:
        return None
    try:
        tables, _, _, flip = ve_tables(xdf)
    except md.ToolError:
        return None

    def ratio(i: int) -> float:
        if not (finite(vet[i]) and vet[i] >= 0.5 and finite(load[i]) and load[i] > 0 and finite(rpm[i]) and mp[i] >= 30):
            return NAN
        x, y = (mp[i], rpm[i]) if flip else (rpm[i], mp[i])
        ve = sum(w * lookup(tables[k], x, y) for k, w in table_weights(vet[i]))
        return load[i] / (ve * mp[i]) if ve > 0 else NAN
    return ratio


def load_leaves_map(log: Log, ratio: Callable[[int], float], lo: int, hi: int,
                    usable: Sequence[bool]) -> Optional[Tuple[int, int, float]]:
    """(last good row, first bad row, share) where ve_ratio changes for 1 s or more after a time in which it was
    constant. None as well when it never is: then the image did not run this log, or the load is not from MAP."""
    t, speed = log.time, rate(log, log.col("map"))
    seen = [(i, r) for i, r in ((i, ratio(i)) for i in range(lo, hi + 1) if usable[i] and not abs(speed[i]) > 40) if finite(r)]
    start = max(25, int(2 / median_step(t)))
    base = median(r for _, r in seen[:start])
    if len(seen) < 2 * start or not base > 0:
        return None
    good, last, off = 0, seen[0][0], []
    for k, (i, r) in enumerate(seen):
        if abs(r / base - 1) <= LEAVES:
            good += abs(r / base - 1) <= 0.1
            base += 0.01 * (r - base)  # follows the intake temperature
            last, off = i, []
            continue
        off.append((i, r / base))
        if k >= start and len(off) >= 10 and t[i] - t[off[0][0]] >= 1.0:
            if good < 0.9 * (k + 1 - len(off)):
                return None
            return last, off[0][0], median(share for _, share in off)
    return None


def after_break(log: Log, xdf: Xdf, ratio: Optional[Callable[[int], float]], good: int, first: int,
                last: int) -> Tuple[float, float, float]:
    """(load, load of the throttle table, change of load / (MAP x VE)) as medians of the first second after a break, with
    the throttle still open. Without the VE table in use the change is that of load / MAP."""
    tps, load, rpm, mp, t = log.col("tps"), log.col(injection_load(log)), log.col("rpm"), log.col("map"), log.time
    if load is None:
        return NAN, NAN, NAN
    end = min(last + 1, bisect.bisect_right(t, t[first] + 1.25))
    held = [i for i in range(bisect.bisect_left(t, t[first] + 0.25), end) if finite(rpm[i]) and still_open(log, first, i)]
    ratio = ratio or (lambda i: load[i] / mp[i] if mp[i] > 0 else NAN)
    before = median(ratio(i) for i in range(bisect.bisect_left(t, t[good] - 0.5), good + 1))
    share = median(ratio(i) for i in held) / before if before > 0 else NAN
    table = NAN
    if tps is not None and known_unit(log.units[log.keys["tps"]]) != "%" and xdf.has(THROTTLE_TABLE):
        try:
            tbl = lookup_table(xdf, THROTTLE_TABLE)
            flip = axis_kind(tbl.yunit, tbl.y, tbl.yname) != "rpm"
            table = median(lookup(tbl, *((rpm[i], tps[i]) if flip else (tps[i], rpm[i]))) for i in held if finite(tps[i]))
        except md.ToolError:
            pass
    return median(load[i] for i in held), table, share


def fault_text(log: Log, xdf: Xdf, ratio: Optional[Callable[[int], float]], step: Tuple[int, int], leaves: Optional[float],
               limit: float, hi: int) -> Tuple[bool, str]:
    """(switched to the throttle table, what happened) at a break. leaves: the change of load / (MAP x VE), or None for a
    step of MAP. A load that still follows MAP and misses the throttle table is no switch: then MAP itself fell."""
    good, first = step
    rpm, mp, t, key = log.col("rpm"), log.col("map"), log.time, injection_load(log)
    thr_key, thr = throttle(log)
    now, table, share = after_break(log, xdf, ratio, good, first, hi)
    match = abs(now - table) <= TABLE_MATCH * table
    back = peak(mp, first, min(bisect.bisect_right(t, t[first] + 1.0), hi + 1) - 1) >= 0.95 * mp[good]
    switched = leaves is not None or not (abs(share - 1) <= FOLLOWS and (back or finite(table) and not match))
    where = f"{rpm[good]:.0f} rpm" + (f", {thr_key} {thr[good]:.0f}" if thr else "")
    text = (f"load no longer follows MAP x VE: {(leaves - 1) * 100:+.0f}% from here on, at {mp[first]:.1f} kPa, {where}"
            if leaves is not None else
            f"MAP {mp[good]:.1f} -> {mp[first]:.1f} kPa in {t[first] - t[good]:.2f} s with the throttle open, {where}; "
            f"highest before {peak(mp, bisect.bisect_left(t, t[good] - 0.5), good):.1f}, c_map_max_diag {limit:.1f}")
    if finite(now):
        text += f"; {log.label(key)!r} {log.col(key)[good]:.0f} -> {now:.0f} mg/stk"
        if finite(table):
            text += f", {THROTTLE_TABLE} gives {table:.0f} there" + ("" if match or not switched else " (no match: look for "
                                                                     "another cause too)")
    if not switched:
        text += (". The load still follows MAP" + (" x VE" if ratio else "") + (" and MAP comes back" if back else "") +
                 ", so this is no switch to the throttle table: MAP itself fell. Look for a boost leak, a wastegate or "
                 "diverter valve that opens, or the sensor signal [assumed]")
    return switched, text


def fault_limit(xdf: Optional[Xdf]) -> Optional[float]:
    """c_map_max_diag in kPa where the MAP sensor is the load input, else None."""
    return constant_kpa(xdf, "c_map_max_diag") if xdf and xdf.constant("c_conf_load") in (0, None) else None


def load_faults(log: Log, args, xdf: Optional[Xdf]) -> Tuple[List[Fault], List[str]]:
    """What concerns the load sensor diagnosis of MS43X001 with load from MAP: probable switches to the throttle table (one
    at most between two starts of the engine), other steps of MAP near the limit, and MAP over the limit without one."""
    if xdf is None:
        return [], ["switch to the throttle table after a MAP sensor fault not checked: give --xdf and --bin"] \
            if log.has("vetable") else []
    limit = fault_limit(xdf)
    if limit is None or not (log.has("map") and log.has("rpm")):
        return [], []
    rpm, mp, t, n = log.col("rpm"), log.col("map"), log.time, log.n
    run, (cut, _) = running(log, args.min_rpm), fuel_cut(log, args.min_rpm)
    if xdf.constant("c_abc_inc_load") == 0:
        high = peak(mp, 0, n - 1)
        return [], [f"MAP reaches {high:.1f} kPa, above c_map_max_diag {limit:.1f}, but c_abc_inc_load is 0: the ECU sees no "
                    "sensor fault and does not switch"] if high > limit else []
    vet = [args.ve_table] * n if getattr(args, "ve_table", None) else log.col("vetable")
    ratio, found, notes = ve_ratio(log, xdf, vet), [], []
    if ratio is None:
        notes.append("whether the load follows MAP x VE is not checked, " + (
            "the VE table in use is not logged" if vet is None else "no load or no VE tables to read") +
            ": a load sensor fault shows only as a step of MAP")
    stops = [b + 1 for a, b in runs([finite(v) and v < 50 for v in rpm]) if t[b] - t[a] >= 1.0 and b + 1 < n]
    usable = [r and not c and finite(m) for r, c, m in zip(run, cut, mp)]
    sample = median_step(t)
    for lo, end in zip([0] + stops, stops + [n]):
        hi, falls, step, begin = end - 1, [], None, lo
        while step is None:
            step = map_step(log, begin, hi, limit, sample)
            if step is None:
                break
            switched, text = fault_text(log, xdf, ratio, step, None, limit, hi)
            if not switched:
                falls.append(Fault(*step, step[1], False, text))
                step, begin = None, step[1]
        leaves = load_leaves_map(log, ratio, lo, step[0] if step else hi, usable) if ratio else None
        if leaves:
            step = leaves[:2]
            _, text = fault_text(log, xdf, ratio, step, leaves[2], limit, hi)
        found += [f for f in falls if step is None or f.good < step[0]]
        if step is None:
            continue
        until = "the end of the log" if end == n else f"the restart at {t[end]:.1f} s"
        text += f". Probably a load sensor fault: the ECU runs on the throttle table until {until} [assumed]"
        gap = next((i for i in range(step[1] + 1, end) if t[i] - t[i - 1] >= 0.9 * JOIN_GAP), None)
        if gap:
            text += (f". The log has a gap or a join before {t[gap]:.2f} s: if the engine was restarted there, ve takes the rest "
                     f"with --keep-fault-rows --from {t[gap]:.2f}")
        found.append(Fault(*step, hi, True, text))
    after = rows_on_table(found, n)
    for a, b in runs([r and not d and m > limit for m, r, d in zip(mp, run, after)]):
        if b - a >= 2 and not any(f.switched and 0 <= t[f.good] - t[b] <= 0.5 for f in found):
            found.append(Fault(a, b, b, False, f"MAP up to {peak(mp, a, b):.1f} kPa, above c_map_max_diag {limit:.1f}: the ECU "
                               "takes that as a load sensor fault; no switch to the throttle table seen here"))
    late = [f"{name} {v:.1f}" for name in ("c_ob_thr_ron98", "c_ob_thr_e85")
            for v in [constant_kpa(xdf, name)] if v is not None and v > limit]
    if found and late:
        notes.append(f"{' and '.join(late)} kPa above c_map_max_diag {limit:.1f}: the sensor fault comes before the "
                     "overboost protection")
    return sorted(found), notes + ([FAULT_BASIS] if any(f.switched for f in found) else [])


def rows_on_table(faults: Sequence[Fault], n: int) -> List[bool]:
    """The rows after a probable switch to the throttle table."""
    out = [False] * n
    for f in faults:
        if f.switched:
            out[f.good + 1:f.last + 1] = [True] * (f.last - f.good)
    return out


def model_ceilings(log: Log, xdf: Optional[Xdf], wb: Dict[int, List[float]], late: Sequence[int],
                   target: Optional[List[float]], usable: Sequence[bool]) -> List[dict]:
    """430069 and MS42: stretches with calculated MAP at the last value of the VO tables' MAP axis while the injection
    load falls behind the measured load, with both and lambda by rpm. late: row of the lambda that belongs to a row."""
    if xdf is None or not xdf.has(VO_TABLE) or xdf.has("c_conf_load") or \
            not all(log.has(k) for k in ("rpm", "map", "load", "load_ti")):
        return []
    t = xdf.axes(VO_TABLE)
    axis, unit, name = (t.x, t.xunit, t.xname) if axis_kind(t.xunit, t.x, t.xname) == "map" else (t.y, t.yunit, t.yname)
    top = axis[-1] * PRESSURE.get(known_unit(unit), 0.1)
    rpm, mp, load, load_ti, duty = (log.col(k) for k in ("rpm", "map", "load", "load_ti", "duty"))
    if top <= 0 or not peak(mp, 0, log.n - 1) >= top * 0.999:
        return []
    asked, _ = enrichment_lambda(log, xdf)
    lam = [average(v) if v else NAN for v in ([w[i] for w in wb.values() if finite(w[i])] for i in range(log.n))]
    out = []
    for a, b in runs([u and m >= top * 0.999 for u, m in zip(usable, mp)]):
        if log.time[b] - log.time[a] < 0.5:
            continue
        begin = a  # the part of the same pull before the ceiling, for comparison
        while begin > 0 and usable[begin - 1] and log.time[a] - log.time[begin - 1] <= 2.0 and \
                still_open(log, begin - 1, a) and still_open(log, a, begin - 1):
            begin -= 1
        bins: Dict[int, List[int]] = {}
        for i in range(begin, b + 1):
            if finite(load[i]) and finite(load_ti[i]) and load_ti[i] > 0:
                bins.setdefault(int(rpm[i] / 250 + 0.5) * 250, []).append(i)

        table = []
        for speed, idx in sorted(bins.items()):
            if len(idx) < 3:
                continue
            read = [(lam[late[i]], i) for i in idx if late[i] < log.n]
            table.append({"rpm": speed, "map_kpa": median(mp[i] for i in idx), "load": median(load[i] for i in idx),
                          "load_ti": median(load_ti[i] for i in idx), "load/load_ti": median(load[i] / load_ti[i] for i in idx),
                          "lambda/table": median(v / asked[i] for v, i in read) if asked else NAN,
                          "lambda/target": median(v / target[i] for v, i in read if target[i]) if target else NAN,
                          "duty": peak(duty, idx[0], idx[-1]) if duty else NAN,
                          "at_top": sum(i >= a for i in idx) > len(idx) / 2})
        there = [r for r in table if r["at_top"]]
        gap = max((r["load/load_ti"] for r in there), default=0.0)
        if gap < 1.03:
            continue
        worst = max(there, key=lambda r: r["load/load_ti"])
        text = (f"calculated MAP stays at {top * 10:.0f} hPa, the last value of {name or 'the MAP axis of ' + VO_TABLE}, "
                f"{rpm[a]:.0f} -> {rpm[b]:.0f} rpm: injection load falls behind measured load, "
                f"{(gap - 1) * 100:.0f}% short at {worst['rpm']} rpm")
        key = next((k for k in ("lambda/table", "lambda/target") if any(finite(r[k]) for r in there)), "")
        if key:
            rest = [r[key] / r["load/load_ti"] - 1 for r in there if finite(r[key])]
            off = max(rest, key=abs)
            text += (f"; the lean matches the load gap (within {abs(off) * 100:.1f}%), so the VO tables and their MAP axis are "
                     "short, not the full load table or the injectors" if abs(off) <= 0.03 else
                     f"; lambda and load gap differ by up to {off * 100:+.0f}%: a second cause, or a target that is not "
                     "the one the ECU used")
        else:
            text += "; no lambda and target at full load to compare it with"
        out.append({"a": a, "b": b, "text": text, "by_rpm": table})
    return out


# ============================================================================ events

EVENT_KINDS = ("overrun", "limiter", "tip-in", "knock", "lambda", "trim", "load-axis", "load-fault", "model-top", "clipped",
               "sensor", "state", "gap")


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
        for a, b in runs(mask):
            if self.log.time[b] - self.log.time[a] >= min_s:
                self.add(kind, a, b, text(a, b), problem)


def soft_limits(xdf: Optional[Xdf]) -> List[float]:
    """All values of the soft rev limiter curves."""
    names = ("id_n_max_mt__gear", "id_n_max_at__gear", "id_n_max_mt__nvs", "id_n_max_at__nvs")
    return [v for name in names if xdf and xdf.has(name) for v in xdf.values(name)]


def rev_limit(args, xdf: Optional[Xdf]) -> Tuple[Optional[float], str]:
    if args.limit_rpm:
        return args.limit_rpm, "--limit-rpm"
    found = soft_limits(xdf)
    return (min(found), "lowest value of the id_n_max curves") if found else (None, "")


def load_limits(log: Log, args, xdf: Optional[Xdf]) -> Tuple[List[Tuple[str, float, str]], List[str]]:
    """(channel key, last axis value, where from) for the load and MAP axes to check."""
    out, notes = [], []
    if args.load_max:
        out.append((injection_load(log), args.load_max, "--load-max"))
    if xdf is None:
        if not out:
            notes.append("load beyond the last axis value not checked: give --xdf and --bin, or --load-max")
        return out, notes
    names = [args.table] if args.table else \
        [n for n in ("ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_iga_ron_98_pl_ivvt__n__maf", "ip_iga_ron98_pl__n__maf",
                     "ip_af_target_ron98__maf__n", "ip_map_ve_1__map__n") if xdf.has(n)]
    if xdf.has("c_conf_load") and xdf.constant("c_conf_load") != 0 and not args.table:
        names = [n for n in names if n != "ip_map_ve_1__map__n"]
    for name in names:
        try:
            t = xdf.axes(name)
        except md.ToolError as error:
            if args.table:
                raise
            notes.append(f"{name} not checked: {error}")
            continue
        for axis, unit, axis_name in ((t.x, t.xunit, t.xname), (t.y, t.yunit, t.yname)):
            kind = axis_kind(unit, axis, axis_name)
            if kind in ("maf", "map"):
                try:
                    key, _ = load_key(log, kind, axis_name, name)
                except LogError as error:
                    notes.append(str(error))
                    continue
                end = axis_in_log_unit(axis, unit, kind)[-1]
                if not any(k == key and last == end for k, last, _ in out):
                    out.append((key, end, f"last breakpoint of {name}"))
    return out, notes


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


def find_events(log: Log, args, xdf: Optional[Xdf]) -> Tuple[List[dict], List[str]]:
    ev, notes = Events(log), []
    t, n = log.time, log.n
    run = running(log, args.min_rpm)
    rpm = log.col("rpm")
    cut, note = fuel_cut(log, args.min_rpm)
    thr_key, thr = throttle(log)
    notes += [note] if note else []
    wb: Dict[int, List[float]] = {}
    target, target_source = None, ""
    try:
        wb, more = wideband(log, args, clip=False)
        notes += more
        if abs(bank_gap(wb)) > 0.05:
            notes.append("WARNING: the two wideband columns differ by more than 5%: is the second one a wideband?")
        target, target_source = target_lambda(log, args, xdf)
    except LogError as error:  # the other checks still run
        notes.append(str(error))
    late, slack, slow = lambda_rows(t, args.delay)
    stated = target
    if target is None:
        target, target_source = enrichment_lambda(log, xdf)
        lowest = min(filter(finite, target or ()), default=NAN)
        if lowest < SUSPECT:
            notes.append(f"WARNING: ip_ti_fl__n of this file asks for lambda {lowest:.2f} at full load, factor "
                         f"{1 / lowest - 1:.2f}: the target itself is suspect. {STOCK_FACTOR}")
        elif target is None and target_source:
            notes.append(target_source)
    faults, more = load_faults(log, args, xdf)
    notes += more
    after = rows_on_table(faults, n)

    def fallback(a: int, b: int) -> str:
        """The tag of what is measured in rows a to b, when the ECU was probably on the throttle table."""
        f = next((f for f in faults if f.switched and f.good < b and a <= f.last), None) if any(after[a:b + 1]) else None
        return f"fallback, after the load fault at {t[f.good]:.2f} s: " if f else ""

    def asked(a: int) -> str:
        if stated is not None:
            return f"target {target[a]:.3f}"
        return f"target {target[a]:.3f} from this file's ip_ti_fl__n" + \
            (" (far above stock: the target itself is suspect)" if target[a] < SUSPECT else "")

    ev.where("overrun", cut, lambda a, b: f"fuel cut from {rpm[a]:.0f} to {rpm[b]:.0f} rpm", 0.3)

    limit, source = rev_limit(args, xdf)
    if limit is None:
        notes.append("rev limiter not checked: give --xdf and --bin, or --limit-rpm")
    else:
        ev.where("limiter", [finite(v) and v >= limit - args.limit_margin for v in rpm],
                 lambda a, b: f"{peak(rpm, a, b):.0f} rpm, at the limit {limit:.0f} ({source})")

    if thr is None:
        notes.append("no pedal or throttle channel that moves: throttle openings not listed")
    else:
        d = rate(log, thr)
        for a, b in runs([r and v > args.tip_rate for r, v in zip(run, d)]):
            end = min(bisect.bisect_right(t, t[b] + 1.0), n) - 1
            text = f"{thr_key} {thr[a]:.0f} -> {peak(thr, a, end):.0f} at {rpm[a]:.0f} rpm"
            for bank, lam in sorted(wb.items()):
                seen = [v for v in lam[a:end + 1] if finite(v)]
                if seen:
                    text += f"; bank {bank} lambda {min(seen):.2f} to {max(seen):.2f} in the next second"
            ev.add("tip-in", a, b, text)

    knock_keys = [k for k in ["knk1", "knk2", "knk3", "knk4", "knk5", "knk6"] if log.has(k)] or \
                 [k for k in ["knk"] if log.has(k)]
    if not knock_keys:
        notes.append("knock correction is not in this log (the stock MS43 extended log has knock sensor voltage "
                     "only); knock retard not checked")
    for key in knock_keys:
        c = log.col(key)
        ev.where("knock", [r and finite(v) and abs(v) >= args.knock for v, r in zip(c, run)],
                 lambda a, b, c=c, key=key: f"{log.label(key)} {peak(c, a, b, lambda x: max(x, key=abs)):+.2f} deg at "
                 f"{rpm[a]:.0f} rpm" + (f", load {log.col('load_ign')[a]:.0f}" if log.has("load_ign") else ""),
                 problem=True)

    if wb and target is not None:
        notes += [f"lambda target from {target_source}"] + slow
        last_cut, fired = -1e18, []  # the exhaust holds air for a moment after a fuel cut
        for x, c in zip(t, cut):
            last_cut = x if c else last_cut
            fired.append(x - last_cut > AFTER_CUT)
        for bank, lam in sorted(wb.items()):
            bad = [run[i] and not cut[i] and j < n and fired[j] and t[j] - t[i] <= args.delay + slack
                   and target[i] > 0 and abs(lam[j] / target[i] - 1) * 100 > args.lambda_tol for i, j in enumerate(late)]
            ev.where("lambda", bad, lambda a, b, lam=lam, bank=bank:
                     fallback(late[a], late[b]) +
                     f"bank {bank} lambda {peak(lam, late[a], late[b], min):.3f}..{peak(lam, late[a], late[b]):.3f} "
                     f"against {asked(a)} at {rpm[a]:.0f} rpm" + (f", {thr_key} {thr[a]:.0f}" if thr else ""),
                     args.lambda_time, problem=True)
    else:
        notes.append("lambda against target not checked: " +
                     ("no wideband column (--map wb1=..., --wb-volts)" if not wb else
                      "no target (--target-lambda, or log the AFR target)"))
    totals = {bank: trim_total(log, bank, xdf)[0] for bank in "12"}
    if not any(totals.values()):
        notes.append("fuel trim not checked: no trim channel matched")
    for bank, total in totals.items():
        if total is not None:
            ev.where("trim", [r and not c and abs(v) > args.trim_tol for v, r, c in zip(total, run, cut)],
                     lambda a, b, total=total, bank=bank: fallback(a, b) + f"bank {bank} trim "
                     f"{peak(total, a, b, lambda x: max(x, key=abs)):+.1f}% at {rpm[a]:.0f} rpm", 1.0, problem=True)

    limits, more = load_limits(log, args, xdf)
    notes += more
    for key, last, where in limits:
        c = log.col(key)
        if c is None:
            continue
        ev.where("load-axis", [r and finite(v) and v > last for v, r in zip(c, run)],
                 lambda a, b, c=c, key=key, last=last, where=where: f"{key} up to {peak(c, a, b):.0f}, above "
                 f"{last:.0f} ({where}): the table's end row is used", 0.0, problem=True)

    for f in faults:
        ev.add("load-fault", f.good, f.first, f.text, True)

    ceilings = model_ceilings(log, xdf, wb, late, stated, [r and not c for r, c in zip(run, cut)])
    for c in ceilings:
        ev.add("model-top", c["a"], c["b"], c["text"], True, by_rpm=c["by_rpm"])

    for key in ("load", "load_ti", "load_ign", "maf", "map"):
        for a, b in flat_top(log, key):
            if key == "map" and any(c["a"] <= b and a <= c["b"] for c in ceilings):
                continue
            ev.add("clipped", a, b, f"{log.label(key)!r} stays at {fmt(peak(log.col(key), a, b), 1)}, its highest value, "
                   f"while rpm goes {rpm[a]:.0f} -> {rpm[b]:.0f}: sensor or limit reached?", True)

    for key in ("rpm", "load", "maf", "map", "ti", "iga", "pedal", "tps", "wb1", "wb2", "dls1", "dls2"):
        c = log.col(key)
        if c is None:
            continue
        if not any(map(finite, c)):
            ev.add("sensor", 0, n - 1, f"{log.label(key)!r} holds no numbers", True)
        elif key not in ("pedal", "tps", "dls1", "dls2") and stuck(c, run) \
                and span(rpm, run) > 500:
            ev.add("sensor", 0, n - 1, f"{log.label(key)!r} never changes from {fmt(peak(c, 0, n - 1))} while the "
                   "engine runs", True)
    for key in ("iat", "clt", "oil_temp"):
        c = log.col(key)
        if c is None:
            continue
        ev.where("sensor", [finite(v) and (v <= -47.5 or v >= 142.0) for v in c],
                 lambda a, b, c=c, key=key: f"{log.label(key)!r} reads {c[a]:.0f} C, an end of the raw range: sensor "
                 "or wiring missing?", problem=True)

    for key, text, problem in (("misfire", "misfire flag", True), ("misfire_cut", "cylinder cut for misfire", True),
                               ("vanos_limp", "VANOS limp home", True), ("overboost", "overboost protection", True),
                               ("ff_limp", "flex fuel limp home", True), ("mil", "check engine light", False),
                               ("eml", "EML light", False), ("asc", "ASC/DSC torque intervention", False)):
        c = log.col(key)
        if c is not None:  # lamps are on with the engine stopped, so only while running
            ev.where("state", [r and finite(v) and v > 0.5 for v, r in zip(c, run)],
                     lambda a, b, text=text: text, problem=problem)

    limit_s = max(args.gap, 3 * median_step(t))
    for i in range(1, n):
        if t[i] - t[i - 1] > limit_s:
            ev.add("gap", i - 1, i, f"no rows for {t[i] - t[i - 1]:.2f} s")
    ev.list.sort(key=lambda e: e["t0"])
    return ev.list, notes


def cmd_events(log: Log, args) -> int:
    events, notes = find_events(log, args, open_xdf(log, args))
    mask = select(log, args)
    if args.where or args.t_from is not None or args.t_to is not None:
        keep = [log.time[i] for i, m in enumerate(mask) if m]
        events = [e for e in events if (j := bisect.bisect_left(keep, e["t0"])) < len(keep) and keep[j] <= e["t1"]]
    if args.kind:
        events = [e for e in events if e["kind"] in args.kind]
    counts = Counter(e["kind"] for e in events)
    shown, per = [], Counter()
    for e in events:
        per[e["kind"]] += 1
        if args.all or per[e["kind"]] <= args.per_kind:
            shown.append(e)
    assumed = (f"thresholds [assumed]: knock >= {args.knock:g} deg, lambda {args.lambda_tol:g}% off target for "
               f"{args.lambda_time:g} s ({args.delay:g} s sensor delay), trim {args.trim_tol:g}%, tip-in "
               f"{args.tip_rate:g}/s, limiter within {args.limit_margin:g} rpm, gap {args.gap:g} s or 3 steps")
    if args.json:
        emit({"counts": counts, "events": shown, "notes": log.notes + notes, "thresholds": assumed,
              "mapping": log.mapping()})
    else:
        print(assumed)
        print("counts: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no events"))
        for e in shown:
            span = f"{e['t0']:8.2f}" + (f"-{e['t1']:.2f}" if e["t1"] - e["t0"] > 0.001 else "")
            print(f"{span:18s} {e['kind']:10s} {'! ' if e['problem'] else '  '}{e['text']}")
            if e.get("by_rpm"):
                heads = [k for k in e["by_rpm"][0] if k != "at_top" and any(finite(r[k]) for r in e["by_rpm"])]
                lines = [["*" * r["at_top"]] + [fmt(r[k], 2 if "/" in k else 0) for k in heads] for r in e["by_rpm"]]
                print("    " + table_text(lines, ["*=at top"] + heads).replace("\n", "\n    "))
        if len(shown) < len(events):
            print(f"... {len(events) - len(shown)} more (--all, --kind, --per-kind)")
        footer(log, log.notes + notes)
    return 1 if any(e["problem"] for e in events) else 0


# ============================================================================ trims and histogram

def steady(log: Log, args) -> Tuple[List[bool], List[str], List[str]]:
    """(usable, why not, notes) per row for fuelling: warm, running, fuelled, no fast throttle or MAP change, settled."""
    run = running(log, args.min_rpm)
    cut, note = fuel_cut(log, args.min_rpm)
    notes = [note] if note else []
    clt, mp, (_, thr) = log.col("clt"), log.col("map"), throttle(log)
    misfire = [c for c in (log.col("misfire"), log.col("misfire_cut")) if c is not None]
    d_thr = rate(log, thr) if thr else None
    d_map = rate(log, mp) if mp else None
    for col, text in ((clt, "coolant temperature not logged: cold rows are not left out"),
                      (thr or mp, "no moving throttle and no MAP logged: transients are not left out")):
        if not col:
            notes.append("WARNING: " + text)
    out, why, t = [False] * log.n, [""] * log.n, log.time
    last_bad = -1e18
    for i in range(log.n):
        reason = ("engine not running" if not run[i] else
                  "fuel cut" if cut[i] else
                  "misfire" if any(c[i] > 0.5 for c in misfire) else
                  "throttle moving" if d_thr and abs(d_thr[i]) > args.max_tps_rate else
                  "MAP moving" if d_map and abs(d_map[i]) > args.max_map_rate else
                  "after a gap" if i and t[i] - t[i - 1] > max(1.0, args.settle) else "")
        if reason:
            last_bad = t[i]
        elif t[i] - last_bad < args.settle:
            reason = "settling"
        elif clt and not clt[i] >= args.min_clt:
            reason = f"cold (coolant under {args.min_clt:g})"
        out[i], why[i] = not reason, reason
    return out, why, notes


def print_grid(grid: Grid, cells: List[List[str]]) -> None:
    rows = [[fmt(grid.load_axis[y], 1)] + cells[y] for y in range(len(grid.load_axis))]
    rows = [r for r in rows if any(c != "." for c in r[1:])] or rows[:1]
    used = [0] + [x + 1 for x in range(len(grid.rpm_axis)) if any(r[x + 1] != "." for r in rows)]
    head = [f"{grid.load_key}\\rpm"] + [fmt(v, 0) for v in grid.rpm_axis]
    print(table_text([[r[k] for k in used] for r in rows], [head[k] for k in used]))


def cell_records(grid: Grid, cells: List[List[List[float]]], min_samples: float, key: str, fn: Callable) -> List[dict]:
    """One record per cell with enough rows; fn of its values goes under key."""
    return [{"row": y, "col": x, "load": grid.load_axis[y], "rpm": grid.rpm_axis[x], "n": len(c), key: fn(c)}
            for y, line in enumerate(cells) for x, c in enumerate(line) if len(c) >= min_samples]


def average(vals: Sequence[float]) -> float:
    return sum(vals) / len(vals)


PEGGED = 0.05  # share of a cell's rows at the controller limit that spoils its mean [assumed]


def cmd_trims(log: Log, args) -> int:
    xdf = open_xdf(log, args)
    grid = Grid(log, args, xdf)
    total, notes = trim_total(log, args.bank, xdf)
    if total is None:
        raise LogError(notes[0])
    ok, reasons, more = steady(log, args)
    notes += more
    mask = select(log, args)
    why = Counter(r for r, m in zip(reasons, mask) if r and m)
    ctl = closed_loop(log, args.bank)
    rpm, load = log.col("rpm"), log.col(grid.load_key)
    pegged, limit = at_limit(log, args.bank, xdf)
    faults, _ = load_faults(log, args, xdf)
    after, spoiled = rows_on_table(faults, log.n), 0
    rows, ends = [], Counter()
    for i in range(log.n):
        if not (ok[i] and mask[i]):
            continue
        if not (finite(total[i]) and finite(load[i])):
            why["trim or load missing"] += 1
            continue
        if ctl is not None and not ctl[i]:
            why["lambda control off"] += 1
            continue
        rows.append((rpm[i], load[i], total[i]))
        spoiled += after[i]
        ends[nearest(grid.load_axis, load[i]), nearest(grid.rpm_axis, rpm[i])] += pegged[i]
    if not rows:
        raise LogError("no usable rows: " + (", ".join(f"{k} {v}" for k, v in why.items()) or "check --where"))
    if ctl is None:
        notes.append("lambda control state not logged: open-loop rows are averaged in")
    cells = grid.cells(rows)
    data = cell_records(grid, cells, args.min_samples, "trim", average)
    for c in data:
        c["at_limit"] = ends[c["row"], c["col"]] >= PEGGED * c["n"]
    marked = sum(c["at_limit"] for c in data)
    verdict = (f"{marked} of {len(data)} cells hold a trim at the controller limit of {limit:.3g}%: the table is "
               "NOT A CORRECTION for the fuel tables. The controller could add or take no more, the true error is larger and "
               "unknown; find the cause first") if marked else ""
    if why["lambda control off"] > len(rows):
        notes.append(f"{why['lambda control off']} rows had lambda control off, as at full load: trims say nothing about them")
    if spoiled:
        start = log.time[next(f.good for f in faults if f.switched)]
        notes.append(f"WARNING: {spoiled} of the rows used come after a probable load sensor fault at {start:.2f} s: their trims "
                     f"belong to the throttle table (events shows it; --to {start:.2f} leaves them out)")
    notes = log.notes + grid.notes + notes
    if args.json:
        notes += [verdict] if verdict else []
        emit({"axes": grid.source, "load_channel": grid.load_key, "rpm_axis": grid.rpm_axis,
              "load_axis": grid.load_axis, "rows_used": len(rows), "rejected": why, "cells": data, "notes": notes,
              "mapping": log.mapping()})
        return 0
    mean = average([v for *_, v in rows])
    print(f"fuel trim (short + long term, %; + = the ECU adds fuel), bank {args.bank}; {len(rows)} rows, "
          f"mean {mean:+.1f}%")
    print(f"axes: {grid.source}; rows counted in the nearest breakpoint; cell = mean/rows")
    print_grid(grid, [[f"{average(c):+.1f}{'!' * (ends[y, x] >= PEGGED * len(c))}/{len(c)}" if len(c) >= args.min_samples
                       else "." for x, c in enumerate(line)] for y, line in enumerate(cells)])
    if verdict:
        print("! " + verdict)
    print("rejected: " + (", ".join(f"{k} {v}" for k, v in sorted(why.items())) or "none"))
    footer(log, notes)
    return 0


def cmd_histogram(log: Log, args) -> int:
    grid = Grid(log, args, open_xdf(log, args))
    col = column(log, args.channel)
    mask = select(log, args)
    rpm, load = log.col("rpm"), log.col(grid.load_key)
    run = running(log, args.min_rpm)
    rows = [(rpm[i], load[i], col[i]) for i in range(log.n)
            if mask[i] and run[i] and finite(load[i]) and finite(col[i])]
    if not rows:
        raise LogError("no rows with the engine running and all three channels")
    fn = {"mean": average, "min": min, "max": max, "count": len,
          "absmax": lambda c: max(c, key=abs)}[args.stat]
    cells = grid.cells(rows)
    data = cell_records(grid, cells, args.min_samples, "value", fn)
    notes = log.notes + grid.notes
    if args.json:
        emit({"channel": args.channel, "stat": args.stat, "axes": grid.source, "load_channel": grid.load_key,
              "rpm_axis": grid.rpm_axis, "load_axis": grid.load_axis, "cells": data, "notes": notes,
              "mapping": log.mapping()})
        return 0
    print(f"{args.stat} of {args.channel}; axes: {grid.source}; nearest breakpoint; {len(rows)} rows")
    print_grid(grid, [[fmt(fn(c), 2) if len(c) >= args.min_samples else "." for c in line] for line in cells])
    footer(log, notes)
    return 0


# ============================================================================ ve

NEAR = 0.2  # least share of a row's interpolation, per axis, for a cell to be corrected by it [assumed]
RAMP = ("MAP moving", "throttle moving", "settling", "no steady lambda after the delay")  # why a ramp gives no rows
SWEEP = 100  # rpm/s from which rpm runs through the cells and is not held [assumed]
GROUPS = ("warm rows with fuel", "full load rows")  # counted to tell a ramp from steady holds
LIMIT_MARGIN = 64  # rpm under the rev limit that count as limiting [assumed]
VE_NAMES = [f"ip_map_ve_{k}__map__n" for k in range(1, 9)]


def ve_tables(xdf: Xdf) -> Tuple[List[Table], List[float], List[float], bool]:
    """(tables, rpm axis, MAP axis in kPa, transposed: True when rpm is the y axis)."""
    missing = [n for n in VE_NAMES if not xdf.has(n)]
    if missing:
        raise LogError(f"the XDF has no {missing[0]}: ve works on the MS43X001 VE tables only")
    tables = [lookup_table(xdf, n) for n in VE_NAMES]
    t = tables[0]
    if any((tbl.x, tbl.y) != (t.x, t.y) for tbl in tables):
        raise LogError("the eight VE tables do not share their axes; does the XDF belong to this bin?")
    kx, ky = axis_kind(t.xunit, t.x, t.xname), axis_kind(t.yunit, t.y, t.yname)
    if {kx, ky} != {"rpm", "map"}:
        raise LogError(f"{t.name}: axes are {kx} and {ky}, expected rpm and MAP")
    flip = kx == "map"
    rpm_axis, map_axis = (t.y, t.x) if flip else (t.x, t.y)
    return tables, rpm_axis, map_axis, flip


def table_weights(v: float) -> List[Tuple[int, float]]:
    """Active VE table 4.3 -> table 4 with 0.7 and table 5 with 0.3 (0-based indices)."""
    v = min(max(v, 1.0), 8.0)
    low = int(v)
    f = v - low
    return [(k, w) for k, w in ((low - 1, 1 - f), (low, f)) if w > 1e-6]


def drop_pegged(log: Log, lam: List[float], target: List[float]) -> int:
    """Clear readings that rest for 1 s or more at the log's highest or lowest value, over 10% off target: the end of
    the wideband's range, not a mixture. Returns how many."""
    vals = [v for v in lam if finite(v)]
    ends = (min(vals, default=NAN), max(vals, default=NAN))
    dropped = 0
    for a, b in runs([v in ends and abs(v / g - 1) > 0.1 if g else False for v, g in zip(lam, target)]):
        if b - a >= 5 and log.time[b] - log.time[a] >= 1.0:
            lam[a:b + 1] = [NAN] * (b + 1 - a)
            dropped += b + 1 - a
    return dropped


def ve_wideband(log: Log, args, xdf: Xdf, notes: List[str]) -> Tuple[Dict[int, List[float]], List[float]]:
    """({bank: measured lambda}, target lambda), refused where the reading or the target cannot be trusted."""
    wb, more = wideband(log, args)
    notes += more
    if args.bank in ("1", "2"):
        wb = {k: v for k, v in wb.items() if k == int(args.bank)}
    if not wb:
        raise LogError("no usable wideband" + (f" for bank {args.bank}" if args.bank in ("1", "2") else "") +
                       ": --map wb1=\"column\" or --wb-volts, or use --source trims" +
                       "".join("; " + m for m in more if "WARNING" in m))
    target, where = target_lambda(log, args, xdf)
    if target is None:
        raise LogError("no lambda target: log the AFR target or give --target-lambda")
    notes.append(f"lambda target from {where}")
    run = running(log, args.min_rpm)
    for bank, lam in wb.items():
        if stuck(lam, run) and (span(log.col("rpm"), run) > 500 or span(log.col("map"), run) > 5):
            raise LogError(f"wideband bank {bank} never changes while rpm or MAP do: it is not measuring (--bank to use "
                           "the other one)")
    gap = bank_gap(wb)
    if abs(gap) > 0.05:
        raise LogError(f"the two widebands differ by {abs(gap) * 100:.0f}% (bank 1 is {'leaner' if gap > 0 else 'richer'}): "
                       "one is not a wideband or is wrong, or the banks differ, which VE cannot correct. Choose with "
                       "--bank 1 or --bank 2")
    for bank, lam in wb.items():
        dropped = drop_pegged(log, lam, target)
        if dropped:
            notes.append(f"WARNING: wideband bank {bank} rests at one end of its readings, over 10% off target, in "
                         f"{dropped} rows: taken as the end of its range and not used [assumed]")
    return wb, target


def ve_changes(args, tables: Sequence[Table], flip: bool, acc_w: List, acc_f: List,
               reason: str) -> Tuple[List[dict], List[dict], int]:
    """(changes for ms43_bin.py apply, every cell with enough samples, cells that hit the cap) from the summed weights
    and weighted factors per table, row and column."""
    changes, report, capped = [], [], 0
    for tbl, tbl_w, tbl_f in zip(tables, acc_w, acc_f):
        cells = []
        for row, line in enumerate(tbl_w):
            for col, w in enumerate(line):
                if w < args.min_samples:
                    continue
                factor = tbl_f[row][col] / w
                limited = min(max(factor, 1 - args.max_change / 100), 1 + args.max_change / 100)
                capped += limited != factor
                old = tbl.data[row][col]
                new = old * limited
                if tbl.high is not None:
                    new = min(new, max(tbl.high, old))
                if tbl.scale:
                    new = round(new / tbl.scale) * tbl.scale
                if abs(factor - 1) * 100 < args.min_change:
                    new = old
                near = [(r, c) for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
                        if 0 <= r < len(tbl_w) and 0 <= c < len(line) and tbl_w[r][c] < args.min_samples]
                report.append({"table": tbl.name, "row": row, "col": col, "rpm": tbl.y[row] if flip else tbl.x[col],
                               "map_kpa": tbl.x[col] if flip else tbl.y[row], "factor": factor, "samples": w,
                               "old": old, "new": new, "written": new / old if old else 1.0,
                               "unmeasured_neighbours": [{"row": r, "col": c} for r, c in near]})
                if new != old:
                    cells.append({"row": row, "col": col, "value": round(new, 5)})
        if cells:
            changes.append({"name": tbl.name, "cells": cells, "reason": reason})
    return changes, report, capped


def border_note(report: List[dict], tables: Sequence[Table], flip: bool) -> List[str]:
    """A warning when changed cells lie next to cells that keep their old value for want of samples."""
    changed = [c for c in report if c["new"] != c["old"]]
    edge = [c for c in changed if c["unmeasured_neighbours"]]
    if not edge:
        return []
    worst = max(edge, key=lambda c: abs(c["written"] - 1))
    tbl = next(t for t in tables if t.name == worst["table"])
    points = [(tbl.y[c["row"]], tbl.x[c["col"]])[::-1 if flip else 1] for c in worst["unmeasured_neighbours"]]
    return [f"WARNING: {len(edge)} of {len(changed)} changed cells border cells of the same table without enough samples, which "
            f"keep their old value, so the table gets a step there: {worst['table']} {worst['map_kpa']:.0f} kPa "
            f"{worst['rpm']:.0f} rpm {(worst['written'] - 1) * 100:+.1f}% next to " +
            ", ".join(f"{m:.0f} kPa {r:.0f} rpm" for m, r in points) + ". Log those points, or blend the edge by hand"]


def ramp_note(args, tried: Counter, lost: Counter) -> str:
    """Says why most rows gave nothing: a ramp, or holds that were too short; '' when most gave something."""
    for what in reversed(GROUPS):
        moving, sweep, short = (lost[what, why] for why in ("moving", "sweep", "short"))
        if tried[what] < 20 or moving + sweep + short <= tried[what] / 2:
            continue
        return (f"WARNING: {moving + sweep + short} of {tried[what]} {what} gave nothing: MAP or throttle moving {moving}, rpm "
                f"running through the cells {sweep}, held but in cells with under {args.min_samples:g} samples {short}. " +
                ("That is a ramp, and VE needs steady holds: each rpm and MAP point for 2 s or more under dyno or brake load"
                 if moving + sweep > short else
                 "The holds are steady but too short: hold each point longer or log it again (--min-samples takes fewer)"))
    return ""


def print_ve(tables: Sequence[Table], flip: bool, report: List[dict]) -> None:
    """The corrected part of each table: measured and written change, with samples."""
    for tbl in tables:
        mine = {(c["row"], c["col"]): c for c in report if c["table"] == tbl.name}
        if not mine:
            continue
        rows_used = sorted({r for r, _ in mine})
        cols_used = sorted({c for _, c in mine})
        head = ["rpm\\kPa" if flip else "kPa\\rpm"] + [fmt(tbl.x[c], 0) for c in cols_used]
        body = [[fmt(tbl.y[r], 0)] + [f"{(mine[r, c]['factor'] - 1) * 100:+.1f}>{(mine[r, c]['written'] - 1) * 100:+.1f}"
                                      f"/{mine[r, c]['samples']:.0f}/{mine[r, c]['rows']}" if (r, c) in mine else "."
                                      for c in cols_used] for r in rows_used]
        print(f"-- {tbl.name}\n" + table_text(body, head))


def cmd_ve(log: Log, args) -> int:
    xdf = open_xdf(log, args, strict=True)
    tables, rpm_axis, map_axis, flip = ve_tables(xdf)
    notes = list(log.notes)
    conf = xdf.constant("c_conf_load")
    if conf is None:
        notes.append("c_conf_load not in the XDF: check that the engine loads from the MAP sensor")
    elif int(conf) == 1 and not args.allow_maf:
        raise LogError("c_conf_load = 1 (MAF): load comes from the MAF, so a fuel error belongs to the MAF table or "
                       "the injector scalars, not VE [assumed]; --allow-maf to run anyway")
    elif int(conf) != 0:
        notes.append(f"c_conf_load = {int(conf)}: VE is used with an estimated manifold pressure, so the error "
                     "may belong to the load input instead")
    for key in ("rpm", "map"):
        if not log.has(key):
            raise LogError(f"ve needs the {key} channel (--map {key}=\"column\")")
    rpm, mp, run = log.col("rpm"), log.col("map"), running(log, args.min_rpm)
    if stuck(mp, run) and span(rpm, run) > 500:
        raise LogError(f"{log.label('map')!r} never changes while rpm does: not a live manifold pressure")
    if guess_firmware(log) != "MS43X001 channels":
        notes.append("WARNING: no active VE table in the log, so nothing shows that it was recorded on MS43X001")
    if args.ve_table:
        vet: Optional[List[float]] = [args.ve_table] * log.n
        notes.append(f"every row booked to VE table {args.ve_table:g} (--ve-table)")
    else:
        vet = log.col("vetable")
    if vet is None:
        raise LogError("the active VE table is not logged; log it, or give --ve-table if only one table is in use")
    seen = [v for v in vet if finite(v)]
    if not seen or max(seen) < 1 or percentile(seen, 1) < 0.5 or max(seen) > 8.01:
        raise LogError(f"the active VE table channel runs {fmt(min(seen, default=NAN))} to "
                       f"{fmt(max(seen, default=NAN))}; expected 1 to 8 (check the column and the ADX)")
    ok, reasons, more = steady(log, args)
    notes += more
    mask, why = select(log, args), Counter()
    t, n = log.time, log.n
    faults, more = load_faults(log, args, xdf)
    after, urgent = rows_on_table(faults, n), []  # urgent: notes that come first
    for f in faults:
        gone = sum(mask[f.good + 1:f.last + 1])
        if gone and f.switched:
            urgent.append(f"WARNING: at {t[f.good]:.2f} s: {f.text}. {gone} rows from there on " +
                          ("are used all the same (--keep-fault-rows)" if args.keep_fault_rows else
                           "are left out: their load does not come from VE (--keep-fault-rows uses them)"))
        elif gone:
            notes.append(f"at {t[f.good]:.2f} s: {f.text}. No rows are left out for it")
    if any(sum(mask[f.good + 1:f.last + 1]) for f in faults) or not faults:
        notes += more
    if args.keep_fault_rows:
        after = [False] * n

    by_trims = args.source == "trims"
    if by_trims and args.no_trims:
        raise LogError("--source trims cannot be combined with --no-trims")
    if by_trims:
        wb, target = {}, target_lambda(log, args, xdf)[0]
        parts = {0: args.bank or "avg"}
        notes.append("source trims: only closed-loop rows; narrowbands say nothing about open loop or full load")
    else:
        wb, target = ve_wideband(log, args, xdf, notes)
        # each wideband goes with the trims of its own bank; one sensor for both banks (--bank avg) with their mean
        parts = {bank: "avg" if args.bank == "avg" and len(wb) == 1 else str(bank) for bank in wb}
        if len(wb) == 1:
            notes.append(f"trims of {'both banks' if 'avg' in parts.values() else f'bank {next(iter(wb))}'} go with the one "
                         "wideband (--bank avg if it sits where both banks mix)")
    trims: Dict[int, Optional[List[float]]] = {}
    for part, bank in parts.items():
        trims[part], more = (None, []) if args.no_trims else trim_total(log, bank, xdf)
        if trims[part] is None and by_trims:
            raise LogError(more[0])
        notes += [f"bank {bank}: {m}" for m in more]
    if args.no_trims:
        notes.append("--no-trims: correct only if closed loop and adaptation were off")
    elif None in trims.values():
        notes.append("WARNING: no fuel trim logged: if closed loop or adaptation was active, every cell is off by "
                     "what it corrected")
    learned = [v for col in bank_cols(log, "ltft", "avg") for v in col if finite(v)]
    if learned and not args.no_trims and max(map(abs, learned)) >= 0.4:
        notes.append(f"long term trims of {min(learned):+.1f} to {max(learned):+.1f}% are moved into VE: clear the "
                     "adaptations after flashing, or they are applied twice")
    closed = closed_loop(log, parts[0]) if by_trims else None
    short = bank_mean(log, "stft", parts[0]) if by_trims else None
    limits = soft_limits(xdf)
    clipped = {i for a, b in flat_top(log, "map") for i in range(a, b + 1)}
    pegged = at_limit(log, parts[0], xdf)[0] if by_trims else []
    full = full_load(log, xdf)[0] or [False] * n

    def reject(i: int, j: int) -> str:
        """Why row i, with the lambda of row j, says nothing about VE; '' when it does."""
        if not (finite(rpm[i]) and finite(mp[i]) and finite(vet[i])):
            return "rpm, MAP or VE table missing"
        if limits and rpm[i] >= max(limits) - LIMIT_MARGIN:
            return "at the rev limiter"
        if mp[i] > map_axis[-1] + args.over_axis:
            return f"MAP above the last breakpoint {map_axis[-1]:.0f} kPa"
        if i in clipped:
            return "MAP flat at its highest value"
        if any(col is not None and not finite(col[i]) for col in trims.values()):
            return "trim missing"
        if args.target_lambda and not finite(target[i]):
            return "--target-lambda does not apply (full load or not)"
        if by_trims:
            if pegged[i]:
                return "trim at the controller limit"
            if target is not None and not abs(target[i] - 1) <= 0.02:
                return "target is not lambda 1, so no closed loop"
            if closed is not None and not closed[i] or closed is None and (short is None or not short[i]):
                return "open loop"
        else:
            if j >= n or t[j] - t[i] > args.delay + READ_S or not ok[j]:
                return "no steady lambda after the delay"
            if not (all(finite(lam[j]) for lam in wb.values()) and target[i] > 0):
                return "lambda or target missing or out of the wideband's range"
        return ""

    acc_w = [[[0.0] * len(row) for row in tbl.data] for tbl in tables]
    acc_f = [[[0.0] * len(row) for row in tbl.data] for tbl in tables]
    raw = Counter()  # rows behind each cell, not weighted
    used, tried, lost = 0, Counter(), Counter()
    homes: List[Tuple[int, Tuple[float, int, int, int]]] = []  # (row, its heaviest cell) of the rows used
    speed = rate(log, rpm)
    for i in range(n):
        if not mask[i]:
            why["--where/--from/--to"] += 1
            continue
        j = i if by_trims else bisect.bisect_left(t, t[i] + args.delay)
        reason = "after the load sensor fault" if after[i] or j < n and after[j] else reasons[i] or reject(i, j)
        if reason in RAMP or not reason:
            for what in GROUPS[:2 if full[i] and not by_trims else 1]:  # trims never cover full load
                tried[what] += 1
                lost[what, "moving"] += bool(reason)
        if reason:
            why[reason] += 1
            continue
        # fuel wanted / fuel the table asked for: the trims already added part of it, lambda shows what is left
        factor = sum((1.0 if by_trims else wb[part][j] / target[i]) * (1 + (col[i] if col else 0.0) / 100.0)
                     for part, col in trims.items()) / len(trims)
        used += 1
        home = (0.0, 0, 0, 0)
        for k, tw in table_weights(vet[i]):
            for m, mw in md.weights(map_axis, mp[i]):
                for r, rw in md.weights(rpm_axis, rpm[i]):
                    if min(tw, mw, rw) >= NEAR:
                        row, col = (r, m) if flip else (m, r)
                        acc_w[k][row][col] += tw * mw * rw
                        acc_f[k][row][col] += tw * mw * rw * factor
                        raw[tables[k].name, row, col] += 1
                        home = max(home, (tw * mw * rw, k, row, col))
        homes.append((i, home))
    for i, (_, k, row, col) in homes:
        if acc_w[k][row][col] < args.min_samples:
            for what in GROUPS[:2 if full[i] and not by_trims else 1]:
                lost[what, "sweep" if abs(speed[i]) > SWEEP else "short"] += 1
    ramp = ramp_note(args, tried, lost)
    if not used:
        raise LogError("no usable rows: " + ", ".join(f"{k} {v}" for k, v in why.items()) + (f". {ramp}" if ramp else ""))

    source = "fuel trims" if by_trims else "measured/target lambda" + ("" if args.no_trims else " and fuel trims")
    reason = (f"{source} from {Path(log.path).name}, at least {args.min_samples:g} weighted samples per cell, "
              f"change capped at {args.max_change:g}%")
    changes, report, capped = ve_changes(args, tables, flip, acc_w, acc_f, reason)
    for c in report:
        c["rows"] = raw[c["table"], c["row"], c["col"]]
    urgent += [ramp] if ramp else []
    if capped:
        urgent.append(f"WARNING: {capped} cell(s) hit the {args.max_change:g}% cap (--max-change): flash, log again, "
                        "and look for a cause other than VE (injector scalars, fuel pressure, air leak, sensor)")
    notes = urgent + border_note(report, tables, flip) + notes
    notes.append(f"assumed (options): lambda delay {args.delay:g} s, settle {args.settle:g} s, throttle under "
                 f"{args.max_tps_rate:g}/s, MAP under {args.max_map_rate:g} kPa/s, coolant >= {args.min_clt:g}, "
                 f">= {args.min_samples:g} samples per cell, cap {args.max_change:g}%")
    if args.out:
        notes.append(write_changes(log, args, changes))
    if args.json:
        emit({"used_rows": used, "rejected": why, "cells": report, "changes": changes, "notes": notes,
              "mapping": log.mapping()})
        return 0
    print(f"used {used} of {n} rows; rejected: " + (", ".join(f"{k} {v}" for k, v in sorted(why.items())) or "none"))
    print_ve(tables, flip, report)
    if not report:
        print(f"no cell has {args.min_samples:g} samples; log longer or hold the operating points")
    print("cell = measured > written change in % / weighted samples / log rows; + = more VE, more fuel. Written is after the "
          f"{args.max_change:g}% cap and rounding; +0.0 = left alone, . = too few samples")
    footer(log, notes)
    return 0


def write_changes(log: Log, args, changes: List[dict]) -> str:
    """Write the changes file for ms43_bin.py apply; returns what was done. Never replaces an input."""
    out = Path(args.out)
    if out.resolve() in {Path(p).resolve() for p in (log.path, args.xdf, args.bin, args.adx) if p}:
        raise LogError("--out would replace an input")
    if not changes:
        return "no cell needs changing: --out not written"
    data = json.dumps({"title": f"VE correction from {Path(log.path).name}", "changes": changes}, indent=1)
    try:
        with open(out, "w" if args.force else "x", encoding="utf-8") as fh:
            fh.write(data + "\n")
    except FileExistsError as error:
        raise LogError(f"{out} exists (--force replaces it)") from error
    except OSError as error:
        raise LogError(f"{out}: {error.strerror or error}") from error
    return f"wrote {out} ({sum(len(c['cells']) for c in changes)} cells) for ms43_bin.py apply"


# ============================================================================ command line

def ve_number(text: str) -> float:
    """The type of --ve-table."""
    v = option(1)(text)
    if v > 8:
        raise argparse.ArgumentTypeError(f"{text}: the VE tables are 1 to 8")
    return v


class NotHere(argparse.Action):
    """--xdf and --bin on a command that has no use for them: say which commands do."""

    def __call__(self, parser, namespace, values, option_string=None):
        parser.error(f"{option_string} is not used here: this command shows the log only. info, events, trims, histogram and "
                     "ve take --xdf and --bin")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ms43_log.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    any_number, from_zero, above_zero = option(-math.inf), option(0), option(0, above=True)

    def base(name, fn, helptext, rows=True):
        p = sub.add_parser(name, help=helptext, description=helptext)
        p.set_defaults(fn=fn)
        p.add_argument("log", help="CSV log, or TunerPro .xdl with --adx")
        p.add_argument("--adx", help="the ADX that recorded the log: decodes an .xdl, gives the columns of a CSV their units")
        p.add_argument("--map", action="append", default=[], metavar='KEY="COLUMN"',
                       help="use this column for a channel key (repeatable)")
        p.add_argument("--rate", type=above_zero, default=25.0, help="Hz when there is no time column (default 25) [assumed]")
        p.add_argument("--min-rpm", type=from_zero, default=400, help="rpm counted as running (default 400) [assumed]")
        if rows:
            p.add_argument("--where", help="filter, e.g. \"rpm > 5000 and pedal > 60\"; "
                                              "time is in seconds from the start")
            p.add_argument("--from", dest="t_from", type=any_number, help="start time s")
            p.add_argument("--to", dest="t_to", type=any_number, help="end time s")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        return p

    def definition(p, table_help):
        p.add_argument("--xdf", help="TunerPro definition that matches --bin")
        p.add_argument("--xdf-is", metavar="VERSION", default="",
                       help="software of --xdf when its title names none, e.g. 430069")
        p.add_argument("--bin", help="the image that was running (512 KiB or partial)")
        if table_help:
            p.add_argument("--table", help=table_help)

    def lambda_args(p):
        p.add_argument("--wb-unit", choices=["auto", "lambda", "afr"], default="auto", help="wideband unit")
        p.add_argument("--wb-volts", metavar="A,B", help="wideband logged as volts: value = A + B x volts")
        p.add_argument("--wb-stoich", type=above_zero, default=14.7, help="AFR scale of the wideband (default 14.7)")
        p.add_argument("--target-lambda", type=above_zero, help="constant target; under 0.97 it is compared at full load only, else outside it")
        p.add_argument("--stoich", type=above_zero, help="stoich AFR of the logged AFR target (default: from --bin)")
        p.add_argument("--delay", type=from_zero, default=0.2, help="s from injection to reading (default 0.2) [assumed]")

    def steady_args(p):
        p.add_argument("--min-clt", type=any_number, default=70, help="coolant C (default 70) [assumed]")
        p.add_argument("--settle", type=from_zero, default=0.5, help="s skipped after a transient (default 0.5) [assumed]")
        p.add_argument("--max-tps-rate", type=above_zero, default=20, help="pedal units/s = transient (default 20) [assumed]")
        p.add_argument("--max-map-rate", type=above_zero, default=40, help="kPa/s = transient (default 40) [assumed]")

    def grid_args(p):
        p.add_argument("--rpm-axis", help="axis item for rpm, e.g. ldpm_n_11")
        p.add_argument("--load-axis", help="axis item for load, e.g. ldpm_maf_8")
        p.add_argument("--load-channel", help="channel key on the load axis (default from the axis)")
        p.add_argument("--rpm-bins", help="without --xdf: rpm breakpoints a,b,c")
        p.add_argument("--load-bins", help="without --xdf: load breakpoints a,b,c")

    def no_definition(p):
        for name in ("--xdf", "--xdf-is", "--bin"):
            p.add_argument(name, action=NotHere, help=argparse.SUPPRESS)

    p = base("info", cmd_info, "duration, rate, gaps, channel mapping", rows=False)
    definition(p, None)
    p.add_argument("--gap", type=from_zero, default=0.5, help="s without rows (default 0.5, at least 3 steps) [assumed]")
    no_definition(base("channels", cmd_channels, "every column with key, unit, range and flags"))
    p = base("stats", cmd_stats, "statistics of channels where the filter holds")
    no_definition(p)
    p.add_argument("--channels", "-c", help="comma-separated keys or column names")
    p = base("show", cmd_show, "channels as a downsampled table")
    no_definition(p)
    p.add_argument("--channels", "-c", help="comma-separated keys or column names")
    p.add_argument("--max-rows", type=option(1, kind=int), default=60, help="most rows to print (default 60)")
    p.add_argument("--every", type=above_zero, help="at most one row per this many s")

    p = base("events", cmd_events, "overrun, limiter, tip-in, knock, lambda, load axis, MAP sensor fault, sensors, states, "
             "gaps. Exit code 1: at least one event is a problem (marked !); 0: none; 2: bad input")
    definition(p, "check the load axis of this table only")
    lambda_args(p)
    p.add_argument("--kind", type=event_kinds, help="comma-separated: " + ", ".join(EVENT_KINDS))
    p.add_argument("--per-kind", type=option(0, kind=int), default=8, help="most events to print per kind (default 8)")
    p.add_argument("--all", action="store_true", help="print every event, whatever --per-kind says")
    p.add_argument("--limit-rpm", type=above_zero, help="rev limit when no --xdf/--bin")
    p.add_argument("--limit-margin", type=from_zero, default=LIMIT_MARGIN, help="rpm under the limit that counts [assumed]")
    p.add_argument("--load-max", type=above_zero, help="last load breakpoint when no --xdf/--bin")
    p.add_argument("--knock", type=above_zero, default=1.0, help="deg of knock correction (default 1) [assumed]")
    p.add_argument("--lambda-tol", type=from_zero, default=7.0, help="%% off target (default 7) [assumed]")
    p.add_argument("--lambda-time", type=from_zero, default=0.3, help="s (default 0.3) [assumed]")
    p.add_argument("--trim-tol", type=from_zero, default=10.0, help="%% short + long trim (default 10) [assumed]")
    p.add_argument("--tip-rate", type=above_zero, default=60.0, help="pedal units/s (default 60) [assumed]")
    p.add_argument("--gap", type=from_zero, default=0.5, help="s without rows (default 0.5) [assumed]")

    p = base("trims", cmd_trims, "fuel trim sums by rpm and load cell")
    definition(p, "take both axes from this table")
    grid_args(p)
    steady_args(p)
    p.add_argument("--bank", choices=["1", "2", "avg"], default="avg",
                   help="trims of one bank, or the mean of both (default avg)")
    p.add_argument("--min-samples", type=above_zero, default=10, help="rows per cell (default 10) [assumed]")

    p = base("histogram", cmd_histogram, "any channel over rpm and load")
    p.add_argument("channel", help="channel key or column name")
    definition(p, "take both axes from this table")
    grid_args(p)
    p.add_argument("--stat", choices=["mean", "min", "max", "absmax", "count"], default="mean",
                   help="value shown per cell (default mean)")
    p.add_argument("--min-samples", type=above_zero, default=1, help="rows per cell (default 1)")

    p = base("ve", cmd_ve, "MS43X001 VE correction from wideband against target, or from trims")
    definition(p, None)
    lambda_args(p)
    steady_args(p)
    p.add_argument("--source", choices=["wideband", "trims"], default="wideband",
                   help="where the fuel error comes from (default wideband)")
    p.add_argument("--bank", choices=["1", "2", "avg"],
                   help="use one bank; avg with one wideband: it measures both banks (default: every wideband with the "
                        "trims of its own bank)")
    p.add_argument("--no-trims", action="store_true", help="do not add the logged trims to the lambda error")
    p.add_argument("--ve-table", type=ve_number, help="active VE table when it is not logged (1..8)")
    p.add_argument("--min-samples", type=above_zero, default=10, help="weighted rows per cell (default 10) [assumed]")
    p.add_argument("--max-change", type=above_zero, default=5, help="cap per cell per step, %% (default 5) [assumed]")
    p.add_argument("--min-change", type=from_zero, default=0.5, help="leave smaller errors alone, %% (default 0.5) [assumed]")
    p.add_argument("--over-axis", type=from_zero, default=5, help="kPa above the last MAP breakpoint still used [assumed]")
    p.add_argument("--keep-fault-rows", action="store_true",
                   help="use the rows after a probable load sensor fault too (default: left out)")
    p.add_argument("--allow-maf", action="store_true", help="run although c_conf_load is 1 (MAF)")
    p.add_argument("--out", help="write the changes JSON for ms43_bin.py apply")
    p.add_argument("--force", action="store_true", help="replace an existing --out (never an input)")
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
        log = read_log(args.log, args.adx, args.map, args.rate)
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
