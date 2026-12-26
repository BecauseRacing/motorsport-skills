#!/usr/bin/env python3
"""Identify, read, compare, check and edit Siemens MS41.0 / MS41.1 / MS41.2 flash files offline.

Subcommands
  info    BIN [--def D]...             kind of file, family, part number, which definition fits, checksums, switches
  show    BIN --def D NAME...          items with axes, units and values; globs; --raw, --json, --limit
  explain --def D NAME...              one item: unit, equation, range, step, address, axes, and which other tables share
                                       an axis; --bin adds the values of a file
  list    --def D [WORD...]            items whose name, description or category holds every word (also: search)
  diff    A B --def D [--def-b E]      changed items by category with a cell summary, tables whose axis moved, and
                                       changed bytes outside every item. Two families are compared by name
  check   BIN --def D [--ref R]        contradictions inside the file, each with its evidence, then what holds, values to
                                       read and rules that could not run; --ref compares with an earlier read of the car:
                                       injector rescale, axes that moved without their tables, edits of one gearbox
  apply   BIN CHANGES --def D -o OUT   write a NEW file from a JSON list of changes and correct the calibration
                                       checksums; --cal-only writes just the calibration of a full file (a partial),
                                       --order file turns a memory read into the order a flash programmer needs

BIN is one of three kinds, told apart by their content:
  24 KB partial          24,576 bytes, the calibration from offset 0
  256 KB full file       262,144 bytes as a flash programmer reads the chip; the calibration starts at file 0x14000
  256 KB memory read     262,144 bytes in CPU order (.mem); the calibration starts at 0x10000. Each pair of 16 KB blocks is
                         exchanged against a full file
An edit keeps the order of its input. Addresses are printed as +0x0B14, the offset in the calibration (= position in a
partial), with the position in BIN beside it.

D is a TunerPro XDF or a RomRaider XML (one that holds several families: the one of BIN is taken; without a BIN say
--family ID12). A definition fits one family: ID41, ID43, ID59 (MS41.0), ID42, ID60, ID85 (MS41.1), ID12 (MS41.2). The
fit is proven on the bytes: before every table of an MS41 stand pointers to its axes. show and check refuse a definition
that does not fit, apply also one that cannot be proven. A single wrong entry in a fitting definition (table or axis
address, exchanged axes, a scale) is corrected or refused by itself, and the output says so.

NAME is a title ("Fuel Injection - Base"), a Siemens name (ip_tib__n__maf: every item of the XDF, the main ones with
RomRaider titles too), or a glob ('ip_iga*', quote it). name@0xB14 picks one of several. TABLE.x and TABLE.y are the
axes of a table; tables that name the same address share one.

Tables: rows are the y axis, columns the x axis, both counted from 0 in file order; show prints r0, c0 ...

Changes file (apply):
  {"title": "...", "changes": [
     {"name": "Engine Speed Limiter (Hard Limiter)", "value": 6720, "reason": "..."},
     {"name": "Ignition Timing - Base", "cells": [{"row": 0, "col": 0, "value": 12.0}]},
     {"name": "ip_tib__n__maf.x", "cells": [{"row": 0, "col": 11, "value": 900}]},
     {"name": "Fuel Injection - Base", "scale": 0.6},
     {"name": "Byte 7 - ABS/ASC / Purge / CRC (new)", "bit": 3, "value": 0},
     {"name": "Fuel Injection - Trim per Cylinder (new)", "cells": "all", "value": 100}]}
  An empty list, {"changes": []}, only repairs checksums, boot and program sum included; it needs no --def.
  "value" is physical, in the unit show prints. "raw" is the stored integer. "scale" multiplies the value. Without "cells"
  scale takes every cell. "cells" sets single cells of a table or points of an axis, each with row, col and one of
  value, raw, scale. "cells": "all" beside a "value" gives every cell that value. "bit" beside a "value" of 0 or 1 sets
  one bit of a one-byte item. Each value is stored as the nearest the bytes can hold; the output lists old, requested
  and stored. A value the bytes cannot hold is refused, and so are checksum and ID bytes and wrong entries of the
  definition. The program part is never edited.

Checksums: the calibration is covered by a chain of 15 or 16 sums, a full file also by a boot and a program sum. apply
corrects the calibration sums after every edit. A sum that was wrong in the input is corrected only where the rule gives
other sums of that input, and the output says so: an edited file that no tool has corrected yet and a damaged read look
the same. Nothing here talks to an ECU.

Exit codes: 0 ok, 1 check found contradictions, a name matched nothing or is ambiguous, or apply wrote the file but a
checksum in it is wrong, 2 bad input (apply wrote nothing), 3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import errno
import json
import math
import os
import statistics
import sys
import zlib
from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before ms41_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ms41_defs as md  # noqa: E402
from ms41_defs import CAL, Defs, Image, Item, die, fmt  # noqa: E402

WIDTH = 118
WIKI = "wiki: Siemens MS41#"
SUMS_SOURCE = "[repo: CAATZ/MS41-BSL-Unbricker/ms41_checksum.py]"


# --------------------------------------------------------------------------- opening


def open_bin(path) -> Image:
    img = md.open_image(path)
    md.need_family(img)
    return img


def title_of(img: Image) -> str:
    """'ID12 (091201, MS41.2), 256 KB full file'."""
    return f"{img.family} ({', '.join(filter(None, (img.text, img.variant)))}), {img.kind}"


def needed(img: Image) -> str:
    """Which definition a file needs."""
    if img.text[:4] not in md.FAMILIES:
        return f"no published definition for {img.text} is known"
    few = " (few tables for this family)" if img.family in ("ID42", "ID59", "ID85") else ""
    version = [name for name, v, _ in md.FAMILIES.values() if v == img.variant]
    return (f"a definition that holds {img.family}: MS41_Diolum_Definitions.xml (Diolum/Siemens-MS41-definitive-definitions) or \"MS41 ECU Definitions.xml\" "
            f"(Rustle333/Siemens-MS41){few}, both RomRaider" + (", or the XDF for 1429861 (ms4x-net/ms41)" if img.family == "ID41" else "")
            + (f". {img.variant} alone says too little: it is {' and '.join((', '.join(version[:-1]), version[-1]))}, each with addresses of its own" if len(version) > 1 else ""))


def pair(img: Image, def_path, strict: bool = False) -> Defs:
    """The definition for this file; refused when they do not belong together."""
    d = md.load_defs(def_path, img)
    ok, why = d.fit()
    if ok is False or (ok is None and strict):
        die(f"{d.path} does not fit {img.path}: {why}. Needed: {needed(img)}")
    for n in d.cautions():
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


def place(img: Optional[Image], address: int) -> str:
    """'+0x0B14 (0x14B14 in this file)'; program bytes by their position in the file."""
    at = f"+0x{address - CAL:04X}" if CAL <= address < md.CAL_END else ""
    if img is None or img.kind == md.OFFSETS:
        return at or f"0x{address ^ md.SWAP:X} of a full file"
    return f"{at} (0x{img.place(address):X} in this file)" if at else f"0x{img.place(address):X}"


def named(d: Defs, item: Item) -> str:
    """The name, and the Siemens name where the definition has both."""
    symbol = item.symbol if item.symbol.lower() != item.name.lower() else md.ALIASES.get(item.symbol, "")
    return d.label(item) + (f" ({symbol})" if symbol else "")


# --------------------------------------------------------------------------- printing


def some(names: Sequence[str], n: int, sep: str = ", ") -> str:
    """'a, b, c and 4 more'."""
    return sep.join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'s' * (n != 1)}"


def wrapped(names: Sequence[str], indent: str = "    ") -> List[str]:
    out, line = [], ""
    for n in names:
        if line and len(indent) + len(line) + 2 + len(n) > WIDTH:
            out.append(indent + line + ",")
            line = n
        else:
            line = f"{line}, {n}" if line else n
    return out + ([indent + line] if line else [])


def notes_of(item: Item) -> List[str]:
    """What is wrong with this item or its axes in the definition."""
    out = [t for t in (item.fault, item.note, item.doubt) if t]
    return out + [f"{k} axis: {t}" for k, a, _ in item.dims() for t in (a.fault, a.note) if t]


def shown_axis(d: Defs, item: Item, key: str, mem: bytes) -> Optional[md.AxisView]:
    a = d.axis(item, key, mem)
    return a if a and (a.name or a.unit or a.note or any(getattr(item, key).labels)) else None


def axis_name(d: Defs, item: Item, key: str) -> str:
    """'ip_igab__n__maf.x', and how many tables use it when it is shared."""
    source = d.axis_source(item, key)
    if source is None:
        return "(wrong entry in the definition)" if getattr(item, key).fault else "(labels of the definition)"
    n = len(d.axis_users(source))
    return f"{item.name}.{key}" + (f", shared by {n} tables" if n > 1 else "")


def grid_lines(d: Defs, item: Item, mem: bytes, raw: bool) -> List[str]:
    """A table as text: 2-D as a grid, 1-D as axis / value pairs."""
    dec = d.decimals(item)
    cells = [str(r) for r in d.raws(item, mem)] if raw else [fmt(v, dec) for v in d.values(item, mem)]
    x, y = (shown_axis(d, item, key, mem) for key in "xy")
    out = []
    for key, a, n in (("x", x, item.cols), ("y", y, item.rows)):
        if a and n > 1:
            out.append(f"  {key}: {axis_name(d, item, key)}{f' [{a.unit}]' if a.unit else ''}")
    if item.rows > 1 and item.cols > 1:
        heads = [f"c{i}" for i in range(item.cols)]
        tops = x.texts if x else [""] * item.cols
        sides = [f"r{i} {t}".rstrip() for i, t in enumerate(y.texts if y else [""] * item.rows)]
        w = max(map(len, cells + heads + tops)) + 1
        side = max(map(len, sides))
        for texts in (heads, tops) if x else (heads,):
            out.append("  " + " " * side + " |" + "".join(t.rjust(w) for t in texts))
        for r in range(item.rows):
            out.append("  " + sides[r].ljust(side) + " |" + "".join(t.rjust(w) for t in cells[r * item.cols:(r + 1) * item.cols]))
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


def bit_lines(item: Item, raw: int) -> List[str]:
    return [f"  bit {n}: {raw >> n & 1}  {text}" for n, text in item.bits]


def value_text(d: Defs, item: Item, mem: bytes, raw: bool = False) -> str:
    stored = d.raws(item, mem)[0]
    if item.kind == "bits":
        return f"0x{stored:02X} (binary {stored:08b})"
    state = item.state(mem)
    text = f"{stored} raw" if raw else f"{fmt(d.values(item, mem)[0], d.decimals(item))} {item.unit()}".rstrip()
    return text + (f"  = {state!r}" if state else f"  (0x{stored:02X}, no position of this switch in the definition)" if item.states else "")


# --------------------------------------------------------------------------- info


def sum_line(img: Image, c: md.Checksum) -> str:
    return f"  {c.name:<22} at {place(img, c.at)}: stored 0x{c.stored:04X}, calculated 0x{c.calculated:04X}: {'match' if c.ok else 'MISMATCH'}"


def behind(img: Image) -> List[int]:
    """Addresses behind the last calibration segment that are used, although no sum covers them."""
    found, ended = md.segments(img.mem)
    return [a for a in range(found[-1][1] + 4, CAL + 0x5DFE) if img.mem[a] != 0xFF] if ended else []


def strays(img: Image) -> List[Tuple[int, int]]:
    """(first, end) of the runs of used bytes where all known images are empty: behind the last segment, and in the 8 KB behind
    the calibration."""
    out: List[Tuple[int, int]] = []
    for a in behind(img) + [a for a in range(md.CAL_END, 0x18000) if img.full and img.mem[a] != 0xFF]:
        if out and out[-1][1] == a:
            out[-1] = out[-1][0], a + 1
        else:
            out.append((a, a + 1))
    return out


def stray_lines(img: Image, runs: Sequence[Tuple[int, int]], n: int = 8) -> List[str]:
    out = []
    for a, b in runs[:n]:
        size = "" if b - a == 1 else f" ({b - a} bytes)"
        out.append(f"  {place(img, a)}{size}: {img.mem[a:min(b, a + 16)].hex(' ').upper()}{' ...' if b - a > 16 else ''}")
    return out + ([f"  ... and {len(runs) - n} more places"] if len(runs) > n else [])


def other_order_lines(d: Defs, runs: Sequence[Tuple[int, int]], n: int = 12) -> List[str]:
    """The known items that a position of these bytes means in the other order of a 256 KB file."""
    img, out = d.image, []
    other, stray = md.swapped(img.mem), {at ^ md.SWAP for a, b in runs for at in range(a, b)}
    for item in d.items + d.axes:
        if item.problem or item.fault or not item.in_cal:
            continue
        hit = [at for at in range(item.address, item.end, item.size) if any(k in stray for k in range(at, at + item.size))]
        if not hit:
            continue
        text = f"  {place(img, hit[0] ^ md.SWAP)} is the place of {d.label(item)} ({place(img, hit[0])}) in the other order"
        if item.cells == 1 and item.kind != "bits":
            text += f": as that item the stray bytes read {value_text(d, item, other)}, the item itself holds {value_text(d, item, img.mem)}"
        else:
            text += f": {plural(len(hit), 'cell')} of {item.cells}"
        out.append(text)
    return out[:n] + ([f"  ... and {len(out) - n} more items"] if len(out) > n else [])


def switch_lines(img: Image) -> List[str]:
    """The published switches that turn the check of the sums off."""
    out = []
    if img.mem[md.CAL_CHECK_AT] & md.CAL_CHECK_OFF:
        out.append(f"the check of the calibration sums is switched off: control byte 7 = 0x{img.mem[md.CAL_CHECK_AT]:02X}, bit 4 is set {SUMS_SOURCE}")
    if img.full and img.mem[md.PROGRAM_CHECK_AT] != 0x30:
        now = img.mem[md.PROGRAM_CHECK_AT]
        out.append(f"the program check switch at 0x{img.place(md.PROGRAM_CHECK_AT):X} is 0x{now:02X}: "
                   + ("the check of the program sum is off" if now == 0xFF else "neither on (0x30) nor off (0xFF)") + f" {SUMS_SOURCE}")
    return out


def cmd_info(args) -> int:
    img = md.open_image(args.bin)
    print(f"{img.path}: {len(img.data)} bytes (0x{len(img.data):X})")
    md.need_family(img)
    known = md.FAMILIES.get(img.text[:4])
    print(f"kind: {img.kind}, calibration at 0x{img.place(CAL):X}")
    if img.kind == md.CPU_ORDER:
        print("  WARNING: a flash tool expects the order of a full file, in which each pair of 16 KB blocks is exchanged. Convert with apply --order file")
    if img.full:
        mine, other = ("a memory read", "a full file") if img.kind == md.CPU_ORDER else ("a full file", "a memory read")
        print(f"  in TunerPro or RomRaider take the definition entry for {mine}: with the one for {other} nearly every calibration address falls on empty "
              f"flash and reads FF (8160 rpm, 349.52 ms, 72 °CRK)")
    print(f"family: {img.family}" + (f", {known[1]}, DME part number of this family {known[2]}" if known else ": not one of the supported families")
          + (" (no image of it was at hand: addresses untested)" if img.family in md.UNTESTED else ""))
    print(f"calibration text: {img.text} at {place(img, md.TEXT_AT)}")
    if img.full:
        print(f"program text: {img.program or 'not readable'} at {place(img, md.PROGRAM_AT)}; part number: {img.part or 'not readable'}")
        if img.mixed:
            print("  MISMATCH: program and calibration are of two families; items lie at other addresses in each")
    if img.community:
        print(f"community firmware: {img.community} (MS41.3) at {place(img, md.COMMUNITY_AT)}, built on ID12")
    print("checksums:")
    sums, (_, ended) = md.checksums(img), md.segments(img.mem)
    cal = [c for c in sums if c.area == "calibration"]
    bad = [c for c in cal if not c.ok]
    print(f"  calibration: {len(cal) - len(bad)} of {len(cal)} segments match" + ("" if ended else "; the chain does not end with FFFF: damaged"))
    for c in bad + [c for c in sums if c.area != "calibration"]:
        print(sum_line(img, c))
    if any(not c.ok for c in sums):
        print("  WRONG SUMS: " + wrong_sums(sums))
    for line in switch_lines(img):
        print(f"  {line}")
    runs = strays(img)
    if runs:
        print(f"unknown bytes: {sum(b - a for a, b in runs)} behind the last calibration segment are not FF; no checksum and no known item covers them, and in the images "
              f"at hand this area is empty:")
        print("\n".join(stray_lines(img, runs)))
    if not args.definition:
        print(f"definition needed: {needed(img)}; give --def to test one")
    fits = False
    for path in args.definition or ():
        try:
            d = md.load_defs(path, img)
        except md.DefsError as e:
            print(f"does not fit: {e}")
            continue
        ok, why = d.fit()
        fits |= bool(ok)
        print(f"{path}: {d.kind}, {d.count} items: {'fits' if ok else 'does not fit' if ok is False else 'cannot tell'} ({why})")
        if ok:
            for line in other_order_lines(d, runs) if img.full and runs else ():
                print(line)
            for item in d.corrected + [i for i in d.items if i.problem or i.doubt and i not in d.corrected]:
                print(f"  wrong entry: {item.name}: " + "; ".join([item.problem] if item.problem else notes_of(item)))
    if args.definition and not fits:
        print(f"needed: {needed(img)}")
    return 0


def wrong_sums(sums: Sequence[md.Checksum]) -> str:
    if not any(c.ok for c in sums if c.area == "calibration"):
        return ("the rule gives none of the calibration sums: another rule, or a tool that never corrected them. apply does not write them")
    text = "bytes were changed and no tool has corrected the sums yet, or this is a bad read: read again and compare (diff)"
    return text + ". Repair: apply with the changes file {\"changes\": []}" + ("" if any(c.area != "calibration" and not c.ok for c in sums) else ", or with your next edit")


# --------------------------------------------------------------------------- show, explain, list


def item_json(d: Defs, img: Image, item: Item) -> dict:
    mem = img.mem
    out: dict = {"name": item.name, "symbol": item.symbol, "offset": f"0x{item.address - CAL:X}" if item.in_cal else None,
                 "file_address": f"0x{img.place(item.address):X}", "kind": item.kind, "unit": item.unit(), "category": item.category,
                 "rows": item.rows, "cols": item.cols}
    if notes_of(item):
        out["notes"] = notes_of(item)
    if item.problem:
        return {**out, "error": item.problem}
    raws = d.raws(item, mem)
    nice = [None if v is None else float(f"{v:.9g}") for v in d.values(item, mem)]
    out["equation"] = item.equation.text
    if item.state(mem):
        out["state"] = item.state(mem)
    if item.bits:
        out["bits"] = [{"bit": n, "text": text, "value": raws[0] >> n & 1} for n, text in item.bits]
    if item.cells == 1:
        return {**out, "value": nice[0], "raw": raws[0]}
    for key, n in (("x", item.cols), ("y", item.rows)):
        a = shown_axis(d, item, key, mem) if n > 1 else None
        if a:
            source = d.axis_source(item, key)
            out[key] = {"name": a.name, "unit": a.unit, "values": a.values if any(v is not None for v in a.values) else a.texts}
            if source:
                out[key]["shared_with"] = [d.label(u) for u in d.axis_users(source) if u is not item]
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
    exact = {id(i) for name in args.names for i in d.find(name)}        # asked for by name: always printed
    room = {id(i) for i in limited([i for i in items if id(i) not in exact], args.limit)} | exact
    shown, hidden = [i for i in items if id(i) in room], [d.label(i) for i in items if id(i) not in room]
    if args.json:
        print(json.dumps({"file": str(img.path), "kind": img.kind, "family": img.family, "calibration_text": img.text,
                          "items": [item_json(d, img, i) for i in shown], "not_shown": hidden, "problems": problems}, ensure_ascii=False, indent=1))
        return 1 if problems else 0
    for item in shown:
        if item.problem:
            print(f"{d.label(item)}: cannot be decoded: {item.problem}")
            continue
        if item.cells == 1:
            print(f"{named(d, item)} = {value_text(d, item, img.mem, args.raw)}  [{item.category}]")
            lines = bit_lines(item, d.raws(item, img.mem)[0])
        else:
            unit = "raw" if args.raw else item.unit() or "no unit given"
            print(f"{named(d, item)}: {item.shape} (rows x columns), {unit}  [{item.category}]")
            lines = ([f"  = {item.state(img.mem)!r}"] if item.state(img.mem) else []) + grid_lines(d, item, img.mem, args.raw)
        for line in lines + [f"  note: {n}" for n in notes_of(item)]:
            print(line)
    if hidden:
        print(f"... {len(hidden)} more items match (--limit {args.limit}):")
        print("\n".join(wrapped(hidden)))
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems or not shown else 0


def explain_lines(d: Defs, item: Item, img: Optional[Image]) -> List[str]:
    out = [f"{named(d, item)}  ({item.kind}, {item.category})"]
    add = out.append
    if item.description:
        add(f"  text of the definition file, not checked by this skill: {item.description}")
    if item.problem:
        return out + [f"  cannot be decoded: {item.problem}"]
    order = "" if item.size == 1 else ", low byte first"
    add(f"  address: {place(img, item.address)}, {item.shape} (rows x columns), {'signed' if item.signed else 'unsigned'} {8 * item.size}-bit{order}")
    add(f"  unit: {item.unit() or '(none given)'}   equation: {item.equation.text}")
    span, step = d.storage_range(item), d.step(item)
    if span:
        linear = d.linear(item) is not None
        add(f"  storable: {fmt(span[0])} .. {fmt(span[1])} {item.unit()}".rstrip() + (f", step {step:.6g}{'' if linear else ' in mid range'}" if step else ""))
    out.extend(f"  position {raw.hex(' ')}: {text}" for text, raw in item.states)
    if not img:
        out.extend(f"  bit {n}: {text}" for n, text in item.bits)
    for key, a, n in item.dims():
        source = d.axis_source(item, key)
        if source is None:
            add(f"  {key} axis: {n} points, " + (a.fault or "labels of the definition only: " + ", ".join(a.labels[:16])))
            continue
        add(f"  {key} axis: {source.name} at {place(img, source.address)}{f' [{source.unit()}]' if source.unit() else ''}, {n} points")
        users = [d.label(u) for u in d.axis_users(source) if u is not item]
        if users:
            add(f"    the same bytes are an axis of {plural(len(users), 'other table')}; a change re-scales all:")
            out.extend(wrapped(users, "      "))
        else:
            add("    used by this table only")
    users = [d.label(u) for u in d.axis_users(item)]
    if users:
        add(f"  these bytes are an axis of {plural(len(users), 'table')}:")
        out.extend(wrapped(users))
    same = d.overlaps(item)
    if same:
        add("  shares bytes with: " + ", ".join(f"{named(d, u)} ({u.equation.text})" for u in same))
    out.extend(f"  note: {n}" for n in notes_of(item))
    if img and item.cells == 1:
        add(f"  in this file: {value_text(d, item, img.mem)}")
        out.extend(bit_lines(item, d.raws(item, img.mem)[0]))
    elif img:
        have = [v for v in d.values(item, img.mem) if v is not None] or [0.0]
        dec = d.decimals(item)
        add(f"  in this file: {fmt(min(have), dec)} .. {fmt(max(have), dec)} {item.unit()}".rstrip())
        out.extend(grid_lines(d, item, img.mem, False))
    return out


def unbound(args) -> Defs:
    d = md.load_defs(args.definition, family=args.family)
    print(f"definition: {d.path.name}, {d.kind}, {d.title!r}, family {d.family or 'not named'}. Without a BIN its entries are not checked on bytes")
    return d


def cmd_explain(args) -> int:
    img = open_bin(args.bin) if args.bin else None
    d = pair(img, args.definition) if img else unbound(args)
    items, problems = resolve(d, args.names)
    for item in limited(items, args.limit):
        print("\n".join(explain_lines(d, item, img)))
    if len(items) > args.limit:
        print(f"... {len(items) - args.limit} more items match (--limit)")
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


def cmd_list(args) -> int:
    d = unbound(args)
    words = [w.lower() for w in args.words]
    hits = []
    for item in d.items:
        name = " ".join(d.names_of(item)).lower()
        text = " ".join((name, item.description.lower(), item.category.lower()))
        if all(w in text for w in words):
            hits.append((sum(w in name for w in words), item))
    hits.sort(key=lambda h: -h[0])      # stable: names first, then definition order
    for item in limited([i for _, i in hits], args.limit):
        print(f"{named(d, item)}  {place(None, item.address)}  {item.shape}{f' {item.unit()}' if item.unit() else ''}  [{item.category}]")
    if len(hits) > args.limit:
        print(f"... {len(hits) - args.limit} more (--limit)")
    if not hits:
        print("nothing found; every word must occur in the name, description or category", file=sys.stderr)
    return 0 if hits else 1


# --------------------------------------------------------------------------- diff


def cell_place(d: Defs, item: Item, mem: bytes, index: int) -> str:
    row, col = divmod(index, item.cols)
    parts = []
    for key, n, i in (("y", item.rows, row), ("x", item.cols, col)):
        a = shown_axis(d, item, key, mem) if n > 1 else None
        if a:
            parts.append(f"{a.texts[i]} {a.unit}".strip())
    return f"r{row} c{col}" + (f" ({', '.join(parts)})" if parts else "")


def signed(v: float, dec: int) -> str:
    return ("+" if v > 0 else "") + fmt(v, dec)


def change_lines(d: Defs, item: Item, va: Sequence[Optional[float]], vb: Sequence[Optional[float]], changed: Sequence[int],
                 mem: bytes, limit: int) -> List[str]:
    """'NAME: 12 of 192 cells, +1.5 .. +3 °CRK (+4.1 .. +9.0 %)' and the first cells."""
    dec, u = d.decimals(item), f" {item.unit()}" if item.unit() else ""
    if item.cells == 1:
        return [f"{named(d, item)}: {fmt(va[0], dec)} -> {fmt(vb[0], dec)}{u}"]
    pairs = [(va[i], vb[i]) for i in changed if va[i] is not None and vb[i] is not None]
    text = f"{named(d, item)}: {len(changed)} of {item.cells} {'points' if item.kind == 'axis' else 'cells'}"
    if pairs:
        lo, hi = min(q - p for p, q in pairs), max(q - p for p, q in pairs)
        text += f", {signed(lo, dec)}{u}" if fmt(lo, dec) == fmt(hi, dec) else f", {signed(lo, dec)} .. {signed(hi, dec)}{u}"
        if min(p for p, _ in pairs) > 0:
            rel = [100 * (q / p - 1) for p, q in pairs]
            text += f" ({min(rel):+.1f} .. {max(rel):+.1f} %)"
    out = [text]
    if d.axis_users(item):
        out.append(f"  an axis: re-scales {some([d.label(i) for i in d.axis_users(item)], 12)}")
    out += [f"  {cell_place(d, item, mem, i)}: {fmt(va[i], dec)} -> {fmt(vb[i], dec)}" for i in changed[:limit]]
    return out + ([f"  ... {len(changed) - limit} more cells (--cells)"] if len(changed) > limit else [])


def changed_cells(item: Item, a: bytes, b: bytes) -> List[int]:
    if a[item.address:item.end] == b[item.address:item.end]:
        return []
    return [i for i, at in enumerate(range(item.address, item.end, item.size)) if item.read(a, at) != item.read(b, at)]


def moved_axes(d: Defs, item: Item, a: bytes, b: bytes) -> List[str]:
    """'x' and 'y' of the axes whose points differ between two files, if the table varies along them."""
    out = []
    for key, _, _ in item.dims():
        source = d.axis_source(item, key)
        if not source or not changed_cells(source, a, b):
            continue
        for mem in (a, b):
            r, c = d.raws(item, mem), item.cols
            rows = [tuple(r[k * c:(k + 1) * c]) for k in range(item.rows)]
            if len(set(rows if key == "y" else zip(*rows))) > 1:
                out.append(key)
                break
    return out


SAME = "the same within one count at the old points"
KEPT, NEW, STILL, HELD = "kept", "new", "same", "held"      # what the cells of a table did when an axis moved, see refit


def axis_points(d: Defs, item: Item, a: bytes, b: bytes) -> List[Tuple[List[float], List[float]]]:
    """(points in a, points in b) of the x and of the y axis; the cell numbers where an axis has no readable points."""
    out = []
    for key, n in (("x", item.cols), ("y", item.rows)):
        old, new = ((v.values if v and None not in v.values else list(range(n))) for v in (d.axis(item, key, mem) for mem in (a, b)))
        out.append((old, new))
    return out


def at_old_points(d: Defs, item: Item, a: bytes, b: bytes) -> str:
    """'at the old points -0.4 .. +5.2 °CRK': table b read where the cells of a lie, minus those cells."""
    va, vb = d.values(item, a), d.values(item, b)
    (xa, xb), (ya, yb) = axis_points(d, item, a, b)
    if any(q < p for new in (xb, yb) for p, q in zip(new, new[1:])):
        return "not compared: an axis does not rise"
    if None in va or None in vb:
        return "not compared: cells without a value"
    off = [md.grid(xb, yb, vb, x, y) - va[r * item.cols + c] for r, y in enumerate(ya) for c, x in enumerate(xa)]
    if max(map(abs, off)) <= (d.step(item) or 0.0) * 1.001:
        return SAME
    dec = d.decimals(item)
    return f"at the old points {signed(min(off), dec)} .. {signed(max(off), dec)} {item.unit()}".rstrip()


def guarded(img: Image) -> List[Tuple[str, int, int]]:
    """(name, first, end) of the bytes that apply never takes from a changes file: IDs, sums and the chain of the sums."""
    out = [("header", CAL, CAL + 4), ("calibration text", md.TEXT_AT, CAL + 0x14)]
    for a, b in md.segments(img.mem)[0]:
        out += [("calibration checksum", b, b + 2), ("chain of the checksums", a, a + 2)]
    return out + [("boot checksum", md.BOOT_AT, md.BOOT_AT + 2), ("program checksum", md.PROGRAM_AT_SUM, md.PROGRAM_AT_SUM + 2)]


def touches(item: Item, ranges: Sequence[Tuple[str, int, int]]) -> str:
    return next((name for name, a, b in ranges if item.address < b and a < item.end), "")


def wanted_by(d: Defs, globs: Sequence[str]) -> Callable[[Item], bool]:
    globs = [g.lower() for g in globs]
    return lambda item: not globs or any(fnmatchcase(n.lower(), g) for n in d.names_of(item) for g in globs)


def cmd_diff(args) -> int:
    if args.cells < 0 or args.places < 0:
        die("--cells and --places: give 0 or more")
    a, b = open_bin(args.a), open_bin(args.b)
    if args.def_b or a.text[:4] != b.text[:4]:
        return diff_families(args, a, b)
    d = pair(a, args.definition)
    print(f"A {a.path}: {title_of(a)}\nB {b.path}: {title_of(b)}\ndefinition {d.path.name}, {d.title}")
    if a.full != b.full:
        print("note: a partial against a 256 KB file: only the calibration is compared")
    elif a.kind != b.kind:
        print("note: a full file against a memory read: compared address by address, the order of the blocks does not matter")
    whole = a.full and b.full
    ma, mb = a.mem, b.mem
    if (ma == mb) if whole else a.cal == b.cal:
        print("identical")
        return 0
    wanted, ids = wanted_by(d, args.only), guarded(a)
    groups: Dict[str, List[str]] = {}
    axes: List[List[str]] = []
    left: List[str] = []
    count = 0
    for item in d.items + d.axes:
        if item.problem or item.fault or touches(item, ids) or not wanted(item) or not (whole or item.in_cal):
            continue
        if item.kind != "axis" and not args.only and d.axis_users(item):
            continue                    # RomRaider files list an axis as a table too; TABLE.x below shows it
        moved, changed = moved_axes(d, item, ma, mb), changed_cells(item, ma, mb)
        if not changed:
            if moved:
                left.append(f"{named(d, item)}: {' and '.join(moved)}; {at_old_points(d, item, ma, mb)}")
            continue
        if item.states or item.kind == "bits":
            lines = [f"{named(d, item)}: {value_text(d, item, ma)} -> {value_text(d, item, mb)}"] if item.cells == 1 else \
                [f"{named(d, item)}: {item.state(ma) or 'no listed position'} -> {item.state(mb) or 'no listed position'}"]
            flips = d.raws(item, ma)[0] ^ d.raws(item, mb)[0] if item.bits else 0
            lines += [f"  bit {n}: {d.raws(item, ma)[0] >> n & 1} -> {d.raws(item, mb)[0] >> n & 1}  {text}" for n, text in item.bits if flips >> n & 1]
        else:
            lines = change_lines(d, item, d.values(item, ma), d.values(item, mb), changed, mb, args.cells)
        if moved:
            lines.insert(1, f"  on a moved axis ({' and '.join(moved)}); {at_old_points(d, item, ma, mb)}")
        lines += [f"  note: {n}" for n in notes_of(item)]
        if item.kind == "axis":
            axes.append(lines)
            continue
        count += 1
        groups.setdefault(item.category, []).extend(lines)
    only = " (of those --only names)" if args.only else ""
    print(f"AXES CHANGED: {len(axes)}{only}")
    for lines in axes:
        print("\n".join(f"  {line}" for line in lines))
    print(f"CONTENT CHANGED: {plural(count, 'item')}{only}")
    for name in sorted(groups):
        print(name)
        print("\n".join(f"  {line}" for line in groups[name]))
    if left:
        print(f"AXIS MOVED, CELLS NOT RESAMPLED: {len(left)}. The cells kept their numbers but now apply at other points; 'at the old "
              f"points' is how far the table is off where the old points were")
        print("\n".join(f"  {line}" for line in left))
    if not args.only:
        outside(args, a, b, d.coverage(), ids, whole)
    return 0


def outside(args, a: Image, b: Image, cover: bytearray, ids: Sequence[Tuple[str, int, int]], whole: bool) -> None:
    """Changed bytes that no item shows. Bytes of the program and behind the data are counted, not printed."""
    differ = []
    for name, first, end in ids:
        cover[first:end] = b"\1" * (end - first)
        if a.mem[first:end] != b.mem[first:end] and (whole or CAL <= first < md.CAL_END):
            differ.append(name)
    if differ:
        print(f"differ too: {', '.join(f'{n} x{differ.count(n)}' if differ.count(n) > 1 else n for n in dict.fromkeys(differ))} (normal after an edit; info "
              f"says if they are right)")
    data_end = max((e for n, _, e in ids if n == "calibration checksum"), default=md.CAL_END)
    runs: Dict[str, List[List[int]]] = {}
    for i in range(0 if whole else CAL, md.FULL if whole else md.CAL_END):
        if a.mem[i] != b.mem[i] and not cover[i]:
            area = "program and boot part" if not CAL <= i < md.CAL_END else "calibration" if i < data_end else "calibration behind the last checksum"
            mine = runs.setdefault(area, [])
            if mine and i - mine[-1][1] <= 8:
                mine[-1][1:] = [i, mine[-1][2] + 1]
            else:
                mine.append([i, i, 1])
    if not runs:
        print("no changed bytes outside the items of the definition")
    for area, mine in runs.items():
        print(f"changed bytes in the {area} that no item covers: {sum(r[2] for r in mine)} in {plural(len(mine), 'place')}")
        for first, last, n in mine[:args.places]:
            text = f"  {place(a, first)}: {plural(n, 'byte')}" + (f" up to {place(a, last)}" if last > first else "")
            if area == "calibration" and last - first < 8:
                text += f": {a.mem[first:last + 1].hex(' ')} -> {b.mem[first:last + 1].hex(' ')}"
            print(text)
        if len(mine) > args.places:
            print(f"  ... {len(mine) - args.places} more (--places)")


UNITS = {"rpm": "rpm", "kg/hr": "kg/h", "mg/stroke [limit = 1389]": "mg/stroke", "injector pulsewidth (ms)": "ms", "1/min": "rpm"}


def diff_families(args, a: Image, b: Image) -> int:
    """Two families, or two definitions: items matched by name and compared in physical units."""
    da, db = pair(a, args.definition), pair(b, args.def_b or args.definition)
    print(f"A {a.path}: {title_of(a)}, {da.path.name}\nB {b.path}: {title_of(b)}, {db.path.name}")

    def by_name(d: Defs) -> Dict[str, List[Item]]:
        out: Dict[str, List[Item]] = {}
        wanted = wanted_by(d, args.only)
        for i in d.items:
            if wanted(i):
                out.setdefault((i.name if da.kind == db.kind else d.names_of(i)[0]).lower(), []).append(i)
        return out

    na, nb = by_name(da), by_name(db)
    both = [n for n in na if n in nb]
    same = 0
    axes_off, shapes, units, skipped = [], [], [], []
    changed: Dict[str, List[str]] = {}
    for name in both:
        ia, ib = na[name][0], nb[name][0]
        if len(na[name]) > 1 or len(nb[name]) > 1 or any(i.problem or i.fault for i in (ia, ib)):
            skipped.append(ia.name)
            continue
        if ia.shape != ib.shape and (ia.cells != ib.cells or min(ia.rows, ia.cols) > 1 or min(ib.rows, ib.cols) > 1):
            shapes.append(f"{ia.name}: {ia.shape} against {ib.shape}")
            continue
        ua, ub = (UNITS.get(i.unit().lower(), i.unit().lower()) for i in (ia, ib))
        if ua and ub and ua != ub:
            units.append(f"{ia.name}: {ia.unit()} / {ib.unit()}")
            continue
        off = []
        for (key, _, n), (other, _, _) in zip(ia.dims(), ib.dims()):
            p, q = da.axis(ia, key, a.mem), db.axis(ib, other, b.mem)
            tol = max(da.step(s) or 0.0 if s else 0.0 for s in (da.axis_source(ia, key), db.axis_source(ib, other)))
            far = [i for i, (v, w) in enumerate(zip(p.values, q.values)) if v is not None and w is not None and abs(v - w) > 1.001 * tol + 1e-9]
            if far:
                off.append(f"{key} axis at {len(far)} of {n} points, first {key}{far[0]}: {p.texts[far[0]]} against {q.texts[far[0]]} {p.unit}".rstrip())
        va, vb = da.values(ia, a.mem), db.values(ib, b.mem)
        tol = max(da.step(ia) or 0.0, db.step(ib) or 0.0) * 1.001 + 1e-9           # one count of the coarser side
        if (ia.size, ia.equation.text) == (ib.size, ib.equation.text):
            tol = 1e-9
        moved = [i for i, (p, q) in enumerate(zip(va, vb)) if p is None or q is None or abs(p - q) > tol]
        if off:
            axes_off.append(f"{ia.name}: {'; '.join(off)}; " + ("cells differ too" if moved else "cells equal"))
        if moved:
            lines = change_lines(da, ia, va, vb, moved, a.mem, args.cells)
            if off:
                lines[0] += " (axes differ: the cells are not at the same points)"
            changed.setdefault(ia.category, []).extend(lines)
        else:
            same += not off

    def block(title: str, lines: Sequence[str]) -> None:
        if lines:
            print(f"{title}: {len(lines)}")
            print("\n".join(f"  {line}" for line in lines))

    print(f"{len(both)} names in both definitions; {same} equal")
    block("AXES DIFFER (points more than one count apart)", axes_off)
    if changed:
        print("CONTENT DIFFERS")
        for cat in sorted(changed):
            print(cat)
            print("\n".join(f"  {line}" for line in changed[cat]))
    block("SHAPE DIFFERS, not compared", shapes)
    block("UNITS DIFFER, not compared", units)
    block("not compared (name used twice, or a wrong entry)", skipped)
    for side, d, mine, others in (("A", da, na, nb), ("B", db, nb, na)):
        only = [d.label(i) for n, hits in mine.items() if n not in others for i in hits]
        print(f"only in the definition of {side}: {len(only)}" + ("" if args.missing or not only else " (--missing lists them)"))
        if args.missing:
            print("\n".join(wrapped(only)))
    print("Families keep an item at different addresses: carry values over by name and unit with apply, never as bytes.")
    return 0


# --------------------------------------------------------------------------- check


IMAGES = "ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3"

# CRC-32 of the stored bytes of a table in those images: tells "still the numbers of an unchanged file" without a copy of it
KNOWN = {"ip_tib__n__maf": (0x7A30DC86, 0xEB183CC0, 0x4DC6432B, 0xFAF71E92, 0x4160E9EA), "ip_ti_cst__n__tco": (0x19987F1E, 0x54289D79),
         "ip_ti_ivvt__n__maf": (0xC7ED9969, 0xD744FA1C, 0x9CB71624), "ip_tipr_cst__tco": (0x1BB6E1D9, 0xFD2CD9D8, 0x2E17498C),
         "ip_ti_add_dly__vb": (0x36A8E7A1,), "c_ti_min_iv": (0x83963F78,)}
# base fuel in ms per 100 mg/stroke, median of the cells at 100 to 600 mg/stroke, in those images
FUEL_RATE = {"ID41": 2.41, "ID59": 2.41, "ID42": 1.96, "ID60": 2.41, "ID12": 2.39}

# What an injector change touches: references/injectors.md, "Every item in milliseconds of injection"
BASE, VANOS_FUEL = "ip_tib__n__maf", "ip_ti_ivvt__n__maf"
TIMES = (VANOS_FUEL, "ip_ti_cst__n__tco", "ip_tipr_cst__tco")               # large times: take the factor of the base map
SMALL_TIMES = ("id_ti_add_stall__tco", "id_ti_add_rae__tco", "id_ti_add_rpl__tco", "id_ti_add_ris__tco", "c_ti_dec_reac", "c_ti_lgrd_ast",
               "ip_soi__n__ti.x", "ip_soi_st__n__ti.x")                     # small ones and axes in ms: the same factor
MS_AXES = ("ip_soi__n__ti.x", "ip_soi_st__n__ti.x", "Adaptation Additive - Warm-up Compensation.x")
KNOCK_LOAD = "ldpm_maf_1_9"
LEARNED = ("c_ti_ad_add_min", "c_ti_ad_add_max")                            # the factor, or left as they are
INJECTOR = ("ip_ti_add_dly__vb", "c_ti_min_iv")                             # data of the injector, never the factor
FACTORS = ("ip_ti_fl__n", "ip_ti_wup__n__maf", "ip_ti_cast__tia__tco")      # multiply the time: they follow by themselves
SCALING = f"[{WIKI}Aftermarket Injector Scaling]"

# (item, what it is, how sure a rise is a fault): lists that fall throughout in all six images
CURVES = (("ip_tco__v_tco", "coolant temperature sensor", True), ("ip_tia__v_tia", "intake air temperature sensor", True),
          ("ip_ti_add_dly__vb", "injector dead time over battery voltage", True),
          ("ip_ti_cst__n__tco", "cranking fuel over coolant temperature", False),
          ("ip_tipr_cst__tco", "first cranking pulse over coolant temperature", False))
NEVER_FLAT = (BASE, "ip_igab__n__maf", "ip_igab_cat_var__n__maf", "ip_igab_is__n__maf", "ip_ti_cst__n__tco", "ip_tipr_cst__tco",
              "ip_ti_wup__n__maf", "ip_ti_add_dly__vb", "ip_tco__v_tco", "ip_tia__v_tia", md.MAF_CURVE, VANOS_FUEL, "ip_iga_ivvt__n__maf")

NO_BASE_2 = ("ID59", "ID12")        # families without the ignition map for cars without lambda control

# (gearbox, hard limit, immediate limit): Siemens name or title; Rustle's file calls the immediate ones "High Load"
LIMITS = (("", ("c_n_max",), ("c_n_max_max",)),
          ("manual", ("Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)", "Engine Speed Limiter (MT)"),
           ("Engine Speed Limiter (Immediate) vs Vehicle Speed - Manual (new)", "Engine Speed Limiter (MT) (High Load)")),
          ("automatic", ("Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Automatic (new)", "Engine Speed Limiter (AT)"),
           ("Engine Speed Limiter (Immediate) vs Vehicle Speed - Automatic (new)", "Engine Speed Limiter (AT) (High Load)")))
# the same function for a manual and an automatic car
GEARBOXES = ((LIMITS[1][1], LIMITS[2][1]), (LIMITS[1][2], LIMITS[2][2]), (("ip_maf_min_ivvt__n__tco",), ("ip_dri_maf_min_ivvt__n__tco",)),
             (("VANOS - On/Off (Heavy Throttle) - Manual (new)", "VANOS - On/Off (Heavy Throttle) (MT)"),
              ("VANOS - On/Off (Heavy Throttle) - Automatic (new)", "VANOS - On/Off (Heavy Throttle) (AT)")))


def one_ratio(old: Sequence[float], new: Sequence[float], step: float) -> Tuple[float, bool]:
    """(middle ratio new / old, do nearly all values follow it within two stored steps)."""
    pairs = [(p, q) for p, q in zip(old, new) if abs(p) > 4 * step]
    if not pairs:
        return 1.0, all(p == q for p, q in zip(old, new))
    ratio = statistics.median(q / p for p, q in pairs)
    return ratio, follows(old, new, step, ratio)


def follows(old: Sequence[float], new: Sequence[float], step: float, ratio: float) -> bool:
    """Is new = old x ratio in nearly all values, within two stored steps or 5 %?"""
    return sum(abs(q - p * ratio) <= max(2 * step, 0.05 * abs(p * ratio)) for p, q in zip(old, new)) >= 0.9 * len(old)


def slope_dips(raws: Sequence[int], start: int) -> List[Tuple[float, int, int, int]]:
    """(how far the slope lies below that on both sides, point, points of the slopes compared with) along a rising curve. A
    slope is the rise over three points. Each side stands for its 24 points by the slope that four fifths of them do not
    exceed: a single jump in the curve is no slope to measure by."""
    s = [raws[k + 3] - raws[k] for k in range(len(raws) - 3)]
    first = start + 6                   # the curve starts with a jump

    def steep(a: int, b: int) -> int:
        return sorted(range(a, min(b, len(s))), key=s.__getitem__)[int(0.8 * (min(b, len(s)) - a - 1))]

    sides = ((k, steep(max(first, k - 24), k + 1), steep(k, k + 25)) for k in range(first, len(s)))
    return [(1 - s[k] / min(s[i], s[j]), k, i, j) for k, i, j in sides if min(s[i], s[j]) > 0]


def block_steps(v: Sequence[float], rows: int, cols: int) -> List[Tuple[float, Tuple[int, int, int, int]]]:
    """For each block of 2 x 2 cells and more with at least three sides inside the map: the smallest step at its border, beyond
    the steps before and after it, when all go the same way, else 0. Below the surroundings it is negative."""
    def excess(line: Sequence[float]) -> List[float]:
        d = [q - p for p, q in zip(line, line[1:])]
        near = [[d[k] for k in (i - 1, i + 1) if 0 <= k < len(d)] for i in range(len(d))]
        return [p - sum(n) / len(n) for p, n in zip(d, near)]

    ex = [excess(v[r * cols:(r + 1) * cols]) for r in range(rows)]      # ex[r][c]: from column c to c + 1
    ey = [excess(v[c::cols]) for c in range(cols)]                      # ey[c][r]: from row r to r + 1
    out = []
    for top in range(rows - 1):
        for bottom in range(top + 1, rows):
            for left in range(cols - 1):
                for right in range(left + 1, cols):
                    if (top > 0) + (bottom < rows - 1) + (left > 0) + (right < cols - 1) < 3:
                        continue
                    steps = [ex[r][left - 1] for r in range(top, bottom + 1) if left] + [-ex[r][right] for r in range(top, bottom + 1) if right < cols - 1]
                    steps += [ey[c][top - 1] for c in range(left, right + 1) if top] + [-ey[c][bottom] for c in range(left, right + 1) if bottom < rows - 1]
                    out.append((min(steps) if min(steps) > 0 else max(steps) if max(steps) < 0 else 0.0, (top, bottom, left, right)))
    return out


class Checker:
    """Contradictions between values of one file. What the images show is the spread over the six in IMAGES: one or two of
    each family, so a limit drawn from them is stated with its numbers."""

    def __init__(self, img: Image, d: Defs):
        self.img, self.d, self.mem = img, d, img.mem
        self.findings: List[Tuple[str, str]] = []       # level, text
        self.held: List[str] = []                       # checked and right
        self.values_read: List[str] = []                # values for the reader, no judgement
        self.skipped: List[str] = []                    # rules that did not run, and why
        self.judged: Set[Tuple] = set()                 # places of the items some rule compared

    def item(self, name: str) -> Optional[Item]:
        """An item a rule is about to compare."""
        item = self.d.only(name)
        if item:
            self.judged.add(item.spot)
        return item

    def values(self, name: str, mem: Optional[bytes] = None) -> Optional[List[float]]:
        item = self.item(name)
        v = self.d.values(item, mem or self.mem) if item else None
        return v if v and None not in v else None

    def axis(self, name: str, key: str) -> Optional[List[float]]:
        item = self.item(name)
        a = self.d.axis(item, key, self.mem) if item and self.d.axis_source(item, key) else None
        return a.values if a and a.rises else None

    def label(self, name: str) -> str:
        """'Fuel Injection - Base (ip_tib__n__maf)', whichever definition is used."""
        item = self.d.only(name)
        return named(self.d, item) if item and item.kind != "axis" else name

    def labels(self, names: Sequence[str]) -> str:
        return "; ".join(map(self.label, names))

    def known(self, name: str) -> bool:
        item = self.item(name)
        return bool(item) and zlib.crc32(self.mem[item.address:item.end]) in KNOWN[name]

    def bad(self, text: str) -> None:
        self.findings.append(("CONTRADICTION", text))

    def note(self, text: str) -> None:
        self.findings.append(("note", text))

    def lacks(self, rule: str, *names: str) -> bool:
        """Names the items a rule needs and cannot read."""
        gone = [f"{n} ({md.ALIASES[n]})" if n in md.ALIASES else n for n in names if self.values(n) is None]
        if gone:
            self.skipped.append(f"{rule}: not in the definition or not readable: {'; '.join(gone)}")
        return bool(gone)

    # -- rules

    def ids(self) -> None:
        if self.img.mixed:
            self.bad(f"the program is {self.img.program}, the calibration {self.img.text}: two families, whose items lie at other addresses")
        elif self.img.program:
            self.held.append(f"program {self.img.program} and calibration {self.img.text} are of one family")
        else:
            self.skipped.append("program and calibration of one family: " + ("no program text in the file" if self.img.full else "a partial holds no program"))
        if self.img.community:
            self.note(f"{self.img.community}: MS41.3 community firmware on ID12; the rules below come from images of BMW software")

    def sums(self) -> None:
        sums = md.checksums(self.img)
        bad = [c for c in sums if not c.ok]
        if bad:
            self.bad(f"{len(bad)} of {len(sums)} checksums do not match ({some([c.name for c in bad], 4)}): {wrong_sums(sums)}")
        else:
            self.held.append(f"all {len(sums)} checksums match")
        for line in switch_lines(self.img):
            self.note(line)

    def chain(self) -> None:
        """The segments reach over all tables, and nothing lies behind them."""
        found, ended = md.segments(self.mem)
        end = found[-1][1] + 2 if found else CAL
        open_ = [i for i in self.d.items if i.in_cal and i.dims() and not i.problem and not i.fault and i.end > end]
        if not ended:
            self.bad(f"the chain of the calibration checksums breaks off behind {place(self.img, end)}: a segment start was overwritten")
        elif open_:
            self.bad(f"the chain of the calibration checksums ends at {place(self.img, end)}, but {plural(len(open_), 'table')} lie behind it "
                     f"({some([self.d.label(i) for i in open_], 3)}): a segment start was overwritten, and their bytes are in no sum")
        elif md.chain_fault(self.img):
            self.bad(f"{md.chain_fault(self.img)}: a segment start was overwritten, matching sums do not show that")
        elif any(i.in_cal and i.dims() for i in self.d.items):
            self.held.append(f"the {len(found)} calibration segments cover all tables of the definition")
        if md.chain_fault(self.img) is None:
            self.skipped.append(f"number and end of the calibration segments: no known image of {self.img.community or self.img.text} to compare with")
        used = [] if open_ else behind(self.img)
        if used:
            text = f"{len(used)} bytes behind the last checksum are used, first at {place(self.img, used[0])}; in the six images all are FF up to +0x5DFD"
            if self.img.full:
                self.note(text)
            else:
                self.bad(f"{text}. A partial cut as one piece from file 0x14000 looks so: its last 8 KB lie at file 0x10000. Cut it with apply --cal-only")

    def tables(self) -> None:
        """Every table has its pointers, every axis its number of points and one direction."""
        d, wrong, proven, labelled = self.d, 0, 0, []
        for item in d.items:
            if item.dims() and not item.problem and item.in_cal:
                if item.fault:
                    wrong += 1
                    self.bad(f"{d.label(item)}: {item.fault}")
                elif any(a.fault or a.own is None for _, a, _ in item.dims()):
                    labelled.append(d.label(item))
                else:
                    proven += 1
        if labelled:
            self.skipped.append(f"pointers of {plural(len(labelled), 'list')} without a usable axis address in the definition: {some(labelled, 4)}")
        for a in d.axes:
            users = some([d.label(u) for u in d.axis_users(a)], 4)
            n = int.from_bytes(self.mem[a.address - a.size:a.address], "little")
            v, dec = d.values(a, self.mem), d.decimals(a)
            if None in v:
                continue
            turns = [i for i in range(1, len(v)) if v[i] < v[i - 1]]
            if n != a.cells:
                wrong += 1
                self.bad(f"axis {a.name}: the number of points before it is {n}, the table has {a.cells} (they agree in all six images). Used by {users}")
            elif turns and any(q > p for p, q in zip(v, v[1:])):
                wrong += 1
                self.bad(f"axis {a.name} does not run in one direction: " + ", ".join(f"point {i}: {fmt(v[i - 1], dec)} then {fmt(v[i], dec)}" for i in turns[:3])
                         + f" {a.unit()}. Used by {users}")
        if not proven:
            self.skipped.append("pointers and axes: the definition has no table that the bytes prove, so its addresses are untested")
        elif not wrong:
            self.held.append(f"{proven} tables have the pointers to their axes, {len(d.axes)} axes run in one direction and have their number of points")

    def flat(self) -> None:
        d, seen = self.d, 0
        self.lacks("wiped or flat", *(n for n in NEVER_FLAT if n != "ip_igab_cat_var__n__maf" or self.img.family not in NO_BASE_2))
        for name in NEVER_FLAT:
            item = d.only(name)
            if not item:
                continue
            raws = d.raws(item, self.mem)
            if len(set(raws)) > 1:
                seen += 1
                continue
            v = d.values(item, self.mem)[0]
            text = f"{self.label(name)}: all {item.cells} cells hold {fmt(v, 3)} {item.unit()} (raw {raws[0]}); it varies in all six images"
            if "ivvt" in name and abs(v) < 1e-9:
                self.note(text + ". With 0 everywhere the base map applies unchanged with VANOS on: right only if that was meant")
            else:
                self.bad(text + ": wiped or flattened")
        found = md.segments(self.mem)[0]
        end = found[-1][1] if found else CAL
        for fill, most in ((0xFF, 20), (0x00, 40)):         # the longest runs in the six images
            run = 0
            for at in range(CAL + 0x20, end + 1):
                if self.mem[at] == fill and at < end:
                    run += 1
                    continue
                if run > most + 40:
                    a, b = at - run, at
                    hit = [d.label(i) for i in d.items if i.address < b and a < i.end]
                    text = f"{place(self.img, a)}: {run} bytes of {fill:02X} in a row (at most {most} in the six images)"
                    one = [i for i in d.items if not i.problem and i.address <= a and b <= i.end + 1]     # + 1: the next byte may be the same
                    if not one:
                        self.bad(f"{text}: a wiped region. It holds {some(hit, 6) or 'no item of this definition'}")
                    elif not any(d.only(n) is i for n in NEVER_FLAT for i in one):      # those have their own rule
                        self.note(f"{text}, all inside {d.label(one[0])}: right only if it was set so on purpose")
                run = 0
        if seen:
            self.held.append(f"{seen} main tables and sensor curves are neither wiped nor flat")

    def curves(self) -> None:
        d, good = self.d, []
        self.lacks("direction of sensor, dead time and cranking curves", *(name for name, _, _ in CURVES))
        for name, what, sure in CURVES:
            item, v = self.item(name), self.values(name)
            if not v or len(set(v)) == 1:
                continue
            width = item.cols if item.cols > 1 else item.cells
            wrong = [i for i in range(1, len(v)) if i % width and v[i] > v[i - 1]]
            if not wrong:
                good.append(what)
                continue
            text = (f"{self.label(name)} ({what}) rises at {plural(len(wrong), 'place')}, first {cell_place(d, item, self.mem, wrong[0])}: "
                    f"{fmt(v[wrong[0] - 1], 3)} then {fmt(v[wrong[0]], 3)} {item.unit()}; it falls throughout in all six images")
            if sure and len(wrong) < len(v) - 1:
                self.bad(text)
            else:
                self.note(text + ". Right only if it was meant")
        if good:
            self.held.append(f"fall throughout: {', '.join(good)}")

    def maf(self) -> None:
        """256 points over the sensor voltage: 0 at the bottom, then rising to the end in all six images."""
        item = self.item(md.MAF_CURVE)
        if not item or item.cells != 256:
            self.skipped.append("MAF curve: not in the definition as 256 points")
            return
        raws, v = self.d.raws(item, self.mem), self.d.values(item, self.mem)
        if self.img.maf_scale == 2048:
            self.note(f"the program is set to the 2048 kg/h mode: it reads the MAF curve as twice what \"{item.name}\" shows, up to {2 * raws[255] / 64:.0f} kg/h "
                      f"[dio: {self.img.family}/MAF Mode - 2048 kg/hr (new)]. Right only if each raw cell was halved for it")
        elif not self.img.maf_scale:
            self.skipped.append("full scale of the MAF curve: the mode byte (1024 or 2048 kg/h) lies in the program, "
                                + (f"its place in program {self.img.program} is not known or it holds neither value" if self.img.full else "which a partial does not hold"))
        if len(set(raws)) == 1:
            return                      # reported by flat
        volts = lambda i: f"point {i} (r{i // item.cols} c{i % item.cols}, about {5 * i / 256:.2f} V)"
        falls = [i for i in range(1, 256) if raws[i] < raws[i - 1]]
        if falls:
            i = falls[0]
            self.bad(f"MAF curve falls at {plural(len(falls), 'place')}, first at {volts(i)}: {fmt(v[i - 1], 2)} then {fmt(v[i], 2)} kg/h. More air reads as "
                     f"less there; it rises throughout in all six images")
        start = next((i for i in range(1, 256) if raws[i] != raws[0]), 255)     # the zeros at the bottom, or what replaced them
        first = 255
        while first and raws[first - 1] == raws[255]:
            first -= 1
        capped = 255 - first >= 3
        if capped:
            text = (f"MAF curve is capped: from {volts(first)} on all points hold {fmt(v[255], 2)} kg/h. More flow than that is not seen, so load, "
                    f"fuel and ignition stay where they are while the air mass rises")
            if raws[255] == 65535:      # a sensor beyond the format cannot be entered otherwise
                self.note(text + ". It is the highest number the bytes hold")
            else:
                self.bad(text + ". In all six images it rises to the last point")
        level = [i for i in range(start, first + 1) if raws[i] == raws[i - 1]]
        if len(level) >= 4:
            self.bad(f"MAF curve does not rise at {len(level)} points, first at {volts(level[0])}: {fmt(v[level[0]], 2)} kg/h twice (none in the six images)")
        dip, at, before, after = max(slope_dips(raws, start), default=(0.0, 0, 0, 0), key=lambda t: t[0])
        spot = lambda i: f"r{i // item.cols} c{i % item.cols}"
        rise = lambda i: f"{spot(i)} to {spot(i + 3)}, {fmt(v[i], 3)} to {fmt(v[i + 3], 3)} kg/h = {(v[i + 3] - v[i]) / 3:.3f} per point"
        if dip > 0.15 and not falls:
            self.note(f"MAF curve bends at {volts(at)}: \"{item.name}\" rises from {rise(at)}. That is {100 * dip:.0f} % less than the smaller of the slopes before it "
                      f"({rise(before)}) and after it ({rise(after)}); under 1 % in the six images. Right for a correction measured at that flow, wrong for the curve "
                      f"of a sensor")
        elif not falls:
            self.held.append("the slope of the MAF curve has no local dip of 15 % or more")
        if not falls and len(level) < 4 and not capped:
            self.held.append(f"MAF curve rises to its last point, {v[255]:.0f} kg/h with x/64 (its bytes end at 1024 there)")

    def blocks(self) -> None:
        """A block of base fuel cells set off from all cells around it."""
        rule = "steps between neighbouring cells"
        base, x, v = self.item(BASE), self.axis(BASE, "x"), self.values(BASE)
        if self.img.family == "ID42":
            self.skipped.append(f"{rule}: the ID42 image has blocks of base fuel up to 13 % off their surroundings itself")
            return
        self.skipped.append(f"{rule}: only blocks in the base fuel map are looked for, 5 % or more off on every side; smoothness of other maps, single rows, columns and "
                            f"cells, and edits up to the edge of the map are not")
        if not base or not x or not v or min(v) <= 0 or min(x) <= 0 or base.rows < 4 or base.cols < 4:
            return
        size, (top, bottom, left, right) = max(block_steps([math.log(q / x[i % base.cols]) for i, q in enumerate(v)], base.rows, base.cols), key=lambda b: abs(b[0]))
        if abs(size) >= 0.05:
            self.note(f"{self.label(BASE)}: the block r{top}-r{bottom} c{left}-c{right}, from {cell_place(self.d, base, self.mem, top * base.cols + left)}, lies {100 * abs(math.expm1(size)):.0f} % "
                      f"or more {'above' if size > 0 else 'below'} its surroundings on every side (at most 2 % in the images other than ID42-alpina). Right only if the "
                      f"step at its border was meant")
        else:
            self.held.append("no block of base fuel cells is set off from its surroundings by 5 % or more")

    def load(self) -> None:
        """Load is mg/stroke with 1389 at the highest stored number: nothing above it exists for the program."""
        base = self.item(BASE)
        x = self.d.axis_source(base, "x") if base else None
        if not x:
            self.lacks("load axis", BASE + ".x")
            return
        v, users = self.d.values(x, self.mem), [self.d.label(u) for u in self.d.axis_users(x)]
        top, dec = v[-1], self.d.decimals(x)
        ending = [i for i, p in enumerate(v) if p >= md.LOAD_TOP * 0.999]
        twice = [i for i in range(1, len(v)) if v[i] == v[i - 1]]
        if len(ending) > 1:
            self.bad(f"load axis of ip_tib__n__maf: points {', '.join(f'c{i}' for i in ending)} all stand at {fmt(top, 0)} mg/stroke, the most the bytes hold. The "
                     f"columns behind c{ending[0]} are never reached. Used by {some(users, 5)}")
        elif twice:
            self.bad(f"load axis of ip_tib__n__maf: points c{twice[0] - 1} and c{twice[0]} both stand at {fmt(v[twice[0]], dec)} mg/stroke. Used by {some(users, 5)}")
        elif top > 0.98 * md.LOAD_TOP:
            self.note(f"load axis of ip_tib__n__maf ends at {fmt(top, 0)} mg/stroke, the ceiling of a load is {md.LOAD_TOP}: air beyond it is not seen by fuel or "
                      f"ignition. A higher load needs all loads re-scaled, not a longer axis")
        else:
            self.held.append(f"load axis of the fuel and ignition maps ends at {fmt(top, 0)} mg/stroke, below the ceiling of {md.LOAD_TOP}")
        fuel, maf = self.values(BASE), self.values(md.MAF_CURVE)
        flow = max(maf or [0]) * (2 if self.img.maf_scale == 2048 else 1)
        if maf and top > 0:
            self.values_read.append(f"the MAF curve ends at {flow:.0f} kg/h: the last load column, {fmt(top, 0)} mg/stroke, is reached up to {flow * md.STROKE / top:.0f} rpm")
        if fuel and len(v) == base.cols:
            level = [c for c in range(1, base.cols) if v[c] > 1.03 * v[c - 1]
                     and 2 * sum(fuel[r * base.cols + c] <= fuel[r * base.cols + c - 1] for r in range(base.rows)) > base.rows]
            rate = [statistics.median(fuel[c::base.cols]) / v[c] if v[c] else 0.0 for c in range(base.cols)]
            for c in reversed(range(1, base.cols)):         # a column before a flat one that is short of fuel already
                if c + 1 in level and c not in level and rate[c] < 0.93 * rate[c - 1]:
                    level.append(c)
            level.sort()
            if level and len(set(fuel)) > 1:
                self.bad(f"{self.label(BASE)} does not follow the load in most rows of {', '.join(f'c{c} ({fmt(v[c], 0)} mg/stroke)' for c in level)}: more air with the "
                         f"same time is lean in proportion. The time rises with load in all six images")
            elif len(set(fuel)) > 1:
                self.held.append("base fuel rises with load in every column")
        if not self.lacks("load axis against the MAF fault threshold", "c_maf_max_diag"):
            most = self.values("c_maf_max_diag")[0]
            if maf and most > 0:
                self.values_read.append(f"{self.label('c_maf_max_diag')}, {most:.0f} mg/stroke, can be reached up to {flow * md.STROKE / most:.0f} rpm: above that the end of the "
                                        f"MAF curve, {flow:.0f} kg/h, is less load")
            if top > most:
                self.bad(f"the load axis of ip_tib__n__maf goes up to {fmt(top, 0)} mg/stroke, but above {self.label('c_maf_max_diag')}, {most:.0f}, the sensor counts "
                         f"as shorted to battery [xdf: c_maf_max_diag]. With forced induction it is set to 1389 [rr: ID12/Maximum Mass Air Threshold for MAF Error]")
            else:
                self.held.append(f"the load axis ends below the MAF fault threshold of {most:.0f} mg/stroke")

    def injectors(self, ref: Optional[Image]) -> None:
        """An injector change takes every time of injection by one factor, see references/injectors.md."""
        d = self.d
        x, v = self.axis(BASE, "x"), self.values(BASE)
        if not x or not v:
            self.lacks("injector scale", BASE, BASE + ".x")
            return
        near = [100 * v[i] / x[i % len(x)] for i in range(len(v)) if 100 <= x[i % len(x)] <= 600]
        usual = FUEL_RATE.get(self.img.family)
        rate = statistics.median(near) if near else 0.0
        here = f"{self.label(BASE)} is {rate:.2f} ms per 100 mg/stroke" + (f", x{rate / usual:.2f} of the {self.img.family} image" if usual else "")
        self.values_read.append(here)
        if ref:
            self.injectors_against(ref)
        elif not usual or not near:
            self.skipped.append(f"injector scale: no image of {self.img.family} to compare with, give --ref" if near else "injector scale: no load point from 100 to 600")
        elif not self.known(BASE) and not 0.79 < rate / usual < 1.25:       # Alpina's own file is at 0.81 with BMW's cranking table
            self.lacks("tables left behind by an injector change", *TIMES, *INJECTOR)
            left, same = ([n for n in names if self.known(n)] for names in (TIMES, INJECTOR))
            if left:
                self.bad(f"{here}. Still with the stored numbers of an unchanged file: {self.labels(left)}. These are in ms too and take the same factor with "
                         f"other injectors or fuel {SCALING}. Right only if the load scale was changed instead")
            if same:
                self.note(f"{here}; unchanged data of the injector: {self.labels(same)}. Right only if the new injectors have the same {SCALING}")
            self.skipped.append(f"small items in ms after an injector change ({', '.join(SMALL_TIMES)}), and factors or a dead time scaled by mistake: give --ref")
        else:
            self.skipped.append("injector scale: a rescale by less than about 20 %, small items in ms left behind, and factors or a dead time scaled by mistake show only with --ref")
        self.pulses(v)
        trims_of = (("Fuel Injection - Trim per Cylinder (new)", 100, " per cylinder"), ("Injector - Dead Time Offset (new)", 0, ""))
        self.lacks("trims", *(name for name, _, _ in trims_of))
        for name, neutral, what in trims_of:
            trims = self.values(name)
            if trims and any(abs(t - neutral) > 0.01 for t in trims):
                self.note(f"{name}: {', '.join(fmt(t, 2) for t in trims)} (all six images: {neutral}{what})")

    def pulses(self, base: Sequence[float]) -> None:
        """Times no injector can follow."""
        extra = self.values(VANOS_FUEL)
        if extra and len(extra) == len(base):
            gone = sum(p + q <= 0 for p, q in zip(base, extra))
            if gone:
                self.bad(f"{self.label(BASE)} + {self.label(VANOS_FUEL)} is 0 or less in {plural(gone, 'cell')} (correction {fmt(min(extra), 2)} .. {fmt(max(extra), 2)} ms): no "
                         f"fuel there with VANOS on. The stored numbers are centred on 32768, a factor belongs on the ms value")
            else:
                self.held.append("base fuel plus its VANOS correction is above 0 in every cell")
        if self.lacks("base fuel against the minimum injection time", "c_ti_min_iv"):
            return
        shortest = self.values("c_ti_min_iv")[0]
        n = sum(p < shortest for p in base)
        if n:
            text = (f"{self.label(BASE)} goes down to {fmt(min(base), 3)} ms, {self.label('c_ti_min_iv')} is {fmt(shortest, 3)} ms (both without dead time): {plural(n, 'cell')} of "
                    f"{len(base)} ask for a shorter pulse than is allowed, so the engine runs richer there than the map says [assumed: from the name]")
            (self.bad if 10 * n > len(base) else self.note)(text + ("" if 10 * n > len(base) else ". A few cells at the lowest load are usual with larger injectors"))
        else:
            self.held.append(f"shortest base time {fmt(min(base), 3)} ms is above the minimum injection time {fmt(shortest, 3)} ms")

    def pair_of(self, name: str, ref: Image) -> Optional[Tuple[List[float], List[float], float]]:
        """(old values, new values, step) of an item at the same operating points."""
        d = self.d
        old, new, item = self.values(name, ref.mem), self.values(name), self.item(name)
        if not old or not new:
            return None
        step = d.step(item) or 0.0
        if old == new or item.kind == "axis" or not moved_axes(d, item, ref.mem, self.mem):
            return old, new, step
        (xa, xb), (ya, yb) = axis_points(d, item, ref.mem, self.mem)
        if not (md.steady(xa) and md.steady(ya) and xa[0] <= xa[-1] and ya[0] <= ya[-1]):
            return old, new, step
        # the axes moved: the old table read at the new points, as far as it reaches
        both = [(md.grid(xa, ya, old, x, y), new[r * item.cols + c]) for r, y in enumerate(yb) for c, x in enumerate(xb)
                if xa[0] <= x <= xa[-1] and ya[0] <= y <= ya[-1]]
        if not both:
            return old, new, step
        return [p for p, _ in both], [q for _, q in both], max(step, 0.02 * max(abs(p) for p, _ in both))

    def injectors_against(self, ref: Image) -> None:
        d = self.d

        self.lacks("factor of the items in ms", *TIMES, *SMALL_TIMES, *INJECTOR)
        base, whole = one_ratio(*self.pair_of(BASE, ref))
        text = f"against {ref.path.name}, Fuel Injection - Base was multiplied by {base:.3f}"
        small = abs(base - 1) < 0.15            # a correction of the fuel looks the same as a slightly other injector
        have = {n: p for n in (*TIMES, *SMALL_TIMES, *LEARNED, *INJECTOR, *FACTORS) for p in (self.pair_of(n, ref),) if p}
        same = {n for n in have if self.values(n) == self.values(n, ref.mem)}

        def shown(n: str) -> str:
            ratio, whole = one_ratio(*have[n])
            return self.label(n) + (" unchanged" if n in same else f" x{ratio:.3f}" if whole and ratio > 0 else " changed, but not by one factor")

        if abs(base - 1) < 0.03:
            alone = [n for n in TIMES if n in have and one_ratio(*have[n])[1] and abs(one_ratio(*have[n])[0] - 1) > 0.15]
            if len(alone) > 1:
                self.note(f"against {ref.path.name}, multiplied by one factor while Fuel Injection - Base kept its level: {'; '.join(map(shown, alone))}")
            else:
                self.held.append(f"against {ref.path.name}, the level of Fuel Injection - Base and of the other large times is the same")
            return
        if small and not whole:
            self.values_read.append(f"against {ref.path.name}, Fuel Injection - Base changed by {100 * (base - 1):+.0f} % in the middle, not by one factor: taken as a correction of "
                                    f"the map, not as other injectors")
            return
        off = {names: [shown(n) for n in names if n in have and not follows(*have[n], base)] for names in (TIMES, SMALL_TIMES)}
        rule = f"All are times of injection and take one factor with other injectors {SCALING}. Right only if the load scale or the base map alone was meant"
        if off[TIMES]:
            (self.note if small else self.bad)(f"{text}, but not by the same factor: {'; '.join(off[TIMES] + off[SMALL_TIMES])}. {rule}")
        elif off[SMALL_TIMES]:
            self.note(f"{text}, and so were the other large times, but not these small ones: {'; '.join(off[SMALL_TIMES])}. They act on overrun exit, start angle and the change "
                      f"from start to running. {rule}")
        else:
            self.held.append(f"{text}, and so were the other {sum(n in have for n in TIMES + SMALL_TIMES)} items in ms that the definition has")
        if small:
            return
        kept = [n for n in INJECTOR if n in same]
        if kept:
            self.note(f"{text}; unchanged data of the injector: {self.labels(kept)}. Right only if the new injectors have the same {SCALING}")
        along = [n for n in INJECTOR if n in have and n not in same and follows(*have[n], base) and one_ratio(*have[n])[0] != 1]
        dead = INJECTOR[0]
        if dead in along:
            old, new, step = have[dead]
            if all(abs(q - p * base) <= 1.001 * step for p, q in zip(old, new)):
                along.remove(dead)
                self.bad(f"{text}, and so was every cell of {self.label(dead)}. The dead time is a value of the new injector over battery voltage and does not scale with its "
                         f"flow {SCALING}")
        if along:
            self.note(f"{text}, and so was {self.labels(along)}: that is data of the new injector, not a time that takes the factor")
        wrong = [n for n in FACTORS if n in have and n not in same and follows(*have[n], base)]
        if wrong:
            self.bad(f"{text}, and so were factors: {self.labels(wrong)}. They multiply the time and follow by themselves; scaled too, the enrichment is lost twice")
        if any(n in same for n in LEARNED):
            self.values_read.append(f"{' and '.join(n for n in LEARNED if n in same)} unchanged: allowed, it leaves the new dead time room")

    def limits(self) -> None:
        d, seen, good = self.d, [], True
        speeds = self.axis("ip_igab__n__maf", "y")
        for box, low, high in LIMITS:
            if (box == "") == (self.img.family == "ID12"):
                continue                # ID12 has curves for each gearbox, the other families single values
            a, b = (next((self.item(n) for n in names if self.item(n)), None) for names in (low, high))
            if not a or not b:
                self.skipped.append(f"rev limits{' ' + box if box else ''}: not in the definition or not readable: {'; '.join(n[0] for n, i in ((low, a), (high, b)) if not i)}")
                continue
            va, vb = d.values(a, self.mem), d.values(b, self.mem)
            what = f"{d.label(a)} and {d.label(b)}"
            over = [i for i in range(len(va)) if va[i] > vb[i]]
            level = [i for i in range(len(va)) if va[i] == vb[i]]
            spot = lambda i: f" at {cell_place(d, a, self.mem, i)}" if len(va) > 1 else ""
            if over:
                self.bad(f"rev limits in the wrong order: {what}: " + ", ".join(f"{va[i]:.0f} above {vb[i]:.0f} rpm{spot(i)}" for i in over)
                         + ". The first is 64 to 96 rpm below the second in all six images")
            elif level:
                self.note(f"rev limits without a distance: {what}: " + ", ".join(f"both {va[i]:.0f} rpm{spot(i)}" for i in level) + " (64 to 96 rpm in the six images)")
            good = good and not over and not level
            shown = f"{min(va):.0f}" + (f" to {max(va):.0f}" if max(va) > min(va) else "") + f" / {min(vb):.0f}" + (f" to {max(vb):.0f}" if max(vb) > min(vb) else "")
            seen.append(f"{box + ': ' if box else ''}{shown} rpm")
            if speeds and max(va) - speeds[-1] > 700:
                self.note(f"{d.label(a)} is {max(va):.0f} rpm, the last engine speed of ip_igab__n__maf {speeds[-1]:.0f}: {max(va) - speeds[-1]:.0f} rpm run on the last "
                          f"row (at most 508 in the six images) [assumed: end values are held]. Right only if that row is made for all of it")
            if not self.lacks("rev limit against the dashpot speed", "c_n_min_dhp"):
                dhp = self.values("c_n_min_dhp")[0]
                if 0 < dhp < max(va):
                    self.note(f"{d.label(a)} {max(va):.0f} rpm is above {self.label('c_n_min_dhp')} {dhp:.0f}: from there fuel cut waits for the end of the dashpot "
                              f"[xdf: c_n_min_dhp]. No image has that; raise it with the limit")
        if seen:
            self.values_read.append("rev limits, hard / immediate: " + "; ".join(seen))
            if good:
                self.held.append("the hard rev limit lies below the immediate one")
        if not self.lacks("hysteresis of the rev limit", "c_n_max_hys_max", "c_n_max_hys"):
            all_on, first = (self.values(n)[0] for n in ("c_n_max_hys_max", "c_n_max_hys"))
            if all_on < first:
                self.bad(f"{self.label('c_n_max_hys_max')} {all_on:.0f} rpm is below {self.label('c_n_max_hys')} {first:.0f} rpm: the first injectors return at the second distance below "
                         f"the limit, all are on at the first [xdf: c_n_max_hys, c_n_max_hys_max] (160 or 320 against 32 in the six images)")
            else:
                self.held.append(f"hysteresis of the rev limit: injectors return from {first:.0f} rpm below it, all on at {all_on:.0f}")

    def ignition(self) -> None:
        """The map for cars without lambda control is a copy of the base map in every image that has both."""
        d, family = self.d, self.img.family
        for one, two, equal in (("ip_igab__n__maf", "ip_igab_cat_var__n__maf", ("ID41", "ID42", "ID60")),
                                ("ip_iga_maf_n__n__maf", "ip_iga_maf_n_cat_var__n__maf", ("ID41", "ID60"))):
            if family in NO_BASE_2:
                continue                # one table for both, or none without lambda control
            if family not in equal:
                self.skipped.append(f"{one} against {two}: " + ("they differ in the image of this family" if family == "ID42" else f"no image of {family} was at hand"))
                continue
            if self.lacks("ignition without lambda control", one, two):
                continue
            a, b = self.item(one), self.item(two)
            va, vb = d.values(a, self.mem), d.values(b, self.mem)
            off = [i for i in range(a.cells) if va[i] != vb[i]] if a.shape == b.shape else []
            if off:
                i = max(off, key=lambda k: abs(va[k] - vb[k]))
                self.note(f"{self.label(one)} and {self.label(two)} differ in {len(off)} of {a.cells} cells, most at {cell_place(d, a, self.mem, i)}: {fmt(va[i], 2)} against "
                          f"{fmt(vb[i], 2)} °CRK; they are equal in the images of this family. The second is used when the DME runs without lambda control "
                          f"[wiki: Siemens MS41#Catalyst Preparation Mode]: an edit of one does not reach the other")
            elif a.shape == b.shape:
                self.held.append(f"{one} and {two} (without lambda control) are equal")
        if self.lacks("ignition with the VANOS correction", "ip_igab__n__maf", "ip_iga_ivvt__n__maf"):
            return
        x, base, more = self.axis("ip_igab__n__maf", "x"), self.values("ip_igab__n__maf"), self.values("ip_iga_ivvt__n__maf")
        if x and len(base) == len(more):
            both = [p + q for p, q in zip(base, more)]
            high = [both[i] for i in range(len(both)) if x[i % len(x)] >= 500]
            self.values_read.append(f"ignition with the VANOS correction added (ip_igab__n__maf + ip_iga_ivvt__n__maf): {fmt(min(both), 2)} .. {fmt(max(both), 2)} °CRK"
                                    + (f", from 500 mg/stroke on at most {fmt(max(high), 2)} (24.4 to 29.3 in the six images)" if high else ""))

    def gearboxes(self, ref: Image) -> None:
        """Manual and automatic cars have tables of their own: an edit of one does not reach the other."""
        d = self.d
        for names in GEARBOXES:
            two = [next((self.item(n) for n in side if self.item(n)), None) for side in names]
            if None in two:
                if self.img.family == "ID12" or names is GEARBOXES[2]:
                    self.skipped.append(f"edit of one gearbox only: not in the definition: {'; '.join(side[0] for side, i in zip(names, two) if not i)}")
                continue
            moved = [changed_cells(i, ref.mem, self.mem) for i in two]
            if bool(moved[0]) != bool(moved[1]):
                done, kept = two if moved[0] else two[::-1]
                self.note(f"against {ref.path.name}, {d.label(done)} changed, {d.label(kept)} did not: right only if the file is for that gearbox alone")
            elif moved[0]:
                self.held.append(f"{d.label(two[0])} and {d.label(two[1])} were both edited")
        for name in ("c_n_max", *LIMITS[1][1], *LIMITS[2][1]):
            old, new, item = self.values(name, ref.mem), self.values(name), self.item(name)
            if not old or not new or max(new) <= max(old):
                continue
            left = [i for i in range(len(new)) if new[i] == old[i] and new[i] < max(new)]
            if left:
                self.note(f"against {ref.path.name}, {d.label(item)} was raised but not at " + ", ".join(f"{cell_place(d, item, self.mem, i)}: {new[i]:.0f} rpm" for i in left)
                          + ": the engine still stops there")
            fault = self.values("c_n_max_vs_diag")
            if fault and fault == self.values("c_n_max_vs_diag", ref.mem) and fault[0] < max(new):
                self.note(f"against {ref.path.name}, {d.label(item)} was raised to {max(new):.0f} rpm, {self.label('c_n_max_vs_diag')} is still {fault[0]:.0f}: it takes over with a "
                          f"fault of the speed signal")

    def against(self, ref: Image) -> None:
        """Axes that moved against another read of the same calibration while their table kept its numbers."""
        d, old = self.d, ref.mem
        moved, fuel = 0, self.pair_of(BASE, ref) or ((0.0,), (1.0,), 0.0)
        in_ms = [self.item(n) for n in MS_AXES]
        for source in d.axes:
            if not changed_cells(source, old, self.mem):
                continue
            moved += 1
            left, refitted, same, held = [], [], [], []
            points, count = d.values(source, self.mem), len(changed_cells(source, old, self.mem))
            for u in d.axis_users(source):
                state, at = ("", []) if u.fault else refit(d, u, source, old, self.mem)
                self.judged.add(u.spot)
                if state == HELD:
                    held.append(f"{d.label(u)}, {at_old_points(d, u, old, self.mem)}")
                elif state == KEPT:
                    where = "" if len(at) == count else f" at {', '.join(fmt(points[p], d.decimals(source)) for p in at)} {source.unit()}".rstrip()
                    left.append(f"{d.label(u)}{where}, {at_old_points(d, u, old, self.mem)}")
                elif state:
                    (same if state == STILL else refitted).append(d.label(u))
            if held:
                self.note(f"the end of axis {source.name} was moved out against {ref.path.name}, and these tables hold their old last cells at the new point: "
                          f"{some(held, 6, '; ')}. Right only if that change up to the old end was meant")
            if same and not left and not refitted and not held:
                self.note(f"axis {source.name} moved against {ref.path.name}, the cells kept: {some(same, 6)}, {SAME}. What changes lies between the points: a table of "
                          f"switches or steps changes over at another place. Right only if that was meant")
                continue
            if not left and held:
                continue
            if not left:
                self.held.append(f"axis {source.name} moved, and the cells of its tables with it" if refitted else f"axis {source.name} moved; none of its tables varies along it")
                continue
            ratio, whole = one_ratio(d.values(source, old), d.values(source, self.mem), d.step(source)) if d.proportional(source) else (1.0, False)
            told = some(left, 6, "; ")
            if whole and ratio != 1 and source in in_ms and follows(*fuel, ratio):
                self.held.append(f"axis {source.name} took the factor of the base fuel, x{ratio:.3f}")
            elif refitted:
                self.bad(f"axis {source.name} moved against {ref.path.name} and is shared. {plural(len(refitted), 'table')} got new cells for the new points, but these kept "
                         f"old cells, which now apply at other points: {told}")
            elif whole and abs(ratio - 1) > 0.002:      # x1: most points stayed and a few moved
                self.note(f"axis {source.name}: all points x{ratio:.4g} against {ref.path.name}, the cells kept: {told}. One factor is how an axis is re-scaled on "
                          f"purpose. Check that it was meant for every table listed")
            else:
                self.bad(f"axis {source.name} moved against {ref.path.name}, but these tables kept their cells: {told}. Right where the axis was meant to stretch "
                         f"them, wrong for the tables that only share it")
        if not moved:
            self.held.append(f"no axis differs from {ref.path.name}")

    def knock_axis(self, ref: Image) -> None:
        """Stock ends the knock tables below the base maps (501 or 550 against 700), so only a moved base axis tells."""
        if self.lacks("end of the knock load axis", BASE + ".x", KNOCK_LOAD):
            return
        (base, base_now), (knock, knock_now) = ([(self.values(n, mem) or [0.0])[-1] for mem in (ref.mem, self.mem)] for n in (BASE + ".x", KNOCK_LOAD))
        if base_now > 1.03 * base and knock_now <= 1.03 * knock:
            self.note(f"against {ref.path.name}, the load axis of the fuel and ignition maps was extended from {base:.0f} to {base_now:.0f} mg/stroke, the load axis of the "
                      f"knock tables, {self.label(KNOCK_LOAD)}, was not: {knock:.0f} before, {knock_now:.0f} now. Above it the knock windows and thresholds have no points of their own")

    def rest(self, ref: Image) -> None:
        """Changed items no rule has looked at. Items on the same bytes count once."""
        d, seen, groups = self.d, [], {}
        for i in d.items + d.axes:
            if not i.problem and i.in_cal and i.kind != "axis" and changed_cells(i, ref.mem, self.mem) and i.spot not in self.judged:
                if not any(o.address < i.end and i.address < o.end for o in seen):
                    seen.append(i)
                    groups.setdefault(i.category or "(no category)", []).append(d.label(i))
        if not seen:
            self.held.append(f"every item that differs from {ref.path.name} is covered by a rule")
            return
        names = ("; ".join(n for g in groups.values() for n in g) if len(seen) <= 12 else
                 ", ".join(f"{g} {len(n)}" for g, n in sorted(groups.items(), key=lambda t: -len(t[1]))))
        self.skipped.append(f"{plural(len(seen), 'changed item')} against {ref.path.name} that no rule covers: {names}. Read them with diff")

    def run(self, with_sums: bool, ref: Optional[Image] = None) -> None:
        self.ids()
        if with_sums:
            self.sums()
        else:
            self.skipped.append("checksums (--no-checksums)")
        for rule in (self.chain, self.tables, self.flat, self.curves, self.maf, self.load, self.blocks, lambda: self.injectors(ref), self.limits, self.ignition):
            rule()
        if ref:
            self.gearboxes(ref)
            self.against(ref)
            self.knock_axis(ref)
            self.rest(ref)
        else:
            self.skipped.append("axes that moved while their table did not, and edits of one gearbox only: give an earlier read of this car as --ref")


def refit(d: Defs, item: Item, source: Item, a: bytes, b: bytes) -> Tuple[str, List[int]]:
    """What the cells of a table did when an axis moved: KEPT with the points that hold the old cells, NEW when they
    follow, STILL when the kept cells still read the same, HELD when they are right at the new points
    but the old end cells now stand further out, '' when nothing can be told."""
    key = next(k for k, _, _ in item.dims() if d.axis_source(item, k) is source)
    va, vb = d.values(item, a), d.values(item, b)
    moved = changed_cells(source, a, b)
    (xa, xb), (ya, yb) = axis_points(d, item, a, b)
    if None in va + vb or not md.steady(xa) or not md.steady(ya) or xa[0] > xa[-1] or ya[0] > ya[-1]:
        return (KEPT, moved) if va == vb and moved_axes(d, item, a, b) else ("", [])
    step, load = d.step(item) or 0.0, item is d.only(BASE)
    level = fuel_factor(d, a, b) if load else 1.0
    stale, still = [], True
    for p in moved:
        line = [r * item.cols + p for r in range(item.rows)] if key == "x" else [p * item.cols + c for c in range(item.cols)]
        still = still and all(va[i] == vb[i] for i in line)
        want = [md.grid(xa, ya, va, xb[i % item.cols], yb[i // item.cols]) for i in line]
        if load and key == "x" and xb[p] > 1.03 * xa[-1]:   # beyond the old map more air needs more fuel
            got = statistics.median(vb[i] / (w * level) for i, w in zip(line, want) if w > 0) if any(w > 0 for w in want) else 1.0
            if got < 1 + 0.5 * (xb[p] / xa[-1] - 1) or all(va[i] == vb[i] for i in line):
                stale.append(p)
            continue
        due = [i for i, w in zip(line, want) if abs(w - va[i]) > step]
        if due and 2 * sum(va[i] == vb[i] for i in due) > len(due):
            stale.append(p)
    if not stale and still:
        return STILL if at_old_points(d, item, a, b) == SAME else HELD, []
    return (KEPT, moved if still else stale) if stale else (NEW, [])


def fuel_factor(d: Defs, a: bytes, b: bytes) -> float:
    """Middle ratio of the base fuel per load between two files."""
    item = d.only(BASE)
    rates = []
    for mem in (a, b):
        x, v = d.axis(item, "x", mem), d.values(item, mem)
        rates.append(statistics.median(q / x.values[i % item.cols] for i, q in enumerate(v) if 100 <= x.values[i % item.cols] <= 600 or item.cols < 3))
    return rates[1] / rates[0] if rates[0] else 1.0


def cmd_check(args) -> int:
    img = open_bin(args.bin)
    d = pair(img, args.definition)
    ref = open_bin(args.ref) if args.ref else None
    if ref and ref.text[:4] != img.text[:4]:
        die(f"--ref {ref.path} is {ref.text}, {img.path} is {img.text}: another family has its items at other addresses")
    c = Checker(img, d)
    c.run(not args.no_checksums, ref)
    bad = sum(level != "note" for level, _ in c.findings)
    print(f"{img.path}: {title_of(img)}: {plural(bad, 'contradiction')}, {plural(len(c.findings) - bad, 'note')}")
    for level, text in sorted(c.findings, key=lambda f: f[0] == "note"):
        print(f"{level}: {text}")
    for text in c.held:
        print(f"holds: {text}")
    for text in c.values_read:
        print(f"read, not judged: {text}")
    for text in c.skipped:
        print(f"not checked: {text}")
    print(f"The definition has {d.count} items. 'The six images' are {IMAGES}: one or two per family.")
    print("This compares values inside the file. It does not judge the tune.")
    return 1 if bad else 0


# --------------------------------------------------------------------------- apply


@dataclass
class Edit:
    item: Item
    index: int
    how: str                        # value, raw, scale or bit
    value: float
    reason: str
    bit: int = 0
    raw: int = 0                    # the stored integer, set by write_values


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
    return one_line(spec.get("title", ""), f"{path}: title"), changes


def one_line(text, where: str) -> str:
    """Free text of a changes file, safe to print."""
    if not isinstance(text, str):
        die(f"{where} must be text")
    return "".join(c if c.isprintable() else " " for c in text)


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
    ids = guarded(img) + d.links
    edits: List[Edit] = []
    for n, ch in enumerate(changes, 1):
        where = f"change {n}"
        if not isinstance(ch, dict) or not isinstance(ch.get("name"), str) or not ch["name"].strip():
            die(f"{where}: needs a \"name\"")
        where = f"{where} ({ch['name']})"
        extra = set(ch) - {"name", "cells", "bit", "reason", *WAYS}
        if extra:
            die(f"{where}: unknown keys {', '.join(sorted(map(repr, extra)))}")
        reason = one_line(ch.get("reason", ""), f"{where}: reason")
        hits = d.find(ch["name"])
        if not hits:
            die(f"change {n}: {d.unknown(ch['name'])}")
        if d.ambiguous(hits):
            die(f"{where}: {d.ambiguous(hits)}")
        item = hits[0]
        if item.problem or item.fault:
            die(f"{where}: {item.problem or item.fault}")
        if touches(item, ids):
            die(f"{where}: holds the {touches(item, ids)}; not taken from a changes file")
        if not item.in_cal:
            die(f"{where}: lies in the program part, which is not changed here")
        given = [k for k in (*WAYS, "cells") if k in ch]
        if "bit" in ch:
            if item.cells != 1 or item.size != 1 or given != ["value"] or isinstance(ch["bit"], bool) or ch["bit"] not in range(8) or ch["value"] not in (0, 1):
                die(f"{where}: \"bit\" (0 to 7) goes with a \"value\" of 0 or 1 and an item of one byte")
            edits.append(Edit(item, 0, "bit", int(ch["value"]), reason, int(ch["bit"])))
            continue
        every = ch.get("cells") == "all" and len(given) == 2     # "cells": "all" beside one of value, raw, scale
        if every:
            given.remove("cells")
        if len(given) != 1:
            die(f"{where}: give one of \"value\", \"raw\", \"scale\" or \"cells\"; only \"cells\": \"all\" goes with one of the others")
        if given[0] != "cells":
            how = given[0]
            if item.cells != 1 and how != "scale" and not every:
                die(f"{where}: a {item.shape} table; add \"cells\": \"all\" to give every cell this {how}, or list the \"cells\"")
            v = amount(how, ch[how], where)
            edits.extend(Edit(item, i, how, v, reason) for i in range(item.cells))
            continue
        cells = ch["cells"]
        if not isinstance(cells, list) or not cells:
            die(f"{where}: cells must be a list of {{\"row\", \"col\", \"value\"}}, or \"all\" beside a \"value\"")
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
            edits.append(Edit(item, row * item.cols + col, how, amount(how, c[how], f"{where} r{row} c{col}"), reason))
    return edits


def exists(path: Path) -> FileExistsError:
    return FileExistsError(errno.EEXIST, "exists", str(path))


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
            raise exists(out) from None
        except OSError:                     # a file system without hard links
            if os.path.lexists(out):
                raise exists(out) from None
            os.rename(part, out)
    except FileExistsError:
        raise
    except OSError as e:
        die(f"{out}: not written ({e.strerror or e})")
    finally:
        if os.path.lexists(part):
            os.unlink(part)


def stored_for(d: Defs, e: Edit, old: int, spot: str) -> int:
    """The integer to store. A ratio works on the stored number, or on the value when that has an offset."""
    item, (lo, hi) = e.item, e.item.raw_range()
    if e.how == "bit":
        return old | 1 << e.bit if e.value else old & ~(1 << e.bit)
    if e.how == "raw":
        raw = int(e.value)
    elif e.how == "scale" and d.proportional(item):
        raw = math.floor(min(old * e.value, 1e9) + 0.5)
    else:
        if e.how == "scale" and item.unit().lower() in ("°c", "degc", "(°c)"):
            die(f"{spot}: a ratio of a temperature in °C means nothing; give a value")
        try:
            return d.encode(item, e.value if e.how == "value" else d.physical(item, old) * e.value)
        except (md.ToolError, md.EquationError) as error:
            die(f"{spot}: {error}")
    if not lo <= raw <= hi:
        most = f"; raw {old} now: at most x {hi / old:.5g}" if e.how == "scale" and old > 0 else ""
        die(f"{spot}: raw {raw} does not fit, the bytes hold {lo} .. {hi}{most}")
    return raw


def write_values(d: Defs, img: Image, edits: Sequence[Edit]) -> bytearray:
    """The new memory; sets the raw value of each edit."""
    mem = bytearray(img.mem)
    taken: Dict[int, Tuple[str, int]] = {}      # byte -> (who wrote it, bits)
    for e in edits:
        item, at = e.item, e.item.address + e.index * e.item.size
        spot = item.name if item.cells == 1 else f"{item.name} r{e.index // item.cols} c{e.index % item.cols}"
        e.raw = stored_for(d, e, item.read(mem if e.how == "bit" else img.mem, at), spot)
        bits = 1 << e.bit if e.how == "bit" else -1
        for k in range(at, at + item.size):
            who, used = taken.get(k, ("", 0))
            if used & bits:
                die(f"{spot}: these bytes are already set by {who} in this changes file")
            taken[k] = (spot, used | bits)
        mem[at:at + item.size] = item.pack(e.raw)
    return mem


SHOWN_EDITS = 16                    # cells listed per item: "scale" may change a whole map


def overlap_lines(d: Defs, item: Item, old: bytes, new: bytes, edited: Set[int]) -> List[str]:
    """What the edit did to other items on the same bytes."""
    out = []
    for u in d.overlaps(item):
        changed = changed_cells(u, old, new)
        if id(u) in edited or not changed:
            continue
        i = changed[0]
        text = (f"{d.label(u)}, " + ("" if u.cells == 1 else f"{cell_place(d, u, new, i)}: ")
                + (f"{value_text(d, u, old)} -> {value_text(d, u, new)}" if u.cells == 1 else
                   f"{fmt(d.values(u, old)[i], d.decimals(u))} -> {fmt(d.values(u, new)[i], d.decimals(u))} {u.unit()}".rstrip())
                + (f" and {len(changed) - 1} more cells" if len(changed) > 1 else ""))
        out.append(f"  another view of the same bytes: {text}" if (u.address, u.end) == (item.address, item.end)
                   else f"  WARNING: this also changed {text}: the definition puts both items on the same bytes")
    return out


def apply_report(d: Defs, img: Image, edits: Sequence[Edit], new: bytes) -> List[str]:
    out: List[str] = []
    order: List[Item] = list(dict.fromkeys(e.item for e in edits))
    edited = {id(i) for i in order}
    for item in order:
        mine = [e for e in edits if e.item is item]
        old, now, old_raw = d.values(item, img.mem), d.values(item, new), d.raws(item, img.mem)
        dec = d.decimals(item)
        out.append(f"{named(d, item)}{f' [{item.unit()}]' if item.unit() else ''}  {item.category}")
        out.extend(f"  reason: {reason}" for reason in dict.fromkeys(e.reason for e in mine if e.reason))
        for e in mine[:SHOWN_EDITS]:
            if e.how == "bit":
                text = dict(item.bits).get(e.bit, "")
                out.append(f"  bit {e.bit}: {old_raw[0] >> e.bit & 1} -> {int(e.value)}{f'  {text}' if text else ''} (byte 0x{old_raw[0]:02X} -> 0x{d.raws(item, new)[0]:02X})")
                continue
            spot = "" if item.cells == 1 else f"{cell_place(d, item, new, e.index)}: "
            asked, rounding = {"value": f"{e.value:.10g}", "raw": f"raw {e.value}", "scale": f"x {e.value:.10g}"}[e.how], ""
            if e.how == "value" and now[e.index] is not None:
                off = now[e.index] - e.value
                if abs(off) > max(1e-6 * abs(e.value), 1e-3 * (d.step(item, e.raw) or 0.0)):
                    rounding = f", rounded by {off:+.4g}"
            elif e.how == "scale" and old[e.index]:
                rounding = f", ratio {now[e.index] / old[e.index]:.5g}"
            out.append(f"  {spot}old {fmt(old[e.index], dec)}, requested {asked}, stored {fmt(now[e.index], dec)} (raw {old_raw[e.index]} -> {e.raw}{rounding})"
                       + ("  no change" if e.raw == old_raw[e.index] else ""))
        if len(mine) > SHOWN_EDITS:
            out.append(f"  ... {len(mine) - SHOWN_EDITS} more cells of this item")
        out.extend(f"  note: {n}" for n in notes_of(item))
        if item.states and not item.state(new):
            out.append("  WARNING: no position of this switch in the definition has this value; it lists " + ", ".join(repr(text) for text, _ in item.states))
        users = d.axis_users(item)
        if users:
            out.append(f"  AXIS of {plural(len(users), 'table')}: their cells keep their values and now apply to the new points:")
            out.extend(wrapped([d.label(u) + (" (also changed here)" if id(u) in edited else "") for u in users]))
            if not md.steady(d.raws(item, new)):
                out.append("  WARNING: the axis no longer runs in one direction; set all its points in one changes file")
        out.extend(overlap_lines(d, item, img.mem, new, edited))
    return out


def cmd_apply(args) -> int:
    img = open_bin(args.bin)
    if img.mixed:
        die(f"{img.path}: the program is {img.program}, the calibration {img.text}: two families; nothing was written")
    out = Path(args.output)
    if out.suffix.lower() not in (".bin", ".mem"):
        die(f"{out}: output must end in .bin or .mem")
    if os.path.lexists(out):
        raise exists(out)
    if args.cal_only and not img.full:
        die(f"{img.path}: a partial file already; --cal-only cuts the calibration out of a 256 KB file")
    if args.order and (args.cal_only or not img.full):
        die("--order goes with a 256 KB file that is written whole; a partial has one order only")
    kind = {"file": md.FILE_ORDER, "cpu": md.CPU_ORDER}.get(args.order, img.kind)
    title, changes = read_changes(args.changes)
    if changes and not args.definition:
        die("--def is needed to change items; only an empty list of changes works without it")
    d = pair(img, args.definition, strict=True) if args.definition else None
    edits = plan(d, img, changes) if d else []
    mem = write_values(d, img, edits) if d else bytearray(img.mem)
    report = apply_report(d, img, edits, bytes(mem)) if d else []
    moved = sum(e.raw != e.item.read(img.mem, e.item.address + e.index * e.item.size) for e in edits)
    before = md.checksums(img)
    sums = md.fix_checksums(mem, img, program=not edits)
    if not edits and mem == img.mem and not args.cal_only and kind == img.kind:
        for c, _, why in sums:
            if why:
                print(f"{c.name}: not corrected: {why}", file=sys.stderr)
        die("no changes and no checksum to correct: nothing was written")
    kind = md.OFFSETS if args.cal_only else kind
    data = replace(img, kind=kind).to_file(mem)
    written = md.image_from_bytes(data, out)        # read back as what it will be, in its own order
    if (written.kind, md.checksums(written)) != (kind, [c for c in md.checksums(img, bytes(mem)) if written.full or c.area == "calibration"]):
        raise AssertionError("the new file does not read back as its kind with the same checksums")
    write_new(out, data)
    print(f"wrote {out}" + (f": {title}" if title else ""))
    print(f"from {img.path}: {title_of(img)}" + (f", with {d.path.name}" if d else ""))
    print(f"a 24 KB partial: the calibration of the result" if args.cal_only else
          f"same kind of file as the input: {kind}" if kind == img.kind else f"order changed: a {img.kind} became a {kind}; addresses below are those of the input")
    used = behind(img) if args.cal_only else []
    if used:
        print(f"copied along: {len(used)} unknown bytes behind the last calibration segment, first {place(img, used[0])}; no checksum covers them")
    print("no item changed, checksums only" if not edits else f"{plural(len(edits), 'value')} requested, {moved} changed"
          + ("" if moved == len(edits) else f"; {len(edits) - moved} already stored that way"))
    print("\n".join(report + ["checksums:"]))
    if any(not c.ok for c in before):
        print("  WARNING: the input had wrong checksums. An edited file that no tool has corrected yet and a damaged read look the same. Before "
              "flashing: read the ECU a second time and compare (diff), or diff the input against the file it was edited from")
    code = 0
    kept = 0
    for was, (c, value, why) in zip(before, sums):
        if args.cal_only and c.area != "calibration":
            continue
        if value is None:
            code = 1 if not c.ok else code
            print(f"  {c.name} at {place(img, c.at)}: " + (f"WRONG, NOT corrected: {why}" if not c.ok else "still correct"))
        elif not was.ok:
            print(f"  {c.name} at {place(img, c.at)}: was wrong in the input (0x{was.stored:04X}), corrected to 0x{value:04X}")
        elif value != was.stored:
            print(f"  {c.name} at {place(img, c.at)}: 0x{was.stored:04X} -> 0x{value:04X}")
        else:
            kept += 1
    last = [c for c in before if c.area == "calibration"][-1:]
    if last and not last[0].ok and md.chain_fault(img) is None:
        print(f"  not provable: whether {last[0].name} ends at the right place. No known image of {img.community or img.text} shows its segments; a damaged segment start "
              f"looks the same. Compare with an earlier read")
    print(f"  {kept} sums still correct" if kept else "  no other sums")
    for line in switch_lines(img):
        print(f"  {line}")
    if img.full and not args.cal_only and mem[:CAL] == img.mem[:CAL] and mem[md.CAL_END:] == img.mem[md.CAL_END:]:
        print("boot and program part unchanged")
    if code:
        print("The new file has a checksum that could not be corrected (exit code 1)")
    return code


# --------------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    summary, rest = __doc__.split("\n\n", 1)
    ap = argparse.ArgumentParser(prog="ms41_bin.py", description=summary, epilog=rest, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def command(name: str, func: Callable, text: str, epilog: str, one_def: bool = True, aliases: Sequence[str] = ()) -> argparse.ArgumentParser:
        s = sub.add_parser(name, help=text, description=text, epilog=epilog, formatter_class=raw, aliases=list(aliases))
        s.set_defaults(func=func)
        if one_def:
            s.add_argument("--def", "--xdf", dest="definition", required=True, metavar="D",
                           help="TunerPro XDF or RomRaider XML that holds the family of BIN")
        return s

    name_help = "title, Siemens name, name@0xOFFSET, TABLE.x or quoted glob"
    s = command("info", cmd_info, "kind of file, family, fitting definition, checksums", "example: ms41_bin.py info car.bin --def MS41.xml", False)
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--def", "--xdf", dest="definition", action="append", metavar="D", help="test whether it fits (repeatable)")
    s = command("show", cmd_show, "items with axes, units and values",
                "examples:\n  ms41_bin.py show car.bin --def D ip_tib__n__maf 'Engine Speed Limiter*'\n"
                "r0 c0 are the row and column numbers a changes file uses.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("names", nargs="+", metavar="NAME", help=name_help)
    s.add_argument("--limit", type=int, default=20, help="most items a glob prints (default 20); items asked for by name are always printed")
    s.add_argument("--raw", action="store_true", help="stored integers instead of physical values")
    s.add_argument("--json", action="store_true", help="physical and stored values as JSON")
    s = command("explain", cmd_explain, "one item: scale, range, address, axes, who shares them",
                "example: ms41_bin.py explain --def D --bin car.bin ip_igab__n__maf\n--bin checks the entry on the bytes and adds the values.")
    s.add_argument("names", nargs="+", metavar="NAME", help=name_help)
    s.add_argument("--bin", metavar="BIN", help="also show the values of this file")
    s.add_argument("--family", default="", metavar="F", help="family in a RomRaider file when no BIN is given with --bin, e.g. ID12")
    s.add_argument("--limit", type=int, default=10, help="most items to print (default 10)")
    s = command("list", cmd_list, "items by words in name, description and category",
                "example: ms41_bin.py list --def D --family ID60 speed limiter\nEvery word must occur; hits in the name come first.", aliases=("search",))
    s.add_argument("words", nargs="*", metavar="WORD")
    s.add_argument("--family", default="", metavar="F", help="family in a RomRaider file, e.g. ID12")
    s.add_argument("--limit", type=int, default=40, help="most items to print (default 40)")
    s = command("diff", cmd_diff, "what changed between two files",
                "examples:\n  ms41_bin.py diff stock.bin tuned.bin --def D\n  ms41_bin.py diff id60.bin id12.bin --def D --only 'ip_ig*'\n"
                "Same family: every changed item by category, tables whose axis moved while their cells did not, then changed bytes\n"
                "no item covers. A full file, a memory read and a partial can be compared with each other.\n"
                "Two families: items matched by name and compared in physical units. An XDF and a RomRaider file are matched by\n"
                "Siemens name, which RomRaider titles have for the main items only.")
    s.add_argument("a", metavar="A")
    s.add_argument("b", metavar="B")
    s.add_argument("--def-b", "--xdf-b", dest="def_b", metavar="E", help="definition of B when that of A does not hold its family")
    s.add_argument("--only", action="append", default=[], metavar="GLOB", help="compare only these names (repeatable)")
    s.add_argument("--cells", type=int, default=6, help="changed cells listed per table (default 6)")
    s.add_argument("--places", type=int, default=20, help="byte ranges listed per area (default 20)")
    s.add_argument("--missing", action="store_true", help="two families: list the names only one definition has")
    s = command("check", cmd_check, "contradictions inside a file, with evidence",
                "example: ms41_bin.py check car.bin --def D --ref first_read.bin\n"
                "Rules: program and calibration of one family, checksums, table pointers and axes, wiped or flat tables, sensor curves,\n"
                "MAF curve, load axis against 1389 mg/stroke and the MAF fault threshold, items in ms after an injector change, minimum\n"
                "injection time, rev limits, ignition map without lambda control. 'holds:' lines say what was checked and is right,\n"
                "'read, not judged:' gives values, 'not checked:' names each rule that could not run and why.\n"
                "--ref adds: the factor of each item in ms, edits of one gearbox only, axes that moved while their table did not, and the\n"
                "changed items that no rule covers.\n"
                "Exit 1 when a contradiction is found.")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("--ref", metavar="R", help="an earlier read of the same family, any kind of file")
    s.add_argument("--no-checksums", action="store_true", help="leave the checksum rule out")
    s = command("apply", cmd_apply, "write a NEW file from a JSON list of changes, with right checksums",
                "example: ms41_bin.py apply car.bin changes.json --def D -o car_002.bin\n"
                "The changes format is in ms41_bin.py --help. The input is never modified and OUT must not exist.\n"
                "Repair wrong checksums only: a file with {\"changes\": []}; --def is not needed for that.\n"
                "Cut the calibration (24 KB) out of a 256 KB file: --cal-only; {\"changes\": []} cuts without an edit.\n"
                "Turn a memory read (.mem) into a file for a flash programmer: --order file; the way back: --order cpu.", False)
    s.add_argument("--def", "--xdf", dest="definition", metavar="D", help="TunerPro XDF or RomRaider XML that holds the family of BIN")
    s.add_argument("bin", metavar="BIN")
    s.add_argument("changes", metavar="CHANGES")
    s.add_argument("--cal-only", action="store_true", help="BIN is a 256 KB file: write only its calibration, as a partial of 24,576 bytes. Not for a partial: "
                                                              "apply writes that as a partial anyway")
    s.add_argument("--order", choices=("file", "cpu"), help="BIN is a 256 KB file: write it in the order of a flash programmer (file) or of a memory read (cpu)")
    s.add_argument("-o", "--output", required=True, metavar="OUT", help="new .bin or .mem file; must not exist")
    return ap


def silence() -> None:
    """Sends what is left in the buffer nowhere: Python writes it once more at exit."""
    try:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except (OSError, ValueError):
        pass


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
        silence()
        return 0
    except KeyboardInterrupt:
        return 130
    except OSError as e:
        silence()
        print(f"error: {f'{e.filename}: ' if e.filename else ''}{e.strerror or e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - last resort: one line, not a traceback
        print(f"internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
