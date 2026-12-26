#!/usr/bin/env python3
"""Definitions and flash images of Siemens MS45.0 and MS45.1: loading, decoding, encoding, checksums.

A library for ms45_bin.py and ms45_log.py. Python 3.9+, standard library only, no network, no ECU access.

  open_image(path) -> Image             a 1,048,576-byte flash file or a 118,784-byte partial (the calibration)
  load_defs(path, image) -> Defs        TunerPro XDF or RomRaider XML, moved to the addresses of this image
  load_defs(path, family="4560BN00")    the same without an image; a RomRaider file holds several families
  Defs.fit() -> (ok, reason)            does the definition belong to the image (None = cannot tell)
  Defs.find(name) / Defs.match(glob)    items by name, by symbol, as name@0xADDRESS or glob; "TABLE.x" is its x axis
  Defs.raws(item, data) / Defs.values(item, data)   stored integers / physical values, row by row
  Defs.encode(item, value)              physical value -> the nearest stored integer
  Defs.axis(item, "x", data) -> AxisView   unit and values of an axis (own bytes or typed labels)
  Defs.axis_users(item) / Defs.overlaps(item)       who else a change reaches
  checksums(image) -> list[Checksum]    stored and calculated
  fix_checksums(data, image) -> list    corrects the calibration sums in a bytearray, in the right order
  signature(data, image) -> Signature   the RSA signature, checked with the public key
  program_crc(image, mpc) -> Checksum   does a flash file belong to an MPC555 file

One model for both kinds of definition. Item.name is the title in the file. Item.symbol is the name that an XDF uses:
in an XDF both are the same, a RomRaider file writes it into the description of most tables. find() takes either.

How a value is stored (checked by decoding 39 images of 4560BO00 and 33 of 4570LO00):
  * the CPU data is big-endian. The XDF headers say lsbfirst=1 and are wrong, so the header is not used: the order
    is the one in which the axes of the definition rise or fall throughout (92 to 94 % of them against about 30 %).
  * the calibration is 0x40000-0x5CFFF of the flash file and all of a partial. Item addresses follow the image: any
    mix of full and partial definition and image works.
  * tables: rows are the y axis, columns the x axis, x runs fastest.
  * axes have an address and no name or id. Tables that name the same address share the axis: one Item of kind
    "axis" stands for it, found as TABLE.x or TABLE.y of any of its users.
  * equations are evaluated by the parser below, never by eval.

Length field: the byte or word before an axis holds its number of points, in all 72 images of 4560BO00 and 4570LO00.
Generator maps (KF...) hold both counts before their y axis, the x axis follows it. So the images themselves show
whether a definition fits, how wide an axis is, and that an address without such a number is wrong. It proves that an
axis of n points stands there, not that it is the axis of this table: RomRaider gives several tables the axis of
another table with as many points. Those are listed in MISPLACED.

Faults of the published definitions that are found and handled here:
  * one-byte axes with the factor of the two-byte items of the same quantity read 257 times too small (65535 / 255):
    every image has load axes that end at 0.3 .. 2.4 mg/stk. They get the right factor; Item.note says what the
    definition shows instead. The length fields prove that they are one byte wide. One two-byte voltage axis
    (ip_td_mpl.x) has the opposite fault.
  * RomRaider: tables and axes at a wrong address (MISPLACED) are read and edited at the right one, with a note.
  * a value of two or four bytes at an odd address, which no item of the XDFs has: Item.fault. Two tables that overlap in
    part: Item.doubt.
  * RomRaider lists id_maf_tab twice. The symbol always means raw / 64, the scale of a stock program; the other view
    is found under its own title only.
  * what the published definitions disagree about and nothing here settles: Item.doubt (c_ti_min, c_toil_min_ect ...).
  * an axis without its length field has a wrong address (ip_tq_lim_at.x and a few more): Item.fault, not used.
  * the full and the partial block of a RomRaider file name different places for a few items: Item.fault, unless a
    length field decides. Partial addresses inside a full block are moved.
  * a fault record is 12 bytes of codes, 4 of .envd, 1 of .c_err_clas and a filler byte. Where .dtc[0] does not end
    at .envd, its address is wrong (rly_accout, ecf_el, tecu, ecu_ram: 8 bytes late). It is moved to the right place,
    Item.fault says so, and encode refuses it.
  * factors are printed with six decimals, 0.000015 for 1/65535: Item.rounded is the possible error. Below 0.0000005
    nothing is left (0.000000): only the raw number and ratios mean something. For quantities without a unit 0.000015
    is 1/65536 and 0.000031 is 1/32768 (0.0031 of a percentage 100/32768): the stock numbers are round only with these
    (0.950, 0.800, 1.000).

Checksums, offsets from the start of the calibration (reproduced on the distinct production images that were read):
  * monitoring sum: 0x0123456789ABCDEF + all big-endian u32 words of 0x240-0x7C7, a u64 without checksum of its own.
    Its place differs by family: SUM_AT, else val_mo3_cal_cks_high/_low of the definition, else the one place that holds
    the calculated value.
  * CRC-32, polynomial 0x04C11DB7, not reflected, no final XOR: stored at 0x100, start value at 0x110, inclusive
    address pairs from 0x108. It covers the monitoring sum, so that one is corrected first.
  * RSA signature at 0x174 over the MD5 of 0x000-0x16F and 0x200-0x1CFFF. Any edit breaks it. It is only
    verified here: the flash tool signs.
  * program CRC at 0x60000 over the MPC555 file and the program part of the flash file.
"""

from __future__ import annotations

import bisect
import fnmatch
import hashlib
import math
import re
import stat
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, NoReturn, Optional, Sequence, Tuple

sys.dont_write_bytecode = True

MAX_DEF_BYTES = 64 * 2 ** 20
MAX_IMAGE_BYTES = 0x200000
MAX_CELLS = 0x10000

FULL = 0x100000                     # external flash
PARTIAL = 0x1D000                   # the calibration alone
MPC = 0x70000                       # internal flash of the MPC555, a file of its own
CAL_START = 0x40000                 # of the calibration in a full file
STROKE = 1e6 / 180                  # mg/stk per kg/h and rpm: three strokes per revolution
PROG_START = 0x60000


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


# a factor of X with six or more decimals: '0.000015 * X', 'x*0.000031'
FACTOR = re.compile(r"(?<![\w.])(\d*\.\d{6,}) ?\* ?[Xx]|[Xx] ?\* ?(\d*\.\d{6,})(?![\d.eE])")


@dataclass
class Axis:
    units: str = ""
    count: int = 1
    labels: Tuple[str, ...] = ()
    own: Optional["Item"] = None    # the points, when they lie in the file
    note: str = ""                  # what was corrected for this table alone; the points may be shared
    moved: int = 0                  # the right address minus the one in the definition, when MISPLACED lists it


@dataclass(eq=False)
class Item:
    name: str                       # title in the definition
    kind: str                       # table, constant, flag, axis
    symbol: str = ""                # the XDF name; "" when a RomRaider description gives none
    description: str = ""
    categories: Tuple[str, ...] = ()
    address: int = 0                # in the image, or in the file the definition is made for
    size: int = 1                   # bytes of one value
    rows: int = 1
    cols: int = 1
    signed: bool = False
    little: bool = False
    equation: Optional[Equation] = None
    units: str = ""
    x: Optional[Axis] = None
    y: Optional[Axis] = None
    mask: int = 0
    states: Tuple[Tuple[str, bytes], ...] = ()      # RomRaider switch: (text, bytes)
    problem: str = ""               # why it cannot be decoded
    note: str = ""                  # a fault of the definition that was corrected here
    fault: str = ""                 # a fault that makes the item unusable for edits
    doubt: str = ""                 # what the definitions disagree about; edits are possible
    moved: int = 0                  # the right address minus the one in the definition, when MISPLACED lists it
    other: Optional[int] = None     # the address in the other block of a RomRaider file, when it differs

    @property
    def cells(self) -> int:
        return self.rows * self.cols

    @property
    def end(self) -> int:
        """First address after the item."""
        return self.address + self.cells * self.size

    @property
    def category(self) -> str:
        return " / ".join(self.categories) or "(no category)"

    @property
    def shape(self) -> str:
        return f"{self.rows}x{self.cols}"

    def unit(self) -> str:
        return clean_unit(self.units)

    def raw_range(self) -> Tuple[int, int]:
        bits = 8 * self.size
        return (-(1 << bits - 1), (1 << bits - 1) - 1) if self.signed else (0, (1 << bits) - 1)

    def doubted(self, text: str) -> None:
        """Adds a doubt to those the item has."""
        self.doubt += ("; also: " if self.doubt else "") + text

    def offset(self, row: int, col: int) -> int:
        return self.address + (row * self.cols + col) * self.size

    def read(self, data: bytes, at: int) -> int:
        return int.from_bytes(data[at:at + self.size], "little" if self.little else "big", signed=self.signed)

    def pack(self, raw: int) -> bytes:
        return raw.to_bytes(self.size, "little" if self.little else "big", signed=self.signed)

    @property
    def rounded(self) -> float:
        """How far the printed factor may be off, as a share of it: 0.03 for 0.000015, 1 for 0.000000, else 0."""
        if self.kind == "flag" or not self.equation:
            return 0.0
        worst = 0.0
        for m in FACTOR.finditer(self.equation.text):
            digits = m.group(1) or m.group(2)
            half = 0.5 * 10.0 ** -len(digits.split(".")[1])
            worst = max(worst, min(1.0, half / float(digits)) if float(digits) else 1.0)
        return worst if worst > 0.01 else 0.0

    def state(self, data: bytes) -> str:
        """The text of the switch position these bytes stand for, "" for anything else."""
        now = data[self.address:self.end]
        return next((text for text, raw in self.states if raw == now), "")


def unit_key(unit: str) -> str:
    """The definitions write 'mg/stk' and 'mg/stroke'."""
    return unit.lower().replace("stroke", "stk")


def clean_unit(text: str) -> str:
    """'[-]', '-' and '#' mean none."""
    t = (text or "").strip()
    t = t[1:-1].strip() if t.startswith("[") and t.endswith("]") else t
    return "" if t in ("-", "#") else t


@dataclass
class AxisView:
    name: str                       # item name of a linked axis, "" otherwise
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


def with_axes(item: Item) -> Tuple[Item, Optional[Item], Optional[Item]]:
    """The item, the points of its x axis and those of its y axis; None for an axis without points in the file."""
    x, y = (a.own if a else None for a in (item.x, item.y))
    return item, x, y


def clean_name(title: str) -> str:
    return " ".join(title.split())


def slope_near(value: float, *printed: float) -> bool:
    """Is a factor one of these, within the last of its six decimals?"""
    return any(abs(value - p) <= 1.5e-6 * max(1.0, p) for p in printed)


# two-byte factor of a unit -> the one-byte factor, 257 times as much [xdf450: *]; [xdf451: *]
ONE_BYTE = {("mg/stk", 0.021195): 5.447059, ("", 0.000015): 0.003922}

# the items whose scale or address the published definitions disagree about
TI_MIN = ("c_ti_min", "c_ti_min_thd")
OIL_ECT = ("c_toil_min_ect", "c_toil_max_ect")

# Tables and axes that stand at a wrong address in the RomRaider file. (name or glob of the XDF symbol or title, "" for the
# cells or x / y, address in the file, right address, what stands at the first), partial addresses. 4560BO00 and
# 4570LO00: right by the XDF. All: at the right place stand the number of points and rising values in every image.
CAM_PL, COR_1 = "ip_cam_sp_[12]_[ie][nx]_pl__n__maf_ivvt", "the axis of bank 1, ip_mff_cor_1"
MISPLACED = {
    "4560BO00": (("ip_mff_cor_2", "x", 0x7C7E, 0x7CA0, COR_1), ("ip_mff_cor_2", "y", 0x7966, 0x7980, COR_1),
                 ("ip_vol_im_is", "x", 0x5502, 0x550B, "the axis of ip_vol_im"), ("ip_vol_im_is_neg", "x", 0x5502, 0x550B, "the axis of ip_vol_im"),
                 ("ip_maf_mff_ad_fac_l_max", "x", 0x4D95, 0x4D96, "the number of points")),
    "4570LO00": ((CAM_PL, "y", 0x7EE8, 0x8A0C, COR_1), ("ip_mff_cor_2", "x", 0x7EE8, 0x7F0A, COR_1), ("ip_mff_cor_2", "y", 0x7C24, 0x7C3E, COR_1),
                 ("ip_fac_thd_knk_[0-5]__n__maf", "y", 0x4C46, 0x5395, "the axis of id_maf_min_knk_ad_2__n_32"),
                 # only in the XML of v0.2 and v0.3
                 ("ip_lamb_bas_1", "", 0xE952, 0xE950, "the table from its second cell on"),
                 ("ip_lamb_bas_2", "", 0xE9D2, 0xE9D0, "the table from its second cell on"),
                 ("ip_lamb_bas_[12]", "x", 0x7D10, 0x8800, "the axis of ip_lamb_delta_bas_lam_adj_1"),
                 # only in the "MS45.1 ECU Definitions v0.1" of Rustle333
                 ("c_vs_max", "", 0x9D0, 0x1944, "a byte of no known item"), ("c_ti_min", "", 0x1A80, 0x5E0A, "part of id_fac_mff_tco_pos_wf"),
                 ("lc_inh_cat_diag_man_deac", "", 0xF6E, 0x4998, "part of the axis of ip_fac_igc_diag_mis"),
                 ("c_ti_as_cyl", "", 0x94E, 0x18AC, "part of ip_fac_gain_er_4_mt"),
                 ("MAF Sensor Scaling", "", 0x8858, 0xB7E8, "part of the axis of ip_crlc_lamb_delta_i_lam_adj")),
    "4560BN00": (("ip_mff_cst", "", 0x6BE5, 0x6BE4, "half of one cell and half of the next"),
                 ("Fuel system monitoring supported", "", 0x16DF, 0x16DD, "another byte"),
                 (CAM_PL, "y", 0x7BE0, 0x8696, COR_1), ("ip_mff_cor_2", "x", 0x7BE0, 0x7C02, COR_1), ("ip_mff_cor_2", "y", 0x78E4, 0x78FE, COR_1),
                 ("ip_vol_im_is", "x", 0x5487, 0x5490, "the axis of ip_vol_im"), ("ip_vol_im_is_neg", "x", 0x5487, 0x5490, "the axis of ip_vol_im"),
                 ("ip_maf_mff_ad_fac_l_max", "x", 0x4D49, 0x4D4A, "the number of points"),
                 ("id_n_max_*", "x", 0x526F, 0x5251, "a gear axis of 13 points"),
                 ("id_fac_n_max_[ip]_*", "x", 0x526F, 0x5251, "a gear axis of 13 points"), ("ip_ti_add_dly", "x", 0x75A4, 0x7828, "part of another axis"),
                 # only in the XML of 11042023
                 ("ip_lamb_bas_[12]", "x", 0x8458, 0x8482, "other data"), ("ip_lamb_bas_[12]", "y", 0x53A7, 0x5395, "other data"),
                 ("c_obd_state_1.*", "", 0x16DB, 0x16DD, "another byte"), ("c_obd_state_2.*", "", 0x16DC, 0x16DE, "another byte"),
                 # only in the XML of v0.1 to v0.3.1
                 ("c_ti_as_cyl", "", 0x1833, 0x1834, "the factor for all cylinders")),
    "4570LN00": (("id_n_max_at", "", 0x6014, 0x6012, "the table from its second cell on"),
                 ("id_n_max_h_at", "", 0x6038, 0x6036, "the table from its second cell on"),
                 ("ip_fac_thd_knk_2__n__maf", "", 0x29B4, 0x29BF, "part of cylinder 2"),
                 ("c_ti_as", "", 0x1884, 0x1883, "the factor of cylinder 1"), ("c_ti_as_cyl", "", 0x1883, 0x1884, "the factor for all cylinders"),
                 ("ip_toil__v_toil", "x", 0x502D, 0x50D2, "part of another axis"),
                 (CAM_PL, "y", 0x7DE2, 0x88FC, COR_1), ("ip_mff_cor_2", "x", 0x7DE2, 0x7E04, COR_1), ("ip_mff_cor_2", "y", 0x7B3A, 0x7B54, COR_1),
                 ("ip_fac_thd_knk_[0-5]__n__maf", "y", 0x4BD5, 0x52F5, "another speed axis"),
                 ("ip_fac_thd_knk_3__n__maf", "y", 0x5BD5, 0x52F5, "other data")),
    "4560BL30": (("ip_iga_bas_ron_98*", "x", 0x8540, 0x8542, "the number of points"),)}


def put_right(items: Sequence[Item], family: str) -> None:
    """Moves what MISPLACED lists for this family, if the definition has the wrong address."""
    for wrong in next((v for k, v in MISPLACED.items() if same_family(k, family)), ()):
        name, key, said, right, what = wrong
        source = "" if family[:6] in ("4560BO", "4570LO") else " [assumed: " + (
            "position, number of points and data as in 4560BO00 and 4570LO00]" if key else "only there do the values and the neighbours fit]")
        for it in items:
            if not any(n and fnmatch.fnmatchcase(n.lower(), name.lower()) for n in (it.symbol, it.name)):
                continue
            axis = getattr(it, key) if key else None
            target = axis.own if axis else None if key else it
            if target is None or target.address % CAL_START != said:
                continue
            target.address += right - said
            text = f"address corrected: the definition says +0x{said:X}, there stands {what}. Read and edited here at +0x{right:X}{source}"
            if axis:
                axis.note, axis.moved = text, right - said
            else:
                it.note, it.moved = text, right - said


class Defs:
    def __init__(self, path: Path, title: str, family: str, items: List[Item], base: int, kind: str,
                 notes: Sequence[str] = ()):
        self.path, self.title, self.family, self.kind = path, title, family, kind      # kind: XDF or RomRaider
        self.items, self.base, self.notes = items, base, list(notes)
        self.image: Optional[Image] = None
        self.by_name: Dict[str, List[Item]] = {}
        for it in items:
            for key in {it.name.lower(), it.symbol.lower()} - {""}:
                self.by_name.setdefault(key, []).append(it)
        self.shows = "TunerPro" if kind == "XDF" else "RomRaider"
        self._repair_scales()
        self._repair_voltage()
        self._repair_rounding()
        self._mark_records()
        self._mark_places()
        self._mark_doubts()
        self.axes: List[Item] = []              # one item per axis address, layout and equation
        self._users: List[Tuple[Item, Item]] = []
        self._share_axes()
        self._encoders: Dict[int, Tuple[List[float], List[int]]] = {}
        self.order_score = (0, 0, 0)            # axes that run in one direction read big-endian, little-endian; all
        self.length_score = (0, 0)              # axes with their number of points before them; all

    def _repair_scales(self) -> None:
        """One-byte items with the factor of the two-byte items of their unit, while other one-byte items of that unit
        have 257 times as much: both then end at the same value, 255 * 257 = 65535."""
        every = {id(p): p for i in self.items for p in with_axes(i) if p and p.kind != "flag"}.values()
        slopes: Dict[Tuple[str, int], Dict[float, int]] = {}
        narrow = []
        for it in every:
            line = self.linear(it) if not it.problem and it.size <= 2 else None
            if not line or line[1]:
                continue
            group = slopes.setdefault((unit_key(it.unit()), it.size), {})
            group[line[0]] = group.get(line[0], 0) + 1
            if it.size == 1 and not it.signed:
                narrow.append((it, line[0]))
        for it, slope in narrow:
            key = unit_key(it.unit())
            pair = next((one for (unit, two), one in ONE_BYTE.items() if unit == key and slope_near(slope, two)), None)
            if pair is None and slope not in slopes.get((key, 2), {}):
                continue
            half = max(0.0005 * slope, 0.5e-6)      # the factor is printed with six decimals
            right = [pair] if pair else [s for s in slopes[key, 1] if 257 * (slope - half) <= s <= 257 * (slope + half)]
            if not right:
                if slope < 0.0001:
                    it.doubted(f"one byte per value with a factor of {slope:.6g}, which two-byte items of this unit have: the values may "
                                f"read 257 times too small. Nothing in this definition decides it; compare raw values")
                continue
            new = min(right, key=lambda s: abs(s - 257 * slope))
            it.note += (". " if it.note else "") + (f"scale corrected: one byte per value, but the definition uses the two-byte factor {slope:.6g}. "
                       f"{self.shows} shows raw x {slope:.6g}, 257 times too small; right is raw x {new:.6g}")
            it.equation = Equation(f"{new:.10g} * X")

    def _repair_voltage(self) -> None:
        """ip_td_mpl.x: two bytes per point with the factor of one-byte voltages. ip_td__vb.x shows the same bytes right."""
        for it in self.items:
            for a in (it.x, it.y):
                line = self.linear(a.own) if a and a.own and a.own.size == 2 and a.own.unit().lower() == "v" else None
                if line and slope_near(line[0], 0.101961):
                    a.note = (f"scale corrected: two bytes per point, but the definition uses the one-byte factor 0.101961. {self.shows} shows "
                              f"3.6 times too much; right is raw x 0.028, as in ip_td__vb [xdf450: ip_td__vb]; [xdf451: ip_td__vb]")
                    a.own.equation = Equation("0.028 * X")

    def _repair_rounding(self) -> None:
        """0.000015 and 0.000031 of two-byte items without a unit are 1/65536 and 1/32768."""
        for it in {id(p): p for i in self.items for p in with_axes(i) if p}.values():
            if it.kind == "flag" or it.problem or it.signed or it.size != 2:
                continue
            line = self.linear(it) if it.unit() == "%" else None
            if line and not line[1] and abs(line[0] - 0.0031) < 1e-9:       # id_tco_sp_ect.x in RomRaider
                self._round_note(it, 0.0031 * 327.68, "0.0031 is 100/32768 printed with four decimals")
                it.equation = Equation("X * 100 / 32768")
            if it.unit() and not it.unit().startswith("%/100"):             # '%/100 of max Nm' in RomRaider
                continue
            m = FACTOR.search(it.equation.text)
            shown = float(m.group(1) or m.group(2)) if m else 0.0
            power = next((p for p in (65536, 32768) if abs(shown - round(1 / p, 6)) < 1e-9), None)
            if power:
                self._round_note(it, shown * power, f"{shown:.6f} is 1/{power} printed with six decimals")
                it.equation = Equation(FACTOR.sub(f"X / {power}", it.equation.text, count=1))

    def _round_note(self, it: Item, ratio: float, what: str) -> None:
        it.note += (". " if it.note else "") + (f"scale corrected: {what}. {self.shows} shows {100 * abs(ratio - 1):.1f} % {'more' if ratio > 1 else 'less'}"
                   + (f": {fmt(ratio, 3)} for 1" if it.unit() != "%" else ""))

    def _mark_records(self) -> None:
        """fmy_id_NAME.dtc[0] has to end where .envd starts, and that where .c_err_clas starts."""
        for it in self.items:
            if not it.name.endswith(".dtc[0]") or it.problem:
                continue
            env, cls = (self.by_name.get(it.name[:-6].lower() + k, []) for k in ("envd", "c_err_clas"))
            if len(env) == len(cls) == 1 and env[0].end == cls[0].address and it.end != env[0].address:
                move = env[0].address - it.end
                it.address += move
                it.fault = (f"the address in the definition is {abs(move)} bytes too {'late' if move < 0 else 'early'} (the codes have to "
                            f"end where .envd starts): TunerPro shows and edits bytes of the next record there. Read here from the "
                            f"right place, not edited")

    def _mark_places(self) -> None:
        """Values of several bytes at an odd address, and tables that overlap in part: neither occurs in the right places."""
        have = [i for i in self.items if i.kind != "flag" and not i.problem]
        for it in have:
            if it.size > 1 and it.address % 2 and not it.fault:
                it.fault = (f"{it.size} bytes per value at the odd address +0x{it.address - self.base:X}: every item of the MS45 XDFs starts at an "
                            f"even one, so the address is wrong. Values not to be trusted, not edited")
        spots = {}
        for it in have:
            spots.setdefault((it.address, it.end), []).append(it)
        order, done = sorted(spots), set()
        for k, (a, b) in enumerate(order):
            for c, d in order[k + 1:]:
                if c >= b:
                    break
                for mine, its in ((spots[a, b], spots[c, d]), (spots[c, d], spots[a, b])):
                    for it in mine:
                        if id(it) not in done:
                            it.doubted(f"{min(b, d) - c} of its bytes also belong to {its[0].name}: one of the two addresses in the "
                                       f"definition is wrong")
                            done.add(id(it))

    def _mark_doubts(self) -> None:
        """Where the published definitions disagree about an item and nothing here settles it."""
        for it in self.items:
            line = self.linear(it) if it.kind != "flag" and not it.problem else None
            name = it.symbol.lower()
            if name in TI_MIN and self.family.startswith(("4570LO", "4570LN")):
                other = TI_MIN[1 - TI_MIN.index(name)]
                it.doubted(f"unsettled which is which: this definition puts {name} at +0x{it.address - self.base:X}. Of the MS45.1 definitions one "
                            f"group has c_ti_min at +0x5E0A and c_ti_min_thd at +0x5E0E, the other the reverse (4570LO00). Set {name} and "
                            f"{other} together [wiki: Siemens MS45#Non Stock Injector Maps]")
            elif name in OIL_ECT and line:
                mine = abs(line[0] - 0.75) < 1e-6
                it.doubted("the definitions disagree about the scale: RomRaider raw x 0.75 - 48, the XDFs raw - 40 (raw 138 is 55.5 or 98 °C). "
                            + ("The one used here is doubted" if mine else "The one used here is probably right")
                            + ": the oil sensor curve has raw - 40 in both [assumed]" + (". Give \"raw\": temperature + 40" if mine else ""))
            elif re.fullmatch(r"c_mff_ad_(add_max|(add|fac_[lh])_min)", name) and not it.signed and not it.problem:
                text = [t for t, yes in (("its unit is mg/stk, not ms", it.unit() == "ms"), ("the XDFs read it signed; RomRaider counts from "
                                         "the other end and reads up to 0.02 higher", name.endswith("min"))) if yes]
                if text:
                    it.doubted("; ".join(text) + " [xdf450: c_mff_ad_*]; [xdf451: c_mff_ad_*]")

    def _share_axes(self) -> None:
        seen: Dict[Tuple, Item] = {}
        for it in self.items:
            for key in "xy":
                a = getattr(it, key)
                if not a or not a.own:
                    continue
                o = a.own
                kept = seen.setdefault((o.address, o.size, o.signed, o.cells, o.equation.text), o)
                kept.note = kept.note or o.note
                if kept is o:
                    o.name = f"{it.symbol or it.name}.{key}"
                    self.axes.append(o)
                a.own = kept
                self._users.append((it, kept))

    # -- which file

    def bind(self, image: "Image") -> "Defs":
        """Moves the addresses to those of the image and sets the byte order that its axes show."""
        move = image.start - self.base
        self.image, self.base = image, image.start
        for it in self.items + self.axes:
            it.address += move
            it.other = None if it.other is None else it.other + move
        self.order_score = self._score(image.data)
        big, little, _ = self.order_score
        for it in self.items + self.axes:
            it.little = little > big
        self._prove_axes(image.data)
        high, low = (self.by_name.get(f"val_mo3_cal_cks_{k}", []) for k in ("high", "low"))
        if len(high) == len(low) == 1 and high[0].size == low[0].size == 4 and high[0].end == low[0].address and self.fit()[0]:
            image.sum_at = high[0].address - image.start
        self._encoders.clear()
        return self

    def _counted(self, axis: Item, at: int, data: bytes) -> bool:
        """Is the number of points stored before an axis at this address?"""
        def number(end: int, size: int) -> int:
            return int.from_bytes(data[end - size:end], "little" if axis.little else "big") if end >= size else -1

        if number(at, axis.size) == axis.cells:
            return True
        for item, own in self._users:       # generator maps: both counts, then the y axis, then the x axis
            y = item.y.own if own is axis and item.y else None
            if y and y.cells == item.rows and (at == y.address if axis is y else at == y.end + (y.end % axis.size)) \
                    and number(y.address, y.size) == item.cols and number(y.address - y.size, y.size) == item.rows:
                return True
        return False

    def _prove_axes(self, data: bytes) -> None:
        hits = total = 0
        unproven = []
        moved = {id(k.own) for i in self.items for k in (i.x, i.y) if k and k.moved}
        for a in self.axes:
            a.fault = ""
            if a.problem or a.address < 0 or a.end > len(data):
                continue
            total += 1
            if a.size > 1 and a.address % 2:
                unproven.append(a)
            elif self._counted(a, a.address, data):
                hits += 1
            elif a.other is not None and self._counted(a, a.other, data):
                a.address, a.other = a.other, None
                a.note = a.note or ("address taken from the other block of this definition file: there the number of points "
                                    "stands before it")
                hits += 1
            else:
                unproven.append(a)
        self.length_score = hits, total
        for a in unproven:
            a.fault = (f"no length field: the number of points ({a.cells}) does not stand before +0x{a.address - self.base:X}"
                       + (", the corrected address, so the bytes were overwritten" if id(a) in moved else
                          ", so the address in the definition is wrong or the bytes were overwritten") + ". Points not shown, not edited")

    def _score(self, data: bytes) -> Tuple[int, int, int]:
        """(axes that rise or fall throughout read big-endian, little-endian, all axes of 3 or more points)."""
        got, total = [0, 0], 0
        for it in {(a.address, a.size, a.cells, a.signed): a for a in self.axes}.values():
            if it.cells < 3 or it.problem or it.address < 0 or it.end > len(data):
                continue
            total += 1
            for k, order in enumerate(("big", "little")):
                v = [int.from_bytes(data[at:at + it.size], order, signed=it.signed)
                     for at in range(it.address, it.end, it.size)]
                got[k] += all(p < q for p, q in zip(v, v[1:])) or all(p > q for p, q in zip(v, v[1:]))
        return got[0], got[1], total

    def score_text(self) -> str:
        hits, total = self.length_score
        if not total:
            return "it has no axes to compare with the image"
        return f"{hits} of {total} axes have their number of points stored before them"

    def fit(self) -> Tuple[Optional[bool], str]:
        """(fits, reason) for the image it is bound to; None when neither the name nor the axes can tell."""
        img = self.image
        if img is None or not img.family:
            return False, "the file carries no MS45 calibration ID"
        hits, total = self.length_score
        share = hits / total if total else 0.0      # 0.91 and more for a fitting pair, 0.16 and less for another family
        if self.family and not same_family(self.family, img.family):
            return False, f"made for {self.family}, the calibration ID says {img.family}; {self.score_text()}"
        if total >= 10 and share < 0.5:
            return False, (f"{self.score_text()} (a fitting pair has more than 90 %)"
                           + (f", although the name says {self.family}" if self.family else ""))
        if self.family:
            return True, f"{self.family}, {self.score_text()}"
        if total >= 50 and share >= 0.8:
            return True, f"its title {self.title!r} names no family, but {self.score_text()}"
        return None, f"its title {self.title!r} names no family, and {self.score_text()}"

    # -- lookup

    def only(self, name: str, size: int) -> Optional[Item]:
        """The item of this name, if there is exactly one and a file of this size holds it."""
        hits = self.find(name)
        return hits[0] if len(hits) == 1 and not hits[0].problem and 0 <= hits[0].address and hits[0].end <= size else None

    def find(self, name: str) -> List[Item]:
        """All items of a title or symbol (any case). More than one hit means the name is ambiguous: name@0xADDRESS
        picks one. TABLE.x and TABLE.y are the axes of a table."""
        key = clean_name(name).lower()
        hits = self.by_name.get(key, [])
        if hits:
            return hits
        text, _, at = key.rpartition("@")
        if text:
            return [i for i in self.find(text) if i.address == integer(at)]
        if key[-2:] in (".x", ".y"):
            axes = [getattr(i, key[-1]) for i in self.find(key[:-2])]
            return list(dict.fromkeys(a.own for a in axes if a and a.own))
        return []

    def unknown(self, name: str) -> str:
        """The message for a name that find() does not know."""
        text, _, at = name.rpartition("@")
        same = self.find(text) if text else []
        if same and integer(at) is not None:
            return (f"{name}: {same[0].name} is at {', '.join(f'0x{i.address:X}' for i in same)} in this file, not at "
                    f"{at}")
        if name[-2:].lower() in (".x", ".y") and self.find(name[:-2]):
            return f"{name}: this axis has no address in {self.path.name}, only typed labels or none"
        word = name.strip().lower()
        near = [self.label(i) for i in self.items if word in i.name.lower() or word in i.symbol.lower()][:6]
        return f"{name}: no item of this name in {self.path.name}" + (f"; similar: {', '.join(near)}" if near else "")

    def ambiguous(self, hits: Sequence[Item]) -> str:
        """'' for one item, else the message naming the addresses."""
        if len(hits) < 2:
            return ""
        return (f"ambiguous, {len(hits)} different items of this name: "
                + ", ".join(f"{i.name}@0x{i.address:X} ({i.category})" for i in hits) + ". Give the name with its address")

    def match(self, pattern: str) -> List[Item]:
        hits = self.find(pattern)
        if hits or not re.search(r"[*?\[]", pattern):
            return hits
        p = pattern.strip().lower()
        return [i for i in self.items if any(fnmatch.fnmatchcase(n.lower(), p) for n in (i.name, i.symbol) if n)]

    def label(self, item: Item) -> str:
        """The name for printing: it is unique and find() takes it."""
        same = self.by_name.get(item.name.lower(), ())
        return item.name if len(same) < 2 else f"{item.name}@0x{item.address:X}"

    def axis_source(self, axis: Optional[Axis]) -> Optional[Item]:
        """The item that holds the points of an axis. None: only labels, or an address that is wrong."""
        return axis.own if axis and axis.own and not axis.own.fault else None

    def axis_users(self, item: Item) -> List[Item]:
        """Tables with an axis on the bytes of this item, under whatever name."""
        return list(dict.fromkeys(i for i, s in self._users if not s.fault and s.address < item.end and item.address < s.end))

    def overlaps(self, item: Item) -> List[Item]:
        """Other items, axes left out, that show some of the same bytes. Bits of one byte count as separate."""
        return [i for i in self.items if i is not item and i.address < item.end and item.address < i.end
                and not (i.kind == item.kind == "flag" and i.address == item.address and not i.mask & item.mask)]

    # -- values

    def raws(self, item: Item, data: bytes) -> List[int]:
        if item.problem:
            raise DefsError(f"{item.name}: {item.problem}")
        if item.end > len(data) or item.address < 0:
            raise DefsError(f"{item.name}: address 0x{item.address & 0xFFFFFFFF:X} lies outside the file")
        return [item.read(data, at) for at in range(item.address, item.end, item.size)]

    def physical(self, item: Item, raw: int) -> float:
        """Physical value of one stored integer. EquationError when the equation has none."""
        if item.kind == "flag":
            return 1.0 if raw & item.mask else 0.0
        return self._bound(item)(raw)

    def _bound(self, item: Item) -> Callable[[int], float]:
        eq, names = item.equation, item.equation.names
        return lambda raw: eq(dict.fromkeys(names, float(raw)))

    def values(self, item: Item, data: bytes) -> List[Optional[float]]:
        """Physical values row by row; None where the equation has no value (1/x at 0)."""
        out: List[Optional[float]] = []
        for r in self.raws(item, data):
            try:
                out.append(self.physical(item, r))
            except EquationError:
                out.append(None)
        return out

    def step(self, item: Item, raw: Optional[int] = None) -> Optional[float]:
        """Physical distance to the next stored value, at raw (default: the middle of the range)."""
        if item.kind == "flag":
            return 1.0
        lo, hi = item.raw_range()
        r = (lo + hi) // 2 if raw is None else min(max(raw, lo), hi - 1)
        try:
            return abs(self.physical(item, r + 1) - self.physical(item, r))
        except EquationError:
            return None

    def decimals(self, item: Item) -> int:
        return decimals_for(self.step(item) or 0.0)

    def storage_range(self, item: Item) -> Optional[Tuple[float, float]]:
        """(lowest, highest) physical value the bytes can hold."""
        if item.kind == "flag":
            return 0.0, 1.0
        ends = []
        lo, hi = item.raw_range()
        for r in (lo, hi, lo + 1, hi - 1):      # 1/x has no value at 0: its neighbour stands in
            try:
                ends.append(self.physical(item, r))
            except EquationError:
                continue
        return (min(ends), max(ends)) if ends else None

    def linear(self, item: Item) -> Optional[Tuple[float, float]]:
        """(slope, offset) of a linear equation, else None."""
        f = self._bound(item)
        lo, hi = item.raw_range()
        try:
            y0, y1, ym, yh = f(0), f(1), f(hi // 2), f(hi)
        except EquationError:
            return None
        slope = (yh - y0) / hi
        tol = 1e-9 * max(1.0, abs(y0), abs(yh))
        ok = slope and abs(y0 + slope - y1) <= tol and abs(y0 + slope * (hi // 2) - ym) <= tol
        return (slope, y0) if ok else None

    def encode(self, item: Item, value: float) -> int:
        """The stored integer nearest to a physical value. ToolError when the storage cannot hold it."""
        if item.kind == "flag":
            die(f"{item.name}: a flag has no scale")
        if item.fault:
            die(f"{item.name}: {item.fault}")
        lo, hi = item.raw_range()
        try:
            linear = self.linear(item)
        except EquationError as e:
            die(f"{item.name}: {e}")
        if linear:
            ideal = (value - linear[1]) / linear[0]
            raw = math.floor(ideal + 0.5) if abs(ideal) < 1e18 else hi + 1
            if not lo <= raw <= hi:
                r = self.storage_range(item)
                die(f"{item.name}: {value:.10g} is outside what the bytes can hold ({fmt(r[0])} .. {fmt(r[1])})")
            return raw
        if self.step(item) == 0:
            die(f"{item.name}: the definition prints its factor as {item.equation.text}, so every stored number reads the same. "
                f"Give a raw value or a ratio")
        if item.size > 2:
            die(f"{item.name}: equation {item.equation.text!r} is not linear; a {item.size}-byte value cannot be set")
        ys, raws = self._inverse(item)
        if not ys:
            die(f"{item.name}: equation {item.equation.text!r} gives no values")
        i = bisect.bisect_left(ys, value)
        near = [k for k in (i - 1, i) if 0 <= k < len(ys)]
        best = min(near, key=lambda k: abs(ys[k] - value))
        if (value < ys[0] or value > ys[-1]) and abs(ys[best] - value) > 1e-6 * max(1.0, abs(value)):
            die(f"{item.name}: {value:.10g} is outside what the bytes can hold ({fmt(ys[0])} .. {fmt(ys[-1])})")
        return raws[best]

    def _inverse(self, item: Item) -> Tuple[List[float], List[int]]:
        key = id(item)
        if key not in self._encoders:
            f, pairs = self._bound(item), []
            for r in range(item.raw_range()[0], item.raw_range()[1] + 1):
                try:
                    pairs.append((f(r), r))
                except EquationError:
                    continue
            pairs.sort()
            self._encoders[key] = ([p[0] for p in pairs], [p[1] for p in pairs])
        return self._encoders[key]

    def axis(self, item: Item, which: str, data: bytes) -> Optional[AxisView]:
        """The axis as shown: its points in the file, or its labels."""
        a = item.x if which == "x" else item.y
        count = item.cols if which == "x" else item.rows
        if a is None:
            return None
        if a.own is not None and a.own.fault:
            return AxisView(a.own.name, "", [None] * count, ["?"] * count, "wrong address in the definition")
        if a.own is not None:
            unit = clean_unit(a.units) or a.own.unit()
            try:
                values = self.values(a.own, data)
            except DefsError as e:
                return AxisView(a.own.name, unit, [None] * count, ["?"] * count, str(e))
            note = "" if len(values) == count else f"axis has {len(values)} values for {count}"
            values = (values + [None] * count)[:count]
            d = self.decimals(a.own)
            return AxisView(a.own.name, unit, values, [fmt(v, d) for v in values], note)
        labels = (list(a.labels) + [""] * count)[:count]
        return AxisView("", clean_unit(a.units), [real(t) for t in labels], [t or str(i) for i, t in enumerate(labels)])

    def coverage(self, size: int) -> bytearray:
        """One byte per file byte: the bits that a readable item or axis shows. A flag shows its own bit only."""
        cover = bytearray(size)
        for it in self.items + self.axes:
            if it.problem or it.end > size or it.address < 0 or (it.kind == "axis" and it.fault):
                continue
            if it.kind == "flag":
                cover[it.address] |= it.mask
            else:
                cover[it.address:it.end] = b"\xFF" * (it.end - it.address)
        return cover


# --------------------------------------------------------------------------- definition files


def family_of(text: str) -> str:
    """'Siemens MS45.0 456BO02S Partial' -> '4560BO02', '4560BN00' and '0044560BN00S0FA0N' -> '4560BN00'."""
    m = re.search(r"45([67])0?([A-Z]{2})(\d\d)(?!\d)", text.upper())
    return f"45{m.group(1)}0{m.group(2)}{m.group(3)}" if m else ""


def same_family(a: str, b: str) -> bool:
    """The last digit counts program versions and may differ: program 457LO02S runs calibration 4570LO00, 4560BL01S runs
    4560BL00. The digit before it does not: 4560BL00 and 4560BL30 have other addresses."""
    return bool(a) and a[:7] == b[:7]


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
    if start < 0:
        if "<!ENTITY" in text:
            raise DefsError(f"{label}: entity declarations outside a DOCTYPE")
        return text
    if start > 4096 or "<!DOCTYPE" in text[start + 9:]:
        raise DefsError(f"{label}: a DOCTYPE at an unusual place")
    head = re.compile(r"<!DOCTYPE\s+[\w.-]+\s*(\[|>)").match(text, start)
    if not head:
        raise DefsError(f"{label}: a DOCTYPE that names an external file is not accepted")
    end = head.end()
    names: Dict[str, str] = {}
    if head.group(1) == "[":
        close = re.compile(r"\]\s*>").search(text, end)
        if not close or close.start() - end > 65536:
            raise DefsError(f"{label}: a DOCTYPE without an end")
        inner = text[end:close.start()]
        for m in re.finditer(r"<!ENTITY(?:\s+([A-Za-z][\w.-]*)\s+(?:\"&#(\d{1,6});\"|'&#(\d{1,6});'|\"([^\"&%<>]{1,2})\"))?", inner):
            code = m.group(2) or m.group(3)
            char = chr(int(code)) if code and 32 <= int(code) < 0xD800 else m.group(4)
            if not m.group(1) or not char or char in "<&":
                raise DefsError(f"{label}: only entities that stand for one character are accepted")
            names[m.group(1)] = char
        end = close.end()
    body = text[:start] + text[end:]
    if "<!ENTITY" in body:
        raise DefsError(f"{label}: entity declarations outside a DOCTYPE")
    return re.sub(r"&([A-Za-z][\w.-]*);", lambda m: names.get(m.group(1), m.group(0)), body)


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


def set_layout(item: Item, rows: Optional[int], cols: Optional[int], bits: int) -> None:
    item.rows, item.cols, item.size = rows or 1, cols or 1, bits // 8
    if bits not in (8, 16, 32):
        item.size, item.problem = 1, item.problem or f"{bits}-bit values are not supported"
    if item.rows < 1 or item.cols < 1 or item.cells > MAX_CELLS:
        item.problem = item.problem or f"unusable size {item.rows}x{item.cols}"
        item.rows = item.cols = 1
    if item.address < 0:
        item.address, item.problem = 0, item.problem or "negative address"


def set_equation(item: Item, text: Optional[str]) -> None:
    try:
        item.equation = Equation(text or "X")
    except EquationError as e:
        item.problem, item.equation = item.problem or str(e), Equation("X")
        return
    if len(item.equation.names) > 1 or any(not re.fullmatch(r"[Xx]0*", n) for n in item.equation.names):
        item.problem = item.problem or f"unknown variables in {item.equation.text!r}"


def xdf_data(item: Item, node: Optional[ET.Element], base: int, signed: bool, math_node: Optional[ET.Element]) -> None:
    """Fill address, layout and equation from an EMBEDDEDDATA element. Its byte order flag is not used."""
    set_equation(item, math_node.get("equation") if math_node is not None else "X")
    if node is None or integer(node.get("mmedaddress")) is None:
        item.problem = "the definition gives no address"
        return
    flags = integer(node.get("mmedtypeflags"), 0)
    bits = integer(node.get("mmedelementsizebits"), 8)
    item.address, item.signed = base + integer(node.get("mmedaddress")), bool(flags & 1) or signed
    if flags & ~3:
        item.problem = item.problem or f"type flags 0x{flags:X} (float or column order) are not supported"
    if item.kind != "axis":             # an axis writes strides that mean nothing for a list
        major, minor = (integer(node.get(f"mmedm{k}stridebits"), 0) for k in ("ajor", "inor"))
        cols = integer(node.get("mmedcolcount"), 1) or 1
        if minor not in (0, bits) or major not in (0, bits * cols):
            item.problem = item.problem or f"stride {major}/{minor} bits is not supported"
    set_layout(item, integer(node.get("mmedrowcount"), 1), integer(node.get("mmedcolcount"), 1), bits)


def xdf_axis(node: ET.Element, base: int, signed: bool) -> Axis:
    axis = Axis(units=(node.findtext("units") or "").strip(), count=integer(node.findtext("indexcount"), 1) or 1,
                labels=tuple((x.get("value") or "").strip() for x in node.findall("LABEL")))
    data = node.find("EMBEDDEDDATA")
    if axis.count > 1 and data is not None and data.get("mmedaddress") is not None:
        own = Item("", "axis", units=axis.units)
        xdf_data(own, data, base, signed, node.find("MATH"))
        set_layout(own, 1, axis.count, 8 * own.size)
        axis.own = None if own.problem else own
    return axis


def defs_of_xdf(root: ET.Element, path) -> Defs:
    head = root.find("XDFHEADER")
    if head is None:
        raise DefsError(f"{path}: no XDFHEADER element")
    offset, defaults = head.find("BASEOFFSET"), head.find("DEFAULTS")
    if offset is not None:
        base = integer(offset.get("offset"), 0) * (-1 if offset.get("subtract") == "1" else 1)
    else:
        base = integer(head.findtext("baseoffset"), 0)
    signed = defaults is not None and defaults.get("signed") == "1"
    names = {integer(c.get("index")): category(c.get("name") or "") for c in head.findall("CATEGORY")}
    items: List[Item] = []
    for node in root:
        kind = {"XDFTABLE": "table", "XDFCONSTANT": "constant", "XDFFLAG": "flag"}.get(node.tag)
        if not kind:
            continue
        axes = {a.get("id"): a for a in node.findall("XDFAXIS")}
        z = axes.get("z") if kind == "table" else node
        title = clean_name(node.findtext("title") or "") or "(untitled)"
        item = Item(title, kind, title, clean_name(node.findtext("description") or ""))
        # CATEGORYMEM counts from 1, CATEGORY index from 0
        item.categories = tuple(names[n] for n in (integer(c.get("category"), 0) - 1 for c in
                                                   node.findall("CATEGORYMEM")) if names.get(n))
        items.append(item)
        if z is None:
            item.problem, item.equation = "table without a z axis", Equation("X")
            continue
        xdf_data(item, z.find("EMBEDDEDDATA"), base, signed, z.find("MATH"))
        item.units = (z.findtext("units") or "").strip()
        if kind == "flag":
            item.mask = integer(node.findtext("mask"), 0)
            if item.size != 1 or not 0 < item.mask < 256:
                item.size, item.problem = 1, item.problem or "only flags in one byte are supported"
        for key in ("x", "y"):
            if key in axes:
                setattr(item, key, xdf_axis(axes[key], base, signed))
    title = clean_name(head.findtext("deftitle") or "")
    # a full definition states its base, or writes full addresses with base 0
    spots = sorted(i.address for i in items if not i.problem)
    full = bool(spots) and spots[len(spots) // 2] >= CAL_START and spots[-1] < FULL
    patches = len(root.findall("XDFPATCH"))
    notes = [f"{patches} patches in this definition are not read"] if patches else []
    put_right(items, family_of(title))
    return Defs(Path(path), title, family_of(title), items, CAL_START if full else 0, "XDF", notes=notes)


def category(name: str) -> str:
    """'MON_Monitoring_of_torque_losses: "_Monitoring of torque losses"' -> 'MON: Monitoring of torque losses'. The
    MS45.0 definition writes the text twice."""
    m = re.fullmatch(r'([A-Z0-9]+)_[^:]*: "_?(.*?)"', name.strip())
    if m and m.group(2):
        return f"{m.group(1)}: {m.group(2)}"
    return re.sub(r': ""$', "", name.strip()).replace("_", " ").strip()


STORAGE = {"uint8": (8, False), "int8": (8, True), "uint16": (16, False), "int16": (16, True), "uint32": (32, False),
           "int32": (32, True)}
# the name of an item: 'ip_tco__v_tco', 'c_obd_state_1', 'fmy_id_sap.c_err_clas'; 'c_vimpwm_1-6' names several
SYMBOL = re.compile(r"(?<![\w.\[-])((?:fmy_id_\w+\.c_\w+|(?:c|id|ip|lc|ldpm|val)_[a-z0-9]\w*))(?![\w-])")


def symbol_of(text: str) -> str:
    """The XDF name in a RomRaider description, when it names exactly one."""
    found = set(SYMBOL.findall(text))
    return found.pop() if len(found) == 1 else ""


def own_or_base(node: Optional[ET.Element], base: Optional[ET.Element], key: str) -> str:
    for n in (node, base):
        if n is not None and n.get(key) is not None:
            return n.get(key)
    return ""


def child(node: Optional[ET.Element], base: Optional[ET.Element], tag: str) -> List[ET.Element]:
    """The children of the family's own table, or of the base table when it has none."""
    for n in (node, base):
        hits = n.findall(tag) if n is not None else []
        if hits:
            return hits
    return []


def rom_storage(item: Item, node: Optional[ET.Element], base: Optional[ET.Element], cells: Tuple[int, int]) -> None:
    kind = own_or_base(node, base, "storagetype") or "uint8"
    bits, item.signed = STORAGE.get(kind.lower(), (0, False))
    at = own_or_base(node, base, "storageaddress")
    item.address = integer(at if at.lower().startswith("0x") else f"0x{at}", -1)       # hexadecimal with or without 0x
    if item.address < 0:
        item.address, item.problem = 0, "the definition gives no address"
    if not bits:
        item.problem, bits = item.problem or f"storage type {kind!r} is not supported", 8
    scale = child(node, base, "scaling")
    if scale and item.kind != "flag":
        item.units = (scale[0].get("units") or "").strip()
    set_equation(item, scale[0].get("expression") if scale else "x")
    set_layout(item, cells[0], cells[1], bits)


def rom_axis(node: Optional[ET.Element], base: Optional[ET.Element], count: int) -> Axis:
    data = tuple(clean_name(d.text or "") for d in child(node, base, "data"))
    axis = Axis(count=count, labels=data)
    if own_or_base(node, base, "storageaddress") and count > 1:
        own = Item("", "axis")
        rom_storage(own, node, base, (1, count))
        axis.units, axis.own = own.units, None if own.problem else own
    return axis


def rom_table(node: ET.Element, base: Optional[ET.Element]) -> Item:
    """One <table> of a family with what its base table says."""
    kind = own_or_base(node, base, "type")
    text = clean_name(" ".join((d.text or "") for d in child(node, base, "description")))
    if not text:
        text = clean_name(" ".join(d.text or "" for d in (base.iter("description") if base is not None else ())))
    item = Item(clean_name(node.get("name") or "") or "(untitled)", "table", description=text)
    item.categories = tuple(filter(None, [clean_name(own_or_base(node, base, "category"))]))
    sx, sy = (integer(own_or_base(node, base, k), 0) for k in ("sizex", "sizey"))
    if kind in ("Switch", "BitwiseSwitch"):
        bits = child(node, base, "bit")
        if kind == "BitwiseSwitch":
            item.kind = "flag"
        rom_storage(item, node, base, (1, 1 if bits else sy or sx or 1))
        item.symbol = symbol_of(text)
        if item.kind == "flag":
            n = integer(bits[0].get("position"), -1) if len(bits) == 1 else -1
            if 0 <= n < 8:
                item.mask = 1 << n
                item.symbol = f"{item.symbol}.{n}" if item.symbol else ""
            else:
                item.problem = item.problem or "a switch of several bits is not supported"
            return item
        for s in child(node, base, "state"):
            try:
                raw = bytes.fromhex((s.get("data") or "").strip())
            except ValueError:
                raw = b""
            if len(raw) == item.cells:
                item.states += ((clean_name(s.get("name") or ""), raw),)
        item.kind = "constant" if item.cells == 1 else "table"
        return item
    pairs = []
    subs, base_subs = node.findall("table"), base.findall("table") if base is not None else []
    for key in ("X", "Y"):
        found = [next((t for t in group if (t.get("type") or "").endswith(f"{key} Axis")), None) for group in (subs, base_subs)]
        pairs.append(found if any(f is not None for f in found) else None)
    counts = [size or (integer(own_or_base(p[0], p[1], f"size{k}"), 0) if p else 0) or 1
              for p, size, k in zip(pairs, (sx, sy), "xy")]
    if kind == "2D":                    # a list: its length and its axis may stand on either side
        n = max(counts)
        a = next((rom_axis(p[0], p[1], n) for p in pairs if p), None)
        rom_storage(item, node, base, (1, n))
        item.x = a if n > 1 else None
        if a and n == 1 and not item.symbol:
            text = f"{text} {' '.join(a.labels)}"
    elif kind == "3D":
        rom_storage(item, node, base, (counts[1], counts[0]))
        item.x, item.y = (rom_axis(p[0], p[1], n) if p else None for p, n in zip(pairs, counts))
    else:
        item.problem, item.equation = f"table type {kind!r} is not supported", Equation("x")
    item.symbol = symbol_of(text)
    if item.cells == 1:
        item.kind = "constant"
    return item


MAF_CURVE = "id_maf_tab"


def patched_view(item: Item) -> bool:
    """The curve of the air mass meter with twice the stock scale."""
    return not item.problem and abs(item.equation(dict.fromkeys(item.equation.names, 3200.0)) - 100) < 0.1


def defs_of_roms(root: ET.Element, path, image: Optional["Image"], family: str) -> Defs:
    """One family of a RomRaider file, with the tables of the base <rom> it names."""
    roms = root.findall("rom")
    ids = {clean_name(r.findtext("romid/xmlid") or ""): r for r in reversed(roms)}
    blocks = [(family_of(r.findtext("romid/internalidstring") or ""), r) for r in roms]
    blocks = [(f, r) for f, r in blocks if f and r.findall("table")]
    known = list(dict.fromkeys(f for f, _ in blocks))
    if not known:
        raise DefsError(f"{path}: no <rom> with an MS45 calibration ID and tables")
    want = image.family if image else family_of(family)
    if family and not want:
        raise DefsError(f"--family {family}: not a family such as 4560BN00")
    if not want and len(known) == 1:
        want = known[0]
    fitting = [(f, r) for f, r in blocks if f == want] or [(f, r) for f, r in blocks if same_family(f, want)]
    if not fitting:
        raise DefsError(f"{path}: holds {', '.join(known)}" + (f", not {want}" if want else "; say which one with --family"))
    size = "116kb" if image is None or not image.full else "1024kb"
    found, rom = next(((f, r) for f, r in fitting if (r.findtext("romid/filesize") or "").strip().lower() == size), fitting[0])
    parent = ids.get(rom.get("base") or "")
    if rom.get("base") and (parent is None or parent is rom or parent.get("base")):
        raise DefsError(f"{path}: {found} inherits from {rom.get('base')!r}, which is missing or inherits itself")
    base_tables = {clean_name(t.get("name") or ""): t for t in (parent.findall("table") if parent is not None else ())}
    items = [rom_table(t, base_tables.get(clean_name(t.get("name") or ""))) for t in rom.findall("table")]
    claims: Dict[str, List[Item]] = {}
    for i in items:
        claims.setdefault(i.symbol, []).append(i)
    for symbol, hits in claims.items():
        if symbol and len(hits) > 1:    # several tables claim it: two views of one table, or it tells nothing
            views = len({(i.address, i.end) for i in hits}) == 1
            hits.sort(key=lambda i: symbol == MAF_CURVE and patched_view(i))        # else the order of the file
            for i in hits[1:] if views else hits:
                i.symbol = ""
                i.note = f"another view of the bytes of {hits[0].name!r} ({symbol})" if views else ""
    for i in claims.get(MAF_CURVE, ()):
        if patched_view(i):
            i.symbol = ""               # never under the symbol, also when it stands alone
            i.note = (f"raw / 32, for a program patched to 2048 kg/h. On a stock program the curve is raw / 64 ({MAF_CURVE}): a value typed "
                      f"in here arrives as half the air mass [xdf450: id_maf_tab]; [xdf451: id_maf_tab]")
    spots = sorted(i.address for i in items if not i.problem)
    full = bool(spots) and spots[len(spots) // 2] >= CAL_START
    base = CAL_START if full else 0
    twin = next((r for f, r in fitting if f == found and r is not rom), None)
    twins = {clean_name(t.get("name") or ""): rom_table(t, base_tables.get(clean_name(t.get("name") or "")))
             for t in (twin.findall("table") if twin is not None else ())}
    for i in items:                     # a partial address in a full block
        for mine in with_axes(i):
            if mine and full and mine.address < CAL_START and not mine.problem:
                mine.address += CAL_START
    put_right(items, found)
    put_right(list(twins.values()), found)
    for i in items:
        for mine, its in zip(with_axes(i), with_axes(twins[i.name]) if i.name in twins else ()):
            if mine and its and not mine.problem and not its.problem:
                there = its.address % CAL_START + base
                if there != mine.address:
                    mine.other = there
        if i.other is not None:
            i.fault = (f"the full and the partial block of this definition give different places: +0x{i.address - base:X} here, "
                       f"+0x{i.other - base:X} there. Compare both before you trust the value; not edited")
    return Defs(Path(path), clean_name(rom.findtext("romid/submodel") or found), found, items, base, "RomRaider")


def load_defs(path, image: Optional["Image"] = None, family: str = "") -> Defs:
    """A definition of either kind; with an image its addresses and byte order are those of the image."""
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
    if not d.items:
        raise DefsError(f"{path}: holds no tables or constants")
    if all(i.problem for i in d.items):
        raise DefsError(f"{path}: no item could be read (first problem: {d.items[0].problem})")
    return d.bind(image) if image else d


def weights(axis: Sequence[float], v: float) -> List[Tuple[int, float]]:
    """Linear interpolation weights, clamped at the ends as the ECU's table lookup does."""
    if v <= axis[0] or len(axis) == 1:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    i = bisect.bisect_right(axis, v)
    f = (v - axis[i - 1]) / (axis[i] - axis[i - 1])
    return [(k, w) for k, w in ((i - 1, 1 - f), (i, f)) if w > 0]


# --------------------------------------------------------------------------- images


ID_AT = 0x10                        # calibration ID text, from the start of the calibration
PROG_ID_AT = 0x6031C
ID_RX = re.compile(rb"004(45[67]0[A-Z]{2}\d\d)S[0-9A-Z]{5}")
PROG_RX = re.compile(rb"004(45[67]0[A-Z]{2}\d\d)S")
VARIANTS = {"4560": "MS45.0", "4570": "MS45.1"}
# families in which the calibration CRC and signature were reproduced; the sum too where SUM_AT names its place
VERIFIED = ("4560BO00", "4570LO00", "4560BN00", "4570LN00", "4560BL00", "4560BL30", "4570LM00", "4560BG20", "4570LG23")
SUM_AT = {"4560BO00": 0x5820, "4570LO00": 0x57DC, "4560BN00": 0x57AC, "4570LN00": 0x5740, "4560BL00": 0x587C,
          "4560BL30": 0x589C, "4570LM00": 0x5714}


@dataclass
class Image:
    path: Path
    data: bytes
    calibration_id: str = ""        # '0044560BO00S0LA2B'
    program_id: str = ""            # '0044560BN00S', full files only
    hint: str = ""                  # why it was not recognised
    sum_at: Optional[int] = None    # place of the monitoring sum that a definition names, from the calibration start

    @property
    def family(self) -> str:
        """'4560BO00', or "" when this is no MS45 file."""
        return self.calibration_id[3:11]

    @property
    def program_family(self) -> str:
        return self.program_id[3:11]

    @property
    def variant(self) -> str:
        return VARIANTS.get(self.family[:4], "")

    @property
    def full(self) -> bool:
        return len(self.data) == FULL

    @property
    def start(self) -> int:
        """Of the calibration in this file."""
        return CAL_START if self.full else 0

    @property
    def size_text(self) -> str:
        return "1024K full" if self.full else f"{len(self.data) // 1024}K partial"

    @property
    def cal_area(self) -> Tuple[int, int]:
        return self.start, self.start + PARTIAL

    @property
    def cal(self) -> bytes:
        return self.data[self.start:self.start + PARTIAL]


def swapped(data: bytes) -> bytes:
    out = bytearray(data[:len(data) & ~1])
    out[::2], out[1::2] = out[1::2], out[::2]
    return bytes(out)


def image_from_bytes(data: bytes, path) -> Image:
    img = Image(Path(path), data)
    if len(data) not in (FULL, PARTIAL):
        if len(data) == MPC:
            img.hint = "the size of an MPC555 internal flash file, which holds no calibration; give it as --mpc with info"
        return img
    text = img.cal[ID_AT:ID_AT + 17]
    m = ID_RX.fullmatch(text)
    if not m:
        if ID_RX.search(swapped(img.cal[:0x40])):
            img.hint = "each pair of bytes is swapped, as some programmers write it; swap them back first"
        elif text[:2] == b"00" and text[3:7].isalnum():
            img.hint = f"the ID reads {ascii(text.decode('latin-1'))}, another layout"
        return img
    img.calibration_id = text.decode("ascii")
    if img.full:
        p = PROG_RX.match(data, PROG_ID_AT)
        img.program_id = p.group(0).decode("ascii") if p else ""
    return img


def open_image(path) -> Image:
    return image_from_bytes(read_file(path, MAX_IMAGE_BYTES, "a flash image"), path)


def need_family(img: Image) -> None:
    if not img.family:
        die(f"{img.path}: {len(img.data)} bytes, no MS45 calibration ID at the expected place"
            + (f" ({img.hint})" if img.hint else "") + ". Readable are full flash files of 1,048,576 bytes and "
            f"calibration partials of 118,784 bytes")


def open_mpc(path) -> bytes:
    data = read_file(path, MAX_IMAGE_BYTES, "an MPC555 flash file")
    if len(data) != MPC:
        die(f"{path}: {len(data)} bytes, an MPC555 internal flash file has {MPC}")
    return data


# --------------------------------------------------------------------------- checksums


MIRROR = bytes(int(f"{b:08b}"[::-1], 2) for b in range(256))


def mirror32(v: int) -> int:
    return int.from_bytes(v.to_bytes(4, "big").translate(MIRROR), "little")


def crc32(data: bytes, crc: int) -> int:
    """CRC-32, polynomial 0x04C11DB7, most significant bit first, no final XOR, through zlib's mirrored one."""
    return mirror32(zlib.crc32(data.translate(MIRROR), mirror32(crc) ^ 0xFFFFFFFF) ^ 0xFFFFFFFF)


CRC_AT, CRC_COUNT, CRC_PAIRS, CRC_SEED = 0x100, 0x104, 0x108, 0x110
CRC_DESCRIPTOR = struct.pack(">4I", 1, 0xFFE40200, 0xFFE5CFFF, 0xFFFFFFFF)     # one range, its ends, start value: all images
CRC_BASE = 0xFFE40000               # address of the calibration in the pairs of the CRC, 0xFFF40000 in the signature's
SIG_BASE = 0xFFF40000
SIG_COUNT, SIG_STARTS, SIG_LENGTHS, SIG_AT = 0x130, 0x134, 0x144, 0x174
SUM_SEED = 0x0123456789ABCDEF
SUM_RANGE = (0x240, 0x7C8)          # end exclusive
SUM_SWITCH = 0xA5                   # val_mo3_swi_cal_cks: the check is off
# public key of the signature: exponent and modulus, as printed in terraphantm/MS45-Flasher (Checksums_Signatures.cs)
PUBLIC_E = 7
PUBLIC_N = int("8470472580328006956677424405159809178175955696534718361218518906571634405286747173565502454089691240931470"
               "915432212928785673566143706092135925769557255439")


@dataclass
class Checksum:
    name: str
    size: int                       # bytes stored
    area: str                       # calibration, program
    at: int                         # position in the file, -1 when unknown
    stored: Optional[int] = None
    calculated: Optional[int] = None
    why: str = ""                   # why it was not found, not calculated or cannot be corrected
    sure: bool = False              # place and rule are proven: a wrong stored value can be replaced

    @property
    def ok(self) -> Optional[bool]:
        return None if self.calculated is None or self.stored is None else self.calculated == self.stored


def u32(data: bytes, at: int) -> int:
    return struct.unpack_from(">I", data, at)[0]


def sum_value(cal: bytes) -> int:
    a, b = SUM_RANGE
    return (SUM_SEED + sum(struct.unpack_from(f">{(b - a) // 4}I", cal, a))) & 0xFFFFFFFFFFFFFFFF


def sum_place(img: Image) -> Tuple[Optional[int], bool, str]:
    """(offset in the calibration, is it known, why not): from the table of families, from the definition, or by looking
    for the calculated value, which finds the place only while the sum is right."""
    known = SUM_AT.get(img.family, img.sum_at)
    if known is not None:
        return known, True, ""
    cal = img.cal
    want = sum_value(cal).to_bytes(8, "big")
    at = cal.find(want, 0x200)
    if at < 0:
        return None, False, f"no place in the calibration holds the calculated value, and its place in {img.family} is not known"
    if cal.find(want, at + 1) >= 0:
        return None, False, "its value stands at several places"
    return at, False, ""


def monitoring_sum(img: Image, data: bytes) -> Checksum:
    start = img.start
    cal = data[start:start + PARTIAL]
    c = Checksum("monitoring sum", 8, "calibration", -1)
    # looked up in the image as it was read: an edit does not move the place
    at, c.sure, c.why = sum_place(img)
    if at is None:
        return c
    c.at, c.calculated = start + at, sum_value(cal)
    c.stored = int.from_bytes(cal[at:at + 8], "big")
    if c.stored != c.calculated and c.stored >> 40 != SUM_SEED >> 40:
        c.sure, c.why = False, (f"the bytes there do not look like this sum, which starts with {SUM_SEED >> 40:06X} in every "
                                f"image that was read")
    return c


def calibration_crc(img: Image, data: bytes) -> Checksum:
    start = img.start
    cal = data[start:start + PARTIAL]
    c = Checksum("calibration CRC-32", 4, "calibration", start + CRC_AT, u32(cal, CRC_AT))
    pair = (u32(cal, CRC_PAIRS) - CRC_BASE, u32(cal, CRC_PAIRS + 4) - CRC_BASE + 1)
    if u32(cal, CRC_COUNT) != 1 or not CRC_SEED + 4 <= pair[0] < pair[1] <= PARTIAL:
        c.why = "no usable address range at +0x104"
        return c
    c.sure = cal[CRC_COUNT:CRC_SEED + 4] == CRC_DESCRIPTOR
    if not c.sure:
        c.why = "its descriptor at +0x104 is not the one of the production images"
    c.calculated = crc32(cal[pair[0]:pair[1]], u32(cal, CRC_SEED))
    return c


def checksums(img: Image, data: Optional[bytes] = None) -> List[Checksum]:
    """The checksums of the calibration in the order they must be corrected."""
    data = img.data if data is None else data
    return [monitoring_sum(img, data), calibration_crc(img, data)]


def program_crc(img: Image, mpc: Optional[bytes] = None) -> Checksum:
    """The CRC over the MPC555 file and the program part of the flash file: right only when both belong together."""
    c = Checksum("program CRC-32", 4, "program", PROG_START)
    if not img.full:
        c.why = "a partial file holds no program area"
        return c
    data = img.data
    c.stored = u32(data, PROG_START)
    if mpc is None:
        c.why = "it also covers the MPC555 file; give that one with --mpc"
        return c
    seed, a1, a2, b1, b2 = struct.unpack_from(">5I", data, PROG_START + 4)
    crc = seed
    for a, b in ((a1, b1), (a2, b2)):
        source, a, b = (data, a - 0xFFF00000, b - 0xFFF00000) if a >= 0xFFF00000 else (mpc, a, b)
        if not 0 <= a <= b < len(source):
            c.why = "no usable address ranges at 0x60008"
            return c
        crc = crc32(source[a:b + 1], crc)
    c.calculated = crc
    return c


@dataclass
class Signature:
    valid: Optional[bool]           # None: could not be checked
    text: str


def signature(img: Image, data: Optional[bytes] = None) -> Signature:
    """Checks the RSA signature of the calibration with the public key. There is no signing here."""
    data = img.data if data is None else data
    cal = data[img.start:img.start + PARTIAL]
    count = u32(cal, SIG_COUNT)
    parts = [((u32(cal, SIG_STARTS + 8 * i) - SIG_BASE) & 0xFFFFFFFF, u32(cal, SIG_LENGTHS + 4 * i)) for i in range(min(count, 2))]
    if count != 2 or any(not size or a + size > PARTIAL for a, size in parts):
        return Signature(None, "not checked: no usable address ranges at +0x130")
    digest = hashlib.md5(b"".join(cal[a:a + size] for a, size in parts)).digest()
    words = b"".join(cal[SIG_AT + 4 * i:SIG_AT + 4 * i + 4][::-1] for i in range(16))
    if pow(int.from_bytes(words, "little"), PUBLIC_E, PUBLIC_N) == int.from_bytes(digest, "little"):
        return Signature(True, "valid: no byte changed since somebody signed it (BMW, or a flash tool that signs)")
    return Signature(False, "INVALID: bytes changed since signing")


def fix_checksums(data: bytearray, img: Image) -> List[Tuple[Checksum, Optional[int], str]]:
    """Correct the monitoring sum, then the CRC, in data (a changed copy of img.data), also when they were wrong in the
    input: place and rule are proven (Checksum.sure). A rule that is not is applied only if it gives the stored value of
    the input. Returns (state in data before, new value or None, why it was not written)."""
    out: List[Tuple[Checksum, Optional[int], str]] = []
    for k, was in enumerate(checksums(img)):
        now = checksums(img, bytes(data))[k]
        if now.calculated is None or not (was.ok or was.sure):
            out.append((now, None, was.why or now.why))
            continue
        data[now.at:now.at + now.size] = now.calculated.to_bytes(now.size, "big")
        out.append((now, now.calculated, ""))
    return out
