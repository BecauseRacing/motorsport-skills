#!/usr/bin/env python3
"""Definitions and flash images of Siemens MS41.0, MS41.1 and MS41.2: loading, decoding, encoding, checksums.

A library for ms41_bin.py and ms41_log.py. Python 3.9+, standard library only, no network, no ECU access.

  open_image(path) -> Image             24 KB partial, 256 KB full file, or 256 KB memory read (.mem, CPU order)
  Image.mem                             the bytes by CPU address, the same for all three kinds: pass this as "data" below
  Image.to_file(mem) -> bytes           back in the order of the input file
  load_defs(path, image) -> Defs        TunerPro XDF or RomRaider XML; a RomRaider file holds several families
  load_defs(path, family="ID12")        the same without an image; addresses are then not proven on bytes
  Defs.fit() -> (ok, reason)            does the definition belong to the image (None = cannot tell)
  Defs.find(name) / Defs.match(glob)    items by title, Siemens name or name@0xADDRESS; "TABLE.x" is its x axis
  Defs.raws(item, mem) / Defs.values(item, mem)     stored integers / physical values, row by row
  Defs.encode(item, value)              physical value -> the nearest stored integer
  Defs.axis(item, "x", mem) -> AxisView unit and values of an axis (own bytes or typed labels)
  Defs.axis_users(item) / Defs.overlaps(item)       who else a change reaches
  checksums(image) -> list[Checksum]    stored and calculated: calibration segments, boot, program
  fix_checksums(mem, image) -> list     corrects them in a bytearray, where the rule is shown to hold

Addresses: Item.address is the CPU address. The calibration is CPU 0x10000-0x15FFF; its offset (+0x0B14) is what the
docs and a 24 KB file use. A full file holds each pair of 16 KB blocks swapped: file position = CPU address XOR 0x4000,
so the calibration starts at file 0x14000. A memory read is in CPU order.

How a value is stored (checked on six images of ID41, ID59, ID42, ID60 and ID12, one or two of each):
  * little-endian. Rows are the y axis, columns the x axis, x runs fastest.
  * before each axis stands its number of points: a byte for one-byte axes, a word for two-byte ones.
  * before each table stand pointers to the number of points of its axes: the one of x, then the one of y (one word
    for a list). This holds for all 239 to 305 tables with axes per family. With a definition of another family at most
    1 table in 308 has matching pointers. So the bytes prove table addresses and axes, one by one, and Defs.fit()
    counts them. Items without an axis (single values, the MAF curve) carry no such proof.
Where a definition entry disagrees with the pointers, it is read at the place the bytes name and Item.note or Axis.note
says so. Where they name none, Item.fault says so and encode() refuses the item.

Siemens names come from the XDF for 1429861 (ID41). ALIASES carries the main ones over to the RomRaider titles.

Checksums, CRC-16 with polynomial 0xA001, reflected, stored little-endian:
  * calibration: a chain of segments. The word at the start of a segment is the offset of its sum, the next segment
    starts behind it, 0xFFFF ends the chain. Start value: the two ASCII digits at +0x0E, high byte first.
  * boot: CPU 0x0000-0x1C13, start 0x4711, stored at 0x1C80. Program: three areas, their ends listed at 0x234E, stored at
    0x2050 [repo: CAATZ/BimmerStein-ECU-Tool/checksum.py].
"""

from __future__ import annotations

import bisect
import copy
import difflib
import fnmatch
import math
import re
import stat
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, NoReturn, Optional, Sequence, Tuple

sys.dont_write_bytecode = True

MAX_DEF_BYTES = 64 * 2 ** 20
MAX_IMAGE_BYTES = 0x200000
MAX_CELLS = 0x1000

FULL, PARTIAL = 0x40000, 0x6000     # bytes of a full file and of the calibration alone
CAL, CAL_END = 0x10000, 0x16000     # CPU addresses of the calibration
SWAP = 0x4000                       # file position = CPU address XOR this
STROKE = 1e6 / 180                  # mg/stroke per kg/h and rpm: three strokes per revolution
LOAD_TOP = 1389                     # mg/stroke at the highest stored number, for one-byte and two-byte loads

# first four digits of the calibration text -> (name, variant, part number of the DME)
FAMILIES = {"0641": ("ID41", "MS41.0", "1429861"), "0643": ("ID43", "MS41.0", "7505858"), "0659": ("ID59", "MS41.0", "1429373"),
            "0942": ("ID42", "MS41.1", "1430144"), "0960": ("ID60", "MS41.1", "1437806"), "0985": ("ID85", "MS41.1", "1437804"),
            "0912": ("ID12", "MS41.2", "1406464")}
UNTESTED = ("ID43", "ID85")         # no image was at hand

class ToolError(Exception):
    """Bad input; the message is for the user."""


class DefsError(ToolError):
    """A definition file that cannot be used."""


class EquationError(ValueError):
    """An equation outside the supported grammar, or without a value for this input."""


def die(msg: str) -> NoReturn:
    raise ToolError(msg)


def read_file(path, limit: int, what: str) -> bytes:
    """The bytes of a regular file. Symlinks, folders, devices, empty and oversized files are refused."""
    p = Path(path)
    try:
        info = p.lstat()
    except (OSError, ValueError) as e:
        die(f"{path}: cannot read {what} ({getattr(e, 'strerror', None) or e})")
    if stat.S_ISLNK(info.st_mode):
        die(f"{path}: is a symbolic link; give the real {what} path")
    if not stat.S_ISREG(info.st_mode):
        die(f"{path}: not a regular file, expected {what}")
    if info.st_size > limit:
        die(f"{path}: {info.st_size} bytes, too large for {what}")
    if not info.st_size:
        die(f"{path}: empty file, expected {what}")
    try:
        return p.read_bytes()
    except OSError as e:
        die(f"{path}: cannot read {what} ({e.strerror or e})")


def integer(text, default: Optional[int] = None) -> Optional[int]:
    """'0x4B6E', '458752', '010' (decimal) -> int; anything else gives the default."""
    t = (text or "").strip()
    m = re.fullmatch(r"([+-]?)(?:0[xX]([0-9a-fA-F]{1,16})|([0-9]{1,18}))", t)
    if not m:
        return default
    v = int(m.group(2), 16) if m.group(2) else int(m.group(3))
    return -v if m.group(1) == "-" else v


def real(text) -> Optional[float]:
    try:
        v = float((text or "").strip())
    except ValueError:
        return None
    return v if math.isfinite(v) else None

# --------------------------------------------------------------------------- equations

TOKEN = re.compile(r"\s*(?:((?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)|([A-Za-z_]\w*)|([-+*/^()]))")
Expr = Callable[[Dict[str, float]], float]


class Equation:
    """An XDF equation over + - * / ^ ( ), numbers and named variables. No functions, no eval."""

    def __init__(self, text: str):
        self.text = " ".join((text or "X").split()) or "X"
        if len(self.text) > 400:
            raise EquationError("equation longer than 400 characters")
        self.names: set = set()
        self._tokens = self._scan(self.text)
        self._pos = 0
        self._depth = 0
        self._run = self._sum()
        if self._pos != len(self._tokens):
            raise EquationError(f"unexpected {self._tokens[self._pos][1]!r} in {self.text!r}")

    @staticmethod
    def _scan(text: str) -> List[Tuple[str, str]]:
        out, i = [], 0
        while i < len(text):
            m = TOKEN.match(text, i)
            if not m:
                raise EquationError(f"unexpected {text[i:i + 8]!r} in {text!r}")
            out.append((("num", "name", "op")[m.lastindex - 1], m.group(m.lastindex)))
            i = m.end()
        return out

    def _peek(self) -> str:
        return self._tokens[self._pos][1] if self._pos < len(self._tokens) else ""

    def _chain(self, ops: str, part: Callable[[], Expr]) -> Expr:
        left = part()
        while self._peek() and self._peek() in ops:
            op = self._peek()
            self._pos += 1
            left = self._binary(op, left, part())
        return left

    @staticmethod
    def _binary(op: str, a: Expr, b: Expr) -> Expr:
        if op == "+":
            return lambda v: a(v) + b(v)
        if op == "-":
            return lambda v: a(v) - b(v)
        if op == "*":
            return lambda v: a(v) * b(v)
        if op == "/":
            return lambda v: a(v) / b(v)
        return lambda v: math.pow(a(v), b(v))

    def _sum(self) -> Expr:
        return self._chain("+-", lambda: self._chain("*/", self._signed))

    def _signed(self) -> Expr:
        self._depth += 1
        if self._depth > 60:
            raise EquationError("equation nested too deeply")
        try:
            if self._peek() in ("-", "+"):
                op = self._peek()
                self._pos += 1
                inner = self._signed()
                return (lambda v: -inner(v)) if op == "-" else inner
            base = self._atom()
            if self._peek() == "^":
                self._pos += 1
                return self._binary("^", base, self._signed())
            return base
        finally:
            self._depth -= 1

    def _atom(self) -> Expr:
        if self._pos >= len(self._tokens):
            raise EquationError(f"{self.text!r} ends too early")
        kind, text = self._tokens[self._pos]
        self._pos += 1
        if kind == "num":
            value = float(text)
            return lambda v: value
        if kind == "name":
            if self._peek() == "(":
                raise EquationError(f"function {text!r} is not supported")
            self.names.add(text)
            return lambda v: v[text]
        if text == "(":
            inner = self._sum()
            if self._peek() != ")":
                raise EquationError(f"missing ')' in {self.text!r}")
            self._pos += 1
            return inner
        raise EquationError(f"unexpected {text!r} in {self.text!r}")

    def __call__(self, values: Dict[str, float]) -> float:
        try:
            r = self._run(values)
        except (ArithmeticError, ValueError, KeyError) as e:
            raise EquationError(f"{self.text!r} has no value here ({type(e).__name__})") from e
        if not math.isfinite(r):
            raise EquationError(f"{self.text!r} has no finite value here")
        return r

# --------------------------------------------------------------------------- items


# Siemens name -> title in the RomRaider files: the items that rules and docs need most
ALIASES = {
    "ip_tib__n__maf": "Fuel Injection - Base", "ip_ti_ivvt__n__maf": "Fuel Injection - Base - VANOS Correction",
    "ip_ti_fl__n": "Fuel Injection - Open Loop Enrichment", "ip_ti_wup__n__maf": "Fuel Injection - Warmup Enrichment",
    "ip_ti_tco_wup__tco__tco_st": "Fuel Injection - Warmup Enrichment (ECT Compensation)",
    "ip_tipr_cst__tco": "Fuel Injection - Cranking - Initial", "ip_ti_cst__n__tco": "Fuel Injection - Cranking",
    "ip_ti_add_dly__vb": "Fuel Injector - Dead Time / Latency", "c_ti_min_iv": "Fuel - Minimum Injection Time (new)",
    "ip_ti_cat_var__n__maf": "Fuel Injection - Enleanment (No Lambda) (new)",
    "id_ti_add_stall__tco": "Fuel Injection - Overrun Exit Correction A (vs ECT) (new)",
    "id_ti_add_rae__tco": "Fuel Injection - Overrun Exit Correction B (vs ECT) (new)",
    "id_ti_add_rpl__tco": "Fuel Injection - Overrun Exit Correction C (vs ECT) (new)",
    "id_ti_add_ris__tco": "Fuel Injection - Overrun Exit Correction D (vs ECT) (new)",
    "c_ti_ad_add_max": "Adaptation Additive - Maximum Limit", "c_ti_ad_add_min": "Adaptation Additive - Minimum Limit",
    "c_ti_ad_fac_max": "Adaptation Multiplicative - Maximum Limit", "c_ti_ad_fac_min": "Adaptation Multiplicative - Minimum Limit",
    "c_lam_max": "Lambda Integrator - Maximum Limit", "c_lam_min": "Lambda Integrator - Minimum Limit",
    "ip_igab__n__maf": "Ignition Timing - Base", "ip_igab_cat_var__n__maf": "Ignition Timing - Base 2",
    "ip_iga_ivvt__n__maf": "Ignition Timing - Base - VANOS Correction", "ip_igab_is__n__maf": "Ignition Timing - Idle - Base",
    "ip_iga_maf_n__n__maf": "Ignition Timing - Base - ECT/IAT Compensation - Nominal",
    "ip_iga_maf_n_cat_var__n__maf": "Ignition Timing - Base - ECT/IAT Compensation - Nominal (No Lambda) (new)",
    "ip_fac_tia_tco__tco__tia": "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative",
    "id_maf_tab__v_maf_1__v_maf_2 (1x256)": "MAF", "c_maf_max_diag": "Maximum Mass Air Threshold for MAF Error",
    "c_maf_min_diag": "Minimum Mass Air Threshold for MAF Error", "ip_tco__v_tco": "ECT Sensor Scaling",
    "ip_tia__v_tia": "IAT Sensor Scaling", "c_n_max": "Engine Speed Limiter (Hard Limiter)",
    "c_n_max_max": "Engine Speed Limiter (Immediate)", "c_n_max_hys_max": "Engine Speed Limiter (Hysteresis A)",
    "c_n_max_hys": "Engine Speed Limiter (Hysteresis B)", "c_n_max_vs_diag": "Engine Speed Limiter (VSS Error)",
    "id_n_max_cycnr__vs": "Engine Speed Limiter (Resume Delay)", "c_vs_max": "Vehicle Speed Limit",
    "ip_maf_min_ivvt__n__tco": "VANOS - Min. Load (Light Throttle) (MT)",
    "ip_dri_maf_min_ivvt__n__tco": "VANOS - Min. Load (Light Throttle) (AT)",
    "id_ivvt_n_fl__n": "VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)", "id_pvs_ivvt__n": "Detection - Light/Heavy Throttle",
    "ip_maf_diag_1__n__pvs_av": "AlphaN - TPS", "c_n_min_dhp": "Dashpot - Min. RPM (new)",
    "c_ti_dec_reac": "Fuel - Overrun Exit Correction Step (new)", "c_ti_lgrd_ast": "Fuel - Injection Time Decrement Limit (new)",
    "ip_soi__n__ti": "Injection Timing - Angle (vs RPM/Injection Time) (new)", "ip_soi_st__n__ti": "Injection Timing - Angle (Cranking) (new)",
    "ip_ti_cast__tia__tco": "Fuel Injection - After-Start Enrichment (ECT vs IAT) (new)",
    "ldpm_maf_1_9": "Knock Tables X Axis (Load)", "id_pvs_fl__n": "Detection - Open Loop Enrichment",
    "c_tco_min_fl": "Full Load Detection - Min. ECT (new)", "c_vs_min_fl": "Full Load Detection - Min. Vehicle Speed (new)"}
TITLES = {v.lower(): k for k, v in ALIASES.items()}
# (gearbox, hard limit, immediate limit): Siemens name or title; Rustle's file calls the immediate ones "High Load"
LIMITS = (("", ("c_n_max",), ("c_n_max_max",)),
          ("manual", ("Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)", "Engine Speed Limiter (MT)"),
           ("Engine Speed Limiter (Immediate) vs Vehicle Speed - Manual (new)", "Engine Speed Limiter (MT) (High Load)")),
          ("automatic", ("Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Automatic (new)", "Engine Speed Limiter (AT)"),
           ("Engine Speed Limiter (Immediate) vs Vehicle Speed - Automatic (new)", "Engine Speed Limiter (AT) (High Load)")))
MAF_CURVE = "id_maf_tab__v_maf_1__v_maf_2 (1x256)"

FIRING_ORDER = (1, 5, 3, 6, 2, 4)   # cylinders of the six knock tables of a kind, by rising address
# (family, offset) -> (part of the title, what is wrong): entries of Rustle's file that the bytes cannot disprove. Found by
# comparison with the other definitions, see references/software.md
WRONG_TITLES = {
    ("ID41", 0x18FE): ("TPS - Initial", "wrong table: these bytes are a duration in segments, the enrichment is at +0x1968"),
    ("ID60", 0x1A4A): ("TPS - Initial", "wrong table: these bytes are a duration in segments, the enrichment is at +0x1AB4"),
    ("ID41", 0x176E): ("Reduction Gradient (Normal", "address exchanged with that of the Low ECT table"),
    ("ID41", 0x1776): ("Reduction Gradient (Low", "address exchanged with that of the Normal ECT table"),
    ("ID60", 0x362C): ("Air Pump - Logic", "shown as 16 bytes, it is 8 two-byte values over coolant temperature"),
    ("ID12", 0x330C): ("Air Pump - Logic", "shown as 16 bytes, it is 8 two-byte values over coolant temperature"),
    ("ID12", 0x00CE): ("Closed Loop Delay", "shown as one byte, it is the low half of a two-byte timer"),
    ("ID41", 0x0410): ("Plausibility Check", "these bytes are the first cell of the speed limits for an idle valve fault"),
    ("ID41", 0x0411): ("Plausibility Check", "these bytes are the second cell of the speed limits for an idle valve fault"),
    ("ID12", 0x02A7): ("Learning - Minimum Load", "the other definition has this item one byte earlier, at +0x2A6"),
    ("ID41", 0x0073): ("Scaling Factor 2", "only the high half of a two-byte value that starts one byte earlier"),
    ("ID60", 0x00AB): ("Scaling Factor 2", "only the high half of a two-byte value that starts one byte earlier"),
    ("ID12", 0x00A7): ("Scaling Factor 2", "only the high half of a two-byte value that starts one byte earlier")}


@dataclass
class Axis:
    units: str = ""
    labels: Tuple[str, ...] = ()
    own: Optional["Item"] = None    # the points, when they lie in the file
    note: str = ""                  # what was corrected for this table
    fault: str = ""                 # why the points are not shown


@dataclass(eq=False)
class Item:
    name: str                       # title in the definition
    kind: str                       # table, constant, bits, axis
    symbol: str = ""                # the Siemens name, when known
    description: str = ""
    category: str = "(no category)"
    address: int = 0                # CPU address
    size: int = 1                   # bytes of one value
    rows: int = 1
    cols: int = 1
    signed: bool = False
    equation: Optional[Equation] = None
    units: str = ""
    x: Optional[Axis] = None
    y: Optional[Axis] = None
    bits: Tuple[Tuple[int, str], ...] = ()          # RomRaider bit switches: (position, text)
    states: Tuple[Tuple[str, bytes], ...] = ()      # RomRaider switch: (text, bytes)
    problem: str = ""               # why it cannot be decoded
    note: str = ""                  # a fault of the definition that was corrected here
    fault: str = ""                 # a fault that makes the item unusable for edits
    moved: bool = False             # the address was corrected
    doubt: str = ""                 # a doubtful scale, title or label; edits are possible

    @property
    def cells(self) -> int:
        return self.rows * self.cols

    @property
    def end(self) -> int:
        """First address after the item."""
        return self.address + self.cells * self.size

    @property
    def shape(self) -> str:
        return f"{self.rows}x{self.cols}"

    @property
    def in_cal(self) -> bool:
        return CAL <= self.address and self.end <= CAL_END

    @property
    def spot(self) -> Tuple[int, int, int]:
        return self.address, self.size, self.cells

    def unit(self) -> str:
        """'[-]', '-' and '#' mean none."""
        t = (self.units or "").strip()
        t = t[1:-1].strip() if t.startswith("[") and t.endswith("]") else t
        return "" if t in ("-", "#") else t

    def raw_range(self) -> Tuple[int, int]:
        bits = 8 * self.size
        return (-(1 << bits - 1), (1 << bits - 1) - 1) if self.signed else (0, (1 << bits) - 1)

    def read(self, mem: bytes, at: int) -> int:
        return int.from_bytes(mem[at:at + self.size], "little", signed=self.signed)

    def pack(self, raw: int) -> bytes:
        return raw.to_bytes(self.size, "little", signed=self.signed)

    def state(self, mem: bytes) -> str:
        """The text of the switch position these bytes stand for, "" for anything else."""
        now = mem[self.address:self.end]
        return next((text for text, raw in self.states if raw == now), "")

    def dims(self) -> List[Tuple[str, Axis, int]]:
        """('x', axis, points) and ('y', ...) of the axes with more than one point, in the order of the pointers."""
        return [(k, a, n) for k, a, n in (("x", self.x, self.cols), ("y", self.y, self.rows)) if a and n > 1]


@dataclass
class AxisView:
    name: str                       # item name of the axis, "" for labels
    unit: str
    values: List[Optional[float]]
    texts: List[str]
    note: str = ""

    @property
    def rises(self) -> bool:
        """Every point readable and above the one before."""
        return None not in self.values and not any(b <= a for a, b in zip(self.values, self.values[1:]))


def decimals_for(step: float) -> int:
    """Decimals that keep neighbouring stored values apart (one more than strictly needed)."""
    if not step or not math.isfinite(step):
        return 3
    return min(max(0, math.ceil(-math.log10(abs(step))) + 1), 12)


def fmt(v: Optional[float], decimals: int = 6) -> str:
    if v is None:
        return "?"
    if decimals < 3 and abs(v * 1000 - round(v * 1000)) < 1e-6:
        decimals = 3                # 0.375 stays 0.375
    text = f"{v:.{decimals}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def add(text: str, more: str) -> str:
    return ". ".join(filter(None, (text, more)))


def word(mem: bytes, at: int) -> int:
    return int.from_bytes(mem[at:at + 2], "little")


def steady(v: Sequence[float]) -> bool:
    """Rises or falls throughout; repeated points are allowed (unused ones)."""
    return all(p <= q for p, q in zip(v, v[1:])) or all(p >= q for p, q in zip(v, v[1:]))


class Defs:
    def __init__(self, path: Path, title: str, family: str, items: List[Item], kind: str, notes: Sequence[str] = ()):
        self.path, self.title, self.family, self.kind = path, title, family, kind      # family: ID12; kind: XDF or RomRaider
        self.items, self.notes = items, list(notes)
        self.count = len(items)
        self.image: Optional[Image] = None
        self.score = (0, 0)                     # tables whose pointers name their axes; all tables with axes in the file
        self.corrected: List[Item] = []         # items read elsewhere than the definition says, or not usable
        self._encoders: Dict[Tuple[str, Tuple[int, int]], Tuple[List[float], List[int]]] = {}
        self.links: List[Tuple[str, int, int]] = []        # (what, first, end) of the proven pointers and numbers of points
        for it in items:
            self._review(it)
        self._cylinders()
        self._index()

    def _review(self, it: Item) -> None:
        """What is known to be wrong or disputed about an entry, from its text alone."""
        if it.problem:
            return
        title, eq = it.name.lower(), it.equation.text.replace(" ", "")
        if it.size == 2 and it.address % 2:
            it.fault = "two bytes per value at an odd address: no MS41 item lies so, the address in the definition is wrong"
        right = {"fuel injection - base - vanos correction": ("(x-32768)*349.52/65535", "ms"),
                 "ignition timing - base - vanos correction": ("(x-128)*0.375", "°CRK")}.get(title)
        if right and it.unit().lower().startswith("multipl"):
            it.note = (f"scale corrected: the definition calls it {it.unit()!r} with {it.equation.text}; it is an amount in {right[1]} that is added "
                       f"to the base map: {right[0]} [xdf: {self.names_of(it)[0]}]")
            it.equation, it.units = Equation(right[0]), right[1]
        elif it.size == 1 and re.search(r"\*\(?(\.392|100/255)", eq):
            it.note = "the definition rounds 100/256 to 100/255: values read 0.4 % high"
        if title.startswith("knock detection window") and ".375" in eq:
            it.doubt = "The scale here is 0.375 degrees per count; the XDF and Diolum's file have 6, one tooth of the 60-2 wheel. Compare raw values"
        part, wrong = WRONG_TITLES.get((self.family, it.address - CAL), ("", ""))
        if part and part.lower() in title:
            it.doubt = wrong
        if title.startswith("maf (2048"):
            it.note = "twice the scale, for a program patched to 2048 kg/h. A stock program reads these bytes as raw / 64 (\"MAF\")"

    def _cylinders(self) -> None:
        """The six knock tables of a kind lie in firing order: the XDF and Diolum's file agree on all 18 of ID41."""
        kinds: Dict[str, List[Tuple[int, int, Item]]] = {}
        for it in self.items:
            m = re.fullmatch(r"(Knock Detection .*) - Cylinder ([1-6])", it.name)
            if m and not it.problem:
                kinds.setdefault(m.group(1), []).append((it.address, int(m.group(2)), it))
        for same in kinds.values():
            if len(same) == 6:
                for (_, said, it), right in zip(sorted(same, key=lambda t: t[:2]), FIRING_ORDER):
                    if said != right:
                        it.doubt = add(f"wrong label: this is the table of cylinder {right}, not {said} (firing order)", it.doubt)

    @staticmethod
    def names_of(it: Item) -> List[str]:
        """Siemens name first, then the title."""
        return [n for n in dict.fromkeys((it.symbol, it.name, ALIASES.get(it.symbol, ""))) if n]

    def _index(self) -> None:
        """Shares the axes between their tables and builds the names. A list in the definition that is an axis of some
        table (the ldp... items of the XDF, 'X Axis - Load') is that axis."""
        seen: Dict[Tuple, Item] = {}
        listed = {i.spot: i for i in reversed(self.items) if not i.problem and i.cells > 1 and i.kind == "table" and not (i.x or i.y) or i.kind == "axis"}
        self._users: List[Tuple[Item, Item]] = []
        for it in self.items:
            for k, a, _ in it.dims():
                if a.own and not a.fault:
                    if a.own.spot not in seen:
                        seen[a.own.spot] = o = listed.get(a.own.spot) or a.own
                        o.kind, o.name, o.signed = "axis", o.name or f"{it.symbol or it.name}.{k}", a.own.signed
                        o.rows, o.cols = 1, o.cells         # one row, whichever way the definition lays it out
                    a.own = seen[a.own.spot]
                    self._users.append((it, a.own))
        self.axes = list(seen.values())
        axes = {id(a) for a in self.axes}
        self.items = [i for i in self.items if id(i) not in axes]
        self.by_name: Dict[str, List[Item]] = {}
        for it in self.items + self.axes:
            for key in {n.lower() for n in self.names_of(it)}:
                self.by_name.setdefault(key, []).append(it)

    # -- which file

    def bind(self, image: "Image") -> "Defs":
        """Compares every table with the pointers in the image and puts right what they show to be wrong."""
        self.image = image
        if not image.full:
            self.items = [i for i in self.items if i.problem or i.in_cal]
        mem = image.mem
        tables = [i for i in self.items if not i.problem and i.in_cal and i.dims() and all(a.own for _, a, _ in i.dims())
                  and len(i.dims()) == (i.rows > 1) + (i.cols > 1)]
        self.score = sum(self._pointers(mem, i, i.address) == self._wanted(i) for i in tables), len(tables)
        if self.fit()[0]:
            for it in tables:
                self._prove(mem, it)
            self._index()
            self.links = [(f"pointers of {i.name}", i.address - 2 * len(i.dims()), i.address) for i in tables if not i.fault]
            self.links += [(f"number of points of {a.name}", a.address - a.size, a.address)
                            for a in dict.fromkeys(a.own for i in tables if not i.fault for _, a, _ in i.dims() if not a.fault)]
            self.corrected = [i for i in self.items if i.fault or i.moved or any(a.note or a.fault for _, a, _ in i.dims())]
        return self

    @staticmethod
    def _pointers(mem: bytes, it: Item, at: int) -> List[int]:
        n = len(it.dims())
        return [word(mem, at - 2 * (n - k)) for k in range(n)]

    @staticmethod
    def _wanted(it: Item) -> List[int]:
        return [a.own.address - a.own.size - CAL for _, a, _ in it.dims()]

    def _prove(self, mem: bytes, it: Item) -> None:
        have, want = self._pointers(mem, it, it.address), self._wanted(it)
        if have == want:
            return
        if len(have) == 2 and have == want[::-1] and it.rows == it.cols:
            it.x, it.y = it.y, it.x
            it.x.note = "x and y are exchanged in the definition; the pointers before the table give the order shown here"
            return
        dims = it.dims()
        if all(self._axis_at(mem, p, a, n) for p, (_, a, n) in zip(have, dims)):
            for p, (k, a, n) in zip(have, dims):
                said, right = a.own.address, CAL + p + a.own.size
                if said == right:
                    continue
                if said == CAL + p + 2 and a.own.size == 1 and word(mem, CAL + p) == n:
                    a.fault = (f"wrong entry in the definition: one byte per point at +0x{said - CAL:X}, but the file has {n} points of two bytes "
                               f"there. Points not shown, not edited")
                    continue
                a.own = copy.copy(a.own)
                a.own.address, a.own.name = right, ""
                a.note = (f"address corrected: the definition says +0x{said - CAL:X}, the pointer before the table names +0x{right - CAL:X}. Read and "
                          f"edited there")
            return
        near = [d for d in range(-16, 17) if self._pointers(mem, it, it.address + d) == want]
        if len(near) == 1:
            it.note = add(it.note, f"address corrected: the definition says +0x{it.address - CAL:X}, but the pointers to its axes stand before "
                                   f"+0x{it.address + near[0] - CAL:X}. Read and edited there")
            it.address += near[0]
            it.moved = True
            return
        it.fault = (f"no pointers to its axes stand before +0x{it.address - CAL:X}, as they do for every table of an MS41: the address in the "
                    f"definition is wrong or the bytes were overwritten. Values not to be trusted, not edited")

    @staticmethod
    def _axis_at(mem: bytes, p: int, a: Axis, n: int) -> bool:
        """Does a number of points n, with a steady axis behind it, stand at this offset?"""
        size = a.own.size
        at = CAL + p + size
        if not 0 < p < PARTIAL - size * (n + 1) or int.from_bytes(mem[at - size:at], "little") != n:
            return False
        return steady([int.from_bytes(mem[k:k + size], "little", signed=a.own.signed) for k in range(at, at + n * size, size)]) \
            or a.own.address == at + size         # one byte per point said, two found: reported by _prove

    def score_text(self) -> str:
        hits, total = self.score
        return f"{hits} of {total} tables have pointers to their axes before them" if total else "it has no table that the bytes could prove"

    def fit(self) -> Tuple[Optional[bool], str]:
        """(fits, reason) for the image it is bound to; None when the definition holds nothing that could tell."""
        img = self.image
        if img is None or not img.text:
            return False, "the file carries no MS41 calibration text"
        hits, total = self.score
        made = f"made for {self.family}, " if self.family else ""
        if total < 3:
            return None, f"{made}{self.score_text()}"
        if 2 * hits < total:                    # 0.8 and more for a fitting pair, 0.02 and less for another family
            return False, f"{made}the calibration text says {img.text} ({img.family}); {self.score_text()}, in a fitting pair nearly all do"
        return True, made + self.score_text()

    def cautions(self) -> List[str]:
        """What to know before trusting the readings of this pair of definition and image; each a text of its own."""
        img, (ok, why) = self.image, self.fit()
        out = [f"the fit of definition and image is not proven: {why}"] if img and ok is None else []
        if img and img.community and self.family != img.community:
            out.append(f"{img.path} is {img.community} (MS41.3, community firmware); this definition is for {self.family}. Items that firmware changed may read wrong")
        return out + self.notes

    # -- lookup

    def only(self, name: str) -> Optional[Item]:
        """The item of this name; of several views of the same bytes the first. None when it is missing or unusable."""
        hits = [i for i in self.find(name) if not i.problem and not i.fault]
        return hits[0] if hits and all(i.address == hits[0].address for i in hits) else None

    def find(self, name: str) -> List[Item]:
        """All items of a title or Siemens name (any case). More than one hit means the name is ambiguous: name@0xADDRESS
        picks one (offset in the calibration or position in the file). TABLE.x and TABLE.y are the axes of a table."""
        key = " ".join(name.split()).lower()
        hits = self.by_name.get(key, [])
        if hits:
            return hits
        if key.endswith(")"):                   # as the tools print it: 'Title (siemens_name)'
            for i in range(1, len(key)):
                if key.startswith(" (", i):
                    both = [t for t in self.find(key[:i]) if t in self.by_name.get(key[i + 2:-1], [])]
                    if both:
                        return both
        text, _, at = key.rpartition("@")
        if text:
            return [i for i in self.find(text) if integer(at) in (i.address - CAL, i.address ^ SWAP, i.address)]
        if key[-2:] in (".x", ".y"):
            axes = [getattr(i, key[-1]) for i in self.find(key[:-2])]
            return list(dict.fromkeys(a.own for a in axes if a and a.own and not a.fault))
        return []

    def unknown(self, name: str) -> str:
        """The message for a name that find() does not know."""
        text, _, at = name.rpartition("@")
        same = self.find(text) if text else []
        if same and integer(at) is not None:
            return f"{name}: {same[0].name} is at {', '.join(f'+0x{i.address - CAL:X}' for i in same)}, not at {at}"
        if name[-2:].lower() in (".x", ".y") and self.find(name[:-2]):
            return f"{name}: this axis has no usable address in {self.path.name}"
        key = name.strip().lower()
        near = [self.label(i) for i in self.items if any(key in n.lower() for n in self.names_of(i))]
        for part in dict.fromkeys((key, key.partition(" (")[0])) if not near else ():
            near += [self.label(self.by_name[n][0]) for n in difflib.get_close_matches(part, self.by_name, 6)]
        near = list(dict.fromkeys(near))[:6]
        return f"{name}: no item of this name in {self.path.name}" + (f"; similar: {', '.join(near)}" if near else "")

    def ambiguous(self, hits: Sequence[Item]) -> str:
        """'' for one item, else the message naming the addresses."""
        if len(hits) < 2:
            return ""
        return (f"ambiguous, {len(hits)} items of this name: " + ", ".join(f"{i.name}@0x{i.address - CAL:X} ({i.category})" for i in hits)
                + ". Give the name with its address")

    def match(self, pattern: str) -> List[Item]:
        hits = self.find(pattern)
        if hits or not re.search(r"[*?\[]", pattern):
            return hits
        p = pattern.strip().lower()
        return [i for i in self.items if any(fnmatch.fnmatchcase(n.lower(), p) for n in self.names_of(i))]

    def label(self, item: Item) -> str:
        """The name for printing: it is unique and find() takes it."""
        return item.name if len(self.by_name.get(item.name.lower(), ())) < 2 else f"{item.name}@0x{item.address - CAL:X}"

    def axis_source(self, item: Item, key: str) -> Optional[Item]:
        """The item that holds the points of an axis. None: only labels, or a wrong entry."""
        a = getattr(item, key)
        return a.own if a and not a.fault else None

    def axis_users(self, item: Item) -> List[Item]:
        """Tables with an axis on the bytes of this item, under whatever name."""
        return list(dict.fromkeys(i for i, s in self._users if s.address < item.end and item.address < s.end))

    def overlaps(self, item: Item) -> List[Item]:
        """Other items, axes left out, that show some of the same bytes."""
        return [i for i in self.items if i is not item and not i.problem and i.address < item.end and item.address < i.end]

    # -- values

    def raws(self, item: Item, mem: bytes) -> List[int]:
        if item.problem:
            raise DefsError(f"{item.name}: {item.problem}")
        if item.address < 0 or item.end > len(mem):
            raise DefsError(f"{item.name}: address 0x{item.address & 0xFFFFFFFF:X} lies outside the file")
        return [item.read(mem, at) for at in range(item.address, item.end, item.size)]

    def physical(self, item: Item, raw: int) -> float:
        """Physical value of one stored integer. EquationError when the equation has none."""
        eq = item.equation
        return eq(dict.fromkeys(eq.names, float(raw)))

    def values(self, item: Item, mem: bytes) -> List[Optional[float]]:
        """Physical values row by row; None where the equation has no value (1/x at 0)."""
        out: List[Optional[float]] = []
        for r in self.raws(item, mem):
            try:
                out.append(self.physical(item, r))
            except EquationError:
                out.append(None)
        return out

    def step(self, item: Item, raw: Optional[int] = None) -> Optional[float]:
        """Physical distance to the next stored value, at raw (default: the middle of the range)."""
        lo, hi = item.raw_range()
        r = (lo + hi) // 2 if raw is None else min(max(raw, lo), hi - 1)
        try:
            return abs(self.physical(item, r + 1) - self.physical(item, r))
        except EquationError:
            return None

    def decimals(self, item: Item) -> int:
        return decimals_for(self.step(item) or 0.0)

    def linear(self, item: Item) -> Optional[Tuple[float, float]]:
        """(slope, offset) of a linear equation, else None."""
        lo, hi = item.raw_range()
        try:
            y0, y1, ym, yh = (self.physical(item, r) for r in (0, 1, hi // 2, hi))
        except EquationError:
            return None
        slope = (yh - y0) / hi
        tol = 1e-9 * max(1.0, abs(y0), abs(yh))
        ok = slope and abs(y0 + slope - y1) <= tol and abs(y0 + slope * (hi // 2) - ym) <= tol
        return (slope, y0) if ok else None

    def proportional(self, item: Item) -> bool:
        """Value = factor x stored number: a ratio of values is a ratio of stored numbers."""
        line = self.linear(item)
        return bool(line) and abs(line[1]) < 1e-9

    def _inverse(self, item: Item) -> Tuple[List[float], List[int]]:
        """Every value the bytes can hold, sorted, with its stored number."""
        lo, hi = item.raw_range()
        key = item.equation.text, (lo, hi)      # many items share a scale
        if key not in self._encoders:
            pairs = []
            for r in range(lo, hi + 1):
                try:
                    pairs.append((self.physical(item, r), r))
                except EquationError:
                    continue
            pairs.sort()
            self._encoders[key] = ([p[0] for p in pairs], [p[1] for p in pairs])
        return self._encoders[key]

    def storage_range(self, item: Item) -> Optional[Tuple[float, float]]:
        """(lowest, highest) physical value the bytes can hold."""
        ys = self._inverse(item)[0]
        return (ys[0], ys[-1]) if ys else None

    def encode(self, item: Item, value: float) -> int:
        """The stored integer nearest to a physical value. ToolError when the storage cannot hold it."""
        if item.fault or item.problem:
            die(f"{item.name}: {item.fault or item.problem}")
        ys, raws = self._inverse(item)
        if not ys or ys[0] == ys[-1]:
            die(f"{item.name}: equation {item.equation.text!r} gives no usable values")
        i = bisect.bisect_left(ys, value)
        best = min((k for k in (i - 1, i) if 0 <= k < len(ys)), key=lambda k: abs(ys[k] - value))
        if abs(ys[best] - value) > 0.500001 * abs(ys[min(best + 1, len(ys) - 1)] - ys[max(best - 1, 0)]):
            die(f"{item.name}: {value:.10g} is outside what the bytes can hold ({fmt(ys[0])} .. {fmt(ys[-1])})")
        return raws[best]

    def axis(self, item: Item, which: str, mem: bytes) -> Optional[AxisView]:
        """The axis as shown: its points in the file, or its labels."""
        a, count = getattr(item, which), item.cols if which == "x" else item.rows
        if a is None:
            return None
        if a.fault:
            return AxisView("", "", [None] * count, ["?"] * count, "wrong entry in the definition")
        if a.own is not None:
            values, d = self.values(a.own, mem), self.decimals(a.own)
            return AxisView(a.own.name, a.own.unit(), values, [fmt(v, d) for v in values])
        labels = (list(a.labels) + [""] * count)[:count]
        return AxisView("", a.units, [real(t) for t in labels], [t or str(i) for i, t in enumerate(labels)])

    def coverage(self) -> bytearray:
        """One flag per CPU address: does a readable item or axis show the byte?"""
        cover = bytearray(FULL)
        for it in self.items + self.axes:
            if not it.problem and not it.fault and 0 <= it.address and it.end <= FULL:
                cover[it.address:it.end] = b"\1" * (it.end - it.address)
        return cover

# --------------------------------------------------------------------------- definition files


def drop_declaration(text: str) -> str:
    """Text without its <?xml ...?> declaration and the comments before it, which the XML parser would refuse there.
    A scan and not a regex: a pattern for repeated comments takes exponential time on a file without a declaration."""
    rest = text.lstrip()
    pos = 0
    space = re.compile(r"\s*")
    while rest.startswith("<!--", pos):
        end = rest.find("-->", pos + 4)
        if end < 0:
            return text
        pos = space.match(rest, end + 3).end()
    end = rest.find("?>", pos) if rest.startswith("<?xml", pos) else -1
    return rest[end + 2:] if end >= 0 else text


def plain_entities(text: str, label: str) -> str:
    """The text without its DOCTYPE. RomRaider files carry one that names a few characters (deg, micro): those are put
    in place as text. An entity that stands for anything else, or for an external file, is refused."""
    start = text.find("<!DOCTYPE")
    names: Dict[str, str] = {}
    if start >= 0:
        head = re.compile(r"<!DOCTYPE\s+[\w.-]+\s*(\[|>)").match(text, start)
        if not head:
            raise DefsError(f"{label}: a DOCTYPE that names an external file is not accepted")
        end = head.end()
        if head.group(1) == "[":
            close = re.compile(r"\]\s*>").search(text, end)
            if not close or close.start() - end > 65536:
                raise DefsError(f"{label}: a DOCTYPE without an end")
            for m in re.finditer(r"<!ENTITY(?:\s+([A-Za-z][\w.-]*)\s+\"(?:&#(\d{1,6});|([^\"&%<>]{1,2}))\")?", text[end:close.start()]):
                code = int(m.group(2) or 0)
                char = chr(code) if code in (9, 10, 13) or 32 <= code < 0xD800 else m.group(3)
                if not m.group(1) or not char or char in "<&":
                    raise DefsError(f"{label}: only entities that stand for one character are accepted")
                names[m.group(1)] = char
            end = close.end()
        text = text[:start] + text[end:]
    if "<!ENTITY" in text or "<!DOCTYPE" in text:
        raise DefsError(f"{label}: entity declarations at an unusual place")
    return re.sub(r"&([A-Za-z][\w.-]*);", lambda m: names.get(m.group(1), m.group(0)), text) if names else text


def parse_xml(raw: bytes, label: str) -> ET.Element:
    if raw[:2] == b"PK":
        raise DefsError(f"{label}: a zip archive; unpack the definition first")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", "replace")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
    if not text.lstrip().startswith("<"):
        raise DefsError(f"{label}: not XML (a binary or encrypted definition cannot be read)")
    text = plain_entities(drop_declaration(text), label)
    try:
        return ET.fromstring(text.strip())
    except ET.ParseError as e:
        raise DefsError(f"{label}: not well-formed XML ({e})") from e
    except (RecursionError, ValueError) as e:
        raise DefsError(f"{label}: cannot be parsed ({type(e).__name__})") from e


def clean(text: Optional[str]) -> str:
    """One line, without the HTML some category names carry."""
    return " ".join(re.sub(r"</?[A-Za-z][^<>]*>", " ", text or "").split())


def set_equation(item: Item, text: Optional[str]) -> None:
    try:
        item.equation = Equation(text or "X")
    except EquationError as e:
        item.problem, item.equation = item.problem or str(e), Equation("X")
        return
    if len(item.equation.names) > 1 or any(n not in ("x", "X") for n in item.equation.names):
        item.problem = item.problem or f"unknown variables in {item.equation.text!r}"


def set_layout(item: Item, rows: int, cols: int, bits: int) -> None:
    item.rows, item.cols, item.size = rows, cols, bits // 8
    if bits not in (8, 16):
        item.size, item.problem = 1, item.problem or f"{bits}-bit values are not supported"
    if rows < 1 or cols < 1 or item.cells > MAX_CELLS:
        item.problem, item.rows, item.cols = item.problem or f"unusable size {rows}x{cols}", 1, 1


# how a definition counts its addresses
OFFSETS, FILE_ORDER, CPU_ORDER = "24 KB partial", "256 KB full file", "256 KB memory read"


def to_cpu(address: int, layout: str) -> int:
    return address + CAL if layout == OFFSETS else address ^ SWAP if layout == FILE_ORDER else address


def move(items: Sequence[Item], layout: str) -> None:
    """Addresses as the definition writes them -> CPU addresses."""
    for it in items:
        for p in (it, *(a.own for _, a, _ in it.dims() if a.own)):
            p.address = to_cpu(p.address, layout)
            if not 0 <= p.address <= FULL - p.cells * p.size:
                it.problem, p.address = it.problem or "its address lies outside a 256 KB file", 0


def family_of(text: str) -> str:
    """'096001', '0960', 'ID60', '60', 'partial 24ko MS41.1 ID60' or a part number -> 'ID60', '' when unknown."""
    t = text.strip().upper()
    for digits, (name, _, part) in FAMILIES.items():
        if re.match(rf"{digits}(\d\d)?$", t) or t == name[2:] or re.search(rf"\b{name}\b|{part}", t):
            return name
    return ""


def xdf_data(item: Item, node: Optional[ET.Element], math_node: Optional[ET.Element], signed: bool) -> None:
    """Address, layout and equation of an EMBEDDEDDATA element. MS41 data is little-endian, whatever the flag says."""
    set_equation(item, math_node.get("equation") if math_node is not None else "X")
    at = integer(node.get("mmedaddress")) if node is not None else None
    if at is None:
        item.problem = "the definition gives no address"
        return
    flags = integer(node.get("mmedtypeflags"), 0)
    item.address, item.signed = at, bool(flags & 1) or signed
    set_layout(item, integer(node.get("mmedrowcount"), 1) or 1, integer(node.get("mmedcolcount"), 1) or 1,
               integer(node.get("mmedelementsizebits"), 8))
    if flags & ~7 or flags & 4 and min(item.rows, item.cols) > 1:      # 4 is column order: the same thing for a list
        item.problem = item.problem or f"type flags 0x{flags:X} (float or column order) are not supported"


def defs_of_xdf(root: ET.Element, path) -> Defs:
    head = root.find("XDFHEADER")
    if head is None:
        raise DefsError(f"{path}: no XDFHEADER element")
    offset, defaults = head.find("BASEOFFSET"), head.find("DEFAULTS")
    base = integer(offset.get("offset"), 0) * (-1 if offset.get("subtract") == "1" else 1) if offset is not None else 0
    signed = defaults is not None and defaults.get("signed") == "1"
    names = {integer(c.get("index")): clean(c.get("name")) for c in head.findall("CATEGORY")}
    items, by_id, waiting = [], {}, []
    for node in root:
        kind = {"XDFTABLE": "table", "XDFCONSTANT": "constant"}.get(node.tag)
        if not kind:
            continue
        axes = {a.get("id"): a for a in node.findall("XDFAXIS")}
        z = axes.get("z") if kind == "table" else node
        title = clean(node.findtext("title")) or "(untitled)"
        item = Item(title, kind, title, clean(node.findtext("description")))
        # CATEGORYMEM counts from 1, CATEGORY index from 0
        item.category = " / ".join(filter(None, (names.get(integer(c.get("category"), 0) - 1) for c in node.findall("CATEGORYMEM")))) or item.category
        items.append(item)
        by_id[node.get("uniqueid") or id(item)] = item
        if z is None:
            item.problem, item.equation = "table without a z axis", Equation("X")
            continue
        xdf_data(item, z.find("EMBEDDEDDATA"), z.find("MATH"), signed)
        item.units = (z.findtext("units") or "").strip()
        waiting.append((item, axes))
    for item, axes in waiting:
        for key, n in (("x", item.cols), ("y", item.rows)):
            node = axes.get(key)
            if node is None or n < 2:
                continue
            axis = Axis((node.findtext("units") or "").strip(), tuple(clean(t.get("value")) for t in node.findall("LABEL")))
            info, data = node.find("embedinfo"), node.find("EMBEDDEDDATA")
            linked = by_id.get(info.get("linkobjid") or "") if info is not None else None
            if linked and not linked.problem and linked.cells == n:
                axis.own = linked       # an item of its own, which carries unit and scale
            elif not linked and data is not None and data.get("mmedaddress"):
                own = Item("", "axis", units=axis.units)
                xdf_data(own, data, node.find("MATH"), signed)
                set_layout(own, 1, n, 8 * own.size)
                axis.own = None if own.problem else own
            setattr(item, key, axis)
    layout = OFFSETS if base < CAL else FILE_ORDER if base >= CAL + SWAP else CPU_ORDER
    placed = {id(p): p for i in items for p in (i, *(a.own for _, a, _ in i.dims() if a.own))}.values()
    if base == 0 and placed and sorted(p.address for p in placed)[len(placed) // 2] >= CAL:       # full addresses without a base
        layout = FILE_ORDER
    for p in placed:
        p.address = to_cpu(p.address + base, layout)
        if not 0 <= p.address <= FULL - p.cells * p.size:
            p.problem, p.address = p.problem or "its address lies outside a 256 KB file", 0
    title = clean(head.findtext("deftitle"))
    # 'Siemens MS41 861 Full Complete': the last three digits of the part number
    short = {part[-3:]: name for name, _, part in FAMILIES.values()}
    family = family_of(title) or next((short[t] for t in re.findall(r"\b\d{3}\b", title) if t in short), "")
    patches = len(root.findall("XDFPATCH")) + len(root.findall("XDFFLAG"))
    return Defs(Path(path), title, family, items, "XDF", [f"{patches} patches or flags in this definition are not read"] if patches else [])


STORAGE = {"uint8": (8, False), "int8": (8, True), "uint16": (16, False), "int16": (16, True), "uint32": (32, False), "int32": (32, True)}
Chain = List[ET.Element]            # a <table> and the tables of the same name that it inherits from, nearest first


def attr(chain: Chain, key: str) -> str:
    return next((n.get(key) for n in chain if n.get(key)), "")


def children(chain: Chain, tag: str) -> Chain:
    return next((hits for hits in (n.findall(tag) for n in chain) if hits), [])


def rom_storage(item: Item, chain: Chain, rows: int, cols: int) -> None:
    kind = attr(chain, "storagetype") or "uint8"
    bits, item.signed = STORAGE.get(kind.lower(), (0, False))
    at = attr(chain, "storageaddress")
    item.address = integer(at if at.lower().startswith("0x") else f"0x{at}", -1)       # hexadecimal with or without 0x
    if item.address < 0:
        item.address, item.problem = 0, "the definition gives no address"
    scale = children(chain, "scaling")
    if scale:                           # unit and equation may stand on different levels
        item.units = next((s.get("units") for n in chain for s in n.findall("scaling") if s.get("units")), "").strip()
    set_equation(item, next((s.get("expression") for n in chain for s in n.findall("scaling") if s.get("expression")), "x"))
    set_layout(item, rows, cols, bits)
    if bits == 16 and attr(chain, "endian") != "little" and not item.problem:
        item.doubt = "the definition says big-endian; every other two-byte item of an MS41 is little-endian and it is read so here"


def rom_table(name: str, chain: Chain) -> Item:
    """One <table> with everything it inherits."""
    item = Item(name, "table", TITLES.get(name.lower(), ""), clean(" ".join(d.text or "" for d in children(chain, "description"))))
    item.category = clean(attr(chain, "category")) or item.category
    kind = attr(chain, "type")
    sizes = {k: integer(attr(chain, f"size{k}"), 0) or 1 for k in "xy"}
    subs = {k: [t for n in chain for t in n.findall("table") if (t.get("type") or "").endswith(f"{k.upper()} Axis")] for k in "xy"}
    if kind in ("Switch", "BitwiseSwitch"):
        rom_storage(item, chain, 1 if kind == "BitwiseSwitch" else sizes["y"], sizes["x"])
        item.bits = tuple((n, clean(b.get("name"))) for b in children(chain, "bit") for n in (integer(b.get("position"), 0),) if n in range(8))
        for s in children(chain, "state"):
            if re.fullmatch(r"([0-9A-Fa-f]{2}\s*)+", s.get("data") or "") and len(bytes.fromhex(s.get("data"))) == item.cells:
                item.states += ((clean(s.get("name")), bytes.fromhex(s.get("data"))),)
        item.kind = "bits" if item.bits else "constant" if item.cells == 1 else "table"
        return item
    if kind not in ("2D", "3D"):
        item.problem, item.equation = "the base definition has no table of this title, so its size and scale are unknown" if not kind \
            else f"table type {kind!r} is not supported", Equation("x")
        return item
    if kind == "2D":                    # a list: its length and its axis may stand on either side
        n = max(sizes.values())
        k = "x" if sizes["x"] == n > 1 and (subs["x"] or not subs["y"]) else "y"
        if min(sizes.values()) > 1:
            item.note = f"the definition says {sizes['y']}x{sizes['x']}, but it is a list with one axis: {n} values"
        sizes = {"x": 1, "y": 1, k: n}
        if not subs[k]:
            subs[k] = subs["y" if k == "x" else "x"]
    rom_storage(item, chain, sizes["y"], sizes["x"])
    for k, n in sizes.items():
        if n < 2 or not subs[k]:
            continue
        axis = Axis(labels=tuple(clean(d.text) for d in children(subs[k], "data")))
        if attr(subs[k], "storageaddress"):
            own = Item("", "axis")
            rom_storage(own, subs[k], 1, n)
            axis.units, axis.own = own.unit(), None if own.problem else own
        setattr(item, k, axis)
    item.kind = "constant" if item.cells == 1 else "table"
    return item


@dataclass
class Block:
    """One <rom> of a RomRaider file."""
    rom: ET.Element
    text: str                       # internalidstring: '096001', '60', 'SS1v2'
    layout: str
    tables: Dict[str, Chain] = field(default_factory=dict)

    @property
    def family(self) -> str:
        return self.text if self.text.startswith("SS1") else family_of(self.text)


def layout_of(rom: ET.Element) -> str:
    """Where a block looks for its ID says how it counts its addresses."""
    at = integer("0x" + (rom.findtext("romid/internalidaddress") or "0").strip(), 0)
    return OFFSETS if at < 0x2000 or 0x3000 <= at < 0x6000 else FILE_ORDER if at in (0x6007, 0x1400C, 0x1400E) else CPU_ORDER


def rom_blocks(root: ET.Element, path) -> List[Block]:
    by_id: Dict[str, ET.Element] = {}
    for r in root.findall("rom"):
        key = clean(r.findtext("romid/xmlid"))
        if key and r.find("table") is not None:
            by_id.setdefault(key, r)
    out = []
    for rom in by_id.values() if len(by_id) == len(root.findall("rom")) else root.findall("rom"):
        b = Block(rom, clean(rom.findtext("romid/internalidstring")), layout_of(rom))
        if not b.family or rom.find("table") is None:
            continue
        line = [rom]
        while line[-1].get("base"):
            parent = by_id.get(line[-1].get("base"))
            if parent is None or parent in line:
                raise DefsError(f"{path}: {b.text} inherits from {line[-1].get('base')!r}, which is missing or inherits itself")
            line.append(parent)
        for r in line:
            for t in r.findall("table"):
                b.tables.setdefault(clean(t.get("name")) or "(untitled)", []).append(t)
        b.tables = {n: c for n, c in b.tables.items() if attr(c, "storageaddress")}
        out.append(b)
    return out


def defs_of_roms(root: ET.Element, path, image: Optional["Image"], family: str) -> Defs:
    blocks = [b for b in rom_blocks(root, path) if b.tables]
    known = list(dict.fromkeys(b.family for b in blocks))
    if not known:
        raise DefsError(f"{path}: no <rom> of an MS41 family with tables")
    want = (image.community or image.family) if image else family if family in known else family_of(family)
    if not image and not want:
        if family:
            raise DefsError(f"--family {family}: not a family such as ID12")
        want = known[0] if len(known) == 1 else ""
    mine = [b for b in blocks if b.family == want]
    if not mine and image and image.community:      # community firmware on the ID12 calibration
        want = image.family
        mine = [b for b in blocks if b.family == want]
    if not mine:
        raise DefsError(f"{path}: holds {', '.join(known)}" + (f", not {want or image.text}" if want or image else "; say which one with --family, or name the file (--bin) where the command takes one"))
    text = {OFFSETS: image.text, FILE_ORDER: image.program, CPU_ORDER: image.program} if image else {}
    kind = image.kind if image else OFFSETS
    most = max(len(b.tables) for b in mine)
    mine.sort(key=lambda b: (len(b.tables) < 0.9 * most, not text.get(b.layout, "").startswith(b.text), b.layout != kind))
    items: Dict[str, Item] = {}
    for b in mine:                      # the other blocks of the family add what only they have
        more = [rom_table(n, c) for n, c in b.tables.items() if b is mine[0] or n not in items]
        move(more, b.layout)
        items.update((i.name, i) for i in more)
    return Defs(Path(path), clean(mine[0].rom.findtext("romid/xmlid")), want, list(items.values()), "RomRaider")


def load_defs(path, image: Optional["Image"] = None, family: str = "") -> Defs:
    """A definition of either kind; with an image every table is compared with its bytes."""
    return defs_from_bytes(read_file(path, MAX_DEF_BYTES, "a definition"), path, image, family)


def defs_from_bytes(raw: bytes, path, image: Optional["Image"] = None, family: str = "") -> Defs:
    root = parse_xml(raw, str(path))
    if root.tag == "XDFFORMAT":
        d = defs_of_xdf(root, path)
    elif root.tag == "roms":
        d = defs_of_roms(root, path, image, family)
    else:
        what = {"ADXFORMAT": "a TunerPro log definition (ADX)", "logger": "a RomRaider logger definition"}.get(root.tag)
        raise DefsError(f"{path}: {what or f'root element {root.tag!r}'}, not a TunerPro XDF or RomRaider definition")
    if not d.items or all(i.problem for i in d.items):
        raise DefsError(f"{path}: holds no readable tables or constants" + (f" (first problem: {d.items[0].problem})" if d.items else ""))
    return d.bind(image) if image else d


def weights(axis: Sequence[float], v: float) -> List[Tuple[int, float]]:
    """Linear interpolation weights; beyond the ends the end value [assumed: no MS41 source says what the ECU does there]."""
    if v <= axis[0] or len(axis) == 1:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    i = bisect.bisect_right(axis, v)
    f = (v - axis[i - 1]) / (axis[i] - axis[i - 1])
    return [(k, w) for k, w in ((i - 1, 1 - f), (i, f)) if w > 0]


def grid(xs: Sequence[float], ys: Sequence[float], cells: Sequence[float], x: float, y: float) -> float:
    """A table read at x, y; rows follow each other in cells."""
    return sum(wx * wy * cells[r * len(xs) + c] for r, wy in weights(ys, y) for c, wx in weights(xs, x))

# --------------------------------------------------------------------------- images


TEXT_AT, TEXT_END = CAL + 0x0C, CAL + 0x12          # '091201': four digits family, two digits version
PROGRAM_AT, PART_AT = 0x2007, 0x2025                # program text and part number
COMMUNITY_AT = CAL + 0x33BB                         # 'SS1v2' on MS41.3 [repo: Rustle333/Siemens-MS41/MS41 ECU Definitions.xml]
CAL_CHECK_AT, CAL_CHECK_OFF = CAL + 0x07, 0x10      # control byte 7 bit 4: the calibration sums are not checked
# program text -> file position of the byte that sets the full scale of the MAF curve [dio: */MAF Mode - 2048 kg/hr (new)]
MAF_MODE_AT = {"064101": 0x28621, "064100": 0x28635, "064300": 0x28621, "065900": 0x281D7, "094201": 0x30CBD, "096000": 0x32951,
               "096001": 0x32981, "098500": 0x32959, "091202": 0x30ED5, "091201": 0x30E99}
PROGRAM_CHECK_AT = 0x205C                           # 0x30 checked, 0xFF not [repo: CAATZ/MS41-BSL-Unbricker/ms41_checksum.py]


def swapped(data: bytes) -> bytes:
    """Each pair of 16 KB blocks exchanged: full file <-> CPU order."""
    return b"".join(data[(a ^ SWAP):(a ^ SWAP) + SWAP] for a in range(0, len(data), SWAP))


def digits(raw: bytes) -> str:
    return raw.decode("ascii") if re.fullmatch(rb"[0-9]+", raw) else ""


@dataclass
class Image:
    path: Path
    data: bytes                     # as in the file
    kind: str = ""                  # OFFSETS, FILE_ORDER, CPU_ORDER, "" when this is no MS41 file
    mem: bytes = b""                # by CPU address, 256 KB; what a partial does not hold is FF
    hint: str = ""                  # why it was not recognised

    @property
    def full(self) -> bool:
        return self.kind in (FILE_ORDER, CPU_ORDER)

    @property
    def text(self) -> str:
        """Calibration text, '091201'."""
        return digits(self.mem[TEXT_AT:TEXT_END])

    @property
    def family(self) -> str:
        """'ID12'; for a family without definitions its first four digits."""
        return FAMILIES[self.text[:4]][0] if self.text[:4] in FAMILIES else self.text[:4]

    @property
    def variant(self) -> str:
        return FAMILIES[self.text[:4]][1] if self.text[:4] in FAMILIES else ""

    @property
    def program(self) -> str:
        """Program text, '091202'; '' in a partial."""
        return digits(self.mem[PROGRAM_AT:PROGRAM_AT + 6])

    @property
    def part(self) -> str:
        return digits(self.mem[PART_AT:PART_AT + 7])

    @property
    def mixed(self) -> bool:
        """Program and calibration of two families."""
        return bool(self.program) and self.program[:4] != self.text[:4]

    @property
    def community(self) -> str:
        """'SS1v2' for the MS41.3 community firmware, else ''."""
        raw = self.mem[COMMUNITY_AT:COMMUNITY_AT + 5]
        return raw.decode("ascii") if re.fullmatch(rb"SS1[a-z0-9]{2}", raw) else ""

    @property
    def maf_scale(self) -> int:
        """Full scale of the MAF curve in kg/h, 1024 or 2048, as the program part says; 0 when it cannot be read."""
        at = MAF_MODE_AT.get(self.program)
        return {0x42: 1024, 0x32: 2048}.get(self.mem[at ^ SWAP], 0) if at else 0

    @property
    def cal(self) -> bytes:
        return self.mem[CAL:CAL_END]

    def to_file(self, mem: bytes) -> bytes:
        """Changed memory in the order of the input file."""
        return bytes(mem[CAL:CAL_END] if self.kind == OFFSETS else swapped(mem) if self.kind == FILE_ORDER else mem)

    def place(self, address: int) -> int:
        """Position of a CPU address in this file."""
        return address - CAL if self.kind == OFFSETS else address ^ SWAP if self.kind == FILE_ORDER else address


def looks_right(mem: bytes) -> bool:
    """Six digits at the place of the calibration text, the first a 0 as in every known family (it is not when each pair of
    bytes is swapped), and a segment chain that starts as on every MS41."""
    return len(digits(mem[TEXT_AT:TEXT_END])) == 6 and mem[TEXT_AT] == 0x30 and 0x20 <= word(mem, CAL) < PARTIAL


def image_from_bytes(data: bytes, path) -> Image:
    img = Image(Path(path), data)
    views = {}
    if len(data) == PARTIAL:
        views = {OFFSETS: b"\xFF" * CAL + data + b"\xFF" * (FULL - CAL_END)}
    elif len(data) == FULL:
        views = {FILE_ORDER: swapped(data), CPU_ORDER: data}
    for kind, mem in views.items():
        if looks_right(mem):
            img.kind, img.mem = kind, mem
            return img
    if not views:
        img.hint = "another size"
    elif any(looks_right(b"".join(mem[k + 1:k + 2] + mem[k:k + 1] for k in range(0, FULL, 2))) for mem in views.values()):
        img.hint = "each pair of bytes is swapped, as some programmers write it; swap them back first"
    else:
        img.hint = "no calibration text of six digits at offset 0x0C of the calibration"
    return img


def open_image(path) -> Image:
    return image_from_bytes(read_file(path, MAX_IMAGE_BYTES, "a flash image"), path)


def need_family(img: Image) -> None:
    if not img.kind:
        die(f"{img.path}: {len(img.data)} bytes, not an MS41 file ({img.hint}). Readable are full files and memory reads of 262,144 bytes "
            f"and calibration partials of 24,576 bytes")


# --------------------------------------------------------------------------- checksums


def crc_table() -> List[int]:
    out = []
    for n in range(256):
        for _ in range(8):
            n = n >> 1 ^ (0xA001 if n & 1 else 0)
        out.append(n)
    return out


CRC_TABLE = crc_table()
BOOT, BOOT_START, BOOT_AT = (0x0000, 0x1C14), 0x4711, 0x1C80
PROGRAM_AT_SUM, PROGRAM_START_AT = 0x2050, 0x2066
PROGRAM_AREAS = ((0x2100, 0x4000), (0x4000, 0x8000), (0x20000, 0x40000))
PROGRAM_ENDS_AT = 0x234E            # three four-byte addresses behind the end of each area: a patch behind them is not summed


def crc16(data: bytes, crc: int) -> int:
    for b in data:
        crc = crc >> 8 ^ CRC_TABLE[(crc ^ b) & 0xFF]
    return crc


@dataclass
class Checksum:
    name: str
    area: str                       # calibration, boot, program
    first: int                      # CPU address of the first byte covered
    at: int                         # CPU address of the stored sum
    stored: int
    calculated: int

    @property
    def ok(self) -> bool:
        return self.stored == self.calculated


def segments(mem: bytes) -> Tuple[List[Tuple[int, int]], bool]:
    """((first, place of the sum) of each calibration segment as CPU addresses, does the chain end properly)."""
    out, at = [], CAL
    while at + 2 <= CAL_END:
        offset = word(mem, at)
        if offset == 0xFFFF:
            return out, bool(out)
        if not at + 2 <= CAL + offset <= CAL_END - 2:
            break
        out.append((at, CAL + offset))
        at = CAL + offset + 2
    return out, False


# calibration text -> (segments, offset of the last sum), the same in every image of that text
# [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]
CHAINS = {"064101": (15, 0x2D4A), "065901": (15, 0x2A92), "094201": (16, 0x354C), "096001": (16, 0x36CE), "091201": (16, 0x33AE)}


def chain_fault(img: Image) -> Optional[str]:
    """'' when the chain of the segments is that of the known images of this calibration, None when there is none to compare
    with, else the difference. Community firmware may lay out its own."""
    known = CHAINS.get(img.text)
    if not known or img.community:
        return None
    found = segments(img.mem)[0]
    have = (len(found), found[-1][1] - CAL if found else 0)
    return "" if have == known else (f"the chain of the calibration checksums has {have[0]} segments with the last sum at +0x{have[1]:04X}; every known image of "
                                     f"{img.text} has {known[0]} with the last sum at +0x{known[1]:04X}")


def program_areas(mem: bytes) -> List[Tuple[int, int]]:
    """(first, end) of the areas of the program sum. The ends come from the file; without a usable list the FF is cut off."""
    ends = [int.from_bytes(mem[PROGRAM_ENDS_AT + 4 * k:PROGRAM_ENDS_AT + 4 * k + 4], "little") for k in range(3)]
    if all(a < e <= b for (a, b), e in zip(PROGRAM_AREAS, ends)):
        return [(a, e) for (a, _), e in zip(PROGRAM_AREAS, ends)]
    return [(a, a + len(mem[a:b].rstrip(b"\xFF"))) for a, b in PROGRAM_AREAS]


def checksums(img: Image, mem: Optional[bytes] = None) -> List[Checksum]:
    """All sums of the file, or of a changed copy of img.mem: calibration segments first, then boot and program."""
    mem = img.mem if mem is None else mem
    start = int.from_bytes(mem[CAL + 0x0E:CAL + 0x10], "big")
    out = [Checksum(f"calibration segment {n}", "calibration", a, b, word(mem, b), crc16(mem[a:b], start))
           for n, (a, b) in enumerate(segments(mem)[0], 1)]
    if img.full:
        out.append(Checksum("boot", "boot", BOOT[0], BOOT_AT, word(mem, BOOT_AT), crc16(mem[BOOT[0]:BOOT[1]], BOOT_START)))
        crc = int.from_bytes(mem[PROGRAM_START_AT:PROGRAM_START_AT + 2], "big")
        for a, b in program_areas(mem):
            crc = crc16(mem[a:b], crc)
        out.append(Checksum("program", "program", PROGRAM_AREAS[0][0], PROGRAM_AT_SUM, word(mem, PROGRAM_AT_SUM), crc))
    return out


def fix_checksums(mem: bytearray, img: Image, program: bool = False) -> List[Tuple[Checksum, Optional[int], str]]:
    """Corrects the calibration sums in mem (a changed copy of img.mem), with program=True the boot and program sum too.
    A sum that was wrong in the input is corrected only when the rule gives the input's other sums: those of other
    calibration segments, or for boot and program the other one of the two and most of the calibration. Returns (state in
    mem before, new value or None, why not). The chain of the segments itself must be that of the input, and with a wrong
    sum in the input also that of the known images: a damaged segment start gives a sum at a wrong place."""
    if segments(mem) != segments(img.mem):
        die("the chain of the calibration checksums was changed: the sums cannot be placed")
    before, now = checksums(img), checksums(img, bytes(mem))
    cal = [c.ok for c in before if c.area == "calibration"]
    if not all(cal) and chain_fault(img):
        die(f"{img.path}: {chain_fault(img)}. A segment start was overwritten, so the sums are not repaired. Restore those bytes from an earlier read")
    proven = any(cal) and segments(img.mem)[1]
    out: List[Tuple[Checksum, Optional[int], str]] = []
    for was, c in zip(before, now):
        why = ""
        if c.area == "calibration":
            if not proven:
                why = "the published rule gives none of the calibration sums of the input"
        elif not c.ok:
            if not program:
                why = "the program part is not touched by an edit; a run with an empty list of changes corrects it"
            elif img.community:
                why = f"{img.community} (MS41.3) is community firmware, the rule for its program sum is not confirmed"
            elif 2 * sum(cal) <= len(cal) or not all(o.ok for o in before if o.area != "calibration" and o is not was):
                why = "too many other sums of the input are wrong as well, so nothing shows that the rule holds here"
        if why:
            out.append((c, None, why))
            continue
        mem[c.at:c.at + 2] = c.calculated.to_bytes(2, "little")
        out.append((c, c.calculated, ""))
    return out
