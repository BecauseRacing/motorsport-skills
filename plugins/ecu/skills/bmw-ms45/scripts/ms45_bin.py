#!/usr/bin/env python3
"""Identify, read, compare, check and edit Siemens MS45.0 / MS45.1 flash files offline.

Subcommands
  info    BIN [--def D]... [--mpc M]   family, IDs, size, which definition fits, checksums, signature, and with
                                       --mpc whether that MPC555 file belongs to this flash file
  show    BIN --def D NAME...          items with axes, units and values; globs; --raw, --json, --limit
  explain --def D NAME...              one item: description, unit, equation, range, step, address, axes, and
                                       which other tables share an axis
  search  --def D WORD...              words in names, descriptions and categories
  diff    A B --def D [--def-b E]      changed items by category with a cell summary, tables whose axis moved, and
                                       changed bytes outside every item. Two families are compared by name
  check   BIN --def D [--ref R]        contradictions inside the file, each with its evidence; --ref adds axes that
                                       moved while their table did not
  apply   BIN CHANGES --def D -o OUT   write a NEW file from a JSON list of changes and correct the calibration
                                       checksums; --cal-only writes just the calibration of a full file (a partial)

BIN is a full flash file (1,048,576 bytes) or a partial (118,784 bytes, the calibration). D is a TunerPro XDF or the
RomRaider XML for MS45, made for full or partial files: any mix works, printed addresses are those of BIN. A definition
fits one family (4560BO00, 4570LO00, 4560BN00 ...); one of another family is refused. A RomRaider file holds several
families: the one of BIN is taken, without a BIN say --family 4560BN00. --xdf is another name for --def.

NAME is a title, a symbol such as ip_lamb_fl__n (a RomRaider file writes it into the description, and it works as a name
here), or a glob ('ip_iga_*', quote it). name@0x1522 picks one of several. TABLE.x and TABLE.y are the axes of a table:
MS45 definitions give axes no name of their own, and tables that name the same address share one.

Tables: rows are the y axis, columns the x axis, both counted from 0 in file order; show prints r0, c0 ...
Tables of one row are printed as a list; their cells are row 0.

Changes file (apply):
  {"title": "...", "changes": [
     {"name": "c_n_lim_min", "value": 7400, "reason": "..."},
     {"name": "id_n_max_mt", "cells": [{"row": 0, "col": 0, "value": 6700}], "reason": "..."},
     {"name": "ip_lamb_fl__n.x", "cells": [{"row": 0, "col": 11, "value": 6784}]},
     {"name": "c_fac_mff_ti_stnd_1", "scale": 0.6},
     {"name": "c_fac_mff_ti_stnd_2", "scale": 0.6},
     {"name": "id_n_max_at", "cells": "all", "value": 6600}]}
  An empty list, {"changes": []}, repairs the checksums and changes nothing else; it needs no --def.
  "value" is physical, in the unit show prints (a flag: 0 or 1). "raw" is the stored integer. "scale" multiplies what
  is stored now, also where the value shown is its reciprocal (c_mff_fac as AFR in RomRaider: x 1.5 is 1.5 times the
  fuel, 14.7 becomes 9.8); of a value with an offset it multiplies the value. Without "cells" it takes every cell of the
  item. Use "scale" where show says that the factor is
  rounded in the definition: the ratio is right to one stored step, the shown value is not. "cells" sets cells of a
  table or points of an axis, each with row, col and one of value, raw, scale. "cells": "all" beside a "value" gives
  every cell that value. Each is stored as the nearest value the bytes can hold; the
  output lists old, requested and stored. A value the bytes cannot hold is refused, and so are checksum, signature
  and ID bytes and items whose address is wrong in the definition.

Faults of the published definitions that are handled here and noted in the output: one-byte load axes with the
two-byte factor (TunerPro shows them 257 times too small), fault records that start 8 bytes late, RomRaider tables and
axes with a wrong address (read and edited at the right one), other axes without their number of points before them
(not edited), factors rounded to six decimals: 0.000015 and 0.000031 of quantities without a unit are read as 1/65536
and 1/32768, others get a note. Where the published definitions disagree the note says "doubted".

Checksums: apply corrects the monitoring sum over +0x240-+0x7C7 and then the calibration CRC-32 at +0x100, also when
they were wrong in the input; the output then says "was wrong in the input". If that was the CRC, the input is an
edited file or a damaged read, and nothing in the file tells which: apply prints a WARNING, and it refuses a file with a
wiped region. A second read of the ECU and diff tell them apart. A file edited in TunerPro and written with
MS45 Flasher usually has a wrong monitoring sum: that tool corrects the CRC only. The sum is left alone where its place
is not known (4560BG20, 4570LG23) or the bytes there do not look like it. The RSA signature at
+0x174 is broken by any edit. It is checked here and never written: the flash tool must sign (MS45 Flasher does it
while writing). The program area is never changed. Nothing here talks to an ECU.

Exit codes: 0 ok, 1 check found contradictions, a name matched nothing or is ambiguous, or apply wrote the file but
could not correct a checksum that is wrong or that the edit touched, 2 bad input (apply wrote nothing),
3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before ms45_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms45_defs as md  # noqa: E402
from ms45_defs import Defs, Image, Item, die, fmt  # noqa: E402

SIGNING = "the flash tool must sign the calibration (MS45 Flasher does while writing) [repo: terraphantm/MS45-Flasher/README.md]"
WIDTH = 118


# --------------------------------------------------------------------------- opening


def open_bin(path) -> Image:
    img = md.open_image(path)
    md.need_family(img)
    return img


def needed(img: Image) -> str:
    """Which definition a file needs."""
    if md.same_family(img.family, "4560BO00") or md.same_family(img.family, "4570LO00"):
        return f"an XDF or the RomRaider definition for {img.family}"
    return f"a definition that holds {img.family}; the published XDFs are for 4560BO00 and 4570LO00 only"


def pair(img: Image, def_path, strict: bool = False) -> Defs:
    """The definition moved to this file; refused when they do not belong together."""
    d = md.load_defs(def_path, img)
    ok, why = d.fit()
    if ok is False or (ok is None and strict):
        die(f"{d.path} does not fit {img.path}: {why}. Needed: {needed(img)}")
    if ok is None:
        print(f"note: {why}", file=sys.stderr)
    for n in d.notes:
        print(f"note: {n}", file=sys.stderr)
    return d


def resolve(d: Defs, names: Sequence[str]) -> Tuple[List[Item], List[str]]:
    """(items in definition order, problems). An ambiguous name is a problem, a glob may match many."""
    chosen, problems = set(), []
    for name in names:
        double = d.ambiguous(d.find(name))
        hits = [] if double else d.match(name)
        if not hits:
            problems.append(double or d.unknown(name))
        chosen.update(id(i) for i in hits)
    return [i for i in d.items + d.axes if id(i) in chosen], problems


def place(d: Defs, item: Item) -> str:
    """'0x4AF0C (0xAF0C in a partial file)'."""
    if d.base:
        return f"0x{item.address:X} (0x{item.address - d.base:X} in a partial file)"
    return f"0x{item.address:X} (0x{item.address + md.CAL_START:X} in a full file)"


def named(d: Defs, item: Item) -> str:
    """The name, and the symbol where the definition has both."""
    symbol = item.symbol if item.symbol and item.symbol.lower() != item.name.lower() else ""
    return d.label(item) + (f" ({symbol})" if symbol else "")


# --------------------------------------------------------------------------- printing


def shown_axis(d: Defs, item: Item, key: str, data: bytes) -> Optional[md.AxisView]:
    """The axis for printing; None for one that only has empty labels or a wrong address."""
    if getattr(item, key) and getattr(item, key).own and getattr(item, key).own.fault:
        return None
    a = d.axis(item, key, data)
    return a if a and (a.name or a.unit or a.note or any((getattr(item, key)).labels)) else None


def axis_name(d: Defs, item: Item, key: str) -> str:
    """'ip_iga_bas_ron_98__n__maf.x', and how many tables use it when it is shared."""
    source = d.axis_source(getattr(item, key))
    if source is None:
        return "(labels of the definition)"
    n = len(d.axis_users(source))
    return f"{item.symbol or item.name}.{key}" + (f", shared by {n} tables" if n > 1 else "")


def notes_of(d: Defs, item: Item) -> List[str]:
    """What is wrong with this item or its axes in the definition."""
    out = [f"note: {t}" for t in (item.fault, item.note) if t] + doubts_of(d, item)
    if lost_factor(d, item):
        out.append(f"note: factor printed as {item.equation.text.strip()} in the definition: every stored number would read the same. "
                   f"Shown raw; compare ratios")
    elif item.rounded:
        out.append(f"note: factor rounded in the definition ({item.equation.text.strip()}, off by up to {100 * item.rounded:.1f} %): compare "
                   f"ratios, not absolute values")
    for axis, key in ((item.x, "x"), (item.y, "y")):
        if axis and axis.own:
            texts = (axis.own.fault,) if axis.own.fault else (axis.note, axis.own.note)
            out.extend(f"note: {key} axis {t}" for t in texts if t)
    return out


def doubts_of(d: Defs, item: Item) -> List[str]:
    """What is not settled about the item, and for an axis what was corrected for some of its tables."""
    out = [f"note: doubted: {item.doubt}"] if item.doubt else []
    tables: Dict[str, List[str]] = {}
    for u in d.axis_users(item):
        for a, key in ((u.x, "x"), (u.y, "y")):
            if a and a.own is item and a.note:
                tables.setdefault(a.note, []).append(f"{u.symbol or u.name}.{key}")
    return out + [f"note: as {some(names, 6)}: {text}"
                  for text, names in tables.items()]


def lost_factor(d: Defs, item: Item) -> bool:
    """The definition writes the factor with too few digits (0.000000 * X): every stored value reads the same."""
    return item.kind != "flag" and not item.problem and d.step(item) == 0


def grid_lines(d: Defs, item: Item, data: bytes, raw: bool) -> List[str]:
    """A table as text: 2-D as a grid, 1-D as axis / value pairs."""
    if raw:
        cells = [str(r) for r in d.raws(item, data)]
    else:
        dec = d.decimals(item)
        cells = [fmt(v, dec) for v in d.values(item, data)]
    x, y = (shown_axis(d, item, key, data) for key in "xy")
    out = []
    for key, a, n in (("x", x, item.cols), ("y", y, item.rows)):
        if a and n > 1:
            out.append(f"  {key}: {axis_name(d, item, key)}{f' [{a.unit}]' if a.unit else ''}" + (f"  ({a.note})" if a.note else ""))
    if item.rows > 1 and item.cols > 1:
        heads = [f"c{i}" for i in range(item.cols)]
        tops = x.texts if x else [""] * item.cols
        sides = [f"r{i} {t}".rstrip() for i, t in enumerate(y.texts if y else [""] * item.rows)]
        w = max(map(len, cells + heads + tops)) + 1
        side = max(map(len, sides))
        out.append("  " + " " * side + " |" + "".join(t.rjust(w) for t in heads))
        if x:
            out.append("  " + " " * side + " |" + "".join(t.rjust(w) for t in tops))
        for r in range(item.rows):
            out.append("  " + sides[r].ljust(side) + " |"
                       + "".join(t.rjust(w) for t in cells[r * item.cols:(r + 1) * item.cols]))
        return out
    axis, key = (x, "c") if item.cols > 1 else (y, "r")
    tops = axis.texts if axis else [""] * item.cells
    heads = [f"{key}{i}" for i in range(item.cells)]
    w = max(map(len, cells + heads + tops)) + 1
    per = max(1, (WIDTH - 9) // w)
    for i in range(0, item.cells, per):
        for name, texts in (("", heads), ("axis", tops), ("value", cells)) if axis else (("", heads), ("value", cells)):
            out.append(f"  {name:<6}|" + "".join(t.rjust(w) for t in texts[i:i + per]))
    return out


def value_text(d: Defs, item: Item, data: bytes, raw: bool = False) -> str:
    stored = d.raws(item, data)[0]
    if item.kind == "flag":
        return f"{'on' if stored & item.mask else 'off'} (bit mask 0x{item.mask:X} of 0x{stored:X})"
    if raw:
        return f"{stored} raw"
    if lost_factor(d, item):
        return f"{stored} raw (the definition writes its factor as {item.equation.text})"
    unit, state = item.unit(), item.state(data)
    return fmt(d.values(item, data)[0], d.decimals(item)) + (f" {unit}" if unit else "") + (f"  = {state!r}" if state else "")


def some(names: Sequence[str], n: int, sep: str = ", ") -> str:
    """'a, b, c and 4 more'."""
    return sep.join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def wrapped(names: Sequence[str], indent: str = "    ") -> List[str]:
    out, line = [], ""
    for n in names:
        if line and len(indent) + len(line) + 2 + len(n) > WIDTH:
            out.append(indent + line + ",")
            line = n
        else:
            line = f"{line}, {n}" if line else n
    return out + ([indent + line] if line else [])


# --------------------------------------------------------------------------- info


def checksum_line(c: md.Checksum) -> str:
    head = f"  {c.name:<20}" + (f" at 0x{c.at:05X}" if c.at >= 0 else "")
    if c.stored is None:
        return f"{head}: {c.why}"
    w = 2 * c.size
    text = f"{head}: stored 0x{c.stored:0{w}X}"
    if c.calculated is None:
        return f"{text}, not calculated: {c.why}"
    return f"{text}, calculated 0x{c.calculated:0{w}X}: {'match' if c.ok else 'MISMATCH'}"


def wrong_sum(c: md.Checksum) -> str:
    """What a wrong checksum means and what to do."""
    if c.name == "monitoring sum":
        text = ("bytes of +0x240-+0x7C7 (the _mon items) were changed without correcting it. Usual after TunerPro and MS45 Flasher, "
                "which corrects the CRC only [repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]. The DME then "
                "reports a monitoring fault [assumed: it checks the sum at run time]")
    else:
        text = ("bytes were changed after the last correction (an edited file that no flash tool has written yet), or this is a bad read: "
                "read again and compare")
    return text + (". Repair: apply with the changes file {\"changes\": []}, or with your next edit" if c.sure else
                   f". Not corrected by apply: {c.why}")


# injection valve constant in ms/(mg/stk) -> engine: a BMW assembly list for 4570LO00 [wiki: Siemens MS45], the same M54
# values in 4560BO00 and 4570LN00
ENGINES = ((0.32294, "M54B30"), (0.38584, "M54B25"), (0.33605, "M56B25"))


def engine_of(value: Optional[float]) -> str:
    return next((name for v, name in ENGINES if value is not None and abs(value / v - 1) < 0.0005), "")


def cmd_info(args) -> int:
    img = md.open_image(args.bin)
    print(f"{img.path}: {len(img.data)} bytes (0x{len(img.data):X})")
    md.need_family(img)
    print(f"family: {img.family}, {img.variant}, {img.size_text}"
          + ("" if img.family in md.VERIFIED else "  (not one of the families this tool was verified on)"))
    print(f"calibration ID: {img.calibration_id}")
    if img.full:
        if not img.program_id:
            print("program ID: no readable ID at 0x6031C")
        else:
            print(f"program ID: {img.program_id}" + ("" if md.same_family(img.program_family, img.family) else
                  "  MISMATCH: this calibration belongs to another program, its addresses do not match"))
    print("checksums:")
    sums = md.checksums(img)
    for c in sums:
        print(checksum_line(c))
    for c in sums:
        if c.ok is False:
            print(f"  {c.name.upper()} WRONG: {wrong_sum(c)}")
    print(f"  signature at 0x{img.start + md.SIG_AT:05X}: {md.signature(img).text}")
    if img.full or args.mpc:
        c = md.program_crc(img, md.open_mpc(args.mpc) if args.mpc else None)
        print(checksum_line(c))
        if c.ok is not None:
            print(f"  {args.mpc} " + ("belongs to this flash file" if c.ok else
                  "does NOT belong to this flash file, or one of the two was changed: the program needs both parts from one version"))
    if not args.definition:
        print(f"definition needed: {needed(img)}; give --def to test one")
    for path in args.definition or ():
        try:
            d = md.load_defs(path, img)
        except md.DefsError as e:
            print(f"does not fit: {e}")
            continue
        ok, why = d.fit()
        print(f"{path}: {d.kind}, {len(d.items)} items: {'fits' if ok else 'does not fit' if ok is False else 'cannot tell'} ({why})")
        if d.length_score[1] and "90 %" not in why:
            print(f"  that share is {100 * d.length_score[0] / d.length_score[1]:.0f} %: above 90 % the definition fits, one of another family "
                  f"reaches 16 % at most, anything between points to overwritten axes")
        item = d.only("c_fac_mff_ti_stnd_1", len(img.data)) if ok else None
        if item:
            v = d.values(item, img.data)[0]
            print(f"  injector constant {named(d, item)} = {fmt(v, 5)}: " + (f"the value of the {engine_of(v)}" if engine_of(v) else
                  "none of the stock values (0.32294 M54B30, 0.38584 M54B25, 0.33605 M56B25)"))
    return 0


# --------------------------------------------------------------------------- show, explain, search


def item_json(d: Defs, item: Item, data: bytes) -> dict:
    out: dict = {"name": item.name, "symbol": item.symbol, "address": f"0x{item.address:X}", "kind": item.kind,
                 "unit": item.unit(), "category": item.category, "rows": item.rows, "cols": item.cols,
                 "equation": item.equation.text}
    if notes_of(d, item):
        out["notes"] = [n[6:] for n in notes_of(d, item)]
    try:
        raws, values = d.raws(item, data), d.values(item, data)
    except md.DefsError as e:
        return {**out, "error": str(e)}
    nice = [None if v is None else float(f"{v:.9g}") for v in values]
    if item.state(data):
        out["state"] = item.state(data)
    if item.cells == 1:
        out.update(value=nice[0], raw=raws[0])
        return out
    for key in ("x", "y"):
        a = shown_axis(d, item, key, data)
        if a and (item.cols if key == "x" else item.rows) > 1:
            source = d.axis_source(getattr(item, key))
            out[key] = {"name": a.name, "unit": a.unit, "values": a.values if any(v is not None for v in a.values) else a.texts}
            if source:
                out[key]["address"] = f"0x{source.address:X}"
                out[key]["shared_with"] = [d.label(u) for u in d.axis_users(source) if u is not item]
            if a.note:
                out[key]["note"] = a.note
    c = item.cols
    out["values"] = [nice[r * c:(r + 1) * c] for r in range(item.rows)]
    out["raw"] = [raws[r * c:(r + 1) * c] for r in range(item.rows)]
    return out


def limited(items: List[Item], limit: int) -> List[Item]:
    if limit < 1:
        die(f"--limit {limit}: give 1 or more")
    return items[:limit]


def cmd_show(args) -> int:
    img = open_bin(args.bin)
    d = pair(img, args.definition)
    items, problems = resolve(d, args.names)
    exact = {id(i) for name in args.names for i in d.find(name)}
    room_left = {id(i) for i in limited([i for i in items if id(i) not in exact], args.limit)}
    shown = [i for i in items if id(i) in exact or id(i) in room_left]
    hidden = [d.label(i) for i in items if id(i) not in exact and id(i) not in room_left]
    if args.json:
        print(json.dumps({"file": str(img.path), "family": img.family, "calibration_id": img.calibration_id,
                          "items": [item_json(d, i, img.data) for i in shown],
                          "not_shown": hidden, "problems": problems},
                         ensure_ascii=False, indent=1))
        return 1 if problems else 0
    for item in shown:
        if item.problem:
            print(f"{d.label(item)}: cannot be decoded: {item.problem}")
            continue
        if item.kind == "axis" and item.fault:
            print(f"{item.name}: note: {item.fault}")
            continue
        try:
            if item.cells == 1:
                print(f"{named(d, item)} = {value_text(d, item, img.data, args.raw)}  [{item.category}]")
                for line in notes_of(d, item):
                    print(f"  {line}")
                continue
            raw = args.raw or lost_factor(d, item)
            unit = "raw" if raw else item.unit() or "no unit given"
            print(f"{named(d, item)}: {item.shape} (rows x columns), {unit}  [{item.category}]")
            if item.state(img.data):
                print(f"  = {item.state(img.data)!r}")
            for line in grid_lines(d, item, img.data, raw) + [f"  {n}" for n in notes_of(d, item)]:
                print(line)
        except md.DefsError as e:
            print(str(e))
    if hidden:
        print(f"... {len(hidden)} more items match (--limit {args.limit}):")
        print("\n".join(wrapped(hidden)))
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems or not shown else 0


def explain_lines(d: Defs, item: Item, data: Optional[bytes]) -> List[str]:
    out = [f"{named(d, item)}  ({item.kind}, {item.category})"]
    add = out.append
    if item.kind != "axis":
        add(f"  description: {item.description or '(none in the definition)'}")
    if item.problem:
        add(f"  cannot be decoded: {item.problem}")
        return out
    kind = f"{'signed' if item.signed else 'unsigned'} {8 * item.size}-bit"
    order = "" if item.size == 1 else ", low byte first" if item.little else ", high byte first"
    add(f"  address: {place(d, item)}, {item.shape} (rows x columns), {kind}{order}")
    unit = item.unit()
    if item.kind == "flag":
        add(f"  flag: bit mask 0x{item.mask:X}")
    else:
        add(f"  unit: {unit or '(none given)'}   equation: {item.equation.text}")
        span, step = d.storage_range(item), d.step(item)
        if span and not lost_factor(d, item):
            linear = d.linear(item) is not None
            add(f"  storable: {fmt(span[0])} .. {fmt(span[1])} {unit}".rstrip()
                + (f", step {step:.6g} (one count{'' if linear else ', mid range'})" if step else ""))
            if not linear:
                add("  the equation is not linear: the step changes over the range")
    for text, raw in item.states:
        add(f"  position {raw.hex(' ')}: {text}")
    for key, n in (("x", item.cols), ("y", item.rows)):
        axis = getattr(item, key)
        source = d.axis_source(axis) if n > 1 else None
        if n < 2 or not axis or item.kind == "axis" or (axis.own and axis.own.fault):
            continue
        if source is None:
            add(f"  {key} axis: {n} points, labels of the definition only: " + ", ".join(axis.labels[:16]) if any(axis.labels)
                else f"  {key} axis: {n} points, not in the definition")
            continue
        add(f"  {key} axis: {item.symbol or item.name}.{key} at {place(d, source)}{f' [{md.clean_unit(axis.units)}]' if md.clean_unit(axis.units) else ''}, {n} points")
        users = [u for u in d.axis_users(source) if u is not item]
        if users:
            add(f"    the same bytes are an axis of {len(users)} other table{'s' * (len(users) != 1)}; a change re-scales all:")
            out.extend(wrapped([d.label(u) for u in users], "      "))
        else:
            add("    used by this table only")
    users = d.axis_users(item)
    if users:
        add(f"  these bytes are an axis of {len(users)} table{'s' * (len(users) != 1)}:")
        out.extend(wrapped([d.label(u) for u in users]))
    same = [i for i in d.overlaps(item) if not i.problem]
    if same:
        add("  shares bytes with: " + ", ".join(f"{named(d, u)} ({u.equation.text})" for u in same))
    if in_sum(d, item):
        add("  lies in the range of the monitoring sum (+0x240-+0x7C7), which apply corrects before the CRC")
    out.extend(f"  {n}" for n in notes_of(d, item))
    if item.symbol in ("c_maf_max_diag", "c_maf_min_diag"):
        add("  note: the XDFs give c_maf_max_diag and c_maf_min_diag each other's description; the name and the value are right "
            "[xdf450: c_maf_max_diag]; [xdf451: c_maf_max_diag]")
    if data and item.cells == 1:
        add(f"  in this file: {value_text(d, item, data)}")
        if room(d, item, d.raws(item, data)[0]) and item.kind != "flag" and item.size > 1:
            add(f"  room: {room(d, item, d.raws(item, data)[0])}")
    elif data and not (item.kind == "axis" and item.fault):
        low, high = (fmt(v, d.decimals(item)) for v in extent(d.values(item, data)))
        add(f"  in this file: {low} .. {high} {unit}".rstrip())
        out.extend(grid_lines(d, item, data, lost_factor(d, item)))
    return out


def in_sum(d: Defs, item: Item) -> bool:
    return item.address - d.base < md.SUM_RANGE[1] and item.end - d.base > md.SUM_RANGE[0]


def extent(values: Sequence[Optional[float]]) -> Tuple[Optional[float], Optional[float]]:
    have = [v for v in values if v is not None]
    return (min(have), max(have)) if have else (None, None)


def definition(args, img: Optional[Image]) -> Defs:
    if img:
        return pair(img, args.definition)
    return md.load_defs(args.definition, family=args.family)


def cmd_explain(args) -> int:
    img = open_bin(args.bin) if args.bin else None
    d = definition(args, img)
    items, problems = resolve(d, args.names)
    print(f"definition: {d.path.name}, {d.kind}, {d.title!r}, family {d.family or 'not named'}")
    for item in limited(items, args.limit):
        print("\n".join(explain_lines(d, item, img.data if img else None)))
    if len(items) > args.limit:
        print(f"... {len(items) - args.limit} more items match (--limit)")
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


def cmd_search(args) -> int:
    d = definition(args, None)
    words = [w.lower() for w in args.words]
    hits = []
    for item in d.items:
        name = f"{item.name} {item.symbol}".lower()
        text = " ".join((name, item.description.lower(), item.category.lower()))
        if all(w in text for w in words):
            hits.append((sum(w in name for w in words), item))
    hits.sort(key=lambda h: -h[0])      # stable: names first, then definition order
    for item in limited([i for _, i in hits], args.limit):
        unit = item.unit()
        text = item.description if len(item.description) <= 110 else item.description[:107] + "..."
        print(f"{named(d, item)}  {item.shape}{f' {unit}' if unit else ''}  [{item.category}]" + (f"  {text}" if text else ""))
    if len(hits) > args.limit:
        print(f"... {len(hits) - args.limit} more (--limit)")
    if not hits:
        print("nothing found; every word must occur in the name, description or category", file=sys.stderr)
    return 0 if hits else 1


# --------------------------------------------------------------------------- diff


def cell_place(d: Defs, item: Item, data: bytes, index: int) -> str:
    row, col = divmod(index, item.cols)
    parts = []
    for key, n, i in (("y", item.rows, row), ("x", item.cols, col)):
        a = shown_axis(d, item, key, data) if n > 1 else None
        if a:
            parts.append(f"{a.texts[i]} {a.unit}".strip())
    return f"r{row} c{col}" + (f" ({', '.join(parts)})" if parts else "")


def cell_lines(d: Defs, item: Item, data: bytes, changed: Sequence[int], va: Sequence[Optional[float]],
               vb: Sequence[Optional[float]], decimals: Tuple[int, int], limit: int) -> List[str]:
    out = [f"  {cell_place(d, item, data, i)}: {fmt(va[i], decimals[0])} -> {fmt(vb[i], decimals[1])}" for i in changed[:limit]]
    if len(changed) > limit:
        out.append(f"  ... {len(changed) - limit} more cells (--cells)")
    return out


def change_summary(d: Defs, item: Item, va: Sequence[Optional[float]], vb: Sequence[Optional[float]],
                   changed: Sequence[int], data_a: bytes, data_b: bytes, limit: int) -> List[str]:
    dec, unit = d.decimals(item), item.unit()
    u = f" {unit}" if unit else ""
    if item.cells == 1 and (item.rounded or lost_factor(d, item)):
        p, q = d.raws(item, data_a)[0], d.raws(item, data_b)[0]
        text = f"raw {p} -> {q}" if lost_factor(d, item) else f"{fmt(va[0], dec)} -> {fmt(vb[0], dec)}{u}"
        return [f"{named(d, item)}: {text}" + (f", x {q / p:.4g}" if p and abs(d.linear(item)[1] if d.linear(item) else 0) < 1e-9 else "")]
    if item.kind == "flag" or item.states:
        a, b = ((value_text(d, item, x) if item.cells == 1 else item.state(x) or "a value no position stands for")
                for x in (data_a, data_b))
        return [f"{named(d, item)}: {a} -> {b}"]
    if item.cells == 1:
        return [f"{named(d, item)}: {fmt(va[0], dec)} -> {fmt(vb[0], dec)}{u}"]
    if lost_factor(d, item):
        return [f"{named(d, item)}: {len(changed)} of {item.cells} cells differ; the definition has lost their factor (show --raw)"]
    deltas = [vb[i] - va[i] for i in changed if va[i] is not None and vb[i] is not None]
    text = f"{named(d, item)}: {len(changed)} of {item.cells} {'points' if item.kind == 'axis' else 'cells'}"
    if deltas:
        lo, hi = min(deltas), max(deltas)
        sign = (lambda v: ("+" if v > 0 else "") + fmt(v, dec))
        text += f", {sign(lo)}{u}" if fmt(lo, dec) == fmt(hi, dec) else f", {sign(lo)} .. {sign(hi)}{u}"
        rel = [100 * (vb[i] / va[i] - 1) for i in changed if va[i] and vb[i] is not None]
        if len(rel) == len(changed) and min(v for v in va if v is not None) > 0:
            text += f" ({min(rel):+.1f} .. {max(rel):+.1f} %)"
    out = [text]
    users = d.axis_users(item)
    if users:
        out.append(f"  an axis: re-scales {some([d.label(i) for i in users], 12)}")
    return out + cell_lines(d, item, data_b, changed, va, vb, (dec, dec), limit)


def area_of(img: Image, at: int) -> str:
    start, end = img.cal_area
    if start <= at < end:
        return "calibration" if at >= start + 0x200 else "calibration header"
    return "program" if at >= md.PROG_START else "area below the calibration" if at < start else "area after the calibration"


def outside_ranges(img: Image, a: bytes, b: bytes, cover: bytearray) -> Dict[str, List[Tuple[int, int, int]]]:
    """Changed bytes with a bit that no item shows: area -> (first, last, changed bytes); gaps up to 8 are joined."""
    out: Dict[str, List[Tuple[int, int, int]]] = {}
    for block in range(0, len(a), 4096):
        if a[block:block + 4096] == b[block:block + 4096]:
            continue
        for i in range(block, min(block + 4096, len(a))):
            if (a[i] ^ b[i]) & ~cover[i]:
                runs = out.setdefault(area_of(img, i), [])
                if runs and i - runs[-1][1] <= 8:
                    runs[-1] = (runs[-1][0], i, runs[-1][2] + 1)
                else:
                    runs.append((i, i, 1))
    return out


def changed_cells(item: Item, a: bytes, b: bytes) -> List[int]:
    """Cells whose stored value differs; of a flag only its own bits count."""
    if a[item.address:item.end] == b[item.address:item.end]:
        return []
    bits = item.mask if item.kind == "flag" else -1
    return [i for i, at in enumerate(range(item.address, item.end, item.size)) if (item.read(a, at) ^ item.read(b, at)) & bits]


def same_along(item: Item, raws: Sequence[int], key: str) -> bool:
    """True when the table has the same value all along this axis: then its points do not matter."""
    rows = [tuple(raws[r * item.cols:(r + 1) * item.cols]) for r in range(item.rows)]
    return len(set(rows if key == "y" else zip(*rows))) == 1


def moved_axes(d: Defs, item: Item, a: bytes, b: bytes) -> List[str]:
    """'x' and 'y' of the axes whose points differ between two files, if the table varies along them."""
    out = []
    for key, n in (("x", item.cols), ("y", item.rows)):
        source = d.axis_source(getattr(item, key)) if n > 1 else None
        if source and source.end <= len(a) and changed_cells(source, a, b) \
                and not all(same_along(item, d.raws(item, data), key) for data in (a, b)):
            out.append(key)
    return out


def resampled(d: Defs, item: Item, a: bytes, b: bytes) -> List[float]:
    """Table b read where the cells of a lie. ValueError with the reason when that cannot be done."""
    vb = d.values(item, b)
    points = []
    for key, n in (("x", item.cols), ("y", item.rows)):
        old, new = ((v.values if v and None not in v.values else list(range(n))) for v in (
            d.axis(item, key, data) for data in (a, b)))
        if any(q < p for p, q in zip(new, new[1:])):
            raise ValueError("an axis does not rise")
        points.append((old, new))
    if None in d.values(item, a) or None in vb:
        raise ValueError("cells without a value")
    (xa, xb), (ya, yb) = points
    return [grid(xb, yb, vb, x, y) for y in ya for x in xa]


def at_old_points(d: Defs, item: Item, a: bytes, b: bytes) -> str:
    """'at the old points -0.4 .. +5.2 °CRK': table b read where the cells of a lie, minus those cells."""
    try:
        off = [q - p for p, q in zip(d.values(item, a), resampled(d, item, a, b))]
    except ValueError as e:
        return f"not compared: {e}"
    dec, unit = d.decimals(item), item.unit()
    if max(map(abs, off)) <= (d.step(item) or 0.0) * 1.001:
        return "the same within one count at the old points"
    return "at the old points {} .. {} {}".format(*(("+" if v > 0 else "") + fmt(v, dec) for v in (min(off), max(off))),
                                                  unit).rstrip()


def through_wrong_address(d: Defs, item: Item, a: bytes, b: bytes) -> Tuple[str, int]:
    """(text, the uncorrected address) when the cells there were multiplied by one factor and those at the right address were not:
    somebody edited the table through a definition with the wrong address. ('', 0) otherwise."""
    at = item.address - item.moved
    if not item.moved or item.kind == "flag" or at < 0 or at + item.end - item.address > min(len(a), len(b)) \
            or not (lost_factor(d, item) or proportional(d, item)):
        return "", 0

    def scaled(start: int) -> Tuple[int, int, float]:
        """(cells that follow the middle ratio, changed cells, the ratio)"""
        pairs = [(item.read(a, k), item.read(b, k)) for k in range(start, start + item.end - item.address, item.size)]
        pairs = [(p, q) for p, q in pairs if p != q and p > 0]
        ratio = statistics.median(q / p for p, q in pairs) if pairs else 1.0
        return sum(abs(q - p * ratio) <= 1.5 for p, q in pairs), len(pairs), ratio

    (hits, n, ratio), (right, m, _) = scaled(at), scaled(item.address)
    if n < 6 or hits < 0.9 * n or abs(ratio - 1) < 0.004 or right >= 0.9 * m:
        return "", 0
    return (f"x {ratio:.3g} in {hits} of {item.cells} cells at 0x{at:X}: edited through the wrong address, so the cells here are scrambled. "
            f"Restore 0x{min(at, item.address):X}-0x{max(at + item.end - item.address, item.end) - 1:X} from A, then edit at "
            f"0x{item.address:X}"), at


# items that belong to the injector and do not follow from its constant [wiki: Siemens MS45#Non Stock Injector Maps]
INJECTOR_REST = ("ip_ti_add_dly", "c_ti_min", "c_ti_min_thd")


def injector_lines(d: Defs, a: bytes, b: bytes) -> List[str]:
    """The injector constant moved by 2 % or more and the dead time or the minimum time stayed."""
    item = d.only("c_fac_mff_ti_stnd_1", len(a))
    if not item:
        return []
    old, new = (d.values(item, data)[0] for data in (a, b))
    rest = [i for i in (d.only(n, len(a)) for n in INJECTOR_REST) if i]
    same = [d.label(i) for i in rest if not changed_cells(i, a, b)]
    if not old or not new or abs(new / old - 1) < 0.02 or not same or (engine_of(old) and engine_of(new)):
        return []
    return [f"INJECTOR CONSTANT x{new / old:.3f}, unchanged: {', '.join(same)}. Right only if the new injectors have the same dead "
            f"time and minimum time [wiki: Siemens MS45#Non Stock Injector Maps]"]


def rounded_lines(names: Sequence[str]) -> List[str]:
    if not names:
        return []
    return [f"factor rounded in the definition, compare ratios, not absolute values: {len(names)}",
            *wrapped(names)]


def only_these(names: Sequence[str]) -> Callable[[Item], bool]:
    globs = [n.lower() for n in names]
    return lambda item: not globs or any(fnmatchcase(n.lower(), g) for n in (item.name, item.symbol) for g in globs)


def cmd_diff(args) -> int:
    if args.cells < 0 or args.places < 0:
        die("--cells and --places: give 0 or more")
    a, b = open_bin(args.a), open_bin(args.b)
    if args.def_b or not md.same_family(a.family, b.family):
        return diff_families(args, a, b)
    if len(a.data) != len(b.data):
        print("note: a full and a partial file: only the calibration is compared, addresses are those of a partial")
        a, b = (md.image_from_bytes(i.cal, i.path) for i in (a, b))
    d = pair(a, args.definition)
    print(f"A {a.path}: {a.calibration_id}\nB {b.path}: {b.calibration_id}\n{a.size_text}, definition {d.path.name}")
    if a.data == b.data:
        print("identical")
        return 0
    wanted = only_these(args.only)
    groups: Dict[str, List[str]] = {}
    count = 0
    axes: List[List[str]] = []
    left: List[str] = []
    rounded: List[str] = []
    guarded = fixed_bytes(a)
    strays: List[Tuple[int, int]] = []          # bytes written through a wrong address
    for item in d.items + d.axes:
        if item.problem or (item.kind == "axis" and item.fault) or item.end > len(a.data) or touches(item, guarded) or not wanted(item):
            continue
        moved = moved_axes(d, item, a.data, b.data) if item.cells > 1 else []
        changed = changed_cells(item, a.data, b.data)
        if not changed:
            if moved:
                left.append(f"{named(d, item)}: {' and '.join(moved)}; {at_old_points(d, item, a.data, b.data)}")
            continue
        va, vb = d.values(item, a.data), d.values(item, b.data)
        lines = change_summary(d, item, va, vb, changed, a.data, b.data, args.cells)
        text, at = through_wrong_address(d, item, a.data, b.data)
        if text:
            strays.append((at, at + item.end - item.address))
            behind = [k for k in range(*strays[-1]) if not item.address <= k < item.end and a.data[k] != b.data[k]]
            lines.insert(1, f"  {text}" + (f". The changed byte{'s' * (len(behind) != 1)} at {', '.join(f'0x{k:X}' for k in behind[:4])} next "
                                           f"to the table belong{'s' * (len(behind) == 1)} to the same write" if behind else ""))
        lines += [f"  {n}" for n in ([f"note: {item.note}"] if item.moved else []) + doubts_of(d, item)]
        if item.kind == "axis":
            axes.append(lines)
            continue
        count += 1
        if item.rounded:
            rounded.append(d.label(item))
        if moved:
            lines.insert(1, f"  on a moved axis ({' and '.join(moved)}); {at_old_points(d, item, a.data, b.data)}")
        groups.setdefault(item.category, []).extend(lines)
    only = " (of those --only names)" if args.only else ""
    print(f"AXES CHANGED: {len(axes)}{only}")
    for lines in axes:
        for line in lines:
            print(f"  {line}")
    print(f"CONTENT CHANGED: {count} item{'s' * (count != 1)}{only}")
    for name in sorted(groups):
        print(name)
        for line in groups[name]:
            print(f"  {line}")
    if left:
        print(f"AXIS MOVED, CELLS NOT RESAMPLED: {len(left)}. The cells kept their numbers but now apply at other points; 'at "
              f"the old points' is how far the table is off where the old points were")
        for line in left:
            print(f"  {line}")
    for line in rounded_lines(rounded) + injector_lines(d, a.data, b.data):
        print(line)
    if args.only:
        return 0
    cover = d.coverage(len(a.data))
    for first, last in strays:
        cover[first:last] = b"\xFF" * (last - first)
    differ = []
    for name, first, last in guarded:
        cover[first:last] = b"\xFF" * (last - first)
        if a.data[first:last] != b.data[first:last]:
            differ.append(name)
    if differ:
        print(f"differ too: {', '.join(differ)} (normal after an edit; info says if they are right)")
    outside = outside_ranges(a, a.data, b.data, cover)
    if not outside:
        print("no changed bytes outside the items of the definition")
    for area, runs in outside.items():
        print(f"changed bytes in the {area} that no item covers: {sum(r[2] for r in runs)} in {len(runs)} place"
              f"{'s' * (len(runs) != 1)}")
        for first, last, _ in runs[:args.places]:
            text = f"  0x{first:05X}" + (f"-0x{last:05X} ({last - first + 1} bytes)" if last > first else "")
            if last - first < 8:
                text += f": {a.data[first:last + 1].hex(' ')} -> {b.data[first:last + 1].hex(' ')}"
            print(text)
        if len(runs) > args.places:
            print(f"  ... {len(runs) - args.places} more (--places)")
    return 0


def fixed_bytes(img: Image) -> List[Tuple[str, int, int]]:
    """(name, first, end) of the bytes that apply never takes from a changes file: IDs, checksums, signature."""
    s = img.start
    out = [("calibration ID", s + md.ID_AT, s + md.ID_AT + 17), ("signature", s + md.SIG_AT, s + md.SIG_AT + 64)]
    return out + [(c.name, c.at, c.at + c.size) for c in md.checksums(img) if c.at >= 0]


def touches(item: Item, ranges: Sequence[Tuple[str, int, int]]) -> str:
    return next((name for name, a, b in ranges if item.address < b and a < item.end), "")


@dataclass
class Side:
    d: Defs
    item: Item
    data: bytes

    def __post_init__(self) -> None:
        self.raws = self.d.raws(self.item, self.data)
        self.values = self.d.values(self.item, self.data)
        self.step = self.d.step(self.item) or 0.0
        self.dec = md.decimals_for(self.step)

    def at(self, raw: int) -> Optional[float]:
        try:
            return self.d.physical(self.item, raw)
        except md.EquationError:
            return None


def grid(xs: Sequence[float], ys: Sequence[float], cells: Sequence[float], x: float, y: float) -> float:
    """A table read at x, y; rows follow each other in cells."""
    return sum(wx * wy * cells[r * len(xs) + c] for r, wy in md.weights(ys, y) for c, wx in md.weights(xs, x))


UNITS = {"kg/hr": "kg/h", "degc": "°c", "(°c)": "°c", "1/min": "rpm", "seconds": "s", "volts": "v"}


def other_units(a: str, b: str) -> str:
    """The definitions spell units differently ('mg/stk', 'mg/stroke'); '' when they mean the same or one is missing."""
    p, q = (UNITS.get(md.unit_key(u), md.unit_key(u)) for u in (a, b))
    return "" if p == q or not p or not q else f"{a} / {b}, not converted"


def same_scale(a: Side, b: Side) -> bool:
    """Equal meaning of equal stored numbers. Coefficients rounded differently count as equal
    (0.00024414063 and 0.000244): they stay within a count or 0.1 % over the whole range."""
    if (a.item.size, a.item.signed, a.item.kind) != (b.item.size, b.item.signed, b.item.kind):
        return False
    zero = a.at(0)
    for raw in (*a.item.raw_range(), 0):
        p, q = a.at(raw), b.at(raw)
        if (p is None) != (q is None):
            return False
        if p is not None and abs(p - q) > max(1.001 * min(a.step, b.step), 1e-3 * abs(p - (zero or 0.0))) + 1e-12:
            return False
    return True


def ratio_text(a: Side, b: Side) -> str:
    text = f"A {a.item.equation.text}, B {b.item.equation.text}"
    if (a.item.size, a.item.signed) != (b.item.size, b.item.signed):
        text += "; stored as " + " and ".join(f"{'signed' if s.item.signed else 'unsigned'} {8 * s.item.size}-bit"
                                              for s in (a, b))
    elif a.step and b.step:
        ratio = b.step / a.step
        text += "; same size of a count, other offset" if abs(ratio - 1) < 1e-3 \
            else f"; one count is {ratio:.4g} times as much in B"
    return text


def axes_differ(a: Side, b: Side) -> List[str]:
    out = []
    for key, n in (("x", a.item.cols), ("y", a.item.rows)):
        p, q = (s.d.axis_source(getattr(s.item, key)) for s in (a, b))
        if n < 2 or not p or not q:
            continue                # labels typed into the definition say nothing about the file
        vp, vq = a.d.axis(a.item, key, a.data), b.d.axis(b.item, key, b.data)
        tol = max(a.d.step(p) or 0.0, b.d.step(q) or 0.0) * 1.001 + 1e-9        # one count of the coarser axis
        far = [i for i, (v, w) in enumerate(zip(vp.values, vq.values))
               if (v is None) != (w is None) or (v is not None and abs(v - w) > max(tol, 1e-3 * abs(v)))]
        if far:
            i = far[0]
            out.append(f"{key} axis differs at {len(far)} of {n} points, first {key}{i}: {vp.texts[i]} against "
                       f"{vq.texts[i]} {vp.unit}".rstrip())
    return out


def diff_families(args, a: Image, b: Image) -> int:
    """Two families, or two definitions, matched by item name and compared in physical units."""
    other = args.def_b or args.definition       # one RomRaider file holds several families
    da, db = pair(a, args.definition), pair(b, other)
    print(f"A {a.path}: {a.calibration_id}, {a.size_text}, {da.path.name}\n"
          f"B {b.path}: {b.calibration_id}, {b.size_text}, {db.path.name}")
    wanted = only_these(args.only)
    by_title = da.kind == db.kind

    def named_items(d: Defs) -> Dict[str, List[Item]]:
        out: Dict[str, List[Item]] = {}
        for i in d.items:
            if wanted(i):
                out.setdefault((i.name if by_title else i.symbol or i.name).lower(), []).append(i)
        return out

    na, nb = named_items(da), named_items(db)
    names = [n for n in na if n in nb]
    only_a, only_b = ([d.label(i) for n, hits in mine.items() if n not in others for i in hits]
                      for d, mine, others in ((da, na, nb), (db, nb, na)))
    ambiguous, broken, shapes, units, axes_off, raw_equal, twins = [], [], [], [], [], [], []
    rounded: List[str] = []
    changed: Dict[str, List[str]] = {}
    rescaled: Dict[str, List[str]] = {}
    same = values = 0
    guarded = fixed_bytes(a), fixed_bytes(b)
    for name in names:
        ha, hb = na[name], nb[name]
        if len(ha) > 1 or len(hb) > 1:
            ambiguous.append(f"{ha[0].name}: A " + ", ".join(f"0x{i.address:X}" for i in ha) + "; B "
                             + ", ".join(f"0x{i.address:X}" for i in hb))
            continue
        ia, ib = ha[0], hb[0]
        if touches(ia, guarded[0]) or touches(ib, guarded[1]):
            continue
        try:
            sa, sb = Side(da, ia, a.data), Side(db, ib, b.data)
        except md.DefsError as e:
            broken.append(str(e))
            continue
        flat = min(ia.rows, ia.cols) == 1 and min(ib.rows, ib.cols) == 1    # 1x16 and 16x1 are the same list
        scale_equal = same_scale(sa, sb)
        if ia.cells != ib.cells or (ia.shape != ib.shape and not flat):
            shapes.append(f"{ia.name}: {ia.shape} against {ib.shape}" + ("" if scale_equal else f"; {ratio_text(sa, sb)}"))
            continue
        if other_units(ia.unit(), ib.unit()):
            units.append(f"{ia.name}: {other_units(ia.unit(), ib.unit())}")
        off = axes_differ(sa, sb) if ia.shape == ib.shape else []
        if ia.cells > 1 and sa.raws == sb.raws and len(set(sa.raws)) > 1 and (off or not scale_equal):
            twins.append(f"{ia.name} ({', '.join(['scale'] * (not scale_equal) + ['axis'] * bool(off))})")
        tail = " (axes differ, see AXES DIFFER: the cells are not at the same points)" if off else ""
        tol = max(sa.step, sb.step) * 1.001 + 1e-9      # one count of the coarser side
        moved = [i for i, (p, q) in enumerate(zip(sa.values, sb.values))
                 if (p != q if ia.kind == ib.kind == "flag" else    # its raw value holds the neighbours' bits too
                     sa.raws[i] != sb.raws[i] if scale_equal else
                     p is None or q is None or abs(p - q) > tol)]
        if off:
            axes_off.append(f"{ia.name}: {'; '.join(off)}; " + ("cells differ too" if moved else "cells equal"))
        if not moved:
            if scale_equal:
                same += 1
            else:
                rescaled.setdefault(ratio_text(sa, sb), []).append(ia.name)
            continue
        if not scale_equal and sa.raws == sb.raws:
            i = max(moved, key=lambda k: abs((sa.values[k] or 0) - (sb.values[k] or 0)))
            raw_equal.append(f"{ia.name}: {ratio_text(sa, sb)}; e.g. raw {sa.raws[i]} is {fmt(sa.values[i], sa.dec)} in "
                             f"A, {fmt(sb.values[i], sb.dec)} in B {ia.unit()}".rstrip() + tail)
            continue
        values += 1
        if ia.rounded or ib.rounded:
            rounded.append(ia.name)
        lines = version_lines(sa, sb, moved, args.cells)
        lines[0] += tail
        lines += [f"  {side} {n}" for side, d, i in (("A", da, ia), ("B", db, ib)) for n in doubts_of(d, i)]
        if not scale_equal:
            lines.insert(1, f"  the equations differ too: {ratio_text(sa, sb)}")
        changed.setdefault(ia.category, []).extend(lines)

    def block(title: str, lines: Sequence[str]) -> None:
        if lines:
            print(f"{title}: {len(lines)}")
            for line in lines:
                print(f"  {line}")

    print(f"{len(names)} names in both definitions; {same} equal")
    if twins:
        print(f"the same stored numbers with another scale or other axis points in B: {len(twins)}. They mean something else there; "
              f"stock files have some too")
        for line in wrapped(twins):
            print(line)
    block("AXES DIFFER (points more than one count apart)", axes_off)
    block("RAW EQUAL, PHYSICAL DIFFERS (same stored numbers, different equation: the two definitions disagree about the "
          "scale, or the firmware reads them differently)", raw_equal)
    if rescaled:
        print(f"PHYSICAL EQUAL, SCALE DIFFERS (same value within one count, other stored numbers; copy these as physical "
              f"values, never as bytes): {sum(map(len, rescaled.values()))}")
        for text, items in sorted(rescaled.items(), key=lambda p: -len(p[1])):
            print(f"  {text}: {len(items)}")
            for line in wrapped(items):
                print(line)
    if changed:
        print(f"CONTENT DIFFERS: {values}")
        for cat in sorted(changed):
            print(cat)
            for line in changed[cat]:
                print(f"  {line}")
    for line in rounded_lines(rounded):
        print(line)
    block("SHAPE DIFFERS, not compared cell by cell", shapes)
    block("units differ", units)
    block("AMBIGUOUS names, not compared (show name@0xADDRESS)", ambiguous)
    block("not decoded", broken)
    for side, only in (("A", only_a), ("B", only_b)):
        print(f"only in the definition of {side}: {len(only)}" + ("" if args.missing or not only else " (--missing lists them)"))
        if args.missing:
            for line in wrapped(only):
                print(line)
    print("Families keep an item at different addresses: carry values over by name and unit with apply, never as bytes.")
    return 0


def version_lines(sa: Side, sb: Side, moved: Sequence[int], limit: int) -> List[str]:
    unit = sa.item.unit()
    u = f" {unit}" if unit else ""
    if sa.item.cells == 1:
        return [f"{sa.item.name}: {fmt(sa.values[0], sa.dec)} -> {fmt(sb.values[0], sb.dec)}{u}"]
    deltas = [sb.values[i] - sa.values[i] for i in moved if sa.values[i] is not None and sb.values[i] is not None]
    text = f"{sa.item.name}: {len(moved)} of {sa.item.cells} cells"
    if deltas:
        text += f", {min(deltas):+.4g} .. {max(deltas):+.4g}{u}"
    return [text] + cell_lines(sa.d, sa.item, sa.data, moved, sa.values, sb.values, (sa.dec, sb.dec), limit)


# --------------------------------------------------------------------------- check


WIKI = "wiki: Siemens MS45#"

# Pairs for the two cylinder banks, sensor tracks or switches of one kind that hold the same value in all 72 distinct images
# of 4560BO00 and 4570LO00 [bin: 4560BO00*, 4570LO00*]. '#' stands for 1 and 2.
PAIRS = ("c_fac_mff_ti_stnd_#", "lc_lsh_down_#", "lc_inh_lsh_up_cll_ctl_#", "lc_lsh_up_cll_ctl_#", "c_ttip_ls_up_set_#",
         "c_v_tps_max_diag_#", "c_v_tps_min_diag_#", "c_v_pvs_min_diag_#", "c_abc_inc_tps_#", "c_abc_max_tps_#",
         "c_abc_inc_pvs_#", "c_abc_max_pvs_#", "c_abc_inc_v_ref_#", "c_t_ti_dly_fl_#", "c_t_ti_dly_fl_at_#",
         "c_fac_tco_ex_teg_down_#", "c_fac_tco_ex_teg_wall_down_#", "c_fac_tco_ex_teg_wall_up_#", "c_egy_teg_end_sp_up_#",
         "ip_crlc_teg_dec_up_#", "ip_crlc_teg_wall_dec_up_#", "ip_crlc_teg_wall_inc_up_#", "fmy_id_vls_down_max_#.c_err_clas",
         "fmy_id_vls_down_min_#.c_err_clas", "fmy_id_vls_down_min_cold_#.c_err_clas", "fmy_id_vls_down_oc_#.c_err_clas",
         "fmy_id_lsh_up_#.c_err_clas", "fmy_id_lsh_down_#.c_err_clas", "fmy_id_ls_down_swt_#.c_err_clas",
         "fmy_id_ls_down_pue_#.c_err_clas", "fmy_id_obd2_lsh_down_#.c_err_clas", "fmy_id_cat_diag_#.c_err_clas",
         "fmy_id_chk_ls_down_#.c_err_clas", "fmy_id_fsd_#.c_err_clas", "fmy_id_knks_#.c_err_clas", "fmy_id_tps_#.c_err_clas",
         "fmy_id_pvs_#.c_err_clas")
PAIRS_450 = ("ip_lamb_bas_#",)      # equal in MS45.0 only: 27 of 33 images of 4570LO00 hold two different maps

# (item, direction of its stored numbers in all images, what it is)
CURVES = (("id_maf_tab", 1, "MAF sensor"), ("ip_tco__v_tco", -1, "coolant temperature sensor"),
          ("ip_tia__v_tia", -1, "intake air temperature sensor"), ("ip_toil__v_toil", -1, "oil temperature sensor"),
          ("ip_amp_raw_1__v_amp", 1, "ambient pressure sensor"), ("ip_amp_raw_2__v_amp", 1, "ambient pressure sensor"),
          ("ip_ti_add_dly", -1, "injector dead time"), ("ip_lamb", 1, "wideband sensor"))

# maps that vary in every image; one with a single value everywhere was wiped or flattened
NEVER_FLAT = ("ip_iga_bas_ron_98__n__maf", "ip_iga_bas_ron_91__n__maf", "ip_iga_bas__n__maf", "ip_iga_ref__n__maf", "ip_maf_sp",
              "ip_tqi_ref__n__maf", "ip_tqi_ref_mon", "ip_tqi_ref_mon2", "ip_fac_tq_req_driv", "ip_fac_tq_req_driv_mon",
              "ip_eff_vol_slop_cam_vo", "ip_eff_vol_slop_cam_vo_vim", "ip_eff_vol_ofs", "ip_eff_vol_ofs_vim", "ip_mff_cst",
              "ip_cam_sp_1_in_pl__n__maf_ivvt", "ip_cam_sp_2_in_pl__n__maf_ivvt", "ip_cam_sp_1_ex_pl__n__maf_ivvt",
              "ip_cam_sp_2_ex_pl__n__maf_ivvt", "ip_lamb_fl__n", "ip_mff_cor_1", "ip_mff_cor_2")
FLAT_TUNE = {"ip_lamb_fl__n": (0.6, 1.1)}     # one value in this range is a tune (one full load lambda for all speeds), not a wipe

# axes without a length field in stock files: the definitions give them a wrong address
KNOWN_FAULTS = ("fmy_id_", "ip_crlc_lam_mv_lpf_cp.", "ip_t_dly_raw_obd2_lsh_up.", "ip_tq_lim_a")
FOLDED_AXIS = "ip_tq_add_conv_n_grd.y"      # changes direction in every stock image

# fault counters of the torque monitoring that count in every image; an increment of 0 never sets the fault
MONITOR_STEPS = tuple(f"c_abc_inc_{k}_mon" for k in (
    "conv", "maf", "n_32", "pvs_ratio", "tps_ratio", "tq_dif_i_is", "tq_dif_p_d_is", "tq_loss", "tq_max_clu", "tq_min_clu",
    "tqi_av", "tqi_n_max")) + ("c_abc_inc_tqi_av_mon2", "c_abc_inc_tqi_n_max_mon2")


def wiped_regions(img: Image, d: Optional[Defs]) -> List[str]:
    """Flat maps (they need a definition), long runs of one byte, a missing end."""
    out = []
    for name in NEVER_FLAT if d else ():
        hits = [i for i in d.find(name) if not i.problem and not i.fault and i.end <= len(img.data)]
        raws = d.raws(hits[0], img.data) if hits else []
        if len(set(raws)) == 1:
            item = hits[0]
            value = d.values(item, img.data)[0]
            low, high = FLAT_TUNE.get(name, (1, 0))
            if value is not None and low <= value <= high:
                continue
            out.append(f"{d.label(item)}: all {item.cells} cells hold {fmt(value, 3)} {item.unit()} (raw {raws[0]}); it "
                       f"varies in every stock image: wiped or flattened")
    if img.family in ("4560BG20", "4570LG23"):
        return out                          # another layout with a large unused part
    cal, first = img.cal, 0x200
    used = len(cal.rstrip(b"\xFF"))
    for fill, most in ((0xFF, 177), (0x00, 1512)):      # longest runs in the images of the other families
        for m in re.finditer(b"\\x%02x{%d,}" % (fill, most + 80), cal[first:used]):
            a, b = (img.start + first + k for k in m.span())
            hit = [d.label(i) for i in d.items if i.address < b and a < i.end] if d else []
            out.append(f"0x{a:X}-0x{b - 1:X}: {b - a} bytes of {fill:02X} (stock images: at most {most} in a row): a wiped region"
                       + (f". It holds {some(hit, 6) or 'no item of this definition'}" if d else ""))
    if used < 0x14000:
        out.append(f"nothing but FF from 0x{img.start + used:X} on; stock calibrations of this layout go on to 0x{img.start + 0x15000:X}: "
                   f"the end is missing")
    return out


# Values no tune asks for, as stored numbers: (names, lowest, highest, stock, usual cause). Stock: all distinct images of
# 4560BO00 and 4570LO00. The limits lie well outside them.
FAR = (
    (("id_iga_dec_knk_1__n", "id_iga_dec_knk_2__n"), 0, 40, "3 .. 4.9 °CRK",
     "MS43 stores this step as a negative byte: 3 degrees are F8 there and 08 here. Copy displayed values, not bytes "
     "[xdf450: id_iga_dec_knk_1__n]; [xdf451: id_iga_dec_knk_1__n]"),
    (("c_toil_*", "ip_toil_max_ivvt*"), 0, 210, "oil temperatures up to 160 °C",
     "MS43 stores oil temperatures as raw x 0.796 - 48, MS45 as raw - 40: copy displayed values, not bytes "
     "[xdf450: c_toil_max_ect]; [xdf451: c_toil_max_ect]"),
    (("ip_ti_add_dly",), 32768 - 250, 32768 + 2500, "0.04 .. 4.4 ms",
     "The dead time stands as raw x 0.004 - 131.072 ms here: enter ms, not bytes of another ECU [xdf450: ip_ti_add_dly]; [xdf451: ip_ti_add_dly]"),
)


# fuel mass over coolant temperature while cranking and before it, and the limit of the after-start mass
COLD_FUEL = ("ip_mff_cst", "ip_mffpr_cst", "ip_mff_lgrd_ast")


def one_factor(old: Sequence[int], new: Sequence[int], size: int) -> Optional[float]:
    """The factor, if all points were multiplied by the same one and rounded; 1 count of play for two-byte points."""
    play, low, high = 0.6 if size == 1 else 1.0, 0.0, math.inf
    for p, q in zip(old, new):
        if p <= 0:
            if q != p:
                return None
            continue
        low, high = max(low, (q - play) / p), min(high, (q + play) / p)
    if low > high or not math.isfinite(high):
        return None
    top = max(range(len(old)), key=lambda i: old[i])
    return min(max(new[top] / old[top], low), high)


class Checker:
    """Contradictions between values of one file. Every rule names its source; limits that no source gives are the
    spread over the distinct community images (39 of 4560BO00, 33 of 4570LO00, 5 of 4560BN00, 7 of 4570LN00, 3 of 4560BL30, 2 of 4560BL00)."""

    def __init__(self, img: Image, d: Defs):
        self.img, self.d, self.data = img, d, img.data
        self.findings: List[Tuple[str, str]] = []       # level, text
        self.skipped: List[str] = []
        self.held: List[str] = []                       # comparisons worth a line although nothing is wrong

    def item(self, name: str) -> Optional[Item]:
        """The item, or the first of several views of the same bytes."""
        hits = [i for i in self.d.find(name) if not i.problem and i.end <= len(self.data)]
        return hits[0] if hits and all((i.address, i.end) == (hits[0].address, hits[0].end) for i in hits) else None

    def values(self, item: Optional[Item]) -> Optional[List[float]]:
        v = self.d.values(item, self.data) if item else None
        return v if v and all(x is not None for x in v) else None

    def one(self, name: str) -> Optional[float]:
        v = self.values(self.item(name))
        return v[0] if v else None

    def table(self, name: str) -> Optional[Tuple[Item, List[float], List[float], List[float]]]:
        """(item, x points, y points, cells) of a map whose axes are in the file and rise."""
        item = self.item(name)
        v = self.values(item)
        if not v:
            return None
        axes = [self.d.axis(item, k, self.data) if self.d.axis_source(getattr(item, k)) else None for k in "xy"]
        if not all(axes) or any(None in a.values or any(q < p for p, q in zip(a.values, a.values[1:])) for a in axes):
            return None
        return item, axes[0].values, axes[1].values, v

    def bad(self, text: str) -> None:
        self.findings.append(("CONTRADICTION", text))

    def note(self, text: str) -> None:
        self.findings.append(("note", text))

    # -- rules

    def ids(self) -> None:
        if self.img.program_id and not md.same_family(self.img.program_family, self.img.family):
            self.bad(f"the program is {self.img.program_id}, the calibration {self.img.calibration_id}: items lie at other addresses "
                     f"in other families")

    def sums(self) -> None:
        for c in md.checksums(self.img):
            if c.ok is False:
                self.bad(f"{c.name} at 0x{c.at:X}: stored 0x{c.stored:0{2 * c.size}X}, right 0x{c.calculated:0{2 * c.size}X}: {wrong_sum(c)}")
            elif c.ok is None:
                self.skipped.append(f"{c.name}: {c.why}")
        s = md.signature(self.img)
        if s.valid is False:
            self.note(f"signature: bytes changed since signing. The DME checks it when it is flashed over OBD [{WIKI}Checksums and "
                      f"Signatures]; {SIGNING}")

    def axes(self) -> None:
        """Axes have their number of points before them and rise or fall throughout; unused points repeat."""
        for item in self.d.axes:
            if item.fault:
                if not item.name.lower().startswith(KNOWN_FAULTS):
                    self.bad(f"axis {item.name}: its number of points ({item.cells}) does not stand before it at 0x{item.address:X}, as it "
                             f"does in every stock image: these bytes were overwritten")
                continue
            if item.cells < 3 or item.name.lower() == FOLDED_AXIS:
                continue
            if item.end > len(self.data) or item.address < 0:
                self.skipped.append(f"axis {item.name}: outside the file")
                continue
            v = self.d.raws(item, self.data)
            up = [i for i in range(1, len(v)) if v[i] > v[i - 1]]
            down = [i for i in range(1, len(v)) if v[i] < v[i - 1]]
            if up and down:
                users, dec, p = self.d.axis_users(item), self.d.decimals(item), self.d.values(item, self.data)
                self.bad(f"axis {item.name} changes direction: "
                         + ", ".join(f"point {i}: {fmt(p[i - 1], dec)} then {fmt(p[i], dec)}" for i in min((up, down), key=len)[:4])
                         + f" {item.unit()}. Used by {some([self.d.label(u) for u in users], 4)}")

    def pairs(self) -> None:
        names = PAIRS + (PAIRS_450 if self.img.family.startswith("4560") else ())
        for name in names:
            a, b = (self.item(name.replace("#", k)) for k in "12")
            if not a or not b or a.cells != b.cells:
                continue
            ra, rb = self.d.raws(a, self.data), self.d.raws(b, self.data)
            off = [i for i, (p, q) in enumerate(zip(ra, rb)) if p != q]
            if off:
                va, vb, dec = self.d.values(a, self.data), self.d.values(b, self.data), self.d.decimals(a)
                self.bad(f"{self.d.label(a)} and {self.d.label(b)} differ"
                         + (f": {fmt(va[0], dec)} against {fmt(vb[0], dec)} {a.unit()}".rstrip() if a.cells == 1 else
                            f" in {len(off)} of {a.cells} cells, first r{off[0] // a.cols} c{off[0] % a.cols}: "
                            f"{fmt(va[off[0]], dec)} against {fmt(vb[off[0]], dec)}")
                         + ". Both hold the same in every stock image: one side was forgotten")

    def injectors(self) -> None:
        constant = self.one("c_fac_mff_ti_stnd_1")
        factors = {}
        for name in ("c_ti_as", "c_ti_as_cyl", *(f"c_ti_as_cyl[{k}]" for k in range(6))):
            item = self.item(name)
            for i, v in enumerate(self.values(item) or ()):
                if abs(v - 1) > 0.004:
                    factors[f"{self.d.label(item)}" + (f" c{i}" if item.cells > 1 else "")] = v
        text = ", ".join(f"{n} = {fmt(v, 4)}" for n, v in factors.items())
        if constant is not None and not engine_of(constant) and factors:
            self.bad(f"the injector constant c_fac_mff_ti_stnd_1 is {fmt(constant, 5)} (stock: 0.32294, 0.38584 or 0.33605) and {text}: "
                     f"both scale the injection time, so the change is applied twice. Use one of them "
                     f"[{WIKI}Non Stock Injector Maps]")
        elif factors:
            self.note(f"{text}: stock is 1. It acts at the end of the fuel calculation, on the injection time only "
                      f"[{WIKI}Non Stock Injector Maps]")

    def curves(self) -> None:
        for name, way, what in CURVES:
            item = self.item(name)
            if not item or item.cells < 4:
                continue
            raws, v, dec = self.d.raws(item, self.data), self.d.values(item, self.data), self.d.decimals(item)
            if len(set(raws)) == 1:
                self.bad(f"{self.d.label(item)} ({what}): all {item.cells} cells are {fmt(v[0], dec)} {item.unit()}".rstrip()
                         + ": the DME reads the same at every input. Restore it from an earlier read of this car")
                continue
            wrong = [i for i in range(1, len(raws)) if (raws[i] - raws[i - 1]) * way < 0]
            if wrong:
                spot = [f"cell {i}: {fmt(v[i - 1], dec)} then {fmt(v[i], dec)}" for i in wrong]
                self.bad(f"{self.d.label(item)} ({what}) does not {'rise' if way > 0 else 'fall'} throughout, as it does in every stock "
                         f"image: {some(spot, 4)} {item.unit()}")

    def compared(self, main: str, copy: str, least: float = 0.0) -> Optional[List[Tuple[float, float, float, float]]]:
        """(x, y, copy, main) at the points of the copy that lie on the axes of the main map."""
        a, b = self.table(main), self.table(copy)
        if not a or not b:
            return None
        (_, xa, ya, va), (_, xb, yb, vb) = a, b
        return [(x, y, vb[r * len(xb) + c], grid(xa, ya, va, x, y)) for r, y in enumerate(yb) for c, x in enumerate(xb)
                if max(least, xa[0]) <= x <= xa[-1] and ya[0] <= y <= ya[-1]]

    def torque_monitor(self) -> None:
        """Stock: each cell of a copy at 0.89 to 1.11 times the main map, the middle one at 0.97 to 1.04."""
        main = "ip_tqi_ref__n__maf"
        for copy in ("ip_tqi_ref_mon", "ip_tqi_ref_mon2"):
            pts = self.compared(main, copy, 100.0)
            if not pts:
                if self.item(main) and self.item(copy):
                    self.skipped.append(f"{main} against {copy}: an axis does not rise or the axes do not meet")
                continue
            ratios = [(q / p if p else 9.99) for _, _, q, p in pts]
            mid = statistics.median(ratios)
            far = [k for k, r in enumerate(ratios) if not 0.86 <= r <= 1.14]
            if far or not 0.95 <= mid <= 1.06:
                x, y, q, p = max(pts, key=lambda k: abs(k[2] - k[3]))
                self.bad(f"{copy} does not follow {main}: at {x:.0f} mg/stk, {y:.0f} rpm it holds {q:.0f} against {p:.0f} Nm, {abs(q - p):.0f} "
                         f"Nm apart. {len(far)} of {len(pts)} points lie outside 0.86 .. 1.14 times the main map (stock images: none), the "
                         f"middle one is at {mid:.2f} (stock 0.97 .. 1.04). The monitor compares torque with its own copy; "
                         f"align its load axis or cells with the main map [{WIKI}Torque Maps]")

    def torque_setpoint(self) -> None:
        """ip_maf_sp (torque to load) is the inverse of ip_tqi_ref__n__maf (load to torque)."""
        a, b = self.table("ip_maf_sp"), self.table("ip_tqi_ref__n__maf")
        if not a or not b:
            self.skipped.append("load setpoint against torque reference: ip_maf_sp or ip_tqi_ref__n__maf not in the definition, or an "
                                "axis does not rise")
            return
        (_, tqs, rpms, maf), (_, xs, ys, tq) = a, b
        ratios = [(grid(xs, ys, tq, maf[r * len(tqs) + c], n) / t, t, n, maf[r * len(tqs) + c]) for r, n in enumerate(rpms)
                  for c, t in enumerate(tqs) if t > 0 and 100 <= maf[r * len(tqs) + c] < xs[-1]]
        far = [r for r in ratios if not 0.9 <= r[0] <= 1.12]
        mid = statistics.median(r[0] for r in ratios) if ratios else 1.0
        if far or not 0.97 <= mid <= 1.03:
            r = max(ratios, key=lambda k: abs(k[0] - 1))
            self.bad(f"ip_maf_sp and ip_tqi_ref__n__maf do not belong together: ip_maf_sp asks {r[3]:.0f} mg/stk for {r[1]:.0f} Nm at "
                     f"{r[2]:.0f} rpm, the torque reference gives {r[0] * r[1]:.0f} Nm there (median ratio {mid:.2f}, stock 0.99 .. 1). "
                     f"One is the inverse of the other: change both [{WIKI}Torque Maps]")
        elif ratios:
            gap, t, n = max((abs(q - 1) * t, t, n) for q, t, n, _ in ratios)
            self.held.append(f"round trip ip_maf_sp (torque to load) through ip_tqi_ref__n__maf (load to torque): {len(ratios)} cells come "
                             f"back within {gap:.0f} Nm, the farthest at {t:.0f} Nm, {n:.0f} rpm (stock images: within 0 to 19 Nm)")
        if max(maf) > 1.5 * xs[-1]:
            self.bad(f"ip_maf_sp asks up to {max(maf):.0f} mg/stk, the load axis of ip_tqi_ref__n__maf ends at {xs[-1]:.0f} (stock: at "
                     f"most 1.27 times): torque stays at the last column beyond it [assumed: end values are held; {WIKI}Torque Maps]")

    def air_model(self) -> None:
        """The load of the manifold model at wide throttle and 1000 hPa against the most that ip_maf_sp asks for, by rpm.
        Stock images: 0.52 to 1.02 times."""
        slope, offset, setpoint = self.item("ip_eff_vol_slop_max"), self.item("ip_eff_vol_ofs_max"), self.table("ip_maf_sp")
        curve, base = self.values(slope), self.values(offset)
        axis = self.d.axis(slope, "x", self.data) if curve else None
        if not curve or not setpoint or not axis or not axis.rises:
            self.skipped.append("manifold model against load setpoint: ip_eff_vol_slop_max or ip_maf_sp not in the definition, or an axis "
                                "does not rise")
            return
        _, tqs, rpms, maf = setpoint
        rows = []
        for r, n in enumerate(rpms):
            top = max(maf[r * len(tqs):(r + 1) * len(tqs)])
            if n > 0 and top > 0:
                flow = grid(axis.values, [0.0], curve, n, 0.0) * 1000
                if base and len(base) == len(curve):
                    flow -= grid(axis.values, [0.0], base, n, 0.0)
                load = flow * md.STROKE / n
                rows.append((load / top, n, load, top))
        over = [r for r in rows if r[0] > 1.1]
        if over:
            q, n, load, top = max(over)
            self.bad(f"the manifold model is above the load setpoint: at {n:.0f} rpm ip_eff_vol_slop_max gives {load:.0f} mg/stk at 1000 hPa, "
                     f"ip_maf_sp asks for {top:.0f} at most ({q:.2f} times, stock images at most 1.02); too high at {len(over)} of {len(rows)} engine "
                     f"speeds, from {min(r[1] for r in over):.0f} rpm. The DME then reaches the setpoint with the throttle partly closed, "
                     f"also at full pedal [assumed: the throttle angle comes from this model]. Raise ip_maf_sp and with it the load axis of ip_tqi_ref__n__maf, or take the model back "
                     f"[{WIKI}Intake Manifold Model]")

    def cold_fuel(self) -> None:
        """Fuel mass for cranking falls or stays level with coolant temperature: no rise in any stock image."""
        for name in COLD_FUEL:
            item = self.item(name)
            v = self.values(item)
            axis = self.d.axis(item, "x", self.data) if v and self.d.axis_source(item.x) else None
            if not v or not axis or not axis.rises:
                continue
            rises = [(v[i] - v[i - 1], i) for i in range(1, len(v)) if i % item.cols and v[i] > 1.1 * v[i - 1] and v[i] - v[i - 1] > 1]
            if not rises:
                continue
            i, dec = max(rises)[1], self.d.decimals(item)
            wrong = item.address - item.moved       # its cells are scrambled: many rises; a few are an edit at the right address
            self.bad(f"{named(self.d, item)} rises with coolant temperature at {len(rises)} place{'s' * (len(rises) != 1)}, most from "
                     f"{fmt(v[i - 1], dec)} to {fmt(v[i], dec)} {item.unit()} at {cell_place(self.d, item, self.data, i)}; in every stock image it "
                     f"falls or stays level"
                     + (f". Likely cause: an edit through a definition that has this table at 0x{wrong:X}, as the published RomRaider list "
                        f"does; right is 0x{item.address:X}. Repair: restore the bytes "
                        f"0x{min(wrong, item.address):X}-0x{max(wrong, item.address) + item.end - item.address - 1:X} from the first read, then edit "
                        f"again" if item.moved and 3 * len(rises) > item.cells else ". Compare with the first read of this car (diff)"))

    def pedal_monitor(self) -> None:
        """Stock: the main map is at most 0.03 above the copy."""
        for name in ("ip_fac_tq_req_driv", "ip_fac_tq_req_driv_rng_l"):
            for copy in (f"{name}_mon", f"{name}_mon2"):
                pts = self.compared(name, copy)
                over = [(p - q, x, y, p, q) for x, y, q, p in pts or () if p - q > 0.06]
                if over:
                    _, x, y, p, q = max(over)
                    self.bad(f"{name} is above its monitor copy {copy} at {len(over)} of {len(pts)} points, most at x {x:.4g}, y {y:.4g}: "
                             f"{p:.2f} against {q:.2f} (stock images: at most 0.03 above). The monitor works out the driver's request "
                             f"from its own map: change both [assumed: from the names and the stock values]")

    def limits(self) -> None:
        tops = []
        for box, tag in (("manual", "mt"), ("automatic", "at"), ("SMG", "amt")):
            a, b = (self.item(f"id_n_max_{h}{tag}") for h in ("", "h_"))
            va, vb = self.values(a), self.values(b)
            if not va or not vb or len(va) != len(vb):
                self.skipped.append(f"rev limits, {box}: items not found")
                continue
            tops += [max(va), max(vb)]
            # three stock images of 4570LN00 hold 6660 over 6528 rpm in the last cell for the automatic
            free = 132 if tag == "at" and self.img.family == "4570LN00" else 0
            over = [i for i in range(len(va)) if va[i] > vb[i] + (free if i == 8 else 0)]
            if over:
                self.bad(f"{box}: basic rev limit {self.d.label(a)} above the increased one {self.d.label(b)}: "
                         + ", ".join(f"c{i}: {va[i]:.0f} > {vb[i]:.0f} rpm" for i in over)
                         + f". Set both to the new limit [{WIKI}Engine Speed Limiter]")
        if not tops:
            return
        top, add, seen = max(tops), self.one("c_add_n_max_fcut") or 0.0, self.one("c_n_lim_min")
        if seen is not None and seen < top + add:
            self.bad(f"c_n_lim_min {seen:.0f} rpm is below the highest rev limit {top:.0f}" + (f" + c_add_n_max_fcut {add:.0f}" if add else "")
                     + f" rpm: above it the DME closes the throttle and stores an overspeed event [{WIKI}Engine Speed Limiter]")
        map_ = self.table("ip_iga_bas_ron_98__n__maf")
        if map_ and top - map_[2][-1] > 500:
            self.bad(f"highest rev limit {top:.0f} rpm, last engine speed of ip_iga_bas_ron_98__n__maf {map_[2][-1]:.0f} rpm: "
                     f"{top - map_[2][-1]:.0f} rpm run on the last row (stock images: at most 400) [assumed: end values are held]")

    def lambda_target(self) -> None:
        floor = self.item("c_lamb_min_ls_act_test_afr")
        if not floor:
            if self.img.family.startswith("4570"):
                self.skipped.append("lambda target against c_lamb_min_ls_act_test_afr: not in this definition")
            return
        low = self.values(floor)[0]
        rich = [(min(v), self.d.label(i)) for i in map(self.item, ("ip_lamb_fl__n", "ip_lamb_bas_1", "ip_lamb_bas_2"))
                for v in [self.values(i)] if v and min(v) < low - 1e-9]
        if rich:
            self.bad(f"{', '.join(f'{n} down to {fmt(v, 3)}' for v, n in rich)}, below c_lamb_min_ls_act_test_afr {fmt(low, 3)}: the DME "
                     f"reports 'system too rich'. Set c_lamb_min_ls_act_test_afr below the richest target [{WIKI}Fuel Injection Maps]")

    def octane(self) -> None:
        """Stock: up to 12 of 320 cells and 4.1 degrees."""
        a, b = self.item("ip_iga_bas_ron_91__n__maf"), self.item("ip_iga_bas_ron_98__n__maf")
        va, vb = self.values(a), self.values(b)
        if not va or not vb or len(va) != len(vb):
            return
        over = [(p - q, i) for i, (p, q) in enumerate(zip(va, vb)) if p > q]
        if over and (max(over)[0] > 4.6 or len(over) > 0.08 * len(va)):
            gap, i = max(over)
            self.bad(f"{self.d.label(a)} is above {self.d.label(b)} in {len(over)} of {len(va)} cells, by up to {fmt(gap, 2)} degrees at "
                     f"{cell_place(self.d, a, self.data, i)} (stock images: at most 12 cells and 4.1 degrees). The DME moves from the "
                     f"RON98 to the RON91 map when it knocks, so knock would advance the timing there [{WIKI}Basic Timing Maps]"
                     + self.pasted([p - q for p, q in zip(va, vb)]))

    def pasted(self, gaps: Sequence[float]) -> str:
        """Stock: RON91 minus RON98 has its upper quartile at 0 and its middle at -5.6 .. -2.6. Both 12 degrees higher: RON98 was
        lowered by 12, or is an MS43 map pasted as bytes; the file alone cannot tell."""
        _, middle, upper = statistics.quantiles(gaps, n=4) if len(gaps) > 3 else (0.0, 0.0, 0.0)
        if not (10.5 <= upper <= 13.5 and 5.5 <= middle <= 10.5):
            return ""
        return (". RON98 lies about 12 degrees too low across the map, and it costs torque over the whole range. The 12 degrees come from the "
                "comparison with RON91 in this file, not from a stock image. Either a 12 degree retard made on purpose, or a table pasted as hex from MS43: a byte is raw x 0.375 - 23.625 there and - 35.625 here, so the same bytes read "
                "12 degrees later. Compare with the first read: if this map is the car's own - 12, it was a retard; if not, restore the car's "
                "table (+ 12 would give the MS43 map) [xdf450: ip_iga_bas_ron_98__n__maf]")

    def monitoring(self) -> None:
        switch = self.item("val_mo3_swi_cal_cks")
        if switch and self.d.raws(switch, self.data)[0] == md.SUM_SWITCH:
            self.note("val_mo3_swi_cal_cks = A5h: the fault of the monitoring sum is switched off (0 in every stock image) "
                      f"[xdf450: val_mo3_swi_cal_cks]; [xdf451: val_mo3_swi_cal_cks]")
        off = [n for n in MONITOR_STEPS if self.one(n) == 0]
        if off:
            self.bad(f"torque monitoring half off: {', '.join(off)} = 0, so the counter never reaches its limit and the fault is never "
                     f"set; {len(MONITOR_STEPS) - len(off)} others still count (every stock image has 2 in all) [assumed: from the "
                     f"names and descriptions]" if len(off) < len(MONITOR_STEPS) else
                     f"torque monitoring off: all {len(off)} fault counters c_abc_inc_*_mon are 0 (2 in every stock image)")

    def wiped(self) -> None:
        for text in wiped_regions(self.img, self.d):
            self.bad(text)

    def far_off(self) -> None:
        for names, low, high, stock, why in FAR:
            for item in self.d.items:
                name = item.symbol.lower()
                if not any(fnmatchcase(name, n) for n in names) or "_hys" in name or item.problem or item.fault or item.end > len(self.data):
                    continue
                raws = self.d.raws(item, self.data)
                over = [i for i, r in enumerate(raws) if not low <= r <= high]
                if over:
                    worst = max(over, key=lambda i: max(raws[i] - high, low - raws[i]))
                    v = self.d.values(item, self.data)[worst]
                    self.bad(f"{named(self.d, item)} = {fmt(v, self.d.decimals(item))} {item.unit()}".rstrip()
                             + (f" at {cell_place(self.d, item, self.data, worst)}" if item.cells > 1 else "")
                             + f" (raw {raws[worst]}): far outside every stock image ({stock}). {why}")

    def against(self, ref: Image) -> None:
        """Axes that moved against another read of the same calibration while their table kept its numbers."""
        d, old, new = self.d, ref.cal, self.img.cal
        old = self.data[:self.img.start] + old + self.data[self.img.start + md.PARTIAL:]
        for source in d.axes:
            if source.problem or source.fault or source.end > len(self.data) or not changed_cells(source, old, self.data):
                continue
            left, refitted = [], []
            for u in d.axis_users(source):
                if u.problem or u.end > len(self.data) or not moved_axes(d, u, old, self.data):
                    continue
                cells = len(changed_cells(u, old, self.data))
                if not cells:
                    left.append((d.label(u), at_old_points(d, u, old, self.data)))
                elif 2 * cells >= u.cells:              # fewer is an edit, not a refit
                    refitted.append(d.label(u))
            line = d.linear(source)
            factor = one_factor(d.raws(source, old), d.raws(source, self.data), source.size) if line and abs(line[1]) < 1e-9 else None
            names = some([n for n, _ in left], 6)
            told = some([f"{n}, {t}" for n, t in left], 6, "; ")
            if left and refitted:
                self.bad(f"axis {source.name} " + (f"x {factor:.4g}" if factor else "moved") + f" against {ref.path.name} and is shared: "
                         f"{some(refitted, 6)} got new cells for the new points, but these kept the old cells, which now apply at other points: {told}. Refit "
                         f"{'it' if len(left) == 1 else 'them'} to the new axis too")
            elif left and factor:
                self.note(f"axis {source.name}: all {source.cells} points x {factor:.4g} against {ref.path.name}, the cells kept: "
                          + names + ". One factor is how an axis is re-scaled on purpose (load or time axes for other injectors or boost). Check that "
                          f"it was meant for every table listed")
            elif left:
                self.bad(f"axis {source.name} moved against {ref.path.name}, but these tables kept their cells: "
                         + told + ". Right where the axis was meant to re-scale them (a load axis for boost), wrong for the tables that only share it")

    def run(self, with_sums: bool, ref: Optional[Image] = None) -> None:
        self.ids()
        if with_sums:
            self.sums()
        else:
            self.skipped.append("checksums (--no-checksums)")
        for rule in (self.wiped, self.far_off, self.axes, self.pairs, self.injectors, self.curves, self.torque_monitor, self.torque_setpoint,
                     self.air_model, self.cold_fuel, self.pedal_monitor, self.limits, self.lambda_target, self.octane, self.monitoring):
            rule()
        if ref:
            self.against(ref)
        else:
            self.skipped.append("axes that moved while their table did not (give an earlier read of this car as --ref)")


def cmd_check(args) -> int:
    img = open_bin(args.bin)
    d = pair(img, args.definition)
    ref = open_bin(args.ref) if args.ref else None
    if ref and ref.calibration_id != img.calibration_id:
        die(f"--ref {ref.path} is {ref.calibration_id}, {img.path} is {img.calibration_id}: another calibration has other axes")
    c = Checker(img, d)
    c.run(not args.no_checksums, ref)
    bad = [t for level, t in c.findings if level != "note"]
    print(f"{img.path}: {img.calibration_id}, {img.size_text}: {len(bad)} contradiction{'s' * (len(bad) != 1)}, "
          f"{len(c.findings) - len(bad)} note{'s' * (len(c.findings) - len(bad) != 1)}")
    for level, text in sorted(c.findings, key=lambda f: f[0] == "note"):
        print(f"{level}: {text}")
    for text in c.held:
        print(f"holds: {text}")
    for text in c.skipped:
        print(f"not checked: {text}")
    if d.kind == "RomRaider":
        print(f"The definition has {len(d.items)} items: rules for items it lacks did not run.")
    print("This compares values inside the file. It does not judge the tune.")
    return 1 if bad else 0


# --------------------------------------------------------------------------- apply


@dataclass
class Edit:
    item: Item
    name: str                       # as printed
    index: int
    how: str                        # value, raw or scale
    value: float
    reason: str
    raw: Optional[int] = None       # the stored integer, set by write_values


def read_changes(path) -> Tuple[str, List[dict]]:
    raw = md.read_file(path, 8 * 2 ** 20, "a JSON changes file")

    def unique(pairs):
        out = dict(pairs)
        if len(out) != len(pairs):
            die(f"{path}: a key occurs twice in one object")
        return out

    try:
        spec = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                          parse_constant=lambda c: die(f"{path}: {c} is not allowed"))
    except (ValueError, RecursionError) as e:
        die(f"{path}: not valid JSON ({e})")
    changes = spec.get("changes") if isinstance(spec, dict) else None
    if not isinstance(changes, list):
        die(f"{path}: needs {{\"title\": ..., \"changes\": [...]}}; an empty list only repairs the checksums")
    extra = set(spec) - {"title", "changes"}
    if extra:
        die(f"{path}: unknown keys {', '.join(sorted(map(repr, extra)))}")
    title = spec.get("title", "")
    if not isinstance(title, str):
        die(f"{path}: title must be text")
    return title, changes


def numeric(v, where: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        die(f"{where}: value must be a number, got {json.dumps(v)[:40]}")
    try:
        f = float(v)
    except OverflowError:
        die(f"{where}: number too large")
    if not math.isfinite(f):
        die(f"{where}: value must be finite")
    return f


WAYS = ("value", "raw", "scale")


def amount(how: str, v, where: str) -> float:
    """The number of a change, checked for its kind."""
    if how == "raw":
        if isinstance(v, bool) or not isinstance(v, int):
            die(f"{where}: raw must be a whole number")
        return v
    v = numeric(v, where)
    if how == "scale" and v <= 0:
        die(f"{where}: scale must be above 0; 1 leaves a value as it is")
    return v


def plan(d: Defs, img: Image, changes: Sequence[dict]) -> List[Edit]:
    """Every change as single cells, checked for names, shape and place. Nothing is encoded yet."""
    start, end = img.cal_area
    guarded = fixed_bytes(img)
    edits: List[Edit] = []
    for n, ch in enumerate(changes, 1):
        where = f"change {n}"
        if not isinstance(ch, dict) or not isinstance(ch.get("name"), str) or not ch["name"].strip():
            die(f"{where}: needs a \"name\"")
        where = f"{where} ({ch['name']})"
        extra = set(ch) - {"name", "cells", "reason", *WAYS}
        if extra:
            die(f"{where}: unknown keys {', '.join(sorted(map(repr, extra)))}")
        given = [k for k in (*WAYS, "cells") if k in ch]
        every = ch.get("cells") == "all" and len(given) == 2     # "cells": "all" beside one of value, raw, scale
        if every:
            given.remove("cells")
        if len(given) != 1:
            die(f"{where}: give one of \"value\", \"raw\", \"scale\" or \"cells\"; only \"cells\": \"all\" goes with one of the others")
        reason = ch.get("reason", "")
        if not isinstance(reason, str):
            die(f"{where}: reason must be text")
        hits = d.find(ch["name"])
        if not hits:
            die(f"change {n}: {d.unknown(ch['name'])}")
        if d.ambiguous(hits):
            die(f"{where}: {d.ambiguous(hits)}")
        item = hits[0]
        name = ch["name"].strip() if item.kind == "axis" else d.label(item)
        if item.problem:
            die(f"{where}: cannot be decoded: {item.problem}")
        if item.fault:
            die(f"{where}: {item.fault}")
        if touches(item, guarded):
            die(f"{where}: holds the {touches(item, guarded)}; not taken from a changes file")
        if item.address < start + 0x200 or item.end > end:
            die(f"{where}: 0x{item.address:X} lies outside the calibration data; not changed here")
        if given[0] != "cells":
            how = given[0]
            if item.kind == "flag" and (how != "value" or ch[how] not in (0, 1)):
                die(f"{where}: a flag; \"value\" must be 0 or 1")
            if item.cells != 1 and how != "scale" and not every:
                die(f"{where}: a {item.shape} table; add \"cells\": \"all\" to give every cell this {how}, or list the \"cells\"")
            v = int(ch[how]) if item.kind == "flag" else amount(how, ch[how], where)
            edits.extend(Edit(item, name, i, how, v, reason) for i in range(item.cells))
            continue
        cells = ch["cells"]
        if not isinstance(cells, list) or not cells:
            die(f"{where}: cells must be a list of {{\"row\", \"col\", \"value\"}}, or \"all\" beside a \"value\"")
        if item.kind == "flag":
            die(f"{where}: a flag; give \"value\"")
        for c in cells:
            how = next((k for k in WAYS if isinstance(c, dict) and set(c) == {"row", "col", k}), "")
            if not how:
                die(f"{where}: each cell needs exactly row, col and one of value, raw, scale")
            row, col = c["row"], c["col"]
            if any(isinstance(k, bool) or not isinstance(k, int) for k in (row, col)):
                die(f"{where}: row and col are whole numbers from 0")
            if not (0 <= row < item.rows and 0 <= col < item.cols):
                die(f"{where}: row {row}, col {col} is outside the {item.shape} table (rows 0..{item.rows - 1} are the y axis, "
                    f"cols 0..{item.cols - 1} the x axis)")
            edits.append(Edit(item, name, row * item.cols + col, how, amount(how, c[how], f"{where} r{row} c{col}"), reason))
    return edits


def write_new(out: Path, data: bytes) -> None:
    """The file appears under its name complete or not at all, and never replaces one."""
    part = out.with_name(f".{out.name}.{os.getpid()}.part")
    try:
        with open(part, "xb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if part.read_bytes() != data:
            die(f"{out}: reads back differently from what was written; not kept")
        try:
            os.link(part, out)              # fails when out exists
        except FileExistsError:
            raise FileExistsError(17, "exists", str(out)) from None
        except OSError:                     # a file system without hard links
            if os.path.lexists(out):
                raise FileExistsError(17, "exists", str(out)) from None
            os.rename(part, out)
    except FileExistsError:
        raise
    except OSError as e:
        die(f"{out}: not written ({e.strerror or e})")
    finally:
        if os.path.lexists(part):
            os.unlink(part)


def proportional(d: Defs, item: Item) -> bool:
    """Value = factor x stored number, up to an offset below one count."""
    line = d.linear(item)
    return bool(line) and abs(line[1]) < abs(line[0])


def reciprocal(d: Defs, item: Item) -> bool:
    """Value = factor / stored number, as RomRaider shows c_mff_fac: a ratio of the value would be the inverse of the stored one."""
    top = item.raw_range()[1]
    try:
        first, *others = [r * d.physical(item, r) for r in (1, 2, top // 2, top)]
    except md.EquationError:
        return False
    return first != 0 and all(math.isclose(p, first, rel_tol=1e-9) for p in others)


def by_count(d: Defs, item: Item) -> bool:
    """A ratio means the stored number, not the shown value."""
    return lost_factor(d, item) or proportional(d, item) or reciprocal(d, item)


def room(d: Defs, item: Item, old: int) -> str:
    """How far the stored value can go: 'raw 53824 now, the bytes end at 65535: x 1.2176 (+21.8 %)'."""
    top = item.raw_range()[1]
    if old <= 0 or not by_count(d, item):
        return ""
    ratio = top / old
    return f"raw {old} now, the bytes end at {top}: at most x {ratio:.5g}" + (f" ({100 * (ratio - 1):+.1f} %)" if ratio < 10 else "")


def stored_for(d: Defs, item: Item, e: Edit, old: int, spot: str) -> int:
    """The integer to store. A ratio works on the stored number, or on the value when that has an offset."""
    lo, hi = item.raw_range()
    left = room(d, item, old)
    if e.how == "value":
        try:
            return d.encode(item, e.value)
        except md.ToolError as error:
            die(f"{str(error) if str(error).startswith(e.name) else f'{spot}: {error}'}" + (f"; {left}" if left else ""))
    if e.how == "raw":
        raw = int(e.value)
    else:
        if item.unit().lower() in ("°c", "degc", "(°c)"):
            die(f"{spot}: a ratio of a temperature in °C means nothing; give a value")
        if not by_count(d, item):
            try:
                return d.encode(item, d.physical(item, old) * e.value)
            except md.EquationError as error:
                die(f"{spot}: {error}")
        scaled = old * e.value
        raw = math.floor(scaled + 0.5) if math.isfinite(scaled) else scaled
    if not lo <= raw <= hi:
        die(f"{spot}: raw {raw} does not fit, the bytes hold {lo} .. {hi}" + (f"; {left}" if left else ""))
    return raw


def write_values(d: Defs, img: Image, edits: Sequence[Edit]) -> bytearray:
    """The new bytes; sets the raw value of each edit."""
    data = bytearray(img.data)
    taken: Dict[int, Tuple[str, int]] = {}      # byte -> (who wrote it, bits)
    for e in edits:
        item = e.item
        row, col = divmod(e.index, item.cols)
        spot = e.name if item.cells == 1 else f"{e.name} r{row} c{col}"
        at = item.offset(row, col)
        if item.kind == "flag":
            old = item.read(data, at)
            raw = old | item.mask if e.value else old & ~item.mask
        else:
            raw = stored_for(d, item, e, item.read(img.data, at), spot)
        bits = item.mask if item.kind == "flag" else -1
        for k in range(at, at + item.size):
            who, used = taken.get(k, ("", 0))
            if used & bits:
                die(f"{spot}: these bytes are already set by {who} in this changes file")
            taken[k] = (spot, used | bits)
        data[at:at + item.size] = item.pack(raw)
        e.raw = raw
    return data


def cmd_apply(args) -> int:
    img = open_bin(args.bin)
    d = pair(img, args.definition, strict=True) if args.definition else None
    if img.program_id and not md.same_family(img.program_family, img.family):
        die(f"{img.path}: the program is {img.program_id}, the calibration {img.calibration_id}; nothing was written")
    out = Path(args.output)
    if out.suffix.lower() != ".bin":
        die(f"{out}: output must end in .bin")
    if os.path.lexists(out):
        raise FileExistsError(17, "exists", str(out))
    if args.cal_only and not img.full:
        die(f"{img.path}: a partial file already; --cal-only cuts the calibration out of a full file")
    title, changes = read_changes(args.changes)
    if changes and not d:
        die("--def is needed to change items; only an empty list of changes works without it")
    edits = plan(d, img, changes) if d else []
    data = write_values(d, img, edits) if d else bytearray(img.data)
    lines = apply_report(d, img, edits, bytes(data)) if d else []
    moved = 0
    for e in edits:
        at = e.item.offset(*divmod(e.index, e.item.cols))
        bits = e.item.mask if e.item.kind == "flag" else -1     # other flags share the byte
        moved += bool((e.item.read(img.data, at) ^ e.item.read(data, at)) & bits)
    before_sums = md.checksums(img)
    bad_read = any(c.name == "calibration CRC-32" and c.ok is False for c in before_sums)
    wiped = wiped_regions(img, d) if bad_read else []     # the input: an edit can hide a wiped region or look like one
    if wiped:
        die(f"{img.path}: its calibration CRC is wrong and it has wiped regions. This looks like a damaged read, not an edit; nothing was "
            f"written. Read the ECU again. Found: " + "; ".join(wiped[:3]) + (f"; and {len(wiped) - 3} more" if len(wiped) > 3 else ""))
    sums = md.fix_checksums(data, img)
    if not edits and data == img.data and not args.cal_only:
        for c, _, why in sums:
            print(f"{c.name}: " + (f"not corrected: {why}" if why else "right"), file=sys.stderr)
        die("no changes and no checksum to correct: nothing was written")
    write_new(out, bytes(data[img.start:img.start + md.PARTIAL]) if args.cal_only else bytes(data))
    print(f"wrote {out}" + (f": {title}" if title else ""))
    if args.cal_only:
        print(f"a partial file: the {md.PARTIAL} bytes 0x{img.start:X}-0x{img.start + md.PARTIAL - 1:X} of the full result. Addresses below are "
              f"those of the full file; in this one they are 0x{img.start:X} less")
    print(f"from {img.path} ({img.calibration_id}, {img.size_text})" + (f" with {d.path.name}" if d else ""))
    print("no item changed, checksums only" if not edits else
          f"{len(edits)} value{'s' * (len(edits) != 1)} requested, {moved} changed"
          + ("" if moved == len(edits) else f"; {len(edits) - moved} already stored that way"))
    for line in lines:
        print(line)
    if bad_read:
        print("WARNING: the calibration CRC of the input was wrong. An edited file that no flash tool has written yet and a damaged read look "
              "the same, and the new file has right checksums either way. Before flashing: read the ECU a second time and compare the two "
              "reads (diff), or diff the input against the file it was edited from; every difference must be an edit you know")
    print("checksums:")
    code = 0
    a, b = (img.start + k for k in md.SUM_RANGE)
    for was, (c, value, why) in zip(before_sums, sums):
        w = 2 * c.size
        head = f"  {c.name}" + (f" at 0x{c.at:X}" if c.at >= 0 else "")
        if value is None:
            print(f"{head}: NOT corrected: {why}")
            if c.name != "monitoring sum" or img.data[a:b] != data[a:b] or c.ok is False:
                code = 1                    # it is wrong in the new file
            if c.name == "monitoring sum":
                print("    this edit changed bytes under it, so it is wrong now" if img.data[a:b] != data[a:b]
                      else "    this edit changed no byte under it")
        elif was.ok is False:
            print(f"{head}: was wrong in the input: stored 0x{was.stored:0{w}X}, right 0x{was.calculated:0{w}X}, corrected"
                  + ("" if value == was.calculated else f"; with everything changed in this run 0x{value:0{w}X}"))
        elif value == c.stored:
            print(f"{head}: 0x{value:0{w}X}, still correct")
        else:
            print(f"{head}: 0x{c.stored:0{w}X} -> 0x{value:0{w}X}")
    before, after = md.signature(img), md.signature(img, bytes(data))
    print(f"  signature: {after.text}" + ("" if after.valid else f"; {SIGNING}"))
    if before.valid is False:
        print("  the input was already changed since its last signature: those earlier edits are still in the new file")
    print("program area unchanged" if img.full and not args.cal_only else f"partial file: it belongs on a {img.family} program")
    if code:
        print("The new file has a checksum that could not be corrected (exit code 1)")
    return code


def overlap_lines(d: Defs, item: Item, old: bytes, new: bytes, edited: Set[int]) -> List[str]:
    """What the edit did to other items on the same bytes. edited: ids of the items the changes file sets itself;
    write_values lets no two of them share bits, so their change is their own."""
    out = []
    for u in d.overlaps(item):
        if id(u) in edited or u.problem or u.end > len(new):
            continue
        changed = changed_cells(u, old, new)
        if not changed:
            continue
        i, dec, unit = changed[0], d.decimals(u), u.unit()
        spot = "" if u.cells == 1 else f"{cell_place(d, u, new, i)}: "
        text = (f"{d.label(u)}{f' [{unit}]' if unit else ''}, {spot}{fmt(d.values(u, old)[i], dec)} -> "
                f"{fmt(d.values(u, new)[i], dec)}" + (f" and {len(changed) - 1} more cells" if len(changed) > 1 else ""))
        out.append(f"  another view of the same bytes: {text}" if (u.address, u.end) == (item.address, item.end)
                   else f"  WARNING: this also changed {text}: the definition puts both items on the same bytes")
    return out


SHOWN_EDITS = 16                    # cells listed per item: "scale" may change a whole map


def apply_report(d: Defs, img: Image, edits: Sequence[Edit], new: bytes) -> List[str]:
    out: List[str] = []
    order: List[Item] = list(dict.fromkeys(e.item for e in edits))
    changed = {id(i) for i in order}
    for item in order:
        mine = [e for e in edits if e.item is item]
        old, now = d.values(item, img.data), d.values(item, new)
        old_raw = d.raws(item, img.data)
        dec, unit = d.decimals(item), item.unit()
        symbol = f" ({item.symbol})" if item.symbol and item.symbol != item.name else ""
        out.append(f"{mine[0].name}{symbol}{f' [{unit}]' if unit else ''}" + ("" if item.kind == "axis" else f"  {item.category}"))
        for reason in dict.fromkeys(e.reason for e in mine if e.reason):
            out.append(f"  reason: {reason}")
        for e in mine[:SHOWN_EDITS]:
            spot = "" if item.cells == 1 else f"{cell_place(d, item, new, e.index)}: "
            if item.kind == "flag":
                out.append(f"  {spot}old {fmt(old[e.index])}, requested {fmt(e.value)}, stored {fmt(now[e.index])}")
                continue
            before, after = ((fmt(v[e.index], dec) for v in (old, now)) if not lost_factor(d, item) else
                             (f"raw {old_raw[e.index]}", f"raw {e.raw}"))
            asked, rounding = {"value": f"{e.value:.10g}", "raw": f"raw {e.value}", "scale": f"x {e.value:.10g}"}[e.how], ""
            if e.how == "value":
                off = now[e.index] - e.value if now[e.index] is not None else 0.0
                step = d.step(item, e.raw) or 0.0
                rounding = f", rounded by {off:+.4g}" if abs(off) > max(1e-6 * abs(e.value), 1e-3 * step) else ""
            elif e.how == "scale":                          # of the numbers that were scaled
                p, q = (old_raw[e.index], e.raw) if by_count(d, item) else (old[e.index], now[e.index])
                rounding = f", ratio {q / p:.5g}" if p and q is not None else ""
                rounding += " of the stored number; the value shown is its reciprocal" if reciprocal(d, item) else ""
            out.append(f"  {spot}old {before}, requested {asked}, stored {after}"
                       f" (raw {old_raw[e.index]} -> {e.raw}{rounding})" + ("  no change" if e.raw == old_raw[e.index] else ""))
        if len(mine) > SHOWN_EDITS:
            out.append(f"  ... {len(mine) - SHOWN_EDITS} more cells of this item")
        out.extend(f"  {n}" for n in notes_of(d, item))
        if item.states and not item.state(new):
            out.append("  WARNING: no position of this switch in the definition has this value; it lists "
                       + ", ".join(repr(text) for text, _ in item.states))
        users = d.axis_users(item)
        if users:
            out.append(f"  AXIS of {len(users)} table{'s' * (len(users) != 1)}: their cells keep their values and now apply "
                       f"to the new points:")
            out.extend(wrapped([d.label(u) + (" (also changed here)" if id(u) in changed else "") for u in users]))
            raws = d.raws(item, new)
            if any(q > p for p, q in zip(raws, raws[1:])) and any(q < p for p, q in zip(raws, raws[1:])):
                out.append("  WARNING: the axis no longer runs in one direction; set all its points in one changes file")
        out.extend(overlap_lines(d, item, img.data, new, changed))
    return out


# --------------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    summary, rest = __doc__.split("\n\n", 1)
    ap = argparse.ArgumentParser(prog="ms45_bin.py", description=summary, epilog=rest, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def command(name: str, func: Callable, text: str, epilog: str, one_def: bool = True) -> argparse.ArgumentParser:
        s = sub.add_parser(name, help=text, description=text, epilog=epilog, formatter_class=raw)
        s.set_defaults(func=func)
        if one_def:
            s.add_argument("--def", "--xdf", dest="definition", required=True, metavar="D",
                           help="TunerPro XDF or RomRaider XML that holds the family of BIN")
        return s

    s = command("info", cmd_info, "family, IDs, size, fitting definition, checksums, signature, MPC555 pair",
                "example: ms45_bin.py info car.bin --def Siemens_MS451_457LO02S_116K.xdf --mpc car_MPC.bin\n"
                "The calibration ID stands at the start of the calibration + 0x10 (0044560BO00S0LA2B = family 4560BO00).\n"
                "A valid signature proves only that no byte changed since somebody signed: the flash tool signs too.", False)
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--def", "--xdf", dest="definition", action="append", metavar="D", help="test whether it fits (repeatable)")
    s.add_argument("--mpc", metavar="M", help="MPC555 internal flash file (458,752 bytes): does it belong to this flash file")
    s = command("show", cmd_show, "items with axes, units and values",
                "examples:\n  ms45_bin.py show car.bin --def D id_n_max_mt c_n_lim_min\n"
                "  ms45_bin.py show car.bin --def D 'ip_iga_bas_*' --limit 2\n"
                "r0 c0 are the row and column numbers a changes file uses.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("names", nargs="+", metavar="NAME", help="title, symbol, name@0xADDRESS, TABLE.x or quoted glob")
    s.add_argument("--limit", type=int, default=20, help="most items a glob prints (default 20); items asked for by name are always printed")
    s.add_argument("--raw", action="store_true", help="stored integers instead of physical values")
    s.add_argument("--json", action="store_true", help="physical and stored values as JSON")
    s = command("explain", cmd_explain, "one item: meaning, scale, range, address, axes, who shares them",
                "example: ms45_bin.py explain --def D ip_iga_bas_ron_98__n__maf\n--bin adds the values of a file.")
    s.add_argument("names", nargs="+", metavar="NAME", help="title, symbol, name@0xADDRESS, TABLE.x or quoted glob")
    s.add_argument("--bin", metavar="BIN", help="also show the values of this file")
    s.add_argument("--family", default="", metavar="F", help="family in a RomRaider file when no BIN is given, e.g. 4560BN00")
    s.add_argument("--limit", type=int, default=10, help="most items to print (default 10)")
    s = command("search", cmd_search, "find items by words in name, description and category",
                "example: ms45_bin.py search --def D engine speed limit\nEvery word must occur; hits in the name come first.")
    s.add_argument("words", nargs="+", metavar="WORD")
    s.add_argument("--family", default="", metavar="F", help="family in a RomRaider file, e.g. 4560BN00")
    s.add_argument("--limit", type=int, default=40, help="most items to print (default 40)")
    s = command("diff", cmd_diff, "what changed between two files",
                "examples:\n  ms45_bin.py diff stock.bin tuned.bin --def D\n"
                "  ms45_bin.py diff ms450.bin ms451.bin --def X456BO.xdf --def-b X457LO.xdf --only 'ip_iga_*'\n"
                "Same family: every changed item by category, then tables whose axis moved while their cells did not, then\n"
                "changed bytes no item covers. A table on a moved axis is also compared at the old axis points.\n"
                "Two families: items matched by name and compared in physical units. With one XDF and one RomRaider file\n"
                "they are matched by symbol. A RomRaider file that holds both families needs no --def-b.")
    s.add_argument("a", metavar="A")
    s.add_argument("b", metavar="B")
    s.add_argument("--def-b", "--xdf-b", dest="def_b", metavar="E", help="definition of B when it is of another family")
    s.add_argument("--only", action="append", default=[], metavar="GLOB", help="compare only these names or symbols (repeatable)")
    s.add_argument("--cells", type=int, default=6, help="changed cells listed per table (default 6)")
    s.add_argument("--places", type=int, default=20, help="byte ranges listed per area (default 20)")
    s.add_argument("--missing", action="store_true", help="two families: list the names only one definition has")
    s = command("check", cmd_check, "contradictions inside a file, with evidence",
                "example: ms45_bin.py check car.bin --def D --ref first_read.bin\n"
                "Rules: IDs, checksums, signature, wiped regions, axis direction, values of the two banks, injector scale\n"
                "applied twice, sensor curves, torque reference and pedal map against their monitor copies, load setpoint\n"
                "against torque reference, rev limits, lambda target against the rich limit of the diagnosis, RON91 against\n"
                "RON98 timing, torque monitoring switched off, knock step, oil temperatures and dead time far outside every stock\n"
                "image, manifold model against load setpoint, cranking fuel that rises with coolant temperature.\n"
                "A 'holds:' line names the load setpoint / torque round trip when it ran and is right.\n"
                "With --ref: an axis that moved. If one of its tables was refitted and another kept its cells, or it moved by more than one\n"
                "factor, that is a contradiction; one factor and no table refitted is a note. Exit 1 when a contradiction is found.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--ref", metavar="R", help="an earlier read with the same calibration ID: finds axes that moved while their table "
                                              "did not")
    s.add_argument("--no-checksums", action="store_true", help="leave the checksum rule out")
    s = command("apply", cmd_apply, "write a NEW file from a JSON list of changes, with right checksums",
                "example: ms45_bin.py apply car.bin changes.json --def D -o car_002.bin\n"
                "The changes format is in ms45_bin.py --help. The input is never modified and OUT must not exist.\n"
                "Repair wrong checksums only: a file with {\"changes\": []}; --def is not needed for that.\n"
                "Cut the calibration (116K) out of a full file: apply full.bin changes.json --def D --cal-only -o cal.bin. The bytes are\n"
                "those at 0x40000-0x5CFFF of the full result, with right checksums. {\"changes\": []} cuts without an edit.", False)
    s.add_argument("--def", "--xdf", dest="definition", metavar="D", help="TunerPro XDF or RomRaider XML that holds the family of BIN")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("changes", metavar="CHANGES")
    s.add_argument("--cal-only", action="store_true", help="BIN is a full file: write only its calibration, as a partial file of 118,784 bytes")
    s.add_argument("-o", "--output", required=True, metavar="OUT", help="new .bin file; must not exist")
    return ap


def main(argv=None) -> int:
    """Exit codes: bad input 2, a closed pipe 0, Ctrl-C 130, anything unexpected 3 in one line."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")      # units such as °CRK
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        code = args.func(args)
        sys.stdout.flush()
        return code
    except md.ToolError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"error: {e.filename}: exists; this tool never overwrites", file=sys.stderr)
        return 2
    except BrokenPipeError:
        try:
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


if __name__ == "__main__":
    sys.exit(main())
