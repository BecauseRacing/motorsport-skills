#!/usr/bin/env python3
"""Read, compare and edit tables exported by PCLink (.lte). Offline; never changes an input.

  show    FILE                  axes, size and all cells
  interp  FILE X [Y]            value the ECU uses at a point (bilinear, held at the edges)
  diff    A B                   differences B - A; with other breakpoints at every breakpoint of either table
  apply   FILE CHANGES -o NEW   write a new .lte from a changes JSON

An .lte holds the parameter ids of both axes, breakpoints and cells. It holds NO table name, unit, ECU or
firmware version, so keep that in the file name. Axis numbers are taken as base units: kPa, C, %, lambda
[assumed: fits six files]. Tune files (.pclx, .pcl5) are encrypted and are refused.

Changes JSON (link_log.py ve writes one):
  {"title": "...", "x_axis": "Engine Speed", "y_axis": "MGP",          optional; checked against the file
   "changes": [
     {"cells": [{"x": 3000, "y": 40, "value": 78.5, "old": 75.2}]},    "old" optional: refused if it differs
     {"cells": [{"row": 0, "col": 2, "scale_percent": 4}]},            row 0 = first Y value, as on screen
     {"region": {"x": [2000, 4000], "y": [0, 60]}, "scale_percent": 5},   both ends included
     {"region": {}, "add": 1.5},                                       {} = the whole table
     {"set_x_axis": [500, 1000, 2000], "interpolate": true}            also set_y_axis; true keeps the shape of
   ]}                                                                  the map, false keeps the numbers in place
link_log.py ve also writes verdict, why, need_second_visit and one_visit at the top level; apply ignores them.
Each entry has one of value, scale_percent, add. Entries act in order; a "reason" is allowed anywhere.
A value is written with the digits you give. A scaled cell gets the decimals of the file, at least 3 when the largest
cell is 10 or less (lambda, dead time). Requests too small to show at that resolution are reported.

apply keeps the attribute order, line ends and the text of every number that does not change, and reads the
new file back before it reports success. That PCLink imports a file written here is UNTESTED: import it
offline first, compare the axes and corner cells, then Compare the tune with the old one.

Exit codes: 0 ok (diff: equal), 1 diff found differences, 2 bad input, 3 internal error.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import link_defs as ld  # noqa: E402
from link_defs import Table, die, finite, fmt, text_table  # noqa: E402

UNTESTED = "import of a script-written file into PCLink is untested: import offline, check axes and corner cells"
MAX_X, MAX_Y = 22, 20     # fuel and ignition table [help: fueltable, ignitiontable]; others are not documented


def near(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)


def grid(t: Table, cells: Sequence[Sequence[float]], xs: Sequence[float] = (), ys: Sequence[float] = ()) -> str:
    """The table as text; with breakpoints of their own, a grid of signed differences (None: not compared)."""
    signed = bool(xs)

    def cell(v):
        return fmt(v) if not signed else " " if v is None else "." if abs(v) < 5e-4 else f"{v:+.4g}"
    xs, ys = xs or t.xs or [0.0], ys or t.ys or [0.0]
    return text_table([[fmt(y)] + [cell(v) for v in row] for y, row in zip(ys, cells)],
                      [f"{t.axis('y')} \\ {t.axis('x')}"] + [fmt(x) for x in xs])


def union(p: Sequence[float], q: Sequence[float]) -> List[float]:
    """Breakpoints of both axes, rising, without near duplicates."""
    out: List[float] = []
    for v in sorted([*p, *q]):
        if not out or not near(v, out[-1]):
            out.append(v)
    return out or [0.0]


def describe(t: Table) -> str:
    rows, cols = t.shape
    return f"{Path(t.path).name}: {cols} columns x {rows} rows, X {t.axis_label('x')}, Y {t.axis_label('y')}"


def cmd_show(args) -> int:
    t = ld.read_lte(args.file)
    if args.json:
        ld.print_json({"file": t.path, "x_id": t.x_id, "y_id": t.y_id, "x_axis": t.axis("x"), "y_axis": t.axis("y"),
                       "xs": t.xs, "ys": t.ys, "cells": t.cells})
        return 0
    vals = [v for row in t.cells for v in row]
    print(f"{describe(t)}, values {fmt(min(vals))} to {fmt(max(vals))}")
    print(grid(t, t.cells))
    fill = max(0, t.x_len - len(t.xs)), max(0, t.y_len - len(t.ys))
    if any(fill):
        print("the file's axis lists are longer than the table: " + ", ".join(
            f"{n} entries after the last {name} breakpoint {fmt(ax[-1])}" for n, name, ax in
            ((fill[0], "X", t.xs), (fill[1], "Y", t.ys)) if n and ax) + " are repeats or zeros and are ignored. All columns "
            "and rows shown above are real")
    print("the file holds no table name and no units; axis units are assumed")
    return 0


def cmd_interp(args) -> int:
    t = ld.read_lte(args.file)
    if t.y_id and len(t.ys) > 1 and args.y is None:
        die(f"the table has a Y axis ({t.axis('y')}): give X and Y")
    y = args.y if args.y is not None else 0.0
    v = t.at(args.x, y)
    parts = [(r, c, wy * wx) for r, wy in ld.weights(t.ys or [0.0], y) for c, wx in ld.weights(t.xs or [0.0], args.x)
             if wy * wx > 0]
    out = [f"{name} {fmt(p)} is outside {fmt(ax[0])} to {fmt(ax[-1])}: held at the edge [assumed]"
           for name, p, ax in ((t.axis("x"), args.x, t.xs), (t.axis("y"), y, t.ys)) if ax and not ax[0] <= p <= ax[-1]]
    if args.json:
        ld.print_json({"value": v, "cells": [{"row": r, "col": c, "weight": w, "value": t.cells[r][c]}
                                             for r, c, w in parts], "notes": out})
        return 0
    print(f"{fmt(v)} at {t.axis_label('x')} {fmt(args.x)}" + (f", {t.axis_label('y')} {fmt(y)}" if t.y_id else ""))
    print("from " + ", ".join(f"{fmt(t.cells[r][c])} ({fmt(t.xs[c] if t.xs else 0)}"
                              + (f"/{fmt(t.ys[r])}" if t.ys else "") + f", {fmt(100 * w, 1)}%)" for r, c, w in parts))
    print("\n".join(out)) if out else None
    return 0


def cmd_diff(args) -> int:
    a, b = ld.read_lte(args.a), ld.read_lte(args.b)
    if (a.x_id, a.y_id) != (b.x_id, b.y_id):
        die(f"the axes are different parameters: {a.axis('x')} / {a.axis('y')} against {b.axis('x')} / {b.axis('y')}; "
            f"the cells cannot be compared")
    same = len(a.xs) == len(b.xs) and len(a.ys) == len(b.ys) and all(map(near, a.xs, b.xs)) and all(
        map(near, a.ys, b.ys))
    xs, ys = union(a.xs, b.xs), union(a.ys, b.ys)       # between breakpoints both tables are straight lines, so no
    rows: List[dict] = []                               # difference can hide between the points of the union
    delta: List[List[Optional[float]]] = []
    skipped = 0
    for y in ys:
        line: List[Optional[float]] = []
        for x in xs:
            if any(ax and not ax[0] - 1e-6 <= v <= ax[-1] + 1e-6 for t in (a, b) for v, ax in ((x, t.xs), (y, t.ys))):
                skipped += 1
                line.append(None)
                continue
            old, new = a.at(x, y), b.at(x, y)
            d = new - old if abs(new - old) >= args.tolerance - 1e-9 else 0.0   # 0.82 - 0.81 < 0.01
            line.append(d)
            if d:
                rows.append({"x": x, "y": y, "a": old, "b": new, "diff": d, "percent": 100 * d / old if old else None})
        delta.append(line)
    total = len(xs) * len(ys)
    if args.json:
        ld.print_json({"same_axes": same, "cells": total, "outside": skipped, "differences": rows})
        return 1 if rows or not same else 0
    if rows:
        big = max(rows, key=lambda d: abs(d["diff"]))
        pc = [d["percent"] for d in rows if d["percent"] is not None]
        print(f"{len(rows)} of {total - skipped} cells differ" + (f", {min(pc):+.1f} to {max(pc):+.1f}%" if pc else "")
              + f"; largest {fmt(big['a'])} -> {fmt(big['b'])} at {fmt(big['x'])} / {fmt(big['y'])}")
    else:
        print(f"no cell differs by {fmt(args.tolerance, 6)} or more" + ("" if same else ", but the breakpoints do"))
    print("A " + describe(a))
    print("B " + describe(b))
    if not same:
        print("other breakpoints: compared at every breakpoint of either table, interpolated where a table has none"
              + (f"; {skipped} points lie outside one of the tables and are not compared (empty)" if skipped else ""))
        for name, p, q in (("X", a.xs, b.xs), ("Y", a.ys, b.ys)):
            gone, new = [v for v in p if not any(near(v, w) for w in q)], [v for v in q if not any(near(v, w) for w in p)]
            if gone or new:
                print(f"{name}: only in A {', '.join(map(fmt, gone)) or 'none'}; only in B {', '.join(map(fmt, new)) or 'none'}")
    if rows:
        print(f"B - A ('.' = below {fmt(args.tolerance, 6)}):")
        print(grid(a, delta, xs, ys))
    return 1 if rows or not same else 0


# ============================================================================ apply

OPS = ("value", "scale_percent", "add")


def number(v, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not finite(v):
        die(f"{what}: a finite number expected, found {v!r}")
    return float(v)


def only(d, allowed: Sequence[str], what: str) -> dict:
    if not isinstance(d, dict):
        die(f"{what}: an object expected")
    extra = [k for k in d if k not in allowed and k != "reason"]
    if extra:
        die(f"{what}: unknown key {', '.join(map(repr, extra))}; allowed: {', '.join(allowed)}")
    return d


def operation(d: dict, what: str) -> Tuple[str, float]:
    ops = [k for k in OPS if k in d]
    if len(ops) != 1:
        die(f"{what}: exactly one of {', '.join(OPS)} is needed")
    return ops[0], number(d[ops[0]], f"{what} {ops[0]}")


def compute(old: float, op: str, v: float) -> float:
    return v if op == "value" else old * (1 + v / 100) if op == "scale_percent" else old + v


def cell_text(value: float, decimals: int) -> str:
    text = f"{value:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


class Editor:
    def __init__(self, t: Table):
        self.t = t
        self.xs, self.ys = list(t.xs), list(t.ys)
        self.cells = [list(r) for r in t.cells]          # as written
        self.exact = [list(r) for r in t.cells]          # as requested, not rounded: the read-back is compared with it
        self.given: set = set()                          # cells whose value was typed: no rounding allowed
        self.small = 0                                   # requests that do not show at the resolution of the file
        toks = t.attrs["CellValues"].split(",")
        cols = t.shape[1]
        self.toks: List[List[Optional[str]]] = [list(toks[r * cols:(r + 1) * cols]) for r in range(t.shape[0])]
        decs = [len(x.split(".")[1]) for x in toks if "." in x and "e" not in x.lower()]
        clean = [d for d in decs if d <= 3]
        self.decimals = max(clean, default=3 if decs else 1)   # float noise (20.000000949949) says nothing: 3
        if max(abs(v) for row in t.cells for v in row) <= 10:  # lambda, dead time: 0.85 needs its digits
            self.decimals = max(self.decimals, 3)
        self.log: List[str] = []
        self.warn: List[str] = []
        self.axis_changed = {"x": False, "y": False}

    def put(self, r: int, c: int, op: str, v: float) -> None:
        old = self.exact[r][c]
        new = compute(old, op, v)
        self.exact[r][c] = new
        (self.given.add if op == "value" else self.given.discard)((r, c))
        text = cell_text(new, 6 if op == 'value' else self.decimals)
        if near(float(text), self.cells[r][c]):
            self.small += not near(new, old)
            return
        self.cells[r][c], self.toks[r][c] = float(text), text

    def misses(self, back: Table) -> List[str]:
        """Cells of the file read back that are not what was asked for."""
        slack = 0.5 * 10 ** -self.decimals + 1e-9
        return [f"{fmt(want, 6)} became {fmt(got, 6)}" for r, (a, b) in enumerate(zip(self.exact, back.cells))
                for c, (want, got) in enumerate(zip(a, b))
                if not (near(want, got) if (r, c) in self.given else abs(want - got) <= slack)]   # near: as in put()

    def index(self, d: dict, what: str) -> Tuple[int, int]:
        out = []
        for name, key, ax, size in (("y", "row", self.ys, len(self.cells)), ("x", "col", self.xs, len(self.cells[0]))):
            if (name in d) == (key in d) and not (name == "y" and size == 1 and name not in d):
                die(f"{what}: give {name} or {key}")
            if key in d:
                k = d[key]
                if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < size:
                    die(f"{what}: {key} {k!r} is not in 0 to {size - 1}")
            elif name in d:
                v = number(d[name], f"{what} {name}")
                k = next((i for i, a in enumerate(ax) if near(a, v)), -1)
                if k < 0:
                    die(f"{what}: {name} {fmt(v)} is not a breakpoint ({', '.join(map(fmt, ax))})")
            else:
                k = 0
            out.append(k)
        return out[0], out[1]

    def do_cells(self, items, what: str) -> None:
        if not isinstance(items, list) or not items:
            die(f"{what}: 'cells' must be a list with at least one cell")
        seen = set()
        for n, d in enumerate(items):
            w = f"{what} cell {n + 1}"
            only(d, ("x", "y", "row", "col", "old", *OPS), w)
            op, v = operation(d, w)
            r, c = self.index(d, w)
            if (r, c) in seen:
                die(f"{w}: the same cell twice in one entry")
            seen.add((r, c))
            old = self.cells[r][c]
            slack = max(0.51 * 10 ** -self.decimals, 0.001 * abs(old))   # an "old" rounded like the table still fits
            if "old" in d and abs(number(d["old"], f"{w} old") - old) > slack:
                die(f"{w}: the file has {fmt(old)}, the changes expect {fmt(d['old'])}: made for another table, or already "
                    f"applied")
            self.put(r, c, op, v)
        self.log.append(f"{len(items)} cells")

    def do_region(self, d: dict, what: str) -> None:
        reg = only(d["region"], ("x", "y"), f"{what} region")
        op, v = operation(d, what)
        pick = []
        for name, ax, size in (("y", self.ys, len(self.cells)), ("x", self.xs, len(self.cells[0]))):
            span = reg.get(name)
            if span is None:
                pick.append(list(range(size)))
                continue
            if not isinstance(span, list) or len(span) != 2:
                die(f"{what} region {name}: [from, to] expected")
            lo, hi = (number(q, f"{what} region {name}") for q in span)
            if lo > hi:
                die(f"{what} region {name}: from is above to")
            pick.append([k for k, a in enumerate(ax) if lo - 1e-9 <= a <= hi + 1e-9])
        if not pick[0] or not pick[1]:
            die(f"{what}: no cell centre lies in the region")
        for r in pick[0]:
            for c in pick[1]:
                self.put(r, c, op, v)
        self.log.append(f"{len(pick[0]) * len(pick[1])} cells of a region: {op} {fmt(v)}")

    def do_axis(self, which: str, vals, keep_shape, what: str) -> None:
        if not isinstance(vals, list) or not vals:
            die(f"{what}: a list of breakpoints expected")
        new = [float(fmt(number(v, what), 6)) for v in vals]     # as text() writes them: the read-back compares exactly
        if any(b <= a for a, b in zip(new, new[1:])):
            die(f"{what}: breakpoints must rise")
        old = self.xs if which == "x" else self.ys
        if not old or (self.t.x_id if which == "x" else self.t.y_id) == 0:
            die(f"{what}: the table has no {which.upper()} axis")
        most = max(MAX_X if which == "x" else MAX_Y, len(old))
        if len(new) > most:
            die(f"{what}: {len(new)} breakpoints, at most {most}")
        if not isinstance(keep_shape, bool):
            die(f"{what}: say \"interpolate\": true (the map keeps its shape) or false (the numbers stay in their cells)")
        if keep_shape:
            xs, ys = (new, self.ys or [0.0]) if which == "x" else (self.xs or [0.0], new)
            fine = Table(self.t.path, "", False)
            fine.xs, fine.ys, fine.cells = self.xs, self.ys, self.exact
            cells, toks = [], []
            exact = [[fine.at(x, y) for x in xs] for y in ys]
            for r, y in enumerate(ys):
                cells.append([])
                toks.append([])
                for c, x in enumerate(xs):
                    src = next(((i, j) for i, b in enumerate(self.ys or [0.0]) if near(b, y)
                                for j, a in enumerate(self.xs or [0.0]) if near(a, x)), None)
                    text = self.toks[src[0]][src[1]] if src else cell_text(exact[r][c], self.decimals)
                    cells[-1].append(float(text))
                    toks[-1].append(text)
            self.cells, self.toks, self.exact = cells, toks, exact
            self.given = set()
            if new[0] < old[0] - 1e-9 or new[-1] > old[-1] + 1e-9:
                self.warn.append(f"new {which.upper()} breakpoints outside {fmt(old[0])} to {fmt(old[-1])} got the edge "
                                 f"value: fill them by hand")
        elif len(new) != len(old):
            die(f"{what}: with \"interpolate\": false the number of breakpoints must stay {len(old)}")
        if which == "x":
            self.xs = new
        else:
            self.ys = new
        self.axis_changed[which] = True
        self.log.append(f"{which.upper()} axis: {len(old)} -> {len(new)} breakpoints, "
                        + ("map re-interpolated" if keep_shape else "numbers kept in place: the map is SHIFTED"))

    def text(self) -> str:
        """The source text with only the changed attributes replaced."""
        new: Dict[str, str] = {"CellValues": ",".join(t for row in self.toks for t in row)}
        if self.axis_changed["x"]:
            new["ColumnCount"] = str(len(self.xs))
        for which, attr, vals, length in (("x", "XAxisValues", self.xs, self.t.x_len),
                                          ("y", "YAxisValues", self.ys, self.t.y_len)):
            if self.axis_changed[which]:
                used = len(self.t.xs if which == "x" else self.t.ys)
                pad = max(0, length - len(vals)) if length > used or len(vals) < used and length in (MAX_X, MAX_Y) else 0
                new[attr] = ",".join([fmt(v, 6) for v in vals] + [fmt(vals[-1], 6)] * pad)   # filler repeats the last
        out = self.t.text
        for attr, value in new.items():
            out, n = re.subn(rf'(\b{attr}\s*=\s*)(["\'])[^"\']*\2', lambda m, v=value: f"{m[1]}{m[2]}{v}{m[2]}", out)
            if n != 1:
                die(f"{self.t.path}: attribute {attr} occurs {n} times; not written")
        return out


def cmd_apply(args) -> int:
    t = ld.read_lte(args.file)
    try:
        doc = json.loads(ld.read_file(args.changes, ld.MAX_XML, "changes file").decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        die(f"{args.changes}: not a JSON file ({e})")
    only(doc, ("format", "title", "x_axis", "y_axis", "changes", "verdict", "why", "need_second_visit", "one_visit"),
         "changes file")
    for which in ("x", "y"):
        want = doc.get(f"{which}_axis")
        if want is not None and str(want).lower() != t.axis(which).lower():
            die(f"the changes are for the {which.upper()} axis {want}, the table has {t.axis(which)}")
    items = doc.get("changes")
    if not isinstance(items, list) or not items:
        die("the changes file has no 'changes' list")
    ed = Editor(t)
    for n, d in enumerate(items, 1):
        what = f"change {n}"
        only(d, ("cells", "region", "set_x_axis", "set_y_axis", "interpolate", *OPS), what)
        kinds = [k for k in ("cells", "region", "set_x_axis", "set_y_axis") if k in d]
        if len(kinds) != 1:
            die(f"{what}: exactly one of cells, region, set_x_axis, set_y_axis is needed")
        if kinds[0] == "cells":
            only(d, ("cells",), what)
            ed.do_cells(d["cells"], what)
        elif kinds[0] == "region":
            only(d, ("region", *OPS), what)
            ed.do_region(d, what)
        else:
            only(d, (kinds[0], "interpolate"), what)
            ed.do_axis(kinds[0][4], d[kinds[0]], d.get("interpolate"), what)
    text = ed.text()
    raw = (b"\xef\xbb\xbf" if t.bom else b"") + text.encode("utf-8")
    back = ld.parse_lte(raw, "result")
    if back.cells != ed.cells or back.xs != ed.xs or back.ys != ed.ys or (back.x_id, back.y_id) != (t.x_id, t.y_id):
        die("the result does not read back as intended; nothing written (a bug: report the changes file)")
    if text == t.text:
        die("the changes leave the table as it is" + (f": {ed.small} requested change(s) are too small to show with "
            f"{ed.decimals} decimal(s)" if ed.small else "") + "; nothing written")
    wrong = ed.misses(back)
    if wrong:
        die(f"{len(wrong)} cell(s) of the result are not what was requested ({', '.join(wrong[:3])}); nothing written (a bug: "
            f"report the changes file)")
    pct, moved = [], []
    if not any(ed.axis_changed.values()):
        moved = [n - o for a, b in zip(t.cells, ed.cells) for o, n in zip(a, b) if n != o]
        pct = [100 * (n - o) / o for a, b in zip(t.cells, ed.cells) for o, n in zip(a, b) if n != o and o]
    out = ld.write_new(args.output, raw, [args.file, args.changes])
    print(f"wrote {out}: " + "; ".join(ed.log) + (f"; {len(moved)} cells changed by "
                                                  f"{fmt(min(moved), 2)} to {fmt(max(moved), 2)} in table units" if moved else "")
          + (f" ({min(pct):+.1f} to {max(pct):+.1f}%)" if pct else ""))
    if ed.small:
        ed.warn.append(f"{ed.small} requested cell{'s' if ed.small > 1 else ''} did not change: too small to show with "
                       f"{ed.decimals} decimal(s)")
    neg = sum(1 for row in ed.cells for v in row if v < 0) - sum(1 for row in t.cells for v in row if v < 0)
    if neg > 0:
        ed.warn.append(f"{neg} cells became negative")
    if pct and max(map(abs, pct)) > 15:
        ed.warn.append("a cell changes by more than 15%: check its cause")
    print("\n".join(f"warning: {w}" for w in ed.warn)) if ed.warn else None
    print("read back: every requested value is in the file. " + UNTESTED)
    return 0


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="link_table.py", description=__doc__, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = ld.add_command(sub, "show", "print axes and cells", "link_table.py show fuel.lte", cmd_show)
    p.add_argument("file", metavar="FILE")
    p = ld.add_command(sub, "interp", "value at a point", "link_table.py interp fuel.lte 3250 -- -35", cmd_interp,
                       more="Write -- before a negative number. Units are those of the file (kPa, %, C)")
    p.add_argument("file", metavar="FILE")
    p.add_argument("x", type=float)
    p.add_argument("y", type=float, nargs="?")
    p = ld.add_command(sub, "diff", "compare two tables", "link_table.py diff old.lte new.lte", cmd_diff,
                       more="Other breakpoints: both tables are read at every breakpoint of either one.")
    p.add_argument("a", metavar="A")
    p.add_argument("b", metavar="B")
    p.add_argument("--tolerance", type=float, default=0.01, help="smaller differences count as equal (default 0.01)")
    p = ld.add_command(sub, "apply", "write a new table from a changes JSON",
                       "link_table.py apply fuel.lte fuel.json -o fuel-new.lte", cmd_apply, as_json=False,
                       more="The format of the JSON is in link_table.py --help.\nUNTESTED: " + UNTESTED)
    p.add_argument("file", metavar="FILE")
    p.add_argument("changes", metavar="CHANGES")
    p.add_argument("-o", "--output", metavar="NEW", required=True, help="new file; an existing file is never replaced")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    return ld.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
