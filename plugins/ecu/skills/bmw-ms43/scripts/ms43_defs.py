#!/usr/bin/env python3
"""XDF definitions and flash images of Siemens MS43 and MS42: loading, decoding, encoding, checksums.

A library for ms43_bin.py. Python 3.9+, standard library only, no network, no ECU access.

  open_image(path) -> Image             a 512K full read, or a 64K (MS43) / 32K (MS42) partial
  load_xdf(path) -> Defs                items of a TunerPro XDF; malformed XML is a DefsError
  Defs.fit(image) -> (ok, reason)       does this definition address this file (None = cannot tell)
  Defs.load_scale(image) -> text        why normal and extended load look mixed up, "" when they do not
  Defs.find(name) / Defs.match(glob)    items by name, name@0xADDRESS or glob; Defs.ambiguous(hits)
  Defs.raws(item, data) / Defs.values(item, data)   stored integers / physical values, row by row
  Defs.encode(item, value, data)        physical value -> the nearest stored integer
  Defs.axis(item, "x") -> AxisView      name, unit and values of an axis (linked item, own bytes or labels)
  Defs.axis_users(item) / Defs.link_users(item) / Defs.overlaps(item)   who else a change reaches
  Defs.misplaced(item) -> Item          the item to use when the definition gives this one a wrong address
  checksums(image) -> list[Checksum]    stored and calculated
  fix_checksums(data, image) -> list    corrects the calibration sums in a bytearray, in the right order

Names: titles are reduced to the item name (bare_name): the MS42 definition appends ' [No Translation]'
to some and has stray spaces in others. A name used for different items is ambiguous and never resolved
silently; the same item listed twice is one item.

How a value is stored (checked by decoding the community's stock images):
  * address = BASEOFFSET + mmedaddress. A 512K definition has the calibration start as base (0x70000 on
    MS43, 0x48000 on MS42), a 64K / 32K definition has 0.
  * byte order: item flag 0x02 = least significant byte first, else the file's DEFAULTS lsbfirst. The
    CPU data is little-endian; the stock MS43 definitions say so per item only. Flag 0x01 = signed.
  * tables: rows are the y axis, columns the x axis, x runs fastest.
  * axes are mostly items of their own (embedinfo type 3, linkobjid), often shared by several maps.
  * equations may name the raw value X, x, X0, X000 ... and may use another item (VAR type="link").
    They are evaluated by the parser below, never by eval.
  * the unit of a one-column table is often written on its x axis; Item.unit() looks there.

Checksums (reproduced on the community's stock images: calibration CRC 38 of 39, all others in every image):
  * CRC-16, polynomial 0xA001 reflected, no final XOR. A descriptor holds the stored u16, a u8 count and,
    4 bytes in, that many inclusive (start, end) u32 pairs: MS43 calibration 0x73FE0, program 0x6FDE0; MS42
    calibration 0x4FEE0, program 0x50306. The seed is two ASCII bytes of an ID text: calibration start +
    0x0C, program through the pointer at 0x6ED42 (MS43) or at 0x50032 (MS42).
  * MS43 monitor sums: u32 at 0x72FFC (calibration) and 0x6FDAE (program) = 0xA5A5A5A5 + the 16-bit
    little-endian words of two ranges, end exclusive, modulo 2^32. The ranges are read from the tables at
    0x6FDCE (calibration) and 0x6FDBE (program). A 64K partial has no such table: the ranges of 430069 and
    MS43X001 are used, for other software the sum of a partial is not computed.
  * The calibration sum lies inside the calibration CRC range, so it is corrected first.
  * The boot CRC (0x3C24) is not computed: its seed is not known.
"""

from __future__ import annotations

import bisect
import fnmatch
import math
import re
import stat
import struct
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NoReturn, Optional, Sequence, Tuple

sys.dont_write_bytecode = True

MAX_XDF_BYTES = 64 * 2 ** 20
MAX_IMAGE_BYTES = 0x200000
MAX_CELLS = 0x10000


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


@dataclass
class Axis:
    units: str = ""
    count: int = 1
    linked: bool = False            # refers to another item (type 3 with an id)
    link: Optional[int] = None
    labels: Tuple[str, ...] = ()
    own: Optional["Item"] = None    # the axis has its own address and no link


@dataclass(eq=False)
class Item:
    name: str
    kind: str                       # table, constant, flag
    description: str = ""
    categories: Tuple[str, ...] = ()
    address: int = 0                # in the file the definition is made for
    size: int = 1                   # bytes of one value
    rows: int = 1
    cols: int = 1
    signed: bool = False
    little: bool = True
    equation: Optional[Equation] = None
    links: Dict[str, int] = field(default_factory=dict)     # variable name -> uniqueid
    units: str = ""
    low: Optional[float] = None     # range written in the definition
    high: Optional[float] = None
    x: Optional[Axis] = None
    y: Optional[Axis] = None
    mask: int = 0
    uid: Optional[int] = None
    row_step: int = 0               # byte distance; 0 = packed
    problem: str = ""               # why it cannot be decoded
    title: str = ""                 # as written in the definition, when name is a cleaned form of it

    @property
    def cells(self) -> int:
        return self.rows * self.cols

    @property
    def end(self) -> int:
        """First address after the item."""
        return self.address + (self.rows - 1) * self.stride + self.cols * self.size

    @property
    def stride(self) -> int:
        return self.row_step or self.cols * self.size

    @property
    def category(self) -> str:
        return " / ".join(self.categories) or "(no category)"

    @property
    def shape(self) -> str:
        return f"{self.rows}x{self.cols}"

    def unit(self) -> str:
        """The unit of the values: on z, or on the axis of the single column / row."""
        if clean_unit(self.units):
            return clean_unit(self.units)
        for axis, count in ((self.x, self.cols), (self.y, self.rows)):
            if axis and count == 1 and not axis.linked and clean_unit(axis.units):
                return clean_unit(axis.units)
        return ""

    def raw_range(self) -> Tuple[int, int]:
        bits = 8 * self.size
        return (-(1 << bits - 1), (1 << bits - 1) - 1) if self.signed else (0, (1 << bits) - 1)

    def offset(self, row: int, col: int) -> int:
        return self.address + row * self.stride + col * self.size

    def read(self, data: bytes, at: int) -> int:
        return int.from_bytes(data[at:at + self.size], "little" if self.little else "big", signed=self.signed)

    def pack(self, raw: int) -> bytes:
        return raw.to_bytes(self.size, "little" if self.little else "big", signed=self.signed)


def clean_unit(text: str) -> str:
    """'[mg/strk]' -> 'mg/strk' (the MS42 definition writes brackets). '-' means none, and so does a bare
    number: axis items carry their own length in this place."""
    t = (text or "").strip()
    t = t[1:-1].strip() if t.startswith("[") and t.endswith("]") else t
    return "" if t == "-" or integer(t) is not None else t


@dataclass
class AxisView:
    name: str                       # item name of a linked axis, "" otherwise
    unit: str
    values: List[Optional[float]]
    texts: List[str]
    note: str = ""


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


def bound(v: Optional[float]) -> str:
    """An end of a range that the definition may leave open."""
    return "none" if v is None else fmt(v)


def table_name(name: str) -> str:
    """'id_maf_tab__v_maf_1__v_maf_2' and 'id_maf_tab (MAF Hack 2048kg/h)' -> 'id_maf_tab': views of one table."""
    return re.split(r"__| \(", name.lower())[0]


def bare_name(title: str) -> str:
    """The item name in a title: 'k_dtc_cs [No Translation]' -> 'k_dtc_cs', 'c_vs _max_accin' ->
    'c_vs_max_accin'. Other additions stay, they tell items apart: 'id_maf_tab (MAF Hack 2048kg/h)'."""
    text = re.sub(r"\s*\[no translation\]\s*$", "", title, flags=re.IGNORECASE)
    return " ".join(re.sub(r"\s*_\s*", "_", text).split())


def merge_repeats(items: List[Item]) -> Tuple[List[Item], Dict[int, List[Item]]]:
    """(items without exact repeats, items by uniqueid). Some definitions list one item
    twice under one name: same address, layout and equation. That is one item with two ids. Items that
    share a name and differ in any of these stay apart and are ambiguous."""
    seen: Dict[Tuple, Item] = {}
    out: List[Item] = []
    uids: Dict[int, List[Item]] = {}
    for it in items:
        key = (it.name.lower(), it.kind, it.address, it.size, it.rows, it.cols, it.row_step, it.signed, it.little,
               it.equation.text if it.equation else "", it.mask, tuple(sorted(it.links.items())), it.problem)
        kept = seen.setdefault(key, it)
        if kept is it:
            out.append(it)
        if it.uid is not None and kept not in uids.setdefault(it.uid, []):
            uids[it.uid].append(kept)
    return out, uids


# Load thresholds that are the same in all 430069 and MS43X001 images, in mg/stk (tables: first cell)
# [bin: MS43_MS430069_*, MS43_MS43X001_*]. The extended load definition doubles the factor of each
# [xdf43ext: c_maf_dyw_dly, c_maf_ftl_max, c_maf_iga_pas, c_maf_lam_dly_p_max, c_maf_lam_dly_p_min,
# c_maf_min_vls_diag, ldp_maf__dly_cyl_lam, ldp_maf__vls_dif_val].
LOAD_MARKS = {"c_maf_dyw_dly": 97, "c_maf_ftl_max": 400, "c_maf_iga_pas": 20, "c_maf_lam_dly_p_max": 700,
              "c_maf_lam_dly_p_min": 30, "c_maf_min_vls_diag": 85, "ldp_maf__dly_cyl_lam": 80, "ldp_maf__vls_dif_val": 100}


class Defs:
    def __init__(self, path: Path, title: str, items: List[Item], base: int, notes: List[str]):
        self.path, self.title, self.base, self.notes = path, title, base, notes
        self.items, self.by_uid = merge_repeats(items)
        self.software = software_of_title(title)
        self.by_name: Dict[str, List[Item]] = {}
        for it in self.items:
            self.by_name.setdefault(it.name.lower(), []).append(it)
        self.top = max((it.end for it in items), default=0)
        self._encoders: Dict[Tuple[int, Tuple], Tuple[List[float], List[int]]] = {}
        self._axes: Optional[List[Tuple[Item, Item]]] = None

    # -- which file

    def fit(self, image: "Image") -> Tuple[Optional[bool], str]:
        """(fits, reason); None when the title names no software version, so only the size was compared.
        Size first: a definition for the other size reads the wrong bytes."""
        if not image.family:
            return False, "the file carries no MS42 or MS43 calibration ID"
        named = re.search(r"MS4[1-5]", self.title.upper())
        if named and named.group(0) != image.family:
            return False, f"the title {self.title!r} is for {named.group(0)}, the calibration ID says {image.software}"
        partial = LAYOUTS[image.family].size
        # one stray address in a definition for partials must not make it one for full files
        full = sum(i.end > partial for i in self.items) > 0.1 * len(self.items)
        if full != image.full:
            return False, (f"made for a {'512K full' if full else 'partial'} file, this is a "
                           f"{image.size_text} file")
        if self.top > len(image.data):
            return False, f"addresses run to 0x{self.top - 1:X}, past the end of the file"
        if not self.software:
            return None, f"the title {self.title!r} names no software version"
        if self.software != image.software:
            return False, f"made for {self.software}, the calibration ID says {image.software}"
        return True, f"{self.software}, {image.size_text}"

    def load_ratios(self, image: "Image") -> List[float]:
        """Load thresholds of the file divided by the value they have in every stock file; [] when the
        software or the definition has none to compare."""
        ratios = []
        for name, usual in LOAD_MARKS.items() if image.software in MS43_STOCK else ():
            item = self.only(name, len(image.data))
            if item:
                ratios.append((self.values(item, image.data)[0] or 0.0) / usual)
        return ratios

    def load_scale(self, image: "Image") -> str:
        """Why the load values look read with the wrong factor, or "". Normal and extended load 430069 share
        ID, item names and addresses, so only the values can tell them apart."""
        ratios = self.load_ratios(image)
        for factor, word, why in (
                (2.0, "twice", "the definition is for the extended load 430069 and this file is not, or the load values were "
                               "copied as bytes from software with the normal load scale"),
                (0.5, "half", "this file is an extended load 430069 and needs the ExtendedLoad definition, or its load values "
                              "were halved on purpose")):
            n = sum(abs(r / factor - 1) < 0.03 for r in ratios)
            if n >= 4 and n >= len(ratios) - 1:
                return f"{n} of {len(ratios)} load thresholds read {word} the value every stock file has: {why}"
        return ""

    # -- lookup

    def only(self, name: str, size: int) -> Optional[Item]:
        """The item of this name, if there is exactly one and a file of this size holds it."""
        hits = self.find(name)
        return hits[0] if len(hits) == 1 and not hits[0].problem and hits[0].end <= size else None

    def find(self, name: str) -> List[Item]:
        """All items of a name (any case; the title as written works too). More than one hit means the
        name is ambiguous: name@0xADDRESS picks one."""
        hits = self.by_name.get(bare_name(name).lower(), [])
        text, _, at = name.rpartition("@")
        if not hits and text:
            hits = [i for i in self.by_name.get(bare_name(text).lower(), []) if i.address == integer(at)]
        return hits

    def unknown(self, name: str) -> str:
        """The message for a name that find() does not know."""
        text, _, at = name.rpartition("@")
        same = self.by_name.get(bare_name(text).lower(), [])
        if same and integer(at) is not None:
            return (f"{name}: {same[0].name} is at {', '.join(f'0x{i.address:X}' for i in same)} in this definition, not at "
                    f"{at}")
        near = [self.label(i) for i in self.items if name.strip().lower() in i.name.lower()][:6]
        return f"{name}: no item of this name in {self.path.name}" + (f"; similar: {', '.join(near)}" if near else "")

    def ambiguous(self, hits: Sequence[Item]) -> str:
        """'' for one item, else the message naming the addresses."""
        if len(hits) < 2:
            return ""
        return (f"{hits[0].name}: ambiguous, {len(hits)} different items of this name: "
                + ", ".join(f"{self.label(i)} ({i.category})" for i in hits) + ". Give the name with its address")

    def match(self, pattern: str) -> List[Item]:
        hits = self.find(pattern)
        if hits:
            return hits
        if not re.search(r"[*?\[]", pattern):
            return []
        return [i for i in self.items if fnmatch.fnmatchcase(i.name.lower(), pattern.strip().lower())]

    def label(self, item: Item) -> str:
        return item.name if len(self.by_name[item.name.lower()]) == 1 else f"{item.name}@0x{item.address:X}"

    def linked(self, uid: Optional[int], count: Optional[int] = None) -> Optional[Item]:
        """The item with a uniqueid. Some definitions use an id twice: for an axis the item with the
        right number of values wins, and an undecided case gives None."""
        hits = self.by_uid.get(uid, []) if uid is not None else []
        if len(hits) > 1 and count is not None:
            hits = [h for h in hits if h.cells == count]
        return hits[0] if len(hits) == 1 else None

    def axis_item(self, axis: Optional[Axis]) -> Optional[Item]:
        return self.linked(axis.link, axis.count) if axis and axis.linked else None

    def axis_source(self, axis: Optional[Axis]) -> Optional[Item]:
        """What holds the points of an axis: the linked item or the axis' own bytes. None: only labels."""
        return None if axis is None else self.axis_item(axis) if axis.linked else axis.own

    def axis_users(self, item: Item, shared: bool = True) -> List[Item]:
        """Maps whose x or y axis is this item; with shared also those whose axis lies on its bytes under
        another name."""
        if self._axes is None:
            self._axes = [(i, s) for i in self.items for a in (i.x, i.y) if a
                          for s in [self.axis_source(a)] if s]
        start, end = item.address, item.end
        users = [i for i, s in self._axes if s is item or (shared and s.address < end and start < s.end)]
        return list(dict.fromkeys(users))

    def link_users(self, item: Item) -> List[Item]:
        """Items whose equation uses the value of this item."""
        return [i for i in self.items if any(self.linked(u) is item for u in i.links.values())]

    def overlaps(self, item: Item) -> List[Item]:
        return [i for i in self.items if i is not item and i.address < item.end and item.address < i.end]

    def misplaced(self, item: Item) -> Optional[Item]:
        """The item to use instead of one whose address in the definition belongs to another table:
        id_saf_tab__v_saf of 430069 lies on id_maf_tab, its other view id_saf_tab__v_saf_1__v_saf_2 on the
        right place [xdf43: id_saf_tab__v_saf, id_saf_tab__v_saf_1__v_saf_2, id_maf_tab__v_maf]."""
        table = table_name(item.name)
        if table.startswith("ldp"):         # several axes share this part of the name
            return None
        there = [i for i in self.overlaps(item) if i.address == item.address and i.cells * i.size == item.cells * item.size]
        if not there or any(table_name(i.name) == table for i in there):
            return None
        return next((i for i in self.items if table_name(i.name) == table and i.address != item.address
                     and i.cells * i.size == item.cells * item.size), None)

    # -- values

    def raws(self, item: Item, data: bytes) -> List[int]:
        if item.problem:
            raise DefsError(f"{item.name}: {item.problem}")
        if item.end > len(data) or item.address < 0:
            raise DefsError(f"{item.name}: address 0x{item.address:X} lies outside the file")
        return [item.read(data, item.offset(r, c)) for r in range(item.rows) for c in range(item.cols)]

    def _variables(self, item: Item, data: bytes, seen: Tuple[int, ...] = ()) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for name, uid in item.links.items():
            other = self.linked(uid)
            if other is None or uid in seen or len(seen) > 4:
                raise EquationError(f"linked item 0x{uid:X} for {name} not found")
            out[name] = self.physical(other, self.raws(other, data)[0], data, seen + (uid,))
        return out

    def physical(self, item: Item, raw: int, data: bytes, seen: Tuple[int, ...] = ()) -> float:
        """Physical value of one stored integer. EquationError when the equation has none."""
        if item.kind == "flag":
            return 1.0 if raw & item.mask else 0.0
        return self._bound(item, data, seen)(raw)

    def _bound(self, item: Item, data: bytes, seen: Tuple[int, ...] = ()) -> Callable[[int], float]:
        eq = item.equation
        extra = self._variables(item, data, seen)
        raw_names = eq.names - set(extra)
        return lambda raw: eq({**dict.fromkeys(raw_names, float(raw)), **extra})

    def values(self, item: Item, data: bytes) -> List[Optional[float]]:
        """Physical values row by row; None where the equation has no value (50/X at 0)."""
        raws = self.raws(item, data)
        if item.kind == "flag":
            return [self.physical(item, r, data) for r in raws]
        try:
            f = self._bound(item, data)
        except EquationError:
            return [None] * len(raws)
        out: List[Optional[float]] = []
        for r in raws:
            try:
                out.append(f(r))
            except EquationError:
                out.append(None)
        return out

    def step(self, item: Item, data: bytes, raw: Optional[int] = None) -> Optional[float]:
        """Physical distance to the next stored value, at raw (default: the middle of the range)."""
        if item.kind == "flag":
            return 1.0
        lo, hi = item.raw_range()
        r = (lo + hi) // 2 if raw is None else min(max(raw, lo), hi - 1)
        try:
            return abs(self.physical(item, r + 1, data) - self.physical(item, r, data))
        except EquationError:
            return None

    def decimals(self, item: Item, data: bytes) -> int:
        return decimals_for(self.step(item, data) or 0.0)

    def storage_range(self, item: Item, data: bytes) -> Optional[Tuple[float, float]]:
        """(lowest, highest) physical value the bytes can hold."""
        if item.kind == "flag":
            return 0.0, 1.0
        ends = []
        lo, hi = item.raw_range()
        for r in (lo, hi, lo + 1, hi - 1):      # 50/X has no value at 0: its neighbour stands in
            try:
                ends.append(self.physical(item, r, data))
            except EquationError:
                continue
        return (min(ends), max(ends)) if ends else None

    def declared_range(self, item: Item, data: bytes) -> Tuple[Optional[float], Optional[float], str]:
        """(low, high, note) as written in the definition. Bounds the current values already break are
        not trusted: the MS42 definition gives 255 as maximum of limiters stored as 32*X."""
        low, high = item.low, item.high
        if low is None and high is None:
            return None, None, ""
        now = [v for v in self.values(item, data) if v is not None]
        slack = (self.step(item, data) or 0.0) / 2 + 1e-9
        if (low is not None and high is not None and low >= high) or \
                any((low is not None and v < low - slack) or (high is not None and v > high + slack) for v in now):
            return None, None, (f"range {bound(low)} .. {bound(high)} of the definition ignored: the file's own values "
                                f"lie outside it")
        return low, high, ""

    def linear(self, item: Item, data: bytes) -> Optional[Tuple[float, float]]:
        """(slope, offset) of a linear equation, else None."""
        f = self._bound(item, data)
        lo, hi = item.raw_range()
        try:
            y0, y1, ym, yh = f(0), f(1), f(hi // 2), f(hi)
        except EquationError:
            return None
        slope = (yh - y0) / hi
        tol = 1e-9 * max(1.0, abs(y0), abs(yh))
        ok = slope and abs(y0 + slope - y1) <= tol and abs(y0 + slope * (hi // 2) - ym) <= tol
        return (slope, y0) if ok else None

    def encode(self, item: Item, value: float, data: bytes) -> int:
        """The stored integer nearest to a physical value. ToolError when the storage cannot hold it."""
        if item.kind == "flag":
            die(f"{item.name}: a flag; use set_flag")
        lo, hi = item.raw_range()
        try:
            linear = self.linear(item, data)
        except EquationError as e:
            die(f"{item.name}: {e}")
        if linear:
            ideal = (value - linear[1]) / linear[0]
            raw = math.floor(ideal + 0.5) if abs(ideal) < 1e18 else hi + 1
            if not lo <= raw <= hi:
                r = self.storage_range(item, data)
                die(f"{item.name}: {value:.10g} is outside what the bytes can hold ({fmt(r[0])} .. {fmt(r[1])})")
            return raw
        if item.size > 2:
            die(f"{item.name}: equation {item.equation.text!r} is not linear; a {item.size}-byte value cannot be set")
        ys, raws = self._inverse(item, data)
        if not ys:
            die(f"{item.name}: equation {item.equation.text!r} gives no values")
        i = bisect.bisect_left(ys, value)
        near = [k for k in (i - 1, i) if 0 <= k < len(ys)]
        best = min(near, key=lambda k: abs(ys[k] - value))
        if (value < ys[0] or value > ys[-1]) and abs(ys[best] - value) > 1e-6 * max(1.0, abs(value)):
            die(f"{item.name}: {value:.10g} is outside what the bytes can hold ({fmt(ys[0])} .. {fmt(ys[-1])})")
        return raws[best]

    def _inverse(self, item: Item, data: bytes) -> Tuple[List[float], List[int]]:
        key = (id(item), tuple(sorted(self._variables(item, data).items())))
        if key not in self._encoders:
            f, pairs = self._bound(item, data), []
            for r in range(item.raw_range()[0], item.raw_range()[1] + 1):
                try:
                    pairs.append((f(r), r))
                except EquationError:
                    continue
            pairs.sort()
            self._encoders[key] = ([p[0] for p in pairs], [p[1] for p in pairs])
        return self._encoders[key]

    def axis(self, item: Item, which: str, data: bytes) -> Optional[AxisView]:
        """The axis as shown: the linked item's values, the axis' own bytes, or its labels."""
        a = item.x if which == "x" else item.y
        count = item.cols if which == "x" else item.rows
        if a is None:
            return None
        unit = clean_unit(a.units)
        source = self.axis_source(a)
        if source is not None:
            try:
                values = self.values(source, data)
                d = self.decimals(source, data)
            except DefsError as e:
                return AxisView("", unit, [None] * count, ["?"] * count, str(e))
            note = "" if len(values) == count else f"axis has {len(values)} values for {count}"
            values = (values + [None] * count)[:count]
            return AxisView(source.name if a.linked else "", unit or source.unit(), values,
                            [fmt(v, d) for v in values], note)
        note = f"linked item 0x{a.link:X} not found" if a.linked and a.link is not None else ""
        labels = (list(a.labels) + [""] * count)[:count]
        nums = [real(t) for t in labels]
        return AxisView("", unit, nums, [t or str(i) for i, t in enumerate(labels)], note)

    def coverage(self, size: int) -> bytearray:
        """One byte per file byte: the bits that a readable item shows. A flag shows its own bit only."""
        cover = bytearray(size)
        for it in self.items:
            if it.problem or it.end > size:
                continue
            if it.kind == "flag":
                for k, bits in enumerate(it.mask.to_bytes(it.size, "little" if it.little else "big")):
                    cover[it.address + k] |= bits
                continue
            for r in range(it.rows):
                a = it.offset(r, 0)
                cover[a:a + it.cols * it.size] = b"\xFF" * (it.cols * it.size)
        return cover


# --------------------------------------------------------------------------- XDF


def software_of_title(title: str) -> str:
    """'MS430069' -> '430069', 'MS43X001' -> '43X001', 'Siemens MS42 01100C6' -> '0110C6'."""
    t = title.upper()
    m = re.search(r"(?<!\d)43(?:X\d{3}|0\d{3})", t)
    if m:
        return m.group(0)
    m = re.search(r"(?<!\d)0110{1,2}([0-9A-F]{2})(?![0-9A-F])", t)    # the MS42 file is titled 01100C6
    return f"0110{m.group(1)}" if m else ""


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


def parse_xml(raw: bytes, label: str) -> ET.Element:
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    if raw[:2] == b"PK":
        raise DefsError(f"{label}: a zip archive; unpack the .xdf first")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", "replace")
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise DefsError(f"{label}: DTDs are not accepted")
    if not text.lstrip().startswith("<"):
        raise DefsError(f"{label}: not XML (a binary or encrypted definition cannot be read)")
    text = drop_declaration(text)
    try:
        return ET.fromstring(text.strip())
    except ET.ParseError as e:
        raise DefsError(f"{label}: not well-formed XML ({e})") from e
    except (RecursionError, ValueError) as e:
        raise DefsError(f"{label}: cannot be parsed ({type(e).__name__})") from e


def _data(item: Item, node: Optional[ET.Element], base: int, little: bool, signed: bool) -> None:
    """Fill address, size and layout from an EMBEDDEDDATA element."""
    if node is None or integer(node.get("mmedaddress")) is None:
        item.problem = "the definition gives no address"
        return
    flags = integer(node.get("mmedtypeflags"), 0)
    bits = integer(node.get("mmedelementsizebits"), 8)
    item.address = base + integer(node.get("mmedaddress"))
    item.size = bits // 8
    item.rows = integer(node.get("mmedrowcount"), 1) or 1
    item.cols = integer(node.get("mmedcolcount"), 1) or 1
    item.signed = bool(flags & 1) or signed
    item.little = bool(flags & 2) or little
    if bits not in (8, 16, 32):
        item.size, item.problem = 1, f"{bits}-bit values are not supported"
    elif flags & ~3:
        item.problem = f"type flags 0x{flags:X} (float or column order) are not supported"
    elif item.rows < 1 or item.cols < 1 or item.cells > MAX_CELLS:
        item.problem = f"unusable size {item.rows}x{item.cols}"
        item.rows = item.cols = 1
    elif item.address < 0:
        item.problem = f"negative address {item.address}"
        item.address = 0
    major, minor = integer(node.get("mmedmajorstridebits"), 0), integer(node.get("mmedminorstridebits"), 0)
    if minor not in (0, bits) or major < 0 or major % 8 or (major and major < bits * item.cols):
        item.problem = item.problem or f"stride {major}/{minor} bits is not supported"
    elif major and item.rows > 1:
        item.row_step = major // 8


def _equation(item: Item, node: Optional[ET.Element]) -> None:
    text = node.get("equation") if node is not None else "X"
    try:
        item.equation = Equation(text)
    except EquationError as e:
        item.problem = item.problem or str(e)
        item.equation = Equation("X")
        return
    for var in node.findall("VAR") if node is not None else ():
        if var.get("type") == "link":
            uid = integer(var.get("linkid"))
            if uid is None or not var.get("id"):
                item.problem = item.problem or "a linked variable without id"
            else:
                item.links[var.get("id")] = uid
    names = item.equation.names - set(item.links)
    if len(names) > 1 or any(not re.fullmatch(r"[Xx]0*", n) for n in names):
        item.problem = item.problem or f"unknown variables in {item.equation.text!r}"


def _axis(node: ET.Element, base: int, little: bool, signed: bool) -> Axis:
    axis = Axis(units=(node.findtext("units") or "").strip(), count=integer(node.findtext("indexcount"), 1) or 1,
                labels=tuple((x.get("value") or "").strip() for x in node.findall("LABEL")))
    info, data = node.find("embedinfo"), node.find("EMBEDDEDDATA")
    if info is not None and info.get("type") == "3":
        axis.linked, axis.link = info.get("linkobjid") is not None, integer(info.get("linkobjid"))
    if not axis.linked and data is not None and data.get("mmedaddress") is not None and info is not None:
        own = Item("", "table")
        _data(own, data, base, little, signed)
        own.rows, own.cols, own.row_step = (axis.count, 1, 0) if axis.count <= MAX_CELLS else (1, 1, 0)
        _equation(own, node.find("MATH"))
        axis.own = None if own.problem and "stride" not in own.problem else own
        if axis.own:
            axis.own.problem = ""       # an axis' row stride says nothing about a one-dimensional list
    return axis


def load_xdf(path, software: str = "") -> Defs:
    """software: the version the user states (--xdf-is); it must not contradict the title."""
    d = defs_from_bytes(read_file(path, MAX_XDF_BYTES, "an XDF definition"), path)
    if software:
        want = software_of_title(software)
        if not want:
            raise DefsError(f"--xdf-is {software}: not a version such as 430069, 43X001, 0110C6")
        if d.software and d.software != want:
            raise DefsError(f"{path}: its title says {d.software}, --xdf-is says {want}")
        d.software = want
    return d


def weights(axis: Sequence[float], v: float) -> List[Tuple[int, float]]:
    """Linear interpolation weights, clamped at the ends as the ECU's table lookup does."""
    if v <= axis[0] or len(axis) == 1:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    i = bisect.bisect_right(axis, v)
    f = (v - axis[i - 1]) / (axis[i] - axis[i - 1])
    return [(k, w) for k, w in ((i - 1, 1 - f), (i, f)) if w > 0]


def defs_from_bytes(raw: bytes, path) -> Defs:
    label = str(path)
    root = parse_xml(raw, label)
    if root.tag != "XDFFORMAT":
        what = {"ADXFORMAT": "a TunerPro log definition (ADX)", "roms": "a RomRaider definition"}.get(root.tag)
        raise DefsError(f"{label}: {what or f'root element {root.tag!r}'}, not a TunerPro XDF")
    head = root.find("XDFHEADER")
    if head is None:
        raise DefsError(f"{label}: no XDFHEADER element")
    offset, defaults = head.find("BASEOFFSET"), head.find("DEFAULTS")
    base = 0
    if offset is not None:
        base = integer(offset.get("offset"), 0) * (-1 if offset.get("subtract") == "1" else 1)
    little = defaults is not None and defaults.get("lsbfirst") == "1"
    signed = defaults is not None and defaults.get("signed") == "1"
    names = {integer(c.get("index")): (c.get("name") or "").strip() for c in head.findall("CATEGORY")}
    items: List[Item] = []
    for node in root:
        kind = {"XDFTABLE": "table", "XDFCONSTANT": "constant", "XDFFLAG": "flag"}.get(node.tag)
        if not kind:
            continue
        axes = {a.get("id"): a for a in node.findall("XDFAXIS")}
        z = axes.get("z") if kind == "table" else node
        title = node.findtext("title") or ""
        item = Item(bare_name(title) or f"(untitled {node.get('uniqueid')})", kind,
                    " ".join((node.findtext("description") or "").split()), uid=integer(node.get("uniqueid")))
        item.title = title if title != item.name else ""
        # CATEGORYMEM counts from 1, CATEGORY index from 0
        item.categories = tuple(names[n] for n in (integer(c.get("category"), 0) - 1 for c in
                                                   node.findall("CATEGORYMEM")) if names.get(n))
        if z is None:
            item.problem, item.equation = "table without a z axis", Equation("X")
            items.append(item)
            continue
        _data(item, z.find("EMBEDDEDDATA"), base, little, signed)
        _equation(item, z.find("MATH"))
        item.units = (z.findtext("units") or "").strip()
        item.low = real(z.findtext("min") if kind == "table" else z.findtext("rangelow"))
        item.high = real(z.findtext("max") if kind == "table" else z.findtext("rangehigh"))
        if kind == "flag":
            item.mask = integer(node.findtext("mask"), 0)
            if not 0 < item.mask < 1 << 8 * item.size:
                item.problem = item.problem or f"flag without a mask that fits {8 * item.size} bits"
        for key in ("x", "y"):
            if key in axes:
                setattr(item, key, _axis(axes[key], base, little, signed))
        items.append(item)
    title = " ".join((head.findtext("deftitle") or "").split())
    if not items:
        raise DefsError(f"{label}: holds no tables or constants")
    notes = []
    patches = len(root.findall("XDFPATCH"))
    if patches:
        notes.append(f"{patches} patches in this definition are not read; this tool handles tables, constants and flags")
    if len(items) == sum(bool(i.problem) for i in items):
        raise DefsError(f"{label}: no item could be read (first problem: {items[0].problem})")
    return Defs(Path(path), title, items, base, notes)


# --------------------------------------------------------------------------- images


@dataclass(frozen=True)
class Layout:
    family: str
    start: int                      # calibration area in a 512K image
    size: int
    cal_crc: int                    # addresses in a 512K image
    prog_crc: int
    prog_seed: int                  # address of the seed, or of the pointer to it
    prog_seed_pointer: bool
    prog_id: int                    # software version text


LAYOUTS = {
    "MS43": Layout("MS43", 0x70000, 0x10000, 0x73FE0, 0x6FDE0, 0x6ED42, True, 0x6FFBA),
    "MS42": Layout("MS42", 0x48000, 0x8000, 0x4FEE0, 0x50306, 0x50032, False, 0x50036),
}
FULL = 0x80000
CAL_ID = 8                          # calibration ID text, from the start of the calibration
CAL_SEED = 0x0C
SUM_SEED = 0xA5A5A5A5
CAL_SUM, PROG_SUM = 0x72FFC, 0x6FDAE
CAL_SUM_TABLE, PROG_SUM_TABLE = 0x6FDCE, 0x6FDBE
CAL_SUM_RANGES = ((0x712C6, 0x71316), (0x7EB94, 0x7EE16))   # 430069 and MS43X001, end exclusive
VERIFIED = ("430069", "43X001", "0110C6")                   # software whose stock images were checked
MS43_STOCK = ("430069", "43X001")                           # the MS43 software among them
CAL_SUM_SWITCH = 0x70E07                                    # lc_swi_cal_mon_cks, 165 = off
CAL_CRC_BYPASS = ((0x6FFB0, b"\xA8"), (0x63595, b"\x94"), (0x73FFE, b"\xFF\xFF"))    # 430069, all three needed
ID_RX = {"MS43": re.compile(rb"43[0X]\d{3}\d\d"), "MS42": re.compile(rb"0110[0-9A-F]{2}\d\d")}


@dataclass
class Image:
    path: Path
    data: bytes
    family: str = ""                # MS42, MS43 or "" (unknown)
    calibration_id: str = ""        # '43006901'
    software: str = ""              # '430069', '43X001', '0110C6'
    program_software: str = ""      # of the program area, full files only
    dataset: str = ""               # the eight characters before the calibration ID

    @property
    def full(self) -> bool:
        return len(self.data) == FULL

    @property
    def layout(self) -> Layout:
        return LAYOUTS[self.family]

    @property
    def shift(self) -> int:
        """Subtract from a 512K address to get the position in this file."""
        return 0 if self.full else self.layout.start

    @property
    def size_text(self) -> str:
        return "512K full" if self.full else f"{len(self.data) // 1024}K partial"

    @property
    def cal_area(self) -> Tuple[int, int]:
        start = self.layout.start - self.shift
        return start, start + self.layout.size


def _text(raw: bytes) -> str:
    return "".join(chr(b) if 32 <= b < 127 else "." for b in raw)


def image_from_bytes(data: bytes, path) -> Image:
    img = Image(Path(path), data)
    for family, lay in LAYOUTS.items():
        start = {FULL: lay.start, lay.size: 0}.get(len(data))
        if start is None:
            continue
        text = data[start + CAL_ID:start + CAL_ID + 8]
        if ID_RX[family].fullmatch(text):
            img.family, img.calibration_id = family, text.decode("ascii")
            img.software = img.calibration_id[:6]
            img.dataset = _text(data[start:start + CAL_ID])
            if len(data) == FULL:
                prog = data[lay.prog_id:lay.prog_id + 6]
                img.program_software = prog.decode("ascii") if ID_RX[family].fullmatch(prog + b"00") else ""
            break
    return img


def open_image(path) -> Image:
    return image_from_bytes(read_file(path, MAX_IMAGE_BYTES, "a flash image"), path)


def need_family(img: Image) -> None:
    if not img.family:
        die(f"{img.path}: {len(img.data)} bytes, no MS42 or MS43 calibration ID at the expected place. Readable are "
            f"512K full files of both, 64K MS43 partials and 32K MS42 partials")


# --------------------------------------------------------------------------- checksums


def _crc_table() -> Tuple[int, ...]:
    out = []
    for n in range(256):
        for _ in range(8):
            n = (n >> 1) ^ (0xA001 if n & 1 else 0)
        out.append(n)
    return tuple(out)


CRC_TABLE = _crc_table()


def crc16(data: Iterable[int], crc: int) -> int:
    table = CRC_TABLE
    for b in data:
        crc = (crc >> 8) ^ table[(crc ^ b) & 0xFF]
    return crc


@dataclass
class Checksum:
    name: str
    kind: str                       # crc16, sum32
    area: str                       # calibration, program
    at: int                         # position in the file
    stored: Optional[int] = None
    calculated: Optional[int] = None
    ranges: Tuple[Tuple[int, int], ...] = ()    # file positions, end exclusive
    why: str = ""                   # why it was not calculated

    @property
    def size(self) -> int:
        return 2 if self.kind == "crc16" else 4

    @property
    def ok(self) -> Optional[bool]:
        return None if self.calculated is None else self.calculated == self.stored


def _pairs(data: bytes, at: int, count: int) -> List[Tuple[int, int]]:
    if at < 0 or at + 8 * count > len(data):
        return []
    return [tuple(v & 0x7FFFF for v in struct.unpack_from("<II", data, at + 8 * i)) for i in range(count)]


def _crc(img: Image, data: bytes, area: str) -> Checksum:
    lay, shift = img.layout, img.shift
    at = (lay.cal_crc if area == "calibration" else lay.prog_crc) - shift
    c = Checksum(f"{area} CRC-16", "crc16", area, at)
    if area == "program" and not img.full:
        c.why = "a partial file holds no program area"
        return c
    c.stored = struct.unpack_from("<H", data, at)[0]
    count = data[at + 2]
    ranges = [(a - shift, b - shift + 1) for a, b in _pairs(data, at + 4, count)] if 1 <= count <= 16 else []
    if not ranges or any(a < 0 or a >= b or b > len(data) for a, b in ranges):
        c.why = f"no usable range list at 0x{at:X}"
        return c
    if area == "calibration":
        seed_at = lay.start - shift + CAL_SEED
    elif lay.prog_seed_pointer:
        seed_at = struct.unpack_from("<I", data, lay.prog_seed)[0] & 0x7FFFF
    else:
        seed_at = lay.prog_seed
    seed = data[seed_at:seed_at + 2]
    if len(seed) < 2 or not all(48 <= b < 91 for b in seed):
        c.why = f"no ID text at 0x{seed_at:X} to start from"
        return c
    c.ranges = tuple(ranges)
    crc = struct.unpack("<H", seed)[0]
    for a, b in ranges:
        crc = crc16(data[a:b], crc)
    c.calculated = crc
    return c


def _sum(img: Image, data: bytes, area: str) -> Checksum:
    cal = area == "calibration"
    at = (CAL_SUM if cal else PROG_SUM) - img.shift
    c = Checksum(f"{area} monitor sum", "sum32", area, at)
    if not cal and not img.full:
        c.why = "a partial file holds no program area"
        return c
    c.stored = struct.unpack_from("<I", data, at)[0]
    if img.full:
        ranges = _pairs(data, CAL_SUM_TABLE if cal else PROG_SUM_TABLE, 2)
        where = (0x70000, 0x80000) if cal else (0x10000, 0x70000)
        if any(a >= b or (b - a) % 2 or a < where[0] or b > where[1] for a, b in ranges):
            c.why = f"no usable range table at 0x{CAL_SUM_TABLE if cal else PROG_SUM_TABLE:X}"
            return c
    elif img.software in MS43_STOCK:
        ranges = [(a - img.shift, b - img.shift) for a, b in CAL_SUM_RANGES]
    else:
        c.why = f"the range table is in the program area, and the ranges of {img.software} are not known"
        return c
    c.ranges = tuple(ranges)
    total = SUM_SEED
    for a, b in ranges:
        total += sum(struct.unpack_from(f"<{(b - a) // 2}H", data, a))
    c.calculated = total & 0xFFFFFFFF
    return c


def checksums(img: Image, data: Optional[bytes] = None, areas: Sequence[str] = ("calibration", "program")) \
        -> List[Checksum]:
    """The checksums of a file in the order they must be corrected (sums before the CRC over them)."""
    data = img.data if data is None else data
    out = []
    for area in areas:
        if img.family == "MS43":
            out.append(_sum(img, data, area))
        out.append(_crc(img, data, area))
    return out


def switched_off(img: Image, c: Checksum) -> str:
    """What in this file stops the ECU from checking this sum, "" if nothing known does."""
    if c.area != "calibration":
        return ""
    if c.kind == "sum32":
        off = img.software in MS43_STOCK and img.data[CAL_SUM_SWITCH - img.shift] == 165
        return "lc_swi_cal_mon_cks = 165" if off else ""
    off = img.full and img.software == img.program_software == "430069" \
        and all(img.data[at:at + len(raw)] == raw for at, raw in CAL_CRC_BYPASS)
    return "Checksum Bypass patch, bytes at " + ", ".join(f"0x{at:X}" for at, _ in CAL_CRC_BYPASS) if off else ""


def trusted(img: Image, before: Checksum) -> bool:
    """May this checksum be written? Yes when the rule is verified for the software, or when it already
    reproduced the value stored in the untouched file."""
    return before.calculated is not None and (img.software in VERIFIED or bool(before.ok))


def fix_checksums(data: bytearray, img: Image) -> List[Tuple[Checksum, Optional[int], str]]:
    """Correct the calibration sum, then the calibration CRC, in data (a changed copy of img.data).
    Returns (state in data before, new value or None, why it was not written)."""
    out: List[Tuple[Checksum, Optional[int], str]] = []
    original = {c.name: c for c in checksums(img, areas=("calibration",))}
    for name, was in original.items():
        now = next(c for c in checksums(img, bytes(data), ("calibration",)) if c.name == name)
        if not trusted(img, was) or now.calculated is None:
            why = now.why or (f"not verified for {img.software}: the calculation does not reproduce the value stored "
                              f"in the input file")
            out.append((now, None, why))
            continue
        data[now.at:now.at + now.size] = now.calculated.to_bytes(now.size, "little")
        out.append((now, now.calculated, ""))
    return out
