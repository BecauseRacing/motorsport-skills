#!/usr/bin/env python3
"""Identify, read, compare, check and edit Siemens MS43 / MS42 flash files offline, with a TunerPro XDF.

Subcommands
  info    BIN [--xdf X]...             family, calibration and program ID, size, which definition fits,
                                       checksums stored and calculated
  show    BIN --xdf X NAME...          items with axes, units and values; globs; --raw, --json, --limit
  explain --xdf X NAME...              one item: description, unit, equation, range, step, address, axes,
                                       which other items share the axis
  search  --xdf X WORD...              words in names, descriptions and categories
  diff    A B --xdf X [--xdf-b Y]      changed items by category with a cell summary, and changed bytes
                                       outside every item. --xdf-b compares two software versions by name
  check   BIN --xdf X                  contradictions inside the file, each with its evidence
  apply   BIN CHANGES --xdf X -o OUT   write a NEW file from a JSON list of changes and correct the
                                       calibration checksums

BIN is a 512K full read, a 64K MS43 partial or a 32K MS42 partial. X is the XDF for the same software
version and the same size: addresses differ between versions, so another one is refused. When the title of
the definition names no version, reading works with a note; --xdf-is 430069 states the version yourself.
Normal and extended load 430069 share the ID: when the load values read at twice or half the usual value,
reading works with a warning and apply refuses, unless --xdf-is says that the definition is right.

NAME is an item name (any case; the ' [No Translation]' of the MS42 definition may be left out) or a glob
('ip_ti_*', quote it). A name that stands for several different items is reported as ambiguous with the
addresses; name@0x4826C picks one.

Tables: rows are the y axis, columns the x axis, both counted from 0 in file order; show prints r0, c0 ...
Tables of one row or column are printed as a list.

Changes file (apply):
  {"title": "...", "changes": [
     {"name": "c_n_max_vs_diag", "value": 6000, "reason": "..."},
     {"name": "id_n_max_mt__gear", "cells": [{"row": 0, "col": 0, "value": 6700}], "reason": "..."}]}
  "value" sets a single value (or a flag: 0 or 1), "cells" sets cells of a table. Values are physical, in
  the unit show prints. Each is stored as the nearest value the bytes can hold; the output lists old,
  requested and stored. A value the bytes cannot hold is refused, and one outside the range written in the
  definition too (--ignore-limits allows that one). Checksum and ID items are refused.

Checksums: apply corrects the MS43 calibration monitor sum (0x72FFC) and then the calibration CRC-16
(MS43 0x73FE0, MS42 0x4FEE0). Both rules were reproduced on stock images of 430069 and MS43X001, the CRC
also on 0110C6. For other software they are written only if they reproduce the values of the input file;
otherwise the output says so, and MS4x Flasher corrects them while writing. The program area is never
changed; apply says when its checksums do not match. Nothing here talks to an ECU.

Exit codes: 0 ok, 1 check found contradictions or a name matched nothing or is ambiguous, 2 bad input,
3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before ms43_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms43_defs as md  # noqa: E402
from ms43_defs import Defs, Image, Item, bound, die, fmt  # noqa: E402

FLASHER = "MS4x Flasher corrects all checksums while writing [wiki: Flashing Tools]"
WIDTH = 118


# --------------------------------------------------------------------------- opening


def open_bin(path) -> Image:
    img = md.open_image(path)
    md.need_family(img)
    return img


def pair(bin_path, xdf_path, xdf_is: str, strict: bool = False) -> Tuple[Image, Defs]:
    """A file with its definition; refused when they do not belong together."""
    img = open_bin(bin_path)
    d = md.load_xdf(xdf_path, xdf_is)
    ok, why = d.fit(img)
    if ok is False or (ok is None and strict):
        hint = f"; if it is for {img.software}, add --xdf-is {img.software}" if ok is None else \
            f"; needed: an XDF for {img.software}, {img.size_text}"
        die(f"{d.path} does not fit {img.path}: {why}{hint}")
    if ok is None:
        print(f"note: {why}; only the size was compared with the file", file=sys.stderr)
    scale = d.load_scale(img)
    if scale:
        if strict and not xdf_is:
            die(f"{d.path} may not fit {img.path}: {scale}. Nothing was written. If the definition is the right one, add "
                f"--xdf-is {img.software}")
        print(f"WARNING: {scale}", file=sys.stderr)
    for n in d.notes:
        print(f"note: {n}", file=sys.stderr)
    return img, d


def resolve(d: Defs, names: Sequence[str]) -> Tuple[List[Item], List[str]]:
    """(items in definition order, problems). An ambiguous name is a problem, a glob may match many."""
    chosen, problems = set(), []
    for name in names:
        double = d.ambiguous(d.find(name))
        hits = [] if double else d.match(name)
        if not hits:
            problems.append(double or d.unknown(name))
        chosen.update(id(i) for i in hits)
    return [i for i in d.items if id(i) in chosen], problems


def place(d: Defs, item: Item) -> str:
    """'0x7D9E4', or for a partial '0xD9E4 (0x7D9E4 in a 512K file)'."""
    text = f"0x{item.address:X}"
    lay = md.LAYOUTS["MS43" if d.software.startswith("43") else "MS42"]
    if d.software and d.top <= lay.size:
        text += f" (0x{item.address + lay.start:X} in a 512K file)"
    return text


# --------------------------------------------------------------------------- printing


def shown_axis(d: Defs, item: Item, key: str, data: bytes) -> Optional[md.AxisView]:
    """The axis for printing. None for one without an item and unit: its labels 1.00, 2.00 ... only count the cells
    and read like values. The volt labels of the sensor curves have a unit and stay."""
    a = d.axis(item, key, data)
    return a if a and (a.unit or a.note or d.axis_source(item.x if key == "x" else item.y)) else None


def grid_lines(d: Defs, item: Item, data: bytes, raw: bool) -> List[str]:
    """A table as text: 2-D as a grid, 1-D as axis / value pairs."""
    if raw:
        cells = [str(r) for r in d.raws(item, data)]
    else:
        dec = d.decimals(item, data)
        cells = [fmt(v, dec) for v in d.values(item, data)]
    x, y = (shown_axis(d, item, key, data) for key in "xy")
    out = []
    for key, a, n in (("x", x, item.cols), ("y", y, item.rows)):
        if a and n > 1:
            out.append(f"  {key}: {a.name or '(axis without an item)'}{f' [{a.unit}]' if a.unit else ''}"
                       + (f"  ({a.note})" if a.note else ""))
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


def misplaced_text(d: Defs, item: Item) -> str:
    """'' or what is wrong with the address the definition gives this item."""
    right = d.misplaced(item)
    if not right:
        return ""
    on = next(i for i in d.overlaps(item) if i.address == item.address)
    return (f"the definition gives it the address of {d.label(on)}, so these are the bytes of that table; "
            f"use {d.label(right)} at 0x{right.address:X} instead")


def value_text(d: Defs, item: Item, data: bytes, raw: bool = False) -> str:
    stored = d.raws(item, data)[0]
    if item.kind == "flag":
        return f"{'on' if stored & item.mask else 'off'} (bit mask 0x{item.mask:X} of 0x{stored:X})"
    if raw:
        return f"{stored} raw"
    unit = item.unit()
    return fmt(d.values(item, data)[0], d.decimals(item, data)) + (f" {unit}" if unit else "")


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
    head = f"  {c.name:<24} at 0x{c.at:05X}" if c.at >= 0 else f"  {c.name:<24}"
    if c.stored is None:
        return f"{head}: {c.why}"
    w = 2 * c.size
    text = f"{head}: stored 0x{c.stored:0{w}X}"
    if c.calculated is None:
        return f"{text}, not calculated: {c.why}"
    return f"{text}, calculated 0x{c.calculated:0{w}X}: {'match' if c.ok else 'MISMATCH'}"


def cmd_info(args) -> int:
    img = md.open_image(args.bin)
    print(f"{img.path}: {len(img.data)} bytes (0x{len(img.data):X})")
    md.need_family(img)
    known = "" if img.software in md.VERIFIED else "  (not one of the versions this tool was verified on)"
    print(f"family: {img.family}, {img.size_text}")
    print(f"calibration ID: {img.calibration_id} = software {img.software}{known}; text before it: {img.dataset}")
    if img.full:
        if not img.program_software:
            print("program software: no readable ID")
        else:
            print(f"program software: {img.program_software}" + ("" if img.program_software == img.software else
                  "  MISMATCH: this calibration belongs to other software, its addresses do not match the program"))
    if img.software == "430069":
        if not args.xdf:
            print("load scale: not checked; the extended load version shares this ID [assumed: none was read], --xdf X tells")
    print("checksums (boot CRC at 0x3C24 not calculated):" if img.full else "checksums:")
    bad = False
    sums = md.checksums(img)
    for c in sums:
        print(checksum_line(c))
        bad |= c.ok is False
    if bad:
        print("  a mismatch means bytes were changed without correcting the sum, or another tool wrote it; apply "
              f"corrects the calibration ones, {FLASHER}")
    for c in sums:
        if md.switched_off(img, c):
            print(f"  {md.switched_off(img, c)}: the {c.name} is not checked by the ECU "
                  "[wiki: Siemens MS43#Disabling Calibration Checksums]")
    if not args.xdf:
        print(f"definition needed: an XDF for {img.software}, {img.size_text} (base offset "
              f"0x{img.layout.start - img.shift:X}); give --xdf to test one")
    for path in args.xdf or ():
        d = md.load_xdf(path)
        ok, why = d.fit(img)
        print(f"{path}: {'fits' if ok else 'does not fit' if ok is False else 'cannot tell'} ({why})")
        ratios = d.load_ratios(img) if ok is not False else []
        if ratios and d.load_scale(img):
            print(f"  WARNING: {d.load_scale(img)}")
        elif ratios:
            n = sum(abs(r - 1) < 0.03 for r in ratios)
            print(f"  load scale: {n} of {len(ratios)} reference thresholds have the stock {img.software} value"
                  + (", so file and definition agree" if n > len(ratios) / 2 else ": not conclusive"))
        elif ok is not False and img.software in md.MS43_STOCK:
            print("  load scale: not checked, the definition lacks the reference thresholds")
    return 0


# --------------------------------------------------------------------------- show, explain, search


def item_json(d: Defs, item: Item, data: bytes) -> dict:
    out: dict = {"name": item.name, "address": f"0x{item.address:X}", "kind": item.kind, "unit": item.unit(),
                 "category": item.category, "rows": item.rows, "cols": item.cols, "equation": item.equation.text}
    try:
        raws, values = d.raws(item, data), d.values(item, data)
    except md.DefsError as e:
        return {**out, "error": str(e)}
    nice = [None if v is None else float(f"{v:.9g}") for v in values]
    if item.cells == 1:
        out.update(value=nice[0], raw=raws[0])
        return out
    for key in ("x", "y"):
        a = shown_axis(d, item, key, data)
        if a and (item.cols if key == "x" else item.rows) > 1:
            out[key] = {"name": a.name, "unit": a.unit, "values": a.values if any(
                v is not None for v in a.values) else a.texts}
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
    img, d = pair(args.bin, args.xdf, args.xdf_is)
    items, problems = resolve(d, args.names)
    shown = limited(items, args.limit)
    if args.json:
        print(json.dumps({"file": str(img.path), "software": img.software, "items": [item_json(d, i, img.data)
                          for i in shown], "not_shown": [d.label(i) for i in items[args.limit:]],
                          "problems": problems}, ensure_ascii=False, indent=1))
        return 1 if problems else 0
    for item in shown:
        if item.problem:
            print(f"{d.label(item)}: cannot be decoded: {item.problem}")
            continue
        try:
            if item.cells == 1:
                print(f"{d.label(item)} = {value_text(d, item, img.data, args.raw)}  [{item.category}]")
            else:
                unit = "raw" if args.raw else item.unit() or "no unit given"
                print(f"{d.label(item)}: {item.shape} (rows x columns), {unit}  [{item.category}]")
                for line in grid_lines(d, item, img.data, args.raw):
                    print(line)
        except md.DefsError as e:
            print(str(e))
        if misplaced_text(d, item):
            print(f"  WARNING: {misplaced_text(d, item)}")
    if len(items) > len(shown):
        print(f"... {len(items) - len(shown)} more items match (--limit)")
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems or not shown else 0


def explain_lines(d: Defs, item: Item, data: Optional[bytes]) -> List[str]:
    out = [f"{d.label(item)}  ({item.kind}, {item.category})"]
    add = out.append
    if item.title:
        add(f"  title in the definition: {item.title!r}")
    add(f"  description: {item.description or '(none in the definition)'}")
    kind = f"{'signed' if item.signed else 'unsigned'} {8 * item.size}-bit"
    order = "" if item.size == 1 else ", low byte first" if item.little else ", high byte first"
    if item.problem:
        add(f"  cannot be decoded: {item.problem}")
        return out
    add(f"  address: {place(d, item)}, {item.shape} (rows x columns), {kind}{order}")
    unit = item.unit()
    if item.kind == "flag":
        add(f"  flag: bit mask 0x{item.mask:X}")
    else:
        add(f"  unit: {unit or '(none given)'}   equation: {item.equation.text}")
    for var, uid in item.links.items():
        other = d.linked(uid)
        add(f"  {var} in the equation is {d.label(other) if other else f'item 0x{uid:X}, not found'}: changing that "
            f"item re-scales this one")
    if item.kind != "flag":
        span = d.storage_range(item, data or b"") if data or not item.links else None
        linear = bool(span) and d.linear(item, data or b"") is not None
        if span:
            step = d.step(item, data or b"")
            add(f"  storable: {fmt(span[0])} .. {fmt(span[1])} {unit}".rstrip()
                + (f", step {step:.6g} (one count{'' if linear else ', mid range'})" if step else ""))
        elif item.links:
            add("  storable range and step depend on that item's value: give --bin")
        if span and not linear:
            add("  the equation is not linear: the step changes over the range")
        if item.low is not None or item.high is not None:
            note = ""
            if data:
                note = d.declared_range(item, data)[2]
            elif span and item.high is not None and item.high < span[1] * 0.999:
                note = "narrower than the bytes can hold"
            add(f"  range written in the definition: {bound(item.low)} .. {bound(item.high)}" + (f" ({note})" if note else ""))
    for key, axis, n in (("x", item.x, item.cols), ("y", item.y, item.rows)):
        if not axis or n < 2:
            continue
        source = d.axis_item(axis)
        if source is None:
            if md.clean_unit(axis.units):
                add(f"  {key} axis: {n} points [{md.clean_unit(axis.units)}], no axis item")
            continue
        add(f"  {key} axis: {d.label(source)} [{md.clean_unit(axis.units)}], {n} points")
        users = [u for u in d.axis_users(source) if u is not item]
        if users:
            add(f"    shared with {len(users)} other item{'s' * (len(users) != 1)}; changing the axis re-scales all:")
            out.extend(wrapped([d.label(u) for u in users], "      "))
        else:
            add("    used by this item only")
    users = d.axis_users(item)
    if users:
        add(f"  this item is an axis of {len(users)} item{'s' * (len(users) != 1)}:")
        out.extend(wrapped([d.label(u) for u in users]))
    linked = d.link_users(item)
    if linked:
        add("  its value is part of the equation of: " + ", ".join(d.label(u) for u in linked))
    same = d.overlaps(item)
    if same:
        add("  shares bytes with: " + ", ".join(f"{d.label(u)} ({u.equation.text})" for u in same))
    if misplaced_text(d, item):
        add(f"  WARNING: {misplaced_text(d, item)}")
    if item.name.lower() == "ip_ti_add_dly__vb" and not d.software.startswith("0110"):
        add("  the scale is disputed: for the same stored counts the 430069 definition has 0.042667 ms, the MS43X001 one 0.032. "
            "Compare counts (show --raw); see references/injectors.md, 'Dead time: which scale is right' "
            "[xdf43: ip_ti_add_dly__vb; xdf43x: ip_ti_add_dly__vb]")
    if data and item.cells == 1:
        add(f"  in this file: {value_text(d, item, data)}")
    elif data:
        low, high = (fmt(v, d.decimals(item, data)) for v in extent(d.values(item, data)))
        add(f"  in this file: {low} .. {high} {unit}".rstrip())
        out.extend(grid_lines(d, item, data, False))
    return out


def extent(values: Sequence[Optional[float]]) -> Tuple[Optional[float], Optional[float]]:
    have = [v for v in values if v is not None]
    return (min(have), max(have)) if have else (None, None)


def cmd_explain(args) -> int:
    data = None
    if args.bin:
        img, d = pair(args.bin, args.xdf, args.xdf_is)
        data = img.data
    else:
        d = md.load_xdf(args.xdf, args.xdf_is)
    items, problems = resolve(d, args.names)
    print(f"definition: {d.path.name}, title {d.title!r}, software {d.software or 'not named'}")
    for item in limited(items, args.limit):
        print("\n".join(explain_lines(d, item, data)))
    if len(items) > args.limit:
        print(f"... {len(items) - args.limit} more items match (--limit)")
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


def cmd_search(args) -> int:
    d = md.load_xdf(args.xdf, args.xdf_is)
    words = [w.lower() for w in args.words]
    hits = []
    for item in d.items:
        name = item.name.lower()
        text = " ".join((name, item.title.lower(), item.description.lower(), item.category.lower()))
        if all(w in text for w in words):
            hits.append((sum(w in name for w in words), item))
    hits.sort(key=lambda h: -h[0])      # stable: names first, then definition order
    for item in limited([i for _, i in hits], args.limit):
        unit = item.unit()
        text = item.description if len(item.description) <= 110 else item.description[:107] + "..."
        print(f"{d.label(item)}  {item.shape}{f' {unit}' if unit else ''}  [{item.category}]" + (f"  {text}" if text else ""))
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
        a = d.axis(item, key, data) if n > 1 else None
        if a and (a.name or a.unit):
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
    dec, unit = d.decimals(item, data_b), item.unit()
    u = f" {unit}" if unit else ""
    if item.kind == "flag":
        return [f"{d.label(item)}: {value_text(d, item, data_a)} -> {value_text(d, item, data_b)}"]
    if item.cells == 1:
        return [f"{d.label(item)}: {fmt(va[0], dec)} -> {fmt(vb[0], dec)}{u}"]
    deltas = [vb[i] - va[i] for i in changed if va[i] is not None and vb[i] is not None]
    text = f"{d.label(item)}: {len(changed)} of {item.cells} cells"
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
        out.append(f"  an axis: re-scales {', '.join(d.label(i) for i in users[:12])}"
                   + (f" and {len(users) - 12} more" if len(users) > 12 else ""))
    return out + cell_lines(d, item, data_b, changed, va, vb, (dec, dec), limit)


def area_of(img: Image, at: int) -> str:
    start, end = img.cal_area
    if start <= at < end:
        return "calibration"
    if at < 0x10000:
        return "boot"
    if img.family == "MS42" and 0x40000 <= at < 0x48000:
        return "unused"
    return "program"


def outside_ranges(img: Image, a: bytes, b: bytes, cover: bytearray) -> Dict[str, List[Tuple[int, int, int]]]:
    """Changed bytes with a bit that no item shows: area -> (first, last, changed bytes); gaps up to 8 are joined."""
    out: Dict[str, List[Tuple[int, int, int]]] = {}
    if a == b:
        return out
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


def changed_cells(d: Defs, item: Item, a: bytes, b: bytes) -> List[int]:
    """Cells whose stored value differs; of a flag only its own bits count."""
    bits = item.mask if item.kind == "flag" else -1
    return [i for i, (p, q) in enumerate(zip(d.raws(item, a), d.raws(item, b))) if (p ^ q) & bits]


def same_along(item: Item, raws: Sequence[int], key: str) -> bool:
    """True when the table has the same value all along this axis: then its points do not matter."""
    rows = [tuple(raws[r * item.cols:(r + 1) * item.cols]) for r in range(item.rows)]
    return len(set(rows if key == "y" else zip(*rows))) == 1


def moved_axes(d: Defs, item: Item, a: bytes, b: bytes) -> List[str]:
    """Names of the axes whose points differ between two files, if the table varies along them."""
    out = []
    for key, axis, n in (("x", item.x, item.cols), ("y", item.y, item.rows)):
        source = d.axis_source(axis) if n > 1 else None
        if source and not source.problem and source.end <= len(a) and changed_cells(d, source, a, b) \
                and not all(same_along(item, d.raws(item, data), key) for data in (a, b)):
            out.append(source.name or f"own {key} axis")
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
    dec, unit = d.decimals(item, b), item.unit()
    if max(map(abs, off)) <= (d.step(item, b) or 0.0) * 1.001:
        return "the same within one count at the old points"
    return "at the old points {} .. {} {}".format(*(("+" if v > 0 else "") + fmt(v, dec) for v in (min(off), max(off))),
                                                  unit).rstrip()


# Injection times in ms that follow the injector flow [references/injectors.md, group A]
INJECTOR_TIMES = ("ip_ti_tco_1_is_ivvt__n__maf", "ip_ti_tco_2_is_ivvt__n__maf", "ip_ti_tco_1_pl_ivvt_1__n__maf",
                  "ip_ti_tco_1_pl_ivvt_2__n__maf", "ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_ti_tco_2_pl_ivvt_2__n__maf",
                  "ip_tib__n__maf", "ip_tipr_cst__tco", "ip_ti_cst__n__tco", "ip_ti_cst_ron98__n__tco", "ip_ti_cst_e85__n__tco",
                  "ip_ti_slow_wf_thd_min__tco", "ip_ti_fast_wf_thd_min__tco", "ip_ti_pvs__pvs__n", "ip_ti_lgrd_ast__tco",
                  "id_ti_inc_wf__n", "id_ti_dec_wf__n", "c_ti_add_wf_tra", "c_ti_ad_add_max", "c_ti_ad_add_min",
                  "c_ti_ad_add_mmv_dif")


@dataclass
class Scaled:
    """One injection time in two files: (old, new) of the cells that were not 0, and the step of the storage."""
    name: str
    step: float
    pairs: List[Tuple[float, float]]
    changed: bool

    @property
    def ratio(self) -> float:
        return statistics.median(q / p for p, q in self.pairs)

    def evenly(self, scale: float) -> bool:
        """A table whose cells moved by this scale within 2 % or one count, a few excepted."""
        near = sum(abs(q - p * scale) <= max(1.001 * self.step, 0.02 * abs(p * scale)) for p, q in self.pairs)
        return self.changed and len(self.pairs) > 1 and near >= 0.75 * len(self.pairs)

    def follows(self, scale: float) -> bool:
        """Moved by this scale: tuned further by a few percent, or rounded to whole counts."""
        off = [abs(q - p * scale) / self.step for p, q in self.pairs]
        if not self.changed:
            return max(off) <= 0.501
        return abs(self.ratio / scale - 1) <= 0.06 or sum(o <= 1.001 for o in off) >= 0.75 * len(off)


def common_scale(rows: Sequence[Scaled]) -> Optional[float]:
    """The ratio, 10 % or more, by which more than half of the injection times moved, or None. At least 5 tables must have
    moved evenly: between any two stock value lists of the same software it is at most 2, so another engine is no rescale."""
    moved = [r for r in rows if r.changed and r.ratio > 0]
    best: List[Scaled] = []
    for row in moved:
        best = max(best, [r for r in moved if r.evenly(row.ratio)] if abs(row.ratio - 1) >= 0.1 else [], key=len)
    if len(best) < 5:
        return None
    scale = statistics.median(r.ratio for r in best)
    return scale if 2 * sum(r.follows(scale) for r in moved) > len(rows) else None


def rescale_lines(d: Defs, a: bytes, b: bytes) -> List[str]:
    """Injection times left behind when the others were scaled for another injector. Uses only the two files."""
    rows = []
    for item in filter(None, (d.only(name, len(a)) for name in INJECTOR_TIMES)):
        try:
            new = resampled(d, item, a, b) if moved_axes(d, item, a, b) else d.values(item, b)
        except ValueError:
            continue
        pairs = [(p, q) for p, q in zip(d.values(item, a), new) if p and q is not None]
        step = d.step(item, a)
        if pairs and step:
            rows.append(Scaled(d.label(item), step, pairs, bool(changed_cells(d, item, a, b))))
    scale = common_scale(rows)
    if scale is None:
        return []
    left = [r for r in rows if not r.follows(scale)]
    dead = d.only("ip_ti_add_dly__vb", len(a))
    same = dead is not None and not changed_cells(d, dead, a, b)
    if not left and not same:
        return []
    out = [f"INJECTION TIMES SCALED: {len(rows) - len(left)} of {len(rows)} moved by about x{scale:.3f}, as for another "
           f"injector or fuel" + ("; these did not:" if left else "")]
    for r in left:
        out.append(f"  {r.name}: " + (f"x{r.ratio:.3f}" if r.changed else "unchanged"))
    if same:
        out.append(f"  dead time {dead.name}: unchanged, which is right only if the injectors stayed the same")
    return out + ["  Which items belong together: references/injectors.md, 'Full item list for a rescale'"]


def cmd_diff(args) -> int:
    if args.cells < 0:
        die(f"--cells {args.cells}: give 0 or more")
    if args.xdf_b:
        return diff_versions(args)
    a, d = pair(args.a, args.xdf, args.xdf_is)
    b = open_bin(args.b)
    if (b.software, len(b.data)) != (a.software, len(a.data)):
        die(f"{args.b} is {b.software}, {b.size_text}; {args.a} is {a.software}, {a.size_text}. For another version or "
            f"size give its definition with --xdf-b")
    print(f"A {a.path}\nB {b.path}\n{a.software}, {a.size_text}, definition {d.path.name}")
    if a.data == b.data:
        print("identical")
        return 0
    groups: Dict[str, List[str]] = {}
    count = 0
    left: List[str] = []
    sums = md.checksums(a)
    for item in d.items:
        if item.problem or item.end > len(a.data) or is_checksum(item, sums):
            continue
        moved = moved_axes(d, item, a.data, b.data)
        changed = changed_cells(d, item, a.data, b.data)
        if not changed:
            if moved:
                left.append(f"{d.label(item)}: {', '.join(moved)}; {at_old_points(d, item, a.data, b.data)}")
            continue
        va, vb = d.values(item, a.data), d.values(item, b.data)
        count += 1
        lines = change_summary(d, item, va, vb, changed, a.data, b.data, args.cells)
        if moved:
            lines.insert(1, f"  on a moved axis ({', '.join(moved)}); {at_old_points(d, item, a.data, b.data)}")
        groups.setdefault(item.category, []).extend(lines)
    print(f"{count} item{'s' * (count != 1)} changed")
    for name in sorted(groups):
        print(f"{name}")
        for line in groups[name]:
            print(f"  {line}")
    if left:
        print(f"AXIS MOVED, CELLS NOT RESAMPLED: {len(left)}. The cells kept their numbers but now apply at other points; 'at "
              f"the old points' is how far the table is off where the old points were")
        for line in left:
            print(f"  {line}")
    for line in rescale_lines(d, a.data, b.data):
        print(line)
    linked = [i for i in d.items if i.links and not i.problem and d.raws(i, a.data) == d.raws(i, b.data)
              and d.values(i, a.data) != d.values(i, b.data)]
    if linked:
        print("stored bytes equal, shown values differ because the item in their equation changed: "
              + ", ".join(d.label(i) for i in linked))
    cover = d.coverage(len(a.data))
    moved = []
    for c in sums:
        if c.stored is None:
            continue
        cover[c.at:c.at + c.size] = b"\xFF" * c.size
        if a.data[c.at:c.at + c.size] != b.data[c.at:c.at + c.size]:
            moved.append(c.name)
    if moved:
        print(f"stored checksums that differ: {', '.join(moved)} (normal after an edit; check says if they are right)")
    outside = outside_ranges(a, a.data, b.data, cover)
    if not outside:
        print("no changed bytes outside the items of the definition")
    for area, runs in outside.items():
        print(f"changed bytes in the {area} area that no item covers: {sum(r[2] for r in runs)} in {len(runs)} place"
              f"{'s' * (len(runs) != 1)}")
        for first, last, n in runs[:args.places]:
            text = f"  0x{first:05X}" + (f"-0x{last:05X} ({n} bytes)" if last > first else "")
            if last - first < 8:
                text += f": {a.data[first:last + 1].hex(' ')} -> {b.data[first:last + 1].hex(' ')}"
            print(text)
        if len(runs) > args.places:
            print(f"  ... {len(runs) - args.places} more (--places)")
    return 0


def is_checksum(item: Item, sums: Sequence[md.Checksum]) -> bool:
    return any(c.at >= 0 and item.address < c.at + c.size and c.at < item.end for c in sums)


@dataclass
class Side:
    d: Defs
    item: Item
    data: bytes
    factor: float = 1.0             # converts to the unit of the other side

    def __post_init__(self) -> None:
        self.raws = self.d.raws(self.item, self.data)
        self.values = [None if v is None else v * self.factor for v in self.d.values(self.item, self.data)]
        self.step = (self.d.step(self.item, self.data) or 0.0) * self.factor
        self.dec = md.decimals_for(self.step)

    def at(self, raw: int) -> Optional[float]:
        try:
            return self.d.physical(self.item, raw, self.data) * self.factor
        except md.EquationError:
            return None


def grid(xs: Sequence[float], ys: Sequence[float], cells: Sequence[float], x: float, y: float) -> float:
    """A table read at x, y; rows follow each other in cells."""
    return sum(wx * wy * cells[r * len(xs) + c] for r, wy in md.weights(ys, y) for c, wx in md.weights(xs, x))


PRESSURE = {"hpa": 1.0, "kpa": 10.0}
SAME_UNIT = {"mg/strk": "mg/stk", "1/min": "rpm", "u/min": "rpm", "s-1": "1/s"}     # MS42 spelling


def unit_pair(a: str, b: str) -> Tuple[float, str]:
    """(factor from b to a, note). MS43X001 writes pressures in kPa, the stock definitions in hPa."""
    p, q = (SAME_UNIT.get(u.lower(), u.lower()) for u in (a, b))
    if p == q or not p or not q:
        return 1.0, ""
    if p[:3] in PRESSURE and q[:3] in PRESSURE and p[3:] == q[3:]:
        return PRESSURE[q[:3]] / PRESSURE[p[:3]], f"{b} in B converted to {a}"
    return 1.0, f"{a} / {b}, not converted"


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
    text = f"A {a.item.equation.text}, B {b.item.equation.text}" + ("" if b.factor == 1 else f" (x {fmt(b.factor)})")
    if (a.item.size, a.item.signed) != (b.item.size, b.item.signed):
        text += "; stored as " + " and ".join(f"{'signed' if s.item.signed else 'unsigned'} {8 * s.item.size}-bit"
                                              for s in (a, b))
    elif a.step and b.step:
        ratio = b.step / a.step
        text += "; same size of a count, other offset" if abs(ratio - 1) < 1e-3 \
            else f"; one count is {ratio:.4g} times as much in B"
    return text


def a_own(item: Item, key: str) -> bool:
    axis = getattr(item, key)
    return bool(axis and axis.own)


def axes_differ(a: Side, b: Side) -> List[str]:
    out = []
    for key, n in (("x", a.item.cols), ("y", a.item.rows)):
        if n < 2:
            continue
        p, q = a.d.axis(a.item, key, a.data), b.d.axis(b.item, key, b.data)
        if not p or not q or not (p.name or a_own(a.item, key)) or not (q.name or a_own(b.item, key)):
            continue            # labels typed into the definition say nothing about the file
        k = unit_pair(p.unit, q.unit)[0]
        steps = [(s.d.step(i, s.data) or 0.0) * f for s, i, f in (
            (a, a.d.axis_item(getattr(a.item, key)), 1.0), (b, b.d.axis_item(getattr(b.item, key)), k)) if i]
        tol = max(steps, default=0.0) * 1.001 + 1e-9        # one count of the coarser axis
        far = [i for i, (v, w) in enumerate(zip(p.values, q.values))
               if (v is None) != (w is None) or (v is not None and abs(v - w * k) > tol)]
        if far:
            i = far[0]
            w = q.values[i]
            out.append(f"{key} axis differs at {len(far)} of {n} points, first {key}{i}: {p.texts[i]} against "
                       f"{fmt(None if w is None else w * k, 3)} {p.unit}".rstrip())
    return out


def diff_versions(args) -> int:
    """Two software versions, matched by item name, compared in physical units."""
    a, da = pair(args.a, args.xdf, args.xdf_is)
    b, db = pair(args.b, args.xdf_b, args.xdf_b_is)
    print(f"A {a.path}: {a.software}, {a.size_text}, {da.path.name}\nB {b.path}: {b.software}, {b.size_text}, {db.path.name}")
    names = [n for n in da.by_name if n in db.by_name]
    only_a = [da.label(i) for i in da.items if i.name.lower() not in db.by_name]
    only_b = [db.label(i) for i in db.items if i.name.lower() not in da.by_name]
    ambiguous, broken, shapes, units = [], [], [], []
    raw_equal: List[str] = []
    changed: Dict[str, List[str]] = {}
    rescaled: Dict[str, List[str]] = {}
    axes_only: List[str] = []
    twins: List[str] = []       # tables with the same stored numbers that mean something else
    same = values = same_raw = flat_raw = 0
    sums = (md.checksums(a, areas=("calibration",)), md.checksums(b, areas=("calibration",)))
    for name in names:
        ha, hb = da.by_name[name], db.by_name[name]
        if len(ha) > 1 or len(hb) > 1:
            ambiguous.append(f"{ha[0].name}: A " + ", ".join(f"0x{i.address:X}" for i in ha) + "; B "
                             + ", ".join(f"0x{i.address:X}" for i in hb))
            continue
        ia, ib = ha[0], hb[0]
        if is_checksum(ia, sums[0]) or is_checksum(ib, sums[1]):
            continue
        try:
            factor, unit_note = unit_pair(ia.unit(), ib.unit())
            sa, sb = Side(da, ia, a.data), Side(db, ib, b.data, factor)
        except md.DefsError as e:
            broken.append(str(e))
            continue
        flat = min(ia.rows, ia.cols) == 1 and min(ib.rows, ib.cols) == 1    # 1x16 and 16x1 are the same list
        scale_equal = same_scale(sa, sb)
        if ia.cells != ib.cells or (ia.shape != ib.shape and not flat):
            shapes.append(f"{ia.name}: {ia.shape} against {ib.shape}"
                          + ("" if scale_equal else f"; {ratio_text(sa, sb)}"))
            continue
        if unit_note:
            units.append(f"{ia.name}: {unit_note}")
        off = axes_differ(sa, sb) if ia.shape == ib.shape else []
        if ia.cells > 1 and sa.raws == sb.raws:
            if len(set(sa.raws)) == 1:
                flat_raw += 1
            else:
                same_raw += 1
                why = ["scale"] * (not scale_equal) + ["axis"] * bool(off)
                if why:
                    twins.append(f"{ia.name} ({', '.join(why)})")
        tail = f" ({'; '.join(off)}: the cells are not at the same points)" if off else ""
        tol = max(sa.step, sb.step) * 1.001 + 1e-9      # one count of the coarser side
        moved = [i for i, (p, q) in enumerate(zip(sa.values, sb.values))
                 if (p != q if ia.kind == ib.kind == "flag" else    # its raw value holds the neighbours' bits too
                     sa.raws[i] != sb.raws[i] if scale_equal else
                     p is None or q is None or abs(p - q) > tol)]
        if not moved:
            if off:
                axes_only.append(f"{ia.name}: {'; '.join(off)}")
            if scale_equal:
                same += 1
            elif sa.raws == sb.raws:
                # all cells zero (or below one count): both statements are true
                rescaled.setdefault(ratio_text(sa, sb), []).append(ia.name + " (raw equal too)")
            else:
                rescaled.setdefault(ratio_text(sa, sb), []).append(ia.name)
            continue
        if not scale_equal and sa.raws == sb.raws:
            i = max(moved, key=lambda k: abs((sa.values[k] or 0) - (sb.values[k] or 0)))
            raw_equal.append(f"{ia.name}: {ratio_text(sa, sb)}; e.g. raw {sa.raws[i]} is {fmt(sa.values[i], sa.dec)} in "
                             f"A, {fmt(sb.values[i], sb.dec)} in B {ia.unit()}".rstrip() + tail)
            continue
        values += 1
        lines = version_lines(sa, sb, moved, args.cells)
        lines[0] += tail
        if not scale_equal:
            lines.insert(1, f"  the equations differ too: {ratio_text(sa, sb)}")
        changed.setdefault(ia.category, []).extend(lines)

    def block(title: str, lines: Sequence[str]) -> None:
        if lines:
            print(f"{title}: {len(lines)}")
            for line in lines:
                print(f"  {line}")

    print(f"{len(names)} names in both definitions; {same} equal")
    print(f"tables with the same stored numbers: {same_raw} (and {flat_raw} flat ones). Not a proof of copying: the versions share "
          f"many stock tables")
    if twins:
        print(f"  of these, {len(twins)} have another scale or other axis points in B, so the same numbers mean something else. "
              f"Candidates for a raw copy; an untouched file can have some too, so compare with the car's first read:")
        for line in wrapped(twins):
            print(line)
    block("RAW EQUAL, PHYSICAL DIFFERS (same stored numbers, different equation: the two definitions disagree about the "
          "scale, or the firmware reads them differently)", raw_equal)
    if rescaled:
        total = sum(map(len, rescaled.values()))
        print(f"PHYSICAL EQUAL, SCALE DIFFERS (same value within one count, other stored numbers; copy these as physical "
              f"values, never as bytes): {total}")
        for text, items in sorted(rescaled.items(), key=lambda p: -len(p[1])):
            print(f"  {text}: {len(items)}")
            for line in wrapped(items):
                print(line)
    if changed:
        print(f"VALUES DIFFER: {values}")
        for cat in sorted(changed):
            print(f"{cat}")
            for line in changed[cat]:
                print(f"  {line}")
    block("SHAPE DIFFERS, not compared cell by cell", shapes)
    block("same cells, but axis points more than one count apart", axes_only)
    block("units differ", units)
    block("AMBIGUOUS names, not compared (show name@0xADDRESS)", ambiguous)
    block("not decoded", broken)
    for side, only in (("A", only_a), ("B", only_b)):
        print(f"only in the definition of {side}: {len(only)}" + ("" if args.missing or not only else " (--missing lists them)"))
        if args.missing:
            for line in wrapped(only):
                print(line)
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


WIKI = "wiki: Siemens MS43#"


class Checker:
    """Contradictions between values of one file. Every rule names its source; thresholds that no source
    gives come from the spread over the 39 community stock images and say so."""

    def __init__(self, img: Image, d: Defs):
        self.img, self.d, self.data = img, d, img.data
        self.findings: List[Tuple[str, str]] = []       # level, text
        self.skipped: List[str] = []

    def item(self, *names: str) -> Optional[Item]:
        return next(filter(None, (self.d.only(n, len(self.data)) for n in names)), None)

    def values(self, item: Optional[Item]) -> Optional[List[float]]:
        v = self.d.values(item, self.data) if item else None
        return v if v and all(x is not None for x in v) else None

    def one(self, *names: str) -> Optional[float]:
        v = self.values(self.item(*names))
        return v[0] if v else None

    def axis(self, item: Item, key: str) -> Optional[md.AxisView]:
        a = self.d.axis(item, key, self.data)
        return a if a and a.name and all(v is not None for v in a.values) else None

    def bad(self, text: str) -> None:
        self.findings.append(("CONTRADICTION", text))

    def note(self, text: str) -> None:
        self.findings.append(("note", text))

    # -- lookups

    def lookup(self, item: Item, x: float, y: float) -> Optional[float]:
        a, b, v = self.axis(item, "x"), self.axis(item, "y"), self.values(item)
        return grid(a.values, b.values, v, x, y) if a and b and v else None

    # -- rules

    def ids(self) -> None:
        if self.img.program_software and self.img.program_software != self.img.software:
            self.bad(f"the program area is {self.img.program_software}, the calibration {self.img.software}: items lie at "
                     f"other addresses in other versions [xdf43: ip_tib__n__maf; xdf56: ip_tib__n__maf]")

    def sums(self) -> None:
        for c in md.checksums(self.img):
            if c.ok is not False:
                continue
            text = f"{c.name} at 0x{c.at:X}: stored 0x{c.stored:X}, calculated 0x{c.calculated:X}"
            off = md.switched_off(self.img, c)
            if off:
                self.note(f"{text}. The ECU does not check it ({off}) [{WIKI}Disabling Calibration Checksums]; "
                          f"apply and MS4x Flasher correct it")
            else:
                self.bad(f"{text}. The ECU will not let the engine start on a wrong sum [{WIKI}Checksums]; "
                         + ("apply and MS4x Flasher correct it" if c.area == "calibration" else
                            "apply does not touch the program area, MS4x Flasher corrects it"))

    def axes(self) -> None:
        """Stock axes rise, a few fall throughout, and unused points repeat; none changes direction."""
        for item in self.d.items:
            users = self.d.axis_users(item, shared=False)      # a wrong address in the definition is no finding
            if users and (item.problem or item.end > len(self.data)):
                self.skipped.append(f"axis {self.d.label(item)}: {item.problem or 'outside the file'}")
                continue
            v = self.values(item) if users else None
            if not v or len(v) < 3:
                continue
            up = [i for i in range(1, len(v)) if v[i] > v[i - 1]]
            down = [i for i in range(1, len(v)) if v[i] < v[i - 1]]
            if up and down:
                odd = min((up, down), key=len)
                dec = self.d.decimals(item, self.data)
                self.bad(f"axis {self.d.label(item)} changes direction: "
                         + ", ".join(f"point {i}: {fmt(v[i - 1], dec)} then {fmt(v[i], dec)}" for i in odd[:4])
                         + f" {item.unit()}. Used by {', '.join(self.d.label(u) for u in users[:4])}"
                         + (f" and {len(users) - 4} more" if len(users) > 4 else ""))

    def limiter(self, kind: str, box: str) -> Optional[Item]:
        """The soft ('max') or hard ('max_max') speed limiter of the 'mt' or 'at' gearbox; MS42 has it over nvs."""
        return self.item(f"id_n_{kind}_{box}__gear", f"id_n_{kind}_{box}__nvs")

    def vo_tables(self) -> List[Item]:
        """The eight tables of load over manifold pressure, or [] when one is missing."""
        found = [self.item(f"ip_maf_vo_{k}__map__n") for k in range(1, 9)]
        return [i for i in found if i] if all(found) else []

    def limiters(self) -> None:
        for box, tag in (("manual", "mt"), ("automatic", "at")):
            soft, hard = self.limiter("max", tag), self.limiter("max_max", tag)
            a, b = self.values(soft), self.values(hard)
            if not a or not b or len(a) != len(b):
                self.skipped.append(f"limiter order, {box}: items not found")
                continue
            over = [i for i in range(len(a)) if a[i] > b[i]]
            if over:
                self.bad(f"{box}: soft limiter {soft.name} above hard limiter {hard.name}: "
                         + ", ".join(f"point {i}: {a[i]:.0f} > {b[i]:.0f} rpm" for i in over)
                         + f". The hard one cuts all cylinders first [{WIKI}Engine Speed Limiter]")
            level = [i for i in range(len(a)) if a[i] == b[i]]
            if level:
                self.note(f"{box}: soft and hard limiter equal at point {', '.join(map(str, level))} ({a[level[0]]:.0f} rpm); "
                          f"the soft one never acts alone there (stock on M52TUB25 automatics)")

    def top_rpm(self) -> Optional[float]:
        tops = [max(v) for v in (self.values(self.limiter("max_max", tag)) for tag in ("mt", "at")) if v]
        return max(tops) if tops else None

    def rpm_axis(self) -> None:
        top = self.top_rpm()
        if top is None:
            return
        for name in ("ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_iga_ron_98_pl_ivvt__n__maf", "ip_iga_ron98_pl__n__maf",
                     "ip_map_ve_8__map__n", "ip_af_target_ron98__maf__n"):
            item = self.item(name)
            for key in "xy" if item else "":
                a = self.axis(item, key)
                if a and a.unit.lower() in ("rpm", "1/min") and top - a.values[-1] > 400:
                    self.bad(f"{name}: last engine speed {a.values[-1]:.0f} rpm, highest hard limiter {top:.0f} rpm: "
                             f"{top - a.values[-1]:.0f} rpm run on the last point (stock images: at most 288) "
                             f"[assumed: end values are held]")

    def load_axis(self) -> None:
        """Load from the VO tables against the end of the fuel and ignition load axes."""
        vos = self.vo_tables()
        targets = [self.item(n) for n in ("ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_iga_ron_98_pl_ivvt__n__maf")]
        if not vos or not all(targets):
            self.skipped.append("load against the last axis point: no VO tables (MS43X001 calculates load from VE and "
                                "manifold pressure; the formula is not in the sources)")
            return
        pressure = self.axis(vos[0], "y")
        if not pressure:
            return
        last = pressure.values[-1]
        ambient = min(1013.0, last)
        where = f"at {ambient:.0f} hPa"
        if last > 1350:         # stock images end at 1200 .. 1300 hPa
            ambient, where = last, f"at the last pressure point, {last:.0f} hPa (extended: stock ends at 1200 to 1300)"
        for t in targets:
            rpm, load = self.axis(t, "y"), self.axis(t, "x")
            if not rpm or not load:
                continue
            best = max(((self.lookup(o, n, ambient) or 0.0), n, o.name) for o in vos for n in rpm.values)
            if best[0] > load.values[-1] * 1.02:
                self.bad(f"{t.name}: load axis {load.name} ends at {load.values[-1]:.0f} mg/stk, but {best[2]} gives "
                         f"{best[0]:.0f} mg/stk {where}, {best[1]:.0f} rpm: the map cannot follow the load beyond its "
                         f"last column [{WIKI}Extending VO Tables For Forced Induction]")

    def duty(self) -> None:
        t, enrich = self.item("ip_ti_tco_2_pl_ivvt_1__n__maf"), self.values(self.item("ip_ti_fl__n"))
        vos = self.vo_tables()
        rpm = self.axis(t, "y") if t else None
        if not t or not enrich or not vos or not rpm or len(enrich) != t.rows:
            self.skipped.append("injection time against the time available: no injection maps (MS43X001 calculates it from "
                                "c_inj_flow)" if self.img.software.startswith("43X") else
                                "injection time against the time available: items not found")
            return
        if max(enrich) >= 1:    # MS42 can hold 0.996 and MS43 0.496
            self.skipped.append("injection time against the time available: this XDF shows ip_ti_fl__n as raw numbers, "
                                "not as a factor")
            return
        top = self.top_rpm() or 1e9
        hits = []
        for i, n in enumerate(rpm.values):
            if not 1000 <= n <= top:
                continue
            load = max(self.lookup(o, n, 1013.0) or 0.0 for o in vos)
            ti = (self.lookup(t, load, n) or 0.0) * (1 + enrich[i])
            share = ti * n / 120000.0           # one injection per two revolutions
            if share > 0.9:
                hits.append(f"{n:.0f} rpm: {ti:.1f} of {120000 / n:.1f} ms ({100 * share:.0f} %)")
        if hits:
            self.bad(f"{t.name} x (1 + ip_ti_fl__n) at the VO load for 1013 hPa needs more than 90 % of the cycle: "
                     + "; ".join(hits) + f". Dead time and corrections come on top [{WIKI}Injector Duty Cycle] (stock images: "
                     f"up to 86 %)")

    def fuel_family(self) -> None:
        """All base injection maps carry the injector scale: one left behind shows as a ratio."""
        ref = self.item("ip_ti_tco_2_pl_ivvt_1__n__maf")
        v = self.values(ref)
        if not v:
            return
        for name, use in (("ip_ti_tco_2_pl_ivvt_2__n__maf", "warm part load, bank 2"),
                          ("ip_ti_tco_1_pl_ivvt_1__n__maf", "cold part load, bank 1"),
                          ("ip_ti_tco_1_pl_ivvt_2__n__maf", "cold part load, bank 2"),
                          ("ip_tib__n__maf", "VANOS fault" + (" and cold part load" if self.img.family == "MS42" else "")),
                          ("ip_ti_tco_2_is_ivvt__n__maf", "warm idle"), ("ip_ti_tco_1_is_ivvt__n__maf", "cold idle")):
            item = self.item(name)
            w, x, y = self.values(item), None, None
            if not w:
                continue
            x, y = self.axis(item, "x"), self.axis(item, "y")
            if not x or not y:
                continue
            ratios = []
            for r, n in enumerate(y.values):
                for c, load in enumerate(x.values):
                    base = self.lookup(ref, load, n)
                    if base and w[r * item.cols + c]:
                        ratios.append(w[r * item.cols + c] / base)
            mid = statistics.median(ratios) if ratios else 1.0
            if not 0.88 <= mid <= 1.14:
                self.bad(f"{name} ({use}) is {mid:.2f} times {ref.name} at the same speed and load (median; stock images "
                         f"0.97 .. 1.04): injector scaling belongs in all base injection maps [{WIKI}Aftermarket Injector "
                         f"Scaling; {WIKI}Base Injection Maps]")

    def cylinder_factors(self) -> None:
        odd = []
        for name in [f"t_ti_as_{k}" for k in range(7)] + [f"c_t_ti_as_{k}" for k in range(1, 7)]:
            v = self.one(name)
            if v is not None and abs(v - 1) > 0.004:
                odd.append(f"{name} = {fmt(v, 4)}")
        if odd:
            self.note(f"{', '.join(odd)}: the logged injection time does not contain these factors, the injectors do "
                      f"[{WIKI}Aftermarket Injector Scaling]")

    def vanos(self) -> None:
        """Setpoints within initial angle .. initial angle -/+ range; stock full load maps pass it by 1.5."""
        for side, sign in (("in", -1), ("ex", 1)):
            ini, span = self.one(f"c_cam_ini_{side}"), self.one(f"c_cam_adj_rng_max_{side}")
            if ini is None or span is None:
                self.skipped.append(f"VANOS range, {side}: items not found")
                continue
            lo, hi = sorted((ini, ini + sign * span))
            for item in self.d.items:
                parts = item.name.split("__")[0].split("_")
                if parts[:3] != ["ip", "cam", "sp"] or parts[-2:-1] != [side] and parts[-1] != side or "add" in parts \
                        or not {"is", "pl", "fl"} & set(parts):
                    continue
                v = self.values(item)
                if v and (min(v) < lo - 2 or max(v) > hi + 2):
                    self.bad(f"{item.name}: {fmt(min(v), 2)} .. {fmt(max(v), 2)} °CRK, outside {fmt(lo, 2)} .. {fmt(hi, 2)} "
                             f"(c_cam_ini_{side} {fmt(ini, 2)}, c_cam_adj_rng_max_{side} {fmt(span, 2)}; 2° tolerance, "
                             f"stock passes it by up to 1.5°) [{WIKI}Camshaft Calibration]")

    def flat_curves(self) -> None:
        """A sensor curve with one value everywhere: the sensor says nothing. None is flat in the stock images."""
        load = {0: ("id_maf",), 1: ("id_map",), 2: ("id_maf", "id_map")}.get(self.one("c_conf_load"), ())
        unused = ("id_saf", "ip_teg", "ip_toil", "ip_ff", *load)
        seen = set()
        for item in self.d.items:
            if item.category != "Sensor Definitions" or item.cells < 8 or item.problem or item.end > len(self.data) \
                    or item.address in seen or self.d.misplaced(item):
                continue
            if len(set(self.d.raws(item, self.data))) > 1:
                continue
            seen.add(item.address)
            v = self.d.values(item, self.data)[0]
            text = f"sensor curve {self.d.label(item)}: all {item.cells} cells are {fmt(v, 2)} {item.unit()}".rstrip() + \
                ", so the ECU gets the same reading at every voltage"
            wrong = [u for u in self.d.overlaps(item) if self.d.misplaced(u)]
            if wrong:
                text += (f". Likely cause: {wrong[0].name} was edited; the definition gives it the address of this table by "
                         f"mistake, the table it means is {self.d.misplaced(wrong[0]).name}")
            if item.name.startswith(unused):
                self.note(f"{text}; right only when this sensor is not used")
            else:
                self.bad(f"{text}. Restore the curve from an earlier read of this car [xdf43: id_maf_tab__v_maf; "
                         f"xdf43x: id_map_tab__v_saf; xdf42: id_maf_tab]")

    def torque_twins(self) -> None:
        """The monitor computes with its own copies: in all stock images they are at or above the main value."""
        for name, twins in (("ip_tq_max__n__pvs_cor_rpl", ("ip_tq_max_mon", "ip_tq_max_mon2")), ("c_tq_stnd", ("c_tqi_stnd_mon",))):
            item = self.item(name)
            v = self.values(item)
            x, y = (self.axis(item, k) if item and item.cells > 1 else None for k in "xy")
            low = []
            for twin in map(self.item, twins if v else ()):
                w = self.values(twin)
                if not w or (item.cells > 1 and not (x and y)):
                    continue
                pairs = [(p, w[0] if twin.cells == 1 else self.lookup(twin, x.values[i % item.cols], y.values[i // item.cols]))
                         for i, p in enumerate(v)]
                over = [(p - q, p, q) for p, q in pairs if q is not None and p - q > (self.d.step(twin, self.data) or 0.0)]
                if over:
                    low.append(f"{twin.name} (largest gap {max(over)[1]:.0f} against {max(over)[2]:.0f} Nm, {len(over)} of "
                               f"{item.cells} cells)")
            if low:
                self.bad(f"{name} is above its monitor cop{'ies' if len(low) > 1 else 'y'} {' and '.join(low)}: stock files hold "
                         f"the same limit in all, rounded up to even Nm. Raise them together (the copies end at 510 Nm) "
                         f"[xdf43: ip_tq_max__n__pvs_cor_rpl, ip_tq_max_mon, ip_tq_max_mon2, c_tq_stnd, c_tqi_stnd_mon]")

    def catalyst(self) -> None:
        """Catalyst protection is off only when every table is. Highest stock cells: 904 mg/stk and 839 °C."""
        pairs = ((("ip_maf_min_cop__n__iga_dif", "ip_maf_min_cop_ron__n__iga_dif"), 1200, "load"),
                 (("ip_temp_sub_cat_min_cop__iga_dif", "ip_temp_sub_cat_min_cop_ron__iga"), 950, "temperature"))
        off, on = [], []
        for names, least, _ in pairs:
            for name in names:
                v = self.values(self.item(name))
                if v:
                    (off if min(v) >= least else on).append(name)
        if not off or not on:
            return
        text = (f"catalyst protection is switched off in {', '.join(off)} but still active in {', '.join(on)}")
        if any(len({n in off for n in names if n in off + on}) > 1 for names, *_ in pairs):
            self.bad(f"{text}. The _ron tables are for poor fuel: it can still add fuel there "
                     f"[{WIKI}Catalyst Overheating Prevention]")
        else:
            self.note(f"{text}: it may still add fuel from the modelled temperature or load [assumed: whether one kind can act "
                      f"alone is not in the sources]")

    def full_load_raw(self) -> None:
        if self.img.family != "MS42":
            return
        v = self.values(self.item("ip_ti_fl__n"))
        if v and max(v) > 0.4:
            raw = -0.05 < min(v) - 0.5 and max(v) - 0.5 < 0.4
            self.bad(f"ip_ti_fl__n {fmt(min(v), 2)} .. {fmt(max(v), 2)}: full load asks for up to {100 * max(v):.0f} % more "
                     f"fuel, stock MS42 files hold 0 to 0.15" + (f". Read with the MS43 equation, which subtracts 0.5, the same numbers are "
                     f"{fmt(min(v) - 0.5, 2)} .. {fmt(max(v) - 0.5, 2)}: looks like a raw copy from an MS43 file. Check the other "
                     f"tables too (diff --xdf-b with that file)" if raw else "") + " [xdf42: ip_ti_fl__n; xdf43: ip_ti_fl__n]")

    def airflow_diag(self) -> None:
        low, high = self.one("c_maf_min_diag"), self.one("c_maf_max_diag")
        curve = self.values(self.item("id_maf_tab__v_maf", "id_maf_tab"))
        if low is None or high is None or not curve:
            self.skipped.append("airflow diagnosis thresholds: items not found")
            return
        top = max(curve)
        if min(curve) == top:
            return              # flat_curves reports it
        if low >= high:
            self.bad(f"c_maf_min_diag {fmt(low, 2)} is not below c_maf_max_diag {fmt(high, 2)} kg/h: every reading is a fault "
                     f"[{WIKI}Input Monitoring]")
        elif high >= top:
            self.bad(f"c_maf_max_diag {fmt(high, 2)} kg/h is at or above the end of the sensor curve ({fmt(top, 1)} kg/h): "
                     f"the short to positive fault can never set [{WIKI}Input Monitoring]")
        elif high < 0.5 * top:
            self.bad(f"c_maf_max_diag {fmt(high, 2)} kg/h is {100 * high / top:.0f} % of the end of the sensor curve "
                     f"({fmt(top, 1)} kg/h; stock images 87 to 96 %): airflow above it sets a sensor fault and the "
                     f"substitute load is used. Or the curve holds numbers for another scale [{WIKI}Input Monitoring]")

    def full_load(self) -> None:
        if self.img.family != "MS43":
            return
        item = self.item("id_pvs_fl__n")
        v = self.values(item)
        if v and max(v) > 85:
            self.bad(f"id_pvs_fl__n up to {fmt(max(v), 1)} °PVS: a manual pedal ends at 85, an automatic one at 89 before "
                     f"kick-down, so full load enrichment is not reached there [{WIKI}Drive-By-Wire; {WIKI}Activation]")

    def map_reduction(self) -> None:
        names = ["ip_fac_is_ivvt__tco__tco_st", "ip_fac_pl_ivvt__tco__tco_st", "ip_fac_cam_sp_in_is__tco__tco_st",
                 "ip_fac_cam_sp_ex_is__tco__tco_st", "ip_fac_cam_sp_in_pl__tco__tco_st", "ip_fac_cam_sp_ex_pl__tco__tco_st"]
        got = {n: self.values(self.item(n)) for n in names}
        if not all(got.values()):
            return
        full = [n for n, v in got.items() if min(v) > 0.99]
        if len(full) == len(names):
            self.note(f"map reduction is active: the six cold/warm factors are 1.0, so only the tco_1 maps are used and the "
                      f"tco_2 maps, RON91 and RON98 included, have no effect [{WIKI}Map Reduction]")
        elif full:
            self.bad(f"cold/warm factor 1.0 everywhere in {', '.join(full)} but not in "
                     f"{', '.join(n for n in names if n not in full)}: cold and warm maps are mixed [{WIKI}Map Reduction]")

    def storage(self) -> None:
        """Cells at the highest number the bytes hold, in maps where no stock image has one."""
        for item in self.d.items:
            if item.kind != "table" or item.cells < 16 or item.problem or not item.name.startswith(
                    ("ip_ti_tco_1_", "ip_ti_tco_2_", "ip_tib__", "ip_iga_ron", "ip_iga_e85", "ip_iga_tco_", "ip_maf_vo_",
                     "ip_map_ve_")):
                continue
            top = item.raw_range()[1]
            n = sum(r == top for r in self.d.raws(item, self.data))
            if n:
                r = self.d.storage_range(item, self.data)
                self.bad(f"{self.d.label(item)}: {n} cell{'s' * (n != 1)} at {fmt(r[1], 3)} {item.unit()}, the highest value "
                         f"the bytes hold: a larger intended value is clipped "
                         f"[xdf43: ip_iga_ron_98_pl_ivvt__n__maf, ip_maf_vo_*; xdf43x: ip_map_ve_*]"
                         + (f" [wiki: Siemens MS43 Extended Load Limit]" if item.name.startswith("ip_maf_vo_") else ""))

    def custom_firmware(self) -> None:
        if not self.img.software.startswith("43X"):
            return
        src = "wiki: MS43X Custom Firmware#"
        if self.one("c_abc_inc_load") == 0:
            self.bad(f"c_abc_inc_load = 0: a failed load sensor is never detected and the Alpha-N fall back stays off "
                     f"[{src}Sensor Diagnostics]")
        for lo, hi in (("c_map_min_diag", "c_map_max_diag"), ("c_ff_v_min_diag", "c_ff_v_max_diag"),
                       ("c_bc_pwm_min", "c_bc_pwm_max")):
            a, b = self.one(lo), self.one(hi)
            if a is not None and b is not None and a >= b:
                self.bad(f"{lo} {fmt(a, 2)} is not below {hi} {fmt(b, 2)}")
        # the limit acts only while the MAP sensor is the load input and its faults are counted
        limit = self.one("c_map_max_diag") if self.one("c_conf_load") == 0 and self.one("c_abc_inc_load") != 0 else None
        above = [(n, v) for n in ("c_ob_thr_ron98", "c_ob_thr_e85") for v in [self.one(n)]
                 if None not in (v, limit) and v >= limit]
        if above:
            self.bad(f"overboost cut {', '.join(f'{n} {v:.0f}' for n, v in above)} kPa is not below c_map_max_diag "
                     f"{limit:.0f} kPa: under rising boost the load sensor fault comes first and the ECU runs on Alpha-N instead of cutting "
                     f"[{src}Sensor Diagnostics; {src}Overboost Protection]")
        self.copied_rows()
        soft = self.values(self.item("id_n_max_mt__gear"))
        lc, launch = self.one("c_conf_lc"), self.one("c_lc_n_max")
        if lc and soft and launch is not None and launch >= min(soft):
            self.bad(f"launch control on (c_conf_lc {lc:.0f}) with c_lc_n_max {launch:.0f} rpm, not below the soft limiter "
                     f"({min(soft):.0f} rpm): the normal limiter acts first [{src}Launch Control]")
        boost = self.one("c_conf_bc")
        if not boost:
            return
        last = None
        ve = self.item("ip_map_ve_1__map__n")
        axis = self.axis(ve, "y") if ve else None
        if axis:
            last = axis.values[-1]
        sensor = self.values(self.item("id_map_tab__v_saf", "id_map_tab__v_map_1__v_map_2"))
        for fuel in ("ron98", "e85"):
            cut = self.one(f"c_ob_thr_{fuel}")
            req = self.values(self.item(f"ip_bc_map_req_{fuel}__gear__n"))
            want = max(req) if req and boost == 2 else None
            if want is not None and cut is not None and want >= cut:
                self.bad(f"boost request ip_bc_map_req_{fuel}__gear__n up to {want:.0f} kPa, overboost cut c_ob_thr_{fuel} at "
                         f"{cut:.0f} kPa: the injectors go off before the target is reached [{src}Overboost Protection]")
            if want is not None and last is not None and want > last:
                self.bad(f"boost request {fuel} up to {want:.0f} kPa, VE tables end at {last:.0f} kPa: cells beyond the last "
                         f"row do not exist [{src}Volumetric Efficiency]")
            if want is not None and sensor and want >= max(sensor):
                self.bad(f"boost request {fuel} up to {want:.0f} kPa, the MAP sensor curve ends at {max(sensor):.0f} kPa: the "
                         f"controller cannot see its target [{src}Sensor Definitions]")
            if want is not None and limit is not None and want >= limit:
                self.bad(f"boost request {fuel} up to {want:.0f} kPa, c_map_max_diag at {limit:.0f} kPa: a load sensor fault "
                         f"sets and the ECU falls back to Alpha-N [{src}Sensor Diagnostics]")

    def copied_rows(self) -> None:
        """Top rows of VE tables that repeat the row below; no published image has one."""
        found: Dict[str, List[str]] = {}
        for item in filter(None, (self.item(f"ip_map_ve_{k}__map__n") for k in range(1, 9))):
            raws, axis = self.d.raws(item, self.data), self.axis(item, "y")
            rows = [raws[r * item.cols:(r + 1) * item.cols] for r in range(item.rows)]
            first = next(r for r in range(item.rows) if all(row == rows[r] for row in rows[r:]))
            if not axis or first == item.rows - 1:
                continue
            kpa = [f"{v:.0f}" for v in axis.values]
            text = (f"every row is the same from {kpa[0]} to {kpa[-1]} kPa, so the VE does not depend on MAP" if not first else
                    f"{kpa[first + 1]} to {kpa[-1]} kPa (rows {first + 1} to {item.rows - 1}) repeat {kpa[first]} kPa (row "
                    f"{first}): the rows were added but never tuned, so the VE there is a guess")
            found.setdefault(text, []).append(item.name)
        maf = self.one("c_conf_load") == 1      # the calculated MAP hides part of the error there
        for text, names in found.items():
            (self.note if maf else self.bad)(
                f"{', '.join(names)}: {text}" + (". A note because the MAF is the load input (c_conf_load 1); tune them "
                "before a change to the MAP sensor" if maf else "")
                + " [wiki: MS43X Custom Firmware#Volumetric Efficiency]")

    def run(self, with_sums: bool) -> None:
        self.ids()
        if with_sums:
            self.sums()
        for rule in (self.axes, self.limiters, self.rpm_axis, self.load_axis, self.duty, self.fuel_family,
                     self.cylinder_factors, self.vanos, self.flat_curves, self.airflow_diag,
                     self.torque_twins, self.catalyst, self.full_load_raw, self.full_load, self.map_reduction, self.storage,
                     self.custom_firmware):
            rule()
        if not with_sums:
            self.skipped.append("checksums (--no-checksums)")


def cmd_check(args) -> int:
    img, d = pair(args.bin, args.xdf, args.xdf_is)
    c = Checker(img, d)
    c.run(not args.no_checksums)
    bad = [t for level, t in c.findings if level != "note"]
    print(f"{img.path}: {img.software}, {img.size_text}: {len(bad)} contradiction{'s' * (len(bad) != 1)}, "
          f"{len(c.findings) - len(bad)} note{'s' * (len(c.findings) - len(bad) != 1)}")
    for level, text in sorted(c.findings, key=lambda f: f[0] == "note"):
        print(f"{level}: {text}")
    for text in c.skipped:
        print(f"not checked: {text}")
    print("This compares values inside the file. It does not judge the tune.")
    return 1 if bad else 0


# --------------------------------------------------------------------------- apply


@dataclass
class Edit:
    item: Item
    index: int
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
    if not isinstance(changes, list) or not changes:
        die(f"{path}: needs {{\"title\": ..., \"changes\": [...]}} with at least one change")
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


def plan(d: Defs, img: Image, changes: Sequence[dict]) -> List[Edit]:
    """Every change as single cells, checked for names, shape and place. Nothing is encoded yet."""
    sums = md.checksums(img, areas=("calibration",))
    start, end = img.cal_area
    edits: List[Edit] = []
    for n, ch in enumerate(changes, 1):
        where = f"change {n}"
        if not isinstance(ch, dict) or not isinstance(ch.get("name"), str) or not ch["name"].strip():
            die(f"{where}: needs a \"name\"")
        where = f"{where} ({ch['name']})"
        extra = set(ch) - {"name", "value", "cells", "reason"}
        if extra:
            die(f"{where}: unknown keys {', '.join(sorted(map(repr, extra)))}")
        if ("value" in ch) == ("cells" in ch):
            die(f"{where}: give either \"value\" or \"cells\"")
        reason = ch.get("reason", "")
        if not isinstance(reason, str):
            die(f"{where}: reason must be text")
        hits = d.find(ch["name"])
        if not hits:
            die(f"change {n}: {d.unknown(ch['name'])}")
        if d.ambiguous(hits):
            die(f"{where}: {d.ambiguous(hits)}")
        item = hits[0]
        if item.problem:
            die(f"{where}: cannot be decoded: {item.problem}")
        if misplaced_text(d, item):
            die(f"{where}: {misplaced_text(d, item)}")
        if is_checksum(item, sums):
            die(f"{where}: a checksum; apply calculates it")
        if item.address < start + 16 or item.end > end:
            die(f"{where}: 0x{item.address:X} lies outside the calibration data (ID text or program area); not changed here")
        if "value" in ch:
            if item.cells != 1:
                die(f"{where}: a {item.shape} table; give \"cells\"")
            v = ch["value"]
            if item.kind == "flag":
                if v not in (0, 1):
                    die(f"{where}: a flag; value must be 0 or 1")
                v = int(v)
            edits.append(Edit(item, 0, numeric(v, where), reason))
            continue
        cells = ch["cells"]
        if not isinstance(cells, list) or not cells:
            die(f"{where}: cells must be a list of {{\"row\", \"col\", \"value\"}}")
        if item.kind == "flag":
            die(f"{where}: a flag; give \"value\"")
        for c in cells:
            if not isinstance(c, dict) or set(c) != {"row", "col", "value"}:
                die(f"{where}: each cell needs exactly row, col and value")
            row, col = c["row"], c["col"]
            if any(isinstance(k, bool) or not isinstance(k, int) for k in (row, col)):
                die(f"{where}: row and col are whole numbers from 0")
            if not (0 <= row < item.rows and 0 <= col < item.cols):
                y, x = (f" {a.name}" if a and a.name else "" for a in (d.axis(item, k, img.data) for k in "yx"))
                die(f"{where}: row {row}, col {col} is outside the {item.shape} table (rows 0..{item.rows - 1} are the y axis"
                    f"{y}, cols 0..{item.cols - 1} the x axis{x})")
            edits.append(Edit(item, row * item.cols + col, numeric(c["value"], f"{where} r{row} c{col}"), reason))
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


def write_values(d: Defs, img: Image, edits: Sequence[Edit], ignore_limits: bool) -> Tuple[bytearray, List[str]]:
    """(new bytes, notes); sets the raw value of each edit. Items used in other equations go first, so that those are
    encoded with the new scale."""
    data = bytearray(img.data)
    taken: Dict[int, Tuple[str, int]] = {}      # byte -> (who wrote it, bits)
    notes: List[str] = []
    bounds: Dict[int, Tuple] = {}
    in_equations = {id(d.linked(uid)) for i in d.items for uid in i.links.values()}
    for e in sorted(edits, key=lambda e: id(e.item) not in in_equations):
        item, name = e.item, d.label(e.item)
        row, col = divmod(e.index, item.cols)
        spot = name if item.cells == 1 else f"{name} r{row} c{col}"
        at = item.offset(row, col)
        now = bytes(data)
        if item.kind == "flag":
            old = item.read(now, at)
            raw = old | item.mask if e.value else old & ~item.mask
        else:
            raw = d.encode(item, e.value, now)
            if id(item) not in bounds:
                bounds[id(item)] = d.declared_range(item, img.data)
            low, high, note = bounds[id(item)]
            if note and f"{name}: {note}" not in notes:
                notes.append(f"{name}: {note}")
            slack = (d.step(item, now, raw) or 0.0) / 2 + 1e-9
            if (low is not None and e.value < low - slack) or (high is not None and e.value > high + slack):
                text = f"{spot}: {e.value:.10g} is outside the range {bound(low)} .. {bound(high)} written in the definition"
                if not ignore_limits:
                    die(f"{text} (--ignore-limits allows it; the bytes can hold it)")
                notes.append(f"{text}; written because of --ignore-limits")
        bits = item.mask if item.kind == "flag" else -1
        for k in range(at, at + item.size):
            who, used = taken.get(k, ("", 0))
            if used & bits:
                die(f"{spot}: these bytes are already set by {who} in this changes file")
            taken[k] = (spot, used | bits)
        data[at:at + item.size] = item.pack(raw)
        e.raw = raw
    return data, notes


def cmd_apply(args) -> int:
    img, d = pair(args.bin, args.xdf, args.xdf_is, strict=True)
    if img.program_software and img.program_software != img.software:
        die(f"{img.path}: the program area is {img.program_software}, the calibration {img.software}; nothing was written")
    out = Path(args.output)
    if out.suffix.lower() != ".bin":
        die(f"{out}: output must end in .bin")
    if os.path.lexists(out):
        raise FileExistsError(17, "exists", str(out))
    title, changes = read_changes(args.changes)
    edits = plan(d, img, changes)
    data, notes = write_values(d, img, edits, args.ignore_limits)
    lines = apply_report(d, img, edits, bytes(data))
    moved = 0
    for e in edits:
        at = e.item.offset(*divmod(e.index, e.item.cols))
        bits = e.item.mask if e.item.kind == "flag" else -1     # other flags share the byte
        moved += bool((e.item.read(img.data, at) ^ e.item.read(data, at)) & bits)
    sums = md.fix_checksums(data, img)
    write_new(out, bytes(data))
    print(f"wrote {out}" + (f": {title}" if title else ""))
    print(f"from {img.path} ({img.software}, {img.size_text}) with {d.path.name}")
    print(f"{len(edits)} value{'s' * (len(edits) != 1)} requested, {moved} changed"
          + ("" if moved == len(edits) else f"; {len(edits) - moved} already stored that way"))
    for line in lines:
        print(line)
    for n in notes:
        print(f"note: {n}")
    if d.notes:
        print("note: this definition holds patches. An item that belongs to a patch works only when the patch is in the "
              "program area; that was not checked")
    print("checksums:")
    for c, value, why in sums:
        w = 2 * c.size
        if value is None:
            print(f"  {c.name} at 0x{c.at:X}: NOT corrected: {why}. {FLASHER}")
        elif value == c.stored:
            print(f"  {c.name} at 0x{c.at:X}: 0x{value:0{w}X}, still correct")
        else:
            print(f"  {c.name} at 0x{c.at:X}: 0x{c.stored:0{w}X} -> 0x{value:0{w}X}")
    known = img.software in md.VERIFIED     # else a mismatch may only mean that the rule is another one
    if known and any(c.ok is False for c in md.checksums(img, areas=("calibration",))):
        print("  note: the input file already had a wrong calibration checksum: bytes were changed before this edit, and "
              "they are still in the new file")
    if not img.full:
        print(f"partial file: it holds no program area; it belongs on a {img.software} program")
        return 0
    if not img.program_software:
        print("note: the program area has no readable version, so it was not compared with the calibration")
    program = md.checksums(img, areas=("program",))
    print("program area unchanged" + ("; its checksums match" if all(c.ok for c in program) else ":"))
    for c in program:
        if c.calculated is None:
            print(f"  {c.name} at 0x{c.at:X}: not checked: {c.why}")
        elif not c.ok:
            print(f"  {c.name} at 0x{c.at:X}: " + ("was already WRONG in the input" if known else
                  f"does not match, but the calculation is not verified for {img.software}")
                  + f" (stored 0x{c.stored:X}, calculated 0x{c.calculated:X}), NOT corrected. {FLASHER}")
    return 0


def overlap_lines(d: Defs, item: Item, old: bytes, new: bytes, edited: Set[int]) -> List[str]:
    """What the edit did to other items on the same bytes. edited: ids of the items the changes file sets itself;
    write_values lets no two of them share bits, so their change is their own."""
    views, out = [], []
    for u in d.overlaps(item):
        if id(u) in edited or u.problem or u.end > len(new):
            continue
        changed = changed_cells(d, u, old, new)
        if not changed:
            continue
        same_table = md.table_name(u.name) == md.table_name(item.name)
        if same_table and (u.size, u.signed, u.equation.text) == (item.size, item.signed, item.equation.text):
            views.append(d.label(u))
            continue
        right = d.misplaced(u)
        if right:
            out.append(f"  {d.label(u)} shows the same change only because the definition gives it this address by mistake; the "
                       f"table it means, {d.label(right)}, is unchanged by this edit")
            continue
        i, dec, unit = changed[0], d.decimals(u, new), u.unit()
        spot = "" if u.cells == 1 else f"{cell_place(d, u, new, i)}: "
        text = (f"{d.label(u)}{f' [{unit}]' if unit else ''}, {spot}{fmt(d.values(u, old)[i], dec)} -> "
                f"{fmt(d.values(u, new)[i], dec)}" + (f" and {len(changed) - 1} more cells" if len(changed) > 1 else ""))
        out.append(f"  another equation for the same bytes: {text}. Only the one that fits the program is right" if same_table
                   else f"  WARNING: this also changed {text}: the definition puts both items on the same bytes")
    return ([f"  other views of the same bytes: {', '.join(views)}"] if views else []) + out


def apply_report(d: Defs, img: Image, edits: Sequence[Edit], new: bytes) -> List[str]:
    out: List[str] = []
    order: List[Item] = []
    for e in edits:
        if e.item not in order:
            order.append(e.item)
    changed = {id(i) for i in order}
    for item in order:
        mine = [e for e in edits if e.item is item]
        old, now = d.values(item, img.data), d.values(item, new)
        old_raw = d.raws(item, img.data)
        dec, unit = d.decimals(item, new), item.unit()
        out.append(f"{d.label(item)}{f' [{unit}]' if unit else ''}  {item.category}")
        for reason in dict.fromkeys(e.reason for e in mine if e.reason):
            out.append(f"  reason: {reason}")
        for e in mine:
            spot = "" if item.cells == 1 else f"{cell_place(d, item, new, e.index)}: "
            if item.kind == "flag":
                out.append(f"  {spot}old {fmt(old[e.index])}, requested {fmt(e.value)}, stored {fmt(now[e.index])}")
                continue
            off = now[e.index] - e.value if now[e.index] is not None else 0.0
            step = d.step(item, new, e.raw) or 0.0
            rounding = f", rounded by {off:+.4g}" if abs(off) > max(1e-6 * abs(e.value), 1e-3 * step) else ""
            out.append(f"  {spot}old {fmt(old[e.index], dec)}, requested {e.value:.10g}, stored {fmt(now[e.index], dec)}"
                       f" (raw {old_raw[e.index]} -> {e.raw}{rounding})" + ("  no change" if e.raw == old_raw[e.index] else ""))
        users = d.axis_users(item)
        if users:
            out.append(f"  AXIS of {len(users)} item{'s' * (len(users) != 1)}: their cells keep their values and now apply "
                       f"to the new points:")
            out.extend(wrapped([d.label(u) + (" (also changed here)" if id(u) in changed else "") for u in users]))
            v = [x for x in now if x is not None]
            if any(b > a for a, b in zip(v, v[1:])) and any(b < a for a, b in zip(v, v[1:])):
                out.append("  WARNING: the axis no longer runs in one direction; set all its points in one changes file")
        linked = d.link_users(item)
        if linked:
            out.append(f"  part of the equation of {', '.join(d.label(u) for u in linked)}: their bytes stay, their shown "
                       f"values change")
        out.extend(overlap_lines(d, item, img.data, new, changed))
    return out


# --------------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    summary, rest = __doc__.split("\n\n", 1)
    ap = argparse.ArgumentParser(prog="ms43_bin.py", description=summary, epilog=rest, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def command(name: str, func: Callable, text: str, epilog: str, xdf: bool = True) -> argparse.ArgumentParser:
        s = sub.add_parser(name, help=text, description=text, epilog=epilog, formatter_class=raw)
        s.set_defaults(func=func)
        if xdf:
            s.add_argument("--xdf", required=True, metavar="X", help="TunerPro definition for the software and size of BIN")
            s.add_argument("--xdf-is", metavar="VERSION", default="",
                           help="software of X when its title names none, e.g. 430069")
        return s

    s = command("info", cmd_info, "family, IDs, size, fitting definition, checksums",
                "example: ms43_bin.py info car.bin --xdf Siemens_MS43_MS430069_512K.xdf\n"
                "Reads the calibration ID at the start of the calibration + 8 (43006901 = software 430069).\n"
                "MISMATCH at a checksum: bytes were changed or another tool wrote it; not proof of a bad file.", xdf=False)
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--xdf", action="append", metavar="X", help="test whether this definition fits (repeatable)")
    s = command("show", cmd_show, "items with axes, units and values",
                "examples:\n  ms43_bin.py show car.bin --xdf X.xdf id_n_max_mt__gear c_n_max_hys\n"
                "  ms43_bin.py show car.bin --xdf X.xdf 'ip_iga_ron_*' --limit 2\n"
                "r0 c0 are the row and column numbers a changes file uses.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("names", nargs="+", metavar="NAME", help="item name, name@0xADDRESS or quoted glob")
    s.add_argument("--limit", type=int, default=20, help="most items to print (default 20)")
    s.add_argument("--raw", action="store_true", help="stored integers instead of physical values")
    s.add_argument("--json", action="store_true", help="physical and stored values as JSON")
    s = command("explain", cmd_explain, "one item: meaning, scale, range, address, axes, who shares them",
                "example: ms43_bin.py explain --xdf X.xdf ip_ti_tco_2_pl_ivvt_1__n__maf\n"
                "--bin adds the values of a file, and is needed for the range of an item whose equation uses\n"
                "another item (the AFR target tables of MS43X001).")
    s.add_argument("names", nargs="+", metavar="NAME", help="item name, name@0xADDRESS or quoted glob")
    s.add_argument("--bin", metavar="BIN", help="also show the values of this file")
    s.add_argument("--limit", type=int, default=10, help="most items to print (default 10)")
    s = command("search", cmd_search, "find items by words in name, description and category",
                "example: ms43_bin.py search --xdf X.xdf speed limiter manual\nEvery word must occur; hits in the name come "
                "first.")
    s.add_argument("words", nargs="+", metavar="WORD")
    s.add_argument("--limit", type=int, default=40, help="most items to print (default 40)")
    s = command("diff", cmd_diff, "what changed between two files",
                "examples:\n  ms43_bin.py diff stock.bin tuned.bin --xdf X.xdf\n"
                "  ms43_bin.py diff 430069.bin 43X001.bin --xdf X69.xdf --xdf-b X43X.xdf\n"
                "Same software: every changed item by category, then tables whose axis moved while their cells did not,\n"
                "then changed bytes no item covers, split into calibration, program and boot area. A table on a moved\n"
                "axis is also compared at the old axis points.\n"
                "With --xdf-b: items matched by name and compared in physical units. Reported apart: stored\n"
                "numbers equal but another equation (RAW EQUAL, PHYSICAL DIFFERS); value equal but another\n"
                "scale (PHYSICAL EQUAL, SCALE DIFFERS); values that differ; other shapes; ambiguous names.")
    s.add_argument("a", metavar="A")
    s.add_argument("b", metavar="B")
    s.add_argument("--xdf-b", metavar="Y", help="definition of B when it is other software or another size")
    s.add_argument("--xdf-b-is", metavar="VERSION", default="", help="software of Y when its title names none")
    s.add_argument("--cells", type=int, default=6, help="changed cells listed per table (default 6)")
    s.add_argument("--places", type=int, default=20, help="byte ranges listed per area (default 20)")
    s.add_argument("--missing", action="store_true", help="with --xdf-b: list the names only one definition has")
    s = command("check", cmd_check, "contradictions inside a file, with evidence",
                "example: ms43_bin.py check car.bin --xdf X.xdf\n"
                "Rules: IDs, checksums, axis direction, limiter order, speed and load against the last axis\n"
                "point, injection time against 90 % of the cycle, injector scale across the base maps, VANOS\n"
                "range, flat sensor curves, airflow fault thresholds, torque limits against the monitor copies,\n"
                "catalyst protection half off, full load pedal threshold, map reduction, clipped cells, on MS42 full load\n"
                "fuel pasted from MS43, and on MS43X001 boost, launch, overboost and sensor limits and copied VE\n"
                "rows. Exit 1 when a contradiction is found.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--no-checksums", action="store_true", help="leave the checksum rule out")
    s = command("apply", cmd_apply, "write a NEW file from a JSON list of changes",
                "example: ms43_bin.py apply car.bin changes.json --xdf X.xdf -o car_002.bin\n"
                "The changes format is in ms43_bin.py --help. The input is never modified and OUT must not exist.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("changes", metavar="CHANGES")
    s.add_argument("-o", "--output", required=True, metavar="OUT", help="new .bin file; must not exist")
    s.add_argument("--ignore-limits", action="store_true",
                   help="allow values outside the range written in the definition (never outside the bytes)")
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
