#!/usr/bin/env python3
"""Read, explain, compare, check, trace and edit EMU Black V3 / V2 and EMU Classic projects offline.

Subcommands
  info    FILE                    line (V3, V2, Classic), version, definition file used, engine
                                  basics, enabled strategies, user names, user functions, checksums
  show    FILE NAME...            settings and tables in displayed units with option texts; tables
                                  as grids with their axes
  explain NAME... [--project FILE | --version V]
                                  definition of a setting: display name, menu path, unit, scaling,
                                  range, default, options, the rules that enable it, wizards
  diff    A B [--only GLOB]       changed settings and table cells, in displayed units
  check   FILE                    contradictions with the definition and inside the file; exit 1
                                  when an error is found. It does not judge the tune
  origin  FILE [--maps DIR]       base maps ranked by the share of identical values
  pins    FILE [--all]            which function uses which input, output, injector, coil, switch
  apply   FILE CHANGES -o OUT     write a NEW project from a JSON changes file, print the changes
  migrate FILE.emub [--to 3.061]  V2 -> V3 report by setting name: meaning changes, gone, new

FILE is a .emub3 (V3), .emub (V2) or .emu (Classic) project: plain XML, one code path for all three.
An encrypted project (a zip holding *.crypted members, as some base maps are, including one shipped
in the 3.061 client's Base maps folder) cannot be read: the scripts say "encrypted, cannot be read",
list the members and exit 2. They never try to decrypt.

--client DIR is a client program folder holding XML/Project (EMU Black V3, V2 or EMU Classic
client; case of XML/Project is ignored). Repeat it to give several, or set EMUBLACK_CLIENT to
folders joined by the path separator. All version*_*.xml under XML/Project of all clients are
indexed and the file matching the project's version attribute is used ("3.057" ->
version3_057.xml). When that file is missing, the nearest version of the same line is used and a
note says so. Presets and old base maps carry version="1.0" or "0.000", which no definition has:
the definition whose symbol names fit best is used, and a note says it is a guess. Without any
client folder the scripts work on raw names and file values and say what they could not look up.

NAME is a symbol name (rpmLimit, veTable), a display name ("RPM limit"), a menu path
("Fueling / VE table"), a glob ('ign*', '*Bins') or a case-insensitive substring of any of them.

How a project stores data (base maps 3.057, 2.035-2.153, 1.062-1.183; see emublack_defs.py):
  * Values are file values: displayed = file / divider of the definition; a negative divider
    multiplies (divider -25: file 200 = 5000 rpm). min, max and default in the definition are
    file values too (veTable default 400 at divider 10 = 40 %).
  * offset="-100" does not enter the display: the file holds the displayed value (warmupTbl 0..57
    %, overrunFuel -100 % = full cut, written in a ubyte); min/max then bound file - offset.
  * A drop-down holds the option number; the texts are in the <paramlist> named by the
    variable's type ("paramList:pupdList") or, for a plain "paramList", named like the variable.
    The project writes only type="paramList". For a drop-down the list decides what is valid,
    not min/max, and the option text is the displayed value (no unit, no divider). One thing
    can have different numbers in different lists (Fn 1 is 20 in 'switches', 1 in
    'fuelCorrTrigger'): numbers are always decoded with the variable's own list. A bool shows as
    on/off, never scaled. A number can mean another option in another version: diff and migrate
    flag it.
  * Tables: data is hexadecimal words, minus sign for negative values; X runs fastest, so the
    first `width` words are row 0, the row of the first yBins value. show prints rows in file
    order, r0 first, and the X axis as the header. Evidence: in every base map the VE table rises
    and the lambda target falls along each row, i.e. with MAP (xBins mapBins).
  * userFunctions, userCANStream and commentData are byte blocks whose layout is not documented;
    V3 writes the functions a second time as the <userFunctions> element. They are shown, never
    edited.
  * variablesChecksum and tablesChecksum are stored values; how they are computed is not in the
    plain data, so they are not verified, and apply leaves them as stored.
  * Pins: a drop-down whose option texts name inputs or outputs ("Analog input 1 (B31)",
    "Aux 1 (5A, G21)") assigns that resource. Texts are printed as the vendor wrote them; an output
    is identified by the text before the parenthesis ("Ignition output 4"), because two lists of
    one definition can give one output different pin labels.

Changes file (apply):
  {"title": "...", "changes": [
     {"name": "rpmLimit", "value": 7000, "reason": "..."},
     {"name": "fuelingType", "value": "Alpha-N"},                 # option text or number
     {"name": "veTable", "cells": [{"row": 0, "col": 3, "value": 55.5}]},
     {"name": "ignTable", "table": [[...], ...]},                  # rows x cols, file order
     {"name": "rpmBins", "values": [750, 1000, ...]}]}             # all cells, file order
  "name" may be a display name or menu path when it names one symbol. Values are displayed
  values (units as show prints them; a setting show prints in hexadecimal takes a string such as
  "0x600", and a bare number is refused); NaN and infinities are refused, so are values outside the
  definition's range (--ignore-limits allows them inside the storage range) and option numbers
  that are not in the list. Table sizes cannot change. A setting the file lacks cannot be added.
  Text settings take a string up to the definition's length. The input is never modified and OUT
  must not exist. OUT is written in the same XML form as the input: an empty change list gives a
  byte-identical file. The checksum symbols are left as stored; whether the client checks them is
  not documented, and no file written by apply has been loaded in a client.

Exit codes: 0 ok, 1 check found errors or show/explain matched nothing, 2 bad input (also an
encrypted file), 3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts; set before emublack_defs is imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emublack_defs as ed  # noqa: E402

SEVERITY = {"error": 0, "warn": 1, "info": 2}
OUTPUT_SUFFIXES = ed.PROJECT_SUFFIXES + (".xml",)
CHECKSUMS = ("variablesChecksum", "tablesChecksum")
OPAQUE = ("userFunctions", "userCANStream", "commentData")
# Option texts that name a physical or virtual input / output. Only lists where two or more
# options match count as assignment lists.
RESOURCE_RX = re.compile(
    r"^(Analog input|Aux \d|Injector|Ignition output|HBRIDGE|H-?bridge|Switch #?\d|Knock sensor input|"
    r"Sensor input S|Stepper|EGT #?\d|CAN EGT|CAN switch|CAN SW|User switch|MUX switch|BT switch|"
    r"Latching switch|Rotary switch|CAN Analog|Digital input)", re.IGNORECASE)
OUTPUT_RX = re.compile(r"^(Aux \d|Injector|Ignition output|HBRIDGE|H-?bridge|Stepper)", re.IGNORECASE)
SHARED_OK = re.compile(r"^(ignCyl|injCyl|secInjBank|ignitionEvent|ignitionEventCranking)\d")
ENGINE = ("numCylinders", "fuelingType", "injectorsSize", "primTrigerType", "primTrigSensorType", "secTrigerType",
          "secTrigerPattern", "secTrigSensorType", "sparkDistribution", "ignOutputsMode", "coilsType", "rpmLimit",
          "oxygenSensorType", "idleValveType")
MIGRATION_NOTE = (
    "The client does the real conversion: the V3 client imports a V2 project, menu 'File > Import EMU BLACK V2\n"
    "file' as the migration guide writes it [pdf: migration p4], 'Import EMU BLACK V2 project..' in the V3\n"
    "software guide's menu table [pdf: guide3 p8]; it transfers what it can and shows importer messages to\n"
    "review [pdf: migration p3, p4]. V3 changed concepts, not only names: most correction tables mean 'no\n"
    "correction' at 0 % in V3 where V2 used 100 % [pdf: migration p8]; firing order is a table and injectors and\n"
    "coils are assigned per cylinder [pdf: migration p8, p9]; the injector dead time table gained an effective\n"
    "fuel pressure axis [pdf: migration p9].\n"
    "This report matches settings by name, plus the renames of migration-names.md section 2; any other renamed\n"
    "setting shows as one removed and one new. It writes no V3 file and does not know what the importer maps by\n"
    "meaning.")
# Words that the V2 and V3 option lists use for the same thing. A pair of texts that differs only by case,
# punctuation, '#', spacing, camelCase and these words is a rewording; anything else is a change of meaning.
OPTION_SYNONYMS = {
    "sw": "switch",            # 'CAN SW1' (V2) = 'CAN switch 1' (V3)
    "none": "off",             # 'None' / 'Disable' / 'Disabled' on the 0 option of input and trigger lists
    "disable": "off",
    "disabled": "off",
}
# --------------------------------------------------------------------------- context


class Ctx:
    """A project with its definition (or None) and the notes on how it was chosen."""

    def __init__(self, p: ed.Project, defs: Optional[ed.Defs], notes: Sequence[str] = ()):
        self.p, self.defs, self.notes = p, defs, list(notes)
        self._states: Optional[Dict[str, Tuple[str, str]]] = None

    @classmethod
    def open(cls, file_arg: str, clients: Sequence[Path], full: bool = False) -> "Ctx":
        """A project file with the definition of its version (full: the whole note on a guessed one)."""
        p = ed.open_project(file_arg)
        defs, notes = ed.defs_for(clients, p, full)
        return cls(p, defs, notes)

    def sym(self, name: str, kind: str = "") -> Optional[ed.Symbol]:
        """The definition symbol of a name; kind picks the variable or the table where a definition
        has both (V2 2_081 'dummy'); without kind the file decides (a variable if it has one)."""
        if self.defs is None:
            return None
        if not kind and name in self.p.variables:
            kind = "variable"
        return self.defs.symbol(name, kind or ("table" if name in self.p.tables else ""))

    def table_sym(self, name: str) -> Tuple[Optional[ed.Symbol], str]:
        """(symbol to scale a table's cells with, note): the fuel strategy picks AFR or lambda for
        the Classic afrTable (Defs.table_scale)."""
        s, t = self.sym(name, "table"), self.p.tables.get(name)
        if s is None or self.defs is None:
            return s, ""
        return self.defs.table_scale(s, self.p.values(), t.values if t else ())

    def states(self) -> Dict[str, Tuple[str, str]]:
        if self._states is None:
            self._states = self.defs.rule_states(self.p.values()) if self.defs else {}
        return self._states

    def label(self, name: str) -> str:
        return self.defs.menu_path(name) if self.defs else ""

    def option(self, name: str) -> Optional[str]:
        """Option text of a drop-down variable's stored number ('' when not in the list, None when
        not a drop-down)."""
        s, v = self.sym(name), self.p.raw(name)
        if s is None or not s.paramlist_name or v is None:
            return None
        return self.defs.option_text(s, v) or ""

    def value_text(self, name: str, raw: Optional[str] = None, unit: bool = True) -> str:
        v = self.p.variables.get(name)
        text = raw if raw is not None else (v.value if v else "")
        s = self.sym(name)
        if s is None:
            return text
        if s.is_text or (v is not None and v.storage == "char"):
            return repr(text)
        if s.is_struct:
            return f"struct {s.storage} (fields not stored in the project)"
        n = ed.integer(text)
        if n is None:
            return f"{text!r} (not a number)"
        return self.defs.value_text(s, n, unit)


def fmt_cell(s: Optional[ed.Symbol], v: int) -> str:
    """A table cell as displayed, with enough digits to read back to the same file value (an
    afr cell of divider 128 stored as 89 prints 0.6953, not 0.70, which apply would store as 90)."""
    if s is None:
        return str(v)
    if s.radix == 16:       # cells print in decimal; apply reads them so (file_value)
        return ed.fmt_number(s.display(v), s.decimals())
    return s.text_of(v)


def print_header(ctx: Ctx) -> None:
    d = ctx.defs
    print(f"{ctx.p.label()}: {ctx.p.line or 'line unknown'} (by {ctx.p.line_from}), version {ctx.p.version or '-'}, "
          f"definition {d.path.name if d else 'none'}")
    for n in ctx.notes:
        print(f"note: {n}")


glob_match = ed.name_match


def match_names(ctx: Ctx, patterns: Iterable[str]) -> Tuple[List[str], List[str]]:
    """(project symbols in file order, definition symbols the file lacks) matching any pattern by
    name, display name or menu path."""
    names = ctx.p.symbols()
    out: List[str] = []
    absent: List[str] = []
    for pat in patterns:
        hits = [n for n in names if n == pat]
        if not hits and ctx.defs:
            found = [s.name for s in ctx.defs.find(pat)]
            hits = [n for n in found if n in ctx.p.variables or n in ctx.p.tables]
            absent += [n for n in found if n not in hits and n not in absent]
        if not hits:
            hits = [n for n in names if glob_match(n, pat)]
        out += [h for h in hits if h not in out]
    order = {n: i for i, n in enumerate(names)}
    return sorted(out, key=lambda n: order.get(n, 0)), absent


# --------------------------------------------------------------------------- rendering


def where(ctx: Ctx, name: str) -> str:
    """'  [menu path]', '  (no menu entry ...)' or '  (not in the definition)'."""
    if ctx.defs is None:
        return ""
    if ctx.sym(name) is None:
        return "  (not in the definition)"
    lab = ctx.label(name)
    return f"  [{lab}]" if lab else "  (no menu entry in the definition)"


def axis_values(ctx: Ctx, name: str) -> Tuple[Optional[List[str]], str]:
    if not name:
        return None, ""
    t = ctx.p.tables.get(name)
    s = ctx.sym(name, "table")
    if t is None:
        return None, f"{name} (not in the file)"
    return [fmt_cell(s, v) for v in t.values], f"{name} {s.unit if s else ''}".rstrip()


def scale_text(s: ed.Symbol) -> str:
    how, k = s.scale()
    if how == "mul":
        return f"file x {ed.fmt_number(k)}"
    return f"file / {ed.fmt_number(k)}" if k != 1 else "file value"


def render_opaque(ctx: Ctx, name: str) -> List[str]:
    t = ctx.p.tables[name]
    head = f"{name}{where(ctx, name)}  {len(t.values)} bytes, layout not documented"
    if name == "commentData":
        text = bytes(v & 0xFF for v in t.values).split(b"\0", 1)[0].decode("latin-1")
        return [head, f"  as text: {text!r} (assumed: bytes up to the first zero)"]
    if name == "userFunctions":
        head += "; the <userFunctions> element (info) holds the same functions"
    return [head, "  " + " ".join(t.tokens[:48]) + (" ..." if len(t.tokens) > 48 else "")]


def misfit(ctx: Ctx, name: str) -> bool:
    """True when a table's cells do not fit the scale the fuel strategy implies (Classic afrTable,
    afrTable2: lambda cells under an AFR strategy or the reverse; Defs.table_scale)."""
    if name not in ctx.p.tables or ctx.defs is None:
        return False
    note = ctx.table_sym(name)[1]
    return "looks like" in note or "look like" in note


def second_target_pointer(ctx: Ctx, name: str) -> str:
    """'afrTable2 does not fit this scale: see show afrTable2' after afrTable, when it holds."""
    if name == "afrTable" and misfit(ctx, "afrTable2"):
        return "afrTable2 does not fit this scale: see show afrTable2"
    return ""


def render_table(ctx: Ctx, name: str) -> List[str]:
    if name in OPAQUE:
        return render_opaque(ctx, name)
    t = ctx.p.tables[name]
    s, note = ctx.table_sym(name)
    unit = s.unit if s else ""
    head = f"{name}{where(ctx, name)}  {t.width} x {t.height}" + (f", {unit}" if unit else "")
    if s is not None:
        head += f" ({scale_text(s)})"
    lines = [head] + ([f"  note: {note}"] if note else [])
    if len(t.values) != t.width * t.height:
        lines.append(f"  data holds {len(t.values)} values for {t.width} x {t.height} cells")
        return lines
    xs, xl = axis_values(ctx, s.xbins if s else "")
    ys, yl = axis_values(ctx, s.ybins if s else "")
    cells = [[fmt_cell(s, v) for v in row] for row in t.rows()]
    if xl or yl:
        lines.append(f"  X: {xl or '-'}   Y: {yl or '-'}   rows in file order (r0 = first Y value)")
    width = max([len(c) for row in cells for c in row] + [len(x) for x in (xs or [])] + [3])
    yw = max([len(y) for y in (ys or [])] + [3])
    if xs and len(xs) == t.width:
        lines.append("  " + " " * (yw + 2) + " ".join(x.rjust(width) for x in xs))
    for r, row in enumerate(cells):
        y = ys[r] if ys and len(ys) == t.height else f"r{r}"
        lines.append(f"  {y.rjust(yw)} |" + " ".join(c.rjust(width) for c in row))
    return lines


def render_var(ctx: Ctx, name: str) -> str:
    line = f"{name} = {ctx.value_text(name)}{where(ctx, name)}"
    st = ctx.states().get(name)
    if st:
        line += f"  ({st[0]} by rule {st[1]})"
    return line


def default_text(d: ed.Defs, s: ed.Symbol) -> str:
    dv = s.default_values()
    if s.kind == "table":
        return f"{s.width}x{s.height}" + (f", all {fmt_cell(s, dv[0])}" if dv and len(set(dv)) == 1 else
                                          ", default cells in the definition" if dv else "")
    if s.is_struct:
        return f"struct {s.storage}"
    if not dv:
        return "-"
    if s.paramlist_name:
        return f"{d.option_text(s, dv[0]) or '?'} ({dv[0]})"
    if s.type == "bool":
        return "on" if dv[0] else "off"
    return f"{s.text_of(dv[0])} {s.unit}".rstrip()


# --------------------------------------------------------------------------- info


def cmd_info(args) -> int:
    ctx = Ctx.open(args.file, ed.clients_of(args), full=True)
    p, d = ctx.p, ctx.defs
    print_header(ctx)
    print(f"symbols: {len(p.variables)} variables, {len(p.tables)} tables")
    print("engine:")
    for n in ENGINE:
        if n in p.variables:
            print(f"  {render_var(ctx, n) if d else n + ' = ' + p.variables[n].value}")
    cyl = p.raw("numCylinders") or 0
    fo = [p.raw(f"firingOrder{i}") for i in range(1, 9) if f"firingOrder{i}" in p.variables]
    if fo and cyl:
        sym = ctx.sym("firingOrder1")
        print("  firing order: " + ", ".join((d.option_text(sym, v) if d and sym and v is not None else None) or str(v)
                                             for v in fo[:cyl]))
    if d is not None:
        on = [n for n, v in p.variables.items() if v.int_value == 1 and ctx.sym(n) is not None
              and ctx.sym(n).type == "bool" and re.search(r"[Ee]nable|^use[A-Z]", n) and n not in ctx.states()]
        print(f"enabled strategies: {len(on)} switches named *enable* or use* are on")
        for n in on:
            print(f"  {n}{where(ctx, n)}")
    else:
        print("enabled strategies: needs --client (which settings are switches comes from the definition)")
    named = [u for u in p.user_names() if (u.get("name") or "").strip()]
    print(f"user names: {len(named)} set")
    for u in named:
        print(f"  {u.get('tag')} {u.get('id')}: {u.get('name')!r}" + (f" (default {u['default']!r})" if u.get("default") else ""))
    print_functions(ctx, ed.clients_of(args))
    for c in CHECKSUMS:
        if c in p.variables:
            v = p.raw(c)
            print(f"{c} = {p.variables[c].value}" + (f" (0x{v:04X})" if v is not None else "") +
                  ": stored, not verified (the algorithm is not in the plain data)")
    if p.duplicates:
        print(f"note: symbols written twice in the file (the first is used): {', '.join(p.duplicates[:10])}")
    return 0


def channel_names(ctx: Ctx, clients: Sequence[Path]) -> Tuple[Dict[int, str], str]:
    """({guid: 'name (userName)'}, Log definition file name) from the Log definition of the
    project's own version (of its Project definition when the version is a placeholder). The
    guids change between versions (analogIn4 is 4 in 3_000, 6 in 3_061)."""
    version = ctx.p.version if ed.version_key(ctx.p.version) else (ctx.defs.version if ctx.defs else "")
    if not clients or not version:
        return {}, ""
    try:
        ld, notes = ed.log_defs_for(clients, version, None, str(ctx.p.path))
    except ed.DefsError:
        return {}, ""
    if ld is None or notes:     # only the exact version's Log definition: guids are not stable
        return {}, ""
    out = {}
    for ch in ld.channels:
        g = ed.integer(ch.attrs.get("guid"))
        if g is not None:
            out.setdefault(g, ch.name + (f" ({ch.user_name})" if ch.user_name else ""))
    return out, ld.path.name


def print_functions(ctx: Ctx, clients: Sequence[Path]) -> None:
    p = ctx.p
    funcs, ops, attrs = p.user_functions()
    if not funcs:
        return
    used = [f for f in funcs if (ed.integer(f.get("numOps")) or 0) > 0 or (f.get("name") or "").strip()]
    print(f"user functions (<userFunctions{' ver=' + attrs['ver'] if attrs.get('ver') else ''}>): {len(used)} of "
          f"{len(funcs)} in use")
    by_id = {ed.integer(o.get("id")): o for o in ops}
    names, logdef = channel_names(ctx, clients)
    for f in used:
        start, count = ed.integer(f.get("opStartIdx")) or 0, ed.integer(f.get("numOps")) or 0
        print(f"  Fn {(ed.integer(f.get('id')) or 0) + 1} {f.get('name', '')!r}: output {f.get('output')}, action "
              f"{f.get('action')}, value {f.get('value')}, invert {f.get('invert')}, operators {start}..{start + count - 1}")
        for i in range(start, start + count):
            o = by_id.get(i)
            if o is not None:
                idx = ed.integer(o.get("channelIdx"))
                name = f" = {names[idx]} [assumed]" if idx in names else ""
                print(f"    op {i}: operator {o.get('operator')}, channelIdx {o.get('channelIdx')}{name}, value "
                      f"{o.get('value')}, timeOn {o.get('timeOn')}, timeOff {o.get('timeOff')}, flags {o.get('flags')}, "
                      f"orGroup {o.get('orGroup')}")
    if names:
        print(f"  note: channel names [assumed]: channelIdx read as the guid of a channel in {logdef} (the Log "
              f"definition of this version); on the Audi R32 3.057 base map this gives RPM for a 3900 threshold, PPS "
              f"for 100 and a CAN switch for 'Launch', while the 'channel' attribute gives ECU temperature for 3900. "
              f"Not documented; whether value is raw or displayed is not known")
    else:
        print("  note: channelIdx left as numbers: the Log definition of this exact version is not in the client "
              "folders (channel ids change between versions)")
    print("  note: the numbers of output, action and operator type are stored as shown; their meaning is not in the "
          "definition files")


# --------------------------------------------------------------------------- show


def cmd_show(args) -> int:
    ctx = Ctx.open(args.file, ed.clients_of(args))
    print_header(ctx)
    names, absent = match_names(ctx, args.names)
    if not names and not absent:
        print(f"no symbol matches {' '.join(args.names)}")
        return 1
    for n, name in enumerate(names):
        if n >= args.max:
            print(f"... {len(names) - args.max} more not shown (--max {args.max}); narrow the pattern")
            break
        print("\n".join(render_table(ctx, name)) if name in ctx.p.tables else render_var(ctx, name))
        ptr = second_target_pointer(ctx, name)
        if ptr and "afrTable2" not in names[:args.max]:
            print(ptr)
    for name in absent[:args.max]:
        s = ctx.sym(name)
        print(f"{name}: not in the file; definition default {default_text(ctx.defs, s)}{where(ctx, name)}")
    return 0


# --------------------------------------------------------------------------- explain


def storage_text(s: ed.Symbol) -> str:
    if s.bits:
        return f"{s.storage} ({s.bits}-bit field of a {s.base}: 0..{(1 << s.bits) - 1})"
    rng = ed.STORAGE_RANGE.get(s.base)
    return s.storage + (f" ({rng[0]}..{rng[1]})" if rng else "")


def symbol_lines(d: ed.Defs, s: ed.Symbol, prefix: str = "  ") -> List[str]:
    out = [f"{prefix}storage: {storage_text(s)}; type {s.type or 'table'}"]
    if s.is_struct:
        fields = d.structs.get(s.storage, [])
        out.append(f"{prefix}struct {s.storage}: " + ", ".join(f"{f.name} {f.storage} {f.unit}".strip() for f in fields))
        out.append(f"{prefix}the project file stores value=\"0\" only; the fields are not in it")
    if s.name in OPAQUE:
        out.append(f"{prefix}a byte block whose layout is not documented; the scripts show it and never edit it")
    elif s.kind == "table":
        out.append(f"{prefix}size: {s.width} x {s.height}; X axis {s.xbins or '-'}, Y axis {s.ybins or '-'}"
                   + ("; an axis table" if s.is_bins else "") + (f"; log channel {s.logdep}" if s.logdep else ""))
    plain = not s.paramlist_name and s.type != "bool" and not s.is_text and not s.is_struct
    if plain:
        scale = f"displayed = {scale_text(s)}"
        if s.divider < 0:
            scale += f" (divider {ed.fmt_number(s.divider)}: a negative divider multiplies)"
        if s.divider == 0:
            scale += " (divider 0 in the definition, read as 1)"
        out.append(f"{prefix}unit: {s.unit or '-'}; {scale}" + (f"; prec {s.prec}" if s.prec is not None else "")
                   + ("; shown in hexadecimal (radix 16)" if s.radix == 16 else ""))
        if s.divider < 0 and s.unit.endswith("-1"):
            out.append(f"{prefix}note: unit {s.unit} names an inverse; whether file x {ed.fmt_number(-s.divider)} is "
                       f"the right reading is not settled by any file")
        if s.offset:
            out.append(f"{prefix}offset {ed.fmt_number(s.offset)}: the file holds the displayed value; min/max bound "
                       f"file - offset (inferred from base maps, not documented)")
        fr = s.file_range()
        if fr:
            out.append(f"{prefix}range: {s.text_of(fr[0])} .. {s.text_of(fr[1])} {s.unit}".rstrip()
                       + f"  (definition min {ed.fmt_number(s.minimum) if s.minimum is not None else '-'}, "
                         f"max {ed.fmt_number(s.maximum) if s.maximum is not None else '-'}, file values)")
            if s.bounds_uncertain():
                out.append(f"{prefix}{s.bounds_uncertain()}")
    elif s.type == "bool":
        out.append(f"{prefix}a switch: off (0) / on (1)" + (
            f"; divider {ed.fmt_number(s.divider)} and max {ed.fmt_number(s.maximum)} of the definition do not apply"
            if s.divider not in (0, 1) else ""))
    if s.default_values() and s.name not in OPAQUE:
        dv = s.default_values()
        if s.kind == "table" and len(set(dv)) > 1:
            out.append(f"{prefix}default: " + " ".join(fmt_cell(s, v) for v in dv[:max(s.width, 1)])
                       + (" ... (row 0)" if len(dv) > s.width else ""))
        else:
            out.append(f"{prefix}default: {default_text(d, s)}")
    if s.paramlist_name:
        pl = d.paramlist_of(s)
        if pl is None:
            out.append(f"{prefix}options: list {s.paramlist_name} not found in the definition")
        else:
            out.append(f"{prefix}options (paramlist {pl.name}; the text is the displayed value):")
            for o in pl.options:
                out.append(f"{prefix}  {o.value} = {o.name}" + (f" (initMask {o.init_mask})" if o.init_mask else ""))
            top = max(pl.values(), default=0)
            if s.maximum is not None and top > s.maximum:
                out.append(f"{prefix}note: the definition's max {ed.fmt_number(s.maximum)} is below option {top}; the "
                           f"list decides what is valid")
            if s.unit:
                out.append(f"{prefix}note: the symbol declares unit {s.unit!r}; the stored value is the option number")
            for owner, attrs, items in d.descriptions:
                if owner == pl.name:
                    out.append(f"{prefix}<description> after this list: "
                               + ", ".join(f"{k}={v!r}" for k, v in attrs.items()) + "; "
                               + ", ".join(f"{a} = {b}" for a, b in items) + " (what it applies to is not documented)")
    if s.init_mask:
        out.append(f"{prefix}initMask {s.init_mask}: meaning not documented in the definition")
    return out


def explain_symbol(d: ed.Defs, s: ed.Symbol, ctx: Optional[Ctx]) -> List[str]:
    out = [f"{s.name}  ({s.kind}, {d.path.name})"]
    refs = d.refs_of(s.name)
    for r in refs:
        out.append(f"  shown as: {r.name!r} in {r.menu}" + (f" (initMask {r.init_mask})" if r.init_mask else ""))
    if not refs:
        out.append("  shown as: no menu entry in the definition")
    if s.desc:
        out.append(f"  desc: {s.desc!r}")
    out += symbol_lines(d, s)
    for alt in d.alternates.get(s.name, []):
        out.append(f"  defined again inside the menu tree, differing in {', '.join(d.duplicates[s.name]) or 'nothing'}; "
                   f"this reader uses the <memorymap> definition above. The other one:")
        out += symbol_lines(d, alt, "    ")
    rules = d.rules_for(s.name)
    if rules:
        out.append("  rules of its paramblock (applied in file order, the last that holds wins: inferred):")
        out += [f"    {r.text()}" for r in rules]
    if any(r.action == "control" for r in rules):
        out.append("  note: what action=\"control\" does is not documented")
    for w in d.wizards_for(s.name):
        out.append(f"  wizard: {w.name!r} ({w.window}) in {' / '.join(w.path)}")
    if ctx is not None:
        if s.name in ctx.p.variables:
            out.append(f"  value in {ctx.p.label()}: {ctx.value_text(s.name)}")
            st = ctx.states().get(s.name)
            if st:
                out.append(f"    {st[0]} by rule {st[1]}")
        elif s.name in ctx.p.tables:
            out += ["  " + x for x in render_table(ctx, s.name)]
        else:
            out.append(f"  not in {ctx.p.label()}")
    return out


def explain_list(d: ed.Defs, pl: ed.Paramlist) -> List[str]:
    """A <paramlist> name given to explain: its options and the settings that use it."""
    users = [s.name for s in d.symbols.values() if s.paramlist_name == pl.name]
    out = [f"{pl.name}  (option list, not a setting; {d.path.name})"]
    out.append(f"  list used by: {', '.join(users) if users else 'no setting of this definition'}")
    out.append("  options (the stored number, then the text):")
    out += [f"    {o.value} = {o.name}" for o in pl.options]
    if users:
        out.append(f"  explain {users[0]} for the setting itself (menu path, default, rules)")
    return out


def cmd_explain(args) -> int:
    files = [n for n in args.names if Path(n).expanduser().is_file()
             and (Path(n).suffix.lower() in (".emub3", ".emub", ".emu") or "/" in n or "\\" in n)]
    if files:
        ed.die(f"{files[0]}: a file; explain takes setting names; give the project with --project FILE")
    clients = ed.clients_of(args, "explain reads the definition files")
    ctx = None
    if args.project:
        ctx = Ctx.open(args.project, clients)
        defs, notes = ctx.defs, ctx.notes
    else:
        version = args.version
        if not version:
            versions = ed.list_versions(clients, line=args.line or "V3") or ed.list_versions(clients)
            if not versions:
                ed.die("no definition files in the client folders")
            version = versions[-1]
        _, path, notes = ed.pick_definition(clients, version, None, ed.LINE_SUFFIX.get(args.line or "", ""))
        defs = ed.load_definition(path)
    for n in notes:
        print(f"note: {n}")
    found = 0
    for name in args.names:
        hits = defs.find(name)
        if name in defs.paramlists and not any(h.name == name for h in hits):
            found += 1
            print("\n".join(explain_list(defs, defs.paramlists[name])))
            if not hits:
                continue
            print(f"settings whose name or menu entry contains {name!r}:")
        if not hits:
            print(f"{name}: no symbol, display name, menu path or option list matches in {defs.path.name}")
            continue
        for s in hits[:args.max]:
            found += 1
            print("\n".join(explain_symbol(defs, s, ctx)))
        if len(hits) > args.max:
            print(f"... {len(hits) - args.max} more matches for {name!r} (--max {args.max})")
    return 0 if found else 1


# --------------------------------------------------------------------------- diff


def table_diff(a: Ctx, b: Ctx, name: str, limit: int) -> List[str]:
    ta, tb = a.p.tables[name], b.p.tables[name]
    sa, sb = a.table_sym(name)[0], b.table_sym(name)[0]
    if (ta.width, ta.height) != (tb.width, tb.height) or len(ta.values) != len(tb.values):
        return [f"{name}: size {ta.width} x {ta.height} -> {tb.width} x {tb.height} (cells not compared)"]
    if name in OPAQUE:
        n = sum(1 for x, y in zip(ta.values, tb.values) if x != y)
        return [f"{name}: {n} of {len(ta.values)} bytes differ (layout not documented)"] if n else []
    diffs = [(i, x, y) for i, (x, y) in enumerate(zip(ta.values, tb.values)) if x != y or fmt_cell(sa, x) != fmt_cell(sb, y)]
    if not diffs:
        return []
    w = max(ta.width, 1)
    same_file = sum(1 for _, x, y in diffs if x == y)
    ua, ub = (sa.unit if sa else ""), (sb.unit if sb else "")
    unit = ua if ua == ub else f"{ua or '-'} -> {ub or '-'}"
    out = [f"{name}{where(a, name)}: {len(diffs)} of {len(ta.values)} cells differ" + (f", {unit}" if unit else "")
           + (f" ({same_file} only by the scaling of the two definitions)" if same_file else "")]
    # one line per repeated change ('0 -> 100 in 16 cells: r0 c0 .. r0 c15') when changes repeat
    pairs: Dict[Tuple[str, str], List[int]] = {}
    for i, x, y in diffs:
        pairs.setdefault((fmt_cell(sa, x), fmt_cell(sb, y)), []).append(i)
    if len(pairs) * 3 <= len(diffs):
        for (x, y), cells in list(pairs.items())[:limit]:
            where_ = ", ".join(f"r{i // w} c{i % w}" for i in cells[:6]) + (" ..." if len(cells) > 6 else "")
            out.append(f"  {x} -> {y} in {len(cells)} cell(s): {where_}")
        if len(pairs) > limit:
            out.append(f"  ... {len(pairs) - limit} more distinct changes (--cells)")
        return out
    for i, x, y in diffs[:limit]:
        out.append(f"  r{i // w} c{i % w}: {fmt_cell(sa, x)} -> {fmt_cell(sb, y)}")
    if len(diffs) > limit:
        out.append(f"  ... {len(diffs) - limit} more (--cells)")
    return out


def option_meaning(a: Ctx, b: Ctx, n: str) -> str:
    """'(same number, other text)' when a drop-down keeps its number but the two definitions name
    it differently; '(number not in the list of ...)' when B's list lacks it."""
    if not (a.defs and b.defs) or a.defs.path == b.defs.path:
        return ""
    va, vb = a.p.raw(n), b.p.raw(n)
    ta, tb = a.option(n), b.option(n)
    if va is None or va != vb or ta is None or tb is None:
        return ""
    if not tb:
        return f"  (number {va} is not in the list of {b.defs.path.name})"
    return "  (same number, other text)" if ta != tb else ""


def diff_lines(a: Ctx, b: Ctx, only: Optional[List[str]], cells: int, missing: bool = True) -> List[str]:
    def wanted(n: str) -> bool:
        if not only:
            return True
        texts = [n, a.label(n), b.label(n)]
        return any(glob_match(t, pat) for pat in only for t in texts if t)

    meaning, out, one_side = [], [], []
    for n in dict.fromkeys(a.p.symbols() + b.p.symbols()):
        if not wanted(n) or n in CHECKSUMS:
            continue
        in_a = n in a.p.variables or n in a.p.tables
        in_b = n in b.p.variables or n in b.p.tables
        if not in_a or not in_b:
            one_side.append(f"{n}: only in {'A' if in_a else 'B'}")
        elif n in a.p.tables and n in b.p.tables:
            out += table_diff(a, b, n, cells)
        elif n in a.p.variables and n in b.p.variables:
            ta, tb = a.value_text(n), b.value_text(n)
            flag = option_meaning(a, b, n)
            if flag:
                meaning.append(f"{n}: {ta} -> {tb}{flag}{where(a, n)}")
            elif a.p.variables[n].value != b.p.variables[n].value or ta != tb:
                out.append(f"{n}: {ta} -> {tb}{where(a, n)}")
        else:
            out.append(f"{n}: a variable in one file and a table in the other")
    if meaning:
        meaning.insert(0, f"drop-downs whose stored number names another option in B's definition: {len(meaning)}")
    if one_side and not missing:
        one_side = [f"{len(one_side)} names are in one file only (--missing lists them)"]
    return meaning + out + one_side


def cmd_diff(args) -> int:
    clients = ed.clients_of(args)
    a, b = Ctx.open(args.a, clients), Ctx.open(args.b, clients)
    print("A is the first file, B the second; each line reads 'A value -> B value'")
    for tag, c in (("A", a), ("B", b)):
        print(f"{tag} = {c.p.label()} ({c.p.line or '?'} {c.p.version}, {c.defs.path.name if c.defs else 'no definition'})")
        for n in c.notes:
            print(f"note ({tag}): {n}")
    if a.p.line and b.p.line and a.p.line != b.p.line:
        print(f"warning: A is {a.p.line} and B is {b.p.line}: a name in both may mean different things (V2 and V3 "
              f"share about half of their names, and scaling changed); for V2 -> V3 use migrate")
    elif a.defs and b.defs and a.defs.path != b.defs.path:
        print("note: A and B use different definition files; each side is shown with its own")
    lines = diff_lines(a, b, args.only, args.cells, args.missing)
    print("\n".join(lines) if lines else "no differences" + (" in the selected names" if args.only else ""))
    return 0


# --------------------------------------------------------------------------- pins


@dataclass
class Use:
    name: str
    value: int
    text: str
    key: str
    output: bool


def resource_key(text: str) -> str:
    """'Ignition output 4 (15A, B14)' -> 'Ignition output 4': the identity without the pin label,
    which two lists of one definition may give differently."""
    return re.sub(r"\s*\(.*$", "", " ".join(text.split())).strip()


def is_resource_list(pl: Optional[ed.Paramlist]) -> bool:
    if pl is None or re.search(r"axis|var$|operator", pl.name, re.IGNORECASE):
        return False
    return sum(1 for o in pl.options if RESOURCE_RX.match(o.name)) >= 2


def label_variants(d: ed.Defs) -> Dict[str, List[Tuple[str, str]]]:
    """{identity: [(text, list name)]} where the definition's lists write one input or output with
    different texts (pin labels that disagree)."""
    seen: Dict[str, Dict[str, str]] = defaultdict(dict)
    for pl in d.paramlists.values():
        if not is_resource_list(pl):
            continue
        for o in pl.options:
            if RESOURCE_RX.match(o.name):
                seen[resource_key(o.name).lower()].setdefault(" ".join(o.name.split()), pl.name)
    return {k: sorted(v.items()) for k, v in seen.items() if len(v) > 1}


def resource_uses(ctx: Ctx) -> List[Use]:
    out = []
    d = ctx.defs
    if d is None:
        return out
    for name, v in ctx.p.variables.items():
        s = ctx.sym(name)
        if s is None or not s.paramlist_name or v.int_value is None:
            continue
        pl = d.paramlist_of(s)
        if not is_resource_list(pl):
            continue
        text = pl.text(v.int_value)
        if text is None or not RESOURCE_RX.match(text):
            continue
        out.append(Use(name, v.int_value, text, resource_key(text), bool(OUTPUT_RX.match(text))))
    return out


def pin_conflicts(ctx: Ctx, uses: List[Use]) -> List[Tuple[str, str, List[Use]]]:
    """(severity, resource, uses) for an input or output assigned more than once in settings no
    rule disables, grouped by decoded identity. An output or an analog input used twice is a
    warning; a coil or injector shared by cylinders only is info (wasted spark, paired
    injectors); switches may be shared."""
    groups: Dict[str, List[Use]] = defaultdict(list)
    for u in uses:
        if not ctx.states().get(u.name):
            groups[u.key.lower()].append(u)
    out = []
    for us in groups.values():
        if len(us) < 2:
            continue
        if all(SHARED_OK.match(u.name) for u in us):
            out.append(("info", us[0].key, us))
        elif any(u.output for u in us) or re.match(r"analog input #?\d", us[0].key, re.IGNORECASE):
            out.append(("warn", us[0].key, us))
    return out


def cmd_pins(args) -> int:
    ctx = Ctx.open(args.file, ed.clients_of(args, "pins reads the option lists of the definition"))
    print_header(ctx)
    uses = resource_uses(ctx)
    print(f"{len(uses)} assignments to inputs and outputs (option texts as the definition writes them):")
    hidden = 0
    for u in sorted(uses, key=lambda u: (not u.output, u.key, u.name)):
        st = ctx.states().get(u.name)
        if st and not args.all:
            hidden += 1
            continue
        print(f"  {u.text:<34} <- {u.name}{where(ctx, u.name)}" + (f"  ({st[0]} by rule)" if st else ""))
    if hidden:
        print(f"  ({hidden} more in settings a rule disables or grays out; --all lists them)")
    for sev, key, us in pin_conflicts(ctx, uses):
        print(f"{sev}: {key} is assigned {len(us)} times: " + ", ".join(f"{u.name} ({u.text})" for u in us))
    variants = label_variants(ctx.defs)
    for key in sorted({u.key.lower() for u in uses} & set(variants)):
        print(f"note: the vendor's texts disagree for {key}: " + "; ".join(f"{t!r} in {n}" for t, n in variants[key]))
    funcs, _, _ = ctx.p.user_functions()
    outs = [f for f in funcs if (ed.integer(f.get("output")) or 0) and (ed.integer(f.get("numOps")) or 0)]
    if outs:
        print("user functions with an output number set (the number-to-output table is not in the definition "
              "files): " + ", ".join(f"Fn {(ed.integer(f.get('id')) or 0) + 1} output {f.get('output')}" for f in outs))
    return 0


# --------------------------------------------------------------------------- check


@dataclass
class Finding:
    severity: str
    name: str
    text: str


def check_findings(ctx: Ctx) -> Tuple[List[Finding], List[str]]:
    f: List[Finding] = []
    summary: List[str] = []
    p, d = ctx.p, ctx.defs
    for n in p.duplicates:
        f.append(Finding("warn", n, "written twice in the file; this reader uses the first"))
    for c in CHECKSUMS:
        if c in p.variables:
            f.append(Finding("info", c, f"stored {p.variables[c].value}; not verified (algorithm not in the plain data)"))
    for n, t in p.tables.items():
        if len(t.values) != t.width * t.height:
            f.append(Finding("error", n, f"data holds {len(t.values)} values for {t.width} x {t.height} cells"))
    if d is None:
        f.append(Finding("info", "-", "no client folder: only the file itself is checked"))
        for n, v in p.variables.items():
            if v.storage != "char" and v.type != "struct" and v.int_value is None:
                f.append(Finding("error", n, f"value {v.value!r} is not an integer"))
        return f, summary
    unknown = [n for n in p.variables if d.symbol(n, "variable") is None]
    unknown += [n for n in p.tables if d.symbol(n, "table") is None and n not in unknown]
    if unknown:
        f.append(Finding("warn", ", ".join(unknown[:8]) + (" ..." if len(unknown) > 8 else ""),
                         f"{len(unknown)} symbols of the file are not in {d.path.name}; not checked"))
    missing = [n for n, s in d.symbols.items() if n not in p.variables and n not in p.tables
               and not s.is_text and not s.is_struct]
    if missing:
        f.append(Finding("info", ", ".join(missing[:6]) + (" ..." if len(missing) > 6 else ""),
                         f"{len(missing)} symbols of {d.path.name} are not in the file"))
    list_max_bad = []
    uncertain: List[str] = []
    for n, v in p.variables.items():
        s = d.symbol(n, "variable") or d.symbol(n)
        if s is None:
            continue
        if s.kind != "variable":
            f.append(Finding("error", n, "a variable in the file but a table in the definition"))
            continue
        if s.is_struct or s.is_text:
            if s.is_text and v.storage != "char":
                f.append(Finding("warn", n, f"storage {v.storage!r} in the file, {s.storage!r} in the definition"))
            continue
        if v.storage != s.base:
            f.append(Finding("warn", n, f"storage {v.storage!r} in the file, {s.storage!r} in the definition"))
        val = v.int_value
        if val is None:
            f.append(Finding("error", n, f"value {v.value!r} is not an integer"))
            continue
        st = ctx.states().get(n)
        sev = "warn"
        tail = f" (setting {st[0]} by rule)" if st else ""
        if s.paramlist_name:
            pl = d.paramlist_of(s)
            if pl is not None and val not in pl.values():
                f.append(Finding(sev, n, f"{val} is not an option of {pl.name}{tail}"))
            if pl is not None and s.maximum is not None and max(pl.values(), default=0) > s.maximum:
                list_max_bad.append(n)
            continue
        if s.type == "bool":
            if val not in (0, 1):
                f.append(Finding(sev, n, f"a switch holds {val}{tail}"))
            continue
        fr = s.file_range()
        if s.bounds_uncertain():
            uncertain.append((n, s.bounds_uncertain()))
        if fr and not fr[0] <= val <= fr[1]:
            u = f" {s.unit}" if s.unit else ""
            f.append(Finding(sev, n, f"{s.text_of(val)}{u} is outside {s.text_of(fr[0])} .. {s.text_of(fr[1])}{u} of "
                                     f"the definition{tail}"))
    if list_max_bad:
        summary.append(f"{d.path.name} declares a max below the highest option of {len(list_max_bad)} drop-downs "
                       f"(e.g. {', '.join(list_max_bad[:4])}); the option lists were used, not max")
    for n, t in p.tables.items():
        s = d.symbol(n, "table") or d.symbol(n)
        if s is None or len(t.values) != t.width * t.height:
            continue
        if s.kind != "table":
            f.append(Finding("error", n, "a table in the file but a variable in the definition"))
            continue
        if (t.width, t.height) != (s.width, max(s.height, 1)):
            f.append(Finding("error", n, f"size {t.width} x {t.height} in the file, {s.width} x {s.height} in the "
                                         f"definition"))
        if t.storage != s.base:
            f.append(Finding("warn", n, f"storage {t.storage!r} in the file, {s.storage!r} in the definition"))
        if s.bounds_uncertain():
            uncertain.append((n, s.bounds_uncertain()))
        shown_s, note = ctx.table_sym(n)
        if misfit(ctx, n):
            dv = s.default_values()
            if n == "afrTable2" and dv and list(t.values) == dv:
                f.append(Finding("info", n, f"afrTable2 holds the definition default ({dv[0]} = AFR "
                                            f"{dv[0] / 10:g} on the AFR scale); under this fuel strategy it would "
                                            f"read as lambda {dv[0] / 100:g}: rewrite it before table 2 is used"))
            else:
                f.append(Finding("warn", n, note.split(": ", 1)[1]))
        fr = s.file_range()
        if fr:
            bad = [(i, v) for i, v in enumerate(t.values) if not fr[0] <= v <= fr[1]]
            if bad:
                i, v = bad[0]
                w = max(t.width, 1)
                f.append(Finding("warn", n, f"{len(bad)} cells outside {fmt_cell(shown_s, fr[0])} .. "
                                             f"{fmt_cell(shown_s, fr[1])} {shown_s.unit}; first r{i // w} c{i % w} = "
                                             f"{fmt_cell(shown_s, v)}".rstrip()))
        if (d.line == "V3" and s.offset == -100 and not s.is_bins and len(t.values) > 1
                and set(t.values) == {100}):
            f.append(Finding("warn", n, f"every cell is 100{' ' + s.unit if s.unit else ''}: in V3 this table is "
                                        f"0-based (offset -100, 0 = no correction), so 100 adds 100 %; 100 was 'no "
                                        f"correction' in V2 [pdf: migration p8]"))
        if s.is_bins and n not in OPAQUE and len(t.values) > 1 and len(set(t.values)) > 1:
            vals = t.values
            if any(b < a for a, b in zip(vals, vals[1:])):
                f.append(Finding("warn", n, "axis falls somewhere: " + " ".join(fmt_cell(s, v) for v in vals)))
            elif any(b == a for a, b in zip(vals, vals[1:])):
                f.append(Finding("info", n, "axis repeats a value: " + " ".join(fmt_cell(s, v) for v in vals)))
    if uncertain:
        summary.append(f"{len(uncertain)} setting(s) whose min/max can be read two ways, checked against the wider "
                       f"range: {', '.join(n for n, _ in uncertain)}; e.g. {uncertain[0][0]}: {uncertain[0][1]}")
    values = p.values()
    for b in d.blocks:
        for r in b.rules:
            if r.action == "veto" and d.rule_holds(r, values):
                f.append(Finding("warn", b.params.get(r.arg1, r.arg1),
                                 f"veto rule {r.text()} holds; the client is set to refuse this combination (inferred)"))
    for sev, key, us in pin_conflicts(ctx, resource_uses(ctx)):
        f.append(Finding(sev, key, f"assigned {len(us)} times: " + ", ".join(u.name for u in us)))
    check_cylinders(ctx, f)
    check_rev_limits(ctx, f)
    return f, summary


def check_rev_limits(ctx: Ctx, f: List[Finding]) -> None:
    """V2 and Classic: revLimit (Ignition / Soft Rev Limiter, divider 1, rpm) at or above rpmLimit (Fueling
    / Fuel cut, divider 1, rpm) in version2_175.xml and version1_227.xml; the red flag of
    references/tuning-workflow-red-flags.md ('V2 .emub and Classic .emu')."""
    d, p = ctx.defs, ctx.p
    if d is None or (d.line or p.line) not in ("V2", "Classic"):
        return
    soft, hard = d.symbol("revLimit", "variable"), d.symbol("rpmLimit", "variable")
    sv, hv = p.raw("revLimit"), p.raw("rpmLimit")
    if soft is None or hard is None or sv is None or hv is None or soft.display(sv) < hard.display(hv):
        return
    on = p.raw("enableSoftRevLimiter")
    if on is not None and not on:
        f.append(Finding("info", "revLimit", f"the soft rev limiter is off (enableSoftRevLimiter off): only the "
                                             f"rpmLimit fuel cut {shown(hard, hv)} limits RPM"))
        return
    state = "" if on is None else " (enableSoftRevLimiter on)"
    f.append(Finding("warn", "revLimit", f"soft rev limiter revLimit {shown(soft, sv)} is at or above rpmLimit "
                                         f"{shown(hard, hv)}{state}: only the rpmLimit fuel cut limits RPM"))


def check_cylinders(ctx: Ctx, f: List[Finding]) -> None:
    p = ctx.p
    cyl = p.raw("numCylinders")
    if not cyl:
        return
    fo = [p.raw(f"firingOrder{i}") for i in range(1, cyl + 1)]
    if all(v is not None for v in fo):
        if any(c > 1 for v, c in Counter(fo).items() if v) or any(not v for v in fo):
            f.append(Finding("warn", "firingOrder", f"firing order for {cyl} cylinders is "
                             + ", ".join(str(v) for v in fo) + ": a cylinder is repeated or None"))
        if any(v and v > cyl for v in fo):
            f.append(Finding("warn", "firingOrder", f"names a cylinder above numCylinders {cyl}"))
    for prefix, what in (("ignCyl", "ignition output"), ("injCyl", "injector")):
        vals = [p.raw(f"{prefix}{i}") for i in range(1, cyl + 1)]
        if all(v is not None for v in vals):
            none = [i + 1 for i, v in enumerate(vals) if v == 0]
            if none and len(none) < cyl:
                f.append(Finding("warn", f"{prefix}{none[0]}", f"cylinder(s) {', '.join(map(str, none))} of {cyl} have "
                                 f"no {what} while others have one"))


def cmd_check(args) -> int:
    ctx = Ctx.open(args.file, ed.clients_of(args))
    print_header(ctx)
    findings, summary = check_findings(ctx)
    findings.sort(key=lambda x: SEVERITY[x.severity])
    for x in findings:
        print(f"{x.severity}: {x.name}: {x.text}" + (where(ctx, x.name) if ctx.defs and x.name in ctx.defs.symbols else ""))
    for s in summary:
        print(f"note: {s}")
    counts = Counter(x.severity for x in findings)
    print(f"{counts['error']} errors, {counts['warn']} warnings, {counts['info']} notes. check finds contradictions "
          f"with the definition and inside the file; it does not judge the tune")
    return 1 if counts["error"] else 0


# --------------------------------------------------------------------------- origin


def candidate_maps(args, clients: Sequence[Path]) -> List[Path]:
    out: List[Path] = []
    for m in args.maps or []:
        out += ed.project_files(m)
    for c in clients:
        bm = ed.ci_child(c, "Base maps")
        if bm is not None and bm.is_dir():
            out += ed.project_files(bm)
    return list(dict.fromkeys(out))


def flat(p: ed.Project) -> Dict[Tuple[str, int], str]:
    out: Dict[Tuple[str, int], str] = {(n, -1): v.value for n, v in p.variables.items() if n not in CHECKSUMS}
    for n, t in p.tables.items():
        for i, x in enumerate(t.values):
            out[(n, i)] = str(x)
    return out


def cmd_origin(args) -> int:
    clients = ed.clients_of(args)
    me = ed.open_project(args.file)
    mine = flat(me)
    maps = candidate_maps(args, clients)
    if not maps:
        ed.die("no base maps: give --maps DIR (a folder of .emub3/.emub/.emu) or a --client whose 'Base maps' "
               "folder has some")
    ranked, skipped = [], []
    groups: Dict[str, List[Path]] = {}       # one entry per content: the same map in --maps and in Base maps
    data: Dict[str, bytes] = {}
    for m in maps:
        if m.resolve() == me.path.resolve():
            continue
        try:
            raw = ed.read_project_bytes(m)
        except ed.ProjectError as e:
            skipped.append(f"{m.name}: {str(e).split(': ', 1)[-1][:100]}")
            continue
        key = hashlib.sha256(raw).hexdigest()
        groups.setdefault(key, []).append(m)
        data.setdefault(key, raw)
    for key, paths in groups.items():
        m = paths[0]
        if len(paths) > 1:
            dirs = list(dict.fromkeys(str(x.parent) for x in paths))
            label = f"{m.name} (same file in {' and '.join(dirs)})" if len({x.name for x in paths}) == 1 else \
                " = ".join(str(x) for x in paths) + " (identical content)"
        else:
            label = m.name
        try:
            other = ed.project_from_bytes(data[key], m)
        except ed.ProjectError as e:
            skipped.append(f"{label}: " + ("encrypted, cannot be read" if isinstance(e, ed.EncryptedError)
                                           else str(e).split(": ", 1)[-1][:100]))
            continue
        theirs = flat(other)
        common = [k for k in mine if k in theirs]
        if not common:
            continue
        nv = sum(1 for k in common if k[1] < 0)
        sv = sum(1 for k in common if k[1] < 0 and mine[k] == theirs[k])
        sc = sum(1 for k in common if k[1] >= 0 and mine[k] == theirs[k])
        ranked.append(((sv + sc) / len(common), label, other, sv, nv, sc, len(common) - nv,
                       len(common) / max(len(mine), 1)))
    ranked.sort(key=lambda r: -r[0])
    print(f"{me.label()} ({me.line or '?'} {me.version}): {len(ranked)} base maps compared by identical file values "
          f"of settings and table cells with the same name")
    for share, label, other, sv, nv, sc, nc, cover in ranked[:args.top]:
        print(f"  {share * 100:5.1f} %  {label} ({other.line or '?'} {other.version}): settings {sv}/{nv}, cells "
              f"{sc}/{nc}, names in common {cover * 100:.0f} %")
    for s in skipped:
        print(f"  skipped {s}")
    if ranked and ranked[0][2].line != me.line:
        print("note: the best match is of another line; names in common may differ in meaning")
    return 0


# --------------------------------------------------------------------------- apply


def finite_number(name: str, value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        ed.die(f"{name}: value {value!r} is not a number")
    try:
        x = float(value)
    except ValueError:
        ed.die(f"{name}: value {value!r} is not a number")
    except OverflowError:
        ed.die(f"{name}: value is too large to be a number")
    if not math.isfinite(x):
        ed.die(f"{name}: value {value!r} is not finite")
    return x


def exact_text(v: float) -> str:
    """All the digits of a stored value (steps are binary or decimal fractions: 1043/128 = 8.1484375)."""
    return ("%.10f" % v).rstrip("0").rstrip(".") or "0"


HEX_TEXT = re.compile(r"-?0x[0-9a-f]+", re.IGNORECASE)


def hex_value(name: str, shown) -> int:
    """The file integer of a radix-16 setting, given as show prints it (0x600)."""
    text = shown.strip() if isinstance(shown, str) else ""
    if not HEX_TEXT.fullmatch(text):
        ed.die(f"{name}: shown in hexadecimal, give the value as a string with 0x, as show prints it "
               f"(\"0x600\"), not {json.dumps(shown)}")
    return int(text, 16)


def scaled_file_value(s: ed.Symbol, name: str, shown, rounded: Optional[List[str]]) -> int:
    """The nearest stored value of a decimal displayed value (see file_value)."""
    x = finite_number(name, shown)
    try:
        exact = s.to_file_exact(x)
        f = int(round(exact))
    except OverflowError:  # a huge value: its file integer is infinite
        ed.die(f"{name}: {shown} does not fit the storage {s.storage}")
    if abs(abs(exact - f) - 0.5) < 1e-9:
        ed.die(f"{name}: {shown} is halfway between two stored values, {s.text_of(f - 1 if exact < f else f)} and "
               f"{s.text_of(f if exact < f else f + 1)} {s.unit} (step {ed.fmt_number(s.step())}); give one of them"
               .rstrip())
    if rounded is not None and abs(s.display(f) - x) > 1e-12 * max(1.0, abs(x)):
        unit = f" {s.unit}" if s.unit else ""
        rounded.append(f"{name}: {shown} stored as file value {f} = {exact_text(s.display(f))}{unit} (the nearest "
                       f"step of {exact_text(s.step())}{unit})")
    return f


def file_value(s: ed.Symbol, name: str, shown, ignore_limits: bool, rounded: Optional[List[str]] = None) -> int:
    """The file integer of a displayed value: the nearest stored value. Any value within half a step of
    one stored value is accepted (the step is file / divider exactly, e.g. 1/128, never a rounded
    print of it); a value exactly halfway between two is refused. A value that is not exactly on its
    step is noted in `rounded` with the exact displayed value stored. A radix-16 setting takes the
    hexadecimal text show prints (0x600); a bare number is refused, as 600 and 0x600 are both plausible."""
    if s.radix == 16 and s.kind != "table":   # show prints table cells in decimal (fmt_cell)
        f = hex_value(name, shown)
    else:
        f = scaled_file_value(s, name, shown, rounded)
    st = s.storage_range()
    if st and not st[0] <= f - int(s.offset) <= st[1]:
        ed.die(f"{name}: {shown} does not fit the storage {s.storage}")
    fr = s.file_range()
    if fr and not ignore_limits and not fr[0] <= f <= fr[1]:
        unit = f" {s.unit}" if s.unit else ""
        ed.die(f"{name}: {shown} is outside {s.text_of(fr[0])} .. {s.text_of(fr[1])}{unit} of the definition "
               f"(--ignore-limits allows it inside the storage range)")
    return f


def variable_text(d: ed.Defs, s: ed.Symbol, name: str, value, ignore_limits: bool,
                  rounded: Optional[List[str]] = None) -> str:
    if s.is_struct:
        ed.die(f"{name}: a struct; its fields are not stored in the project file")
    if s.is_text:
        if not isinstance(value, str):
            ed.die(f"{name}: a text setting needs a string")
        size = ed.integer(re.sub(r"\D", "", s.base)) or 0
        if size and len(value) > size:
            ed.die(f"{name}: text longer than {size} characters")
        if any(c in value for c in '<>&"') or not value.isprintable() or not value.isascii():
            ed.die(f"{name}: text may hold printable ASCII only, without < > & \"")
        return value
    if s.paramlist_name:
        pl = d.paramlist_of(s)
        if pl is None:
            ed.die(f"{name}: option list {s.paramlist_name} not found")
        if isinstance(value, str):       # option text first: some texts are numbers ("2.00" = 0 in knockSensorGain)
            v = pl.lookup(value)
            if v is not None:
                return str(v)
            if not re.fullmatch(r"\s*-?\d+\s*", value):   # "2.0" is a respelt text, not option number 2
                ed.die(f"{name}: {value!r} is not an option of {pl.name}: " + "; ".join(o.name for o in pl.options[:30]))
        v = int(value) if type(value) in (int, str) else None   # not 2.0: it may be meant as the text "2.00"
        if v is None or v not in pl.values():
            ed.die(f"{name}: {value!r} is not an option number of {pl.name}")
        return str(v)
    if s.type == "bool":
        if isinstance(value, bool):
            return "1" if value else "0"
        if value in (1, "1", "on", "On"):
            return "1"
        if value in (0, "0", "off", "Off"):
            return "0"
        ed.die(f"{name}: a switch takes 0/1, true/false or on/off")
    return str(file_value(s, name, value, ignore_limits, rounded))


def resolve_name(d: ed.Defs, p: ed.Project, change) -> str:
    if not isinstance(change, dict):
        ed.die(f"each change must be an object, got {change!r}"[:200])
    name = change.get("name") or change.get("path")
    if not isinstance(name, str) or not name:
        ed.die(f"change without a name: {json.dumps(change)[:120]}")
    if name in p.variables or name in p.tables:
        return name
    if d.symbol(name) is not None:
        ed.die(f"{name}: not in this file (the definition has it); apply does not add settings")
    hits = [s.name for s in d.find(name) if s.name in p.variables or s.name in p.tables]
    exact = [s for s in hits if name.lower() in (d.display_name(s).lower(), d.menu_path(s).lower())]
    hits = exact or hits
    if len(hits) != 1:
        ed.die(f"{name}: " + (f"matches {len(hits)} symbols ({', '.join(hits[:6])})" if hits else
                              "no such symbol in the file") + "; use the symbol name")
    return hits[0]


def cell_index(name: str, cell: dict, key: str, size: int) -> int:
    v = cell.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < size:
        ed.die(f"{name}: cell {key} {v!r} is not a whole number in 0..{size - 1}")
    return v


def plan_changes(d: ed.Defs, p: ed.Project, changes: list,
                 ignore_limits: bool) -> Tuple[Dict[str, str], List[str]]:
    """({symbol: new attribute text}, lines for values stored as the nearest step) for the changes; dies
    on anything it cannot write."""
    edits: Dict[str, str] = {}
    rounded: List[str] = []
    tables: Dict[str, List[int]] = {}
    for ch in changes:
        name = resolve_name(d, p, ch)
        s = d.symbol(name, "variable" if name in p.variables else "table")
        if s is None:
            ed.die(f"{name}: not in the definition {d.path.name}; its limits cannot be checked")
        if name in CHECKSUMS:
            ed.die(f"{name}: the checksums are left as stored")
        if name in OPAQUE:
            ed.die(f"{name}: a byte block of undocumented layout (user functions are also stored as the "
                   f"<userFunctions> element); edit it in the client")
        if name in p.variables:
            if "value" not in ch:
                ed.die(f"{name}: a variable change needs 'value'")
            if s.kind != "variable":
                ed.die(f"{name}: a variable in the file but a table in the definition")
            edits[name] = variable_text(d, s, name, ch["value"], ignore_limits, rounded)
            continue
        t = p.tables[name]
        s = d.symbol(name, "table") or s
        if s.kind != "table":
            ed.die(f"{name}: a table in the file but a variable in the definition")
        s = d.table_scale(s, p.values(), t.values)[0]   # Classic afrTable: lambda x 100 under a Lambda strategy
        if len(t.values) != t.width * t.height:
            ed.die(f"{name}: the file's data does not match its size")
        cur = tables.setdefault(name, list(t.values))
        if "cells" in ch:
            if not isinstance(ch["cells"], list):
                ed.die(f"{name}: 'cells' must be a list")
            for c in ch["cells"]:
                if not isinstance(c, dict) or "value" not in c:
                    ed.die(f"{name}: each cell needs row, col and value")
                row, col = cell_index(name, c, "row", t.height), cell_index(name, c, "col", t.width)
                cur[row * t.width + col] = file_value(s, f"{name} r{row} c{col}", c["value"], ignore_limits, rounded)
        elif "table" in ch:
            rows = ch["table"]
            if not isinstance(rows, list) or len(rows) != t.height or any(
                    not isinstance(r, list) or len(r) != t.width for r in rows):
                ed.die(f"{name}: 'table' must be {t.height} rows of {t.width} values")
            cur[:] = [file_value(s, f"{name} r{r} c{c}", v, ignore_limits, rounded) for r, row in enumerate(rows)
                      for c, v in enumerate(row)]
        elif "values" in ch:
            vals = ch["values"]
            if not isinstance(vals, list) or len(vals) != len(t.values):
                ed.die(f"{name}: 'values' must hold {len(t.values)} values")
            cur[:] = [file_value(s, f"{name}[{i}]", v, ignore_limits, rounded) for i, v in enumerate(vals)]
        else:
            ed.die(f"{name}: a table change needs 'cells', 'table' or 'values'")
    for name, vals in tables.items():
        t = p.tables[name]
        if vals == t.values:
            continue
        tokens = [tok if old == v else ed.format_hex_word(v) for tok, old, v in zip(t.tokens, t.values, vals)]
        text = p.xml[t.span[0]:t.span[1]].decode("ascii", "replace")
        edits[name] = " ".join(tokens) + (" " if text.endswith(" ") else "")
    return edits, rounded


def changed_spans(p: ed.Project, edits: Dict[str, str]) -> List[Tuple[Tuple[int, int], bytes]]:
    """(byte span, new bytes) of each setting whose stored text the edits change."""
    spans = []
    for name, text in edits.items():
        span = p.variables[name].span if name in p.variables else p.tables[name].span
        if p.xml[span[0]:span[1]] != text.encode("utf-8"):
            spans.append((span, text.encode("utf-8")))
    return spans


def patch(p: ed.Project, edits: Dict[str, str]) -> bytes:
    spans = changed_spans(p, edits)
    data = p.xml
    for (a, b), new in sorted(spans, reverse=True):
        data = data[:a] + new + data[b:]
    return data


def cmd_apply(args) -> int:
    clients = ed.clients_of(args, "apply checks values against the definition")
    ctx = Ctx.open(args.file, clients)
    out = Path(args.output)
    if out.suffix.lower() not in OUTPUT_SUFFIXES:
        ed.die(f"{out}: output must end in {', '.join(OUTPUT_SUFFIXES)}")
    if out.exists() or out.resolve() == ctx.p.path.resolve():
        raise FileExistsError(17, "exists", str(out))
    lo, li = ed.line_of_suffix(out), ed.line_of_suffix(ctx.p.path)
    if lo and li and lo != li:
        ed.die(f"{out}: a {lo} suffix for a {li} file; apply does not convert between lines")
    try:
        text = Path(args.changes).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        ed.die(f"{args.changes}: cannot read ({e})")
    try:
        spec = json.loads(text, parse_constant=lambda c: ed.die(f"{args.changes}: {c} is not allowed"))
    except (ValueError, RecursionError) as e:  # ValueError: JSONDecodeError, or an integer of too many digits
        ed.die(f"{args.changes}: not valid JSON ({e})")
    changes = spec.get("changes") if isinstance(spec, dict) else spec
    if not isinstance(changes, list):
        ed.die(f"{args.changes}: needs {{\"changes\": [...]}}")
    guessed = [n for n in ctx.notes if "guess" in n]   # printed once, next to the write
    for n in ctx.notes:
        if n not in guessed:
            print(f"note: {n}")
    if isinstance(spec, dict) and isinstance(spec.get("warning"), str):
        print(f"WARNING from the changes file: {spec['warning']}")
    edits, rounded = plan_changes(ctx.defs, ctx.p, changes, args.ignore_limits)
    data = patch(ctx.p, edits)
    new = ed.parse_project(data, str(out), out)  # the result must read back
    with open(out, "xb") as fh:
        fh.write(data)
    after = Ctx(new, ctx.defs)
    lines = diff_lines(ctx, after, None, 20)
    changed = len(changed_spans(ctx.p, edits))
    print(f"wrote {out}: " + ("no changes, byte-identical copy" if data == ctx.p.xml
                              else f"{changed} setting{'s' * (changed != 1)} changed"))
    for line in lines:
        print(f"  {line}")
    for n in guessed:
        print(f"note: written against a guessed definition: {n}")
    if rounded:
        print(f"rounded to the nearest stored value: {len(rounded)}")
        for line in rounded[:20]:
            print(f"  {line}")
        if len(rounded) > 20:
            print(f"  ... {len(rounded) - 20} more")
    if "afrTable" in edits and second_target_pointer(after, "afrTable"):
        print(second_target_pointer(after, "afrTable"))
    print("note: variablesChecksum and tablesChecksum are left as stored; how the client treats them is not "
          "documented, and no file written by apply has been loaded in a client yet")
    return 0


# --------------------------------------------------------------------------- migrate


def list_diff(a: Optional[ed.Paramlist], b: Optional[ed.Paramlist]) -> List[str]:
    if a is None or b is None:
        return [] if a is None and b is None else ["option list only on one side"]
    ta, tb = {o.value: o.name for o in a.options}, {o.value: o.name for o in b.options}
    return [f"{v}: {ta.get(v, '-')!r} -> {tb.get(v, '-')!r}" for v in sorted(set(ta) | set(tb)) if ta.get(v) != tb.get(v)]


def symbol_diffs(sd: ed.Defs, td: ed.Defs, a: ed.Symbol, b: ed.Symbol) -> List[str]:
    diffs = []
    choice = bool(a.paramlist_name or a.type == "bool")
    if a.kind != b.kind:
        diffs.append(f"{a.kind} -> {b.kind}")
    if a.storage != b.storage:
        diffs.append(f"storage {a.storage} -> {b.storage}")
    if a.scale() != b.scale() and not choice:
        diffs.append(f"divider {ed.fmt_number(a.divider)} -> {ed.fmt_number(b.divider)}")
    if a.offset != b.offset:
        diffs.append(f"offset {ed.fmt_number(a.offset)} -> {ed.fmt_number(b.offset)}"
                     + (" (V3: 0 % = no correction, V2: 100 %)" if b.offset == -100 and not a.offset else ""))
    if a.unit != b.unit and not choice:
        diffs.append(f"unit {a.unit!r} -> {b.unit!r}")
    if a.kind == b.kind == "table":
        if (a.width, a.height) != (b.width, b.height):
            diffs.append(f"size {a.width}x{a.height} -> {b.width}x{b.height}")
        if (a.xbins, a.ybins) != (b.xbins, b.ybins):
            diffs.append(f"axes {a.xbins or '-'}/{a.ybins or '-'} -> {b.xbins or '-'}/{b.ybins or '-'}")
    if a.paramlist_name or b.paramlist_name:
        ld = list_diff(sd.paramlist_of(a), td.paramlist_of(b))
        if ld:
            diffs.append(f"{len(ld)} options differ: " + "; ".join(ld[:4]) + ("; ..." if len(ld) > 4 else ""))
    elif (a.minimum, a.maximum) != (b.minimum, b.maximum) and a.type != "bool":
        old = (v2_fixed_text(a) if a.minimum is not None and a.minimum == a.maximum else
               f"{ed.fmt_number(a.minimum or 0)}..{ed.fmt_number(a.maximum or 0)}")
        diffs.append(f"range {old} -> {ed.fmt_number(b.minimum or 0)}..{ed.fmt_number(b.maximum or 0)} (file values)")
    dn_a, dn_b = sd.display_name(a.name), td.display_name(b.name)
    if dn_a and dn_b and dn_a != dn_b:
        diffs.append(f"shown as {dn_a!r} -> {dn_b!r}")
    return diffs


def option_key(text: str) -> str:
    """An option text with case, punctuation, '#', spacing and camelCase ignored and the words of
    OPTION_SYNONYMS mapped: 'Analog input #1 (B31)' and 'Analog input 1 (B31)' give the same key."""
    t = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    t = re.sub(r"([A-Za-z])(\d)|(\d)([A-Za-z])", lambda m: " ".join(g for g in m.groups() if g), t)
    words = re.sub(r"[^0-9a-z]+", " ", t.lower()).split()
    return " ".join(OPTION_SYNONYMS.get(w, w) for w in words)


def real_option(text: Optional[str]) -> bool:
    return bool(text) and text.strip() not in ("-", "")


def text_hint(pl: Optional[ed.Paramlist], text: Optional[str], value: int, line: str = "V3") -> str:
    """'; V3 has 'Always active' at 255 (text match, not a rule)' when the source text is in the
    target list under another number."""
    if pl is None or not real_option(text):
        return ""
    hits = [o for o in pl.options if o.value != value and option_key(o.name) == option_key(text)]
    return "".join(f"; {line} has {o.name!r} at {o.value} (text match, not a rule)" for o in hits[:2])


# Renames V2 -> V3, ONLY from references/migration-names.md section 2 ("Renamed settings (evidence
# given)"): the migration guide says so, or menu path, display name, storage and option list match. Each
# pair checked in black2 version2_175.xml and black3 version3_061.xml: the V2 name is not in 3_061 and the V3
# name is not in 2_175. V2 name: (V3 name, evidence, what changed), as that table gives them.
RENAMES = {
    # migration-names.md s2: same path DBW/Parameters/Output freqency, name, storage, unit, limits
    "etcFreqency": ("dbwFreqency", "same menu path, name, storage, unit, limits", "nothing"),
    # migration-names.md s2: same path DBW/Parameters/BMW ITB output, paramlist auxOutputs
    "etcBMWITBOutput": ("dbwBMWITBOutput", "same menu path, name, list auxOutputs", "nothing"),
    # migration-names.md s2: same path DBW/Overrides/Movement test, storage
    "etcMovementTest": ("dbwMovementTest", "same menu path, name, storage", "nothing"),
    # migration-names.md s2: same path DBW/Overrides/Override DC, storage
    "etcOverrideDC": ("dbwOverrideDC", "same menu path, name, storage", "nothing"),
    # migration-names.md s2: same path DBW/Overrides/Override target, storage
    "etcOverrideTarget": ("dbwOverrideTarget", "same menu path, name, storage", "nothing"),
    # migration-names.md s2: same path DBW/Overrides/DC value
    "etcOverridedDC": ("dbwOverridedDC", "same menu path and name", "divider 4 to 2"),
    # migration-names.md s2: same path DBW/Overrides/Target; TPS resolution 0.25 % to 0.1 % [pdf: migration p7]
    "etcOverridedTarget": ("dbwOverridedTarget", "same menu path and name; migration guide p7",
                           "divider 4 to 10, max 400 to 1000"),
    # migration-names.md s2: same path Knock sensors/Sampling/Knock window duration, storage, divider, unit, limits
    "knockWindowDuration": ("knockWindowDurationEx", "same menu path, name, storage, divider, unit, limits",
                            "default 100 to 120"),
    # migration-names.md s2: same name, list ignInputFilter; digital inputs moved to sensors [pdf: migration p11]
    "VSSFilter": ("VSSInputFilter", "same name, list ignInputFilter; migration guide p11", "menu path only"),
    # migration-names.md s2: same path Sport/ALS/Parameters/Max duration
    "alsMaxDuration": ("alsMaxDurationTime", "same menu path and name", "divider 4 to 10, 'sec' to 's'"),
    # migration-names.md s2: same path Fueling/Lambda guard/Fuel correction; 0 % = no correction [pdf: migration p8]
    "lgFuelCorrection": ("lgFuelCorrection0Based", "same menu path and name; migration guide p8",
                         "V2 100..150 (100 = none), V3 0..100 (0 = none)"),
    # migration-names.md s2: same path Fueling/Corrections/Fuel temp. corr., storage, 9x1
    "flexFuelTempCorr": ("fuelTempCorr", "same menu path, name, storage, 9 x 1",
                         "offset -100 (0-based); axis flexFuelTempBin to fuelTempBin"),
}
# Nearest V3 setting, NOT a rename: references/migration-names.md section 3, only rows where both settings are
# drop-downs. Each pair checked in version2_175.xml (V2 name present, a paramList) and version3_061.xml (V3 name
# present, a paramList; the V2 name absent). V2 name: (V3 name, V2 list -> V3 list as section 3 gives it).
NEAREST = {
    "secTrigerType": ("secTrigerPattern", "renumbered list"),            # s3: V2 2 'Nissan trigger', V3 2 'N-1'
    "cam2Type": ("cam2Pattern", "cam2Types -> cam2Types2"),              # s3: V2 2 'VW R32 4 teeth', V3 2 'Mazda MX5 3 teeth'
    "lcInput": ("lcActivationInput", "analogInputsLaunchCtrl -> switches"),   # s3, [pdf: migration p12, p13]
    "dbwSpeedLimit": ("dbwThrottleSpeedLimit", "dbwSpeedLimit -> throttleSpeedLimit"),   # s3
    "momentarySwitchInput": ("latchingSwitchInput", "analogInputsAll -> switches"),      # s3
    "vssFreqDivider": ("drivenAxleDivider", "same list vssDivider"),     # s3, VSS rebuilt [pdf: migration p11]
    "cltFreqOutput": ("freqOutput", "same list auxOutputs"),             # s3
    "psUpInput": ("paddleShiftUpInput", "analogInputsAll -> switchesPaddle"),     # s3
    "psDownInput": ("paddleShiftDownInput", "analogInputsAll -> switchesPaddle"),  # s3
    "alsEnableInput": ("alsActivationInput", "analogInputsAll -> switches"),      # s3
    "nitrousActInput": ("nitrousActivationFn", "analogInputsAll -> switches"),    # s3
    "softRevLimiterCutType": ("revLimit1CutType", "cutType -> revLimiterCutType"),  # s3, [pdf: migration p13]
}
NEAREST_LABEL = ("nearest V3 setting per the migration reference, not a rename: whether the importer maps it is not "
                 "documented; set it by text")
RENAME_LABEL = "rename per the migration reference (migration-names.md section 2)"
# Units whose reference changed: V2 and Classic boost targets are absolute MAP, V3 targets gauge (boost.md
# sections 1 and 15, from [pdf: migration p11] and the units of def2/def).
UNIT_REFERENCE = {("kPa", "kPa g"): "V2 absolute, V3 gauge per the references (boost.md section 1)"}


@dataclass
class Item:
    cat: str
    name: str
    text: str
    relevant: bool          # this file holds a value that differs from the V2 default
    neutral: bool = False   # a 100-based table at 100 in every cell (listed on one line by name)
    menu: str = ""          # V2 menu path ('gone' items are grouped by its first level)
    same_shown: bool = False  # 'scaled' at the V2 default, and the V3 default shows the same value


@dataclass
class Migration:
    items: List[Item]
    changed: List[Tuple[str, List[str]]]
    gone: List[str]
    new: List[str]
    same: List[str]
    renamed: Dict[str, str]


# category key, title in "In this project". Every category is listed whatever the file's value, except
# FILTERED ones (only values that differ from the V2 default; the rest counted, --all lists them) and 'scaled'
# settings at the V2 default whose V3 default shows the same value.
FILTERED = ("reworded", "gone")
MIGRATE_CATS = (
    ("meaning", "drop-downs, SAME NUMBER, DIFFERENT MEANING in V3 (texts differ beyond case, punctuation, '#', "
                "spacing and the synonyms sw/switch, none/disable/off)"),
    ("not_in_list", "drop-downs whose stored number is not an option of the V3 list"),
    ("renamed", RENAME_LABEL),
    ("scaled", "divider or offset changed: the stored value under both definitions"),
    ("based", "100-based correction tables going 0-based (V3 offset -100: 0 = no correction where V2 used 100 "
              "[pdf: migration p8])"),
    ("to_table", "a value in V2, a table of the same name in V3 (set the V3 table by hand)"),
    ("to_list", "a number in V2, a drop-down in V3"),
    ("outside", "V2 values outside the range of the V3 symbol of the same name"),
    ("reworded", "drop-downs, same number, reworded only"),
    ("nearest_same", "nearest V3 setting holds the same text at the same number (per the migration reference, not "
                     "a rename)"),
    ("gone", "no V3 counterpart (no symbol of the name, no rename in the migration reference)"),
)


def shown(s: ed.Symbol, v: int) -> str:
    return f"{s.text_of(v)} {s.unit}".rstrip()


def range_text(s: ed.Symbol, vals: Sequence[int]) -> str:
    lo, hi = min(vals), max(vals)
    return shown(s, lo) if lo == hi else f"{s.text_of(lo)}..{shown(s, hi)}"


def stored_text(vals: Sequence[int]) -> str:
    lo, hi = min(vals), max(vals)
    return str(lo) if lo == hi else f"{lo}..{hi}"


def signed_text(vals: Sequence[int]) -> str:
    """'+100', '-100..0', '+88..+100': a stored V2 number read as a V3 0-based correction."""
    def one(v: int) -> str:
        return f"+{v}" if v > 0 else str(v)
    lo, hi = min(vals), max(vals)
    return one(lo) if lo == hi else f"{one(lo)}..{one(hi)}"


def same_shown_default(a: ed.Symbol, b: ed.Symbol, vals: Sequence[int]) -> bool:
    """True when the V3 default (b) shows the same value as the file's values under V2 (a), cell by
    cell; False when in doubt (no default, other size, a unit whose reference changed)."""
    dv = b.default_values()
    if not dv or (a.unit, b.unit) in UNIT_REFERENCE or a.unit != b.unit:
        return False
    if len(dv) == 1 and len(vals) > 1:
        dv = dv * len(vals)
    return len(dv) == len(vals) and all(abs(a.display(x) - b.display(y)) < 1e-9 for x, y in zip(vals, dv))


def v2_fixed_text(a: ed.Symbol) -> str:
    return f"fixed in the V2 definition (min = max = {ed.fmt_number(a.minimum)})"


def v2_range_text(a: ed.Symbol) -> str:
    """'; the V2 range is fixed in the V2 definition (min = max = 1639)' for a degenerate V2 range."""
    if a.minimum is not None and a.minimum == a.maximum:
        return f"; the V2 range is {v2_fixed_text(a)}"
    return ""


def differs_from_default(a: ed.Symbol, p: ed.Project, name: str) -> bool:
    """True when the file's value (or any table cell) is not the V2 definition's default, or no default
    can be read."""
    dv = a.default_values()
    if name in p.tables and a.kind == "table":
        vals = p.tables[name].values
        return not dv or len(dv) != len(vals) or vals != dv
    v = p.raw(name)
    return v is None or not dv or v != dv[0]


def scale_sentence(a: ed.Symbol, b: ed.Symbol, name: str, vals: Sequence[int], b_name: str = "") -> str:
    """The stored value(s) shown under both definitions; never claims equality when the scale differs."""
    b_name = b_name or name
    text = (f"{name}: stored {stored_text(vals)}; V2 shows {range_text(a, vals)} ({scale_text(a)}), V3 "
            + (f"{b_name} " if b_name != name else "") + f"shows {range_text(b, vals)} ({scale_text(b)})")
    if a.offset != b.offset:
        text += (f"; offset {ed.fmt_number(a.offset)} -> {ed.fmt_number(b.offset)} shifts the bounds only (the file "
                 f"holds the displayed value before scaling)")
    ref = UNIT_REFERENCE.get((a.unit, b.unit))
    if ref:
        text += f"; {ref}"
    return text


def option_where(pl: Optional[ed.Paramlist], text: Optional[str], value: int) -> str:
    hits = [o for o in (pl.options if pl else []) if option_key(o.name) == option_key(text or "")]
    if not real_option(text):
        return ""
    if not hits:
        return "; the V2 text is not in the V3 list"
    return "; " + ", ".join(f"the V2 text is at {o.value} in V3 ({o.name!r})" for o in hits[:2]) + \
        " (text match, not a rule)"


def option_pair(sd: ed.Defs, a: ed.Symbol, t: ed.Defs, b: ed.Symbol,
                v: int) -> Tuple[str, Optional[str], Optional[str], Optional[ed.Paramlist]]:
    """(kind, V2 text, V3 text, V3 list) of stored number v under drop-downs a (V2) and b (V3). kind:
    'same' (identical texts), 'reworded' (same option_key), 'meaning' (texts differ, or v is a V3 option
    but not a V2 one), 'not_in_list' (v is not an option of the V3 list), '' (no V3 list)."""
    ta, pl = sd.option_text(a, v), t.paramlist_of(b)
    tb = pl.text(v) if pl else None
    if pl is None:
        kind = ""
    elif not real_option(tb):
        kind = "not_in_list"
    elif not real_option(ta):
        kind = "meaning"
    elif ta == tb:
        kind = "same"
    else:
        kind = "reworded" if option_key(ta) == option_key(tb) else "meaning"
    return kind, ta, tb, pl


def renamed_item(sd: ed.Defs, t: ed.Defs, p: ed.Project, name: str, a: ed.Symbol, b: ed.Symbol) -> Item:
    v3, evidence, what = RENAMES[name]
    rel = differs_from_default(a, p, name)
    tail = f"; {RENAME_LABEL}: {evidence}; changed: {what}"
    if a.kind == "table" or name in p.tables:
        vals = p.tables[name].values if name in p.tables else []
        if not vals:
            return Item("renamed", name, f"{name} -> {v3}{tail}", rel)
        if b.offset == -100 and not a.offset:
            text = (f"{name} -> {v3}: cells {range_text(a, vals)} in this file; V3 is 0-based, so a stored "
                    f"{stored_text(vals)} would mean {signed_text(vals)} % in V3")
        elif a.scale() != b.scale() or a.offset != b.offset:
            text = scale_sentence(a, b, name, vals, v3)
        else:
            text = f"{name} -> {v3}: cells {range_text(a, vals)}, same scaling"
        return Item("renamed", name, text + tail, rel)
    v = p.raw(name)
    if v is None:
        return Item("renamed", name, f"{name} -> {v3}{tail}", rel)
    if a.paramlist_name and b.paramlist_name:
        kind, ta, tb, pl = option_pair(sd, a, t, b, v)
        text = (f"{name} = {v} {ta!r} (V2) -> V3 {v3}: {v} is " + (repr(tb) if real_option(tb) else "not an option")
                + {"same": "; same text", "reworded": "; reworded only"}.get(kind, option_where(pl, ta, v)))
        return Item("renamed", name, text + tail, rel)
    if a.type == "bool" or b.type == "bool":
        return Item("renamed", name, f"{name} = {'on' if v else 'off'} (V2) -> V3 {v3}{tail}", rel)
    if a.scale() != b.scale() or a.offset != b.offset or a.unit != b.unit:
        return Item("renamed", name, scale_sentence(a, b, name, [v], v3) + tail, rel)
    return Item("renamed", name, f"{name} = {shown(a, v)} (V2) -> V3 {v3}: same stored value and scaling" + tail, rel)


def migration(sd: ed.Defs, t: ed.Defs, p: ed.Project) -> Migration:
    m = Migration([], [], [], [], [], {})
    add = m.items.append
    for name in p.symbols():
        if name in CHECKSUMS:
            continue
        kind = "table" if name in p.tables and name not in p.variables else "variable"
        a, b = sd.symbol(name, kind), t.symbol(name)
        if b is None and name in RENAMES and a is not None and t.symbol(RENAMES[name][0]) is not None:
            m.renamed[name] = RENAMES[name][0]
            add(renamed_item(sd, t, p, name, a, t.symbol(RENAMES[name][0])))
            continue
        if b is None and name in NEAREST and a is not None and a.paramlist_name and p.raw(name) is not None:
            v3 = NEAREST[name][0]
            nb = t.symbol(v3)
            if nb is not None and nb.paramlist_name:
                v = p.raw(name)
                kind, ta, tb, pl = option_pair(sd, a, t, nb, v)
                cat = {"same": "nearest_same", "reworded": "reworded"}.get(kind, "meaning")
                add(Item(cat, name, f"{name} = {v} {ta!r} in V2; {v3} {v} is "
                         + (repr(tb) if real_option(tb) else "not an option") + " in V3"
                         + ("" if kind in ("same", "reworded") else option_where(pl, ta, v))
                         + ("" if kind == "same" else f"; {NEAREST_LABEL}"), differs_from_default(a, p, name)))
                m.gone.append(name)
                continue
        if b is None:
            m.gone.append(name)
            if a is not None and not a.is_text and not a.is_struct:
                rel_g = differs_from_default(a, p, name)
                v = p.raw(name)
                val = (("table, cells differ from the V2 default" if rel_g else "table") if name in p.tables else
                       sd.value_text(a, v) if v is not None else "?")
                add(Item("gone", name, f"{name} = {val} (V2 default {default_text(sd, a)})", rel_g,
                         menu=sd.menu_path(name)))
            continue
        if a is None:
            m.changed.append((name, ["not in the V2 definition; compared by name only"]))
            continue
        rel = differs_from_default(a, p, name)
        if a.kind == "variable" and b.kind == "table":
            v = p.raw(name)
            add(Item("to_table", name, f"{name} = {ed.fmt_number(a.display(v)) if v is not None else '?'} {a.unit}".rstrip()
                     + f" in V2; in V3 a {b.width} x {b.height} table of the same name"
                     + (f" over {b.xbins}" if b.xbins else "") + (f" [{t.menu_path(name)}]" if t.menu_path(name) else ""),
                     rel))
            continue
        diffs = symbol_diffs(sd, t, a, b)
        (m.changed.append((name, diffs)) if diffs else m.same.append(name))
        if a.kind == b.kind == "table" and name in p.tables and name not in OPAQUE:
            vals = p.tables[name].values
            if vals and b.offset == -100 and not a.offset:
                # listed whatever the cells hold: a table at its V2 default of 100 is the one that reads +100 %
                neutral = all(a.display(v) == 100 for v in vals)
                add(Item("based", name, f"{name}: cells {range_text(a, vals)} in this file; a stored "
                         f"{stored_text(vals)} would mean {signed_text(vals)} % in V3 (0 = no correction there)"
                         + (f"; also {scale_sentence(a, b, name, vals)}" if a.scale() != b.scale() else ""), True,
                         neutral and a.scale() == b.scale()))
            elif vals and (a.scale() != b.scale() or a.offset != b.offset):
                add(Item("scaled", name, scale_sentence(a, b, name, vals), rel,
                         same_shown=not rel and same_shown_default(a, b, vals)))
            continue
        v = p.raw(name)
        if b.kind != "variable" or v is None or b.is_text or b.is_struct:
            continue
        if b.paramlist_name and a.paramlist_name:
            kind, ta, tb, pl = option_pair(sd, a, t, b, v)
            head = f"{name} = {v}"
            if kind == "not_in_list":
                add(Item("not_in_list", name, f"{head} (V2 {ta!r}): not an option of the V3 list {pl.name}"
                         + text_hint(pl, ta, v), rel))
            elif kind == "reworded":
                add(Item("reworded", name, f"{head}: V2 {ta!r}, V3 {tb!r}", rel))
            elif kind == "meaning" and not real_option(ta):
                add(Item("meaning", name, f"{head}: not a V2 option, V3 {tb!r}", rel))
            elif kind == "meaning":
                add(Item("meaning", name, f"{head}: V2 {ta!r}, V3 {tb!r}" + text_hint(pl, ta, v), rel))
        elif b.paramlist_name:
            add(Item("to_list", name, f"{name} = {v}: a number in V2, a drop-down in V3 "
                     f"({t.option_text(b, v) or 'not an option'})", rel))
        elif b.type != "bool" and a.type != "bool":
            if a.scale() != b.scale() or a.offset != b.offset or (a.unit, b.unit) in UNIT_REFERENCE:
                add(Item("scaled", name, scale_sentence(a, b, name, [v]), rel,
                         same_shown=not rel and same_shown_default(a, b, [v])))
            fr = b.file_range()
            if fr and not fr[0] <= v <= fr[1]:
                add(Item("outside", name, f"{name}: V2 file value {v} is outside the V3 range of file values "
                         f"{fr[0]}..{fr[1]}" + (f" ({b.bounds_uncertain()})" if b.bounds_uncertain() else "")
                         + v2_range_text(a), rel))
    renamed_to = set(m.renamed.values())
    m.new = [n for n, s in t.symbols.items() if n not in p.variables and n not in p.tables and not s.is_text
             and sd.symbol(n) is None and n not in renamed_to]
    return m


def wrapped(entries: Sequence[str], indent: str, width: int = 116) -> List[str]:
    """Entries joined by '; ' on lines of at most `width` characters."""
    out, line = [], ""
    for e in entries:
        if line and len(indent) + len(line) + 2 + len(e) > width:
            out.append(indent + line + ";")
            line = e
        else:
            line = f"{line}; {e}" if line else e
    return out + ([indent + line] if line else [])


def print_gone(items: Sequence[Item]) -> None:
    """'no V3 counterpart' grouped by the first level of the V2 menu path."""
    groups: Dict[str, List[Item]] = defaultdict(list)
    for x in items:
        groups[x.menu.split(" / ")[0] if x.menu else "(no menu entry in the V2 definition)"].append(x)
    for g, xs in groups.items():
        print(f"    {g} ({len(xs)}):")
        for line in wrapped([x.text for x in xs], "      "):
            print(line)


def print_project_block(m: Migration, everything: bool) -> None:
    """The IN THIS PROJECT block. Drop-down meaning, range, scaling and table changes are listed
    whatever the file's value: a V2 default whose number means another option in V3 is as risky as an
    edited value. Settings at their V2 default come after those that differ, under a sub-heading. Only
    FILTERED categories (and 'scaled' at the default where the V3 default shows the same value) leave
    settings out, and every category ends with 'N listed, M not listed because ...'."""
    listed = [x for x in m.items if x.relevant or (x.cat not in FILTERED and not x.same_shown) or everything]
    print(f"\n== IN THIS PROJECT: {len(listed)} settings the move affects. Drop-down, scaling, range and table "
          f"changes are listed whatever the value (those at the V2 default after the others); 'reworded' and 'no V3 "
          f"counterpart' list only values that differ from the V2 default")
    claimed = {x.name for x in m.items if x.cat != "gone"}
    for key, title in MIGRATE_CATS:
        items = [x for x in m.items if x.cat == key]
        unlisted_gone = [n for n in m.gone if n not in claimed and not any(x.name == n for x in items)] \
            if key == "gone" else []
        if not items and not unlisted_gone:
            continue
        shown_items = [x for x in items if x in listed]
        print(f"  {title}: {len(items) + len(unlisted_gone)}")
        if key == "based":
            for x in shown_items:
                if not x.neutral:
                    print(f"    {x.text}")
            neutral = [x.name for x in shown_items if x.neutral]
            if neutral:
                print(f"    at 100 in every cell, neutral in V2 and +100 % in V3 if copied unconverted: "
                      f"{', '.join(neutral)}")
        elif key == "gone":
            print_gone([x for x in shown_items if x.relevant])
            if everything and any(not x.relevant for x in shown_items):
                print("    at the V2 default:")
                print_gone([x for x in shown_items if not x.relevant])
        else:
            for x in shown_items:
                if x.relevant:
                    print(f"    {x.text}")
            at_default = [x for x in shown_items if not x.relevant]
            if at_default:
                print("    at the V2 default in this file" + (", and the stored number still names another option "
                                                               "in V3" if key == "meaning" else "") + ":")
                for x in at_default:
                    print(f"      {x.text}")
        quiet = len(items) - len(shown_items)
        why = []
        if quiet:
            why.append(f"{quiet} " + ("at the V2 default, and the V3 default shows the same value" if key == "scaled"
                                      else "at the V2 default") + " (--all lists them)")
        if unlisted_gone:
            why.append(f"{len(unlisted_gone)} text, struct or not in the V2 definition (names under ABOUT THE "
                       f"DEFINITIONS)")
        print(f"    {len(shown_items)} listed, {quiet + len(unlisted_gone)} not listed"
              + (": " + "; ".join(why) if why else ""))


def cmd_migrate(args) -> int:
    clients = ed.clients_of(args, "migrate compares the V2 and V3 definition files")
    src = Ctx.open(args.file, clients)
    if src.p.line != "V2":
        ed.die(f"{src.p.label()}: a {src.p.line or 'unknown'} project; migrate reads V2 projects (.emub)")
    target = (args.to or "").replace("_", ".")
    if not target:
        v3 = ed.list_versions(clients, line="V3")
        if not v3:
            ed.die("no V3 definition (version3_*.xml) in the client folders; add the V3 client with --client")
        target = v3[-1]
    if ed.line_of_version(target) != "V3" or not ed.version_key(target):
        ed.die(f"--to {args.to}: not a V3 version such as 3.061")
    _, tpath, tnotes = ed.pick_definition(clients, target)
    t, sd, p = ed.load_definition(tpath), src.defs, src.p
    print(f"{p.label()}: V2 {p.version} ({sd.path.name}) -> V3 {t.path.name}")
    for n in src.notes + tnotes:
        print(f"note: {n}")
    m = migration(sd, t, p)
    if args.first < 0:
        ed.die(f"--first {args.first}: give 0 or more")
    few = None if args.all else args.first

    def block(title: str, items: Sequence, fmt=lambda x: x, cap: Optional[int] = None, indent: str = "  ") -> None:
        print(f"{indent}{title}: {len(items)}")
        for x in list(items)[:cap]:
            print(f"{indent}  {fmt(x)}")
        if cap is not None and len(items) > cap:
            print(f"{indent}  ... {len(items) - cap} more (--all)")

    print_project_block(m, args.all)
    print()
    print(MIGRATION_NOTE)
    print(f"\n== ABOUT THE DEFINITIONS ({sd.path.name} against {t.path.name}), not this file's values"
          + ("" if args.all else f": counts and the first {few} of each (--all lists everything)"))
    block("same name, something in the definition differs", m.changed, lambda x: f"{x[0]}: " + "; ".join(x[1]), few)
    block(f"names of this file with no symbol in {t.path.name} and no rename in the migration reference", m.gone,
          lambda n: n + (f"  [{sd.menu_path(n)}]" if sd.menu_path(n) else ""), few)
    block(f"new in {t.path.name} (no symbol of the name in the V2 definition), with the V3 default", m.new,
          lambda n: f"{n} = {default_text(t, t.symbol(n))}" + (f"  [{t.menu_path(n)}]" if t.menu_path(n) else ""), few)
    print(f"  same name, storage, scaling, unit, range and options in both definitions: {len(m.same)}")
    if args.all:
        print("    " + ", ".join(m.same))
    return 0


# --------------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emublack_project.py", description=__doc__.split("\n\n")[0],
                                 epilog=__doc__.split("\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    raw = argparse.RawDescriptionHelpFormatter
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("info", parents=[common], help="line, version, definition, engine basics, user functions",
                       epilog="example: emublack_project.py info car.emub3 --client ~/EMU_BLACK_V3", formatter_class=raw)
    s.add_argument("file")
    s.set_defaults(func=cmd_info)
    s = sub.add_parser("show", parents=[common], help="settings and tables in displayed units", formatter_class=raw,
                       epilog="example: emublack_project.py show car.emub3 veTable rpmLimit 'Fueling / *' --client DIR\n"
                              "Tables print the X axis as header and rows in file order: r0 is the first Y value\n"
                              "(X runs fastest in the file's data). A setting the file lacks prints with the\n"
                              "definition's default.")
    s.add_argument("file")
    s.add_argument("names", nargs="+", metavar="NAME", help="symbol name, display name, menu path, glob or substring")
    s.add_argument("--max", type=int, default=100, help="most entries to print (default 100)")
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("explain", parents=[common], help="definition of a setting (needs --client)", formatter_class=raw,
                       epilog="examples:\n  emublack_project.py explain rpmLimit --client DIR\n"
                              "  emublack_project.py explain 'Sensor type' --project car.emub --client DIR\n"
                              "  emublack_project.py explain fuelingType --version 1.227 --client DIR")
    s.add_argument("names", nargs="+", metavar="NAME")
    s.add_argument("--project", metavar="FILE", help="use this project's definition and show its value")
    s.add_argument("--version", help="definition version, e.g. 3.061, 2.175, 1.227 (default: newest of --line)")
    s.add_argument("--line", choices=ed.LINE_NAMES, help="line for the default version (default V3)")
    s.add_argument("--max", type=int, default=10, help="most matches per NAME (default 10)")
    s.set_defaults(func=cmd_explain)
    s = sub.add_parser("diff", parents=[common], help="changed settings and cells in displayed units", formatter_class=raw,
                       epilog="example: emublack_project.py diff old.emub3 new.emub3 --only 'ign*' --client DIR\n"
                              "Each change prints as 'A value -> B value'; cells as rROW cCOL (file order). When A and\n"
                              "B use different definitions, drop-downs whose number names another option come first.")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--only", action="append", metavar="GLOB", help="names, display names or menu paths (repeatable)")
    s.add_argument("--cells", type=int, default=20, help="changed cells listed per table (default 20)")
    s.add_argument("--missing", action="store_true", help="list names that are in one file only (default: a count)")
    s.set_defaults(func=cmd_diff)
    s = sub.add_parser("check", parents=[common], help="contradictions with the definition; exit 1 on errors",
                       epilog="example: emublack_project.py check car.emub3 --client DIR", formatter_class=raw)
    s.add_argument("file")
    s.set_defaults(func=cmd_check)
    s = sub.add_parser("origin", parents=[common], help="base maps ranked by identical values", formatter_class=raw,
                       epilog="example: emublack_project.py origin car.emub --maps ~/basemaps --client DIR\n"
                              "Candidates: every .emub3/.emub/.emu under --maps (repeatable) and the client's\n"
                              "'Base maps' folder. Encrypted maps are skipped with a note.")
    s.add_argument("file")
    s.add_argument("--maps", action="append", metavar="DIR", help="folder (searched recursively) or file of base "
                   "maps; repeatable")
    s.add_argument("--top", type=int, default=10, help="how many to list (default 10)")
    s.set_defaults(func=cmd_origin)
    s = sub.add_parser("pins", parents=[common], help="inputs and outputs in use (needs --client)", formatter_class=raw,
                       epilog="example: emublack_project.py pins car.emub3 --all --client DIR")
    s.add_argument("file")
    s.add_argument("--all", action="store_true", help="also assignments in settings a rule disables")
    s.set_defaults(func=cmd_pins)
    s = sub.add_parser("apply", parents=[common], help="write a NEW project from a JSON changes file", formatter_class=raw,
                       epilog="example: emublack_project.py apply car.emub3 changes.json -o car_002.emub3 --client DIR\n"
                              "The changes file format is in emublack_project.py --help.")
    s.add_argument("file")
    s.add_argument("changes")
    s.add_argument("-o", "--output", required=True, metavar="OUT", help="new file; must not exist")
    s.add_argument("--ignore-limits", action="store_true", help="allow values outside min/max (not the storage)")
    s.set_defaults(func=cmd_apply)
    s = sub.add_parser("migrate", parents=[common], help="V2 -> V3 report by setting name", formatter_class=raw,
                       epilog="example: emublack_project.py migrate car.emub --to 3.061 --client V3DIR --client V2DIR\n"
                              "It reports; it does not write a V3 file. The V3 client's importer converts.")
    s.add_argument("file")
    s.add_argument("--to", metavar="VERSION", help="target V3 version, e.g. 3.061 or 3_061 (default: newest)")
    s.add_argument("--all", action="store_true", help="list everything: settings at their V2 default, the full "
                   "definition-wide lists, unchanged names")
    s.add_argument("--first", type=int, default=5, help="lines per definition-wide list without --all (default 5)")
    s.set_defaults(func=cmd_migrate)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
