#!/usr/bin/env python3
"""Decode and analyse EMU Black V3 / V2 and EMU Classic logs offline. Read only.

Formats (`info` prints, for every file, what was detected, decided and assumed):
  .emublog     V2 binary log. Tested on the only two real files available (Data Master samples
               Drag.emublog and Dyno.emublog). The layout is fitted, not documented: see below.
  .emublog3    V3 binary log. UNTESTED (no sample). Read with the V2 container rule only when the
  .emulog      Classic binary log. UNTESTED (no sample).    file fits it; otherwise refused.
  .bgc .bg3 .bgg   EDL-1 logger files. Not read: no format description and no sample exist.
               Open the file in the client or Data Master and export CSV.
  .csv .txt    CSV exported by Data Master or the client. UNTESTED (no sample, layout not
               documented): every guess is printed by `info`.

Subcommands
  info      FILE                  container, header, definition and how it was chosen, layout decision
                                  with evidence, time base, every assumption (CSV: separator, decimal
                                  mark, header, time column, matched columns)
  channels  FILE [PATTERN]        channels with unit, storage, enum, min/mean/max (both readings where
                                  the offset rule is unsettled)
  stats     FILE [-c CH,..] [--where EXPR]   min, percentiles, mean where a condition holds
  show      FILE [--at T] [--from T --to T] [--where EXPR] [--every S] [-c CH,..]   rows
  events    FILE                  cut sources, engine protection, check engine, limiter, launch, ALS,
                                  gear shift, idle, overrun and engine state changes, trigger errors,
                                  sensor errors, resets and frame-stamp gaps, cut episodes
  clipped   FILE [--project P]    channels flat at an end of their storage, a sensor rail or the MAP
                                  sensor calibration (--all adds channels resting at their own stop)
  ve        FILE --project P      VE correction per cell from lambda against target [assumed method],
                                  exclusions counted, verdict; --out writes a changes file for
                                  emublack_project.py apply
  match     FILE --project P      does the log fit the project: line, version, axes, sensor ranges,
                                  logged table values against the project tables
  decode    LIST|CHANNEL VALUE    text of a state or bit-field value (no log needed)
  export    FILE -o OUT.csv       decoded channels to CSV (never overwrites)

Examples
  emublack_log.py info Dyno.emublog --client ~/EMU_BLACK_V2
  emublack_log.py stats Dyno.emublog -c RPM,MAP,wboLambda --where 'RPM > 3000' --client DIR
  emublack_log.py show Dyno.emublog --at 120 --window 1 -c RPM,MAP,IgnAngle --client DIR
  emublack_log.py events Drag.emublog --client DIR
  emublack_log.py ve Dyno.emublog --project car.emub --client DIR --out ve.json
  emublack_log.py decode injCutSrc 8200 --version 3.061 --client DIR
  emublack_log.py export Dyno.emublog -o dyno.csv -c RPM,MAP,TPS --client DIR

The .emublog layout this reader uses (settled on the two V2 samples, not documented by the vendor):
  * gzip stream. After inflating, a 12-byte header, little endian: magic 82 60 44 22, uint32 5,
    uint32 frame count. Then frames of fixed size F = (inflated size - 12) / count (308 in both).
  * A frame holds the channels of the Log definition (XML/Log/versionN_NNN.xml) in XML order:
    ubyte/sbyte 1 byte, word/sword 2, dword 4, little endian; consecutive bit fields (ubyte:N,
    word:N, percent7 = 7 bits) of one base storage share a unit, low bits first
    (emublack_defs.frame_layout). Without that packing every V2 definition from 2.004 on fails the
    plausibility checks on both files; with it 2.108 to 2.175 pass.
  * The definitions cover S bytes (291 for 2.116 to 2.175). Frames in the samples are 308 bytes:
    bytes S..303 are 0 in every frame; bytes 304-305 hold a counter that rises by 1 about every 25
    frames (a seconds count at 25 Hz), bytes 306-307 are constant. No definition describes these 17
    bytes, so the layout is reported as "fitted, partial": a definition is accepted when S = F, or S
    <= F - 4 with bytes S..F-5 zero in every sampled frame, and the decoded channels pass the
    plausibility checks (RPM, MAP, Batt, CLT, IAT, TPS, lambda in physical ranges, RPM and CLT
    smooth, gauge ranges of the definition). Otherwise only the leading fields that can be justified
    are decoded and the output says partial.
  * The firmware version is not in the header. It comes from --definition FILE, --version X.YYY,
    --project FILE (its version attribute), or by fit (every Log definition of the line is tried; all
    that pass are listed and the newest is used, because the data cannot tell them apart).
  * Time: one frame = 1/25 s (V2 logs all channels at 25 Hz [pdf: migration p5]); the tail counter
    confirms about 25 frames per count on both samples. A frameStamp step other than +1 starts a new
    segment (ECU restart or pause); the gap is taken from the tail counter when it is valid.
  * Displayed = raw / divider + offset; a negative divider multiplies. For V3 channels with an offset
    and a divider other than 1 the rule is unsettled (no V3 log): both readings are printed.
  * State lists with bitfield="1" are masks: option N is bit 2^(N-1); values print as the set of
    names. V3 ignError: masks 4 and 8 (CAM SYNC ERROR) come from the V3 help and are not in the
    definition; they are printed as "per help, not in the definition".

CSV (every choice printed by `info`): UTF-8, UTF-16 or Windows-1252; separator ',', ';' or tab; decimal
'.' or ','; header = first row of mostly text before rows of numbers; one unit row allowed; time column
by name (time, czas, zeit ...; s or ms); columns mapped to Log definition channels by symbol name or
userName (needs --client); cells hold displayed values (--values raw scales them); option texts are
mapped back to numbers. Data Master offers separators "system / ;" and "." / "," [pdf: datamaster p41].

Filters (--where): never eval. Channels by name or userName (quote names with blanks) or aliases rpm,
map, tps, clt, iat, lambda, target, ve, ign, batt, stt; operators and or not < <= > >= == != + - * / ( );
functions abs(x), bit(x, n), min(a, b), max(a, b), d(x) (rate per second). An empty cell is neither
true nor false: 'x > 1' and 'not x > 1' both skip it.

--client DIR is a client program folder holding XML/Log (EMU Black V3, V2 or Classic client; repeat for
several, or set EMUBLACK_CLIENT). Without it a binary log shows only its container facts.

Exit codes: 0 ok, 1 found problems (events: an error, protection or sync event or a frame gap;
clipped: a clipped channel; match: the log does not fit), 2 bad input or a format that cannot be read,
3 internal error.
"""

from __future__ import annotations

import argparse
import bisect
import codecs
import csv
import gzip
import io
import json
import math
import re
import statistics
import struct
import sys
import zlib
from array import array
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emublack_defs as ed  # noqa: E402

die = ed.die
NAN = float("nan")
MAX_LOG = 1024 * 1024 * 1024           # inflated or text bytes
V2_MAGIC = bytes.fromhex("82604422")
HEADER = 12
TAIL = 4
BINARY = {".emublog3": "V3", ".emublog": "V2", ".emulog": "Classic"}
EDL = (".bgc", ".bg3", ".bgg")
RATE = 25.0
TESTED = ("tested on two real V2 .emublog files only (Data Master samples); the frame layout is fitted, not "
          "documented: check `info`")
UNTESTED = {
    "V3": ".emublog3 support is UNTESTED: no V3 log sample was available; decoded only if the file fits the V2 "
          "container rule",
    "Classic": ".emulog support is UNTESTED: no Classic log sample was available; decoded only if the file fits "
               "the V2 container rule",
    "csv": "CSV support is UNTESTED: no exported CSV was available and its layout is not documented; check what "
           "`info` detected and assumed",
}
ALIASES = {"rpm": "RPM", "map": "MAP", "tps": "TPS", "clt": "CLT", "iat": "IAT", "lambda": "wboLambda",
           "target": "lambdaTarget", "ve": "VE", "ign": "IgnAngle", "batt": "Batt", "stt": "shorTermTrim"}
STT_NAMES = ("shorTermTrim", "egoCorrection")
# physical sanity ranges for the plausibility check [assumed]
KEY_RANGES = {"RPM": (0, 16000), "MAP": (5, 650), "Batt": (6, 20), "CLT": (-40, 160), "IAT": (-40, 150),
              "TPS": (0, 100), "wboLambda": (0.5, 2.0)}


def finite(v) -> bool:
    return isinstance(v, (int, float)) and v == v and v not in (math.inf, -math.inf)


def fmt(v, digits: int = 4) -> str:
    if v is None or (isinstance(v, float) and not finite(v)):
        return "-"
    if isinstance(v, float):
        return ed.fmt_number(round(v, digits)) if abs(v) >= 10 ** -digits or v == 0 else f"{v:.3g}"
    return str(v)


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^0-9a-zA-Zλ%°]+", " ", str(text).lower()).split())


def decimals_of(ch: Optional[ed.LogChannel]) -> int:
    if ch is None:
        return 4
    p = ed.integer(ch.attrs.get("precision"))
    if p is not None:
        return max(0, min(p, 6))
    d = ch.divider
    return 0 if d <= 1 else max(1, min(5, math.ceil(math.log10(d) - 1e-9)))


def is_state(ch: Optional[ed.LogChannel]) -> bool:
    return ch is not None and (ch.type.startswith("paramList") or ch.type == "bool")


# ============================================================================ log model


@dataclass
class Column:
    name: str                                   # symbol name, else the CSV header
    header: str = ""
    ch: Optional[ed.LogChannel] = None
    pl: Optional[ed.Paramlist] = None
    unit: str = ""
    how: str = ""
    where: str = ""                             # byte.bit in the frame (binary)
    loader: Optional[Callable[[], Tuple[array, Optional[array]]]] = None
    _values: Optional[array] = None
    _alt: Optional[array] = None
    empty: int = 0
    texts_mapped: int = 0
    texts_unknown: int = 0
    converted: str = ""

    def _load(self) -> None:
        if self._values is None:
            if self.loader is None:
                self._values = array("d")
            else:
                self._values, self._alt = self.loader()

    @property
    def values(self) -> array:
        self._load()
        return self._values

    @values.setter
    def values(self, v: array) -> None:
        self._values = v

    @property
    def alt(self) -> Optional[array]:
        self._load()
        return self._alt

    @property
    def label(self) -> str:
        return self.name


@dataclass
class Log:
    path: str
    fmt: str                                    # "V2", "V3", "Classic" (binary) or "csv"
    columns: List[Column] = field(default_factory=list)
    time: List[float] = field(default_factory=list)
    facts: List[Tuple[str, str]] = field(default_factory=list)    # info: detected and decided
    assumptions: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    status: str = ""
    partial: bool = False
    logdef: Optional[ed.LogDef] = None
    def_how: str = ""
    by_name: Dict[str, Column] = field(default_factory=dict)
    segments: List[int] = field(default_factory=list)            # first row of each segment
    gaps: List[Tuple[float, float, str]] = field(default_factory=list)  # (end of segment, start of next, source)
    container: Optional[Container] = None                         # binary: the file as read
    hold_s: float = 1.0
    _held: Dict[int, Sequence[float]] = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.time)

    def add(self, c: Column) -> None:
        self.columns.append(c)
        self.by_name.setdefault(c.name, c)

    def held(self, c: Column) -> Sequence[float]:
        """Values with empty cells filled by the last value for at most hold_s seconds. Read only:
        a column without empty cells returns its own array."""
        hit = self._held.get(id(c))
        if hit is None:
            vals = c.values
            if not c.empty:
                hit = vals
            else:
                hit, last, last_t = [], NAN, -math.inf
                for t, v in zip(self.time, vals):
                    if v == v:
                        last, last_t = v, t
                        hit.append(v)
                    else:
                        hit.append(last if t - last_t <= self.hold_s else NAN)
            self._held[id(c)] = hit
        return hit

    def col(self, name: str) -> Optional[Column]:
        return self.by_name.get(name)


@dataclass
class Ctx:
    clients: List[Path]
    project: Optional[ed.Project] = None
    defs: Optional[ed.Defs] = None
    notes: List[str] = field(default_factory=list)


# ============================================================================ choosing a Log definition


def log_index(clients: Sequence[Path]) -> Dict[str, Path]:
    return ed.definition_index(clients, "Log") if clients else {}


def def_label(ld: ed.LogDef) -> str:
    return f"{ld.path.name}" + (f" ({ed.key_version(ld.key)})" if ld.key else "")


def project_log_def(ctx: Ctx) -> Tuple[Optional[ed.LogDef], str, List[str]]:
    """The Log definition of the project's firmware (its Project definition key when the version is a
    placeholder such as 1.0)."""
    p = ctx.project
    if p is None or not ctx.clients:
        return None, "", []
    notes: List[str] = []
    version = p.version
    if not ed.version_key(version) and ctx.defs is not None:
        m = ed.DEF_FILE.fullmatch(ctx.defs.path.name)
        if m:
            version = f"{int(m.group(1))}.{m.group(2)}"
            notes.append(f"{p.label()} has version=\"{p.version}\"; its settings fit {ctx.defs.path.name}, so the "
                         f"Log definition of {version} is used (a guess)")
    try:
        ld, more = ed.log_defs_for(ctx.clients, version, None, str(p.path))
    except ed.DefsError as e:
        return None, "", [str(e)]
    return ld, f"from --project {p.label()} (version {p.version})", notes + more


def explicit_log_def(args, ctx: Ctx, line: str) -> Tuple[Optional[ed.LogDef], str, List[str]]:
    """--definition, then --version, then --project. (None, '', notes) when none is given."""
    if getattr(args, "definition", None):
        path = Path(args.definition)
        if not path.is_file():
            die(f"--definition {args.definition}: no such file")
        return ed.load_log_definition(path), f"from --definition {path}", []
    if getattr(args, "version", None):
        if not ed.version_key(args.version):
            die(f"--version {args.version}: give major.minor with three digits, e.g. 2.175")
        if not ctx.clients:
            die("--version needs --client DIR (or EMUBLACK_CLIENT): the Log definitions are in the client")
        ld, notes = ed.log_defs_for(ctx.clients, args.version)
        return ld, f"from --version {args.version}", notes
    if ctx.project is not None:
        return project_log_def(ctx)
    return None, "", []


# ============================================================================ binary container


@dataclass
class Container:
    path: str
    line: str
    data: bytes = b""
    gz: bool = False
    magic: bytes = b""
    word2: Optional[int] = None
    count: Optional[int] = None
    frame: Optional[int] = None
    facts: List[Tuple[str, str]] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    @property
    def frames_ok(self) -> bool:
        return not self.problems and bool(self.frame)


def read_container(path: str, line: str) -> Container:
    p = Path(path)
    c = Container(path, line)
    try:
        if p.stat().st_size > MAX_LOG:
            die(f"{path}: larger than {MAX_LOG // 2**30} GB")
        raw = p.read_bytes()
    except OSError as e:
        die(f"{path}: {e.strerror or e}")
    if raw[:2] == b"\x1f\x8b":
        try:
            d = zlib.decompressobj(16 + zlib.MAX_WBITS)
            data = d.decompress(raw, MAX_LOG + 1)
            if len(data) > MAX_LOG:
                die(f"{path}: inflates to more than {MAX_LOG // 2**30} GB")
            if not d.eof:
                c.problems.append("the gzip stream ends early (truncated file?)")
            c.gz = True
        except zlib.error as e:
            die(f"{path}: a damaged gzip stream ({e})")
    else:
        data = raw
    c.data = data
    c.facts.append(("container", (f"gzip, {len(raw)} bytes, inflated {len(data)} bytes" if c.gz else
                                  f"not gzip ({len(raw)} bytes, read as is)")))
    if len(data) < HEADER:
        die(f"{path}: {len(data)} bytes after inflating: too short for a 12-byte header")
    c.magic = data[:4]
    c.word2, c.count = struct.unpack_from("<II", data, 4)
    known = c.magic == V2_MAGIC and c.word2 == 5
    c.facts.append(("header (12 bytes)", f"{data[:HEADER].hex(' ')}: magic {c.magic.hex(' ')}"
                    f"{' (as in the V2 samples)' if c.magic == V2_MAGIC else ' (NOT the V2 sample magic 82 60 44 22)'},"
                    f" uint32 {c.word2}{'' if c.word2 == 5 else ' (the V2 samples hold 5)'}, uint32 {c.count}"))
    body = len(data) - HEADER
    if not known:
        c.problems.append("the header is not the one of the V2 samples (magic 82 60 44 22, then 5)")
    if not c.count:
        c.problems.append("frame count 0 in the header")
    elif body % c.count:
        c.problems.append(f"(size - 12) = {body} is not a multiple of the header frame count {c.count}")
    else:
        c.frame = body // c.count
        c.facts.append(("frames", f"{c.count} frames of {c.frame} bytes: (inflated size - 12) / count = {c.frame} "
                        f"exactly"))
    return c


def raw_field(buf: bytes, frame: int, off: int, size: int, signed: bool, bit: Optional[int], bits: int) -> List[int]:
    """One field of every frame in buf (frames back to back), little endian."""
    if size == 1:
        vals = list(buf[off::frame])
    elif size == 2:
        vals = [a | b << 8 for a, b in zip(buf[off::frame], buf[off + 1::frame])]
    elif size == 4:
        vals = [a | b << 8 | c << 16 | d << 24 for a, b, c, d in
                zip(buf[off::frame], buf[off + 1::frame], buf[off + 2::frame], buf[off + 3::frame])]
    else:
        return []
    if bit is not None:
        mask = (1 << bits) - 1
        return [(v >> bit) & mask for v in vals]
    if signed:
        top = 1 << (8 * size - 1)
        vals = [v - 2 * top if v >= top else v for v in vals]
    return vals


def channel_values(ch: ed.LogChannel, raw: Sequence[int]) -> Tuple[array, Optional[array]]:
    if is_state(ch):
        return array("d", map(float, raw)), None
    distinct = set(raw)      # a channel repeats few raw values: scale each one once

    def scaled(how) -> array:
        return array("d", map({v: how(v) for v in distinct}.__getitem__, raw))

    return scaled(ch.display), None if ch.offset_settled else scaled(ch.display_alt)


@dataclass
class Fit:
    ld: ed.LogDef
    fields: list
    size: int
    fits: bool = False                 # size rule holds
    plausible: bool = False
    size_note: str = ""
    evidence: List[str] = field(default_factory=list)
    fail_offset: Optional[int] = None  # first byte offset whose check failed


SAMPLE_WANT = 1500


def sample_step(n: int, want: int = SAMPLE_WANT) -> int:
    """Every how many frames sample_frames reads one."""
    return max(1, n // want)


def sample_frames(c: Container, want: int = SAMPLE_WANT) -> Tuple[bytes, int]:
    """(frames back to back, number) every k-th frame, at most `want`; plus consecutive runs for smoothness."""
    n, f = c.count or 0, c.frame or 0
    step = sample_step(n, want)
    body = c.data[HEADER:HEADER + n * f]
    if step == 1:
        return body, n
    return b"".join(body[i * f:(i + 1) * f] for i in range(0, n, step)), len(range(0, n, step))


def check_fit(c: Container, ld: ed.LogDef, sample: bytes, ns: int, deep: bool = True,
              memo: Optional[dict] = None) -> Fit:
    """The size rule; with deep also the plausibility checks (add_plausibility)."""
    fields, size = ed.frame_layout(ld.channels)
    fit = Fit(ld, fields, size)
    F = c.frame or 0
    if size == F:
        fit.fits, fit.size_note = True, f"the definition fills the {F}-byte frame exactly"
    elif size <= F - TAIL:
        nonzero = [o for o in range(size, F - TAIL) if any(sample[o::F])]
        if nonzero:
            fit.size_note = (f"definition {size} bytes; frame bytes {size}..{F - TAIL - 1} should be padding but "
                             f"{len(nonzero)} of them hold data (first at {nonzero[0]}): a later firmware's channels")
            fit.fail_offset = nonzero[0]
        else:
            fit.fits = True
            fit.size_note = (f"definition {size} bytes; frame bytes {size}..{F - TAIL - 1} are 0 in every sampled "
                             f"frame; last {TAIL} bytes are the tail ({F - size} bytes not in any definition)")
    else:
        fit.size_note = f"definition {size} bytes does not fit the {F}-byte frame (rule: S = F or S <= F - {TAIL})"
        fit.fail_offset = F if size > F else size
    if deep:
        add_plausibility(c, fit, sample, ns, memo)
    return fit


def add_plausibility(c: Container, fit: Fit, sample: bytes, ns: int, memo: Optional[dict] = None) -> Fit:
    """Run the plausibility checks on a fit whose size rule was checked (its fields are reused)."""
    fit.plausible, fit.evidence, bad = plausibility(c, fit.fields, sample, ns, memo)
    if bad is not None and (fit.fail_offset is None or bad < fit.fail_offset):
        fit.fail_offset = bad
    return fit


def layout_key(ch: ed.LogChannel, off: int, bit: Optional[int], bits: int) -> tuple:
    """What a field's decoded numbers depend on: two definitions that agree here give the same numbers."""
    return (off, ch.size, ch.signed, bit, bits, ch.divider, ch.offset, ch.attrs.get("gaugeMin"),
            ch.attrs.get("gaugeMax"))


def plausibility(c: Container, fields, sample: bytes, ns: int,
                 memo: Optional[dict] = None) -> Tuple[bool, List[str], Optional[int]]:
    """Physical ranges of key channels, smoothness of RPM and CLT, gauge ranges of the definition.
    Returns (pass, evidence lines, first failing byte offset). memo: a dict shared by the calls on
    one file (several candidate definitions); the numbers of a check are kept per field layout, the
    evidence text is built from each definition's own names and units."""
    F = c.frame or 0
    ev: List[str] = []
    first_bad: Optional[int] = None
    ok = True
    memo = {} if memo is None else memo
    by = {ch.name: (ch, off, bit, bits) for ch, off, bit, bits in fields}
    for name, (lo, hi) in KEY_RANGES.items():
        if name not in by:
            continue
        ch, off, bit, bits = by[name]
        if off + ch.size > F:
            continue
        key = ("range", name, layout_key(ch, off, bit, bits))
        if key not in memo:
            vals = [ch.display(v) for v in raw_field(sample, F, off, ch.size, ch.signed, bit, bits)]
            if name == "wboLambda":
                vals = [v for v in vals if v > 0] or [0.0]
            memo[key] = (min(vals), max(vals), sum(lo <= v <= hi for v in vals) / max(1, len(vals)))
        vmin, vmax, share = memo[key]
        good = share >= 0.95
        ev.append(f"{name} @{off}: {fmt(vmin)}..{fmt(vmax)} {ch.unit}, {100 * share:.0f} % in {fmt(lo)}.."
                  f"{fmt(hi)} {'ok' if good else 'FAIL'}")
        if not good:
            ok = False
            first_bad = off if first_bad is None else min(first_bad, off)
    # smoothness on consecutive frames (the first 2000)
    head = c.data[HEADER:HEADER + min(c.count or 0, 2000) * F]
    for name, limit in (("RPM", 300.0), ("CLT", 3.0)):
        if name not in by:
            continue
        ch, off, bit, bits = by[name]
        if off + ch.size > F:
            continue
        key = ("smooth", limit, layout_key(ch, off, bit, bits))
        if key not in memo:
            v = [ch.display(x) for x in raw_field(head, F, off, ch.size, ch.signed, bit, bits)]
            steps = [abs(b - a) for a, b in zip(v, v[1:])]
            memo[key] = sum(s <= limit for s in steps) / len(steps) if steps else None
        smooth = memo[key]
        if smooth is None:
            continue
        good = smooth >= 0.98
        ev.append(f"{name} frame to frame: {100 * smooth:.1f} % of steps within {fmt(limit)} {ch.unit} "
                  f"{'ok' if good else 'FAIL'}")
        if not good:
            ok = False
            first_bad = off if first_bad is None else min(first_bad, off)
    gauged = inrange = 0
    worst: List[Tuple[float, str, int]] = []
    for ch, off, bit, bits in fields:
        if is_state(ch) or off + ch.size > F:
            continue
        key = ("gauge", layout_key(ch, off, bit, bits))
        if key not in memo:
            memo[key] = None
            lo, hi = ed.number(ch.attrs.get("gaugeMin")), ed.number(ch.attrs.get("gaugeMax"))
            if lo is not None and hi is not None and hi > lo:
                vals = [ch.display(v) for v in raw_field(sample, F, off, ch.size, ch.signed, bit, bits)]
                if vals and min(vals) != max(vals):  # constant: not informative
                    span = hi - lo
                    memo[key] = sum(lo - 0.25 * span <= v <= hi + 0.25 * span for v in vals) / len(vals)
        share = memo[key]
        if share is None:
            continue
        gauged += 1
        if share >= 0.9:
            inrange += 1
        else:
            worst.append((share, ch.name, off))
    if gauged:
        share = inrange / gauged
        good = share >= 0.85
        ev.append(f"gauge ranges: {inrange} of {gauged} changing channels stay within their gaugeMin..gaugeMax "
                  f"(+-25 %) in 90 % of samples {'ok' if good else 'FAIL'}"
                  + (f"; outside: {', '.join(f'{n}@{o}' for _, n, o in sorted(worst)[:6])}" if worst else ""))
        if not good:
            ok = False
            off = min(o for _, _, o in worst)
            first_bad = off if first_bad is None else min(first_bad, off)
    if "frameStamp" in by:
        ch, off, bit, bits = by["frameStamp"]
        key = ("stamp", off, ch.size, bit, bits)
        if key not in memo:
            st = raw_field(head, F, off, ch.size, False, bit, bits)
            ones = sum((b - a) & 0xFFFF == 1 for a, b in zip(st, st[1:]))
            memo[key] = (ones / max(1, len(st) - 1), len(st))
        share, n_st = memo[key]
        ev.append(f"frameStamp @{off}: rises by 1 in {100 * share:.1f} % of the first {n_st} frames "
                  f"{'ok' if share >= 0.98 else 'FAIL'}")
        if share < 0.98:
            ok = False
            first_bad = off if first_bad is None else min(first_bad, off)
    return ok, ev, first_bad


def common_prefix(a, b) -> int:
    """Leading fields laid out identically (name, storage, offset, bits) in two layouts."""
    n = 0
    for x, y in zip(a, b):
        if (x[0].name, x[0].storage, x[1], x[2], x[3]) != (y[0].name, y[0].storage, y[1], y[2], y[3]):
            break
        n += 1
    return n


def search_fit(c: Container, clients: Sequence[Path], sample: bytes, ns: int) -> Tuple[List[Fit], int]:
    """Every Log definition of the file's line that passes the size rule and plausibility, newest first;
    and the number tried."""
    idx = log_index(clients)
    keys = ed.line_keys(clients, "Log", c.line)
    passing: List[Fit] = []
    memo: dict = {}   # numbers per field layout, shared by the candidates of this file
    for k in reversed(keys):
        try:
            ld = ed.load_log_definition(idx[k])
        except ed.DefsError:
            continue
        fit = check_fit(c, ld, sample, ns, deep=False)
        if not fit.fits:
            continue
        add_plausibility(c, fit, sample, ns, memo)
        if fit.plausible:
            passing.append(fit)
    return passing, len(keys)


def read_binary(path: str, line: str, args, ctx: Ctx) -> Log:
    log = Log(path, line)
    c = read_container(path, line)
    log.container = c
    log.facts += c.facts
    log.facts.append(("firmware version in the file", "none found: the header holds magic, a constant and the "
                      "frame count only"))
    if not c.frames_ok:
        log.status = "refused: " + "; ".join(c.problems)
        log.facts.append(("decision", log.status + ". Nothing decoded."))
        return log
    sample, ns = sample_frames(c)
    ld, how, notes = explicit_log_def(args, ctx, line)
    log.notes += notes
    chosen: Optional[Fit] = None
    fit_list: List[Fit] = []
    tried = 0
    if ld is not None:
        chosen = check_fit(c, ld, sample, ns)
        if ctx.clients and not (chosen.fits and chosen.plausible):
            fit_list, tried = search_fit(c, ctx.clients, sample, ns)
    elif ctx.clients:
        fit_list, tried = search_fit(c, ctx.clients, sample, ns)
        if fit_list:
            chosen = fit_list[0]
            how = (f"by fit: {len(fit_list)} of {tried} {line} Log definitions pass the size rule and the plausibility "
                   f"checks ({ed.ranges_text([f.ld.key for f in fit_list if f.ld.key])}); the data cannot tell them apart, "
                   f"the newest is used. Give --project, --version or --definition when the firmware is known")
        else:
            how = f"by fit: none of {tried} {line} Log definitions fits"
    else:
        log.status = "container only: no --client, so no Log definition (channel names, sizes, scaling)"
        log.facts.append(("decision", log.status))
        stamp_facts(log, c)
        return log
    log.def_how = how
    log.facts.append(("definition", (def_label(chosen.ld) if chosen else "none") + f" ({how})"))
    if chosen is None:
        log.status = "refused: no Log definition fits this file"
        log.facts.append(("decision", log.status + ". Header, frame size and frame stamp above are all that "
                          "could be established."))
        stamp_facts(log, c)
        return log
    log.logdef = chosen.ld
    log.facts.append(("size rule", chosen.size_note))
    step = sample_step(c.count or 0)
    log.facts.append(("plausibility sample", f"ranges from every {step}. frame ({ns} of {c.count}), smoothness and "
                      f"frameStamp from the first 2000 frames: min/max below can differ from `stats`, which reads all"
                      if step > 1 else f"all {ns} frames"))
    for e in chosen.evidence:
        log.facts.append(("plausibility", e))
    upto = None
    if chosen.fits and chosen.plausible:
        log.status = ("decoded, fitted layout (PARTIAL: " + (f"{c.frame - chosen.size} bytes per frame are not in "
                      f"the definition" if chosen.size < c.frame else "frame size matches") + ")")
        log.partial = chosen.size < c.frame
    else:
        best = fit_list[0] if fit_list else None
        if best is not None and best.ld.path != chosen.ld.path:
            n = common_prefix(chosen.fields, best.fields)
            upto = chosen.fields[n][1] if n < len(chosen.fields) else chosen.size
            why = (f"{chosen.ld.path.name}, chosen {how.split(' (')[0]}, does not fit; {len(fit_list)} definition(s) do "
                   f"({ed.ranges_text([f.ld.key for f in fit_list if f.ld.key])}); the first {n} channels (bytes "
                   f"0..{upto - 1}) are laid out the same in {chosen.ld.path.name} and {best.ld.path.name}, so only "
                   f"those are decoded. Use --version {ed.key_version(best.ld.key) if best.ld.key else 'X.YYY'} to "
                   f"decode all")
        else:
            upto = chosen.fail_offset if chosen.fail_offset is not None else 0
            why = (f"the layout is not accepted (size rule {'ok' if chosen.fits else 'failed'}, plausibility "
                   f"{'ok' if chosen.plausible else 'failed'}); only channels before byte {upto}, where the first "
                   f"check failed, are decoded")
        log.status = "PARTIAL decode: " + why
        log.partial = True
    log.facts.append(("decision", log.status))
    F, n = c.frame, c.count
    body = c.data[HEADER:HEADER + n * F]
    for ch, off, bit, bits in chosen.fields:
        if off + ch.size > F or (upto is not None and off >= upto):
            continue
        pl = chosen.ld.paramlist_of(ch)

        def loader(ch=ch, off=off, bit=bit, bits=bits):
            return channel_values(ch, raw_field(body, F, off, ch.size, ch.signed, bit, bits))
        log.add(Column(ch.name, ch.user_name or ch.name, ch, pl, ch.unit, "frame",
                       f"{off}" + (f".{bit}" if bit is not None else ""), loader))
    time_base(log, c, chosen, args)
    log.assumptions += [
        "frame layout: channels in XML order, little endian, bit fields of one base storage packed low bits first "
        "(fitted on the V2 samples, not documented)",
        "bitfield lists: option N = bit 2^(N-1) (documented for the lists the V3 help prints, assumed for others)",
    ]
    return log


def scaling_assumption(log: Log) -> str:
    """The log scaling rule, with the evidence this file holds: a changing channel with an offset and a
    divider other than 1, read both ways (computed now, not quoted from another file)."""
    text = "displayed = raw / divider + offset, a negative divider multiplies [assumed]"
    for c in log.columns:
        ch = c.ch
        if ch is None or is_state(ch) or ch.offset_settled or c.alt is None:
            continue
        main = [v for v in c.values if finite(v)]
        alt = [v for v in c.alt if finite(v)]
        if not main or min(main) == max(main):
            continue
        return (text + f"; in this file {ch.name} (divider {fmt(ch.divider)}, offset {fmt(ch.offset)}, unit "
                f"{ch.unit or '-'!r}) reads {fmt(min(main))}..{fmt(max(main))} this way and {fmt(min(alt))}..{fmt(max(alt))} "
                f"as (raw + offset) / divider: this supports the rule under the fitted layout, it does not prove it"
                + ("" if log.fmt == "V2" else f"; {log.fmt} channels with an offset print both readings"))
    return text + "; no changing channel with an offset in this file tests it: channels with an offset print both readings"


def stamp_facts(log: Log, c: Container) -> None:
    F, n = c.frame or 0, c.count or 0
    if not F or F < 2:
        return
    body = c.data[HEADER:HEADER + n * F]
    st = raw_field(body, F, 0, 2, False, None, 16)
    jumps = [i for i in range(1, len(st)) if (st[i] - st[i - 1]) & 0xFFFF != 1]
    log.facts.append(("first word of each frame", f"{st[0]} .. {st[-1]}; rises by 1 except at {len(jumps)} frame(s)"
                      f"{' (' + ', '.join(map(str, jumps[:5])) + ')' if jumps else ''}: the frame stamp of the V2 "
                      f"samples"))


def time_base(log: Log, c: Container, fit: Fit, args) -> None:
    F, n = c.frame, c.count
    body = c.data[HEADER:HEADER + n * F]
    rate = args.rate or RATE
    st = raw_field(body, F, 0, 2, False, None, 16) if fit.fields and fit.fields[0][0].name == "frameStamp" else []
    starts = [0] + [i for i in range(1, len(st)) if (st[i] - st[i - 1]) & 0xFFFF != 1]
    tail = raw_field(body, F, F - TAIL, 2, False, None, 16) if fit.size <= F - TAIL else []
    counter_ok = False
    if tail:
        start_set = set(starts)
        diffs = [(tail[i] - tail[i - 1]) & 0xFFFF for i in range(1, len(tail)) if i not in start_set]
        counter_ok = bool(diffs) and sum(d in (0, 1) for d in diffs) / len(diffs) >= 0.999
        if counter_ok:
            seg_frames = seg_counts = 0
            for k, s in enumerate(starts):
                e = (starts[k + 1] if k + 1 < len(starts) else n) - 1
                seg_frames += e - s
                seg_counts += (tail[e] - tail[s]) & 0xFFFF
            per = seg_frames / seg_counts if seg_counts else NAN
            log.facts.append(("tail", f"bytes {F - TAIL}-{F - 3}: a counter, {tail[0]} .. {tail[-1]}, +1 every "
                              f"{fmt(per, 2)} frames ({fmt(per * 1 / rate if finite(per) else NAN, 3)} s at "
                              f"{fmt(rate)} Hz): read as seconds [assumed]; bytes {F - 2}-{F - 1}: "
                              f"{body[F - 2:F].hex(' ')} in the first frame, meaning unknown"))
        else:
            log.facts.append(("tail", f"bytes {F - TAIL}..{F - 1}: not a steady counter here; not used"))
    t: List[float] = []
    offset = 0.0
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else n
        if k:
            prev_end = t[-1] + 1 / rate
            gap = NAN
            if counter_ok:
                gap = float((tail[s] - tail[starts[k - 1]]) & 0xFFFF)
            new = starts[k - 1]
            offset = (t[new] + gap) if finite(gap) and t[new] + gap >= prev_end else prev_end
            from_tail = finite(gap) and offset != prev_end
            if from_tail:
                source, short = "taken from the tail counter [assumed]", "gap from the tail counter [assumed]"
            elif counter_ok:
                source = ("length unknown (the tail counter gives less than its 1 s resolution): the next segment "
                          "is placed right after")
                short = "gap under the tail counter's 1 s resolution"
            else:
                source = "length unknown (no valid tail counter): the next segment is placed right after"
                short = "gap length unknown"
            log.gaps.append((t[-1], offset, source))
            log.notes.append(f"frameStamp jumps at frame {s} ({st[s - 1]} -> {st[s]}): no frames from "
                             f"{fmt(t[-1], 2)} s to {fmt(offset, 2)} s ({short})")
        t += [offset + (i - s) / rate for i in range(s, e)]
    log.time = t
    log.segments = starts
    log.facts.append(("time base", f"{fmt(rate)} Hz per frame ({'--rate' if args.rate else 'V2 logs every channel at 25 Hz [pdf: migration p5]'})"
                      f", {len(starts)} segment(s), {fmt(t[-1] if t else 0, 2)} s"))


# ============================================================================ CSV


NUM = re.compile(r"^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$")
CLOCK = re.compile(r"^(\d+):(\d{1,2})(?::(\d{1,2}))?([.,]\d+)?$")
HEADER_UNIT = re.compile(r"^(.*?)\s*[\[(]([^\])]*)[\])]\s*$")
TIME_NAMES = {"time", "t", "timestamp", "time s", "log time", "logtime", "czas", "zeit", "seconds", "time ms"}


def is_num(cell: str) -> bool:
    return bool(NUM.match(cell.strip()))


def to_float(cell: str, decimal: str) -> float:
    c = cell.strip()
    if not c:
        return NAN
    if decimal == ",":
        c = c.replace(",", ".")
    try:
        v = float(c)
        return v if finite(v) else NAN
    except ValueError:
        m = CLOCK.match(c)
        if m:
            h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
            frac = float("0." + m.group(4)[1:]) if m.group(4) else 0.0
            return (h * 3600 + mi * 60 + s + frac) if m.group(3) is not None else (h * 60 + mi + frac)
        return NAN


def sniff(lines: List[str]) -> Tuple[str, int]:
    best = (",", 1, -1.0)
    for delim in (";", "\t", ","):
        rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim, quotechar='"'))
        counts = [len(r) for r in rows if any(c.strip() for c in r)]
        if not counts:
            continue
        mode = max(set(counts), key=counts.count)
        score = counts.count(mode) / len(counts) * (mode > 1) + (mode > 1) * 0.001 * min(mode, 500)
        if score > best[2]:
            best = (delim, mode, score)
    return best[0], best[1]


def split_unit(header: str) -> Tuple[str, str]:
    m = HEADER_UNIT.match(header)
    if m and m.group(1):
        return m.group(1).strip(), m.group(2).strip()
    return header.strip(), ""


def name_index(ld: ed.LogDef) -> Tuple[Dict[str, ed.LogChannel], Dict[str, List[ed.LogChannel]]]:
    by_sym = {}
    for ch in ld.channels:
        by_sym.setdefault(ch.name.lower(), ch)
    by_user: Dict[str, List[ed.LogChannel]] = {}
    for ch in ld.channels:
        if ch.user_name:
            by_user.setdefault(norm(ch.user_name), []).append(ch)
    return by_sym, by_user


def match_header(ld: Optional[ed.LogDef], index, header: str) -> Tuple[Optional[ed.LogChannel], str]:
    if ld is None:
        return None, "no Log definition (no --client)"
    by_sym, by_user = index
    h = header.strip().strip('"')
    ch = by_sym.get(h.lower())
    if ch is not None:
        return ch, "symbol name"
    hits = by_user.get(norm(h), [])
    if len(hits) == 1:
        return hits[0], "userName"
    if hits:
        return None, f"ambiguous userName: {', '.join(c.name for c in hits[:4])}"
    return None, "no channel of this name"


def text_value(pl: ed.Paramlist, text: str) -> float:
    """An option text (bit fields: names joined by + , ; |), else 'N text' as `show` prints it -> number.
    The option text comes first: some begin with a number ('40 uSec' is option 0 of knockIntegrator)."""
    v = pl.value_of(text) if pl.bitfield else pl.lookup(text)
    if v is not None:
        return float(v)
    m = re.match(r"^\s*(-?\d+)\s+\S", text)
    return float(m.group(1)) if m else NAN


def read_csv(path: str, args, ctx: Ctx) -> Log:
    p = Path(path)
    log = Log(path, "csv", hold_s=getattr(args, "hold", 1.0))
    try:
        if p.stat().st_size > MAX_LOG:
            die(f"{path}: larger than {MAX_LOG // 2**30} GB")
        with open(p, "rb") as fh:
            head = fh.read(4096)
    except OSError as e:
        die(f"{path}: {e.strerror or e}")
    if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        tries = [("utf-16", "UTF-16")]
    elif head.startswith(codecs.BOM_UTF8):
        tries = [("utf-8-sig", "UTF-8 with BOM")]
    elif b"\x00" in head:
        die(f"{path}: binary data, not a CSV; for an EMU Black log use its .emublog / .emublog3 / .emulog suffix")
    else:
        tries = [("utf-8", "UTF-8"), ("cp1252", "Windows-1252")]
    text = label = None
    for enc, lab in tries:
        try:
            text, label = p.read_text(encoding=enc, errors="strict"), lab
            break
        except UnicodeDecodeError:
            continue
        except OSError as e:
            die(f"{path}: {e.strerror or e}")
    if text is None:
        die(f"{path}: not readable as {' or '.join(t[1] for t in tries)}")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        die(f"{path}: empty file")
    try:
        delim, ncols = sniff(lines[:60])
        buf, text = io.StringIO(text), None      # keep one copy of the text while parsing
        same: Dict[str, str] = {}                # one string object per distinct cell: log values repeat
        rows = [r for r in ([same.setdefault(c, c) for c in map(str.strip, r)]
                            for r in csv.reader(buf, delimiter=delim, quotechar='"')) if any(r)]
        del same
    except csv.Error as e:
        die(f"{path}: not readable as CSV ({e})")
    if ncols < 2:
        die(f"{path}: no ',', ';' or tab separated columns found; is this a CSV export?")
    del lines
    del buf
    header_at = None
    for i, row in enumerate(rows[:200]):
        cells = [c for c in row if c]
        if len(row) < max(2, int(ncols * 0.8)) or not cells:
            continue
        textish = sum(not is_num(c) for c in cells) / len(cells)
        after = [sum(is_num(c) for c in r if c) / max(1, len([c for c in r if c])) for r in rows[i + 1:i + 6]]
        # a row of names only, straight above a row with numbers, is the header even when most data
        # cells are option texts (export --text of mostly state channels)
        if textish >= 0.5 and after and (max(after) >= 0.5 or (textish == 1 and after[0] > 0)):
            header_at = i
            break
    if header_at is None:
        die(f"{path}: no header row (names followed by rows of numbers) in the first 200 rows")
    header = rows[header_at]
    start = header_at + 1
    units = [""] * len(header)
    nxt = rows[start] if start < len(rows) else []
    cells = [c for c in nxt if c]
    # units hold no numbers: a first data row of mostly option texts is not a unit row
    unit_row = bool(cells) and not any(is_num(c) for c in cells) and all(len(c) <= 16 for c in cells)
    if unit_row:
        units = [c.strip("[]() ") for c in nxt] + [""] * (len(header) - len(nxt))
        start += 1
    data = rows[start:]
    decimal = "."
    if delim != ",":
        sample = [c for r in data[:300] for c in r if c]
        commas = sum(bool(re.fullmatch(r"[+-]?\d+,\d+", c)) for c in sample)
        dots = sum(bool(re.fullmatch(r"[+-]?\d+\.\d+", c)) for c in sample)
        decimal = "," if commas > dots else "."
    # Log definition: --definition / --version / --project, else the best match by column names
    ld, how, notes = explicit_log_def(args, ctx, "")
    log.notes += notes
    names = [split_unit(h)[0] for h in header]
    if ld is None and ctx.clients:
        idx = log_index(ctx.clients)
        best = None
        for line in ("V3", "V2", "Classic"):
            keys = ed.line_keys(ctx.clients, "Log", line)
            if not keys:
                continue
            cand = ed.load_log_definition(idx[keys[-1]])
            index = name_index(cand)
            score = sum(match_header(cand, index, h)[0] is not None for h in names)
            if best is None or score > best[0]:
                best = (score, cand, line)
        if best is not None:
            ld = best[1]
            how = (f"by column names: the newest Log definition of each line in the clients was tried; "
                   f"{best[1].path.name} ({best[2]}) matches {best[0]} of {len(names)} columns. Give --project or "
                   f"--version when the firmware is known")
    log.logdef, log.def_how = ld, how
    index = name_index(ld) if ld is not None else ({}, {})
    t_idx = None
    for i, h in enumerate(header):
        name, unit = split_unit(h)
        unit = unit or units[i]
        if norm(name) in TIME_NAMES or (unit.lower() in ("s", "ms", "h:mm:ss") and "time" in norm(name)):
            t_idx = i
            break
    width = len(header)
    bad_rows = 0
    fixed = []
    for r in data:
        if len(r) != width:
            bad_rows += 1
            r = (r + [""] * width)[:width]
        fixed.append(r)
    n = len(fixed)
    cols_cells: List[Optional[tuple]] = list(zip(*fixed)) if fixed else [()] * width
    del rows, data, fixed                       # the columns hold the cells from here on
    t_unit = ""
    for i, h in enumerate(header):
        name, unit = split_unit(h)
        unit = unit or units[i]
        cells_i = cols_cells[i] if i < len(cols_cells) else ()
        if i < len(cols_cells):
            cols_cells[i] = None                # free each column's cells once read
        if i == t_idx:
            t_unit = unit
            tv = [to_float(x, decimal) for x in cells_i]
            continue
        ch, mhow = match_header(ld, index, name)
        pl = ld.paramlist_of(ch) if (ld is not None and ch is not None) else None
        col = Column(ch.name if ch else name, h, ch, pl, unit or (ch.unit if ch else ""), mhow if ch else "")
        if not ch:
            col.how = mhow
        vals = array("d")
        mapped: Dict[str, float] = {}            # option text -> number, looked up once per distinct text
        for x in cells_i:
            v = to_float(x, decimal)
            if not finite(v):
                if not x.strip():
                    col.empty += 1
                else:
                    if pl is not None:
                        if x not in mapped:
                            mapped[x] = text_value(pl, x)
                        v = mapped[x]
                    if finite(v):
                        col.texts_mapped += 1
                    else:
                        col.texts_unknown += 1
            vals.append(v)
        if getattr(args, "values", "shown") == "raw" and ch is not None and not is_state(ch):
            alt = None if ch.offset_settled else array("d", (ch.display_alt(v) for v in vals))
            vals = array("d", (ch.display(v) for v in vals))
            col._alt = alt
            col.converted = "raw cells scaled by the definition (--values raw)"
        col.values = vals
        if col.name in log.by_name:
            col.name = f"{col.name} ({h})"
        log.add(col)
    if t_idx is not None:
        scale = {"ms": 1e-3, "us": 1e-6, "min": 60.0}.get(t_unit.lower(), 1.0)
        good = [x for x in tv if finite(x)]
        steps = sorted(b - a for a, b in zip(good, good[1:]) if b > a)
        note = f"column '{header[t_idx]}', unit {t_unit or 'none: seconds assumed'}"
        if not t_unit and steps and steps[len(steps) // 2] >= 1 and all(x == int(x) for x in good[:500]):
            scale, note = 1e-3, f"column '{header[t_idx]}', no unit: whole numbers with steps of 1 or more read as ms [assumed]"
        t = [x * scale if finite(x) else NAN for x in tv]
        for k in range(len(t)):
            if not finite(t[k]):
                t[k] = t[k - 1] if k else 0.0
        if any(b < a for a, b in zip(t, t[1:])):
            log.notes.append("time column is not increasing everywhere (joined logs or a clock jump?)")
    else:
        hz = args.rate or 25.0
        t = [k / hz for k in range(n)]
        note = f"no time column found: {fmt(hz)} Hz {'(--rate)' if args.rate else 'assumed (give --rate)'}"
    log.time = t
    if not n:
        die(f"{path}: header found but no data rows")
    matched = [c for c in log.columns if c.ch is not None]
    log.facts += [("encoding", label), ("column separator", {",": "comma", ";": "semicolon", "\t": "tab"}[delim]),
                  ("decimal mark", repr(decimal)), ("header row", f"row {header_at + 1} ({header_at} row(s) before it skipped)"),
                  ("unit row", "yes" if unit_row else "no"), ("time", note),
                  ("values", "raw, scaled by the definition (--values raw)" if getattr(args, "values", "shown") == "raw"
                   else "displayed values as exported [assumed]"),
                  ("rows with another column count", str(bad_rows)),
                  ("definition", (def_label(ld) + f" ({how})") if ld else "none (no --client): columns by header only"),
                  ("columns matched", f"{len(matched)} of {len(log.columns)}")]
    log.status = "CSV read (untested)"
    return log


# ============================================================================ loading


def make_ctx(args, need_client: bool = False, need_project: bool = False) -> Ctx:
    clients = ed.clients_of(args, "names, sizes and scaling come from the client's XML/Log" if need_client else "")
    ctx = Ctx(clients)
    if getattr(args, "project", None):
        ctx.project = ed.open_project(args.project)
        if clients:
            ctx.defs, notes = ed.defs_for(clients, ctx.project, getattr(args, "cmd", "") == "info")
            ctx.notes += notes
    elif need_project:
        die("needs --project FILE: the project the log was recorded with (.emub3, .emub or .emu)")
    return ctx


def load(args, need_client: bool = False, need_project: bool = False) -> Tuple[Ctx, Log]:
    path = args.file
    suffix = Path(path).suffix.lower()
    if suffix in EDL:
        die(f"{path}: an EDL-1 logger file ({suffix}). Its format is not documented in any source this skill has "
            f"and no sample was available, so it is not read. Open it in the EMU Black client (Graph Log, Open log) "
            f"or Data Master and export CSV, then run this script on the .csv")
    ctx = make_ctx(args, need_client and not getattr(args, "definition", None), need_project)
    if suffix in BINARY:
        log = read_binary(path, BINARY[suffix], args, ctx)
        if not log.columns and need_client:
            die(f"{path}: nothing decoded ({log.status}); run `info` for the container facts")
    else:
        log = read_csv(path, args, ctx)
    if not log.time and log.columns:
        die(f"{path}: no rows")
    return ctx, log


def resolve(log: Log, key: str) -> Optional[Column]:
    k = key.strip().strip('"').strip("'")
    if k in log.by_name:
        return log.by_name[k]
    a = ALIASES.get(k.lower())
    if a == "shorTermTrim" and a not in log.by_name:
        a = "egoCorrection"
    if a and a in log.by_name:
        return log.by_name[a]
    low = k.lower()
    for c in log.columns:
        if c.name.lower() == low:
            return c
    hits = [c for c in log.columns if (c.ch is not None and c.ch.user_name and norm(c.ch.user_name) == norm(k))
            or norm(c.header) == norm(k)]
    return hits[0] if len(hits) == 1 else None


name_match = ed.name_match


def value_text(c: Optional[Column], v: float) -> str:
    if not finite(v):
        return "-"
    pl = c.pl if c is not None else None
    if pl is not None and v == int(v):
        iv = int(v)
        t = pl.text(iv)   # bit fields: the set names; 0 is option 0 or "none set"
        return f"{iv} {t}" if t is not None else f"{iv} (not in {pl.name})"
    return fmt(v, decimals_of(c.ch) if c is not None else 4)


def option_text(pl: ed.Paramlist, v: int) -> str:
    """The option text alone (bit fields: names joined by ' + ', 0 as option 0 or '0'); the number
    when the list lacks it. A text that reads as a number ('1' is option 0 of tblSet) is written
    'N text', as `show` prints it, since a CSV cell that is a number is read as the option number."""
    if pl.bitfield and v == 0:
        t = next((o.name for o in pl.options if o.value == 0), None)
    else:
        t = pl.text(v)
    if t is None:
        return str(v)
    return f"{v} {t}" if finite(to_float(t, ".")) or finite(to_float(t, ",")) else t


class Out:
    def __init__(self, args, log: Optional[Log] = None):
        self.args, self.lines, self.data, self.tail = args, [], {}, []
        if log is not None:
            note = TESTED if log.fmt == "V2" else UNTESTED.get(log.fmt, "")
            self.data["support"] = note
            dur = (log.time[-1] - log.time[0]) if log.time else 0.0
            self.lines.append(f"log: {log.path}, {log.fmt}, {log.n} rows, {fmt(dur, 2)} s, {len(log.columns)} channels; "
                              f"{log.status}")
            self.lines.append(f"note: {note}")
            self.data.update({"file": log.path, "format": log.fmt, "rows": log.n, "status": log.status,
                              "partial": log.partial})

    def done(self, ctx: Optional[Ctx] = None, log: Optional[Log] = None) -> None:
        notes = list(dict.fromkeys((ctx.notes if ctx else []) + (log.notes if log else [])))
        if self.args.json:
            self.data["notes"] = notes
            print(json.dumps(ed.clean(self.data, 6), indent=1, ensure_ascii=False))
        else:
            print("\n".join(self.lines + [f"note: {n}" for n in notes] + self.tail))


def table(rows: List[List[str]], header: List[str]) -> str:
    widths = [max(len(str(x)) for x in c) for c in zip(header, *rows)] if rows else [len(h) for h in header]
    out = ["  ".join(str(h).ljust(w) for h, w in zip(header, widths))]
    out += ["  ".join(str(x).ljust(w) for x, w in zip(r, widths)) for r in rows]
    return "\n".join(out)


def pct(vals: List[float], p: float) -> float:
    if not vals:
        return NAN
    s = sorted(vals)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (k - lo)


def rate_of(log: Log, vals: Sequence[float], window: float = 0.1) -> List[float]:
    out, t, j = [], log.time, 0
    for i in range(len(vals)):
        while j < i and t[i] - t[j] > window:
            j += 1
        k = j if j < i else max(0, i - 1)
        dt = t[i] - t[k]
        out.append((vals[i] - vals[k]) / dt if dt > 0 and finite(vals[i]) and finite(vals[k]) else NAN)
    return out


def running(log: Log, min_rpm: float) -> List[bool]:
    st = log.col("EMUState")
    if st is not None and st.pl is not None:
        run = st.pl.lookup("RUNNING")
        if run is not None:
            return [v == run for v in log.held(st)]
    rpm = log.col("RPM")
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


# ============================================================================ filter expressions


def truth(v: float) -> bool:
    return bool(v) and finite(v)


def not_(v: float) -> float:
    return v if v != v else (0.0 if v else 1.0)


def cmp_(f, a: float, b: float) -> float:
    return NAN if (a != a or b != b) else float(f(a, b))


def and_(a: float, b: float) -> float:
    if (a == a and not a) or (b == b and not b):
        return 0.0
    return NAN if (a != a or b != b) else 1.0


def or_(a: float, b: float) -> float:
    if truth(a) or truth(b):
        return 1.0
    return NAN if (a != a or b != b) else 0.0


_TOK = re.compile(r"""\s*(?:(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<str>"[^"]*"|'[^']*')|
    (?P<op><=|>=|==|!=|[<>()+\-*/,])|(?P<name>[A-Za-z_][A-Za-z0-9_.]*))""", re.X)


class Expr:
    """A --where filter compiled to row -> float. Never uses eval."""

    def __init__(self, text: str, log: Log):
        self.log, self.toks, self.p = log, [], 0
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

    def _cmp(self):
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
        c = resolve(self.log, key)
        if c is None:
            die(f"filter: no channel {key!r} (see `channels`)")
        return self.log.held(c)

    def _func(self, name: str):
        self._take("(")
        if name == "d":
            kind, val = self._take()
            if kind != "name":
                die("d() takes a channel")
            dc = rate_of(self.log, self._channel(val))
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
                return float(int(x) >> int(n) & 1) if finite(x) and finite(n) and n >= 0 else NAN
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
                v = NAN
            out.append(truth(v))
        return out


def select(log: Log, args) -> List[bool]:
    m = [True] * log.n
    t0, t1 = getattr(args, "t_from", None), getattr(args, "t_to", None)
    if t0 is not None or t1 is not None:
        m = [(t0 is None or t >= t0) and (t1 is None or t <= t1) for t in log.time]
    if getattr(args, "where", None):
        m = [a and b for a, b in zip(m, Expr(args.where, log).mask())]
    return m


CORE = ("RPM", "MAP", "TPS", "wboLambda", "lambdaTarget", "IgnAngle", "CLT", "VE")


def pick(log: Log, spec: Optional[str], default: Sequence[str] = CORE) -> List[Column]:
    if not spec:
        return [c for c in (log.col(d) for d in default) if c is not None] or log.columns[:8]
    out = []
    for key in [k for k in spec.split(",") if k.strip()]:
        c = resolve(log, key)
        if c is None:
            die(f"no channel '{key.strip()}' (see `channels`)")
        out.append(c)
    return out


def unit_notes(cols: Sequence[Column]) -> List[str]:
    """A unit '%' on a channel with offset 1 (V2 lambdaErrorMult): the value is a factor around 1."""
    return [f"note: {c.name}: unit '{c.unit}' is the definition's text; under raw / divider + offset (offset "
            f"{fmt(c.ch.offset)}) the value is a factor around 1, not a percentage" for c in cols
            if c.ch is not None and c.ch.unit == "%" and c.ch.offset == 1 and not is_state(c.ch)]


def need_columns(log: Log) -> None:
    if not log.columns:
        die(f"{log.path}: no channels decoded ({log.status}); run `info`")


# ============================================================================ info, channels, stats, show


def cmd_info(args) -> int:
    ctx, log = load(args)
    o = Out(args, log)
    o.lines.append("detected and decided:")
    o.lines += [f"  {k}: {v}" for k, v in log.facts]
    seg = segment_lines(log)
    if seg:
        o.lines.append("segments (time in s from the first frame):")
        o.lines += [f"  {x}" for x in seg]
        o.data["segments"] = segment_data(log)
    if log.columns and log.fmt != "csv":
        log.assumptions.insert(1, scaling_assumption(log))
    if log.assumptions:
        o.lines.append("assumed:")
        o.lines += [f"  {a}" for a in log.assumptions]
    unsettled = [c.name for c in log.columns if c.ch is not None and not is_state(c.ch) and not c.ch.offset_settled
                 and log.fmt != "V2"]
    if unsettled:
        o.lines.append(f"  offset rule unsettled for {len(unsettled)} channel(s) (no {log.fmt} sample): "
                       f"{', '.join(unsettled[:12])}{' ...' if len(unsettled) > 12 else ''}; `channels` prints both "
                       f"readings, raw/divider+offset and (raw+offset)/divider")
    if log.fmt == "csv":
        unmatched = [c for c in log.columns if c.ch is None]
        for c in log.columns:
            if c.texts_mapped or c.texts_unknown:
                o.lines.append(f"  {c.name}: {c.texts_mapped} option texts mapped, {c.texts_unknown} cells not readable")
        if unmatched:
            o.lines.append("unmatched columns:")
            o.lines += [f"  '{c.header}': {c.how}" for c in unmatched[:args.limit]]
    o.data.update({"facts": [{"what": k, "value": v} for k, v in log.facts], "assumptions": log.assumptions,
                   "definition": str(log.logdef.path) if log.logdef else None, "definition_how": log.def_how})
    o.done(ctx, log)
    return 0


def segment_data(log: Log) -> List[dict]:
    ends = log.segments[1:] + [log.n]
    out = []
    for k, (a, b) in enumerate(zip(log.segments, ends)):
        d = {"segment": k + 1, "start": log.time[a], "end": log.time[b - 1], "frames": b - a}
        if k < len(log.gaps):
            d["gap_after"] = {"from": log.gaps[k][0], "to": log.gaps[k][1], "source": log.gaps[k][2]}
        out.append(d)
    return out


def segment_lines(log: Log) -> List[str]:
    """One line per segment (start, end, frames) and one per gap with where its length came from."""
    if len(log.segments) < 2 or not log.time:
        return []
    out = []
    for d in segment_data(log):
        out.append(f"segment {d['segment']}: {fmt(d['start'], 2)} .. {fmt(d['end'], 2)} s, {d['frames']} frames")
        g = d.get("gap_after")
        if g:
            out.append(f"no frames from {fmt(g['from'], 2)} s to {fmt(g['to'], 2)} s; gap {g['source']}")
    return out


def cmd_channels(args) -> int:
    ctx, log = load(args)
    need_columns(log)
    o = Out(args, log)
    pat = args.pattern

    def hit(c: Column) -> bool:
        return not pat or any(name_match(t, pat) for t in (c.name, (c.ch.user_name if c.ch else "") or "", c.header))
    rows, data = [], []
    for c in log.columns:
        un = c.ch.user_name if c.ch else ""
        if not hit(c):
            continue
        vals = [v for v in c.values if finite(v)]
        lo, hi = (min(vals), max(vals)) if vals else (NAN, NAN)
        enum = (c.pl.name + (" (bits)" if c.pl.bitfield else "")) if c.pl else ""
        storage = f"{c.ch.storage}@{c.where}" if (c.ch and c.where) else (c.ch.storage if c.ch else "-")
        mean = fmt(statistics.fmean(vals)) if vals and not c.pl else "-"
        alt = ""
        if c.alt is not None and log.fmt != "V2":
            av = [v for v in c.alt if finite(v)]
            alt = f"alt {fmt(min(av))}..{fmt(max(av))}" if av else ""
        rows.append([c.name[:28], (un or "")[:26], c.unit or "-", storage, enum or "-", value_text(c, lo), mean,
                     value_text(c, hi), alt])
        data.append({"name": c.name, "userName": un, "unit": c.unit, "storage": storage, "enum": enum, "min": lo,
                     "max": hi, "alt_reading": alt})
    if pat and not rows:
        o.lines.append(f"no channel matches {pat!r} (glob or case-insensitive substring of the name, userName or "
                       f"header; 'a|b' for alternatives)")
    else:
        o.lines.append(table(rows, ["channel", "userName", "unit", "storage@byte", "enum", "min", "mean", "max",
                                    "other offset reading"]))
    o.lines += unit_notes([c for c in log.columns if hit(c)])
    o.data["channels"] = data
    o.done(ctx, log)
    return 0


def cmd_stats(args) -> int:
    ctx, log = load(args)
    need_columns(log)
    cols = pick(log, args.channels)
    mask = select(log, args)
    o = Out(args, log)
    o.lines.append(f"rows selected: {sum(mask)} of {log.n}" + (f" where {args.where}" if args.where else ""))
    rows, data = [], []
    for c in cols:
        vals = [v for v, m in zip(c.values, mask) if m and finite(v)]
        if not vals:
            rows.append([c.label, "0"] + ["-"] * 6)
            continue
        st = [min(vals), pct(vals, 5), statistics.fmean(vals), pct(vals, 50), pct(vals, 95), max(vals)]
        rows.append([c.label, str(len(vals))] + [fmt(x) for x in st])
        data.append(dict(zip(["channel", "n", "min", "p5", "mean", "median", "p95", "max"], [c.label, len(vals)] + st)))
    o.lines.append(table(rows, ["channel", "n", "min", "p5", "mean", "median", "p95", "max"]))
    o.lines += unit_notes(cols)
    o.data["stats"] = data
    o.done(ctx, log)
    return 0


def every(time: Sequence[float], idx: List[int], step: Optional[float]) -> List[int]:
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
    need_columns(log)
    cols = pick(log, args.channels)
    mask = select(log, args)
    if args.at is not None:
        mask = [m and abs(t - args.at) <= args.window for m, t in zip(mask, log.time)]
    idx = every(log.time, [i for i, m in enumerate(mask) if m], args.every)
    o = Out(args, log)
    o.lines.append(f"rows: {len(idx)}" + (f"; first {args.max_rows} shown (--max-rows)" if len(idx) > args.max_rows else ""))
    if not idx and len(log.segments) > 1:
        spans = [(log.time[s], log.time[(log.segments + [log.n])[k + 1] - 1]) for k, s in enumerate(log.segments)]
        o.lines.append("segments: " + ", ".join(f"{fmt(a, 2)}..{fmt(b, 2)} s" for a, b in spans) + " (no rows in the gaps)")
    rows, data = [], []
    for i in idx[:args.max_rows]:
        rows.append([fmt(log.time[i], 3)] + [value_text(c, c.values[i]) if finite(c.values[i]) else "." for c in cols])
        data.append({"t": log.time[i], **{c.label: c.values[i] for c in cols}})
    o.lines.append(table(rows, ["t s"] + [c.label for c in cols]))
    o.data["rows"] = data
    o.done(ctx, log)
    return 0


# ============================================================================ events


EVENT_LISTS = [  # kind, regex on the paramlist name of a logged channel
    ("cut", r"^(injCutSrc2?|sparkCutSrc|activeRevLimiter|revLimiterSource)$"),
    ("protection", r"^(engineProtection|checkEngine)$"),
    ("sync", r"^(ignError|emuIgnStatus)$"),
    ("state", r"^(emuState|lcState|alsStatus|overrunStatus|idleState|gearShiftState|ralState|tcStatus|ccStatus|"
              r"psStatus|transBrakeState|nitrousStageState|lambdaGuardStatus|knockActionStauts)$"),
    ("reset", r"^resetCause$"),
    ("errors", r"^(sensorStatus|tpsStatus|crc|canBusState|dbwHWState|FFStatus)$"),
]
EVENT_FLAGS = [  # kind, regex on the channel name (flags and plain values)
    ("cut", r"^(fuelCut|fcr[A-Z]\w*|ignSparkCutActive|ignGearCutSparkCutActive|sparkCutPercent|fcProbability|"
            r"lcSparkCut|flatShiftCutSpark|flatShiftCutFuel|alsSparkCut|idleIgnCutPercent)$"),
    ("state", r"^(lcActive|alsActive|ralActive|gcActive|idleControlActive|pitLimiterActive|flatShiftActive|"
              r"nitrousActive|overdwell|tcActive|tcIntervention)$"),
    ("reset", r"^(wasReset|m32Reset)$"),
]
CUT_FLAGS = r"^(fuelCut|fcr[A-Z]\w*|ignSparkCutActive|ignGearCutSparkCutActive)$"
CUT_SOURCES = ("injCutSrc", "injCutSrc2", "sparkCutSrc", "activeRevLimiter")


def event_kind(c: Column) -> Optional[str]:
    if c.pl is not None:
        for kind, rx in EVENT_LISTS:
            if re.search(rx, c.pl.name):
                return kind
    for kind, rx in EVENT_FLAGS:
        if re.search(rx, c.name):
            return kind
    return "other" if c.pl is not None else None


def is_bad_state(kind: str, c: Column, v: float) -> bool:
    if kind in ("protection", "errors") or (kind == "sync" and c.pl is not None and c.pl.name == "ignError"):
        if c.pl is not None and not c.pl.bitfield:
            t = (c.pl.text(int(v)) or "").lower()
            return v != 0 and not t.startswith(("ok", "no error", "bus ok", "none", "unassigned", "disabled", "can-bus"))
        return v != 0
    return False


def cmd_events(args) -> int:
    ctx, log = load(args, need_client=True)
    need_columns(log)
    kinds = {k.strip() for k in args.kind.split(",")} if args.kind else None
    unknown = (kinds or set()) - {"all", *(k for k, _ in EVENT_LISTS + EVENT_FLAGS)}
    if unknown:
        die(f"--kind: unknown {', '.join(sorted(unknown))}; use cut, protection, sync, state, reset, errors, all")
    o = Out(args, log)
    found, problem = [], False
    seg_start = {s: log.time[s - 1] for s in log.segments[1:]}   # first row of a segment -> time of the row before
    for c in log.columns:
        kind = event_kind(c)
        if kind is None or (kind == "other" and not (kinds and "all" in kinds)) or \
                (kinds and "all" not in kinds and kind not in kinds):
            continue
        prev, changes, total = None, [], 0
        # a reset counter (wasReset) steps up and then counts down by 1: fold the countdown into that event
        countdown = kind == "reset" and c.pl is None and not is_state(c.ch)
        for i, (t, v) in enumerate(zip(log.time, c.values)):
            if not finite(v):
                continue
            if countdown and total and v == prev - 1:         # prev is the value the latest event left
                if total == len(changes):                     # that event is listed, not past --per-channel
                    start_t, start_text, _, steps = changes[-1]
                    changes[-1] = (start_t, start_text, v, steps + 1)
                prev = v
                continue
            if prev is None and is_bad_state(kind, c, v):     # a fault that never changes is still a fault
                problem = True
                total += 1
                changes.append((t, f"already set at the first sample: {value_text(c, v)}", v, 0))
            if prev is not None and v != prev:
                if c.pl is not None and c.pl.bitfield:
                    a, b = int(prev), int(v)
                    on, off = c.pl.set_names(b & ~a), c.pl.set_names(a & ~b)
                    text = " ".join([f"+{x}" for x in on] + [f"-{x}" for x in off])
                else:
                    text = f"{value_text(c, prev)} -> {value_text(c, v)}"
                if i in seg_start:
                    text += (f" (first frame after the gap; the previous value is from {fmt(seg_start[i], 2)} s, "
                             f"so the change happened somewhere in between)")
                if is_bad_state(kind, c, v):
                    problem = True
                total += 1
                if len(changes) < args.per_channel:
                    changes.append((t, text, v, 0))
            prev = v
        if total:
            found.append((c, kind, changes, total))
    if (not kinds or kinds & {"reset", "all"}) and len(log.segments) > 1:
        problem = True
        o.lines.append(f"reset: frameStamp jumps {len(log.segments) - 1} time(s) (ECU restart, pause or dropped "
                       f"frames): " + ", ".join(f"no frames from {fmt(a, 2)} s to {fmt(b, 2)} s (gap {src.split(' (')[0]})"
                                                for a, b, src in log.gaps))
    o.lines.append(f"channels with changes: {len(found)} (kinds: cut, protection, sync, state, reset, errors; "
                   f"--kind all adds every other state channel)")
    data = []
    for c, kind, changes, total in found:
        un = c.ch.user_name if c.ch else ""
        o.lines.append(f"{kind}: {c.label}{' (' + un + ')' if un else ''}, {total} event(s)")
        lines = [(t, text + (f", then counts down by 1 to {fmt(end)} in {steps} steps" if steps else ""))
                 for t, text, end, steps in changes]
        o.lines += [f"  {fmt(t, 3):>10} s  {text}" for t, text in lines]
        if total > len(changes):
            o.lines.append(f"  ... {total - len(changes)} more")
        data.append({"channel": c.label, "kind": kind, "count": total, "changes": [{"t": t, "text": x} for t, x in lines]})
    eps = cut_episodes(log)
    if eps:
        o.lines.append(f"cut episodes ({len(eps)}): a cut flag or cut source not zero")
        for e in eps[:args.limit]:
            o.lines.append(f"  {fmt(e['start'], 3)} s for {fmt(e['duration'], 3)} s, RPM max {fmt(e['rpm_max'], 0)}: "
                           f"{'; '.join(e['sources']) or 'source not logged'}")
        if len(eps) > args.limit:
            o.lines.append(f"  ... {len(eps) - args.limit} more (--limit)")
    o.data.update({"events": data, "cut_episodes": eps, "segments": [log.time[s] for s in log.segments]})
    o.done(ctx, log)
    return 1 if problem else 0


def cut_episodes(log: Log) -> List[dict]:
    flags = [c for c in log.columns if re.search(CUT_FLAGS, c.name)]
    srcs = [c for c in (log.col(n) for n in CUT_SOURCES) if c is not None]
    if not flags and not srcs:
        return []
    mask = [False] * log.n
    for c in flags + srcs:
        for i, v in enumerate(log.held(c)):
            if finite(v) and v != 0:
                mask[i] = True
    rpm = log.held(log.col("RPM")) if log.col("RPM") else [NAN] * log.n
    out = []
    for a, b in runs(mask):
        texts = []
        for c in srcs:
            vals = sorted({int(v) for v in log.held(c)[a:b + 1] if finite(v) and v != 0})
            texts += [f"{c.name} = {value_text(c, v)}" for v in vals]
        texts += [c.name for c in flags if any(finite(v) and v != 0 for v in log.held(c)[a:b + 1])]
        rp = [v for v in rpm[a:b + 1] if finite(v)]
        out.append({"start": log.time[a], "duration": log.time[b] - log.time[a], "rpm_max": max(rp) if rp else NAN,
                    "sources": texts})
    return out


# ============================================================================ clipped


FUEL_CUT_FLAGS = r"^(fuelCut|fcr[A-Z]\w*)$"
LAMBDA_RX = re.compile(r"^(wboLambda|wboAFR|wbo2?Lambda\d?|wbo2AFR|lambda\d?)$", re.IGNORECASE)


def fuel_cut_mask(log: Log) -> Optional[List[bool]]:
    """Rows with a fuel cut active: fuelCut or an fcr* flag, injCutSrc / injCutSrc2 not zero, or an
    overrun state channel whose option text names a cut. None when no such channel is logged."""
    cols = [c for c in log.columns if re.search(FUEL_CUT_FLAGS, c.name)]
    cols += [c for c in (log.col(n) for n in ("injCutSrc", "injCutSrc2")) if c is not None]
    states = [c for c in log.columns if c.pl is not None and c.pl.name == "overrunStatus"]
    if not cols and not states:
        return None
    mask = [False] * log.n
    for c in cols:
        for i, v in enumerate(log.held(c)):
            if finite(v) and v != 0:
                mask[i] = True
    for c in states:
        cut = {o.value for o in c.pl.options if "cut" in o.name.lower()}
        for i, v in enumerate(log.held(c)):
            if finite(v) and int(v) in cut:
                mask[i] = True
    return mask


def storage_ends(ch: ed.LogChannel) -> List[Tuple[str, float]]:
    """Displayed values at the ends of the channel's storage."""
    bits = ch.bits
    if bits:
        lo, hi = 0, (1 << bits) - 1
    else:
        r = ed.STORAGE_RANGE.get(ch.base)
        if r is None:
            return []
        lo, hi = r
    out = [("storage maximum", ch.display(hi))]
    if ch.signed:
        out.append(("storage minimum", ch.display(lo)))
    return out


def map_sensor_range(ctx: Ctx) -> List[Tuple[str, float]]:
    if ctx.project is None or ctx.defs is None:
        return []
    t, s = ctx.project.tables.get("mapSensorCal"), ctx.defs.symbol("mapSensorCal")
    if t is None or s is None or not t.values:
        return []
    vals = [s.display(v) for v in t.values]
    return [("MAP sensor calibration maximum (mapSensorCal)", max(vals)),
            ("MAP sensor calibration minimum (mapSensorCal)", min(vals))]


def flat_runs(idx: Sequence[int], vals: Sequence[float], level: float, tol: float) -> Tuple[int, List[Tuple[int, int]]]:
    hits = [i for i, v in zip(idx, vals) if abs(v - level) <= tol]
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


# "flat" class of `clipped`: sensor channels chosen by the Log definition's group and type (type="value"):
#   Pressure, Temperature, EGT, Analog inputs, Analog inputs CAN: all channels of the group;
#   WBO: only lambda and AFR (unit λ or AFR; the controller's own Vs, Ri, heater and pump current are regulated);
#   Basic (Classic files every sensor there): only channels with a pressure or temperature unit.
# MAP is the load axis and Baro is expected to stay put: both left out.
FLAT_GROUPS = ("Pressure", "Temperature", "EGT", "Analog inputs", "Analog inputs CAN")
FLAT_UNITS_WBO = ("λ", "AFR")
FLAT_UNITS_BASIC = ("bar", "kpa", "°c", "c")
FLAT_SKIP = ("MAP", "Baro")


def flat_candidate(ch: ed.LogChannel) -> bool:
    if ch.type != "value" or ch.name in FLAT_SKIP or re.search(r"target", ch.name, re.I):
        return False
    groups = {g.strip() for g in ch.group.split(",") if g.strip() and not g.strip().startswith("!")}
    if groups & set(FLAT_GROUPS):
        return True
    if "WBO" in groups and ch.unit in FLAT_UNITS_WBO:
        return True
    return "Basic" in groups and ch.unit.lower() in FLAT_UNITS_BASIC


RAIL_V = 0.1   # a voltage channel this close to 0 V or 5 V sits at a rail: an unused input with pull-up [assumed]


def flat_not_run(log: Log, rows_run: Sequence[int]) -> str:
    """Why the flat-sensor check cannot run on this log ('' when it can)."""
    why = []
    if log.col("RPM") is None:
        why.append("no RPM channel")
    elif not rows_run:
        why.append("no running samples")
    if log.col("MAP") is None and log.col("TPS") is None:
        why.append("neither MAP nor TPS logged")
    return "; ".join(why)


def flat_sensors(log: Log, rows_run: Sequence[int], args, rails: Optional[List[str]] = None) -> List[dict]:
    """Sensor channels that hold one non-zero value for a large share of the running samples while RPM
    and load move over a wide range: a sensor stuck, saturated or a fixed value, not an end stop.
    Voltage channels flat at a 0 V / 5 V rail go to `rails` instead (unused inputs)."""
    rails = [] if rails is None else rails
    rpm = log.col("RPM")
    load = log.col("MAP") or log.col("TPS")
    if rpm is None or not rows_run:
        return []
    hr, hl = log.held(rpm), (log.held(load) if load is not None else None)
    out: List[dict] = []
    for c in log.columns:
        if c.ch is None or not flat_candidate(c.ch):
            continue
        h = log.held(c)
        idx = [i for i in rows_run if finite(h[i])]
        if len(idx) < 10:
            continue
        counts: Dict[float, int] = {}
        for i in idx:
            counts[h[i]] = counts.get(h[i], 0) + 1
        level, n = max(counts.items(), key=lambda kv: kv[1])
        share = n / len(idx)
        # raw 0 (nothing received or no sensor, e.g. canEGT 200 °C at offset 200) and 0 itself are not "flat"
        if level == 0 or abs(level - c.ch.display(0)) < 1e-9 or share < args.flat_share:
            continue
        if c.ch.unit == "V" and (level <= RAIL_V or level >= 5.0 - RAIL_V):
            rails.append(f"{c.name} {fmt(level)} V")
            continue
        at = [i for i in idx if h[i] == level]
        seconds = len(at) / max(len(idx), 1) * sum(log.time[b] - log.time[a] for a, b in runs_of(rows_run, log))
        rp = [hr[i] for i in at if finite(hr[i])]
        lp = [hl[i] for i in at if finite(hl[i])] if hl is not None else []
        if len(rp) < 10:
            continue
        r_lo, r_hi = pct(rp, 5), pct(rp, 95)
        l_lo, l_hi = (pct(lp, 5), pct(lp, 95)) if lp else (NAN, NAN)
        load_span = (l_hi - l_lo) if lp else NAN
        load_min = args.flat_load if load is not None and load.name == "MAP" else 40.0
        if r_hi - r_lo < args.flat_rpm or not (finite(load_span) and load_span >= load_min) or seconds < args.flat_time:
            continue
        out.append({"channel": c.name, "value": level, "unit": c.unit, "share": share, "seconds": seconds,
                    "rpm": (r_lo, r_hi), "load": (load.name if load else "", l_lo, l_hi, load.unit if load else ""),
                    "group": c.ch.group, "distinct": len(counts)})
    return out


def runs_of(rows: Sequence[int], log: Log) -> List[Tuple[int, int]]:
    """Consecutive stretches of row numbers, split at segment starts."""
    seg = set(log.segments[1:])
    out, start, prev = [], None, None
    for i in rows:
        if start is None:
            start = i
        elif i != prev + 1 or i in seg:
            out.append((start, prev))
            start = i
        prev = i
    if start is not None:
        out.append((start, prev))
    return out


def cmd_clipped(args) -> int:
    ctx, log = load(args, need_client=True)
    need_columns(log)
    run = running(log, args.min_rpm)
    rows_run = [i for i, r in enumerate(run) if r]
    o = Out(args, log)
    found = []
    chosen = pick(log, args.channels, ()) if args.channels else [c for c in log.columns if c.ch is not None]
    sensor = map_sensor_range(ctx)
    cut = fuel_cut_mask(log)
    for c in chosen:
        ch = c.ch
        if ch is None or is_state(ch) or ch.name == "frameStamp" or len(rows_run) < 10:
            continue
        held = log.held(c)
        idx = [i for i in rows_run if finite(held[i])]
        vals = [held[i] for i in idx]
        if len(vals) < 10:
            continue
        distinct = set(vals)
        if len(distinct) <= args.min_distinct:
            continue
        step = (-ch.divider if ch.divider < 0 else 1 / (ch.divider or 1))
        tol = max(step / 2, 1e-9)
        lo, hi = min(vals), max(vals)
        checks = [(w, lv) for w, lv in storage_ends(ch)]
        if ch.unit == "V":
            checks += [("sensor rail 0 V", 0.0), ("sensor rail 5 V", 5.0)]
        if ch.name == "MAP":
            checks += sensor
        checks += [("its own maximum", hi), ("its own minimum", lo)]
        seen: List[float] = []
        for what, level in checks:
            if any(abs(level - s) <= tol for s in seen):
                continue
            count, flat = flat_runs(idx, vals, level, tol)
            long = [(a, b) for a, b in flat if log.time[b] - log.time[a] >= args.min_time]
            if not long:
                continue
            seen.append(level)
            own = what.startswith("its own")
            in_cut = (cut is not None and bool(LAMBDA_RX.match(c.name))
                      and all(any(cut[i] for i in range(a, b + 1)) for a, b in long))
            found.append({"channel": c.name, "level": level, "what": what, "runs": len(long),
                          "seconds": sum(log.time[b] - log.time[a] for a, b in long), "share": count / len(idx),
                          "first": log.time[long[0][0]], "range_end": not own and not in_cut, "during_fuel_cut": in_cut})
    o.lines.append(f"criteria: engine running, runs of at least {fmt(args.min_time)} s at an end of the channel's "
                   f"storage, a 0 V / 5 V rail of a voltage channel or the project's MAP sensor calibration end, while "
                   f"the channel takes more than {args.min_distinct} values elsewhere [assumed thresholds]; --all adds "
                   f"runs at the channel's own minimum or maximum (closed throttle, standstill)")
    rails: List[str] = []
    names = {c.name for c in chosen}
    flats = [f for f in flat_sensors(log, rows_run, args, rails) if f["channel"] in names]
    rails = [r for r in rails if r.split()[0] in names]
    flat_names = {f["channel"] for f in flats}
    flat_names |= {r.split()[0] for r in rails}
    found = [f for f in found if f["channel"] not in flat_names]   # one line per channel: flat says it
    flagged = [f for f in found if f["range_end"]]
    in_cut = [f for f in found if f["during_fuel_cut"]]
    own = [f for f in found if not f["range_end"] and not f["during_fuel_cut"]]
    for f in flagged + in_cut + (own if args.all else []):
        o.lines.append(f"{f['channel']}: at {fmt(f['level'])} = {f['what']} for {fmt(f['seconds'], 2)} s in {f['runs']} "
                       f"run(s), first at {fmt(f['first'], 3)} s ({100 * f['share']:.1f} % of running samples)"
                       + ("; every run is during a fuel cut: free air, expected (not counted)" if f["during_fuel_cut"]
                          else ""))
    if not flagged:
        o.lines.append("no clipped channel found" + (" (runs during fuel cut listed above are not counted)" if in_cut else ""))
    o.lines.append(f"flat sensors: one non-zero value in at least {100 * args.flat_share:.0f} % of running samples and "
                   f"{fmt(args.flat_time)} s, while RPM spans {fmt(args.flat_rpm)} rpm and MAP {fmt(args.flat_load)} kPa "
                   f"(or TPS 40 %) at that value [assumed thresholds]; groups checked: {', '.join(FLAT_GROUPS)}, WBO "
                   f"(lambda, AFR), Basic (pressure and temperature units)")
    for f in flats:
        ln, llo, lhi, lu = f["load"]
        o.lines.append(f"flat: {f['channel']} reads {fmt(f['value'])} {f['unit']} in {100 * f['share']:.0f} % of running "
                       f"samples ({fmt(f['seconds'], 0)} s) at RPM {fmt(f['rpm'][0], 0)}..{fmt(f['rpm'][1], 0)} and "
                       f"{ln} {fmt(llo, 0)}..{fmt(lhi, 0)} {lu} (5th..95th percentile): it does not move with RPM "
                       f"or load (stuck or saturated sensor, fixed fail-safe value, or no sensor) [assumed]")
    flat_skip = flat_not_run(log, rows_run)
    if flat_skip:
        o.lines.append(f"flat check not run: {flat_skip}")
    elif not flats:
        o.lines.append("no flat sensor found")
    if rails:
        o.lines.append(f"not listed as flat: {', '.join(rails)} at a 0 V / 5 V rail in most running samples (unused "
                       f"input with pull-up?) [assumed]")
    if own and not args.all:
        names_own = list(dict.fromkeys(f['channel'] for f in own))
        o.lines.append(f"{len(own)} run(s) at a channel's own minimum or maximum in {len(names_own)} channels not listed "
                       f"(--all): {', '.join(names_own[:6])}{' ...' if len(names_own) > 6 else ''}")
    o.data.update({"clipped": flagged, "during_fuel_cut": in_cut, "at_own_limit": own, "flat": flats})
    o.done(ctx, log)
    return 1 if flagged or flats else 0


# ============================================================================ project tables


def axis_of(ctx: Ctx, bins: str) -> Tuple[List[float], str]:
    s, t = ctx.defs.symbol(bins) if ctx.defs else None, ctx.project.tables.get(bins) if ctx.project else None
    if s is None or t is None:
        return [], ""
    return [s.display(v) for v in t.values], s.logdep


def grid_of(ctx: Ctx, name: str):
    """(grid rows x cols displayed, xs, ys, x channel, y channel, Symbol, PTable) or None."""
    if ctx.defs is None or ctx.project is None:
        return None
    s, t = ctx.defs.symbol(name), ctx.project.tables.get(name)
    if s is None or t is None or not s.xbins:
        return None
    xs, xdep = axis_of(ctx, s.xbins)
    ys, ydep = axis_of(ctx, s.ybins) if s.ybins else ([0.0], "")
    if not xs or not ys or len(xs) != t.width or len(ys) != max(t.height, 1):
        return None
    grid = [[s.display(v) for v in row] for row in t.rows()]
    return grid, xs, ys, xdep, ydep, s, t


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


def interp(grid, xs, ys, x: float, y: float) -> float:
    cx, cy = cell_weights(xs, x), cell_weights(ys, y)
    if cx is None or cy is None:
        return NAN
    return sum(wr * wc * grid[r][c] for r, wr in cy for c, wc in cx)


def project_value(ctx: Ctx, name: str) -> Optional[float]:
    if ctx.project is None or ctx.defs is None:
        return None
    raw, s = ctx.project.raw(name), ctx.defs.symbol(name)
    return s.display(raw) if (raw is not None and s is not None) else None


# ============================================================================ ve


VE_METHOD = "method [assumed]: VE_new = VE_logged x (lambda / lambda target) x trim factor"
VE_SOURCE = {
    "V3": ("  The V3 help and guide publish no fuel equation (fuel.md section 1), so every step is assumed:\n"
           "  fuel ~ 1/target, air ~ VE, the trim multiplies the dose."),
    # help2: Fuelling_General.html prints PW = INJ_CONST * VE(map,rpm) * MAP * AirDensity * Corrections / LambdaTrgt
    # + AccEnrich + InjOpeningTime (v2-differences.md section 5)
    "V2": ("  The V2 help publishes a fuel equation with VE as a factor and the lambda target as a divisor\n"
           "  (v2-differences.md section 5); the correction here is still the ratio of measured to target lambda\n"
           "  [assumed], and the trim multiplies the dose [assumed]."),
    # help1: Fuelling_General.html prints the same equation without the / LambdaTrgt term
    # (classic-differences.md section 7)
    "Classic": ("  The Classic help publishes a fuel equation with VE as a factor and no lambda target term\n"
                "  (classic-differences.md section 7); the correction here is still the ratio of measured to target\n"
                "  lambda [assumed], and the trim multiplies the dose [assumed]."),
}
VE_TAIL = ("  Lambda is read later by the project's Lambda delay (lambdaDelay over airFlow) when both exist, else by\n"
           "  --delay. Test before trusting: change one VE cell by 5 % at a steady point with trims off; lambda\n"
           "  should move by about 5 %.")


def ve_text(line: str) -> List[str]:
    return [VE_METHOD] + VE_SOURCE.get(line, VE_SOURCE["V3"]).splitlines() + VE_TAIL.splitlines()


def cmd_ve(args) -> int:
    ctx, log = load(args, need_client=True, need_project=True)
    need_columns(log)
    if ctx.defs is None:
        die("needs --client with the Project definitions as well (the VE table and its axes)")
    o = Out(args, log)
    o.lines += ve_text(ctx.project.line if ctx.project.line in VE_SOURCE else (ctx.defs.line or "V3"))
    warn: List[str] = []
    ft = ctx.project.raw("fuelingType")
    fs = ctx.defs.symbol("fuelingType")
    ft_text = ctx.defs.option_text(fs, ft) if (fs is not None and ft is not None) else None
    if ft_text and not ft_text.lower().startswith("speed density") and not args.load_channel:
        die(f"fueling type is '{ft_text}': which log channel drives the VE X axis then is not documented; give "
            f"--load-channel (TPS or MAP)")
    name = "veTable2" if args.table == 2 else "veTable"
    g = grid_of(ctx, name)
    if g is None:
        die(f"{name}: not in the project or its axes are missing")
    grid, xs, ys, xdep, ydep, sym, ptab = g
    xdep = args.load_channel or xdep
    lam, tgt, ve = log.col("wboLambda"), log.col("lambdaTarget"), log.col("VE")
    xcol, ycol = resolve(log, xdep), resolve(log, ydep)
    missing = [n for n, c in (("wboLambda", lam), ("lambdaTarget", tgt), ("VE", ve), (xdep, xcol), (ydep, ycol))
               if c is None]
    if missing:
        die(f"the log lacks {', '.join(missing)}: needed for the VE estimate")
    H = log.held
    lamv, tgtv, vev, xv, yv = H(lam), H(tgt), H(ve), H(xcol), H(ycol)
    # trim factor
    stt = next((log.col(n) for n in STT_NAMES if log.col(n) is not None), None)
    trim = [1.0] * log.n
    trim_pct = [0.0] * log.n
    if stt is not None and stt.name == "egoCorrection":
        trim = [v / 100 if finite(v) else NAN for v in H(stt)]
        trim_pct = [v - 100 if finite(v) else NAN for v in H(stt)]
        o.lines.append("trim: egoCorrection (100 = no correction, factor = value / 100) [assumed from gauge 75..125]")
    elif stt is not None:
        main, alt = list(H(stt)), list(stt.alt) if stt.alt is not None else None
        use = main
        if alt is not None:
            med_main = statistics.median([abs(v) for v in main if finite(v)] or [NAN])
            med_alt = statistics.median([abs(v) for v in alt if finite(v)] or [NAN])
            use = alt if finite(med_alt) and (not finite(med_main) or med_alt < med_main) else main
            o.lines.append(f"trim: shorTermTrim, offset rule unsettled: median |trim| {fmt(med_main)} % reading "
                           f"raw/16+offset, {fmt(med_alt)} % reading (raw+offset)/16; the smaller is used")
        trim_pct = use
        trim = [1 + v / 100 if finite(v) else NAN for v in use]
    else:
        warn.append("no trim channel (shorTermTrim / egoCorrection) logged: trims taken as 0")
    # lambda delay
    delay = [args.delay] * log.n
    dly = grid_of(ctx, "lambdaDelay")
    af = log.col("airFlow")
    if dly is not None and af is not None and args.delay_from_project:
        dgrid, dxs, _, _, _, _, _ = dly
        delay = [interp(dgrid, dxs, [0.0], v, 0.0) / 1000 if finite(v) else args.delay for v in H(af)]
        o.lines.append(f"lambda delay: project lambdaDelay over airFlow, {fmt(min(dgrid[0]))}..{fmt(max(dgrid[0]))} ms")
    else:
        o.lines.append(f"lambda delay: {fmt(args.delay)} s (--delay)" +
                       ("" if dly is not None else "; the project has no lambdaDelay table"))
    later = [bisect.bisect_left(log.time, t + d) if finite(d) else i for i, (t, d) in enumerate(zip(log.time, delay))]
    keep = [True] * log.n
    excluded: Dict[str, Optional[int]] = {}

    def drop(why: str, mask: Optional[Sequence[bool]]) -> None:
        if mask is None:
            excluded.setdefault(why, None)
            return
        cnt = 0
        for i, bad in enumerate(mask):
            if bad and keep[i]:
                keep[i] = False
                cnt += 1
        excluded[why] = (excluded.get(why) or 0) + cnt

    def flag(*names: str) -> Optional[List[bool]]:
        cols = [log.col(n) for n in names if log.col(n) is not None]
        if not cols:
            return None
        hs = [H(c) for c in cols]
        return [any(finite(h[i]) and h[i] != 0 for h in hs) for i in range(log.n)]

    def bits(chan: str, *names: str) -> Optional[List[bool]]:
        c = log.col(chan)
        if c is None or c.pl is None or not c.pl.bitfield:
            return None
        mask = 0
        for o_ in c.pl.options:
            if o_.name in names and o_.value > 0:
                mask |= ed.option_mask(o_.value)
        return [finite(v) and int(v) & mask != 0 for v in H(c)] if mask else None

    def either(*masks) -> Optional[List[bool]]:
        ms = [m for m in masks if m is not None]
        return [any(m[i] for m in ms) for i in range(log.n)] if ms else None

    drop("engine not running (EMUState, else RPM below --min-rpm)", [not r for r in running(log, args.min_rpm)])
    clt = log.col("CLT")
    drop(f"cold: CLT below {fmt(args.min_clt)} C [assumed]",
         [not finite(v) or v < args.min_clt for v in H(clt)] if clt is not None else None)
    drop("warm-up or after-start enrichment active (fuelCorrWarmup / fuelCorrASE flags)",
         either(flag("fuelCorrWarmup", "fuelCorrASE"), bits("fuelCorrections", "WARMUP", "ASE")))
    tr = log.col("TPSRate")
    trans = either(flag("fuelCorrAcc", "fuelCorrDecc"), bits("fuelCorrections", "ACCE", "DECCE"),
                   [finite(v) and abs(v) > args.tps_rate for v in H(tr)] if tr is not None else None)
    if trans is not None:
        last, settle = -math.inf, []
        for i, bad in enumerate(trans):
            if bad:
                last = log.time[i]
            settle.append(bad or log.time[i] - last < args.recovery)
        trans = settle
    drop(f"transient: acc./dec. enrichment flag or |TPSRate| > {fmt(args.tps_rate)} %/s, plus {fmt(args.recovery)} s "
         f"[assumed]", trans)
    drop("fuel or spark cut (fuelCut, fcr* flags, cut sources, spark cut flags)",
         either(flag("fuelCut", "ignSparkCutActive", "ignGearCutSparkCutActive", "injCutSrc", "injCutSrc2",
                     "sparkCutSrc", *[c.name for c in log.columns if re.match(r"fcr[A-Z]", c.name)]),
                bits("fuelCorrections", "FC")))
    vti = log.col("veTableIdx")
    if vti is not None:
        want = args.table - 1
        drop(f"VE table {2 - want} in use (veTableIdx)", [finite(v) and int(v) != want for v in H(vti)])
    elif args.table == 2:
        warn.append("veTableIdx not logged: cannot tell which VE table was in use")
    # trim at its limit
    if stt is not None:
        if stt.name == "egoCorrection":
            rich, lean = project_value(ctx, "shortTermRichLimit"), project_value(ctx, "shortTermLeanLimit")
            if rich is None and lean is None:
                rich, lean = project_value(ctx, "egoRichLimit"), project_value(ctx, "egoLeanLimit")
            lim = [(rich, lean)] * log.n
        else:
            rg, lg = grid_of(ctx, "shortTermRichLimit"), grid_of(ctx, "shortTermLeanLimit")
            lim = [((interp(rg[0], rg[1], [0.0], a, 0.0) if rg else None),
                    (interp(lg[0], lg[1], [0.0], a, 0.0) if lg else None))
                   for a in H(af)] if af is not None else []
        if any(r is not None or le is not None for r, le in lim[:1]):
            drop("trim at its limit (Rich limit = max enrichment, Lean limit = max leaning [lambda.md])",
                 [finite(t) and ((r is not None and finite(r) and t >= r - 0.5) or
                                 (le is not None and finite(le) and t <= -le + 0.5))
                  for t, (r, le) in zip(trim_pct, lim)])
        else:
            drop("trim at its limit", None)
            why = "airFlow not logged" if stt.name != "egoCorrection" and af is None else "trim limits not in the project"
            warn.append(f"{why}: trim-at-limit samples kept")
    # clipped load and beyond the table
    levels = [lv for _, lv in map_sensor_range(ctx)] if xdep == "MAP" else []
    if levels:
        drop("load sensor at its calibration end (mapSensorCal)",
             [finite(v) and any(abs(v - lv) <= 0.5 for lv in levels) for v in xv])
    else:
        drop("load sensor at its calibration end", None)
    drop("load or RPM beyond the VE table axes",
         [not (finite(a) and finite(b) and xs[0] <= a <= xs[-1] and ys[0] <= b <= ys[-1]) for a, b in zip(xv, yv)])
    cutm = fuel_cut_mask(log)
    drop("delayed lambda sample falls in a fuel cut (free air)",
         [j < log.n and cutm[j] for j in later] if cutm is not None else None)
    liv = log.col("lambdaIsValid")
    drop("lambda not valid (lambdaIsValid = 0)", [not finite(v) or v == 0 for v in H(liv)] if liv is not None else None)
    drop(f"lambda outside {fmt(args.lambda_min)}..{fmt(args.lambda_max)}, target or VE missing, or the delayed sample "
         f"past the end",
         [j >= log.n or not (finite(lamv[j]) and args.lambda_min <= lamv[j] <= args.lambda_max and finite(tgtv[i])
                             and tgtv[i] > 0 and finite(vev[i]) and finite(trim[i]))
          for i, j in enumerate(later)])
    follows = follow_checks(ctx, log, running(log, args.min_rpm))
    off = [f for f in follows if not f["ok"]]
    diffs = [abs(vev[i] - interp(grid, xs, ys, xv[i], yv[i])) for i in range(log.n) if keep[i]]
    diffs = [d for d in diffs if finite(d)]
    if not any(f["kind"] == "VE" for f in follows) and diffs and statistics.median(diffs) > max(sym.step(), 1.0):
        warn.append(f"logged VE differs from the project's {name} at the logged axes (median {fmt(statistics.median(diffs))}"
                    f" %): the project is probably not the one this log was recorded with, or a VE blend or correction "
                    f"was active; run `match` before applying anything")
    rows_n, cols_n = len(ys), len(xs)
    wsum = [[0.0] * cols_n for _ in range(rows_n)]
    fsum = [[0.0] * cols_n for _ in range(rows_n)]
    used = 0
    for i in range(log.n):
        if not keep[i]:
            continue
        cx, cy = cell_weights(xs, xv[i]), cell_weights(ys, yv[i])
        if cx is None or cy is None:
            continue
        factor = lamv[later[i]] / tgtv[i] * trim[i]
        vnew = vev[i] * factor
        used += 1
        for r, wr in cy:
            for cc, wc in cx:
                w = wr * wc
                wsum[r][cc] += w
                fsum[r][cc] += w * vnew
    o.lines.append(f"table: {name} {rows_n} rows ({ydep}) x {cols_n} columns ({xdep}); lambda wboLambda, target "
                   f"lambdaTarget, VE logged VE, trim {stt.name if stt else 'none'}")
    o.lines.append(f"samples: {log.n} rows, {used} used; removed by each exclusion (in order; '-' = not checked, "
                   f"channel not logged):")
    o.lines += [f"  {'-' if n is None else n:>7}  {why}" for why, n in excluded.items()]
    o.lines += [f"warning: {w}" for w in warn]
    if log.partial:
        o.lines.append("warning: the log was decoded with a fitted layout (see info)")
    not_applicable = ""
    not_compared = [k for k in FOLLOW_KINDS if k not in {f["kind"] for f in follows}]
    not_verified = not follows
    if off:
        not_applicable = f"the log does not follow this project ({follow_summary(follows)})"
        o.lines.append(f"the log does not follow {ctx.project.label()} (same checks as `match`):")
        o.lines += [f"  NO {f['channel']} follows {f['table']}: {follow_detail(f)}" for f in off]
        o.lines += [f"  ok {f['channel']} follows {f['table']}: {follow_detail(f)}" for f in follows if f["ok"]]
        if args.force:
            o.lines.append(f"WARNING (--force): {not_applicable}; the cells below rest on a VE, ignition or lambda "
                           f"target table that is not this project's")
    elif not_verified:
        not_applicable = "nothing in this log could be compared with the project"
        if args.force:
            o.lines.append(f"WARNING (--force): {not_applicable} (VE, ignition, lambda target); the cells below may "
                           f"rest on tables that are not this project's")
    cells, out_rows, small, thin = [], [], 0, 0
    for r in range(rows_n):
        for cc in range(cols_n):
            w = wsum[r][cc]
            if w <= 0 or w < args.min_samples:
                thin += w > 0
                continue
            target = fsum[r][cc] / w
            cur = grid[r][cc]
            lim = cur * args.max_step / 100
            new = cur + max(-lim, min(lim, target - cur))
            change = (new / cur - 1) * 100 if cur else NAN
            if not finite(change) or abs(change) < args.min_change:
                small += 1
                continue
            fv, shown = sym.to_file(new)
            shown_t = float(sym.text_of(fv))
            cells.append({"row": r, "col": cc, "value": shown_t})
            out_rows.append([f"r{r} {fmt(ys[r])}", f"c{cc} {fmt(xs[cc])}", fmt(w, 1), fmt(cur), fmt(target),
                             fmt(shown_t), f"{change:+.1f}"])
    show = not not_applicable or args.force
    if show:
        o.lines.append(f"cells changed: {len(cells)} (at least {fmt(args.min_samples)} weighted samples, step cap "
                       f"{fmt(args.max_step)} %, changes under {fmt(args.min_change)} % left) [assumed defaults]")
        if out_rows:
            o.lines.append(table(out_rows, ["Y (row)", "X (col)", "samples", "current", "computed", "proposed",
                                            "change %"]))
    else:
        o.lines.append(f"cells: {len(cells)} computed, not listed and no --out file written: {not_applicable} "
                       f"(--force lists them and writes --out, headed by this warning)")
    changes = {"title": f"VE from {Path(log.path).name} (emublack_log.py ve, method assumed)",
               "changes": [{"name": name, "cells": cells,
                            "reason": "logged VE x lambda / target x trim: method assumed"}]}
    if not_applicable:
        changes = {"warning": f"--force: {not_applicable}", **changes}
    written = False
    if args.out and not show:
        o.lines.append(f"not written: {args.out} (--force to write it anyway)")
    elif args.out:
        out = Path(args.out)
        if out.exists():
            raise FileExistsError(17, "exists", str(out))
        if out.resolve() in (Path(log.path).resolve(), Path(args.project).resolve()):
            die("--out must differ from the inputs")
        with open(out, "x", encoding="utf-8") as fh:
            json.dump(changes, fh, indent=1)
        written = True
        o.lines.append(f"wrote {out}: emublack_project.py apply {args.project} {out} -o NEW{ed.LINE_SUFFIX.get(ctx.project.line, '.emub')} "
                       f"--client DIR")
    if not_compared:
        o.tail.append(f"not compared: {', '.join(not_compared)} (channel, table or axes missing, or under 50 running "
                      f"samples)")
    if not_applicable:
        verdict = f"verdict: {'NOT VERIFIED' if not_verified else 'NOT APPLICABLE'}: {not_applicable}"
        if args.force:
            verdict += (f"; under --force {len(cells)} cell(s) listed" +
                        (f" and written to {args.out}" if written else ""))
    elif cells:
        verdict = f"verdict: {len(cells)} cells to change"
    else:
        why = ([f"{small} cell(s) changed less than {fmt(args.min_change)} %"] if small else []) + \
              ([f"{thin} cell(s) with fewer than {fmt(args.min_samples)} samples"] if thin else [])
        verdict = "verdict: no usable VE change in this log" + (f" ({'; '.join(why)})" if why else
                                                                 " (no samples left after the exclusions)")
    o.tail.append(verdict)
    o.data.update({"table": name, "used": used, "excluded": excluded, "warnings": warn, "changes": changes,
                   "verdict": verdict, "not_compared": not_compared})
    o.done(ctx, log)
    return 1 if not_applicable else 0


# ============================================================================ match


FOLLOW_KINDS = ("VE", "ignition", "lambda target")
# kind, logged channels (first found), project table, channel of the table in use (rows where it is not 0 skipped)
FOLLOW = (("VE", ("VE",), "veTable", "veTableIdx"),
          ("ignition", ("ignFromTable",), "ignTable", None),
          ("lambda target", ("lambdaTargetFromTable", "lambdaTarget"), "lambdaTable", None))


def follow_checks(ctx: Ctx, log: Log, run: Sequence[bool], min_samples: int = 50) -> List[dict]:
    """Does the log follow the project's VE, ignition and lambda target tables? Per table: the logged
    value against the project table interpolated at the logged axes, on running samples. ok when 80 %
    lie within max(table step, 3 % of the table's span) [assumed thresholds]. A V2 log without
    lambdaTargetFromTable is compared through lambdaTarget, which may hold corrections: said in the detail."""
    out = []
    if not run:
        return out
    for kind, chans, name, idx_chan in FOLLOW:
        c = next((log.col(x) for x in chans if log.col(x) is not None), None)
        g = grid_of(ctx, name)
        if c is None or g is None:
            continue
        grid, xs, ys, xdep, ydep, sym, _ = g
        xc, yc = resolve(log, xdep), resolve(log, ydep)
        if xc is None or yc is None:
            continue
        idxc = log.col(idx_chan) if idx_chan else None
        hx, hy, hv = log.held(xc), log.held(yc), log.held(c)
        hi = log.held(idxc) if idxc is not None else None
        diffs = []
        for i in range(log.n):
            if not run[i] or not finite(hv[i]) or (hi is not None and hi[i] != 0):
                continue
            e = interp(grid, xs, ys, hx[i], hy[i])
            if finite(e):
                diffs.append(abs(hv[i] - e))
        if len(diffs) < min_samples:
            continue
        span = max(max(map(max, grid)) - min(map(min, grid)), sym.step())
        tol = max(sym.step(), 0.03 * span)
        share = sum(d <= tol for d in diffs) / len(diffs)
        out.append({"kind": kind, "channel": c.name, "table": name, "ok": share >= 0.8, "share": share,
                    "samples": len(diffs), "tolerance": tol, "unit": sym.unit,
                    "median": statistics.median(diffs),
                    "note": ("lambdaTarget is the final target and may include corrections"
                             if c.name == "lambdaTarget" else "")})
    return out


def follow_detail(f: dict) -> str:
    u = f" {f['unit']}" if f["unit"] else ""
    return (f"within {fmt(f['tolerance'])}{u} of the project table at the logged axes in {100 * f['share']:.0f} % of "
            f"{f['samples']} running samples (median difference {fmt(f['median'])}{u})"
            + (f"; {f['note']}" if f["note"] else ""))


def follow_summary(follows: Sequence[dict]) -> str:
    """'VE matches in 0 % of samples, ignition in 1 %, lambda target in 92 %'."""
    parts = [f"{f['kind']} {'matches ' if k == 0 else ''}in {100 * f['share']:.0f} %{' of samples' if k == 0 else ''}"
             for k, f in enumerate(follows)]
    return ", ".join(parts)


def cmd_match(args) -> int:
    ctx, log = load(args, need_client=True, need_project=True)
    o = Out(args, log)
    checks: List[Tuple[str, Optional[bool], str]] = []   # (what, ok or None = not comparable, detail)
    p = ctx.project
    line_log = log.fmt if log.fmt in ("V2", "V3", "Classic") else (ed.key_line(log.logdef.key) if log.logdef and log.logdef.key else "")
    if line_log and p.line:
        checks.append(("line", line_log == p.line, f"log {line_log}, project {p.line} ({p.line_from})"))
    if log.fmt in ("V2", "V3", "Classic"):
        pld, how, _ = project_log_def(ctx)
        if pld is not None and log.logdef is not None:
            same = pld.path == log.logdef.path
            c = log.container or read_container(log.path, log.fmt)
            if c.frames_ok:
                s, ns = sample_frames(c)
                fit = check_fit(c, pld, s, ns)
                ok = fit.fits and fit.plausible
                checks.append(("version", ok, (f"definition of the project's version ({p.version}, {pld.path.name}) "
                               f"fits the frame size; the file holds no firmware version, so this does not prove the "
                               f"log came from this firmware" if ok else
                               f"definition of the project's version ({p.version}, {pld.path.name}) does not fit this "
                               f"file") + f" ({fit.size_note})"
                               + ("" if same else f"; decoded with {log.logdef.path.name} ({log.def_how})")))
    run = running(log, args.min_rpm) if log.columns else []
    for name in ("veTable", "ignTable", "lambdaTable"):
        g = grid_of(ctx, name)
        if g is None:
            continue
        grid, xs, ys, xdep, ydep, sym, _ = g
        for axis_name, dep, ax in (("X", xdep, xs), ("Y", ydep, ys)):
            c = resolve(log, dep) if dep else None
            if c is None or len(ax) < 2:
                continue
            vals = [v for v, r in zip(log.held(c), run) if r and finite(v)]
            if not vals:
                continue
            out = sum(not (ax[0] <= v <= ax[-1]) for v in vals) / len(vals)
            o.lines.append(f"axis {name} {axis_name} ({dep}) {fmt(ax[0])}..{fmt(ax[-1])}: log {fmt(min(vals))}.."
                           f"{fmt(max(vals))}, {100 * out:.1f} % of running samples outside")
    follows = follow_checks(ctx, log, run)
    for f in follows:
        checks.append((f"{f['channel']} follows {f['table']}", f["ok"], follow_detail(f)))
    decisive_fail = [f for f in follows if not f["ok"]]
    rpm, lim = log.col("RPM"), project_value(ctx, "rpmLimit")
    if rpm is not None and lim:
        top = max([v for v in rpm.values if finite(v)] or [NAN])
        checks.append(("RPM limit", finite(top) and top <= lim + 300, f"log max {fmt(top)} rpm, project rpmLimit "
                       f"{fmt(lim)} rpm (300 rpm overshoot allowed [assumed])"))
    mp, sr = log.col("MAP"), map_sensor_range(ctx)
    if mp is not None and sr:
        top = max([v for v in mp.values if finite(v)] or [NAN])
        cal = sr[0][1]
        checks.append(("MAP sensor range", finite(top) and top <= cal + 1, f"log max {fmt(top)} kPa, project "
                       f"mapSensorCal max {fmt(cal)} kPa"))
    for what, ok, detail in checks:
        o.lines.append(f"{'ok  ' if ok else 'NO  '} {what}: {detail}")
    missing = [k for k in FOLLOW_KINDS if k not in {f["kind"] for f in follows}]
    if missing:
        o.lines.append(f"not compared: {', '.join(missing)} (channel, table or axes missing, or under 50 running "
                       f"samples)")
    judged = [ok for _, ok, _ in checks if ok is not None]
    agree = sum(judged)
    if decisive_fail:
        verdict = "does NOT fit"
        why = follow_summary(follows)
    elif not judged:
        verdict, why = "cannot tell", "nothing to compare"
    elif agree == len(judged):
        verdict, why = "fits", f"{agree} of {len(judged)} checks agree"
    elif follows:
        verdict, why = "partly fits", f"{agree} of {len(judged)} checks agree; the table checks pass"
    else:
        verdict, why = "cannot tell", (f"{agree} of {len(judged)} checks agree, but no VE, ignition or lambda target "
                                       f"table could be compared")
    o.tail.append(f"verdict: {verdict} ({why}) [assumed thresholds: a table check needs 80 % of samples within "
                  f"tolerance and any failing one decides]")
    o.data.update({"verdict": verdict, "checks": [{"what": w, "ok": k, "detail": d} for w, k, d in checks],
                   "follow": follows})
    o.done(ctx, log)
    return 1 if decisive_fail else 0


# ============================================================================ decode


def cmd_decode(args) -> int:
    raw = args.value.strip()
    try:
        num = float(int(raw, 16)) if raw.lower().lstrip("+-").startswith("0x") else float(raw)
        if not math.isfinite(num):
            raise ValueError(raw)
        v = int(num)
    except (ValueError, OverflowError):
        die(f"value {args.value!r} is not a number (decimal or 0x hex): decode takes a channel or list name and a number")
    ctx = make_ctx(args)
    ld, how, notes = explicit_log_def(args, ctx, "")
    if ld is None:
        if not ctx.clients:
            die("needs --client DIR (or EMUBLACK_CLIENT), or --definition FILE: the lists are in the Log definitions")
        keys = ed.line_keys(ctx.clients, "Log")
        if not keys:
            die("no XML/Log definitions in the client folders")
        ld = ed.load_log_definition(log_index(ctx.clients)[keys[-1]])
        how = "the newest Log definition in the clients; give --version or --project for another firmware"
    pl = ld.paramlists.get(args.name)
    where = f"list {args.name}"
    if pl is None:
        ch = ld.channel(args.name) or next((c for c in ld.channels if c.user_name and norm(c.user_name) == norm(args.name)), None)
        if ch is not None and ld.paramlist_of(ch) is not None:
            pl, where = ld.paramlist_of(ch), f"channel {ch.name} ({ch.user_name or '-'}), list {ch.paramlist_name}"
        elif ch is not None:
            text = fmt(ch.display(v), decimals_of(ch))
            lines = [f"definition used: {def_label(ld)} ({how})", f"channel {ch.name}: raw {v} = {text} {ch.unit}"]
            data = {"definition": str(ld.path), "how": how, "channel": ch.name, "raw": v, "value": ch.display(v),
                    "unit": ch.unit}
            if not ch.offset_settled:
                lines.append(f"  other reading (raw + offset) / divider = {fmt(ch.display_alt(v), decimals_of(ch))} "
                             f"{ch.unit} (offset rule unsettled for this channel)")
                data["other_reading"] = ch.display_alt(v)
            if args.json:
                data["notes"] = notes
                print(json.dumps(ed.clean(data, 6), indent=1, ensure_ascii=False))
            else:
                print("\n".join(lines))
            return 0
    if pl is None:
        die(f"'{args.name}' is neither a list nor a channel of {ld.path.name}")
    if num != v:
        die(f"value {args.value!r}: {pl.name} is a {'bit field' if pl.bitfield else 'list'}; give an integer "
            f"(a number, decimal or 0x hex)")
    if pl.bitfield and v < 0:
        die(f"value {v}: {pl.name} is a bit field; give a value of 0 or more")
    lines = [f"note: {n}" for n in notes] + [f"definition used: {def_label(ld)} ({how})", f"{where}, "
                                                                                   f"{'bit field: ' + pl.bit_rule if pl.bitfield else 'list'}"]
    data = {"definition": str(ld.path), "how": how, "list": pl.name, "value": v}
    if pl.bitfield:
        lines.append(f"{v} = 0x{v:X}" + (": none set" if not v else ", set: " + " + ".join(pl.set_names(v))))
        data["set"] = pl.set_names(v) if v else []
        if pl.help_bits:
            lines.append("  masks per V3 help, not in the definition: "
                         + ", ".join(f"{m} {t}" for m, t in sorted(pl.help_bits.items())))
    else:
        t = pl.text(v)
        lines.append(f"{v} = {t if t is not None else 'not in the list'}")
        data["text"] = t
    if args.json:
        print(json.dumps(ed.clean(data, 6), indent=1, ensure_ascii=False))
    else:
        print("\n".join(lines))
    return 0


# ============================================================================ export


def cmd_export(args) -> int:
    ctx, log = load(args, need_client=True)
    need_columns(log)
    out = Path(args.output)
    if out.resolve() == Path(log.path).resolve():
        die("--output must differ from the input")
    if out.exists():
        raise FileExistsError(17, "exists", str(out))
    cols = pick(log, args.channels, ()) if args.channels else list(log.columns)
    mask = select(log, args)
    idx = every(log.time, [i for i, m in enumerate(mask) if m], args.every)
    # per column, worked out once: the values, how a cell is written, and the text of each value seen
    plan = [(c.values, c.pl if args.text else None, max(decimals_of(c.ch), 0) + 1 if c.ch else 6, {})
            for c in cols]
    with open(out, "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Time [s]"] + [f"{c.name} [{c.unit}]" if c.unit else c.name for c in cols])
        for i in idx:
            row = [fmt(log.time[i], 4)]
            for vals, pl, digits, seen in plan:
                v = vals[i]
                text = seen.get(v)
                if text is None:
                    if not finite(v):
                        text = ""
                    elif pl is not None:
                        text = option_text(pl, int(v))
                    else:
                        text = fmt(v, digits)
                    if v == v:
                        seen[v] = text
                row.append(text)
            w.writerow(row)
    print(f"wrote {out}: {len(idx)} rows, {len(cols)} channels (comma separated, decimal point"
          f"{', option texts' if args.text else ', option numbers'})" + (" PARTIAL decode, see info" if log.partial else ""))
    return 0


# ============================================================================ main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emublack_log.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    common.add_argument("--json", action="store_true", help="machine-readable output")
    defargs = argparse.ArgumentParser(add_help=False)
    defargs.add_argument("--project", metavar="FILE", help="project the log was recorded with (.emub3/.emub/.emu); "
                         "its version selects the Log definition")
    defargs.add_argument("--version", help="firmware version of the log, e.g. 2.175 (selects XML/Log/version2_175.xml)")
    defargs.add_argument("--definition", metavar="FILE", help="a Log definition file to use (XML/Log/versionN_NNN.xml "
                         "or a Data Master log.xml)")
    logargs = argparse.ArgumentParser(add_help=False)
    logargs.add_argument("file", help=".emublog (V2), .emublog3 (V3, untested), .emulog (Classic, untested) or .csv "
                         "(untested)")
    logargs.add_argument("--rate", type=float, help="Hz per frame (binary) or row (CSV without time column); "
                         "default 25")
    logargs.add_argument("--values", choices=("shown", "raw"), default="shown", help="CSV cells hold displayed values "
                         "(default) or raw integers")
    logargs.add_argument("--hold", type=float, default=1.0, help="CSV: hold a value over empty cells for at most s")
    logargs.add_argument("--min-rpm", type=float, default=400, help="RPM counted as running when EMUState is not "
                         "logged (default 400) [assumed]")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, helptext, example, func):
        p = sub.add_parser(name, parents=[common, defargs, logargs], help=helptext,
                           description=f"{helptext}. .emublog: {TESTED}. .emublog3, .emulog, CSV: UNTESTED.",
                           epilog=f"example: {example}")
        p.set_defaults(func=func)
        return p

    p = add("info", "container, definition choice, layout decision, evidence and assumptions",
            "emublack_log.py info Dyno.emublog --client DIR", cmd_info)
    p.add_argument("--limit", type=int, default=40, help="unmatched CSV columns listed")
    p = add("channels", "channels with unit, storage, enum, min/mean/max", "emublack_log.py channels Dyno.emublog "
            "lambda --client DIR", cmd_channels)
    p.add_argument("pattern", nargs="?", help="glob ('*ut*') or substring of the name, userName or CSV header; "
                   "'a|b' for alternatives; case ignored")
    for name, helptext, example, func in (
            ("stats", "min, percentiles, mean where a condition holds",
             "emublack_log.py stats Dyno.emublog -c RPM,MAP --where 'RPM > 3000' --client DIR", cmd_stats),
            ("show", "rows around a time or where a condition holds",
             "emublack_log.py show Dyno.emublog --at 120 -c RPM,MAP --client DIR", cmd_show)):
        p = add(name, helptext, example, func)
        p.add_argument("--channels", "-c", help="comma-separated names, userNames or aliases")
        p.add_argument("--where", help="filter expression (see --help of the script)")
        p.add_argument("--from", dest="t_from", type=float, help="start time s")
        p.add_argument("--to", dest="t_to", type=float, help="end time s")
        if name == "show":
            p.add_argument("--at", type=float, help="time s to show rows around")
            p.add_argument("--window", type=float, default=1.0, help="s either side of --at (default 1)")
            p.add_argument("--every", type=float, help="one row per this many s")
            p.add_argument("--max-rows", type=int, default=60)
    p = add("events", "cuts, protection, limiter, launch, ALS, idle, overrun, trigger errors, resets",
            "emublack_log.py events Drag.emublog --client DIR", cmd_events)
    p.add_argument("--kind", help="comma-separated: cut, protection, sync, state, reset, errors, all")
    p.add_argument("--per-channel", type=int, default=12, help="changes listed per channel (default 12)")
    p.add_argument("--limit", type=int, default=40, help="cut episodes listed (default 40)")
    p = add("clipped", "channels flat at a storage end, a sensor rail or the MAP calibration end",
            "emublack_log.py clipped Dyno.emublog --project car.emub --client DIR", cmd_clipped)
    p.add_argument("--min-time", type=float, default=0.5, help="s at one value to count (default 0.5) [assumed]")
    p.add_argument("--min-distinct", type=int, default=10, help="other values the channel must take (default 10)")
    p.add_argument("--channels", "-c", help="check these channels only")
    p.add_argument("--all", action="store_true", help="also list runs at a channel's own minimum or maximum")
    p.add_argument("--flat-share", type=float, default=0.9, help="flat sensor: share of running samples at one "
                   "value (default 0.9) [assumed]")
    p.add_argument("--flat-time", type=float, default=30, help="flat sensor: s at that value (default 30) [assumed]")
    p.add_argument("--flat-rpm", type=float, default=2000, help="flat sensor: RPM span at that value (default 2000)")
    p.add_argument("--flat-load", type=float, default=50, help="flat sensor: MAP span kPa at that value (default 50)")
    p = add("ve", "VE correction per cell from lambda against target (method assumed)",
            "emublack_log.py ve Dyno.emublog --project car.emub --client DIR --out ve.json", cmd_ve)
    p.add_argument("--table", type=int, choices=(1, 2), default=1, help="1 veTable (default), 2 veTable2")
    p.add_argument("--load-channel", help="log channel of the VE X axis (needed for Alpha-N fueling types)")
    p.add_argument("--min-samples", type=float, default=20, help="weighted samples per cell (default 20) [assumed]")
    p.add_argument("--max-step", type=float, default=10, help="cap per cell, %% (default 10) [assumed]")
    p.add_argument("--min-change", type=float, default=0.5, help="leave smaller changes, %% (default 0.5)")
    p.add_argument("--min-clt", type=float, default=70, help="coolant C (default 70) [assumed]")
    p.add_argument("--tps-rate", type=float, default=20, help="|TPSRate| %%/s counted as transient (default 20) "
                   "[assumed]")
    p.add_argument("--recovery", type=float, default=0.5, help="s after a transient (default 0.5) [assumed]")
    p.add_argument("--delay", type=float, default=0.1, help="s from fuel to lambda when the project has no Lambda "
                   "delay table or airFlow is not logged (default 0.1) [assumed]")
    p.add_argument("--no-project-delay", dest="delay_from_project", action="store_false",
                   help="use --delay even when the project has a lambdaDelay table")
    p.add_argument("--lambda-min", type=float, default=0.6)
    p.add_argument("--lambda-max", type=float, default=1.5)
    p.add_argument("--out", help="write a changes JSON for emublack_project.py apply (never overwrites); not written "
                   "when the log does not follow the project, unless --force")
    p.add_argument("--force", action="store_true", help="list the cells and write --out even when the log does not "
                   "follow the project (VE, ignition or lambda target table check fails); both carry the warning")
    add("match", "does this log fit this project", "emublack_log.py match Dyno.emublog --project car.emub "
        "--client DIR", cmd_match)
    p = sub.add_parser("decode", parents=[common, defargs], help="text of a state or bit-field value",
                       description="Text of a value of a Log definition list or channel (bit fields as the set of "
                                   "names; a plain channel as its scaled value).",
                       epilog="example: emublack_log.py decode injCutSrc 8200 --version 3.061 --client DIR")
    p.add_argument("name", help="list name (injCutSrc), channel name (EMUState) or userName")
    p.add_argument("value", help="a number (decimal or 0x hex); an integer for a list or bit field")
    p.set_defaults(func=cmd_decode)
    p = add("export", "decoded channels to CSV", "emublack_log.py export Dyno.emublog -o dyno.csv -c RPM,MAP "
            "--client DIR", cmd_export)
    p.add_argument("-o", "--output", required=True, help="CSV to write (must not exist)")
    p.add_argument("--channels", "-c", help="comma-separated channels (default all)")
    p.add_argument("--where", help="filter expression")
    p.add_argument("--from", dest="t_from", type=float)
    p.add_argument("--to", dest="t_to", type=float)
    p.add_argument("--every", type=float, help="one row per this many s")
    p.add_argument("--text", action="store_true", help="write option texts instead of numbers for state channels")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
