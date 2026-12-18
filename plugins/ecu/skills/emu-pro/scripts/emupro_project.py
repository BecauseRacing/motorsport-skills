#!/usr/bin/env python3
"""Read, explain, compare, check and edit EMU PRO projects offline.

Subcommands
  info    FILE                    versions, variant (PRO-8/PRO-16), definition file used, engine
                                  basics, enabled functions and selected modes, user elements
  show    FILE PATTERN...         settings and tables in displayed units with option texts;
                                  tables as grids with their axes
  explain PATTERN... [--project FILE | --version V]
                                  definition and built-in help of a setting: name, unit, scaling,
                                  limits, default, every option of a drop-down with its help text
  diff    A B [--only PATTERN]    changed settings and table cells, in displayed units
  check   FILE                    contradictions with the definition (limits, options, hardware
                                  variant), table shape, pins used twice, firing order, cylinders
                                  without an output; exit 1 when an error is found
  origin  FILE                    the shipped base map project with the most equal values
  pins    FILE [--all]            which function uses which input and output
  apply   FILE CHANGES -o OUT     write a NEW project from a JSON changes file, print the diff

FILE is a .emupro (zip with one XML member, project.emupro), a .emupropart, a plain XML project,
or a .emupro-basemap; add #TEXT to pick one project inside a base map that holds several
("Camaro Gen6 LT1 LT4 - v1.3.emupro-basemap#LT4"). With --client, a FILE that is not an existing
path is looked up among the shipped base maps (Resources/Content/BASE_MAPS) by file name, name
without suffix or a part of the name only one base map has: "BMW S54B32 - v1.0.emupro-basemap",
"S54B32", "Camaro#LT4". When nothing or several match, the base map names are printed.

PATTERN is an id path (fuel/lambdaTarget/base), a glob on id or display path
('*lambdaTarget*', 'Ignition / Angle / *'), or a substring of either. Array elements are
written path[n] with n counted from 1 (fuel/rail1/injOutputs[3]).
User elements (u-prefixed in the XML: CAN receive and transmit frames, keyboards, logic, timers,
tables) are stored under custom/. show takes 'user/*' for all of them, or user/REST for the user
elements matching custom/REST ('user/canbusReceiveFrames[1]/*'). emupro_can.py project prints the
CAN frames as frames, with the path of each receive channel.

--client DIR is the EMU PRO client folder (the one holding Xml/PRO), or set EMUPRO_CLIENT.
Without it the scripts show raw values and ids only and say what they could not look up.
The definition file is picked from the project's version attribute: "0.216" uses
Xml/PRO/Project/project0_216.xml, "0.261.5" uses project0_261_05.xml; when that file is
missing the nearest older one is used and a note says so.

How a project stores data (base maps of client 261.5; see emupro_defs.py):
  * Values are raw integers: displayed = raw * multiplier / divider (+ offset) from the
    definition. min/max/default in the definition are raw as well.
  * A drop-down holds the option number; the option texts are in <paramlist> of the
    definition, named by the variable's type attribute.
  * Tables: <x>, <y>, <z> axes hold raw values of the axis channel (scaled by that channel's
    divider), <v> the cells with X running fastest. show prints rows in FILE order: r0 is the
    first Y value, which is the lowest when the axis rises. How the client orders rows on
    screen is not documented in the files used here.
  * Pins: a setting whose drop-down list is a resource list (resourceType input/output in the
    definition) holds the resource number; the list gives its name ("Injector 3", "Analog 5").
  * u-prefixed elements are user elements (CAN frames, logic, timers, tables).
  * Injector presets are stored as <encrypted data>; their values cannot be read.

Changes file (apply):
  {"title": "...", "changes": [
     {"path": "engine/displacement", "value": 2998, "reason": "..."},
     {"path": "fuel/rail1/type", "value": "Port"},                    # option text, id or number
     {"path": "engine/firingOrder", "value": ["Cylinder 1", "Cylinder 5", ...]},
     {"path": "engine/firingOrder[2]", "value": "Cylinder 5"},
     {"path": "fuel/lambdaTarget/base", "cells": [{"row": 0, "col": 3, "z": 0, "value": 0.95}]},
     {"path": "ignition/angle/base", "table": [[...], ...]},          # rows x cols (FILE order)
     {"path": "engine/rpmLimiter/targetBase", "axis": {"x": [70, 71, 104, 105]}}]}
  User CAN receive channel fields, addressed by the channel path emupro_can.py project prints:
     {"path": "custom/canbusReceiveFrames[1]/subFrames[1]/channels[2]/startBit", "value": 16},
     .../bitCount (1-32, stored as bitCountMinus1), .../byteOrder ("big" or "little", stored as
     isLittleEndian 0/1), .../factor and .../offset (numbers, stored as text), .../isSigned (0/1),
     and the other fields of struct eCanbusReceiveChannel by id (bitCountMinus1, isLittleEndian,
     format, isFloat, holdPrevious, isCustom, defaultValue, timeoutValue), checked against the
     min/max of that struct (--ignore-limits skips it) and the range of the field's type
     (defaultValue and timeoutValue: s32). Whether defaultValue and timeoutValue are stored raw
     (before factor and offset) or scaled is not documented; they are written as given. A field
     the channel does not store is refused. Names, units and adding or removing frames or
     channels: edit in the client.
  Values are displayed values (units as show prints them). "name" may replace "path" when it
  matches one display path exactly. Values are checked against min/max and the option list
  of the definition (--ignore-limits skips min/max). Table sizes cannot change. Settings
  inside an encrypted block cannot change. The input is never modified; OUT must not exist.
  A .emupro OUT is a zip with the member project.emupro, deflated, as the client writes it;
  with no changes the output equals the input byte for byte (timestamp kept). A .emupropart
  or .xml OUT is the plain project XML; other suffixes are refused. Whether the client checks
  anything else in a project it opens is not documented.

Exit codes: 0 ok, 1 check found error-severity findings or explain matched nothing, 2 bad input,
3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import fnmatch
import io
import json
import math
import re
import struct
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before emupro_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_defs as ed  # noqa: E402

SEVERITY = {"error": 0, "warn": 1, "info": 2}
OUTPUT_KINDS = {".emupro": "zip", ".emupropart": "xml", ".xml": "xml"}
KNOWN_SUFFIXES = (".emupro", ".emupropart", ".emupro-basemap", ".xml")
STRING_TYPES = ("channel", "name", "unitx", "password", "float") + tuple(f"string{n}" for n in (10, 16, 32, 64))
ENGINE_FACTS = (
    "engine/type", "engine/displacement", "engine/cylindersCount", "engine/firingOrder", "engine/tdcSpacing",
    "engine/efficiencyLoadType", "engine/ignitionLoadType", "trigger/primary/pattern",
    "trigger/primary/nominalTeethCount", "trigger/secondary/pattern", "ignition/coils/type",
    "ignition/coils/controlMethod", "fuel/railsCount", "fuel/rail1/type", "fuel/rail1/fuelType",
    "fuel/rail1/injSetup/refFlow", "fuel/rail1/injSetup/refPressure", "engine/rpmLimiter/targetBase",
    "engine/rpmLimiter/hardFuelCutTarget")


ToolError = ed.ToolError
die = ed.die


def cite(kind: str, where: str) -> str:
    """A source marker built at run time (kept apart so the citation checker does not read it as one)."""
    return f"[{kind}: {where}]"


# --------------------------------------------------------------------------- context


class Ctx:
    """A project and, when a client folder is given, its definitions."""

    def __init__(self, file_arg: str, client: Optional[Path]):
        try:
            self.project = ed.open_selected(file_arg, client)
        except ed.ProjectError as error:
            die(str(error))
        self.defs: Optional[ed.Defs] = None
        self.notes: List[str] = [self.project.resolved] if self.project.resolved else []
        suffix = self.project.file.suffix.lower()
        if suffix not in KNOWN_SUFFIXES:
            self.notes.append(f"'{suffix or 'no extension'}' files are not described in the Software Guide; "
                              f"read here because the content is a project")
        if self.project.others:
            self.notes.append(f"base map holds several projects; read {self.project.member}, "
                              f"others: {', '.join(self.project.others)} (add #TEXT to pick)")
        if client is not None:
            try:
                self.defs, notes = ed.defs_for(client, self.project)
            except ed.DefsError as error:
                die(str(error))
            self.notes += notes
        else:
            self.notes.append("no --client: names, units, scaling, limits and option texts not looked up; "
                              "values are raw")
        self._fallback: Dict[str, Optional[ed.Item]] = {}
        self._hidden: Optional[Dict[str, str]] = None

    @property
    def p(self) -> ed.Project:
        return self.project

    def item(self, path: str) -> Optional[ed.Item]:
        if self.defs is None:
            return None
        it = self.defs.item(path)
        if it is not None or ed.strip_index(path).startswith("custom/"):
            return it or self._user_item(path)
        if path not in self._fallback:
            self._fallback[path] = self.defs.item_by_id(path)
        return self._fallback[path]

    def borrowed(self, path: str) -> str:
        """'(definition taken from <path>)' when the definition of this project path (or of its
        array) was found under another path by its id (Defs.item_by_id), else ''."""
        for p in (path, path.rsplit("[", 1)[0] if path.endswith("]") else ""):
            it = self._fallback.get(p) if p else None
            if it is not None:
                return f"(definition taken from {it.path})"
        return ""

    def _user_item(self, path: str) -> Optional[ed.Item]:
        """Fields of user elements come from the <struct> named by the array's type."""
        if self.defs is None:
            return None
        parts = path.split("/")
        for n in range(len(parts) - 1, 0, -1):
            e = self.p.get("/".join(parts[:n]))
            if e is not None and e.type in self.defs.structs:
                rest = [ed.strip_index(x) for x in parts[n:]]
                return self.defs.struct_field(e.type, rest[0], path) if len(rest) == 1 else None
        return None

    def display_path(self, path: str) -> str:
        it = self.item(path)
        return self.defs.display(path, it) if (it is not None and self.defs) else ""

    def hidden(self) -> Dict[str, str]:
        if self._hidden is None:
            self._hidden = ed.inactive_paths(self.defs, ed.project_values(self.p)) if self.defs else {}
        return self._hidden

    def inactive(self, path: str) -> Optional[str]:
        return ed.is_inactive(path, self.hidden()) if self.defs else None

    # ----------------------------------------------------------------- values

    def enum(self, type_name: str, item: Optional[ed.Item]) -> Optional[ed.Paramlist]:
        if self.defs is None:
            return None
        return self.defs.paramlist(type_name) or (self.defs.paramlist(item.type) if item else None)

    def value_text(self, path: str, raw: Optional[str], type_name: str, unit: bool = True) -> str:
        if raw is None:
            return "-"
        it = self.item(path)
        if type_name == "channel" or (it and it.type == "channel"):
            if not raw:
                return "(none)"
            ch = self.defs.channel(raw) if self.defs else None
            return f"{raw}" + (f" ({ch.display_path})" if ch else "")
        if type_name in STRING_TYPES or (it and it.type in STRING_TYPES):
            return json.dumps(raw, ensure_ascii=False)
        n = ed.integer(raw)
        if n is None:
            return raw
        plist = self.enum(type_name, it)
        if plist is not None:
            text = plist.text(n)
            return f"{text} ({n})" if text is not None else f"{n} (not an option of {plist.name})"
        if self.defs is None:
            return raw + (f" ({type_name})" if type_name and type_name.startswith("e") else "")
        if it is None:
            return f"{raw} (raw; not in definition)"
        if type_name == "bool" or it.type == "bool":
            return raw
        shown = ed.fmt_number(it.display(n), it.decimals())
        if it.attrs.get("radix") == "16" and not it.scaled():
            shown += f" (0x{n:X})"
        return f"{shown} {it.unit}".rstrip() if unit else shown

    def scalar(self, path: str) -> Optional[float]:
        e = self.p.get(path)
        n = ed.integer(e.value) if e and e.value is not None else None
        if n is None:
            return None
        it = self.item(path)
        return it.display(n) if it else float(n)

    def axis_info(self, axis: ed.Axis) -> Tuple[List[str], str, str]:
        """(displayed values, unit, label) of a table axis, scaled by its channel's divider."""
        ch = self.defs.channel(axis.channel) if (self.defs and axis.channel) else None
        if ch is None:
            note = " (raw; channel not found)" if self.defs and axis.channel else (" (raw)" if not self.defs else "")
            return [str(v) for v in axis.values], "", f"{axis.channel or 'no channel assigned'}{note}"
        dec = ch.decimals()
        return ([ed.fmt_number(ch.display(v), dec) for v in axis.values], ch.unit,
                f"{axis.channel} ({ch.display_path})")

    def cell_text(self, it: Optional[ed.Item], raw: int) -> str:
        if it is None:
            return str(raw)
        return ed.fmt_number(it.display(raw), it.decimals())


def ctx_for(args, file_arg: str) -> Ctx:
    return Ctx(file_arg, ed.client_of(args))


def print_notes(ctx: Ctx) -> None:
    for n in dict.fromkeys(ctx.notes):
        print(f"note: {n}")


# --------------------------------------------------------------------------- selection


def glob_match(text: str, pattern: str) -> bool:
    """fnmatch where an array index such as [2] is literal, not a character class."""
    return fnmatch.fnmatchcase(text, re.sub(r"\[(\d+)\]", r"[[]\1[]]", pattern))



def user_pattern(pattern: str) -> Optional[str]:
    """'user/*' -> 'custom/*', 'user/REST' -> 'custom/REST', 'user' -> 'custom'; else None."""
    pat = pattern.strip()
    if pat.lower() == "user" or pat.lower().startswith("user/"):
        return "custom" + pat[4:]
    return None


def match_entries(ctx: Ctx, patterns: Iterable[str], kinds=("variable", "array", "table")) -> List[ed.Entry]:
    out: Dict[str, ed.Entry] = {}
    every = [e for e in ctx.p.entries.values() if e.kind in kinds]
    for pattern in patterns:
        pat = pattern.strip()
        user = user_pattern(pat)
        entries = [e for e in every if e.user] if user else every
        if user:
            pat = "custom/*" if user == "custom" else user
        low = pat.lower()
        element = array_element(ctx, pat, kinds)
        if element is not None:
            if not user or element.user:
                out.setdefault(element.path, element)
                continue
        exact = ctx.p.get(pat)
        if exact is not None and (not user or exact.user):
            if exact.kind in kinds:
                out[exact.path] = exact
            else:
                for e in entries:
                    if e.path.startswith(pat + "/") or e.path.startswith(pat + "["):
                        out.setdefault(e.path, e)
            continue
        glob = any(ch in pat for ch in "*?")
        found = False
        for e in entries:
            ids = e.path.lower()
            plain = ed.strip_index(ids)
            shown = ctx.display_path(e.path).lower() if ctx.defs else ""
            if glob:
                hit = any(glob_match(t, low) for t in (ids, plain, shown) if t)
            else:
                hit = ids.startswith(low.rstrip("/") + "/") or low in ids or (shown and low in shown)
            if hit:
                out.setdefault(e.path, e)
                found = True
        if not found:
            print(f"note: nothing in the project matches '{pattern}'")
            if any(e.user for e in every) and may_target_user(ctx, pat):
                print(f"note: {user_hint(ctx)}")
    return list(out.values())


def may_target_user(ctx: Ctx, pattern: str) -> bool:
    """A pattern that could be meant for a user element: it says user, custom or can, or it
    matches the name of a user element (a CAN channel, logic block or timer name)."""
    low = pattern.lower()
    if any(word in low for word in ("user", "custom", "can")):
        return True
    names = [e.value.lower() for path, e in ctx.p.entries.items()
             if e.user and path.endswith("/name") and isinstance(e.value, str) and e.value]
    if any(ch in low for ch in "*?"):
        return any(glob_match(n, low) for n in names)
    return any(low in n for n in names)


def user_hint(ctx: Ctx) -> str:
    """Where user elements are, for a pattern that matched nothing in a project that has some."""
    can = any(re.match(r"custom/canbus\w+\[\d+\]$", p) for p in ctx.p.entries)
    return ("this project has user elements (u-prefixed in the XML, stored under custom/): show FILE 'user/*' "
            "lists them" + ("; emupro_can.py project FILE prints its CAN frames and the path of each receive "
                            "channel" if can else ""))


# --------------------------------------------------------------------------- rendering


def array_element(ctx: Ctx, pat: str, kinds) -> Optional[ed.Entry]:
    """'path[n]' naming one element of a scalar array: that element as a variable entry."""
    m = re.fullmatch(r"(.+)\[(\d+)\]", pat)
    if not m or "variable" not in kinds:
        return None
    arr = ctx.p.get(m.group(1))
    if arr is None or arr.kind != "array" or arr.items is None:
        return None
    n = int(m.group(2))
    if not 1 <= n <= len(arr.items):
        print(f"note: {arr.path} has {len(arr.items)} elements, counted from 1; '{pat}' is outside")
        return None
    return ed.Entry(path=pat, kind="variable", type=arr.type, value=arr.items[n - 1], user=arr.user)


def render_entry(ctx: Ctx, e: ed.Entry, full: bool = True) -> List[str]:
    it = ctx.item(e.path)
    shown = ctx.display_path(e.path)
    head = e.path + (f"  [{shown}]" if shown else "")
    why = ctx.inactive(e.path)
    flag = f"  (unused: {why} [inferred from <control>])" if why else ""
    borrowed = ctx.borrowed(e.path)
    user = ("  (user element)" if e.user else "") + (f"  {borrowed}" if borrowed else "")
    if e.kind == "variable":
        return [f"{head} = {ctx.value_text(e.path, e.value, e.type)}{flag}{user}"]
    if e.kind == "array":
        if e.items is None:
            return [f"{head}: array of {e.type}{user}"]
        limit = None
        if it and it.count_limit and ctx.p.raw(it.count_limit) is not None:
            limit = ctx.p.raw(it.count_limit)
        vals = [ctx.value_text(f"{e.path}[{n}]", v, e.type) for n, v in enumerate(e.items, 1)]
        tail = f"  (first {limit} used, limited by {it.count_limit})" if limit is not None and limit < len(vals) else ""
        return [f"{head} = [{', '.join(vals)}]{tail}{flag}{user}"]
    if e.kind == "table":
        return render_table(ctx, e, it, head + flag + user, full)
    return [head]


def render_table(ctx: Ctx, e: ed.Entry, it: Optional[ed.Item], head: str, full: bool) -> List[str]:
    t = e.table
    unit = f" {it.unit}" if it and it.unit else ""
    layers, rows, cols = t.shape
    lines = [f"{head}: table {e.type}{unit}, {cols} x {rows}" + (f" x {layers}" if layers > 1 else "")
             + ("" if it or not ctx.defs else " (not in definition: raw)") + ("" if ctx.defs else " (raw)")]
    if e.encrypted:
        lines.append("  encrypted")
    if len(t.values) != layers * rows * cols:
        lines.append(f"  {len(t.values)} cells for {layers}x{rows}x{cols}: shape does not match, shown raw")
        lines.append("  " + " ".join(map(str, t.values)))
        return lines
    if not t.axes:
        lines[0] += f" = {ctx.cell_text(it, t.values[0])}{unit}" if t.values else ""
        return lines
    xs, xu, xl = ctx.axis_info(t.axes["x"]) if "x" in t.axes else ([""], "", "")
    ys, yu, yl = ctx.axis_info(t.axes["y"]) if "y" in t.axes else ([""], "", "")
    zs, zu, zl = ctx.axis_info(t.axes["z"]) if "z" in t.axes else ([""], "", "")
    lines.append(f"  X (columns): {xl}" + (f" [{xu}]" if xu else ""))
    if "y" in t.axes:
        lines.append(f"  Y (rows): {yl}" + (f" [{yu}]" if yu else "") + "; rows in FILE order, r0 = first Y value")
    if "z" in t.axes:
        lines.append(f"  Z (layers): {zl}" + (f" [{zu}]" if zu else ""))
    if not full and len(t.values) > 24:
        vals = sorted(it.display(v) if it else v for v in t.values)
        dec = it.decimals() if it else 0
        lines.append(f"  {len(t.values)} cells, {ed.fmt_number(vals[0], dec)} .. {ed.fmt_number(vals[-1], dec)}{unit}"
                     f" (show prints the grid)")
        return lines
    width = max([len(x) for x in xs] + [len(ctx.cell_text(it, v)) for v in t.values] + [4])
    for z in range(layers):
        if "z" in t.axes:
            lines.append(f"  layer z{z} (Z = {zs[z]})")
        ylabel = max([len(y) for y in ys] + [1])
        lines.append("  " + " " * (ylabel + 6) + " ".join(x.rjust(width) for x in xs) + "   <- X")
        for r in range(rows):
            cells = " ".join(ctx.cell_text(it, t.cell(z, r, c)).rjust(width) for c in range(cols))
            lab = f"r{r:<3}{ys[r].rjust(ylabel)}" if "y" in t.axes else " " * (ylabel + 4)
            lines.append(f"  {lab} | {cells}")
    return lines


# --------------------------------------------------------------------------- info


def cmd_info(args) -> int:
    ctx = ctx_for(args, args.file)
    p, h = ctx.p, ctx.p.header
    print(f"file: {p.file}" + (f" [{p.member}]" if p.container == "basemap" else ""))
    print(f"container: {p.container}" + (f", member {p.zipinfo.filename}" if p.zipinfo else ""))
    variant = h.get("variant", "")
    print(f"platform: {h.get('platform', '?')}, variant: {'EMU PRO-' + variant if variant else '?'}")
    print(f"project version {h.get('version', '?')}, family {h.get('family', '?')}, "
          f"client {h.get('clientVersion', '?')}, format {h.get('format', '?')}")
    if h.get("firmwareVersion") or h.get("serialNumber"):
        print(f"firmware {h.get('firmwareVersion') or '-'}, serial {h.get('serialNumber') or '-'}")
    if ctx.defs:
        d = ctx.defs
        print(f"definition: Xml/PRO/Project/{d.project_file.name}, help family {d.help_family}"
              + (f" (folder {d.help_dir.name})" if d.help_dir else " (no help folder)"))
        q = {k: ed.parse_quota(v) for k, v in d.quotas.items()}
        if q:
            print("definition quotas (bytes, meaning not documented): "
                  + ", ".join(f"{k} {v}" for k, v in q.items()))
    if p.comment:
        print(f"comment: {p.comment}")
    print("\nengine and fuel:")
    for path in ENGINE_FACTS:
        e = p.get(path)
        if e is None:
            if path.startswith("fuel/rail1/injSetup") and "fuel/rail1/injSetup" in p.encrypted:
                print(f"  {path} = encrypted (injector preset)")
            continue
        for line in render_entry(ctx, e, full=False):
            print("  " + line)
    enabled, modes = [], []
    for path, e in p.entries.items():
        if e.kind != "variable" or e.user or path.split("/", 1)[0] in ("resources", "ecu", "custom"):
            continue
        last = ed.strip_index(path).rsplit("/", 1)[-1]
        if last in ("enable", "enabled") and e.type == "bool" and e.value == "1":
            enabled.append(path.rsplit("/", 1)[0])
        elif last in ("mode", "type") and e.type.startswith("e") and path.count("/") <= 2 and path not in ENGINE_FACTS:
            why = ctx.inactive(path)
            modes.append(f"{path} = {ctx.value_text(path, e.value, e.type)}" + (f"  (unused: {why})" if why else ""))
    print("\nenabled (an 'enable' switch set to 1):")
    print("  " + (", ".join(enabled) if enabled else "none"))
    print("\nselected modes and types:")
    for m in modes:
        print("  " + m)
    users = Counter(ed.strip_index(path).split("/")[1] for path, e in p.entries.items()
                    if e.user and e.kind == "container" and path.startswith("custom/") and path.count("/") == 1)
    if users:
        print("\nuser elements: " + ", ".join(f"{k} {v}" for k, v in sorted(users.items())))
    if p.encrypted:
        print("\nencrypted blocks (injector presets; values not readable): " + ", ".join(p.encrypted))
    print()
    print_notes(ctx)
    return 0


# --------------------------------------------------------------------------- show / explain


def cmd_show(args) -> int:
    ctx = ctx_for(args, args.file)
    found = match_entries(ctx, args.pattern)
    if not found:
        print_notes(ctx)
        return 0
    if len(found) > args.max:
        print(f"{len(found)} matches")
    for e in found[:args.max]:
        for line in render_entry(ctx, e):
            print(line)
    if len(found) > args.max:
        print(f"{len(found) - args.max} more matches not shown, use --max {len(found)}")
    print_notes(ctx)
    return 0


def option_lines(defs: ed.Defs, it: ed.Item, variant: str = "") -> List[str]:
    plist = defs.paramlist(it.type)
    if plist is None:
        return []
    helps = defs.enum_help(it.type)
    lines = [f"options ({plist.name}, {plist.source} definition{', bit flags' if plist.bitfield else ''}"
             + (f", resource list: {plist.resource_type}" if plist.resource_type else "") + "):"]
    allowed = parse_allowed(it.allowed)
    for value, o in sorted(plist.options.items()):
        extra = []
        if allowed is not None and value not in allowed:
            extra.append("not allowed here")
        if o.hardware and variant and o.hardware != f"PRO{variant}":
            extra.append(f"not on PRO-{variant}")
        text = helps.get(value, ("", ""))[1]
        text = defs.render_help(ed.HelpItem("", "", "", text, "", [], {})) if text else ""
        lines.append(f"  {value} = {o.label()}" + (f" [{'; '.join(extra)}]" if extra else "")
                     + (f": {' '.join(text.split())}" if text else ""))
    return lines


def parse_allowed(text: str) -> Optional[set]:
    if not text:
        return None
    out = set()
    for part in text.split(","):
        a, _, b = part.strip().partition("..")
        if ed.integer(a) is None:
            continue
        out.update(range(int(a), int(b if b else a) + 1))
    return out


def explain_item(defs: ed.Defs, it: ed.Item, ctx: Optional[Ctx]) -> List[str]:
    lines = [f"{it.path}  [{it.display_path}]", f"  kind: {it.kind}, type: {it.type or '-'}"
             + (f", struct {it.struct}" if it.struct else "") + f"  {cite('def', it.path)}"]
    if it.unit or it.scaled():
        formula = "raw" + (f" * {ed.fmt_number(it.multiplier)}" if it.multiplier != 1 else "") \
            + (f" / {ed.fmt_number(it.divider)}" if it.divider != 1 else "") \
            + (f" + {ed.fmt_number(it.offset)}" if it.offset else "")
        lines.append(f"  unit: {it.unit or '-'}; displayed = {formula}")
    plist = defs.paramlist(it.type)
    if plist is not None:
        dflt = ed.integer(it.default)
        if dflt is not None:
            lines.append(f"  default: {plist.text(dflt) or '?'} ({dflt})")
    elif it.minimum is not None or it.maximum is not None or it.default:
        dflt = ed.integer(it.default)
        dtext = ed.fmt_number(it.display(dflt), it.decimals()) if dflt is not None and not defs.paramlist(it.type) else it.default
        what = " (value of cells without default data)" if it.kind == "table" else ""
        lines.append(f"  raw min {ed.fmt_number(it.minimum) if it.minimum is not None else '-'}, "
                     f"max {ed.fmt_number(it.maximum) if it.maximum is not None else '-'}, "
                     f"default {it.default or '-'}; displayed {it.range_text() or '-'}, default {dtext or '-'}{what}")
    if it.kind == "channel" or it.attrs.get("autochannel") == "1":
        rate = it.attrs.get("freq") if it.kind == "channel" else it.attrs.get("channelFreq")
        lines.append(f"  default log rate: {rate + ' Hz' if rate else 'not set in the definition'}"
                     + (" (off)" if rate == "0" else "")
                     + (f", min {it.attrs['minFreq']} Hz" if it.attrs.get("minFreq") else ""))
    if it.count:
        lines.append(f"  array of {it.count}" + (f", elements used limited by {it.count_limit}" if it.count_limit else ""))
    if it.allowed:
        lines.append(f"  allowed options here: {it.allowed}")
    for axis, ch in it.bins.items():
        c = defs.channel(ch)
        default = it.default_axes.get(axis)
        dshown = " ".join(ed.fmt_number(c.display(v), c.decimals()) for v in default) if (default and c) else ""
        lines.append(f"  {axis.upper()} axis: {ch}" + (f" ({c.display_path}, {c.unit})" if c else " (channel not found)")
                     + (f"; default points {dshown}" if dshown else ""))
    lines += default_table_lines(defs, it)
    if it.kind == "struct" and it.own_channel is not None:
        ch = it.own_channel
        lines.append(f"  value channel: unit {ch.unit or '-'}, divider {ed.fmt_number(ch.divider)}")
    if it.kind in ("struct", "scope"):
        kids = [i for p, i in defs.items.items() if p.startswith(it.path + "/") and p.count("/") == it.path.count("/") + 1
                and i.kind != "channel"]
        if kids:
            lines.append("  contains: " + ", ".join(k.path.rsplit("/", 1)[-1] for k in kids[:40])
                         + (" ..." if len(kids) > 40 else ""))
    lines += ["  " + x for x in option_lines(defs, it, ctx.p.variant if ctx else "")]
    if ctx is not None:
        e = ctx.p.get(it.path)
        if e is not None:
            lines += ["  in project: " + x for x in render_entry(ctx, e, full=False)]
    h = defs.help(it.path)
    if h:
        text = defs.render_help(h, it.type)
        family = "" if defs.help_family == "261" else f" (help family {defs.help_family})"
        lines.append(f"  help{family} {cite('help', h.marker())}:")
        lines += ["    " + x for x in text.splitlines()] if text else ["    (empty)"]
    else:
        lines.append("  help: none found")
    return lines


def default_table_lines(defs: ed.Defs, it: ed.Item) -> List[str]:
    """The default cell data of a table (<v data> in the definition, with its <x>/<y> data), as a
    new project gets it; rows of X values when the definition gives a Y axis."""
    if it.kind != "table" or not it.default_cells:
        return []
    cells = [ed.fmt_number(it.display(v), it.decimals()) for v in it.default_cells]
    unit = f" {it.unit}" if it.unit else ""
    lines = [f"  default cell data{unit} (definition <v data>, X running fastest)  {cite('def', it.path)}:"]
    axes = {}
    for axis in ("x", "y"):
        raw, ch = it.default_axes.get(axis), defs.channel(it.bins.get(axis, ""))
        if raw:
            axes[axis] = [ed.fmt_number(ch.display(v), ch.decimals()) if ch else str(v) for v in raw]
            axes[axis + "u"] = (ch.unit if ch else "raw")
    xs, ys = axes.get("x"), axes.get("y")
    if xs and len(cells) == len(xs) * len(ys or [""]):
        rows = [cells[r * len(xs):(r + 1) * len(xs)] for r in range(len(ys or [""]))]
        lines.append(f"    X {' '.join(xs)} {axes['xu']}")
        for r, row in enumerate(rows):
            lines.append(f"    {('Y ' + ys[r] + ' ' + axes['yu'] + ': ') if ys else ''}{' '.join(row)}")
    else:
        lines.append(f"    {' '.join(cells)}" + (" (definition axis data does not give the shape)" if it.bins else ""))
    return lines


def cmd_explain(args) -> int:
    client = ed.client_of(args, "the definitions are read from the client folder")
    ctx = None
    if args.project:
        ctx = Ctx(args.project, client)
        defs = ctx.defs
    else:
        version = args.version or ed.newest_key(client)
        defs = ed.load(client, version)
    kinds = ("variable", "table", "struct", "scope", "channel") if args.channels else ("variable", "table", "struct", "scope")
    shown = 0
    missing = 0
    for pattern in args.pattern:
        items = defs.find(pattern, kinds)
        if not items:
            missing += 1
            print(f"note: no definition matches '{pattern}' in {defs.project_file.name}")
        exact = defs.item(pattern)  # an indexed path picks up per-element overrides
        for it in items[:args.max]:
            for line in explain_item(defs, exact if exact is not None and exact.path == it.path else it, ctx):
                print(line)
            print()
            shown += 1
        if len(items) > args.max:
            print(f"{len(items)} matches for '{pattern}'; showing {args.max} (--max N for more)")
    print(f"definition: {defs.project_file.name}, help family {defs.help_family}")
    for n in defs.notes + (ctx.notes if ctx else []):
        print(f"note: {n}")
    return 1 if missing else 0


# --------------------------------------------------------------------------- diff


def flat_values(ctx: Ctx) -> Dict[str, Tuple[str, str]]:
    """path -> raw value text of every variable and array item; tables are compared separately."""
    out = {}
    for path, e in ctx.p.entries.items():
        if e.kind == "variable":
            out[path] = e.value or ""
        elif e.kind == "array" and e.items is not None:
            for n, v in enumerate(e.items, 1):
                out[f"{path}[{n}]"] = v
    return out


def table_diff(a: Ctx, b: Ctx, ea: ed.Entry, eb: ed.Entry, limit: int) -> List[str]:
    ta, tb = ea.table, eb.table
    ita, itb = a.item(ea.path), b.item(eb.path)
    lines = []
    for ax in ("x", "y", "z"):
        xa, xb = ta.axes.get(ax), tb.axes.get(ax)
        if (xa and xa.values, xa and xa.channel) != (xb and xb.values, xb and xb.channel):
            va = " ".join(a.axis_info(xa)[0]) + f" ({xa.channel})" if xa else "none"
            vb = " ".join(b.axis_info(xb)[0]) + f" ({xb.channel})" if xb else "none"
            lines.append(f"  {ax.upper()} axis: {va}  ->  {vb}")
    if ta.shape != tb.shape or len(ta.values) != len(tb.values):
        lines.append(f"  shape {ta.shape} -> {tb.shape}: cells not compared")
        return lines
    if lines:
        lines.append("  (axes differ: cells compared by position)")
    layers, rows, cols = ta.shape
    changed = []
    for z in range(layers):
        for r in range(rows):
            for c in range(cols):
                va, vb = ta.cell(z, r, c), tb.cell(z, r, c)
                if va != vb:
                    changed.append((z, r, c, va, vb))
    if changed:
        ys = a.axis_info(ta.axes["y"])[0] if "y" in ta.axes else None
        xs = a.axis_info(ta.axes["x"])[0] if "x" in ta.axes else None
        lines.append(f"  {len(changed)} of {len(ta.values)} cells differ")
        for z, r, c, va, vb in changed[:limit]:
            where = (f"z{z} " if layers > 1 else "") + (f"r{r} (Y {ys[r]}) " if ys else "") + (f"c{c} (X {xs[c]})" if xs else "")
            lines.append(f"    {where}: {a.cell_text(ita, va)} -> {b.cell_text(itb, vb)}")
        if len(changed) > limit:
            lines.append(f"    ... {len(changed) - limit} more (--cells N)")
    return lines


def diff_lines(a: Ctx, b: Ctx, only: Optional[List[str]] = None, cells: int = 20) -> List[str]:
    def wanted(path: str) -> bool:
        if not only:
            return True
        low = path.lower()
        shown = (a.display_path(path) or b.display_path(path)).lower()
        for pat in only:
            p = pat.lower()
            if any(ch in p for ch in "*?"):
                if glob_match(low, p) or glob_match(ed.strip_index(low), p) or glob_match(shown, p):
                    return True
            elif low.startswith(p.rstrip("/")) or p in shown:
                return True
        return False

    out = []
    for k in ("version", "family", "clientVersion", "variant", "platform", "format"):
        if a.p.header.get(k) != b.p.header.get(k):
            out.append(f"header {k}: {a.p.header.get(k)} -> {b.p.header.get(k)}")
    fa, fb = flat_values(a), flat_values(b)
    for path in list(fa) + [p for p in fb if p not in fa]:
        if not wanted(path):
            continue
        va, vb = fa.get(path), fb.get(path)
        if va == vb:
            continue
        parent = path.rsplit("[", 1)[0] if path.endswith("]") else path
        ea, eb = a.p.get(parent), b.p.get(parent)
        ta = ea.type if ea else (eb.type if eb else "")
        tb = eb.type if eb else ta
        shown = a.display_path(path) or b.display_path(path)
        label = path + (f"  [{shown}]" if shown else "")
        if va is None:
            out.append(f"+ {label} = {b.value_text(path, vb, tb)}  (only in B)")
        elif vb is None:
            out.append(f"- {label} = {a.value_text(path, va, ta)}  (only in A)")
        else:
            out.append(f"~ {label}: {a.value_text(path, va, ta)} -> {b.value_text(path, vb, tb)}")
    tables = [p for p, e in a.p.entries.items() if e.kind == "table"]
    tables += [p for p, e in b.p.entries.items() if e.kind == "table" and p not in a.p.entries]
    for path in tables:
        if not wanted(path):
            continue
        ea, eb = a.p.get(path), b.p.get(path)
        shown = a.display_path(path) or b.display_path(path)
        label = path + (f"  [{shown}]" if shown else "")
        if ea is None or eb is None:
            out.append(f"{'+' if ea is None else '-'} {label}: table only in {'B' if ea is None else 'A'}")
            continue
        if ea.kind != eb.kind:
            out.append(f"~ {label}: a {ea.kind} in A, a {eb.kind} in B")
            continue
        lines = table_diff(a, b, ea, eb, cells)
        if lines:
            out.append(f"~ {label}: table")
            out += lines
    return out


def cmd_diff(args) -> int:
    a, b = ctx_for(args, args.a), ctx_for(args, args.b)
    lines = diff_lines(a, b, args.only, args.cells)
    for name, c in (("A", a), ("B", b)):
        member = f" [{c.p.member}]" if c.p.container == "basemap" else ""
        print(f"{name}: {c.p.file}{member} (version {c.p.version})")
    print("each changed line reads 'A value -> B value'; + only in B, - only in A")
    if a.defs and b.defs and a.defs.key != b.defs.key:
        print(f"note: A uses project0_{a.defs.key}.xml, B uses project0_{b.defs.key}.xml; ids are compared, "
              f"settings renamed between versions show as only in A / only in B")
    print("\n".join(lines) if lines else "no differences" + (" in the selected settings" if args.only else ""))
    print_notes(a)
    for n in b.notes:
        if n not in a.notes:
            print(f"note: {n}")
    return 0


# --------------------------------------------------------------------------- check


@dataclass
class Finding:
    severity: str
    path: str
    message: str
    source: str = ""


def output_users(ctx: Ctx) -> Dict[Tuple[str, int], List[str]]:
    """(resource kind, value) -> paths of settings that select that input/output."""
    users: Dict[Tuple[str, int], List[str]] = {}
    if ctx.defs is None:
        return users
    for path, e in ctx.p.entries.items():
        values: List[Tuple[str, str]] = []
        if e.kind == "variable":
            values = [(path, e.value or "")]
        elif e.kind == "array" and e.items is not None:
            values = [(f"{path}[{n}]", v) for n, v in enumerate(e.items, 1)]
        if not values:
            continue
        it = ctx.item(path)
        type_name = e.type if ctx.defs.paramlists.get(e.type) else (it.type if it else "")
        kind = ctx.defs.resource_type(type_name)
        if not kind:
            continue
        limit = None
        if e.kind == "array" and it and it.count_limit:
            limit = ctx.p.raw(it.count_limit)
        for n, (p, v) in enumerate(values, 1):
            raw = ed.integer(v)
            if raw is None or raw == 0 or (limit is not None and n > limit):
                continue
            users.setdefault((kind, raw), []).append(p)
    return users


def resource_name(ctx: Ctx, path: str, raw: int) -> str:
    e = ctx.p.get(path) or ctx.p.get(path.rsplit("[", 1)[0])
    plist = ctx.enum(e.type if e else "", ctx.item(path))
    o = plist.get(raw) if plist else None
    return o.name if o else f"value {raw}"


def check_findings(ctx: Ctx) -> List[Finding]:
    f: List[Finding] = []
    p, defs = ctx.p, ctx.defs
    variant = p.variant
    if defs is None:
        f.append(Finding("info", "", "no --client: only the structure of the file was checked"))
    for note in ctx.notes:
        if "no definition file" in note:
            f.append(Finding("info", "", note))
    for path in p.encrypted:
        f.append(Finding("info", path, "encrypted block (injector preset): not checked"))

    def limit_check(path: str, raw: int, it: ed.Item, what: str) -> None:
        if it.minimum is not None and raw < it.minimum or it.maximum is not None and raw > it.maximum:
            why = ctx.inactive(path)
            f.append(Finding("info" if why else "error", path,
                             f"{what} {ctx.cell_text(it, raw)} {it.unit} outside {it.range_text()}"
                             + (f" (unused: {why})" if why else ""), cite("def", it.path)))

    for path, e in p.entries.items():
        if defs is None:
            break
        it = ctx.item(path)
        if it is None and e.kind in ("variable", "array", "table") and not e.user:
            f.append(Finding("warn", path, f"not in {defs.project_file.name}; the client may not use it", ""))
            continue
        if it is None:
            continue
        values = []
        if e.kind == "variable":
            values = [(path, e.value)]
        elif e.kind == "array" and e.items is not None:
            values = [(f"{path}[{n}]", v) for n, v in enumerate(e.items, 1)]
        plist = ctx.enum(e.type, it)
        allowed = parse_allowed(it.allowed)
        for vp, v in values:
            raw = ed.integer(v)
            if raw is None:
                continue
            if plist is not None:
                o = plist.get(raw) if not plist.bitfield else None
                why = ctx.inactive(vp)
                sev = "info" if why else "error"
                tail = f" (unused: {why})" if why else ""
                if plist.bitfield:
                    continue
                if o is None:
                    f.append(Finding(sev, vp, f"value {raw} is not an option of {plist.name}{tail}", cite("enum", plist.name)))
                elif o.status:
                    f.append(Finding("warn" if not why else "info", vp,
                                     f"option {raw} '{o.name}' is a {o.status} entry of {plist.name}{tail}",
                                     cite("enum", plist.name)))
                elif o.hardware and variant and o.hardware != f"PRO{variant}":
                    f.append(Finding(sev, vp, f"'{o.name}' exists on {o.hardware} only; project variant is "
                                     f"{variant}{tail}", cite("enum", plist.name)))
                elif allowed is not None and raw not in allowed:
                    f.append(Finding(sev, vp, f"option {raw} '{o.name}' outside allowed {it.allowed}{tail}",
                                     cite("def", it.path)))
            elif it.type not in STRING_TYPES and it.type != "bool":
                limit_check(vp, raw, it, "value")
        if e.kind == "variable" and e.type == "channel" and "/" in (e.value or "") \
                and defs.channel(e.value) is None and not e.value.startswith("custom/") and not e.user:
            f.append(Finding("warn", path, f"refers to channel '{e.value}', not in {defs.project_file.name}", ""))
        if e.kind == "table":
            check_table(ctx, e, it, f)
    if defs is not None:
        check_engine(ctx, f)
        check_min_max_pairs(ctx, f)
        check_sensor_range(ctx, f)
        check_can_note(ctx, f)
        for (kind, raw), paths in sorted(output_users(ctx).items()):
            active = [x for x in paths if not ctx.inactive(x)]
            if kind == "output" and len(active) > 1 and defs.resource_slot(kind, raw):
                f.append(Finding("warn", active[0], f"output '{resource_name(ctx, active[0], raw)}' selected by "
                                 f"{len(active)} settings: {', '.join(active)}", ""))
    for path, e in p.entries.items():
        if e.kind == "table" and defs is None:
            check_table(ctx, e, None, f)
    for x in f:
        borrowed = ctx.borrowed(x.path)
        x.message += f" {borrowed}" if borrowed else ""
    return f


def check_table(ctx: Ctx, e: ed.Entry, it: Optional[ed.Item], f: List[Finding]) -> None:
    t = e.table
    layers, rows, cols = t.shape
    if len(t.values) != layers * rows * cols:
        f.append(Finding("error", e.path, f"{len(t.values)} cells but axes give {layers}x{rows}x{cols}", ""))
        return
    for name, ax in t.axes.items():
        if any(b <= a for a, b in zip(ax.values, ax.values[1:])):
            f.append(Finding("warn", e.path, f"{name.upper()} axis not rising: {' '.join(map(str, ax.values))} (raw); the axis "
                             f"wizard places the min value first and the max value last", cite("pdf", "guide p25")))
        if ctx.defs and "/" in ax.channel and ctx.defs.channel(ax.channel) is None and not ax.channel.startswith("custom/"):
            f.append(Finding("warn", e.path, f"{name.upper()} axis channel '{ax.channel}' not in "
                             f"{ctx.defs.project_file.name}", ""))
    if it is not None and t.values and (it.minimum is not None or it.maximum is not None):
        bad = [v for v in t.values if (it.minimum is not None and v < it.minimum) or (it.maximum is not None and v > it.maximum)]
        if bad:
            why = ctx.inactive(e.path)
            f.append(Finding("info" if why else "error", e.path,
                             f"{len(bad)} cells outside {it.range_text()} (e.g. {ctx.cell_text(it, bad[0])})"
                             + (f" (unused: {why})" if why else ""), cite("def", it.path)))


def check_engine(ctx: Ctx, f: List[Finding]) -> None:
    p = ctx.p
    count = p.raw("engine/cylindersCount")
    order = p.get("engine/firingOrder")
    if count and order is not None and order.items is not None:
        used = [ed.integer(v) for v in order.items[:count]]
        if len(order.items) < count:
            f.append(Finding("error", "engine/firingOrder", f"{len(order.items)} entries for {count} cylinders",
                             cite("def", "engine/firingOrder")))
        dup = sorted({v for v in used if v and used.count(v) > 1})
        if 0 in used or None in used:
            f.append(Finding("error", "engine/firingOrder", f"an entry within the first {count} is None",
                             cite("def", "engine/firingOrder")))
        if dup:
            f.append(Finding("error", "engine/firingOrder", f"cylinder value(s) {dup} listed twice",
                             cite("def", "engine/firingOrder")))
        big = [v for v in used if v and v > count]
        if big:
            f.append(Finding("error", "engine/firingOrder", f"values {big} above the cylinder count {count}",
                             cite("def", "engine/firingOrder")))
    rails = p.raw("fuel/railsCount") or 1
    arrays = [f"fuel/rail{n}/injOutputs" for n in range(1, rails + 1)] + ["ignition/coils/cylinderOutputs"]
    for path in arrays:
        e = p.get(path)
        if e is None or e.items is None or not count:
            continue
        if ctx.inactive(path):
            continue
        empty = [n for n, v in enumerate(e.items[:count], 1) if ed.integer(v) == 0]
        if empty:
            f.append(Finding("warn", path, f"cylinder(s) {empty} have no output selected (None)", cite("def", path)))


def check_min_max_pairs(ctx: Ctx, f: List[Finding]) -> None:
    """VVT solenoid 'Duty cycle max' must be greater than 'Duty cycle min' (the VVT tuner
    refuses otherwise). Other min/max pairs are not checked: some are voltages of a falling
    sensor where min above max is correct."""
    for path, e in ctx.p.entries.items():
        if e.kind != "variable" or not re.fullmatch(r"vvt/.*/solenoid/dutyCycleMin", ed.strip_index(path)):
            continue
        other = path[:-3] + "Max"
        o = ctx.p.get(other)
        a, b = ctx.scalar(path), ctx.scalar(other)
        if o is None or a is None or b is None or ctx.inactive(path):
            continue
        if b <= a:
            f.append(Finding("error", path, f"Duty cycle max {ctx.value_text(other, o.value, o.type)} is not above "
                             f"Duty cycle min {ctx.value_text(path, e.value, e.type)}", cite("pdf", "guide p120")))


def option_of(ctx: Ctx, path: str) -> Optional[str]:
    """Option text of a drop-down setting in the project (from the definition), else None."""
    e = ctx.p.get(path)
    raw = ed.integer(e.value) if e is not None and e.kind == "variable" else None
    plist = ctx.enum(e.type, ctx.item(path)) if raw is not None else None
    return plist.text(raw) if plist else None


def is_on(ctx: Ctx, path: str) -> bool:
    return ctx.p.raw(path) == 1 and not ctx.inactive(path)


# Absolute-pressure thresholds compared with the MAP sensor calibration: (path, label, what happens
# above the threshold, the setting's unit in the definition, the switch that must be on, help item).
MAP_THRESHOLDS = (
    ("boost/protectMAPLimit", "Overboost protection 'Manifold pressure limit' (absolute)", "fuel cut above it",
     "kPa", "boost/protectEnable", "boost#protectMAPLimit"),
    ("engine/protection/lambdaGuardMapMin", "Lambda guard 'Manifold pressure min'", "the guard is blocked below it",
     "kPa", "engine/protection/lambdaGuardEnable", "engine#protection/lambdaGuardMapMin"),
)


def check_sensor_range(ctx: Ctx, f: List[Finding]) -> None:
    """Thresholds on manifold pressure above the highest pressure of the MAP sensor calibration
    (sensors/map/sensor/calibration, absolute kPa [help: sensors#map/sensor]). Only for Source
    'Sensor': the Estimate source does not use the calibration [help: sensors#map]. Whether the
    ECU reads beyond the last calibration point is not documented, hence warn.
    Pairs: the overboost MAP limit (absolute, fuel cut above it [help: boost#protectMAPLimit]); the
    lambda guard MAP minimum (blocked below it [help: engine#protection/lambdaGuardMapMin]); the boost
    target table (kPa g) when Base type is 'Manifold boost pressure' and Reference is 'Standard
    pressure', where boost = MAP - 100 kPa [help: boost#eBoostPressureReference]. Not in a Mode whose
    option text names a dome pressure target ('CO2 dome pressure target'): there the table is the
    wastegate dome pressure target [help: boost#eBoostMode]. With Reference 'Baro sensor' the target
    depends on the baro reading and is not checked."""
    p = ctx.p
    cal_path = "sensors/map/sensor/calibration"
    cal, it = p.get(cal_path), ctx.item(cal_path)
    if (option_of(ctx, "sensors/map/source") != "Sensor" or cal is None or cal.kind != "table" or it is None
            or it.unit != "kPa" or not cal.table.values or ctx.inactive(cal_path)):
        return
    t = cal.table
    n = max(range(len(t.values)), key=lambda i: t.values[i])
    top = it.display(t.values[n])
    at = ""
    if "x" in t.axes and len(t.axes["x"].values) == len(t.values):
        xs, xu, _ = ctx.axis_info(t.axes["x"])
        at = f" at {xs[n]} {xu}".rstrip()
    cal_text = (f"the highest point of the MAP sensor calibration, {ed.fmt_number(top, it.decimals())} kPa{at}; "
                f"whether the ECU reads beyond the last calibration point is not documented")
    sources = f"{cite('def', cal_path)} {cite('help', 'sensors#map/sensor')}"
    for path, label, effect, unit, switch, where in MAP_THRESHOLDS:
        e, tit = p.get(path), ctx.item(path)
        value = ctx.scalar(path)
        if e is None or tit is None or tit.unit != unit or value is None or ctx.inactive(path) or not is_on(ctx, switch):
            continue
        if value > top:
            f.append(Finding("warn", path, f"{label} {ctx.value_text(path, e.value, e.type)} ({effect}) is above "
                             f"{cal_text}", f"{cite('def', path)} {cite('help', where)} {sources}"))
    base = "boost/target/pressure/base"
    e, tit = p.get(base), ctx.item(base)
    mode = option_of(ctx, "boost/mode")
    if (e is None or e.kind != "table" or tit is None or tit.unit != "kPa g" or not e.table.values
            or ctx.inactive(base) or mode in (None, "Disabled") or "dome" in mode.lower()
            or ctx.inactive("boost/target/baseType")
            or option_of(ctx, "boost/target/baseType") != "Manifold boost pressure"
            or option_of(ctx, "boost/pressure/reference") != "Standard pressure"):
        return
    peak = tit.display(max(e.table.values))
    if peak + 100 > top:
        f.append(Finding("warn", base, f"boost target reaches {ed.fmt_number(peak, tit.decimals())} kPa g, "
                         f"{ed.fmt_number(peak + 100, tit.decimals())} kPa absolute with Reference 'Standard pressure' "
                         f"(boost = MAP - 100 kPa); above {cal_text}",
                         f"{cite('def', base)} {cite('def', 'boost/mode')} {cite('def', 'boost/pressure/reference')} "
                         f"{cite('help', 'boost#eBoostPressureReference')} {sources}"))


def check_can_note(ctx: Ctx, f: List[Finding]) -> None:
    """One info line when the project has user CAN frames or built-in CAN functions in use."""
    user = any(re.fullmatch(r"custom/canbus(ReceiveFrames|TransmitFrames|Keyboards)\[\d+\]", x) for x in ctx.p.entries)
    if user or ed.can_device_groups(ctx.p, ctx.defs, ctx.hidden()):
        f.append(Finding("info", "", "CAN IDs and frames are not checked here: run emupro_can.py conflicts"))


def cmd_check(args) -> int:
    ctx = ctx_for(args, args.file)
    findings = sorted(check_findings(ctx), key=lambda x: (SEVERITY[x.severity], x.path))
    if args.min_severity:
        findings = [x for x in findings if SEVERITY[x.severity] <= SEVERITY[args.min_severity]]
    print(f"{ctx.p.label()}: version {ctx.p.version}, variant {ctx.p.variant or '?'}")
    for x in findings:
        print(f"{x.severity:5} {x.path or '-'}: {x.message}" + (f" {x.source}" if x.source else ""))
    errors = sum(1 for x in findings if x.severity == "error")
    warns = sum(1 for x in findings if x.severity == "warn")
    if not errors and not warns:
        print("no contradictions found (this checks the file against the definition and itself; "
              "it does not judge the calibration)")
    else:
        print(f"{errors} error(s), {warns} warning(s)")
    print("note: 'unused: rule ...' marks read the <control> rules of the definition [inferred]")
    print_notes(ctx)
    return 1 if errors else 0


# --------------------------------------------------------------------------- origin


def comparable(ctx: Ctx) -> Dict[str, str]:
    out = dict(flat_values(ctx))
    for path, e in ctx.p.entries.items():
        if e.kind == "table" and not e.user:
            t = e.table
            key = ";".join(f"{a.name}:{a.channel}:{' '.join(map(str, a.values))}" for a in t.axes.values())
            out[f"{path}#axes"] = key
            for n, v in enumerate(t.values):
                out[f"{path}#{n}"] = str(v)
    return {k: v for k, v in out.items() if not k.startswith("custom/")}


def cmd_origin(args) -> int:
    client = ed.client_of(args, "the base maps are read from Resources/Content/BASE_MAPS")
    ctx = Ctx(args.file, client)
    mine = comparable(ctx)
    results = []
    for f in ed.basemap_files(client / ed.BASEMAP_DIR):
        try:
            with zipfile.ZipFile(f) as z:
                members = ed.basemap_projects(z)
        except (zipfile.BadZipFile, OSError):
            continue
        for m in members:
            try:
                other = Ctx(f"{f}#{m}", None)
            except ToolError:
                continue
            theirs = comparable(other)
            common = [k for k in mine if k in theirs]
            equal = sum(1 for k in common if mine[k] == theirs[k])
            results.append((equal / len(common) if common else 0, equal, len(common), f, m, other.p.version))
    if not results:
        die(f"no base maps found in {client / ed.BASEMAP_DIR}")
    results.sort(key=lambda r: -r[0])
    print(f"{ctx.p.label()} (version {ctx.p.version}) against {len(results)} base map projects; "
          f"share of equal raw values among the settings and table cells both have:")
    for share, equal, common, f, m, version in results[:args.top]:
        print(f"  {share * 100:5.1f}%  {equal}/{common}  {f.name}#{Path(m).stem}  (version {version})")
    best = results[0]
    print(f"\nnearest: {best[3].name}#{Path(best[4]).stem}; run diff against \"{best[3]}#{Path(best[4]).stem}\" "
          f"to see what was changed. Base map values are what ECUMaster shipped for one car, not recommendations.")
    print_notes(ctx)
    return 0


# --------------------------------------------------------------------------- pins


def cmd_pins(args) -> int:
    ctx = ctx_for(args, args.file)
    if ctx.defs is None:
        die("pins needs --client DIR: resource names and which lists are pins come from the definition")
    users = output_users(ctx)
    variant = ctx.p.variant
    for kind in ("output", "input"):
        print(f"{kind}s (resource <- setting):")
        rows = sorted(users.items(), key=lambda kv: kv[0][1])
        rows = [(k, v) for k, v in rows if k[0] == kind]
        if not rows:
            print("  none")
        for (k, raw), paths in rows:
            name = resource_name(ctx, paths[0], raw)
            slot = ctx.defs.resource_slot(kind, raw)
            details = ""
            if slot:
                sp, _ = slot
                sub = [(q, x) for q, x in ctx.p.entries.items() if q.startswith(sp + "/") and x.kind == "variable"
                       and ed.strip_index(q).rsplit("/", 1)[-1] in ("pullupdn", "sensorType", "filter", "activeState")]
                details = "; ".join(f"{q.rsplit('/', 1)[-1]} {ctx.value_text(q, x.value, x.type)}" for q, x in sub)
            for n, path in enumerate(paths):
                why = ctx.inactive(path)
                label = f"{name:<24}" if n == 0 else " " * 24
                print(f"  {label} <- {path}  [{ctx.display_path(path)}]" + (f"  (unused: {why})" if why else ""))
            if details:
                print(f"  {'':<24}    {slot[0]}: {details}")
            if len([x for x in paths if not ctx.inactive(x)]) > 1 and kind == "output" and slot:
                print(f"  {'':<24}    ! used by more than one setting")
        if args.all:
            lists = [pl for pl in ctx.defs.paramlists.values() if pl.resource_type == kind and not pl.base]
            used = {raw for (k, raw) in users if k == kind}
            free = {}
            for pl in lists:
                for v, o in pl.options.items():
                    if v and v not in used and not o.status and not (o.hardware and variant and o.hardware != f"PRO{variant}"):
                        free.setdefault(v, o.name)
            print(f"  free: {', '.join(free[v] for v in sorted(free))}")
        print()
    print("Connector pin numbers are not in the project; see the PRO-8 / PRO-16 pinout documents.")
    print("note: 'unused: rule ...' marks read the <control> rules of the definition [inferred]")
    print_notes(ctx)
    return 0


# --------------------------------------------------------------------------- apply


START_TAG = re.compile(r"<!--.*?-->|<\?.*?\?>|<!\[CDATA\[.*?\]\]>|<!.*?>|"
                       r"<([A-Za-z_][\w.\-:]*)((?:\s+[^\s=/>]+\s*=\s*(?:\"[^\"]*\"|'[^']*'))*)\s*/?>", re.DOTALL)


def xml_attr(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            .replace("\n", "&#10;").replace("\t", "&#9;"))


def patch_xml(xml: bytes, edits: Dict[Tuple[int, str], str]) -> bytes:
    """Set attributes of elements given by document order (0 = root), keeping every other
    byte of the file as it was. UTF-8, else Windows-1252 as read_xml reads it (bytes that code
    page leaves undefined pass through unchanged)."""
    try:
        text, encoding = xml.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        text, encoding = xml.decode("cp1252", "surrogateescape"), "cp1252"
    spans = []
    n = -1
    wanted = {k[0] for k in edits}
    for m in START_TAG.finditer(text):
        if m.group(1) is None:
            continue
        n += 1
        if n in wanted:
            spans.append((n, m.start(), m.end()))
    pieces, last = [], 0
    for n, start, end in spans:
        tag = text[start:end]
        for (order, attr), value in edits.items():
            if order != n:
                continue
            quoted = xml_attr(value).encode(encoding, "xmlcharrefreplace").decode(encoding)
            new, count = re.subn(r'(\s%s\s*=\s*)"[^"]*"' % re.escape(attr), lambda m: f'{m.group(1)}"{quoted}"', tag)
            if count != 1:
                raise RuntimeError(f"element {n} has no single {attr} attribute")
            tag = new
        pieces += [text[last:start], tag]
        last = end
    pieces.append(text[last:])
    return "".join(pieces).encode(encoding, "surrogateescape")


def to_raw(ctx: Ctx, path: str, entry_type: str, value, it: Optional[ed.Item], ignore_limits: bool) -> str:
    """Displayed value or option -> raw text for the file, validated."""
    if it is None:
        die(f"{path}: not in the definition; cannot convert a displayed value")
    type_name = entry_type or it.type
    if type_name == "channel" or it.type == "channel":
        if not isinstance(value, str):
            die(f"{path}: give a channel id path such as 'sensors/clt'")
        if value and ctx.defs.channel(value) is None and not value.startswith("custom/"):
            die(f"{path}: channel '{value}' not in {ctx.defs.project_file.name}")
        return value
    if type_name in STRING_TYPES or it.type in STRING_TYPES:
        if not isinstance(value, str):
            die(f"{path}: give a string")
        m = re.fullmatch(r"string(\d+)", type_name)
        if m and len(value) > int(m.group(1)):
            die(f"{path}: longer than {m.group(1)} characters")
        return value
    plist = ctx.enum(type_name, it)
    if plist is not None:
        variant = ctx.p.variant
        offered = {o.value: o for o in plist.offered(variant)}
        raw = None
        if isinstance(value, bool):
            die(f"{path}: give an option text, id or number of {plist.name}")
        if isinstance(value, (int, float)) and float(value).is_integer():
            raw = int(value)
        elif isinstance(value, str):
            v = value.strip()
            hits = [o.value for o in plist.options.values() if o.name.lower() == v.lower()] or \
                [o.value for o in plist.options.values() if o.id and o.id == v]
            if not hits and ed.integer(v) is not None:
                hits = [ed.integer(v)]
            raw = hits[0] if len(hits) == 1 else None
            if len(hits) > 1:
                die(f"{path}: '{value}' matches several options of {plist.name}; give the number")
        if raw is None or raw not in offered:
            choices = ", ".join(f"{o.value}={o.name}" for o in plist.offered(variant))
            die(f"{path}: '{value}' is not an option of {plist.name} offered on PRO-{variant or '?'}: {choices}")
        allowed = parse_allowed(it.allowed)
        if allowed is not None and raw not in allowed:
            die(f"{path}: option {raw} outside the allowed {it.allowed}")
        return str(raw)
    if isinstance(value, bool):
        if it.type != "bool":
            die(f"{path}: true/false only for bool settings")
        return "1" if value else "0"
    if not isinstance(value, (int, float)):
        die(f"{path}: give a number in {it.unit or 'displayed units'}")
    if it.type == "bool":
        if value not in (0, 1):
            die(f"{path}: bool takes 0 or 1")
        return str(int(value))
    return str(raw_number(path, it, float(value), ignore_limits))


def raw_number(path: str, it: ed.Item, shown: float, ignore_limits: bool) -> int:
    """Raw integer of a displayed value: a multiple of the step, or the text show prints."""
    if not math.isfinite(shown):
        die(f"{path}: not a finite number")
    raw = it.raw_for(shown)
    if raw is None:
        step = it.multiplier / it.divider
        exact = (shown - it.offset) / step
        lo, hi = sorted({it.exact_text(math.floor(exact)), it.exact_text(math.ceil(exact))}, key=float)
        die(f"{path}: {shown} is not a multiple of the step {ed.fmt_number(step)} {it.unit}; nearest {lo} or {hi}")
    text = f"{ed.fmt_number(shown)}{' ' + it.unit if it.unit else ''}"
    if not ignore_limits and ((it.minimum is not None and raw < it.minimum) or (it.maximum is not None and raw > it.maximum)):
        die(f"{path}: {text} outside {it.range_text()} (--ignore-limits to force)")
    bounds = ed.int_type_range(it.type)
    if bounds and not bounds[0] <= raw <= bounds[1]:
        die(f"{path}: {text} is raw {raw}, outside the range of type {it.type} ({bounds[0]}..{bounds[1]})")
    return raw


def axis_raw(ctx: Ctx, path: str, axis: ed.Axis, values) -> List[int]:
    ch = ctx.defs.channel(axis.channel) if axis.channel else None
    if not isinstance(values, list) or len(values) != len(axis.values):
        die(f"{path}: axis {axis.name} needs {len(axis.values)} values (sizes cannot change)")
    out = []
    for v in values:
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            die(f"{path}: axis values must be numbers")
        if ch is None:
            if not float(v).is_integer():
                die(f"{path}: axis channel {axis.channel} unknown; give raw integers")
            out.append(int(v))
        else:
            out.append(raw_number(f"{path} axis {axis.name}", ch, float(v), True))
        if not axis.signed and out[-1] < 0:
            die(f"{path}: axis {axis.name} is unsigned; {ed.fmt_number(v)} is raw {out[-1]}")
    if any(b <= a for a, b in zip(out, out[1:])):
        print(f"warning: {path} axis {axis.name} does not rise {cite('pdf', 'guide p25')}")
    return out


def resolve_change(ctx: Ctx, change: dict) -> str:
    if "path" in change:
        path = str(change["path"]).strip()
        if ctx.p.get(path) is None and not (path.endswith("]") and ctx.p.get(path.rsplit("[", 1)[0])):
            die(f"{path}: not in the project (use show to find ids)")
        return path
    if "name" in change:
        want = str(change["name"]).strip().lower()
        hits = [p for p in ctx.p.entries if ctx.display_path(p).lower() == want]
        if len(hits) != 1:
            die(f"name '{change['name']}': {len(hits)} matches; use 'path'")
        return hits[0]
    die("each change needs 'path' (id path) or 'name' (display path)")
    return ""


def inside_encrypted(ctx: Ctx, path: str) -> bool:
    return any(path == e or path.startswith(e + "/") for e in ctx.p.encrypted)


def plan_changes(ctx: Ctx, changes: list, ignore_limits: bool) -> Dict[Tuple[int, str], str]:
    edits: Dict[Tuple[int, str], str] = {}
    for change in changes:
        if not isinstance(change, dict):
            die("each change must be an object")
        raw_path = str(change.get("path", ""))
        if raw_path and inside_encrypted(ctx, raw_path):
            die(f"{raw_path}: inside an encrypted block (injector preset); cannot change")
        if RX_FIELD.fullmatch(raw_path.strip()):
            plan_rx_field(ctx, raw_path.strip(), change, edits, ignore_limits)
            continue
        path = resolve_change(ctx, change)
        if inside_encrypted(ctx, path):
            die(f"{path}: inside an encrypted block; cannot change")
        if change.get("reason"):
            print(f"{path}: {change['reason']}")
        m = re.fullmatch(r"(.*)\[(\d+)\]", path)
        e = ctx.p.get(path)
        if e is None and m:
            arr = ctx.p.get(m.group(1))
            n = int(m.group(2))
            if arr is None or arr.items is None or not 1 <= n <= len(arr.items):
                die(f"{path}: no such array element")
            if "value" not in change:
                die(f"{path}: give 'value'")
            raw = to_raw(ctx, path, arr.type, change["value"], ctx.item(arr.path), ignore_limits)
            edits[(arr.item_orders[n - 1], "value")] = raw
            continue
        if e is None:
            die(f"{path}: not in the project (use show to find ids)")
        if e.kind == "variable":
            if "value" not in change:
                die(f"{path}: give 'value'")
            edits[(e.order, "value")] = to_raw(ctx, path, e.type, change["value"], ctx.item(path), ignore_limits)
        elif e.kind == "array" and e.items is not None:
            vals = change.get("value")
            if not isinstance(vals, list) or len(vals) != len(e.items):
                die(f"{path}: give 'value' as a list of {len(e.items)} (sizes cannot change)")
            for n, v in enumerate(vals):
                edits[(e.item_orders[n], "value")] = to_raw(ctx, f"{path}[{n + 1}]", e.type, v, ctx.item(path), ignore_limits)
        elif e.kind == "table":
            plan_table(ctx, path, e, change, edits, ignore_limits)
        else:
            die(f"{path}: a {e.kind}; change its settings one by one")
    return edits


RX_CHANNEL = r"custom/canbusReceiveFrames\[\d+\]/subFrames\[\d+\]/channels\[\d+\]"
RX_FIELD = re.compile(rf"({RX_CHANNEL})/(\w+)")
RX_STRUCT = "eCanbusReceiveChannel"
RX_FLOATS = ("factor", "offset")    # uvariable type float: written as decimal text


def plan_rx_field(ctx: Ctx, path: str, change: dict, edits: Dict[Tuple[int, str], str], ignore_limits: bool) -> None:
    """One field of a user CAN receive channel. bitCount and byteOrder are written as the stored
    bitCountMinus1 and isLittleEndian; struct fields go through to_raw (whole numbers, the min/max
    of struct eCanbusReceiveChannel unless --ignore-limits, the range of the field's type);
    factor/offset must be finite numbers, isSigned 0/1."""
    m = RX_FIELD.fullmatch(path)
    chan, field = m.group(1), m.group(2)
    if ctx.p.get(chan) is None:
        die(f"{chan}: no such receive channel in the project (emupro_can.py project lists them)")
    if set(change) - {"path", "value", "reason"} or "value" not in change:
        die(f"{path}: give 'path' and 'value' only")
    value = change["value"]
    if change.get("reason"):
        print(f"{path}: {change['reason']}")
    stored = field
    if field == "bitCount":
        stored = "bitCountMinus1"
    elif field == "byteOrder":
        if not isinstance(value, str) or value.strip().lower() not in ("big", "little"):
            die(f"{path}: give \"big\" or \"little\"")
        stored, value = "isLittleEndian", int(value.strip().lower() == "little")
    e = ctx.p.get(f"{chan}/{stored}")
    if e is None or e.kind != "variable":
        die(f"{chan}: has no stored field '{stored}'")
    if stored in RX_FLOATS:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
                or abs(value) > 3.4e38:
            die(f"{path}: give a finite number")
        text = format(Decimal(repr(float(value))), "f")
        text = text.rstrip("0").rstrip(".") if "." in text else text
        edits[(e.order, "value")] = text or "0"
        return
    if isinstance(value, bool):
        value = int(value)
    if stored == "isSigned":
        if value not in (0, 1):
            die(f"{path}: give 0 (unsigned) or 1 (signed), or true/false")
        edits[(e.order, "value")] = str(int(value))
        return
    if ctx.defs is None:
        die(f"{path}: needs --client (the field's limits come from struct {RX_STRUCT})")
    it = ctx.defs.struct_field(RX_STRUCT, stored, f"{chan}/{stored}")
    if it is None:
        die(f"{path}: '{stored}' is not a field of struct {RX_STRUCT} in {ctx.defs.project_file.name}; "
            f"edit it in the client")
    if not isinstance(value, (int, float)):
        die(f"{path}: give a whole number")
    if field == "bitCount":
        it = dataclasses.replace(it, offset=it.offset + 1)   # shown as the bit count: raw + 1
    edits[(e.order, "value")] = to_raw(ctx, path, e.type, value, it, ignore_limits)


def rx_span_warnings(ctx: Ctx, edits: Dict[Tuple[int, str], str]) -> List[str]:
    """Receive channels whose start bit plus bit count pass bit 63 after the edits (the frame is read
    as one 64-bit number [pdf: guide p47])."""
    by_order = {e.order: path for path, e in ctx.p.entries.items()}
    touched = {m.group(1) for (order, _) in edits if (m := RX_FIELD.fullmatch(by_order.get(order, "")))}
    out = []
    for chan in sorted(touched):
        def now(field: str) -> Optional[int]:
            e = ctx.p.get(f"{chan}/{field}")
            if e is None:
                return None
            return ed.integer(edits.get((e.order, "value"), e.value))
        start, minus1 = now("startBit"), now("bitCountMinus1")
        if start is not None and minus1 is not None and start + minus1 + 1 > 64:
            out.append(f"warning: {chan}: start bit {start} + {minus1 + 1} bits passes bit 63 of the 8-byte frame "
                       f"{cite('pdf', 'guide p47')}")
    return out


def plan_table(ctx: Ctx, path: str, e: ed.Entry, change: dict, edits, ignore_limits: bool) -> None:
    t = e.table
    it = ctx.item(path)
    if it is None:
        die(f"{path}: table not in the definition")
    layers, rows, cols = t.shape
    if len(t.values) != layers * rows * cols:
        die(f"{path}: the file's cell count does not match its axes; not editing")
    key = (t.v_order, "data")
    # later entries for the same table build on earlier ones instead of replacing them
    values = [int(x) for x in edits[key].split()] if key in edits else list(t.values)
    known = {"path", "name", "reason", "cells", "table", "axis"}
    if set(change) - known:
        die(f"{path}: unknown keys {sorted(set(change) - known)}")
    if "table" in change:
        grid = change["table"]
        flat = []
        if layers > 1:
            if not isinstance(grid, list) or len(grid) != layers:
                die(f"{path}: 'table' needs {layers} layers of {rows} x {cols}")
            layers_in = grid
        else:
            layers_in = [grid]
        for layer in layers_in:
            if rows == 1 and isinstance(layer, list) and layer and not isinstance(layer[0], list):
                layer = [layer]
            if not isinstance(layer, list) or len(layer) != rows or any(not isinstance(r, list) or len(r) != cols for r in layer):
                die(f"{path}: 'table' needs {rows} rows of {cols} values (FILE order, r0 first)")
            for row in layer:
                flat += row
        values = [raw_number(path, it, float(v), ignore_limits) if isinstance(v, (int, float)) and not isinstance(v, bool)
                  else die(f"{path}: table values must be numbers") for v in flat]
    cells, axes = change.get("cells") or [], change.get("axis") or {}
    if not isinstance(cells, list) or not isinstance(axes, dict):
        die(f"{path}: 'cells' must be a list and 'axis' an object")
    for cell in cells:
        if not isinstance(cell, dict) or "value" not in cell or "row" not in cell or "col" not in cell:
            die(f"{path}: each cell needs row, col (and z) and value")
        unknown = sorted(set(cell) - {"z", "row", "col", "value"})
        if unknown:
            die(f"{path}: unknown cell keys {', '.join(unknown)}; a cell takes row, col, z and value")
        z, r, c = (cell_index(path, cell, k) for k in ("z", "row", "col"))
        if not (0 <= z < layers and 0 <= r < rows and 0 <= c < cols):
            die(f"{path}: cell z{z} r{r} c{c} outside {layers}x{rows}x{cols}")
        v = cell["value"]
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            die(f"{path}: cell values must be numbers")
        values[(z * rows + r) * cols + c] = raw_number(path, it, float(v), ignore_limits)
    if values != t.values or key in edits:
        if t.v_order < 0:
            die(f"{path}: table has no <v> element")
        edits[key] = " ".join(map(str, values))
    for name, vals in axes.items():
        ax = t.axes.get(name)
        if ax is None:
            die(f"{path}: no {name} axis")
        edits[(ax.order, "data")] = " ".join(map(str, axis_raw(ctx, path, ax, vals)))


def cell_index(path: str, cell: dict, key: str) -> int:
    v = cell.get(key, 0)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not float(v).is_integer():
        die(f"{path}: cell {key} must be a whole number counted from 0, not {json.dumps(v)}")
    return int(v)


def write_output(ctx: Ctx, out: Path, xml: bytes, changed: bool) -> str:
    if OUTPUT_KINDS[out.suffix.lower()] == "xml":
        with open(out, "xb") as fh:
            fh.write(xml)
        return "plain XML"
    src = ctx.p.zipinfo
    stamp = src.date_time if (src is not None and not changed) else datetime.datetime.now().timetuple()[:6]
    info = zipfile.ZipInfo("project.emupro", date_time=stamp)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = src.create_system if src is not None else 0
    info.create_version = src.create_version if src is not None else 30
    external = src.external_attr if src is not None else 0
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(info, xml)  # zlib level 6: the stream the client writes [checked on the base maps]
    data = bytearray(buffer.getvalue())
    central = data.rfind(b"PK\x01\x02")
    if central >= 0:  # zipfile forces permission bits; the client writes 0
        data[central + 38:central + 42] = struct.pack("<I", external)
    with open(out, "xb") as fh:
        fh.write(bytes(data))
    return "zip with member project.emupro (deflated)"


def cmd_apply(args) -> int:
    ctx = ctx_for(args, args.file)
    if ctx.defs is None:
        die("apply needs --client DIR: values are converted and checked with the definition")
    out = Path(args.output)
    if out.suffix.lower() not in OUTPUT_KINDS:
        die(f"{out}: give a .emupro output (zip, as the client writes it) or .emupropart / .xml (plain XML)")
    if out.exists():  # also keeps every input safe: an input file exists
        die(f"{out}: exists; this tool never overwrites")
    try:
        spec = json.loads(Path(args.changes).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        die(f"{args.changes}: {error}")
    changes = spec.get("changes") if isinstance(spec, dict) else spec
    if not isinstance(changes, list):
        die(f"{args.changes}: needs a 'changes' list")
    if isinstance(spec, dict) and spec.get("title"):
        print(f"title: {spec['title']}")
    edits = plan_changes(ctx, changes, args.ignore_limits)
    for line in rx_span_warnings(ctx, edits):
        print(line)
    xml = patch_xml(ctx.p.xml, edits) if edits else ctx.p.xml
    try:
        root, entries, _, _ = ed.parse_project(xml, "patched project")
    except ed.ProjectError as error:
        die(f"internal: patched XML does not parse ({error})")
    kind = write_output(ctx, out, xml, bool(edits))
    new = Ctx(str(out), ed.client_of(args))
    lines = diff_lines(ctx, new, None, args.cells)
    print(f"wrote {out} ({kind}), {len(edits)} element(s) changed")
    print("\n".join(lines) if lines else "no differences")
    print("note: only the edited attributes differ from the input XML. The zip layout matches the projects the "
          "client writes (checked on the shipped base maps); whether the client verifies anything else in a project "
          "it opens is not documented")
    print_notes(ctx)
    return 0


# --------------------------------------------------------------------------- main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emupro_project.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", parents=[common], help="versions, variant, engine basics, enabled functions",
                       epilog="example: emupro_project.py info car.emupro --client ~/EMU_PRO/app")
    s.add_argument("file")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("show", parents=[common], help="settings and tables by id path, glob or substring",
                       epilog="example: emupro_project.py show car.emupro fuel/lambdaTarget/base 'engine/rpmLimiter/*' "
                              "--client DIR; 'user/*' lists the user elements (CAN frames, logic, timers)")
    s.add_argument("file")
    s.add_argument("pattern", nargs="+")
    s.add_argument("--max", type=int, default=200, help="most entries to print (default 200)")
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("explain", parents=[common], help="definition and help of a setting (needs --client)",
                       epilog="example: emupro_project.py explain fuel/rail1/type --client DIR --project car.emupro")
    s.add_argument("pattern", nargs="+")
    s.add_argument("--project", metavar="FILE", help="also print the value in this project and use its version")
    s.add_argument("--version", help="definition version (0.261.5 or 261_05); default the newest")
    s.add_argument("--channels", action="store_true", help="include log channels")
    s.add_argument("--max", type=int, default=20, help="most matches per pattern (default 20)")
    s.set_defaults(func=cmd_explain)

    s = sub.add_parser("diff", parents=[common], help="changed settings and cells in displayed units",
                       epilog="example: emupro_project.py diff mine.emupro \"BASE_MAPS/BMW S54B32 - v1.0.emupro-basemap\" "
                              "--only 'ignition/*' --client DIR")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--only", action="append", metavar="PATTERN", help="id prefix, glob or display substring; repeatable")
    s.add_argument("--cells", type=int, default=20, help="changed cells listed per table (default 20)")
    s.set_defaults(func=cmd_diff)

    s = sub.add_parser("check", parents=[common], help="contradictions with the definition; exit 1 on errors",
                       epilog="example: emupro_project.py check car.emupro --client DIR")
    s.add_argument("file")
    s.add_argument("--min-severity", choices=list(SEVERITY), help="hide less severe findings")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("origin", parents=[common], help="nearest shipped base map (needs --client)",
                       epilog="example: emupro_project.py origin car.emupro --client DIR")
    s.add_argument("file")
    s.add_argument("--top", type=int, default=5)
    s.set_defaults(func=cmd_origin)

    s = sub.add_parser("pins", parents=[common], help="inputs and outputs in use (needs --client)",
                       epilog="example: emupro_project.py pins car.emupro --client DIR --all")
    s.add_argument("file")
    s.add_argument("--all", action="store_true", help="also list free resources")
    s.set_defaults(func=cmd_pins)

    s = sub.add_parser("apply", parents=[common], help="write a NEW project from a JSON changes file",
                       epilog="example: emupro_project.py apply car.emupro changes.json -o car-new.emupro --client DIR")
    s.add_argument("file")
    s.add_argument("changes")
    s.add_argument("-o", "--output", required=True, help="new file; must not exist (.emupro writes a zip, "
                   ".emupropart or .xml plain XML)")
    s.add_argument("--ignore-limits", action="store_true", help="accept values outside the definition's min/max")
    s.add_argument("--cells", type=int, default=20)
    s.set_defaults(func=cmd_apply)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
