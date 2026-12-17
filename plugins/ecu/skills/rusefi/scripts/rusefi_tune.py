#!/usr/bin/env python3
"""Read, explain, compare, lint and edit rusEFI tunes (.msq) offline.

Subcommands
  info    TUNE [--ini INI]             firmware signature, where to get the matching .ini, key engine facts
  show    TUNE NAME... [--ini INI]     a setting, curve or table with its real axis values and units
  explain NAME... --ini INI [--tune T] the .ini dictionary entry: type, units, limits, options, help,
                                       TunerStudio menu path and dialog label, visibility, axes
  diff    A B [--ini INI]              changed settings only; tables as changed cells with axis values
  check   TUNE [--ini INI]             configuration lint with severity, evidence and firmware citation
  apply   TUNE CHANGES -o OUT [--ini]  write a NEW .msq from a changes file and print the diff

How a .msq stores data (checked on tunes written 2020 to 2026):
  * Values are in DISPLAY units, already scaled. Enums and pins are quoted labels ("1-3-4-2").
    If useMetricOnInterface = "Imperial" (option since Oct 2025), pressures are psi and
    temperatures deg F in the file; this tool converts to kPa / deg C for its own checks.
  * A 2-D table is written rows x cols = Y x X. For rusEFI tables Y is load (yBins, e.g.
    veLoadBins) and X is RPM (xBins, e.g. veRpmBins). Row 0 in the file is the LOWEST load.
    TunerStudio shows the table flipped (highest load at the top); `show` prints it the same
    way, and labels every row with its file row index (r0 = lowest load).
  * Curves and axes are N x 1 (rows=N, cols=1).
  * Changes files and diffs use zero-based row/col in FILE order.

Changes file (for apply):
  {"title": "...", "changes": [
     {"name": "injector_flow", "value": 440, "reason": "..."},
     {"name": "firingOrder", "value": "1-3-4-2", "reason": "..."},
     {"name": "veTable", "cells": [{"row": 0, "col": 3, "value": 55.0}], "reason": "..."},
     {"name": "veRpmBins", "table": [[500], [800], ...], "reason": "..."}]}
  "table" replaces the whole array (shape must match); a 1-D list is accepted for N x 1.

Without --ini, names, shapes and types are still checked, but not limits or enum options, and
axes come from a built-in map (rusefi_uaefi.ini, firmware commit 57e686f). Pass the .ini that
matches the tune signature whenever you have it; `info` says where to get it.

Exit codes: 0 ok, 1 check found error-severity findings, 2 bad input.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rusefi_msq import (  # noqa: E402
    LAMBDA_TABLE_STOICH, FileError, Ini, Resolver, Tune, builtin_axes, format_number, is_afr,
    is_imperial, load_ini, load_msq, parse_msq, signature_parts, xml_escape)

FW = "fw: "  # citation prefix; paths are under firmware/ at commit 57e686f


class ToolError(Exception):
    """Bad command-line input; main() prints it as one line and exits 2."""


def die(msg: str) -> None:
    raise ToolError(msg)


# --------------------------------------------------------------------------- helpers


def fmt(v, digits: Optional[int] = None) -> str:
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return str(v)
        if digits is not None:
            return format_number(v, digits)
        return f"{v:g}"
    return str(v)


def is_on(tune: Tune, name: str) -> Optional[bool]:
    """Boolean bit settings are stored as labels such as "yes"/"enabled"/"enable"/"true"."""
    v = tune.get(name)
    if v is None:
        return None
    if isinstance(v, str):
        low = v.strip().lower()
        if low in ("yes", "enabled", "enable", "true", "on", "1"):
            return True
        if low in ("no", "disabled", "disable", "false", "off", "0", ""):
            return False
        return None
    if isinstance(v, float):
        return v != 0
    return None


def pin_unset(v) -> bool:
    if v is None:
        return True
    if isinstance(v, str):
        s = v.strip().upper()
        return s in ("NONE", "INVALID", "DISABLED", "") or s.startswith("NONE")
    return False


def metric(tune: Tune) -> bool:
    return not is_imperial(tune)


def to_native(tune: Tune, name: str, value: float, ini: Optional[Ini] = None) -> float:
    """Display value -> firmware native unit (kPa, deg C). Only differs when Imperial."""
    if metric(tune):
        return value
    c = tune.constants.get(name)
    units = (c.units if c else "") or ""
    if ini and name in ini.constants:
        units = ini.constants[name].units or units
    if "pressureUnitsLabels" in units:
        return value / 0.145038
    if "unitsLabels" in units and "pressure" not in units:
        return (value - 32.0) / 1.8
    if "LoadUnitLabels" in units:
        return value / 0.145038 if value else value
    return value


def axes_of(name: str, tune: Tune, ini: Optional[Ini]) -> Tuple[str, str, str]:
    """(xBins, yBins, source) for a table/curve; empty strings when unknown."""
    if ini:
        a = ini.axes_for(name)
        if a:
            return a[0], a[1], "ini"
    a = builtin_axes(name, tune.constants)
    if a:
        return a[0], a[1], "built-in"
    return "", "", ""


def axis_values(tune: Tune, name: str) -> List[float]:
    c = tune.constants.get(name)
    if c is None or not isinstance(c.value, list):
        return []
    return c.flat()


def units_text(name: str, tune: Optional[Tune], ini: Optional[Ini]) -> str:
    raw = ""
    if tune and name in tune.constants:
        raw = tune.constants[name].units or ""
    if ini and name in ini.constants:
        ic = ini.constants[name]
        r = Resolver(ini, tune)
        return r.text(ic.units) if ic.units else unit_guess(raw, tune)
    return unit_guess(raw, tune)


def unit_guess(raw: str, tune: Optional[Tune]) -> str:
    if not raw.startswith("{"):
        return raw
    m = tune is None or metric(tune)
    if "pressureUnitsLabels" in raw:
        return "kPa" if m else "psi"
    if "unitsLabels" in raw:
        return "C" if m else "F"
    if "LoadUnitLabels" in raw:
        return "load (kPa or %)"
    return raw


def match_names(patterns: List[str], names) -> List[str]:
    out: List[str] = []
    names = list(names)
    lower = {n.lower(): n for n in names}
    for p in patterns:
        if p in names:
            hits = [p]
        elif p.lower() in lower:
            hits = [lower[p.lower()]]
        elif any(ch in p for ch in "*?["):
            hits = sorted(n for n in names if fnmatch.fnmatchcase(n.lower(), p.lower()))
        else:
            hits = sorted(n for n in names if p.lower() in n.lower())
        for h in hits:
            if h not in out:
                out.append(h)
    return out


def load_ini_arg(path: Optional[str]) -> Optional[Ini]:
    return load_ini(path) if path else None


def sig_note(tune: Tune, ini: Optional[Ini]) -> Optional[str]:
    if ini and tune.signature and ini.signature and tune.signature != ini.signature:
        a, b = signature_parts(tune.signature), signature_parts(ini.signature)
        if a["hash"] and a["hash"] == b["hash"] and a["board"] == b["board"]:
            return None  # same board and config layout, only the build date differs
        return (f"note: tune signature '{tune.signature}' differs from .ini signature "
                f"'{ini.signature}'; names, limits and options may not match this firmware.")
    return None


# --------------------------------------------------------------------------- info

KEY_FACTS = [
    ("Engine", ["engineType", "engineMake", "engineCode", "vehicleName"]),
    ("Geometry", ["cylindersCount", "displacement", "firingOrder", "twoStroke", "compressionRatio"]),
    ("Trigger", ["trigger_type", "trigger_customTotalToothCount", "trigger_customSkippedToothCount",
                 "skippedWheelOnCam", "globalTriggerAngleOffset", "triggerInputPins1", "camInputs1",
                 "vvtMode1"]),
    ("Fuel", ["fuelAlgorithm", "injectionMode", "crankingInjectionMode", "injector_flow",
              "injectorCompensationMode", "fuelReferencePressure", "stoichRatioPrimary",
              "isInjectionEnabled", "fuelClosedLoopCorrectionEnabled"]),
    ("Ignition", ["ignitionMode", "isIgnitionEnabled", "cranking_rpm"]),
    ("Air/sensors", ["map_sensor_type", "map_sensor_hwChannel", "isForcedInduction", "tps1_1AdcChannel",
                     "afr_hwChannel", "enableAemXSeries"]),
    ("Idle/ETB", ["idleMode", "etbFunctions1"]),
    ("Limits", ["rpmHardLimit", "cutFuelOnHardLimit", "cutSparkOnHardLimit", "useCltBasedRpmLimit",
                "boostCutPressure", "enableOilPressureProtect"]),
    ("Comms/logging", ["canReadEnabled", "canWriteEnabled", "canNbcType", "isSdCardEnabled",
                       "sdCardLogFrequency"]),
    ("Interface", ["useMetricOnInterface", "useLambdaOnInterface"]),
]


def cmd_info(a) -> int:
    tune = load_msq(a.tune)
    ini = load_ini_arg(a.ini)
    sp = signature_parts(tune.signature)
    out = {"file": a.tune, "signature": tune.signature, "parts": sp, "firmwareInfo": tune.firmware_info,
           "writtenBy": tune.author, "writeDate": tune.write_date, "constants": len(tune.constants)}
    if a.json:
        out["facts"] = {n: tune.get(n) for _, ns in KEY_FACTS for n in ns if n in tune.constants}
        print(json.dumps(out, indent=1, default=str))
        return 0
    print(f"file        {a.tune}")
    print(f"signature   {tune.signature or '(none)'}")
    if sp["date"]:
        print(f"  branch {sp['branch']}  build date {sp['date']}  board {sp['board']}  config hash {sp['hash']}")
    elif tune.signature:
        print("  old-style signature (pre-2021): no board or hash; find the .ini by release")
    if tune.firmware_info:
        print(f"firmware    {tune.firmware_info}")
    if tune.author or tune.write_date:
        print(f"written by  {tune.author}  {tune.write_date}")
    print(f"settings    {len(tune.constants)}")
    print("matching .ini:")
    if sp["hash"]:
        url = (f"https://rusefi.com/online/ini/rusefi/{sp['branch']}/{sp['date'].replace('-', '/')}/"
               f"{sp['board']}/{sp['hash']}.ini")
        print(f"  online      {url}")
    print("  local       TunerStudio project: projectCfg/mainController.ini (the .ini TS used for this project)")
    print("              ECU USB drive or rusEFI bundle: rusefi*.ini; source tree: firmware/tunerstudio/generated/rusefi_<board>.ini")
    n = sig_note(tune, ini)
    if n:
        print(n)
    elif ini:
        print(f"  given       {a.ini} (signature matches)")
    for title, names in KEY_FACTS:
        rows = [(n, tune.get(n)) for n in names if n in tune.constants]
        if not rows:
            continue
        print(f"{title}:")
        for n, v in rows:
            u = units_text(n, tune, ini) if not isinstance(v, str) else ""
            print(f"  {n:<34} {fmt(v)} {u}".rstrip())
    return 0


# --------------------------------------------------------------------------- show


def render_table(name: str, tune: Tune, ini: Optional[Ini], max_cols: int = 32) -> List[str]:
    c = tune.constants[name]
    x, y, src = axes_of(name, tune, ini)
    xs, ys = axis_values(tune, x), axis_values(tune, y)
    val = c.value
    rows, cols = len(val), len(val[0]) if val else 0
    lines = [f"{name}  [{rows}x{cols}] {units_text(name, tune, ini)}"
             + (f"  axes from {src}: x={x or '?'} y={y or '-'}" if src else "  (axes unknown)")]
    if cols == 1:
        # curve or axis
        lines.append(f"  {'idx':>4}  {x or 'x':>12}  {'value':>10}")
        for i, row in enumerate(val):
            xv = fmt(xs[i]) if i < len(xs) else "?"
            lines.append(f"  {i:>4}  {xv:>12}  {fmt(row[0], c.digits):>10}")
        return lines
    xu = units_text(x, tune, ini) if x else ""
    yu = units_text(y, tune, ini) if y else ""
    lines.append(f"  rows: {y or '?'} ({yu}), r0 = lowest, printed top = highest;  cols: {x or '?'} ({xu})")
    cells = [[fmt(v, c.digits) for v in row] for row in val]
    w = max([len(s) for r in cells for s in r] + [len(fmt(v)) for v in xs] + [4])
    head = " " * 14 + " ".join(f"{fmt(v):>{w}}" for v in xs[:max_cols])
    lines.append(head)
    for i in range(rows - 1, -1, -1):
        yl = fmt(ys[i]) if i < len(ys) else "?"
        lines.append(f"  r{i:<3}{yl:>8} |" + " ".join(f"{s:>{w}}" for s in cells[i][:max_cols]))
    if cols > max_cols:
        lines.append(f"  ({cols - max_cols} more columns not shown)")
    return lines


def cmd_show(a) -> int:
    tune = load_msq(a.tune)
    ini = load_ini_arg(a.ini)
    names = match_names(a.names, tune.constants)
    if not names:
        die(f"no setting matches {' '.join(a.names)} in {a.tune}")
    if a.json:
        print(json.dumps({n: {"value": tune.constants[n].value, "units": units_text(n, tune, ini),
                              "axes": axes_of(n, tune, ini)[:2]} for n in names[:a.limit]}, indent=1))
        return 0
    n = sig_note(tune, ini)
    if n:
        print(n)
    if len(names) > a.limit:
        print(f"{len(names)} matches; showing first {a.limit} (use --limit):")
    tables = 0
    for nm in names[:a.limit]:
        c = tune.constants[nm]
        if isinstance(c.value, list) and (len(names) == 1 or a.tables or tables < 3):
            tables += 1
            for line in render_table(nm, tune, ini):
                print(line)
        elif isinstance(c.value, list):
            print(f"{nm:<40} [{c.rows}x{c.cols}] (table; name it alone or use --tables to print)")
        else:
            print(f"{nm:<40} {fmt(c.value)} {units_text(nm, tune, ini) if not isinstance(c.value, str) else ''}".rstrip())
    return 0


# --------------------------------------------------------------------------- explain


def describe(ic, ini: Ini, tune: Optional[Tune]) -> List[str]:
    # Without a tune, resolve unit/limit expressions for the metric interface.
    r = Resolver(ini, tune, None if tune else {"useMetricOnInterface": 1.0})
    out = [f"{ic.name}"]
    shape = "x".join(str(s) for s in ic.shape) if ic.shape else "scalar"
    if ic.kind == "array" and len(ic.shape) == 2:
        shape += f" (file rows={ic.shape[0]} cols={ic.shape[1]}, row 0 = first yBins value)"
    loc = "PC-side variable (not in ECU)" if ic.pc else f"page {ic.page} offset {ic.offset}"
    out.append(f"  kind      {ic.kind} {ic.type} {shape}; {loc}")
    if ic.label or ic.dialog_title:
        out.append(f"  shown as  \"{ic.label}\" in dialog \"{ic.dialog_title}\"" if ic.label
                   else f"  shown in  \"{ic.dialog_title}\"")
    if ic.menu_paths:
        for p in ic.menu_paths[:4]:
            out.append(f"  menu      {p}")
    if ic.visible:
        out.append(f"  enabled/visible when  {ic.visible}")
    if ic.kind in ("scalar", "array"):
        u = r.text(ic.units) if ic.units else ""
        lo, hi = r.number(ic.lo), r.number(ic.hi)
        sc = r.number(ic.scale)
        units_raw = (f"  (depends on: {ic.units}" + ("; shown for Metric" if tune is None else "") + ")"
                     if ic.units.startswith("{") else "")
        out.append(f"  units     {u or '-'}{units_raw}")
        out.append(f"  limits    {fmt(lo) if lo is not None else ic.lo} .. {fmt(hi) if hi is not None else ic.hi}"
                   f"   step {fmt(sc) if sc is not None else ic.scale}   digits {ic.digits}")
    if ic.kind == "string":
        out.append(f"  max length {ic.length}")
    if ic.options:
        labs = [f"{i}={lab}" for i, lab in ic.options]
        src = f" (${ic.options_ref})" if ic.options_ref else ""
        if len(labs) > 40:
            out.append(f"  options{src}  {len(labs)} valid: " + ", ".join(labs[:40]) + ", ...")
        else:
            out.append(f"  options{src}  " + ", ".join(labs))
    ax = ini.axes_for(ic.name)
    if ax:
        out.append(f"  axes      x={ax[0]}" + (f"  y={ax[1]}" if ax[1] else ""))
    eds = ini.editors_for(ic.name)
    if eds:
        out.append(f"  editors   {', '.join(eds)}")
    if ic.name in ini.requires_power_cycle:
        out.append("  needs an ECU power cycle after change")
    if ic.name in ini.datalog:
        out.append(f"  datalog   \"{ini.datalog[ic.name].label}\"")
    if tune is not None and ic.name in tune.constants:
        v = tune.constants[ic.name].value
        out.append(f"  in tune   {fmt(v) if not isinstance(v, list) else f'table {len(v)}x{len(v[0]) if v else 0}'}")
    if ic.help:
        out.append("  help      " + ic.help.replace("\n", "\n            "))
    return out


def cmd_explain(a) -> int:
    if not a.ini:
        die("explain needs --ini (the .ini matching the tune's signature)")
    ini = load_ini(a.ini)
    tune = load_msq(a.tune) if a.tune else None
    found: List[str] = []
    for q in a.names:
        hits = match_names([q], ini.constants)
        if not hits or a.search:
            ql = q.lower()
            hits += [n for n, c in ini.constants.items()
                     if n not in hits and (ql in c.label.lower() or ql in c.help.lower()
                                           or ql in c.dialog_title.lower())]
        found += [h for h in hits if h not in found]
    # Output channels / log fields, so a log label can be explained too.
    oc_hits = []
    for q in a.names:
        ql = q.lower()
        for ch, e in ini.datalog.items():
            if ql == ch.lower() or ql == e.label.lower():
                oc_hits.append((ch, e))
    if not found and not oc_hits:
        die(f"nothing in {a.ini} matches {' '.join(a.names)} (name, label, help text or log label)")
    if len(found) > 1 and not a.all and len(found) > a.limit:
        print(f"{len(found)} matches (use --all or a narrower query):")
        for n in found[:200]:
            c = ini.constants[n]
            print(f"  {n:<44} {c.kind:<6} {c.label or c.dialog_title}")
        return 0
    if a.json:
        print(json.dumps([vars(ini.constants[n]) for n in found], indent=1, default=str))
        return 0
    for n in found:
        print("\n".join(describe(ini.constants[n], ini, tune)))
    for ch, e in oc_hits:
        oc = ini.output_channels.get(ch)
        print(f"log channel \"{e.label}\" = output channel `{ch}`"
              + (f"  units {oc.units}  scale {oc.scale}" if oc and oc.kind != "expr" else "")
              + (f"  computed: {oc.expr}" if oc and oc.kind == "expr" else ""))
    return 0


# --------------------------------------------------------------------------- diff


CELL_LIST_MAX = 24  # above this many changed cells, a table diff is summarised as a grid


def diff_tunes(ta: Tune, tb: Tune, ini: Optional[Ini], max_cells: int = 40,
               all_cells: bool = False) -> Tuple[List[str], List[dict]]:
    """Changed settings. Tables with more than CELL_LIST_MAX changed cells are summarised
    (uniform / axis on one line, else stats + largest changes + the new grid) unless all_cells."""
    lines, items = [], []
    names = sorted(set(ta.constants) | set(tb.constants))
    for n in names:
        ca, cb = ta.constants.get(n), tb.constants.get(n)
        if ca is None or cb is None:
            which = "only in B" if ca is None else "only in A"
            v = (cb or ca).value
            short = fmt(v) if not isinstance(v, list) else f"table {len(v)}x{len(v[0]) if v else 0}"
            lines.append(f"{which:<10} {n:<40} {short}")
            items.append({"name": n, "status": which, "value": v})
            continue
        va, vb = ca.value, cb.value
        if isinstance(va, list) and isinstance(vb, list):
            if len(va) != len(vb) or any(len(r1) != len(r2) for r1, r2 in zip(va, vb)):
                lines.append(f"shape      {n:<40} {len(va)}x{len(va[0]) if va else 0} -> {len(vb)}x{len(vb[0]) if vb else 0}")
                items.append({"name": n, "status": "shape"})
                continue
            cells = [(r, cidx, va[r][cidx], vb[r][cidx]) for r in range(len(va)) for cidx in range(len(va[r]))
                     if not _same(va[r][cidx], vb[r][cidx])]
            if not cells:
                continue
            x, y, _ = axes_of(n, tb, ini)
            xs, ys = axis_values(tb, x), axis_values(tb, y)
            cols = len(va[0])
            total = len(va) * cols
            head = (f"table      {n:<40} {len(cells)} of {total} cells changed"
                    + (f"  (rows={y}, cols={x})" if cols > 1 and x else (f"  (index={x})" if x else "")))
            d = cb.digits

            def where(r, cidx):
                if cols == 1:
                    return f"[{r}]" + (f" {x}={fmt(xs[r])}" if r < len(xs) else "")
                return (f"r{r} c{cidx}" + (f" {y}={fmt(ys[r])}" if r < len(ys) else "")
                        + (f" {x}={fmt(xs[cidx])}" if cidx < len(xs) else ""))

            flat_a = [v for row in va for v in row]
            flat_b = [v for row in vb for v in row]
            if all_cells or len(cells) <= CELL_LIST_MAX:
                lines.append(head)
                limit = len(cells) if all_cells else max_cells
                for r, cidx, a1, b1 in cells[:limit]:
                    lines.append(f"    {where(r, cidx):<46} {fmt(a1, d)} -> {fmt(b1, d)}")
                if len(cells) > limit:
                    lines.append(f"    ... {len(cells) - limit} more (use --cells)")
            elif len(set(flat_b)) == 1:
                was = (fmt(flat_a[0], d) if len(set(flat_a)) == 1 else f"{fmt(min(flat_a), d)}..{fmt(max(flat_a), d)}")
                lines.append(head + f"; now uniform {fmt(flat_b[0], d)} (was {was})")
            elif cols == 1:
                lines.append(head)
                lines.append("    old: " + " ".join(fmt(v, d) for v in flat_a))
                lines.append("    new: " + " ".join(fmt(v, d) for v in flat_b))
            else:
                deltas = [b1 - a1 for _, _, a1, b1 in cells]
                big = sorted(cells, key=lambda c: -abs(c[3] - c[2]))[:3]
                lines.append(head)
                lines.append(f"    change min {fmt(min(deltas))} max {fmt(max(deltas))} mean {sum(deltas) / len(deltas):.3g}; "
                             "largest: " + "; ".join(f"{where(r, c)} {fmt(a1, d)} -> {fmt(b1, d)}"
                                                    for r, c, a1, b1 in big))
                lines.append("    new table below; old values: rerun with --cells (or show the old tune)")
                lines.extend("    " + ln for ln in render_table(n, tb, ini)[1:])
            items.append({"name": n, "status": "cells", "cells": [
                {"row": r, "col": cidx, "a": a1, "b": b1} for r, cidx, a1, b1 in cells]})
        elif not _same(va, vb):
            u = units_text(n, tb, ini) if not isinstance(vb, str) else ""
            lines.append(f"value      {n:<40} {fmt(va)} -> {fmt(vb)} {u}".rstrip())
            items.append({"name": n, "status": "value", "a": va, "b": vb})
    return lines, items


def _same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) and math.isnan(b):
            return True
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


def cmd_diff(a) -> int:
    ta, tb = load_msq(a.a), load_msq(a.b)
    ini = load_ini_arg(a.ini)
    lines, items = diff_tunes(ta, tb, ini, a.max_cells, a.cells)
    if a.json:
        print(json.dumps({"a": ta.signature, "b": tb.signature, "changes": items}, indent=1, default=str))
        return 0
    if ta.signature != tb.signature:
        print(f"signature  {ta.signature} -> {tb.signature}  (different firmware: renamed or new settings show as only in A/B)")
    if not lines:
        print("no differences")
    for line in lines:
        print(line)
    return 0


# --------------------------------------------------------------------------- check

# Axes the firmware checks on start-up and on every Burn. A non-ascending axis makes the ECU
# refuse the tune (critical error; engine control does not start).
# [fw: controllers/engine_controller.cpp:649-806, util/math/efi_interpolation.h:63]
STRICT_AXES = [
    "injector_battLagCorrBattBins", "injector_battLagCorrPressBins", "veLoadBins", "veRpmBins",
    "secondVeLoadBins", "secondVeRpmBins", "lambdaLoadBins", "lambdaRpmBins", "cltFuelCorrBins",
    "iatFuelCorrBins", "injPhaseLoadBins", "injPhaseRpmBins", "tpsTpsAccelFromRpmBins",
    "tpsTpsAccelToRpmBins", "sparkDwellRpmBins", "ignitionLoadBins", "ignitionRpmBins",
    "secondIgnitionLoadBins", "secondIgnitionRpmBins", "ignitionCltCorrTempBins",
    "ignitionCltCorrLoadBins", "ignitionIatCorrTempBins", "ignitionIatCorrLoadBins",
    "crankingFuelBins", "crankingCycleBins", "crankingCycleFuelCltBins", "crankingTpsBins",
    "cltIdleRpmBins", "cltIdleCorrBins", "rpmIdleCorrBins", "boostOpenLoopLoadBins",
    "boostClosedLoopLoadBins", "boostRpmBins", "pedalToTpsPedalBins", "pedalToTpsRpmBins",
]
# Checked only when not "empty" (second value 0 means the feature was never filled in).
DEFAULTABLE_AXES = [
    "cltBoostCorrBins", "iatBoostCorrBins", "fuelLevelBins", "fuelTrimRpmBins", "fuelTrimLoadBins",
    "maxKnockRetardRpmBins", "maxKnockRetardLoadBins", "tractionControlSlipBins",
    "tractionControlSpeedBins", "tpsTspCorrValuesBins", "injectorStagingLoadBins",
    "injectorStagingRpmBins", "ignTrimRpmBins", "ignTrimLoadBins", "mapEstimateTpsBins",
    "mapEstimateRpmBins", "scriptCurve1Bins", "scriptCurve2Bins", "scriptCurve3Bins",
    "scriptCurve4Bins", "scriptCurve5Bins", "scriptCurve6Bins", "iacCoastingRpmBins",
    "idleVeRpmBins", "idleVeLoadBins", "idleAdvanceBins", "alsIgnRetardLoadBins",
    "alsIgnRetardrpmBins", "alsFuelAdjustmentLoadBins", "alsFuelAdjustmentrpmBins",
]
# (axes, condition) pairs: strict only when the feature is in use.
CONDITIONAL_AXES = [
    (["mafDecodingBins"], lambda t: not pin_unset(t.get("mafAdcChannel")) or not pin_unset(t.get("maf2AdcChannel")),
     "a MAF input is set"),
    (["vvtTable1LoadBins", "vvtTable1RpmBins"], lambda t: not pin_unset(t.get("camInputs1")), "camInputs1 is set"),
    (["vvtTable2LoadBins", "vvtTable2RpmBins"], lambda t: not pin_unset(t.get("camInputs2")), "camInputs2 is set"),
    (["minimumOilPressureBins"], lambda t: bool(is_on(t, "enableOilPressureProtect")), "oil pressure protection is on"),
    (["vrThreshold1_rpmBins"], lambda t: not pin_unset(t.get("vrThreshold1_pin")), "vrThreshold1_pin is set"),
    (["vrThreshold2_rpmBins"], lambda t: not pin_unset(t.get("vrThreshold2_pin")), "vrThreshold2_pin is set"),
]

# Axes the firmware does not validate but reads in normal running (name -> "in use" test).
USED_UNVALIDATED_AXES = {
    "postCrankingDurationBins": lambda t: True,   # after-start enrichment [fw: controllers/algo/fuel_math.cpp:440-446]
    "postCrankingCLTBins": lambda t: True,
    "cltRevLimitRpmBins": lambda t: bool(is_on(t, "useCltBasedRpmLimit")),  # [fw: controllers/limp_manager.cpp:70]
}

# Limits worth a warning; other out-of-limit values are reported as info (often unused features
# whose firmware default sits outside the .ini range, e.g. MAF bins padded with 2016..2041).
LIMIT_SKIP = {"byFirmwareVersion", "calibrationBirthday"}

# MAP sensor presets: (low V, low kPa, high V, high kPa) [fw: init/sensor/init_map.cpp:47-79]
MAP_PRESETS = {
    "DENSO183": (0, -6.64, 5, 182.78), "MPX4100": (0.306, 20, 4.897, 105), "MPX4250": (0.204, 20, 4.896, 250),
    "MPX4250A": (0.204, 20, 4.896, 250), "NEON_2003": (0.4, 15.34, 4.5, 100), "22012AA090": (0, 0, 5, 200),
    "GM 3 Bar": (0.631, 40, 4.914, 304), "GM 2 Bar": (0, 8.8, 5, 208), "GM 1 Bar": (0, 10, 5, 105),
    "Toyota 89420-02010": (1.7, 33.32, 3.7, 100), "Mazda1Bar": (0, 2.5, 5, 117),
    "Bosch 2.5": (0.4, 20, 4.65, 250), "MPXH6400": (0.2, 20, 4.8, 400), "MPXH6300": (1.0, 60, 4.5, 270),
    "Bosch 3 Bar": (0.39, 11, 4.65, 310),
}

# Pins: option lists these macros come from are physical pins.
PIN_REFS = {"output_pin_e_list", "brain_input_pin_e_list", "switch_input_pin_e_list", "gpio_list"}
PIN_NAME = re.compile(r"(Pin|Pins\d*|pin|Pins\d+|_pin|Inputs\d+)$|^triggerInputPins\d|^camInputs\d|^injectionPins\d|^ignitionPins\d")
CORE_PIN = re.compile(r"^(injectionPins|ignitionPins|triggerInputPins|camInputs)\d")

# Neighbour-jump heuristics [assumed]: thresholds a human would look at, not firmware rules.
JUMP_RULES = {
    "veTable": ("rel", 0.20), "secondVeTable": ("rel", 0.20),
    "ignitionTable": ("abs", 8.0), "lambdaTable": ("rel", 0.12),
}


class Finding:
    def __init__(self, sev: str, cid: str, title: str, evidence: str, why: str, cite: str):
        self.sev, self.id, self.title, self.evidence, self.why, self.cite = sev, cid, title, evidence, why, cite

    def as_dict(self):
        return {"severity": self.sev, "id": self.id, "title": self.title, "evidence": self.evidence,
                "why": self.why, "cite": self.cite}


def ascending_problem(vals: List[float]) -> Optional[int]:
    for i in range(len(vals) - 1):
        a, b = vals[i], vals[i + 1]
        if not (a < b) or math.isnan(a) or math.isnan(b):
            return i
    return None


def run_checks(tune: Tune, ini: Optional[Ini]) -> List[Finding]:
    F: List[Finding] = []
    t = tune
    has = t.constants.__contains__

    def num(n):
        v = t.get(n)
        return v if isinstance(v, float) else None

    # 1. axis order
    def axis_check(names, sev, why_suffix=""):
        for n in names:
            vals = axis_values(t, n)
            if len(vals) < 2:
                continue
            i = ascending_problem(vals)
            if i is not None:
                F.append(Finding(sev, "axis-order", f"{n} is not strictly ascending",
                                 f"{n}[{i}]={fmt(vals[i])} >= {n}[{i + 1}]={fmt(vals[i + 1])}; all: "
                                 + " ".join(fmt(v) for v in vals),
                                 "The ECU validates this axis at boot and on Burn and refuses the whole tune "
                                 "(critical error, no engine control) until it is fixed." + why_suffix,
                                 FW + "controllers/engine_controller.cpp:649, util/math/efi_interpolation.h:63"))
    axis_check(STRICT_AXES, "error")
    for n in DEFAULTABLE_AXES:
        vals = axis_values(t, n)
        if len(vals) >= 2 and vals[1] != 0:
            axis_check([n], "error", " (an all-zero axis is accepted as 'feature unused').")
    for names, cond, label in CONDITIONAL_AXES:
        if cond(t):
            axis_check(names, "error", f" Checked because {label}.")
    seen = set(STRICT_AXES) | set(DEFAULTABLE_AXES) | {n for ns, _, _ in CONDITIONAL_AXES for n in ns}
    for n, c in t.constants.items():
        if n in seen or c.cols != 1 or not re.search(r"Bins|bins", n):
            continue
        vals = c.flat()
        if len(vals) >= 2 and any(vals) and ascending_problem(vals) is not None:
            i = ascending_problem(vals)
            used = USED_UNVALIDATED_AXES.get(n)
            in_use = used is not None and used(t)
            extra = ""
            if n == "postCrankingDurationBins":
                extra = (" The firmware default itself is 0,40,80,80,120,160 (a linear 0..150 curve rounded "
                         "to 40), so most tunes carry this until someone edits it.")
            F.append(Finding("warn" if in_use else "info", "axis-order-other", f"{n} is not strictly ascending",
                             f"{n}[{i}]={fmt(vals[i])}, [{i + 1}]={fmt(vals[i + 1])}; all: "
                             + " ".join(fmt(v) for v in vals),
                             "Not validated at boot, but table lookups assume ascending bins; values between the "
                             "equal/descending pair are not usable." + ("" if in_use else
                             " Only matters if the feature using this axis is active.") + extra,
                             FW + "util/math/efi_interpolation.h:29"
                             + (", controllers/algo/defaults/default_cranking.cpp:28" if extra else "")))

    # 2. firing order vs cylinders
    fo, cyl = t.get("firingOrder"), num("cylindersCount")
    if isinstance(fo, str) and cyl is not None:
        n = 1 if fo.lower().startswith("one") else len(re.findall(r"\d+", fo))
        if n and int(cyl) != n:
            F.append(Finding("error", "firing-order", "firing order does not match cylinder count",
                             f"firingOrder={fo!r} has {n} cylinders, cylindersCount={int(cyl)}",
                             "Firmware raises 'Wrong cyl count for firing order' and cannot schedule events.",
                             FW + "controllers/math/firing_order.cpp:263"))

    # 3. pin conflicts
    pins: Dict[str, List[str]] = {}
    hb: List[str] = []
    for n, c in t.constants.items():
        v = c.value
        if not isinstance(v, str) or pin_unset(v):
            continue
        if ini and n in ini.constants:
            if ini.constants[n].options_ref not in PIN_REFS:
                continue
        elif not PIN_NAME.search(n) or n.endswith("Mode"):
            continue
        pins.setdefault(v, []).append(n)
    for pin, users in sorted(pins.items()):
        if len(users) < 2:
            continue
        core = all(CORE_PIN.match(u) for u in users)
        if all(re.match(r"^(etbIo|stepperDcIo)\d", u) for u in users):
            hb.append(f"{pin}: {', '.join(users)}")
            continue
        F.append(Finding("error" if core else "warn", "pin-conflict", f"pin {pin!r} assigned to {len(users)} settings",
                         ", ".join(users),
                         "When both functions start, the pin registry raises a critical error "
                         "('Pin ... required by ... but is used by ...') and the second function does not get "
                         "the pin. Harmless only if one of the functions is never enabled.",
                         FW + "hw_layer/pin_repository.cpp:67"))

    if hb:
        F.append(Finding("info", "hbridge-shared", "H-bridge pins shared by ETB and DC idle stepper settings",
                         "; ".join(hb[:6]) + (" ..." if len(hb) > 6 else ""),
                         "Normal on boards whose H-bridges can drive either an electronic throttle or an idle "
                         "stepper; only one may be used (see hbridge-etb-and-stepper).", "ini: [Constants]"))
    if is_on(t, "useHbridgesToDriveIdleStepper"):
        used = [f"etbFunctions{i}={t.get(f'etbFunctions{i}')}" for i in (1, 2)
                if isinstance(t.get(f"etbFunctions{i}"), str) and t.get(f"etbFunctions{i}") != "None"]
        if used:
            F.append(Finding("error", "hbridge-etb-and-stepper", "H-bridge stepper idle and a DC (ETB) function both set",
                             "useHbridgesToDriveIdleStepper=yes, " + ", ".join(used),
                             "On uaEFI boards the firmware refuses the tune ('Cannot use H-bridge for stepper while "
                             "DC function is selected'); elsewhere both drivers fight over the same bridge.",
                             FW + "controllers/actuators/electronic_throttle.cpp:1168-1177, "
                             "controllers/engine_controller.cpp:576"))

    # 4. ini limits and options
    if ini:
        r = Resolver(ini, t)
        out_of_range = []
        for n, c in t.constants.items():
            ic = ini.constants.get(n)
            if not ic:
                continue
            if ic.options and isinstance(c.value, str):
                if c.value not in ic.option_labels():
                    F.append(Finding("error", "bad-option", f"{n} has a value the .ini does not offer",
                                     f"{n}={c.value!r}; valid: {', '.join(ic.option_labels()[:12])}"
                                     + (" ..." if len(ic.options) > 12 else ""),
                                     "TunerStudio cannot show or write this value; the tune may be from another "
                                     "firmware or board.", "ini: [Constants]"))
                continue
            if ic.kind not in ("scalar", "array"):
                continue
            lo, hi = r.number(ic.lo), r.number(ic.hi)
            vals = c.flat() if isinstance(c.value, list) else ([c.value] if isinstance(c.value, float) else [])
            bad = [v for v in vals if (lo is not None and v < lo - 1e-6) or (hi is not None and v > hi + 1e-6)]
            if bad:
                out_of_range.append((n, lo, hi, bad))
        if out_of_range:
            zero = [x for x in out_of_range if all(v == 0 for v in x[3])]
            real = [x for x in out_of_range if x not in zero]
            core = set(STRICT_AXES) | {n for _, ns in KEY_FACTS for n in ns} | set(JUMP_RULES)
            for n, lo, hi, bad in real:
                if n in LIMIT_SKIP:
                    continue
                F.append(Finding("warn" if n in core else "info", "limit", f"{n} outside .ini limits {fmt(lo)}..{fmt(hi)}",
                                 f"{len(bad)} value(s), e.g. {fmt(bad[0])}",
                                 "TunerStudio marks values outside the .ini limits and will not let you type "
                                 "them; check whether the setting is wrong or belongs to another firmware.",
                                 "ini: [Constants]"))
            if zero:
                F.append(Finding("info", "limit-zero", f"{len(zero)} setting(s) are 0 but the .ini minimum is above 0",
                                 ", ".join(f"{n} (min {fmt(lo)})" for n, lo, hi, bad in zero[:25])
                                 + (" ..." if len(zero) > 25 else ""),
                                 "Usually features never configured (firmware defaults leave them at 0). Matters "
                                 "only if the feature is used.", "ini: [Constants]"))

    # 5. rev limiter
    fuel_cut, spark_cut = is_on(t, "cutFuelOnHardLimit"), is_on(t, "cutSparkOnHardLimit")
    if fuel_cut is False and spark_cut is False:
        F.append(Finding("warn", "rev-limit-off", "hard rev limit cuts neither fuel nor spark",
                         "cutFuelOnHardLimit=no, cutSparkOnHardLimit=no",
                         "The user RPM limit (rpmHardLimit / CLT-based limit) then has no effect.",
                         FW + "controllers/limp_manager.cpp:141-148"))
    lim = num("rpmHardLimit")
    if is_on(t, "useCltBasedRpmLimit"):
        cl = axis_values(t, "cltRevLimitRpm")
        lim = max(cl) if cl else lim
    if lim is not None and lim > 0:
        for bins in ("veRpmBins", "ignitionRpmBins", "lambdaRpmBins"):
            vals = axis_values(t, bins)
            if vals and lim > vals[-1]:
                F.append(Finding("warn", "rev-limit-bins", f"rev limit above the last {bins} value",
                                 f"limit {fmt(lim)} rpm, last {bins} = {fmt(vals[-1])}",
                                 "Between the last bin and the limit the table value is held flat, so fuel/timing "
                                 "there is not tuned.",
                                 "lib: util/include/rusefi/interpolation.h:47; " + FW + "controllers/limp_manager.cpp:70"))
    elif lim is not None and lim <= 0 and (fuel_cut or spark_cut):
        F.append(Finding("warn", "rev-limit-zero", "rpmHardLimit is 0", "rpmHardLimit=0",
                         "Every RPM is above the limit: the engine is cut as soon as it turns.",
                         FW + "controllers/limp_manager.cpp:70-75"))

    # 6. MAP sensor range
    mtype = t.get("map_sensor_type")
    smax = None
    if isinstance(mtype, str) and not pin_unset(t.get("map_sensor_hwChannel")):
        if mtype == "Custom":
            hv, lv = num("map_sensor_highValue"), num("map_sensor_lowValue")
            if hv is not None:
                smax = max(to_native(t, "map_sensor_highValue", hv, ini),
                           to_native(t, "map_sensor_lowValue", lv, ini) if lv is not None else -1e9)
        elif mtype in MAP_PRESETS:
            p = MAP_PRESETS[mtype]
            smax = max(p[1], p[3])
    if smax is not None:
        fuel_alg = t.get("fuelAlgorithm")
        sd = isinstance(fuel_alg, str) and fuel_alg.lower().startswith("speed density")
        targets = []
        if sd:
            vb = axis_values(t, "veLoadBins")
            if vb:
                targets.append(("veLoadBins (last)", to_native(t, "veLoadBins", vb[-1], ini)))
        bc = num("boostCutPressure")
        if bc:
            targets.append(("boostCutPressure", to_native(t, "boostCutPressure", bc, ini)))
        if is_on(t, "isBoostControlEnabled") and str(t.get("boostType", "")).lower().startswith("open + closed"):
            bt = axis_values(t, "boostTableClosedLoop")
            if bt:
                targets.append(("boostTableClosedLoop (max target)", to_native(t, "boostTableClosedLoop", max(bt), ini)))
        for what, kpa in targets:
            if kpa > smax + 0.5:
                sev = "error" if what == "boostCutPressure" else "warn"
                F.append(Finding(sev, "map-range", f"{what} is above what the MAP sensor can read",
                                 f"{what} = {kpa:.0f} kPa, sensor '{mtype}' reads at most about {smax:.0f} kPa",
                                 "Above the sensor's top the reading saturates: fuel is computed for the clamped "
                                 "pressure (lean), boost control cannot see overboost"
                                 + (", and this boost cut can never trigger" if what == "boostCutPressure" else "") + ".",
                                 FW + "init/sensor/init_map.cpp:44-91"))

    # 7. protections that silently do nothing
    if is_on(t, "enableOilPressureProtect") and pin_unset(t.get("oilPressure_hwChannel")):
        F.append(Finding("warn", "oil-protect-no-sensor", "oil pressure protection on, but no oil pressure input",
                         "enableOilPressureProtect=yes, oilPressure_hwChannel=" + fmt(t.get("oilPressure_hwChannel")),
                         "The check runs only while a valid oil pressure reading exists, so it never cuts. "
                         "(A CAN or Lua oil pressure source would also count.)",
                         FW + "controllers/limp_manager.cpp:230"))
    if (is_on(t, "isForcedInduction") or is_on(t, "isBoostControlEnabled")) and num("boostCutPressure") == 0:
        F.append(Finding("warn", "boost-cut-off", "no overboost fuel cut",
                         "boostCutPressure=0 with forced induction / boost control enabled",
                         "0 disables the boost cut. Overboost from a stuck wastegate is then not limited.",
                         FW + "controllers/limp_manager.cpp:181-200"))
    if is_on(t, "isInjectionEnabled") is False:
        F.append(Finding("info", "injection-off", "injection is disabled", "isInjectionEnabled=disabled",
                         "No fuel is injected at all.", FW + "controllers/limp_manager.cpp:102"))
    if is_on(t, "isIgnitionEnabled") is False:
        F.append(Finding("info", "ignition-off", "ignition is disabled", "isIgnitionEnabled=disabled",
                         "No spark at all.", FW + "controllers/limp_manager.cpp:103"))

    # 8. closed loop / CAN wideband
    if is_on(t, "enableAemXSeries") and (is_on(t, "canReadEnabled") is False or is_on(t, "canWriteEnabled") is False):
        F.append(Finding("error", "can-wideband-needs-can", "CAN wideband enabled with CAN read or write off",
                         f"enableAemXSeries=yes, canReadEnabled={fmt(t.get('canReadEnabled'))}, "
                         f"canWriteEnabled={fmt(t.get('canWriteEnabled'))}",
                         "Firmware raises a critical error: 'CAN read and write are required to use CAN wideband'.",
                         FW + "init/sensor/init_lambda.cpp:51-54"))
    if is_on(t, "fuelClosedLoopCorrectionEnabled") and pin_unset(t.get("afr_hwChannel")) \
            and not is_on(t, "enableAemXSeries"):
        F.append(Finding("warn", "stft-no-sensor", "closed-loop fuel on, but no lambda input configured",
                         "fuelClosedLoopCorrectionEnabled=enabled, afr_hwChannel unset, enableAemXSeries=no",
                         "Short-term trim needs a Lambda 1 reading; with no analog or CAN wideband it can only "
                         "come from Lua. Otherwise trims stay inactive.",
                         FW + "init/sensor/init_lambda.cpp:47-76"))

    # 8b. mixture table in the wrong unit for the interface flag
    for n in sorted(MIXTURE_TABLES):
        vals = axis_values(t, n)
        bad = [v for v in vals if mixture_problem(n, v, t)]
        if bad:
            unit = "AFR" if is_afr(t) else "lambda"
            F.append(Finding("error", "mixture-units", f"{n} values do not fit its {unit} display",
                             f"useLambdaOnInterface={fmt(t.get('useLambdaOnInterface'))}; {len(bad)} of {len(vals)} "
                             f"cells implausible (AFR < {AFR_MIN:g} or lambda > {LAMBDA_MAX:g}), e.g. {fmt(bad[0])}",
                             f"The .msq holds {n} in the interface unit: AFR = lambda x {LAMBDA_TABLE_STOICH:g}. "
                             "A table typed in the other unit asks for a mixture far off target. "
                             "[assumed: plausibility bounds]", "ini: [Constants] lambdaTable scale"))

    # 9. firmware validation rules
    emin, emax = num("etbMinimumPosition"), num("etbMaximumPosition")
    if emin is not None and emax is not None and emin + 1 >= emax:
        F.append(Finding("error", "etb-min-max", "ETB minimum/maximum position overlap",
                         f"etbMinimumPosition={fmt(emin)}, etbMaximumPosition={fmt(emax)}",
                         "Firmware refuses the tune ('Broken ETB min/max').",
                         FW + "controllers/engine_controller.cpp:584"))
    kf = num("knockFrequency")
    if is_on(t, "enableSoftwareKnock") and kf and 0 < kf < 100:
        F.append(Finding("error", "knock-frequency-units", "knock frequency looks like kHz, setting is Hz",
                         f"knockFrequency={fmt(kf)}", "Firmware refuses the tune when software knock is on.",
                         FW + "controllers/engine_controller.cpp:592"))
    vcc = num("adcVcc")
    if vcc is not None and (vcc > 5.0 or vcc < 1.0):
        F.append(Finding("error", "adc-vcc", "ADC reference voltage outside 1..5 V", f"adcVcc={fmt(vcc)}",
                         "Firmware refuses the tune ('Invalid ADC vRef voltage').",
                         FW + "controllers/engine_controller.cpp:642"))
    fl = num("injector_flow")
    if fl is not None and not fl > 0:
        F.append(Finding("error", "injector-flow", "injector flow is not positive", f"injector_flow={fmt(fl)}",
                         "Firmware refuses the tune ('Primary injector flow must be positive').",
                         FW + "controllers/engine_controller.cpp:610"))
    if is_on(t, "enableStagedInjection") and not (num("injectorSecondary_flow") or 0) > 0:
        F.append(Finding("error", "injector-flow-secondary", "staged injection on, secondary flow not positive",
                         f"injectorSecondary_flow={fmt(t.get('injectorSecondary_flow'))}",
                         "Firmware refuses the tune.", FW + "controllers/engine_controller.cpp:614-618"))
    lobes = num("hpfpCamLobes")
    hp = axis_values(t, "hpfpLobeProfileAngle")
    if lobes and lobes > 0 and hp and abs(hp[-1] - 360.0 / lobes) > 0.01:
        F.append(Finding("error", "hpfp-lobe", "last HPFP lobe profile angle must equal 360 / lobes",
                         f"hpfpCamLobes={fmt(lobes)}, last hpfpLobeProfileAngle={fmt(hp[-1])}, expected {360 / lobes:g}",
                         "On GDI builds the firmware refuses the tune.", FW + "controllers/engine_controller.cpp:520-531"))

    # 10. injection phase without cam
    cams = [t.get(f"camInputs{i}") for i in range(1, 5) if has(f"camInputs{i}")]
    no_cam = all(pin_unset(c) for c in cams) if cams else False
    trig = str(t.get("trigger_type", ""))
    four = str(t.get("twoStroke", "Four Stroke")).lower().startswith("four")
    crank_wheel = trig.lower().startswith("custom toothed wheel") and \
        str(t.get("skippedWheelOnCam", "On crankshaft")).lower().startswith("on crank")
    if no_cam and four and crank_wheel:
        if str(t.get("injectionMode", "")).lower() == "sequential":
            F.append(Finding("warn", "sequential-no-phase", "sequential injection with no cam input on a crank wheel",
                             f"injectionMode=Sequential, trigger_type={trig!r} on crankshaft, no camInputs",
                             "Engine phase is never known. The firmware keeps sequential as configured, so each "
                             "pulse lands either where intended or 360 deg away (guess). Use Batch, or add a cam sensor.",
                             FW + "controllers/algo/engine.cpp:613-625"))
        if str(t.get("ignitionMode", "")).lower() == "individual coils":
            F.append(Finding("info", "coils-no-phase", "individual coils with no phase information",
                             "ignitionMode=Individual Coils, no cam input",
                             "Without phase sync the firmware fires as wasted spark; coils on adjacent pairs must "
                             "tolerate that.", FW + "controllers/math/engine_math.cpp:82-88"))

    # 11. cranking rpm vs idle target
    cr = num("cranking_rpm")
    idle = [v for v in axis_values(t, "cltIdleRpm") if v > 0]
    if cr and idle and cr >= min(idle):
        F.append(Finding("warn", "cranking-rpm", "cranking_rpm is at or above an idle RPM target",
                         f"cranking_rpm={fmt(cr)}, lowest cltIdleRpm={fmt(min(idle))}",
                         "Below cranking_rpm the engine is treated as cranking (cranking fuel, dwell, idle "
                         "position). An engine idling at or under it never leaves cranking mode.",
                         FW + "controllers/engine_cycle/rpm_calculator.h:30-34"))

    # 12. values still at firmware default that are engine-specific
    defaults = [("injector_flow", 200.0, FW + "controllers/algo/defaults/default_fuel.cpp:378"),
                ("displacement", 2.0, FW + "controllers/algo/defaults/default_base_engine.cpp:339")]
    for n, dv, cite in defaults:
        v = num(n)
        if v is not None and abs(v - dv) < 1e-6:
            F.append(Finding("warn", "at-default", f"{n} is still the firmware default {fmt(dv)}",
                             f"{n}={fmt(v)}", "This must match the actual engine/injector; confirm it was set on purpose.",
                             cite))
    if trig.lower().startswith("custom toothed wheel") and num("trigger_customTotalToothCount") == 60 \
            and num("trigger_customSkippedToothCount") == 2 and num("globalTriggerAngleOffset") == 0:
        F.append(Finding("info", "at-default", "trigger is default 60-2 with 0 deg offset",
                         "trigger_type custom 60-2, globalTriggerAngleOffset=0",
                         "Default trigger; the offset must be set with a timing light for this engine.",
                         FW + "controllers/algo/defaults/default_base_engine.cpp:470"))

    # 13. neighbour jumps [assumed]
    for n, (mode, thr) in JUMP_RULES.items():
        c = t.constants.get(n)
        if not c or not isinstance(c.value, list) or len(c.value) < 2:
            continue
        x, y, _ = axes_of(n, t, ini)
        xs, ys = axis_values(t, x), axis_values(t, y)
        jumps = []
        val = c.value
        for r in range(len(val)):
            for k in range(len(val[r])):
                for rr, kk in ((r + 1, k), (r, k + 1)):
                    if rr >= len(val) or kk >= len(val[rr]):
                        continue
                    a1, b1 = val[r][k], val[rr][kk]
                    d = abs(a1 - b1) if mode == "abs" else (abs(a1 - b1) / max(abs(a1), abs(b1), 1e-9))
                    if d > thr:
                        jumps.append((d, r, k, rr, kk, a1, b1))
        if jumps:
            jumps.sort(reverse=True)
            ex = []
            for d, r, k, rr, kk, a1, b1 in jumps[:3]:
                ex.append(f"r{r}c{k}={fmt(a1, c.digits)} vs r{rr}c{kk}={fmt(b1, c.digits)}"
                          + (f" (load {fmt(ys[r])}, rpm {fmt(xs[k])})" if r < len(ys) and k < len(xs) else ""))
            lim_s = f">{thr:g} {'deg' if mode == 'abs' else 'relative'}"
            # A step this big is a typo or corruption, not a rough table: 2x fuel, or 3x the angle limit.
            worst = jumps[0][0]
            sev = ("error" if worst >= 0.5 else "info") if mode != "abs" else ("warn" if worst >= 3 * thr else "info")
            F.append(Finding(sev, "table-jump", f"{n}: {len(jumps)} neighbour step(s) {lim_s}",
                             "; ".join(ex),
                             "[assumed] Large steps between neighbouring cells usually mean an untuned or mistyped "
                             "cell; the engine sees a jump when crossing it. Threshold is a review heuristic.",
                             "assumed"))
    order = {"error": 0, "warn": 1, "info": 2}
    F.sort(key=lambda f: (order.get(f.sev, 3), f.id, f.title))
    return F


COLLAPSE_OVER = 5


def ini_mismatch(tune: Tune, ini: Optional[Ini]) -> Optional[Finding]:
    if not ini or not tune.signature or not ini.signature:
        return None
    a, b = signature_parts(tune.signature), signature_parts(ini.signature)
    if a["board"] == b["board"] and a["hash"] == b["hash"] and a["board"]:
        return None
    if tune.signature == ini.signature:
        return None
    what = "board" if a["board"] != b["board"] else "config hash"
    return Finding("warn", "ini-mismatch", f".ini is for a different {what} than the tune",
                   f"tune {tune.signature!r}, .ini {ini.signature!r}",
                   "Option lists (pins especially), limits and names come from the .ini, so bad-option and "
                   "limit findings may be artefacts. Get the .ini for the tune signature (see `info`).",
                   "ini: [TunerStudio] signature")


def collapse(F: List[Finding]) -> List[Finding]:
    """Fold more than COLLAPSE_OVER findings with the same id into one, keeping the worst severity."""
    order = {"error": 0, "warn": 1, "info": 2}
    groups: Dict[str, List[Finding]] = {}
    for f in F:
        groups.setdefault(f.id, []).append(f)
    out: List[Finding] = []
    done = set()
    for f in F:
        g = groups[f.id]
        if len(g) <= COLLAPSE_OVER:
            out.append(f)
            continue
        if f.id in done:
            continue
        done.add(f.id)
        sev = min((x.sev for x in g), key=lambda v: order.get(v, 3))
        ex = "; ".join(x.title for x in g[:5])
        out.append(Finding(sev, f.id, f"{len(g)} findings of this kind (use --all to list each)",
                           f"e.g. {ex}", g[0].why, g[0].cite))
    return out


def cmd_check(a) -> int:
    tune = load_msq(a.tune)
    ini = load_ini_arg(a.ini)
    F = run_checks(tune, ini)
    mm = ini_mismatch(tune, ini)
    if not a.all:
        F = collapse(F)
    if mm:
        F.insert(0, mm)
    levels = {"info": 2, "warn": 1, "error": 0}
    F = [f for f in F if levels[f.sev] <= levels[a.min_severity]]
    if a.json:
        print(json.dumps({"signature": tune.signature, "ini": bool(ini),
                          "findings": [f.as_dict() for f in F]}, indent=1))
    else:
        if not ini:
            print("note: no --ini given; .ini limit/option checks skipped, pins found by name.")
        counts = {s: sum(1 for f in F if f.sev == s) for s in ("error", "warn", "info")}
        print(f"{tune.signature or a.tune}: {counts['error']} error, {counts['warn']} warn, {counts['info']} info")
        for f in F:
            print(f"[{f.sev.upper()}] {f.id}: {f.title}")
            print(f"    evidence: {f.evidence}")
            print(f"    why: {f.why}")
            print(f"    source: [{f.cite}]" if f.cite != "assumed" else "    source: [assumed]")
    return 1 if any(f.sev == "error" for f in F) else 0


# --------------------------------------------------------------------------- apply

_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|NaN|-?Infinity")


def _format_like(v: float, digits: Optional[int], old: str, tol: float = 0.0) -> str:
    """Text for v in the style of the old token, with enough decimals that it reads back as v
    (within tol, or 1e-9 relative). The msq digits attribute is display only."""
    tol = max(tol, 1e-9 * max(1.0, abs(v)))
    d = max(digits or 0, 0)
    while d < 10 and abs(round(v, d) - v) > tol:
        d += 1
    if d == 0:
        s = str(int(round(v)))
        return s + ".0" if re.fullmatch(r"-?\d+\.0+", old) else s
    s = f"{round(v, d):.{d}f}".rstrip("0")
    if s.endswith("."):
        s = s[:-1] if "." not in old else s + "0"
    return s


def _step(name: str, ini: Optional[Ini], tune: Tune) -> Optional[float]:
    """Storage step of an integer-typed setting (display units), None for floats/unknown."""
    if not ini or name not in ini.constants:
        return None
    ic = ini.constants[name]
    if ic.type.startswith("F") or ic.kind not in ("scalar", "array"):
        return None
    sc = Resolver(ini, tune).number(ic.scale)
    return abs(sc) if sc else None


def _integer_only(name: str, ini: Optional[Ini], tune: Tune) -> bool:
    """Integer field whose scale has no fraction (cylindersCount, RPM in steps of 20...).
    Without an .ini: a field the .msq shows with 0 digits."""
    if ini and name in ini.constants:
        st = _step(name, ini, tune)
        return st is not None and abs(st - round(st)) < 1e-9
    c = tune.constants.get(name)
    return c is not None and c.digits == 0


def _quantize(name: str, v: float, ini: Optional[Ini], tune: Tune) -> float:
    """Snap a display value to what the ECU can store (raw integer * scale) for integer types."""
    if not ini or name not in ini.constants:
        return v
    st = _step(name, ini, tune)
    if not st:
        return v
    tr = Resolver(ini, tune).number(ini.constants[name].translate) or 0.0
    return round((round(v / st - tr) + tr) * st, 9)


# Absolute mixture tables: AFR (x LAMBDA_TABLE_STOICH) or lambda depending on useLambdaOnInterface.
MIXTURE_TABLES = {"lambdaTable"}
AFR_MIN, LAMBDA_MAX = 6.0, 2.0


def mixture_problem(name: str, v: float, tune: Tune) -> Optional[str]:
    """Plausibility of an absolute mixture value in the tune's interface unit."""
    if name not in MIXTURE_TABLES:
        return None
    if is_afr(tune) and v < AFR_MIN:
        return (f"{fmt(v)} looks like lambda, but this tune shows {name} as AFR "
                f"(= lambda x {LAMBDA_TABLE_STOICH:g}); give AFR, e.g. {0.85 * LAMBDA_TABLE_STOICH:.1f} for lambda 0.85")
    if not is_afr(tune) and v > LAMBDA_MAX:
        return (f"{fmt(v)} looks like AFR, but this tune shows {name} as lambda; "
                f"give lambda, e.g. {12.5 / LAMBDA_TABLE_STOICH:.2f} for AFR 12.5")
    return None


UNIT_FLAGS = ("useLambdaOnInterface", "useMetricOnInterface")


def prepare_number(name: str, v, ini: Optional[Ini], tune: Tune) -> Tuple[float, Optional[str]]:
    """Validate one requested number; return (stored value, note if it differs). ValueError on bad input."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"expects a number, got {json.dumps(v)}")
    v = float(v)
    if _integer_only(name, ini, tune) and abs(v - round(v)) > 1e-9:
        raise ValueError(f"{fmt(v)} is not a whole number; {name} stores integers")
    e = _check_limit(name, v, ini, tune)
    if e:
        raise ValueError(e)
    e = mixture_problem(name, v, tune)
    if e:
        raise ValueError(e)
    q = _quantize(name, v, ini, tune)
    if abs(q - v) > 1e-9 * max(1.0, abs(v)):
        return q, f"{name}: {fmt(v)} stored as {fmt(q)} (step {fmt(_step(name, ini, tune))})"
    return v, None


def _check_limit(name: str, v: float, ini: Optional[Ini], tune: Tune) -> Optional[str]:
    if not ini or name not in ini.constants:
        return None
    ic = ini.constants[name]
    r = Resolver(ini, tune)
    lo, hi = r.number(ic.lo), r.number(ic.hi)
    if (lo is not None and v < lo - 1e-6) or (hi is not None and v > hi + 1e-6):
        return f"{name}: {fmt(v)} is outside .ini limits {fmt(lo)}..{fmt(hi)}"
    return None


def apply_changes(tune: Tune, changes: dict, ini: Optional[Ini]) -> Tuple[str, List[str]]:
    """Return (new text, notes). Raises FileError on any invalid change."""
    if not isinstance(changes, dict) or not isinstance(changes.get("changes"), list):
        raise FileError('changes file must be a JSON object with a "changes" list')
    # new values per constant
    newvals: Dict[str, object] = {}
    notes: List[str] = []
    errors: List[str] = []
    requested: List[Tuple[str, Optional[int], Optional[int], float]] = []
    for i, ch in enumerate(changes["changes"]):
        where = f"change #{i + 1}"
        if not isinstance(ch, dict) or not isinstance(ch.get("name"), str):
            errors.append(f"{where}: needs a \"name\"")
            continue
        n = ch["name"]
        where = f"change #{i + 1} ({n})"
        c = tune.constants.get(n)
        if c is None:
            hint = match_names([n], tune.constants)[:5]
            errors.append(f"{where}: no such setting in this tune" + (f"; did you mean {', '.join(hint)}" if hint else ""))
            continue
        keys = [k for k in ("value", "cells", "table") if k in ch]
        if len(keys) != 1:
            errors.append(f"{where}: give exactly one of value / cells / table")
            continue
        if n in UNIT_FLAGS:
            errors.append(f"{where}: unit flags cannot be changed here (every stored table would need "
                          "converting); change it in TunerStudio, save the tune, and start from that file")
            continue
        cur = newvals.get(n, c.value)
        if isinstance(cur, list):
            cur = [list(r) for r in cur]
        k = keys[0]
        ic = ini.constants.get(n) if ini else None
        if k == "value":
            v = ch["value"]
            if isinstance(c.value, list):
                errors.append(f"{where}: is a {c.rows}x{c.cols} array; use cells or table")
                continue
            if isinstance(c.value, str):
                if not isinstance(v, str):
                    errors.append(f"{where}: expects a text/option label, got {v!r}")
                    continue
                if ic and ic.options and v not in ic.option_labels():
                    close = [lab for lab in ic.option_labels() if v.lower() in lab.lower()][:6]
                    errors.append(f"{where}: {v!r} is not an option" + (f"; close: {close}" if close else
                                  f"; options: {ic.option_labels()[:12]}"))
                    continue
                if ic and ic.kind == "string" and ic.length and len(v) > ic.length:
                    errors.append(f"{where}: text longer than {ic.length}")
                    continue
                newvals[n] = v
            else:
                try:
                    q, note = prepare_number(n, v, ini, tune)
                except ValueError as e:
                    errors.append(f"{where}: {e}")
                    continue
                if note:
                    notes.append(note)
                requested.append((n, None, None, q))
                newvals[n] = q
        else:
            if not isinstance(c.value, list):
                errors.append(f"{where}: is a scalar; use value")
                continue
            rows, cols = len(c.value), len(c.value[0]) if c.value else 0
            if k == "table":
                tbl = ch["table"]
                if isinstance(tbl, list) and tbl and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in tbl):
                    tbl = [[x] for x in tbl] if cols == 1 else [tbl]
                if not (isinstance(tbl, list) and len(tbl) == rows and all(isinstance(r, list) and len(r) == cols for r in tbl)):
                    errors.append(f"{where}: table must be {rows} rows x {cols} cols (file order)")
                    continue
                cells = [(r, cc, tbl[r][cc]) for r in range(rows) for cc in range(cols)]
            else:
                if not isinstance(ch["cells"], list):
                    errors.append(f"{where}: cells must be a list")
                    continue
                cells = []
                for cell in ch["cells"]:
                    if not isinstance(cell, dict) or not all(q in cell for q in ("row", "col", "value")):
                        errors.append(f"{where}: each cell needs row, col, value")
                        cells = None
                        break
                    cells.append((cell["row"], cell["col"], cell["value"]))
                if cells is None:
                    continue
            bad = False
            for r, cc, v in cells:
                if not (type(r) is int and type(cc) is int and 0 <= r < rows and 0 <= cc < cols):
                    errors.append(f"{where}: cell row={r} col={cc} outside {rows}x{cols}")
                    bad = True
                    break
                try:
                    q, note = prepare_number(n, v, ini, tune)
                except ValueError as e:
                    errors.append(f"{where}: r{r} c{cc}: {e}")
                    bad = True
                    break
                if note:
                    notes.append(f"r{r} c{cc} " + note)
                requested.append((n, r, cc, q))
                cur[r][cc] = q
            if not bad:
                newvals[n] = cur
    if errors:
        raise FileError("changes rejected:\n  " + "\n  ".join(errors))

    # Axis order of edited axes (the firmware refuses a broken axis).
    for n, v in newvals.items():
        if n in STRICT_AXES or n in DEFAULTABLE_AXES or (re.search(r"Bins$", n) and isinstance(v, list)):
            flat = [x for r in v for x in r] if isinstance(v, list) else []
            if len(flat) >= 2 and not (n in DEFAULTABLE_AXES and flat[1] == 0):
                i = ascending_problem(flat)
                if i is not None:
                    raise FileError(f"changes rejected: {n} would not be strictly ascending at index {i} "
                                    f"({fmt(flat[i])} >= {fmt(flat[i + 1])}); the ECU refuses such a tune")

    # Rewrite only the bodies of changed constants; everything else stays byte-identical.
    text = tune.text
    edits = []
    for n, v in newvals.items():
        c = tune.constants[n]
        if _same_val(c.value, v):
            continue
        b0, b1 = c.body_span
        body = text[b0:b1]
        if isinstance(v, str):
            m = re.match(r"(\s*)", body)
            newbody = (m.group(1) if m else "") + xml_escape(f'"{v}"') + body[len(body.rstrip()):]
        elif isinstance(v, float):
            lead = body[:len(body) - len(body.lstrip())]
            trail = body[len(body.rstrip()):]
            newbody = lead + _format_like(v, c.digits, body.strip(), (_step(n, ini, tune) or 0) / 1000) + trail
        else:
            flat_new = [x for r in v for x in r]
            flat_old = c.flat()
            toks = list(_NUM.finditer(body))
            if len(toks) != len(flat_new):
                raise FileError(f"{n}: cannot locate {len(flat_new)} numbers in the .msq body")
            out, pos = [], 0
            for tok, old, new in zip(toks, flat_old, flat_new):
                out.append(body[pos:tok.start()])
                out.append(tok.group(0) if _same(old, new)
                           else _format_like(new, c.digits, tok.group(0), (_step(n, ini, tune) or 0) / 1000))
                pos = tok.end()
            out.append(body[pos:])
            newbody = "".join(out)
        edits.append((b0, b1, newbody))
    for b0, b1, nb in sorted(edits, reverse=True):
        text = text[:b0] + nb + text[b1:]
    verify_written(text, tune, requested, ini)
    return text, notes


def verify_written(text: str, tune: Tune, requested, ini: Optional[Ini]) -> None:
    """Re-parse the new file and check every numeric change landed within half a storage step."""
    new = parse_msq(text.encode(tune.encoding), "new tune")
    for n, r, cc, want in requested:
        got = new.constants[n].value
        if r is not None:
            got = got[r][cc]
        st = _step(n, ini, tune)
        tol = st / 2 if st else 1e-6 * max(1.0, abs(want))
        if not isinstance(got, float) or abs(got - want) > tol:
            where = f"{n}" + (f" r{r} c{cc}" if r is not None else "")
            raise FileError(f"internal check failed: {where} reads back as {fmt(got)}, expected {fmt(want)}; nothing written")


def _same_val(a, b) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return all(_same(x, y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))
    if isinstance(a, float) and isinstance(b, float):
        return _same(a, b)
    return a == b


def cmd_apply(a) -> int:
    src = Path(a.tune)
    out = Path(a.output)
    try:
        if out.exists():
            die(f"{out} exists; refusing to overwrite (choose a new file name)")
        if out.resolve() == src.resolve():
            die("output must be a new file, not the input tune")
    except OSError as e:
        die(f"{out}: {e}")
    tune = load_msq(a.tune)
    ini = load_ini_arg(a.ini)
    try:
        changes = json.loads(Path(a.changes).read_text(encoding="utf-8"))
    except OSError as e:
        die(f"{a.changes}: cannot read ({e.strerror or e})")
    except json.JSONDecodeError as e:
        die(f"{a.changes}: not valid JSON ({e.msg} at line {e.lineno})")
    text, notes = apply_changes(tune, changes, ini)
    data = text.encode(tune.encoding)
    new = parse_msq(data, str(out))  # proves the result parses
    n = sig_note(tune, ini)
    if n:
        print(n)
    if not ini:
        print("note: no --ini given; limits and option labels were not validated.")
    if changes.get("title"):
        print(f"title: {changes['title']}")
    lines, _ = diff_tunes(tune, new, ini, a.max_cells, a.cells)
    for line in lines:
        print(line)
    for nn in notes:
        print(f"note: {nn}")
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    try:
        with open(out, "xb") as f:
            f.write(data)
    except FileExistsError:
        die(f"{out} exists; refusing to overwrite")
    except OSError as e:
        die(f"{out}: cannot write ({e.strerror or e})")
    print(f"wrote {out} ({len(lines)} change line(s)); load it in TunerStudio, review, then burn yourself.")
    return 0


# --------------------------------------------------------------------------- main


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rusefi_tune.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", help="signature, matching .ini, key engine facts")
    s.add_argument("tune")
    s.add_argument("--ini")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("show", help="print settings/tables; NAME may be exact, a glob (ve*Bins) or a substring")
    s.add_argument("tune")
    s.add_argument("names", nargs="+")
    s.add_argument("--ini")
    s.add_argument("--limit", type=int, default=60, help="max matches to print (default 60)")
    s.add_argument("--tables", action="store_true", help="print every matched table in full")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("explain", help="the .ini entry for a setting; searches names, labels and help text")
    s.add_argument("names", nargs="+")
    s.add_argument("--ini", required=False)
    s.add_argument("--tune", help="also show the value in this tune and resolve unit expressions")
    s.add_argument("--search", action="store_true", help="also search labels/help even if a name matches")
    s.add_argument("--all", action="store_true", help="print every match in full")
    s.add_argument("--limit", type=int, default=6, help="print in full up to this many matches (default 6)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_explain)

    s = sub.add_parser("diff", help="differences between two tunes")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--ini")
    s.add_argument("--max-cells", type=int, default=40, help="cells listed for small table changes")
    s.add_argument("--cells", action="store_true",
                   help="list every changed cell old -> new instead of summarising big table changes")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_diff)

    s = sub.add_parser("check", help="lint a tune for configuration flaws")
    s.add_argument("tune")
    s.add_argument("--ini")
    s.add_argument("--min-severity", choices=["error", "warn", "info"], default="info")
    s.add_argument("--all", action="store_true", help=f"do not fold more than {5} findings of one kind")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("apply", help="write a new .msq from a changes file")
    s.add_argument("tune")
    s.add_argument("changes")
    s.add_argument("-o", "--output", required=True, help="new .msq to write (must not exist)")
    s.add_argument("--ini")
    s.add_argument("--dry-run", action="store_true", help="validate and print the diff only")
    s.add_argument("--max-cells", type=int, default=40, help="cells listed for small table changes")
    s.add_argument("--cells", action="store_true",
                   help="list every changed cell old -> new instead of summarising big table changes")
    s.set_defaults(func=cmd_apply)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileError, ToolError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
