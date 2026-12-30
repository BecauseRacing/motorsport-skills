#!/usr/bin/env python3
"""Read and analyse logs of Link G4X and G5 ECUs. Offline, read only, standard library only.

LOG is a CSV export of PCLink (Logging > Export, with File Time and Device Information), a native .llg5
(G5) or .llgx (G4X). The .llg5 reader was checked on three real logs, the CSV reader on one; .llgx is
UNTESTED (no sample, third parties report the same layout). Tune files (.pclx, .pcl5) are encrypted and
are refused. Nothing here was tested on an ECU.

Subcommands
  info      LOG            ECU, firmware and PCLink version where the file has them, duration, recording
                           pieces, channel count, rates, missing channels, damaged data, filler values
  channels  LOG [TEXT]     search channels: name, unit, parameter id, min, mean, max, or state shares
  pins      LOG            pin functions, read from headings such as 'An Volt 3 - MAP'
  stats     LOG            time-weighted min, percentiles, mean, max [--channels] [--where]; states as shares
  show      LOG            rows around a time or where a condition holds
  events    LOG            timeline: cuts with the limiter behind them, protection, limiter, lockout and
                           lambda controller states, fault codes, trigger errors and sync, knock counts,
                           injector duty, supply voltage, engine starts and stalls, markers
  trims     LOG            closed loop lambda: state shares, short plus long term trim by rpm and load
  knock     LOG            knock count, level, ignition and fuel trim per allocation, with rpm and load
  clipped   LOG            sensors that sit at a constant maximum or minimum, and filler values
  ve        LOG            fuel table correction from measured lambda, target and percent trims
  decode    NAME NUMBER    text of a state number, fault code, lambda error or limits flags word (no log)

Channel names: a short alias (rpm map mgp tps aps ect iat vbat lambda lambda1 lambda2 target cl lt ign duty
pw accel fuelcut igncut trigerr faults flags ve gear ...), the full name without regard to case, the name
without its user label ('An Volt 3' for 'An Volt 3 - MAP'), or a unique beginning. Names that exist twice:
'MAP Limit#state' (no unit) and 'MAP Limit#value', as the output prints them; '#2', the second one in the
file, works too. It never means table 2 or limit 2. '@1001' is a parameter id (native logs).

Units: values are shown in the unit of the FILE. A CSV carries the display units of the PC that exported
it (kPa or psi, C or F, lambda or AFR); a native log holds kPa, C, lambda, km/h. A --where filter works in
the same units, and the output names them. --metric converts all but AFR first.

Filters (--where), never eval: channels as alias or "quoted name", numbers, and or not, < <= > >= == !=,
+ - * /, ( ), abs(x), min(a, b), max(a, b), bit(x, n), d(x) (rate per s, never across a cut in time).
  --where 'rpm > 3000 and map > 120'     --where '"MAP Limit#state" == 1'     --where 'bit(flags, 1)'

State numbers: a log holds numbers, the help prints texts, and the numbering differs by function. '3 Max
Clamp?' means that the text is assumed from the order of the list in the help. Without '?' the help prints
the number, for data sent over CAN; that a log uses the same is assumed (log-channels.md section 3).

ve in short: factor = measured / target x (1 + S/100) / (1 + S0/100), S = all percent trims in the sample,
S0 = those that stay (IAT, 4D, 5D); the rest of S is CL Lambda Fuel Corr. + CL Lambda LT corr. (fuel.md
section 1). It uses only samples with a warm engine, no cut, no enrichment, a valid sensor and an operating
point that stayed within half a cell for the settle time. It gives NO table values when the error is the
same everywhere (sensor, Master Fuel, injector or fuel data), when the table is not the one that ran, or
when a closed loop trim may hide the error.

Exit codes: 0 ok, 1 findings (events, clipped), 2 bad input, 3 internal error.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import re
import statistics
import sys
from array import array
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import link_defs as ld  # noqa: E402
from link_defs import NAN, Channel, Log, die, finite, fmt, text_table  # noqa: E402

CORE = ("rpm", "map", "mgp", "tps", "lambda", "target", "cl", "ign", "duty", "ect", "fuelcut", "igncut")


# ============================================================================ helpers


def load(args) -> Log:
    return ld.read_log(args.log, args.rate, args.metric, args.keep_damaged)


def head(log: Log) -> List[str]:
    """Lines every report ends with: what was read, and every doubt."""
    model, firmware = ld.detail(log, "ecu"), ld.detail(log, "firmware")
    ecu = " ".join(x for x in (model, f"FW {firmware}" if firmware else "") if x)
    pieces = log.piece[-1] + 1
    out = [f"log: {Path(log.path).name} ({log.kind}{', ' + ecu if ecu else ''}), {fmt(span(log), 1)} s recorded in "
           f"{pieces} piece(s), {log.n} rows, {len(log.channels)} channels"]
    if pieces > 1:
        out.append(f"note: recording stopped and went on {pieces - 1} time(s); the time axis hides the pauses, so rates "
                   f"and delays are not computed across them")
    return out + [f"note: {n}" for n in log.notes]


def span(log: Log) -> float:
    return sum(log.dt())


def runs(mask: Sequence[bool], piece: Sequence[int]) -> List[Tuple[int, int]]:
    """First and last row of each stretch that is true, never across a cut in time."""
    out, start = [], -1
    for i, m in enumerate(mask):
        if start >= 0 and (not m or piece[i] != piece[i - 1]):
            out.append((start, i - 1))
            start = -1
        if m and start < 0:
            start = i
    if start >= 0:
        out.append((start, len(mask) - 1))
    return out


def merge(rs: List[Tuple[int, int]], log: Log, gap: float) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    for a, b in rs:
        if out and log.piece[out[-1][1]] == log.piece[a] and log.time[a] - log.time[out[-1][1]] <= gap:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def rate(log: Log, vals: Sequence[float], window: float = 0.1) -> List[float]:
    """Change per second over about `window` s, not across a cut in time."""
    t, p, out, k = log.time, log.piece, [], 0
    for i in range(log.n):
        while k < i and (p[k] != p[i] or t[i] - t[k] > window + 1e-9):
            k += 1
        j = k if k < i else (i - 1 if i and p[i - 1] == p[i] else i)
        out.append((vals[i] - vals[j]) / (t[i] - t[j]) if j < i and t[i] > t[j] else 0.0)
    return out


def percentile(pairs: List[Tuple[float, float]], total: float, p: float) -> float:
    """Weighted percentile of sorted (value, weight)."""
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= total * p / 100 - 1e-12:
            return v
    return pairs[-1][0] if pairs else NAN


def shares(log: Log, c: Channel, mask: Optional[Sequence[bool]] = None) -> List[Tuple[float, float]]:
    """(state number, share of time) of a state channel, largest first."""
    acc: Dict[float, float] = {}
    for i, (v, dt) in enumerate(zip(log.held(c), log.dt())):
        if v == v and (mask is None or mask[i]):
            acc[v] = acc.get(v, 0.0) + dt
    total = sum(acc.values()) or 1.0
    return sorted(((v, w / total) for v, w in acc.items()), key=lambda x: -x[1])


def share_text(c: Channel, rows: List[Tuple[float, float]], limit: int = 6) -> str:
    text = ", ".join(f"{ld.state_text(c.name, v)} {fmt(100 * w, 1)}%" for v, w in rows[:limit])
    return text + (f", {len(rows) - limit} more" if len(rows) > limit else "")


def is_state(c: Channel) -> bool:
    return not c.unit and ld.states_of(c.name) is not None


def state_channel(log: Log, name: str) -> Optional[Channel]:
    return next((c for c in log.channels if c.name == name and not c.unit), None)


# ============================================================================ filter expressions


_TOK = re.compile(r"""(?:(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<str>"[^"]*"|'[^']*')|
    (?P<op><=|>=|==|!=|[<>()+\-*/,])|(?P<name>[A-Za-z_@][A-Za-z0-9_]*))""", re.X)


QUOTED = '--where \'"Engine Speed" > 4000\''


class Expr:
    """Compile a filter to a function of the row number. An empty value makes a comparison empty, not true."""

    def __init__(self, text: str, log: Log):
        self.log, self.toks, self.p = log, [], 0
        self.used: Dict[str, str] = {}
        self.chans: List[Channel] = []
        pos = 0
        while pos < len(text):
            if text[pos].isspace():
                pos += 1
                continue
            m = _TOK.match(text, pos)
            if not m:
                die(f"--where: cannot read near {text[pos:pos + 20]!r}; a channel name with spaces or signs needs quotes: "
                    f"{QUOTED}")
            pos, kind, val = m.end(), m.lastgroup, m.group(m.lastgroup)
            if kind == "str":
                kind, val = "chan", val[1:-1]
            elif kind == "name" and val.lower() in ("and", "or", "not"):
                kind, val = "op", val.lower()
            self.toks.append((kind, val))
        if not self.toks:
            die("--where: empty filter")
        self.fn = self._or()
        if self.p != len(self.toks):
            die(f"--where: unexpected {self.toks[self.p][1]!r} (a name with spaces needs quotes: {QUOTED})")

    def _peek(self):
        return self.toks[self.p] if self.p < len(self.toks) else ("eof", "")

    def _take(self, val=None):
        tok = self._peek()
        if val is not None and tok != ("op", val):
            die(f"--where: expected {val!r}, found {tok[1] or 'the end'!r}")
        if tok[0] == "name" and self._peek_after()[0] in ("name", "num"):
            words = [tok[1]]
            for kind, word in self.toks[self.p + 1:]:
                if kind not in ("name", "num"):
                    break
                words.append(word)
            die(f"--where: a channel name with spaces needs quotes: \"{' '.join(words)}\"")
        self.p += 1
        return tok

    def _peek_after(self):
        return self.toks[self.p + 1] if self.p + 1 < len(self.toks) else ("eof", "")

    def _chain(self, sub, ops, make):
        a = sub()
        while self._peek()[0] == "op" and self._peek()[1] in ops:
            a = make(self._take()[1], a, sub())
        return a

    def _or(self):
        def either(_, a, b):
            def f(i):
                x, y = a(i), b(i)
                return 1.0 if (x and x == x) or (y and y == y) else (NAN if x != x or y != y else 0.0)
            return f
        return self._chain(self._and, ("or",), either)

    def _and(self):
        def both(_, a, b):
            def f(i):
                x, y = a(i), b(i)
                return 0.0 if x == 0 or y == 0 else (NAN if x != x or y != y else 1.0)
            return f
        return self._chain(self._not, ("and",), both)

    def _not(self):
        if self._peek() == ("op", "not"):
            self._take()
            a = self._not()
            return lambda i: NAN if a(i) != a(i) else float(not a(i))
        return self._cmp()

    def _cmp(self):
        ops = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y,
               ">=": lambda x, y: x >= y, "==": lambda x, y: abs(x - y) < 1e-9, "!=": lambda x, y: abs(x - y) >= 1e-9}

        def make(o, a, b):
            def f(i):
                x, y = a(i), b(i)
                return NAN if x != x or y != y else float(ops[o](x, y))
            return f
        a = self._sum()
        if self._peek()[0] == "op" and self._peek()[1] in ops:
            a = make(self._take()[1], a, self._sum())
            if self._peek()[0] == "op" and self._peek()[1] in ops:
                die("--where: two comparisons in a row are not a range; use: a < x and x < b")
        return a

    def _sum(self):
        return self._chain(self._prod, ("+", "-"), lambda o, a, b: (lambda i: a(i) + b(i)) if o == "+" else
                           (lambda i: a(i) - b(i)))

    def _prod(self):
        return self._chain(self._unary, ("*", "/"), lambda o, a, b: (lambda i: a(i) * b(i)) if o == "*" else
                           (lambda i: a(i) / b(i) if b(i) else NAN))

    def _unary(self):
        if self._peek() == ("op", "-"):
            self._take()
            a = self._unary()
            return lambda i: -a(i)
        kind, val = self._take()
        if kind == "num":
            v = float(val)
            return lambda i: v
        if (kind, val) == ("op", "("):
            a = self._or()
            self._take(")")
            return a
        if kind == "name" and val.lower() in ("abs", "d", "bit", "min", "max") and self._peek() == ("op", "("):
            return self._func(val.lower())
        if kind in ("name", "chan"):
            vals = self._channel(val)
            return lambda i: vals[i]
        die(f"--where: unexpected {val or 'end'!r}")

    def _channel(self, key: str) -> Sequence[float]:
        c = self.log.find(key, loose=True)
        if c is None:
            die(f"--where: no channel '{key}' (try: channels LOG TEXT)")
        self.used[c.label] = c.unit or "no unit"
        if c not in self.chans:
            self.chans.append(c)
        return self.log.held(c)

    def _func(self, name: str):
        self._take("(")
        if name == "d":
            kind, val = self._take()
            if kind not in ("name", "chan"):
                die("--where: d() takes a channel")
            dc = rate(self.log, self._channel(val))
            self._take(")")
            return lambda i: dc[i]
        fs = [self._or()]
        while self._peek() == ("op", ","):
            self._take()
            fs.append(self._or())
        self._take(")")
        want = 1 if name == "abs" else 2
        if len(fs) != want:
            die(f"--where: {name}() takes {want} value(s)")
        if name == "abs":
            return lambda i: abs(fs[0](i))
        if name == "bit":
            return lambda i: float(int(fs[0](i)) >> int(fs[1](i)) & 1) if finite(fs[0](i)) and fs[0](i) >= 0 else NAN
        f = min if name == "min" else max
        return lambda i: NAN if any(g(i) != g(i) for g in fs) else f(g(i) for g in fs)

    def mask(self) -> List[bool]:
        out = []
        for i in range(self.log.n):
            v = self.fn(i)
            out.append(bool(v) and v == v)
        return out


def select(log: Log, args) -> Tuple[List[bool], str]:
    """Rows chosen by --from, --to and --where, and a line that says what was applied, with units."""
    mask, text = [True] * log.n, []
    lo, hi = getattr(args, "t_from", None), getattr(args, "t_to", None)
    if lo is not None or hi is not None:
        mask = [(lo is None or t >= lo) and (hi is None or t <= hi) for t in log.time]
        text.append(f"{fmt(lo) if lo is not None else 'start'} to {fmt(hi) if hi is not None else 'end'} s")
    if getattr(args, "where", None):
        e = Expr(args.where, log)
        mask = [a and b for a, b in zip(mask, e.mask())]
        text.append(f"{args.where} (units: {', '.join(f'{k} {u}' for k, u in e.used.items())})")
    return mask, "; ".join(text)


def pick(log: Log, spec: Optional[str], default: Sequence[str]) -> List[Channel]:
    out: List[Channel] = []
    if not spec:
        for key in default:
            c = log.find(key)
            if c is not None and c not in out:
                out.append(c)
        return out or log.channels[:8]
    for key in (k.strip() for k in spec.split(",")):
        if key:
            c = log.find(key, loose=True)
            if c is None:
                near = [x.label for x in log.channels if key.lower() in x.name.lower()][:6]
                die(f"no channel '{key}'" + (f"; similar: {', '.join(near)}" if near else " (try: channels LOG TEXT)"))
            out.append(c)
    return out


def title(c: Channel) -> str:
    return f"{c.label} [{c.unit}]" if c.unit else c.label


def name_note(chans: Sequence[Channel]) -> List[str]:
    """What '#' means, if one of the channels shown has a name that occurs more than once."""
    marks = {c.mark for c in chans if c.dup}
    out = ["#state and #value: one name, logged as a status and as a number with a unit"] if marks & {"state", "value"} else []
    out += ["#1, #2 ...: the first, second ... channel with that name in the file"] if any(m.isdigit() for m in marks) else []
    return ["; ".join(out) + ". Not table or limit 1 and 2"] if out else []


def no_row(log: Log, args, text: str) -> None:
    """Stop, and say what range the filtered channels have."""
    seen = []
    if getattr(args, "where", None):
        for c in Expr(args.where, log).chans:
            vals = [v for v in log.held(c) if v == v]
            seen.append(f"{title(c)} " + (f"{fmt(min(vals))} to {fmt(max(vals))}" if vals else "is empty"))
    die(f"no row fits: {text}" + (f"; in this log: {', '.join(seen)}" if seen else ""))


# ============================================================================ info, channels, pins, stats, show

FUEL_SET = {"engine speed": "rpm", "MAP or MGP": "map|mgp", "TPS": "tps", "lambda": "lambda", "lambda target": "target",
            "closed loop trim": "cl", "long term trim": "lt", "ECT": "ect", "fuel cut": "fuelcut",
            "ignition cut": "igncut", "accel fuel": "accel",
            "injection pulse": "epw|pw"}


def cmd_info(args) -> int:
    log = load(args)
    d = log.details
    missing = [k for k, v in FUEL_SET.items() if not any(log.find(x) for x in v.split("|"))]
    pieces = log.piece[-1] + 1
    if log.kind == "csv":
        steps = sorted(b - a for a, b in zip(log.time, log.time[1:]) if b > a)
        step = steps[len(steps) // 2] if steps else 0.0
        rates = f"one grid of {fmt(1 / step, 1) if step else '-'} Hz for all; a slower channel repeats its value"
    else:
        periods: Dict[float, int] = {}
        for c in log.channels:
            periods[round(c.period, 6)] = periods.get(round(c.period, 6), 0) + 1
        rates = ", ".join(f"{fmt(1 / p, 1) if p else '?'} Hz: {n} channels" for p, n in sorted(periods.items()))
    if args.json:
        ld.print_json({"file": log.path, "kind": log.kind, "details": d, "seconds": span(log), "first": log.time[0],
                       "last": log.time[-1], "rows": log.n, "pieces": pieces, "channels": len(log.channels),
                       "samples": log.sampled_rows, "rates": rates, "missing_for_fuel_work": missing,
                       "notes": log.notes, "markers": [{"t": t, "name": n} for t, n, _ in log.markers]})
        return 0
    units = sorted({c.unit for c in log.channels if c.quantity})
    print(f"{fmt(span(log), 1)} s in {pieces} recording piece(s), {len(log.channels)} channels, "
          + ("all channels for fuel work present" if not missing else f"missing for fuel work: {', '.join(missing)}"))
    print("\n".join(f"{k}: {v}" for k, v in d.items()))
    absent = [n for n, k in (("ECU", "ecu"), ("firmware", "firmware")) if not ld.detail(log, k)]
    if absent:
        print(f"{', '.join(absent)}: not in this file (CSV: tick Device Information at export, or send the native log)")
    print(f"time: {fmt(log.time[0])} to {fmt(log.time[-1])} s; {log.sampled_rows} samples in the file; {rates}")
    print(f"units in the file: {', '.join(units) or 'none with a choice'}")
    if log.markers:
        shown = [f"{fmt(t)} {n}" for t, n, _ in log.markers]
        print(f"markers ({len(shown)}): {', '.join(shown[:8])}{' ...' if len(shown) > 8 else ''}")
    print("\n".join(head(log)[1:]) or "no doubt about the data found")
    return 0


def cmd_channels(args) -> int:
    log = load(args)
    words = args.text.lower().split() if args.text else []
    hits = [c for c in log.channels if all(w in c.name.lower() for w in words)]
    if args.live:
        hits = [c for c in hits if len({v for v in log.held(c) if v == v}) > 1]
    rtcr = ld.Rtcr(args.pclink) if args.pclink else None
    rows, data = [], []
    for c in hits[:args.limit]:
        vals = log.values(c)
        lo, hi, mean = (min(vals), max(vals), sum(vals) / len(vals)) if vals else (NAN,) * 3
        if is_state(c):
            tail = share_text(c, shares(log, c), 4)
        else:
            tail = f"{fmt(lo)} / {fmt(mean)} / {fmt(hi)}" if lo != hi else f"constant {fmt(lo)}"
        row = [c.label, c.unit or "-", str(c.id) if c.id else "-", tail + (" (filler value)" if ld.filler(c) else "")]
        if rtcr:
            row.append(rtcr.names.get(c.id, "-") if c.id else "- (no id in a CSV)")
        rows.append(row)
        data.append({"name": c.label, "unit": c.unit, "id": c.id, "min": lo, "mean": mean, "max": hi})
    if args.json:
        ld.print_json({"count": len(hits), "channels": data})
        return 0
    print(f"{len(hits)} of {len(log.channels)} channels" + (f" match '{args.text}'" if words else "")
          + (f", first {args.limit} shown (--limit)" if len(hits) > args.limit else ""))
    if rows:
        print(text_table(rows, ["channel", "unit", "id", "min / mean / max, or states"]
                         + (["name in the PCLink config"] if rtcr else [])))
    print("\n".join(name_note(hits[:args.limit]) + head(log)))
    return 0


PIN_NAME = re.compile(r"^((?:An (?:Volt|Temp)|ADIO|DI|Aux|Inj|Ign|CAN Aux|Virtual Aux|CAN DI) \d+)(?: (?:Duty|Freq))?"
                      r"(?: - (.*))?$")
PIN_ORDER = ("An Volt", "An Temp", "ADIO", "DI", "Inj", "Ign", "Aux", "Virtual Aux", "CAN DI", "CAN Aux")


def cmd_pins(args) -> int:
    log = load(args)
    pins: Dict[str, dict] = {}
    for c in log.channels:
        m = PIN_NAME.match(c.name)
        if not m:
            continue
        e = pins.setdefault(m.group(1), {"function": "", "status": "", "volt": ""})
        e["function"] = e["function"] or (m.group(2) or "").strip()
        vals = log.values(c)
        if vals and c.unit == "V":
            e["volt"] = f"{fmt(min(vals), 2)} to {fmt(max(vals), 2)} V"
        elif vals and not c.unit:
            e["status"] = share_text(c, shares(log, c), 3)
    keys = sorted(pins, key=lambda k: (PIN_ORDER.index(k.rsplit(" ", 1)[0]), int(k.rsplit(" ", 1)[1])))
    named = [k for k in keys if pins[k]["function"]]
    idle = [k for k in keys if k not in named]
    if args.json:
        ld.print_json({"pins": pins})
        return 0
    print(f"{len(named)} pins carry a function in this log, {len(idle)} show none")
    if named:
        print(text_table([[k, pins[k]["function"], pins[k]["status"], pins[k]["volt"]] for k in named],
                         ["pin", "function", "status", "voltage"]))
    if idle:
        print("without a function in the heading: " + ", ".join(idle))
    print("Only pins that were logged appear; the heading shows the function, not its settings")
    print("\n".join(head(log)))
    return 0


def cmd_stats(args) -> int:
    log = load(args)
    chans = pick(log, args.channels, CORE)
    mask, text = select(log, args)
    dt = log.dt()
    if not any(mask):
        no_row(log, args, text)
    secs = sum(d for d, m in zip(dt, mask) if m)
    rows, states, data = [], [], []
    for c in chans:
        if is_state(c):
            sh = shares(log, c, mask)
            states.append(f"{c.label}: {share_text(c, sh, 8)}")
            data.append({"name": c.label, "shares": {fmt(v): w for v, w in sh}})
            continue
        pairs = sorted((v, d or 1e-9) for v, d, m in zip(log.held(c), dt, mask) if m and v == v)
        if not pairs:
            rows.append([title(c)] + ["-"] * 7)
            continue
        total = sum(w for _, w in pairs)
        mean = sum(v * w for v, w in pairs) / total
        q = [pairs[0][0]] + [percentile(pairs, total, p) for p in (5, 50, 95)] + [pairs[-1][0], mean]
        sd = math.sqrt(sum(w * (v - mean) ** 2 for v, w in pairs) / total)
        rows.append([title(c)] + [fmt(x) for x in q] + [fmt(sd)])
        data.append({"name": c.label, "unit": c.unit, **dict(zip(("min", "p5", "median", "p95", "max", "mean"), q)),
                     "sd": sd})
    if args.json:
        ld.print_json({"where": text, "seconds": secs, "rows": sum(mask), "channels": data})
        return 0
    print(f"{sum(mask)} rows, {fmt(secs, 2)} s" + (f" where {text}" if text else " (whole log)")
          + "; percentiles and mean weighted by time")
    if rows:
        print(text_table(rows, ["channel", "min", "p5", "median", "p95", "max", "mean", "sd"]))
    print("\n".join(states + name_note(chans) + head(log)))
    return 0


def cmd_show(args) -> int:
    log = load(args)
    chans = pick(log, args.channels, CORE)
    if args.at is not None:
        lo, hi = args.at - args.window, args.at + args.window
        args.t_from = lo if args.t_from is None else max(lo, args.t_from)
        args.t_to = hi if args.t_to is None else min(hi, args.t_to)
    mask, text = select(log, args)
    idx = [i for i, m in enumerate(mask) if m]
    if not idx:
        no_row(log, args, text)
    step = args.every
    if step is None and len(idx) > args.max_rows and not args.where:
        step = (log.time[idx[-1]] - log.time[idx[0]]) / args.max_rows
    if step:
        out, last = [], -math.inf
        for i in idx:
            if log.time[i] - last >= step - 1e-9:
                out.append(i)
                last = log.time[i]
        idx = out
    cut, idx = len(idx) - args.max_rows, idx[:args.max_rows]
    cols = [(c, log.held(c)) for c in chans]
    if args.json:
        ld.print_json({"where": text, "columns": ["t"] + [title(c) for c in chans],
                       "rows": [[log.time[i]] + [v[i] for _, v in cols] for i in idx]})
        return 0
    print(f"{len(idx)} rows" + (f", {text}" if text else "") + (f"; one row per {fmt(step)} s" if step else "")
          + (f"; {cut} more rows not shown (--max-rows)" if cut > 0 else ""))
    print(text_table([[fmt(log.time[i])] + [ld.state_text(c.name, v[i]) if is_state(c) else fmt(v[i])
                                            for c, v in cols] for i in idx], ["t [s]"] + [title(c) for c in chans]))
    print("\n".join(name_note(chans) + head(log)))
    return 0


# ============================================================================ events


class Event:
    """level: 'problem', 'by design' (a function doing its work) or ''."""

    def __init__(self, i: int, kind: str, text: str, level, end: Optional[int] = None):
        self.i, self.kind, self.text, self.end = i, kind, text, i if end is None else end
        self.level = level if isinstance(level, str) else "problem" if level else ""

    @property
    def problem(self) -> bool:
        return self.level == "problem"


LIMIT_STATES = ("RPM Limit", "MAP Limit", "GP RPM Limit 1", "GP RPM Limit 2", "Speed Limit", "Launch Limit",
                "Cyclic Idle Limit", "Anti-lag Cut", "AntiLag Ignition Cut", "E-Throttle Limit", "Traction Limit",
                "Rotary Oil Pump Limit", "Voltage Limit", "Under Voltage", "Under Voltage Limit",
                "Overrun Fuel Cut Status", "Overrun Fuel Cut")
# Cuts the tuner has set up as a function. The GP RPM limits are not among them: protections are built with them
# (protection.md sections 1 and 14).
BY_DESIGN = ("RPM Limit", "Speed Limit", "Launch Limit", "Cyclic Idle Limit", "Anti-lag Cut", "AntiLag Ignition Cut",
             "Traction Limit", "Overrun Fuel Cut Status", "Overrun Fuel Cut", "Launch RPM Limit", "Overrun Flag",
             "Cyclic Idle Active", "Torque Management Cut %", "Power Management Cut")
# The help names no setting and no cut for the low voltage side (protection.md section 7).
NO_CUT = ("Under Voltage", "Under Voltage Limit", "Low Supply Voltage Flag")
CUT_VALUES = ("Torque Management Cut %", "Power Management Cut")
FUNCTIONS = {"Launch Control Status": (1,), "Anti-Lag Status": (1, 4, 5, 6), "Traction Status": (5,),
             "Torque Management Status": (1,), "Power Management": (1,), "Power Management Status": (1,)}   # acting now
WATCHED = LIMIT_STATES + (
    "Engine Kill", "Engine Kill Status", "Max Ignition", "Throttle Safety", "Launch Control Status", "Anti-Lag Status",
    "Traction Status",
    "Torque Management Status", "Power Management", "Gear Shift Status", "Nitrous Control", "Knock System Status",
    "Boost Status", "CL Lambda Status 1", "CL Lambda Status 2", "Lambda 1 Status", "Lambda 2 Status",
    "Lambda 1 Error", "Lambda 2 Error", "Fuel Table 1", "Fuel Table 2", "Ignition Table1", "Ignition Table2",
    "Sec Injection Lockout", "Ter Injection Lockout", "Fuel Calculation", "Oil Pressure Switch", "Stop", "Stop Switch",
    "Ethanol Sensor Status", "Inlet Bank 1 Signal", "Inlet Bank 2 Signal", "Exhaust Bank 1 Signal",
    "Exhaust Bank 2 Signal", "Inlet Bank 1 Sys Status", "Exhaust Bank 1 Sys Status")
ACTING = (1, 4)   # a limit state that is active or decaying
EVENT_KINDS = ("cut", "state", "fault", "trigger", "knock", "duty", "supply", "engine", "ecu", "e-throttle", "marker")
SHIFTING = (5, 6, 7, 8, 9, 19, 20, 21, 22, 23, 24, 26)   # Gear Shift Status numbers of a shift [assumed: help order]


# limit state -> what it is compared with. Speed Limit uses one of the two, by the setting Speed Source (protection.md section 6)
MEASURED = {"RPM Limit": ("Engine Speed",), "MAP Limit": ("MAP",), "Launch Limit": ("Engine Speed",),
            "Speed Limit": ("Driving Wheel Speed", "Driven Wheel Speed")}


def limit_values(log: Log, name: str, rows: Sequence[int]) -> str:
    """' (limit 140 kPa, highest MAP 141 kPa, Boost Target 240 kPa)' : highest measured value while the limit acts. The pair shows
    a limit that was entered as gauge pressure."""
    parts = []
    lim = log.find(f"{name}#value")
    measured = [c for c in map(log.find, MEASURED.get(name, ())) if c is not None]
    if lim is not None and lim.unit:
        parts.append(f"limit {fmt(log.held(lim)[rows[0]])} {lim.unit}")
    for seen in measured:
        parts.append(f"{'highest ' if len(rows) > 1 else ''}{seen.name} {fmt(max(log.held(seen)[k] for k in rows))} {seen.unit}")
    if name == "Speed Limit" and measured:
        parts.append("which one counts is the setting Speed Source, not in the log")
    boost = log.find("Boost Target") if name == "MAP Limit" else None
    if boost is not None and log.held(boost)[rows[0]] > 0:
        parts.append(f"{boost.name} {fmt(log.held(boost)[rows[0]])} {boost.unit}")
    return f" ({', '.join(parts)})" if parts else ""


STAGE_2_ON = 50.0      # kPa, the typical value in the help (boost_control_settings); the log does not hold the setting


def boost_held_down(log: Log, rows: Sequence[int]) -> str:
    """A MAP Limit cut far below Boost Target with a constant WGate DC: the loop is then probably still in stage 1, so the
    duty says nothing about its authority. '' if this is not the case or a channel is missing."""
    limit, seen, goal, gate = state_channel(log, "MAP Limit"), log.find("MAP"), log.find("Boost Target"), log.find("WGate DC")
    if limit is None or seen is None or goal is None or gate is None or {seen.quantity, goal.quantity} != {"pressure"}:
        return ""
    on, m, g, w = log.held(limit), log.in_base(seen), log.in_base(goal), log.held(gate)
    act = [k for k in rows if on[k] == 1 and m[k] == m[k] and g[k] == g[k] and w[k] == w[k]]
    if not act or log.time[act[-1]] - log.time[act[0]] < 0.3 or min(g[k] - m[k] for k in act) <= STAGE_2_ON:
        return ""
    duty = [w[k] for k in act]
    if min(duty) <= 0 or max(duty) - min(duty) > 0.5:
        return ""
    return (f"WGate DC constant at {fmt(duty[0])}% with MAP far below Boost Target: probably the fixed Stage 1 Duty, not a "
            f"clamp. The cut holds the pressure down, so this log cannot judge boost control (boost.md section 18)")


# States that are Active while the ECU kills the engine; Throttle Safety applies an engine kill [help: analog_runtimes]
KILLS = ("Engine Kill", "Engine Kill Status", "Throttle Safety")


def split_cuts(rs: List[Tuple[int, int]], kinds: List[frozenset], causes: List[frozenset]) -> List[
        Tuple[int, int, frozenset, frozenset]]:
    """(first row, last row, kinds, causes left over from the cut before) of every cut.

    Two cuts that follow each other without a pause are two events. A new one starts when nothing is left of the kind of
    cut (fuel, ignition) or of the causes the event began with, or when a new cause brings a new kind of cut; what then
    still decays belongs to the event before."""
    none: frozenset = frozenset()
    out = []
    for a, b in rs:
        start, kind, cause, old_kind, old_cause = a, kinds[a], causes[a], none, none
        for k in range(a + 1, b + 1):
            if not kinds[k]:                    # a short pause inside a merged stretch
                continue
            now_kind, now = kinds[k] - old_kind, causes[k] - old_cause
            added = bool(kind and cause and now_kind - kind and now - cause)
            if now_kind and (added or not now_kind & kind or (cause and now and not now & cause)):
                out.append((start, k - 1, old_kind, old_cause))
                if added:
                    old_kind, old_cause = kind, cause
                    kind, cause = now_kind - kind, now - cause
                else:
                    kind, cause, old_kind, old_cause = now_kind, now - cause or now, none, cause if now - cause else none
                start = k
            cause = cause or now
        out.append((start, b, old_kind, old_cause))
    return out


def cut_events(log: Log, gap: float) -> List[Event]:
    fuel, ign = log.find("fuelcut"), log.find("igncut")
    if fuel is None and ign is None:
        return []
    zero = [0.0] * log.n
    a, b = (log.held(fuel) if fuel else zero), (log.held(ign) if ign else zero)
    flags = log.find("flags")
    fl = log.held(flags) if flags else None

    def states(names):
        return [(n, log.held(c)) for n in names for c in [state_channel(log, n)] if c]

    lims, works, kill = states(LIMIT_STATES), states(FUNCTIONS), states(KILLS)
    vals = [(n, log.held(c)) for n in CUT_VALUES for c in [log.find(n)] if c]
    gs, pedal = state_channel(log, "Gear Shift Status"), log.find("aps") or log.find("tps")
    kinds = [frozenset(n for n, v in (("fuel", x), ("ignition", y)) if v > 0) for x, y in zip(a, b)]
    causes = [frozenset(n for n, v in lims if v[k] in ACTING and n not in NO_CUT) if kinds[k] else frozenset()
              for k in range(log.n)]
    out = []
    for i, j, old_kind, old in split_cuts(merge(runs([bool(k) for k in kinds], log.piece), log, gap), kinds, causes):
        rows = range(i, j + 1)
        on = [name for name, v in lims if any(v[k] in ACTING for k in rows)]
        word = 0
        for k in rows if fl is not None else ():
            word |= int(fl[k]) if finite(fl[k]) and 0 <= fl[k] < 65536 else 0
        on += [f"{n} (flags word)" for n in ld.flag_names(word) if n not in ("Maximum Ignition Flag", "Empty") and n not in on]
        on += [n for n, v in vals if any(v[k] > 0 for k in rows)]
        on += [n for n, v in kill if any(v[k] == 1 for k in rows)]
        plain = {n: n.replace(" (flags word)", "") for n in on}
        on = [n for n in on if plain[n] not in old]
        why = [n for n in on if plain[n] not in NO_CUT]
        design = [n for n in why if plain[n] in BY_DESIGN]
        shift = sorted({ld.state_text(gs.name, log.held(gs)[k]) for k in rows if log.held(gs)[k] in SHIFTING}) if gs else []
        if shift:
            why.append(f"gear shift ({', '.join(shift[:2])})")
            design.append(why[-1])
        beside = [n for n, v in works if any(v[k] in FUNCTIONS[n] for k in rows)]
        if not why and fuel and pedal and max(a[k] for k in rows) >= 99.5 and max(b[k] for k in rows) == 0 and \
                all(log.held(pedal)[k] < 3 for k in rows):
            why = ["looks like overrun: fuel only, 100%, throttle closed; its status is not logged"]
            design = why
        known = bool(why)
        text = [n + limit_values(log, plain[n], rows) if n in LIMIT_STATES else n for n in why] or ["cause not in the log"]
        text += [f"active at the same time: {', '.join(beside)}"] if beside else []
        held = boost_held_down(log, rows) if "MAP Limit" in plain.values() and "MAP Limit" not in old else ""
        text += [held] if held else []
        also = [n for n in on if plain[n] in NO_CUT]
        text += [f"also set: {', '.join(also)}, which no help page describes as a cut"] if also else []
        peak = [f"{n} up to {fmt(max(v[k] for k in rows), 1)}%" for n, v in (("fuel cut", a), ("ignition cut", b))
                if max(v[k] for k in rows) > 0 and n.split()[0] not in old_kind]
        if why and all("verrun" in n for n in why):
            text[0] = f"overrun fuel cut, as set up: {text[0]}" if "looks like" not in text[0] else text[0]
        fine = len(design) == len(why) if known else bool(beside)
        out.append(Event(i, "cut", f"{' and '.join(peak)}, {fmt(log.time[j] - log.time[i], 2)} s: {'; '.join(text)}",
                         "by design" if fine else "problem", j))
    return out


def is_bad(name: str, v: float) -> bool:
    if name in LIMIT_STATES:
        return v == 1 and "Overrun" not in name
    if name in KILLS or name == "Oil Pressure Switch":
        return v == 1 or (v == 3 and name != "Oil Pressure Switch")
    if name.endswith(" Error"):
        return v > 1                       # 1 = OK [pdf: can-lambda-manual p17]
    if name.startswith("CL Lambda"):
        return v in (3, 4)
    return name == "Fuel Calculation" and v > 0


def state_events(log: Log, per_channel: int, cuts: Sequence[Event]) -> List[Event]:
    """Changes of the watched states. A limit or an engine kill that acts while a cut is listed is not counted a second time.

    Oil Pressure Switch is Active in every stopped engine: with engine speed logged, find_events judges it."""
    oil_later = log.find("rpm") is not None
    covered = [False] * log.n
    for e in cuts:
        for k in range(max(0, e.i - 1), min(log.n, e.end + 2)):
            covered[k] = True

    def level(name: str, rows: Sequence[int], v) -> str:
        if name == "Oil Pressure Switch" and oil_later:
            return ""
        bad = [i for i in rows if is_bad(name, v[i])]
        counted = (name in LIMIT_STATES or name in KILLS) and all(v[i] == 1 for i in bad)     # a kill Fault is no cut cause
        if not bad or (counted and any(covered[i] for i in bad)):
            return ""
        return "by design" if name in BY_DESIGN else "problem"

    out = []
    for name in WATCHED:
        c = state_channel(log, name)
        if c is None:
            continue
        v = log.held(c)
        ch = [i for i in range(1, log.n) if v[i] != v[i - 1] and v[i] == v[i] and v[i - 1] == v[i - 1]]
        if name.startswith("CL Lambda"):   # increase and decrease alternate all the time: one state for this list
            ch = [i for i in ch if not (v[i] in (1, 2) and v[i - 1] in (1, 2))]
        if len(ch) > per_channel:
            out.append(Event(ch[0], "state", f"{name} changes {len(ch)} times to {fmt(log.time[ch[-1]])} s: "
                             f"{share_text(c, shares(log, c), 5)}", level(name, ch, v), ch[-1]))
            continue
        first = next((i for i in range(log.n) if v[i] == v[i]), None)
        if first is not None and is_bad(name, v[first]):
            out.append(Event(first, "state", f"{name} is {ld.state_text(name, v[first])} from the start"
                             + ("" if ch else " to the end"), level(name, [first], v)))
        out += [Event(i, "state", f"{name}: {ld.state_text(name, v[i - 1])} -> {ld.state_text(name, v[i])}"
                      + (limit_values(log, name, [i]) if name in LIMIT_STATES and v[i] == 1 else ""),
                      level(name, [i], v)) for i in ch]
    return out


def rhythm(log: Log, rows: Sequence[int]) -> str:
    """'every 0.42 s ...' when rises of a counter come at a regular interval, else ''."""
    ts = [log.time[i] for i in rows]
    gaps = sorted(b - a for a, b, i, j in zip(ts, ts[1:], rows, rows[1:]) if log.piece[i] == log.piece[j])
    if len(gaps) < 5:
        return ""
    mid = statistics.median(gaps)
    even = sum(1 for g in gaps if abs(g - mid) <= 0.2 * mid) / len(gaps)
    return (f"every {fmt(mid, 2)} s, regular in {fmt(100 * even, 0)}% of the intervals: points to a tooth count or pattern "
            f"that does not match the wheel, not to noise") if even >= 0.75 and mid > 0 else ""


def engine_phase(log: Log) -> str:
    """What is known about the engine in rows that are not settled."""
    return ("while cranking or just started" if log.find("rpm") else
            "(cranking or running is not known: Engine Speed is not logged)")


def sync_events(log: Log, state: Channel, rv: Sequence[float], settled: Sequence[bool], dropped: Sequence[bool],
                min_rpm: float, gap: float) -> List[Event]:
    """Trigger 1 State that falls back from counting. 7 Counting and up need a sync, 0 to 6 come before it, also
    with a speed on display [help: trigger_runtimes] (log-channels-2.md). `dropped`: rows of a short speed dropout."""
    v, out = log.held(state), []
    lost = []
    for a, b in runs([settled[i] and v[i] < 7 for i in range(log.n)], log.piece):
        fast = any(rv[i] > 2 * min_rpm or dropped[i] for i in range(a, b + 1))
        found = b + 1 < log.n and log.piece[b + 1] == log.piece[b] and v[b + 1] >= 7
        # near idle speed a short fall without a new sync is the engine being switched off [assumed: 1 s]
        if fast or found or log.time[b] - log.time[a] > 1.0:
            lost.append((a, b))
    for a, b in merge(lost, log, gap):
        out.append(Event(a, "trigger", f"Trigger 1 State {ld.state_text(state.name, v[a])} in a running engine: sync lost, "
                         f"{fmt(log.time[b] - log.time[a], 2)} s", True, b))
    # a fall counts when the engine syncs again: the last one is a stop. So is one with 0 Idle (no triggers) for more
    # than 1 s before the next sync [assumed: limit]: the engine stood still and was started again
    stopped = set()
    for a, b in runs([x == 0 for x in v], log.piece):
        if log.time[min(b + 1, log.n - 1)] - log.time[a] > 1.0:
            stopped.add(a)
    back, synced, fell, stop = [], False, None, False
    for i in range(log.n):
        if i and log.piece[i] != log.piece[i - 1]:
            synced, fell = False, None
        stop = stop or i in stopped
        if v[i] >= 7:
            if fell is not None and not settled[fell] and not stop:
                back.append(fell)
            synced, fell, stop = True, None, False
        elif v[i] < 7 and synced:                 # not a blank cell (NaN)
            synced, fell = False, i
    if back:
        shown = ", ".join(f"{fmt(log.time[i], 2)} s" for i in back[:6]) + (" ..." if len(back) > 6 else "")
        out.append(Event(back[0], "trigger", f"{state.name} falls back from counting {engine_phase(log)} "
                         f"{len(back)} times ({shown}): sync lost and found again", len(back) >= 3, back[-1]))
    return out


def counter_events(log: Log, key: str, kind: str, gap: float,
                   settled: Optional[Sequence[bool]] = None) -> List[Event]:
    """Rises of a counter. With `settled`, rises before the engine runs steadily are one event: the help calls a few
    trigger errors at the start of cranking normal; ten or more are not  [assumed: limit]. Without engine speed nothing
    shows that the engine was cranking, so any rise counts."""
    c = log.find(key)
    if c is None:
        return []
    v = log.held(c)
    up = [i > 0 and v[i] > v[i - 1] and log.piece[i] == log.piece[i - 1] for i in range(log.n)]
    out = []
    if settled is not None:
        early = [i for i in range(log.n) if up[i] and not settled[i]]
        if early:
            rise = sum(v[i] - v[i - 1] for i in early)
            beat, rpm, stops = rhythm(log, early), log.find("rpm"), 0
            if rpm is not None:
                r = log.held(rpm)
                stops = sum(1 for i in range(early[0] + 1, early[-1] + 1) if r[i] == 0 and r[i - 1] > 0)
            out.append(Event(early[0], kind, f"{c.name} +{fmt(rise)} {engine_phase(log)}, to "
                             f"{fmt(log.time[early[-1]])} s" + (f"; {beat}" if beat else "")
                             + (f"; engine speed drops to 0 {stops} times in between" if stops else ""),
                             rpm is None or rise >= 10 or bool(beat), early[-1]))
        up = [u and s for u, s in zip(up, settled)]
    for a, b in merge(runs(up, log.piece), log, gap):
        rise = sum(v[k] - v[k - 1] for k in range(a, b + 1) if up[k])
        within = f" within {fmt(log.time[b] - log.time[a], 2)} s" if b > a else ""
        out.append(Event(a, kind, f"{c.name} +{fmt(rise)} to {fmt(v[b])}{within}", True, b))
    return out


def first_samples(log: Log, c: Channel) -> List[int]:
    """For each row, the row of the channel's first own sample in that recording piece (channels can start late)."""
    out: List[int] = []
    for i in range(log.n):
        if i and log.piece[i] == log.piece[i - 1]:
            out.append(out[-1])
        else:
            k = bisect.bisect_left(c.times, log.time[i] - 1e-7)
            out.append(log.row_at(c.times[k]) if k < len(c.times) else log.n - 1)
    return out


def find_events(log: Log, args) -> List[Event]:
    rpm = log.find("rpm")
    rv = log.held(rpm) if rpm else [NAN] * log.n
    running = [v >= args.min_rpm for v in rv]
    out = cut_events(log, args.gap)
    out += state_events(log, args.per_channel, out)
    for t, name, _ in log.markers:
        i = log.row_at(t)
        if not re.match(r"Record (Start|Resume)|EOL|SOL|History|PC Logged", name):
            out.append(Event(i, "marker", name, "Reconnected" in name))
    # running for 1.5 s without a break: past cranking. A recording that begins or resumes with the engine running is too
    first = first_samples(log, rpm) if rpm else [0] * log.n
    # a running engine cannot stop and start again within 1 s [assumed: limit]: such a gap is a lost speed, not a new start
    settled, dropped = [False] * log.n, [False] * log.n
    stretches: List[Tuple[int, int]] = []
    gaps: List[Tuple[int, int]] = []
    for a, b in runs(running, log.piece):
        z = stretches[-1][1] if stretches else -1
        if z >= 0 and settled[z] and log.piece[z] == log.piece[a] and log.time[a] - log.time[z] <= 1.0:
            for k in range(z + 1, a):
                dropped[k] = True
            for k in range(z + 1, b + 1):
                settled[k] = True
            stretches[-1] = (stretches[-1][0], b)
            gaps.append((z + 1, a - 1))
            continue
        for k in range(a, b + 1):
            settled[k] = a <= first[a] or log.time[k] - log.time[a] > 1.5
        stretches.append((a, b))
    drops = []
    for a, b in gaps:
        if any(rv[k] == 0 for k in range(a, b + 1)):
            drops.append((a, b))
        else:
            out.append(Event(a, "engine", f"engine speed falls below {fmt(args.min_rpm)} RPM in a running engine, back "
                             f"after {fmt(log.time[b + 1] - log.time[a], 2)} s", False, b))
    for a, b in merge(drops, log, args.gap):
        out_for = [log.time[y + 1] - log.time[x] for x, y in drops if a <= x <= b]
        back = (f"{len(out_for)} times, longest {fmt(max(out_for), 2)} s" if len(out_for) > 1 else
                f"once, back after {fmt(out_for[0], 2)} s")
        out.append(Event(a, "trigger", f"engine speed drops to 0 in a running engine {back}: trigger signal or sync "
                         f"lost, or an ECU restart", True, b))
    if rpm:
        spikes = []
        for a, b in merge(stretches, log, 0.3):
            if log.time[b] - log.time[a] < 0.3 and a > first[a]:
                spikes.append(a)
                continue
            if a > first[a]:
                out.append(Event(a, "engine", f"engine speed passes {fmt(args.min_rpm)} RPM (start)", False))
            if b + 1 < log.n and log.piece[b] == log.piece[b + 1]:
                near = [rv[k] for k in range(b, log.row_at(log.time[b] + 2) + 1) if log.piece[k] == log.piece[b]]
                out.append(Event(b, "engine", f"engine speed falls below {fmt(args.min_rpm)} RPM"
                                              + (" and to 0 (stopped)" if min(near) == 0 else ""), False))
        if spikes:
            out.append(Event(spikes[0], "trigger", f"engine speed above {fmt(args.min_rpm)} RPM for less than 0.3 s, "
                             f"{len(spikes)} time(s) to {fmt(log.time[spikes[-1]])} s: a kick while cranking, or a wrong "
                             f"trigger signal", len(spikes) > 2, spikes[-1]))
    # the channel is one number that steps through the stored codes [assumed: 29 and 59 alternate in one G5 log]
    fc, fcount = log.find("faults"), log.find("Fault Code Count")
    if fc:
        v, seen = log.held(fc), {}
        for i in range(log.n):
            if v[i] > 0 and v[i] == int(v[i]):
                seen.setdefault(int(v[i]), [i, i])[1] = i
        out += [Event(a, "fault", f"fault code {code}: {ld.fault_text(code)}, seen until {fmt(log.time[b])} s", True, b)
                for code, (a, b) in seen.items()]
    elif fcount:
        v = log.held(fcount)
        start = next((i for i in range(log.n) if v[i] == v[i]), None)
        if start is not None and v[start] > 0:
            out.append(Event(start, "fault", f"Fault Code Count is {fmt(v[start])} from the start; the code is not logged",
                             True))
        out += [Event(i, "fault", f"Fault Code Count {fmt(v[i - 1])} -> {fmt(v[i])}; the code is not logged",
                      v[i] > v[i - 1]) for i in range(1, log.n)
                if v[i] != v[i - 1] and v[i] == v[i] and v[i - 1] == v[i - 1]]
    out += counter_events(log, "trigerr", "trigger", args.gap, settled)
    ts = state_channel(log, "Trigger 1 State")
    if ts:
        out += sync_events(log, ts, rv, settled, dropped, args.min_rpm, args.gap)
    out += counter_events(log, "Knock Count Global", "knock", 1.0)
    for key in ("duty", "Injector Duty Cycle (Sec)"):
        c = log.find(key)
        if c:
            v = log.held(c)
            for a, b in merge(runs([x >= args.duty for x in v], log.piece), log, 0.5):
                out.append(Event(a, "duty", f"{c.name} at or above {fmt(args.duty)}%, up to {fmt(max(v[a:b + 1]), 1)}%, "
                                            f"{fmt(log.time[b] - log.time[a], 2)} s", True, b))
    vb = log.find("vbat")
    if vb and rpm:
        v = log.held(vb)
        for a, b in merge(runs([r and x < args.volts for r, x in zip(settled, v)], log.piece), log, 0.5):
            out.append(Event(a, "supply", f"{vb.name} below {fmt(args.volts)} V with the engine running, down to "
                                          f"{fmt(min(v[a:b + 1]), 2)} V, {fmt(log.time[b] - log.time[a], 2)} s", True, b))
    oil = state_channel(log, "Oil Pressure Switch")
    if oil and rpm:
        v = log.held(oil)
        for a, b in merge(runs([r and x == 1 for r, x in zip(settled, v)], log.piece), log, 0.5):
            out.append(Event(a, "state", f"{oil.name} is Active (pressure too low) with the engine running, "
                                         f"{fmt(log.time[b] - log.time[a], 2)} s", True, b))
    ert = log.find("running")
    if ert:
        v = log.held(ert)
        out += [Event(i, "ecu", "Engine Running Time falls back while the engine turns: ECU restart or sync lost", True)
                for i in range(1, log.n)
                if v[i] < v[i - 1] and settled[i] and log.piece[i] == log.piece[i - 1]]
    for c in log.channels:
        if c.name.endswith("Error Accumulator"):
            v = log.held(c)
            for a, b in merge(runs([x >= 30 for x in v], log.piece), log, 1.0):
                out.append(Event(a, "e-throttle", f"{c.name} up to {fmt(max(v[a:b + 1]))}% (100% shuts the throttle "
                                 f"down)", True, b))
    out.sort(key=lambda e: (e.i, e.kind))
    return out


def cmd_events(args) -> int:
    kinds = {k.strip() for k in args.kind.split(",")} if args.kind else None
    for k in sorted((kinds or set()) - set(EVENT_KINDS)):
        die(f"--kind {k}: not one of {', '.join(EVENT_KINDS)}")
    log = load(args)
    evs = find_events(log, args)
    evs = [e for e in evs if (not kinds or e.kind in kinds) and (not args.problems or e.problem)
           and (args.t_from is None or log.time[e.end] >= args.t_from)
           and (args.t_to is None or log.time[e.i] <= args.t_to)]
    bad = [e for e in evs if e.problem]
    ctx = [(c, log.held(c)) for c in pick(log, args.channels, ("rpm", "map", "tps", "lambda", "target"))]
    absent = [n for n, k in (("Engine Speed", "rpm"), ("% Fuel Cut", "fuelcut"), ("% Ignition Cut", "igncut"),
                             ("Fault Codes", "faults"), ("Trig1 Err Counter", "trigerr"), ("Knock Count Global", "Knock Count Global"),
                             ("limiter states", "RPM Limit#state")) if log.find(k) is None]
    if args.json:
        ld.print_json({"problems": len(bad), "not_logged": absent, "notes": log.notes, "events": [
            {"t": log.time[e.i], "end": log.time[e.end], "kind": e.kind, "text": e.text, "problem": e.problem,
             "class": e.level, "state": {c.label: v[e.i] for c, v in ctx}} for e in evs]})
        return 1 if bad else 0
    count: Dict[str, int] = {}
    for e in bad:
        count[e.kind] = count.get(e.kind, 0) + 1
    print((f"{len(bad)} problem event(s): " + ", ".join(f"{n} {k}" for k, n in count.items())) if bad else
          "no problem event found" + (" in what was logged" if absent else ""), end="")
    design = sum(1 for e in evs if e.level == "by design")
    print(f"; {design} by design (limiter, shift, launch, overrun ...)" if design else "")
    if absent:
        print(f"cannot be seen, not logged: {', '.join(absent)}")
    mark = {"problem": "!", "by design": "d", "": ""}
    rows = [[mark[e.level], fmt(log.time[e.i]), e.kind] + [fmt(v[e.i], 2) for _, v in ctx] + [e.text]
            for e in evs[:args.limit]]
    if rows:
        print(text_table(rows, ["", "t [s]", "kind"] + [title(c) for c, _ in ctx] + ["event"]))
    if len(evs) > args.limit:
        print(f"{len(evs) - args.limit} more events (--limit, --kind, --problems, --from)")
    print("'!' = problem, 'd' = a function working as set up. The other columns are the values at the "
          "start of the event. '?' after a state text: the "
          "numbering is assumed")
    print("\n".join(head(log)))
    return 1 if bad else 0


# ============================================================================ trims, knock, clipped


LOAD_STEPS = {"kpa": 20.0, "psi": 3.0, "bar": 0.2, "mpa": 0.02}   # about 20 kPa in each pressure unit


def cmd_trims(args) -> int:
    log = load(args)
    cl, rpm = log.must("cl", "trims"), log.must("rpm", "trims")
    load_c = log.find("map") or log.find("mgp") or log.find("tps")
    if load_c is None:
        die("no MAP, MGP or TPS (Main) in the log")
    lt, st = log.find("lt"), log.find("clstate")
    cv, rv, yv, dt = log.held(cl), log.held(rpm), log.held(load_c), log.dt()
    lv = log.held(lt) if lt else [0.0] * log.n
    sv = log.held(st) if st else None
    run = [r >= args.min_rpm and c == c for r, c in zip(rv, cv)]
    act = [r and (sv[i] in (1, 2, 3, 4) if sv is not None else cv[i] != 0) for i, r in enumerate(run)]
    secs_run, secs = sum(d for d, m in zip(dt, run) if m), sum(d for d, m in zip(dt, act) if m)
    if not secs:
        why = f": {share_text(st, shares(log, st, run))}" if st else " (trim 0 all the time; its status is not logged)"
        applied = any(abs(v) > 0.05 for v in lv if v == v)
        if args.json:
            ld.print_json({"seconds_active": 0, "seconds_running": secs_run, "why": "closed loop never works" + why,
                           "long_term_applied": applied, "cells": []})
            return 0
        print("closed loop never works in this log" + why)
        if applied:
            print("but the long term trim is not 0 and is applied")
        print("\n".join(head(log)))
        return 0
    tot = [c + (x if x == x else 0.0) for c, x in zip(cv, lv)]
    w_x = args.rpm_step
    w_y = args.load_step or (LOAD_STEPS.get(load_c.unit.lower(), 3.0) if load_c.quantity else 10.0)
    cells: Dict[Tuple[float, float], List[float]] = {}
    for i in range(log.n):
        if act[i] and dt[i] and yv[i] == yv[i]:
            e = cells.setdefault((math.floor(yv[i] / w_y) * w_y, math.floor(rv[i] / w_x) * w_x), [0.0, 0.0])
            e[0] += dt[i]
            e[1] += dt[i] * tot[i]
    mean = sum(d * x for d, x, m in zip(dt, tot, act) if m) / secs
    live = [x for x, m in zip(cv, act) if m]
    clamp = sum(d for i, d in enumerate(dt) if act[i] and sv is not None and sv[i] in (3, 4))
    if args.json:
        ld.print_json({"seconds_active": secs, "seconds_running": secs_run, "mean_total": mean, "short_min": min(live),
                       "short_max": max(live), "seconds_at_clamp": clamp if sv is not None else None,
                       "cells": [{"load": k[0], "rpm": k[1], "seconds": e[0], "mean": e[1] / e[0]}
                                 for k, e in sorted(cells.items())]})
        return 0
    print(f"closed loop adds {mean:+.1f}% on average (short {'+ long ' if lt else ''}term), short term from "
          f"{min(live):+.1f} to {max(live):+.1f}%, working {fmt(secs, 1)} of {fmt(secs_run, 1)} s with the engine running")
    if clamp:
        print(f"at the trim limit for {fmt(clamp, 1)} s: there the trim understates the error of the base fuel")
    if st:
        print(f"{st.label} with the engine running: {share_text(st, shares(log, st, run), 8)}")
    if not lt:
        print("CL Lambda LT corr. is not logged: a long term trim would come on top")
    xs, ys = sorted({k[1] for k in cells}), sorted({k[0] for k in cells})
    rows = [[fmt(y)] + [f"{cells[(y, x)][1] / cells[(y, x)][0]:+.1f}/{cells[(y, x)][0]:.1f}"
                        if (y, x) in cells and cells[(y, x)][0] >= args.min_time else "." for x in xs] for y in ys]
    print(text_table(rows, [f"{load_c.name} [{load_c.unit}] from"] + [f"{fmt(x)} RPM" for x in xs]))
    print(f"cell = mean total trim % / seconds, '.' = under {fmt(args.min_time)} s; steps {fmt(w_x)} RPM and "
          f"{fmt(w_y)} {load_c.unit}. Positive = the ECU adds fuel: the base is too lean there, or the sensor reads lean")
    c2 = log.find("cl2")
    if c2 and any(abs(v) > 0.05 for v in log.held(c2) if v == v):
        both = [(d, b - a) for d, a, b, m in zip(dt, cv, log.held(c2), act) if m and b == b]
        w = sum(d for d, _ in both)
        if w:
            d2 = sum(d * x for d, x in both) / w
            print(f"bank 2 differs from bank 1 by {d2:+.1f}% on average"
                  + (": a bank difference belongs in individual cylinder trims, not in the table" if abs(d2) > 3 else ""))
    print("\n".join(head(log)))
    return 0


KNOCK_NAME = re.compile(r"(?:Knock Table (\d+) (Counter|Level)|Knk (Counter|Level) Cyl (\d+)|"
                        r"Knock (I|F)-?Trim (?:Cyl|Inj) (\d+))$")


def cmd_knock(args) -> int:
    log = load(args)
    rpm, mp = log.find("rpm"), log.find("map") or log.find("mgp")
    fam: Dict[int, Dict[str, Channel]] = {}
    for c in log.channels:
        m = KNOCK_NAME.match(c.name)
        if m:
            what = (m.group(2) or m.group(3) or "").lower() or ("itrim" if m.group(5) == "I" else "ftrim")
            fam.setdefault(int(m.group(1) or m.group(4) or m.group(6)), {})[what] = c
    glob, st = log.find("Knock Count Global"), log.find("Knock System Status")
    if not fam and glob is None:
        die("no knock channel in the log (Knock Table n Counter, Knock Count Global, Knock I-Trim Cyl n)")
    run = [v >= args.min_rpm for v in log.held(rpm)] if rpm else [True] * log.n

    def rises(c: Channel) -> List[Tuple[int, float]]:
        v = log.held(c)
        return [(i, v[i] - v[i - 1]) for i in range(1, log.n) if v[i] > v[i - 1] and log.piece[i] == log.piece[i - 1]]

    rows, data = [], []
    for n in sorted(fam):
        ch = fam[n]
        up = rises(ch["counter"]) if "counter" in ch else []
        lv = [x for x, r in zip(log.held(ch["level"]), run) if r and x == x] if "level" in ch else []
        it, ft = ([x for x in log.held(ch[k]) if x == x] if k in ch else [] for k in ("itrim", "ftrim"))
        where = "-"
        if up and rpm:
            r = [log.held(rpm)[i] for i, _ in up]
            where = f"{fmt(min(r), 0)} to {fmt(max(r), 0)} RPM"
            if mp:
                y = [log.held(mp)[i] for i, _ in up]
                where += f", {fmt(min(y), 1)} to {fmt(max(y), 1)} {mp.unit}"
        rise = sum(x for _, x in up)
        if rise or any(it) or any(ft) or any(lv):
            rows.append([str(n), fmt(rise) if "counter" in ch else "-", fmt(max(lv)) if lv else "-",
                         fmt(min(it), 1) if it else "-", fmt(max(ft), 1) if ft else "-", where])
        data.append({"allocation": n, "count": rise, "max_level": max(lv, default=None),
                     "min_itrim": min(it, default=None), "max_ftrim": max(ft, default=None), "where": where})
    count = max(sum(x for _, x in rises(glob)) if glob else 0.0, sum(d["count"] for d in data))
    if args.json:
        ld.print_json({"count": count, "allocations": data})
        return 0
    worst = max(data, key=lambda d: d["count"], default=None)
    print((f"knock counted {fmt(count)} time(s)" + (f", most on allocation {worst['allocation']} ({fmt(worst['count'])})"
                                                    if worst and worst["count"] else "")) if count else
          "no knock counted in this log")
    if st:
        print(f"{st.label} with the engine running: {share_text(st, shares(log, st, run), 8)}")
        if not any(v == 0 and r for v, r in zip(log.held(st), run)):
            print("knock control was never in the state 0 Active? here: no count proves nothing")
    else:
        print("Knock System Status is not logged: a zero count can mean that knock control was off")
    if rows:
        print(text_table(rows, ["allocation", "counts", "max level", "min I-trim [deg]", "max F-trim [%]",
                                "where counted"]))
    print("allocation n is a cylinder only if the knock windows are set that way in the tune. Levels have no unit. A "
          "count is 'level above threshold': noise counts too")
    print("\n".join(head(log)))
    return 0


class Flat:
    """A signal that sits at one end of its range."""

    def __init__(self, level: float, seconds: float, longest: float, top: bool, sure: bool, why: str = "",
                 start: float = 0.0, rows: Sequence[bool] = ()):
        self.level, self.seconds, self.longest, self.top, self.sure, self.why = level, seconds, longest, top, sure, why
        self.start, self.rows = start, rows              # start of the longest stretch; the rows at the level


PILE = 3.0       # [assumed] a clip holds its value this many times longer than any one value just below it


def flat_end(log: Log, vals: Sequence[float], mask: Sequence[bool], other: Optional[Sequence[float]] = None,
             top: bool = True, min_time: float = 0.5, spread: float = 400.0) -> Optional[Flat]:
    """A signal pinned at its own maximum (or minimum).

    A live signal reaches its highest value for a moment and spends more time just below it. A clipped one sits
    exactly on it for a long time, while the engine moves on: `other`, engine speed, changes by `spread`. The engine can
    also run just below the clip for as long, so the top counts too when it stands out from every single value there."""
    sign = 1.0 if top else -1.0
    live = [sign * v for v, m in zip(vals, mask) if m and v == v]
    if len(live) < 20:
        return None
    hi, lo = max(live), min(live)
    if hi - lo <= 0:
        return None
    dt = log.dt()
    tol = max(1e-6, 1e-5 * abs(hi))
    at = [m and v == v and sign * v >= hi - tol for v, m in zip(vals, mask)]
    t_at = sum(d for d, a in zip(dt, at) if a)
    near: Dict[float, float] = {}                        # seconds at each value just below the top
    for d, v, a, m in zip(dt, vals, at, mask):
        if m and v == v and not a and sign * v > hi - 0.03 * (hi - lo):
            near[v] = near.get(v, 0.0) + d
    piled = t_at >= 1.5 * sum(near.values()) or t_at >= PILE * max(near.values())
    longest, start = max(((log.time[b] - log.time[a], -log.time[a]) for a, b in runs(at, log.piece)), default=(0.0, 0.0))
    if t_at < min_time or longest < 0.3 or not piled:
        return None
    if other is not None:
        o = [x for x, a in zip(other, at) if a and x == x]
        if not o or max(o) - min(o) < spread:
            return None
    # a signal that also holds exact values below its top is steady by nature: a flat top proves nothing then
    below, still = 0.0, 0.0
    a = 0
    for i in range(1, log.n + 1):
        if i == log.n or vals[i] != vals[a] or log.piece[i] != log.piece[a] or mask[i] != mask[a]:
            if mask[a] and not at[a]:
                d = log.time[i - 1] - log.time[a]
                below += d
                still += d if d >= 0.4 else 0.0
            a = i
    calm = still > 0.25 * below and still > 1.0
    steps = sorted(set(live))
    coarse = min(b - a for a, b in zip(steps, steps[1:])) > 0.02 * (hi - lo)
    return Flat(sign * hi, t_at, longest, top, not (coarse or calm),
                "coarse resolution: could be a steady signal" if coarse else
                "the signal holds exact values at other levels too: could be steady" if calm else "", -start, at)


def clip_level(log: Log, c: Optional[Channel], run: Sequence[bool], rv: Optional[Sequence[float]],
               min_time: float = 0.5) -> Optional[Flat]:
    """Flat top of a load channel in base units, with the cases that are not a clipped sensor taken out."""
    if c is None:
        return None
    f = flat_end(log, log.in_base(c), run, rv, min_time=min_time)
    if f is None:
        return None
    if c.name in ("TPS (Main)", "APS (Main)", "TPS 2(Main)"):
        if f.level >= 97:
            return None                                  # full throttle is a real end
        f.why = "full throttle should read 100%: redo the calibration"
        return f
    bap = log.find("bap")
    if bap is not None and bap.quantity == c.quantity == "pressure":
        b = sorted(x for x in log.in_base(bap) if x > 0)
        base = 0.0 if c.name == "MGP" else (b[len(b) // 2] if b else 0.0)
        volt = next((x for x in log.channels if x.unit == "V" and x.name.endswith("- MAP")), None)
        at5 = volt is not None and max((x for x in log.held(volt) if x == x), default=0) >= 4.8
        if b and abs(f.level - base) <= 4 and not at5:   # [assumed: 4 kPa]
            f.sure, f.why = False, "close to BAP: normal for a naturally aspirated engine at full throttle"
    return f


LOAD_NAMES = ("MAP", "MGP", "TPS (Main)", "APS (Main)")


def cut_masks(log: Log) -> List[Tuple[str, List[bool]]]:
    """(word, rows in that cut or up to 1 s after it) for the fuel and the ignition cut channel, where logged."""
    found = ((log.find(key), word) for key, word in (("fuelcut", "fuel"), ("igncut", "ignition")))
    return [(word, spread_forward(log, [v > 0 for v in log.held(c)], 1.0)) for c, word in found if c is not None]


def cut_share(log: Log, rows: Sequence[bool], masks: List[Tuple[str, List[bool]]]) -> str:
    """How much of the time in `rows` belongs to a fuel or an ignition cut (now, or up to 1 s before)."""
    dt, out = log.dt(), []
    total = sum(d for d, a in zip(dt, rows) if a)
    for word, cut in masks:
        if total > 0:
            share = sum(d for d, a, b in zip(dt, rows, cut) if a and b) / total
            out.append(f"{fmt(100 * share, 0)}% of it in {word} cuts")
    return f" ({', '.join(out)}, up to 1 s after included)" if out else " in a fuel cut"


def cmd_clipped(args) -> int:
    log = load(args)
    rpm = log.find("rpm")
    rv = log.held(rpm) if rpm else None
    run = [v >= args.min_rpm for v in rv] if rv is not None else [True] * log.n
    masks = cut_masks(log)

    def wanted(c: Channel) -> bool:
        if ld.filler(c) or c.name in LOAD_NAMES + ("TPS (Sub)", "APS (Sub)", "Mass Air Flow"):
            return True
        if c.unit == "V":
            return bool(re.match(r"(An |ADIO).* - ", c.name))
        return c.quantity in ("pressure", "lambda", "afr") and not re.search(r"Target|Limit|Error|Ovrly|Trim", c.name)

    chans = pick(log, args.channels, ()) if args.channels else [c for c in log.channels if wanted(c)]
    data = []
    for c in chans:
        v = log.held(c)
        got: List[Flat] = []
        if ld.filler(c):
            got.append(Flat(v[-1], span(log), span(log), True, True, ld.filler(c), log.time[0]))
        elif c.name in LOAD_NAMES:
            f = clip_level(log, c, run, rv, args.min_time)
            if f is not None:
                k, o = ld.to_base(c)
                f.level = (f.level - o) / k
                got.append(f)
        else:
            for top in (True, False):
                f = flat_end(log, v, run, rv, top, args.min_time)
                if f and not (c.unit == "%" and f.level in (0, 100)) and not (f.level == 0 and not top):
                    got.append(f)
            live = [x for x, m in zip(v, run) if m and x == x]
            if c.unit == "V" and live and not got and (min(live) >= 4.9 or max(live) <= 0.05):
                got.append(Flat(live[0], span(log), span(log), min(live) >= 4.9, True,
                                "at the supply or at ground all the time", log.time[0]))
        for f in got:
            if c.quantity in ("lambda", "afr"):
                f.why = f.why or ("the lean end of the controller, or free air" + cut_share(log, f.rows, masks) if f.top else
                                  "the rich end of the controller: the mixture can be richer")
            data.append({"channel": c.label, "end": "maximum" if f.top else "minimum", "level": f.level, "unit": c.unit,
                         "seconds": f.seconds, "longest": f.longest, "longest_at": f.start, "sure": f.sure,
                         "note": f.why})
    sure = [d for d in data if d["sure"]]
    if args.json:
        ld.print_json({"clipped": data, "checked": [c.label for c in chans]})
        return 1 if sure else 0
    print(f"{len(sure)} channel(s) sit at a constant end of their range, {len(data) - len(sure)} more may"
          if data else f"no sensor sits at a constant end ({len(chans)} checked)")
    if data:
        print(text_table([[f"{d['channel']} [{d['unit']}]", d["end"], fmt(d["level"]), fmt(d["seconds"], 1),
                           fmt(d["longest"], 2), fmt(d["longest_at"], 1), "yes" if d["sure"] else "maybe", d["note"]]
                          for d in data],
                         ["channel", "end", "level", "seconds", "longest [s]", "it starts at [s]", "clipped", "note"]))
        print("the true value is unknown while a sensor is clipped: what the ECU computes from it (fuel, limits, boost "
              "control) used the clipped value")
    print("\n".join(head(log)))
    return 1 if sure else 0


# ============================================================================ ve


class Reject:
    """Rows a check flags on its own, and rows no earlier check had removed."""

    def __init__(self, n: int):
        self.keep = [True] * n
        self.steps = [True] * n      # as keep, but with the transients: the rows that can show the lambda delay
        self.rows: List[Tuple[str, Optional[int], int]] = []     # reason, flagged (None: not checked), removed

    def drop(self, reason: str, mask: Optional[Sequence[bool]], transient: bool = False) -> None:
        if mask is None:
            self.rows.append((reason, None, 0))
            return
        flagged = removed = 0
        for i, bad in enumerate(mask):
            if bad:
                flagged += 1
                self.steps[i] = self.steps[i] and transient
                if self.keep[i]:
                    self.keep[i] = False
                    removed += 1
        self.rows.append((reason, flagged, removed))


def rolling(log: Log, vals: Sequence[float], window: float) -> Tuple[List[float], List[float]]:
    """(range, mean) of a value over the last `window` s; range inf until the piece is that old."""
    t, p = log.time, log.piece
    rng: List[float] = []
    mean: List[float] = []
    hi: deque = deque()
    lo: deque = deque()
    k = start = cnt = 0
    acc = 0.0
    for i in range(log.n):
        if i and p[i] != p[i - 1]:
            hi.clear()
            lo.clear()
            k, start, cnt, acc = i, i, 0, 0.0
        v = vals[i]
        w = math.inf if v != v else v
        while hi and hi[-1][1] <= w:
            hi.pop()
        while lo and lo[-1][1] >= w:
            lo.pop()
        hi.append((i, w))
        lo.append((i, w))
        acc += 0.0 if v != v else v
        cnt += 1
        while t[i] - t[k] > window + 1e-6:
            acc -= 0.0 if vals[k] != vals[k] else vals[k]
            cnt -= 1
            k += 1
        while hi[0][0] < k:
            hi.popleft()
        while lo[0][0] < k:
            lo.popleft()
        old = t[i] - t[start] >= window - 1e-6
        rng.append(hi[0][1] - lo[0][1] if old and hi[0][1] != math.inf else math.inf)
        mean.append(acc / cnt)
    return rng, mean


def spread_forward(log: Log, bad: Sequence[bool], window: float) -> List[bool]:
    """True while a bad row lies within the last `window` s of the same piece."""
    out, last = [], -math.inf
    for i, b in enumerate(bad):
        if i and log.piece[i] != log.piece[i - 1]:
            last = -math.inf
        if b:
            last = log.time[i]
        out.append(log.time[i] - last < window - 1e-6)
    return out


def thinned(log: Log, step: float) -> Tuple[List[int], float]:
    """Rows at least `step` s apart, and their real mean spacing: more than `step` if the log period does not divide it."""
    rows: List[int] = []
    nxt = log.time[0]
    for i, t in enumerate(log.time):
        if t + 1e-9 >= nxt:
            rows.append(i)
            nxt = t + step
    gaps = [log.time[b] - log.time[a] for a, b in zip(rows, rows[1:]) if log.piece[a] == log.piece[b]]
    return rows, sum(gaps) / len(gaps) if gaps else step


def estimate_delay(log: Log, lam: Sequence[float], tgt: Sequence[float], ok: Sequence[bool]) -> Optional[float]:
    """Seconds by which measured lambda follows the logged target best; None if the log does not show it.

    The fuel follows the target (Modelled modes, Traditional with Open Loop Lambda Correction ON) or a trim or a
    tuned table moves with it, so target steps are mixture steps."""
    rows, step = thinned(log, 0.05)
    good = [ok[i] and tgt[i] > 0 and lam[i] > 0 for i in rows]
    xs = [math.log(tgt[i]) if g else NAN for i, g in zip(rows, good)]
    ys = [math.log(lam[i]) if g else NAN for i, g in zip(rows, good)]
    last = round(2 / step)
    best, first = (0, -1.0), -1.0
    for lag in range(last + 1):
        pairs = [(a, b) for a, b in zip(xs, ys[lag:]) if a == a and b == b]
        if len(pairs) < 100:
            return None
        ma, mb = (sum(p[k] for p in pairs) / len(pairs) for k in (0, 1))
        saa = sum((a - ma) ** 2 for a, _ in pairs)
        sbb = sum((b - mb) ** 2 for _, b in pairs)
        if saa / len(pairs) < 0.02 ** 2 or sbb == 0:
            return None
        r = sum((a - ma) * (b - mb) for a, b in pairs) / math.sqrt(saa * sbb)
        first = r if lag == 0 else first
        if r > best[1]:
            best = (lag, r)
    # a peak at the end of the search is no peak
    clear = best[1] >= 0.8 and best[1] - first > 0.002 or best[1] >= 0.5 and best[1] - first > 0.05
    return best[0] * step if clear and best[0] < last else None


def delay_from_cuts(log: Log, lam: Sequence[float], tgt: Sequence[float], cut: Sequence[bool]) -> Optional[float]:
    """Seconds from the end of a full fuel cut until lambda is half way back from air, median of all cuts
    (lambda-2.md section 8 step 3)."""
    found = []
    for a, b in runs(cut, log.piece):
        if log.time[b] - log.time[a] < 0.4 or b + 1 >= log.n or log.piece[b + 1] != log.piece[b]:
            continue
        stop, high = log.row_at(log.time[b + 1] + 2.5), False
        air = max((lam[k] for k in range(a, stop) if lam[k] == lam[k]), default=0.0)
        if not tgt[b + 1] > 0 or air < 1.2 * tgt[b + 1]:
            continue
        half = (air + tgt[b + 1]) / 2
        for k in range(a, stop):
            if cut[k] and k > b or log.piece[k] != log.piece[b]:
                break
            high = high or lam[k] > half
            if k > b and high and lam[k] <= half:
                found.append(log.time[k] - log.time[b + 1])
                break
    return statistics.median(found) if found else None


def delay_from_cells(log: Log, factor: Sequence[float], keys: Sequence[Optional[Tuple[int, int]]]) -> Optional[float]:
    """Seconds by which lambda must be moved so that the table cells explain it best; None if no shift is clearly better.

    Works without target steps, as soon as cells differ in their error."""
    rows, step = thinned(log, 0.1)
    xs = [keys[i] for i in rows]
    ys = [factor[i] if keys[i] is not None else NAN for i in rows]
    last = round(2.5 / step)
    rest = []
    for lag in range(last + 1):
        acc: Dict[Tuple[int, int], List[float]] = {}
        for k, f in zip(xs, ys[lag:]):
            if k is not None and f == f:
                e = acc.setdefault(k, [0.0, 0.0, 0.0])
                e[0] += 1
                e[1] += f
                e[2] += f * f
        n = sum(e[0] for e in acc.values())
        if n < 200:
            return None
        rest.append(sum(e[2] - e[1] * e[1] / e[0] for e in acc.values()) / n)
    k = rest.index(min(rest))
    return k * step if 0 < k < last and rest[k] < 0.7 * rest[0] and rest[k] < 0.8 * rest[-1] else None


def settle_too_short(visits: Sequence[Tuple[float, List[float]]]) -> bool:
    """Does lambda still move, inside the visits, away from what it was before the visit?

    visits: (factor when the operating point arrived, factors of the visit). With enough settle time the first half of
    a visit equals the second; a rest of the old mixture in the first half is proportional to the old difference."""
    pts = []
    for before, fs in visits:
        if len(fs) >= 6 and before == before:
            h = len(fs) // 2
            early, late = sum(fs[:h]) / h, sum(fs[h:]) / (len(fs) - h)
            pts.append((early - late, before - late))
    gg, dd = sum(g * g for _, g in pts), sum(d * d for d, _ in pts)
    dg = sum(d * g for d, g in pts)
    return len(pts) >= 5 and gg > 0 and dd > 0 and dg / gg > 0.2 and dg * dg / (gg * dd) > 0.4


def parse_axis(text: str, what: str) -> List[float]:
    try:
        vals = [float(x) for x in text.split(",")]
    except ValueError:
        die(f"{what}: numbers separated by commas expected")
    if len(vals) < 2 or any(b <= a for a, b in zip(vals, vals[1:])):
        die(f"{what}: at least two rising numbers expected")
    return vals


# Percent trims by what becomes of them. They ADD inside one bracket: fuel.md section 1, fitted on one CSV log for
# Crank Enrich + IAT Fuel Corr., assumed for the others.
STAYING = ("IAT Fuel Corr.", "Fuel 4D Table", "Fuel 5D Table")     # part of S0: active before and after
PASSING = ("Crank Enrich", "Post Start Enrich", "Warm Up Enrichment", "Anti-lag Fuel Trim", "Anti-lag Fuel Correction",
           "Launch Fuel Trim", "Gear Shift Fuel Trim", "Gear Shift Fuel", "Limit Fuel Trim",
           "Nitrous Fuel Trim", "Nitrous Lambda Trim")            # samples left out
MILLISECONDS = ("AC Fuel Trim", "Drive Fuel Trim", "Eng Fan Trim", "Engine Fan Trim", "PS Idle Fuel Trim",
                "GP Idle Fuel Trim")                               # Idle Load Trims, added to the pulse: left out
KNOCK_FUEL = re.compile(r"Knock F-?Trim (Cyl|Inj) \d+$")          # comes and goes with knock: samples left out
CYLINDER_FUEL = re.compile(r"FTrim (Cylinder|Injector) #?\d+$")   # fixed per drive: part of S0, mean of the drives
CLOSED_LOOP = re.compile(r"CL Lambda (Fuel Corr\.|LT corr\.)( \d)?$")
FUEL_TRIM = re.compile(r"(?i)(fuel|f)[ -]?(trim|corr)|fuel \dd table|enrich")


class VeInput:
    """Everything `ve` reads from the log, in base units."""

    def __init__(self, log: Log, args):
        self.log = log
        self.warn: List[str] = []
        self.table = ld.read_lte(args.table) if args.table else None
        t = self.table
        if t is not None:
            if t.axis("x") != "Engine Speed" and not args.x_channel:
                die(f"{t.path}: the X axis is {t.axis('x')}, not Engine Speed: a fuel table? (--x-channel to force)")
            if t.y_id == 0 or len(t.ys) < 2:
                die(f"{t.path}: one row only; the fuel table needs a load axis")
            if t.axis("y").startswith("parameter") and not args.load:
                die(f"{t.path}: Y axis is {t.axis('y')}: name its log channel with --load")
            if args.load and not t.axis("y").startswith("parameter") and (
                    log.must(args.load, "--load") is not log.must(t.axis("y"), "the load axis of the fuel table")):
                die(f"{t.path}: its Y axis is {t.axis('y')}, --load says {args.load}: every value would land in the "
                    f"wrong row")
            self.xs, self.ys, yname = t.xs, t.ys, args.load or t.axis("y")
        else:
            if not (args.rpm_axis and args.load_axis and args.load):
                die("give the exported fuel table with --table FILE.lte, or --rpm-axis, --load-axis and --load "
                    "(MGP, MAP or \"TPS (Main)\") for percent changes only")
            self.xs, self.ys = parse_axis(args.rpm_axis, "--rpm-axis"), parse_axis(args.load_axis, "--load-axis")
            yname = args.load
        self.rpm_c = log.must(args.x_channel or "rpm", "ve")
        self.load_c = log.must(yname, "the load axis of the fuel table")
        if self.load_c.name in ("MAP", "MGP"):
            ld.need(self.load_c, "pressure")
        self.rpm, self.load = log.held(self.rpm_c), log.in_base(self.load_c)
        self.lam_c = log.must(args.lambda_channel or self._sensor(), "ve")
        self.tgt_c = log.must("target", "ve")
        qs = {self.lam_c.quantity, self.tgt_c.quantity}
        if len(qs) != 1 or not qs <= {"lambda", "afr"}:
            die(f"units of {self.lam_c.name} ('{self.lam_c.unit}') and {self.tgt_c.name} ('{self.tgt_c.unit}') must both "
                f"be Lambda or both AFR; not guessed")
        self.afr = qs == {"afr"}       # the ratio needs no stoichiometric value; only the plausibility window does
        k = 1 / ld.STOICH if self.afr else 1.0
        self.lam = array("d", [v * k for v in log.held(self.lam_c)])
        self.tgt = array("d", [v * k for v in log.held(self.tgt_c)])
        self.stay = [0.0] * log.n
        for name in STAYING:
            v = log.in_use(name)
            if v is not None:
                self.stay = [a + (b if b == b else 0.0) for a, b in zip(self.stay, v)]
                self.warn.append(f"{name} is not 0: counted as staying active, an error of its own is put on the fuel table")
        fixed = [log.held(c) for c in log.channels if CYLINDER_FUEL.match(c.name)]
        if any(abs(x) > 0.05 for v in fixed for x in v if x == x):
            self.stay = [a + sum(x for x in xs if x == x) / len(fixed) for a, xs in zip(self.stay, zip(*fixed))]
            self.warn.append("individual fuel trims (FTrim Cylinder or Injector) are not 0: their mean counts as staying "
                             "active; one sensor cannot separate the cylinders")
        for c in log.channels:
            if FUEL_TRIM.search(c.name) and c.unit in ("%", "ms") and log.in_use(c.label) is not None and not (
                    c.name in STAYING + PASSING + MILLISECONDS or KNOCK_FUEL.match(c.name) or CYLINDER_FUEL.match(c.name)
                    or CLOSED_LOOP.match(c.name)):
                self.warn.append(f"{c.label} is not 0 and has no place in this calculation: rule it out by hand")
        self.trim, self.trim_seen = self._closed_loop()

    def _sensor(self) -> str:
        """One live sensor: itself. Several: the average the ECU logs."""
        live = [n for n in range(1, 13) for c in [self.log.find(f"Lambda {n}")]
                if c and c.name == f"Lambda {n}" and any(v > 0.1 for v in self.log.held(c))]
        if len(live) == 1:
            return f"Lambda {live[0]}"
        if self.log.find("Lambda Avg"):
            return "Lambda Avg"
        return f"Lambda {live[0]}" if live else "Lambda 1"

    def _closed_loop(self) -> Tuple[List[float], bool]:
        """Short plus long term trim of the bank the sensor belongs to, and whether the log has it."""
        log, sides, live = self.log, {}, {}
        for bank, cl, lt in ((1, "cl", "lt"), (2, "cl2", "lt2")):
            c, l_ = log.find(cl), log.find(lt)
            if c is not None:
                lv = log.held(l_) if l_ is not None else [0.0] * log.n
                sides[bank] = [(x if x == x else 0.0) + (y if y == y else 0.0) for x, y in zip(log.held(c), lv)]
                live[bank] = any(abs(x) > 0.05 for x in sides[bank])
        if not sides:
            return [0.0] * log.n, False
        if log.find("lt") is None:
            self.warn.append("CL Lambda LT corr. is not logged: if Long Term Trims are on, that part of the error is "
                             "missing here")
        if not (live.get(1) and live.get(2)):                    # one bank in use, or none
            return sides[2 if live.get(2) or 1 not in sides else 1], True
        m = re.match(r"Lambda ([12])$", self.lam_c.name)
        mean = sum(y - x for x, y in zip(sides[1], sides[2])) / log.n
        if m:
            bank = int(m.group(1))
            self.warn.append(f"both banks trim: {self.lam_c.name} is paired with the trim of bank {bank} [assumed: check "
                             f"Bank {bank} Source]; bank 2 differs from bank 1 by {mean:+.1f}% on average, a bank difference "
                             f"belongs in individual cylinder trims")
            return sides[bank], True
        if abs(mean) > 3:
            self.warn.append(f"the closed loop trims of the two banks differ by {mean:+.1f}% on average: that part "
                             f"belongs in individual cylinder trims; the mean is used here, as the sensor is "
                             f"{self.lam_c.name}")
        return [(x + y) / 2 for x, y in zip(sides[1], sides[2])], True


def pressure_drop(log: Log, keep: Sequence[bool], load: Sequence[float], limit: float) -> Optional[
        Tuple[List[bool], float, str]]:
    """Fuel pressure below what the regulator gives at part load: (rows, lowest kPa, regulator type).

    The type is read from the log: pressure that rises with the manifold (MAP referenced) or stays (returnless). Uses
    Fuel Pressure and MGP, because Differential Fuel Pressure is a measurement only in Traditional mode or with
    FP Sensor. None when nothing is low or the log cannot show it."""
    fp, mg = log.find("Fuel Pressure"), log.find("mgp")
    if fp is None or mg is None or fp.quantity != "pressure" or mg.quantity != "pressure":
        return None
    p, m = log.in_base(fp), log.in_base(mg)
    live = [i for i, k in enumerate(keep) if k and p[i] == p[i] and m[i] == m[i]]
    if len(live) < 50 or max(p[i] for i in live) < 100:
        return None
    half = sorted(load[i] for i in live)[len(live) // 2]
    part = [i for i in live if load[i] <= half]
    mx, my = sum(m[i] for i in part) / len(part), sum(p[i] for i in part) / len(part)
    sxx = sum((m[i] - mx) ** 2 for i in part)
    slope = sum((m[i] - mx) * (p[i] - my) for i in part) / sxx if sxx > 0 else 0.0
    ref = slope > 0.5
    d = [y - x if ref else y for x, y in zip(m, p)]
    base = sorted(d[i] for i in part)[len(part) // 2]
    mask = [x == x and x < base * (1 - limit / 100) for x in d]
    low = [p[i] for i in live if mask[i]]
    if len(low) < 10:
        return None
    # a supply that gives up does so gradually: once it is certain, leave out all that is more than 3% low
    return [x == x and x < base * 0.97 for x in d], min(low), "MAP referenced" if ref else "returnless"


def ve_masks(vi: VeInput, args, rej: Reject) -> Tuple[List[bool], Optional[Flat], str]:
    """Fill `rej` with the checks of single samples. Returns the rows that upset the mixture for a while after, and the
    clipped load signal with its name."""
    log, rpm, lam, tgt, n = vi.log, vi.rpm, vi.lam, vi.tgt, vi.log.n
    upset = [False] * n

    def drop(reason: str, mask: Optional[Sequence[bool]], after: bool = True, transient: bool = False) -> None:
        rej.drop(reason, mask, transient)
        if mask is not None and after:
            for i, m in enumerate(mask):
                if m:
                    upset[i] = True

    drop(f"engine not running (below {fmt(args.min_rpm)} RPM)", [not v >= args.min_rpm for v in rpm])
    ect = log.find("ect")
    if ect is None:
        drop("engine not warm", None)
        vi.warn.append("ECT is not logged: a cold engine cannot be recognised")
    else:
        ld.need(ect, "temperature")
        ev = log.in_base(ect)
        top = max((v for v, k in zip(ev, rej.keep) if k and v == v), default=NAN)
        # warm = above --min-ect and within 10 C of the highest value reached  [assumed: rule of thumb]
        lim = max(args.min_ect, min(top, 90.0) - 10) if finite(top) else args.min_ect
        drop(f"engine not warm (ECT below {fmt(lim, 1)} C)", [not v >= lim for v in ev], False)
    for name in PASSING + MILLISECONDS:
        c = log.find(name)
        lim = 0.5 if c is not None and c.unit == "%" else 0.0
        v = log.in_use(name, lim)
        if v is not None:
            drop(f"{name} active", [abs(x) > lim for x in v])
    knock = [log.held(c) for c in log.channels if KNOCK_FUEL.match(c.name) and log.in_use(c.label) is not None]
    if knock:
        drop("knock fuel trim active", [any(abs(x) > 0.05 for x in xs) for xs in zip(*knock)])
        vi.warn.append("knock fuel trims act in this log: those samples are left out. Solve the knock first, the trim makes "
                       "the mixture richer than the table")
    # cuts and limiters
    fc, ic, pw = log.find("fuelcut"), log.find("igncut"), log.find("pw") or log.find("epw")
    tps = log.find("tps")
    if fc is not None:
        drop("fuel cut (overrun or limiter)", [v > 0 for v in log.held(fc)])
    elif pw is not None:
        drop("fuel cut (injection pulse 0; % Fuel Cut is not logged)", [v <= 0 for v in log.held(pw)])
    else:
        drop("possible overrun: throttle closed above 1800 RPM (% Fuel Cut is not logged)",
             [t < args.closed_tps and r > 1800 for t, r in zip(log.held(tps), rpm)] if tps else None)
        vi.warn.append("% Fuel Cut is not logged: a fuel cut of a limiter cannot be recognised")
    drop("ignition cut", [v > 0 for v in log.held(ic)] if ic is not None else None)
    lv = [log.held(c) for c in (state_channel(log, nm) for nm in LIMIT_STATES) if c is not None]
    if lv:
        drop("a limiter is active or decaying", [any(v[i] in ACTING for v in lv) for i in range(n)])
    for name in ("Launch Control Status", "Anti-Lag Status"):
        bad = FUNCTIONS[name]
        c = state_channel(log, name)
        if c is not None and any(v in bad for v in log.held(c)):
            drop(f"{name} active", [v in bad for v in log.held(c)])
    # transients
    ac, td = log.find("accel"), log.find("tpsdelta")
    drop("acceleration enrichment", [v > 0 for v in log.held(ac)] if ac is not None else None, transient=True)
    moving = [abs(v) for v in log.held(td)] if td is not None else (
        [abs(v) / 10 for v in rate(log, log.held(tps))] if tps is not None else None)   # %/100ms
    drop(f"throttle moving (more than {fmt(args.tps_rate)} %/100ms)",
         [v > args.tps_rate for v in moving] if moving is not None else None, transient=True)
    # which table is in use: 1 = Active, 2 = OFF  [assumed: strong, log-channels.md section 3]
    t1, t2 = state_channel(log, "Fuel Table 1"), state_channel(log, "Fuel Table 2")
    if t1 is not None:
        drop("Fuel Table 1 not in use (state 2 OFF?)", [v == 2 for v in log.held(t1)])
    if t2 is not None and any(v == 1 for v in log.held(t2)):
        if args.allow_table2:
            vi.warn.append("Fuel Table 2 is active as well (overlay or blend): the whole error is put on table 1 "
                           "(--allow-table2)")
        else:
            drop("Fuel Table 2 in use too (state 1 Active?): overlay or blend, error not attributable, see "
                 "--allow-table2", [v == 1 for v in log.held(t2)])
    # fuel delivery
    dc, epw = log.find("duty"), log.find("epw")
    if dc is not None:
        drop(f"injector duty at or above {fmt(args.max_duty)}%: injectors at their limit, not a table error",
             [v >= args.max_duty for v in log.held(dc)])
    if epw is not None:
        ev = log.held(epw)
        f = flat_end(log, ev, [k and v > 0 for k, v in zip(rej.keep, ev)], rpm, False)
        if f is not None and f.level < 1.5:          # [assumed: no Min Effective Pulse Width is above 1.5 ms]
            drop(f"pulse held at its minimum of {fmt(f.level)} ms: the table has no effect",
                 [0 < v <= f.level + 1e-6 for v in ev])
    low = pressure_drop(log, rej.keep, vi.load, args.pressure_drop)
    if low is not None:
        drop("fuel pressure more than 3% below its part load value", low[0])
        vi.warn.append(f"FUEL PRESSURE falls to {fmt(low[1], 0)} kPa ({low[2]} regulator by its part load behaviour): find "
                       f"that first, a lean mixture there is a supply problem, not a table error")
    # lambda sensor
    m = re.match(r"Lambda (\d+)$", vi.lam_c.name)
    for k in [int(m.group(1))] if m else [1, 2]:
        s, e = state_channel(log, f"Lambda {k} Status"), state_channel(log, f"Lambda {k} Error")
        if s is not None and any(v > 0 for v in log.held(s)):     # 0 Off: a sensor on an analog input has no status
            drop(f"Lambda {k} Status not 6 Operating", [v != 6 for v in log.held(s)])
        if e is not None and any(v > 1 for v in log.held(e)):
            drop(f"Lambda {k} Error", [v > 1 for v in log.held(e)])
    drop("no lambda reading (0) or no target", [not (v > 0.1 and t > 0.1) for v, t in zip(lam, tgt)])
    ends = []
    for top in (True, False):
        f = flat_end(log, lam, rej.keep, None, top, 0.3)
        if f is not None and abs(f.level - 1) > 0.12:
            ends.append(f.level)
    if ends:
        text = " and ".join(fmt(v) for v in ends) + (" lambda (AFR / 14.7)" if vi.afr else " lambda")
        drop(f"lambda pinned at {text}", [any(abs(v - x) < 1e-6 for x in ends) for v in lam])
        vi.warn.append(f"the lambda signal sits at a constant end, {text}: the true mixture there is unknown")
    # load signal
    run = [v >= args.min_rpm for v in rpm]
    clip, name = clip_level(log, log.find("map"), run, rpm), "MAP"
    if clip is None or not clip.sure:
        own = clip_level(log, vi.load_c, run, rpm)
        if own is not None and (clip is None or own.sure):
            clip, name = own, vi.load_c.name
    if clip is not None and clip.sure:
        src = log.in_base(log.find("map") if name == "MAP" else vi.load_c)
        drop(f"{name} clipped at {fmt(clip.level, 1)}", [v >= clip.level - 1e-3 for v in src])
    elif clip is not None:
        vi.warn.append(f"{name} sits at {fmt(clip.level, 1)} for {fmt(clip.seconds, 1)} s ({clip.why})")
        clip = None
    xs, ys = vi.xs, vi.ys
    # the ends hold their value, so a tenth of a cell beyond them is still the last cell
    (x0, x1), (y0, y1) = ((ax[0] - 0.1 * (ax[1] - ax[0]), ax[-1] + 0.1 * (ax[-1] - ax[-2])) if len(ax) > 1 else
                          (ax[0], ax[0]) for ax in (xs, ys))
    drop("outside the table axes", [not (x0 <= a <= x1 and y0 <= b <= y1) for a, b in zip(rpm, vi.load)], False)
    return upset, clip, name


class Cell:
    __slots__ = ("w", "sum", "near", "visits", "last", "factor", "scatter")

    def __init__(self):
        self.w = self.sum = self.near = 0.0      # near: seconds in which this cell had the largest say
        self.visits, self.last, self.factor, self.scatter = 0, -math.inf, NAN, NAN


def solve(samples: List[tuple], cells: Dict[Tuple[int, int], Cell], rounds: int = 6) -> None:
    """Cell factors whose interpolation gives the measured factors.

    A plain average gives a cell a share of its neighbours' errors, because the ECU interpolates. Each round moves the
    cells by the weighted rest, which takes that share out again; few rounds, so that noise is not amplified."""
    for c in cells.values():
        c.factor = c.sum / c.w
    for _ in range(rounds):
        add: Dict[Tuple[int, int], float] = {}
        for ws, f, dt in samples:
            rest = f - sum(w * cells[k].factor for k, w in ws)
            for k, w in ws:
                add[k] = add.get(k, 0.0) + w * dt * rest
        for k, v in add.items():
            cells[k].factor += v / cells[k].w
    acc: Dict[Tuple[int, int], List[float]] = {}
    for ws, f, dt in samples:
        rest = f - sum(w * cells[k].factor for k, w in ws)
        for k, w in ws:
            e = acc.setdefault(k, [0.0, 0.0])
            e[0] += w * dt * rest * rest
            e[1] += w * dt
    for k, (a, b) in acc.items():
        cells[k].scatter = math.sqrt(a / b)


def table_mismatch(vi: VeInput, keep: Sequence[bool]) -> Optional[Tuple[float, int]]:
    """Share of rows where the logged Fuel Table 1 value is not what the .lte gives."""
    c = next((x for x in vi.log.channels if x.name == "Fuel Table 1" and x.unit), None)
    if c is None or vi.table is None:
        return None
    v = vi.log.held(c)
    rows = [i for i, k in enumerate(keep) if k and v[i] == v[i]]
    if len(rows) < 20:
        return None
    bad = sum(1 for i in rows if abs(vi.table.at(vi.rpm[i], vi.load[i]) - v[i]) > max(0.6, 0.02 * abs(v[i])))
    return bad / len(rows), len(rows)


def trend(points: Sequence[Tuple[float, float, float]]) -> Tuple[float, float]:
    """(slope, r2) of error % over x, weighted; r2 0 when there is no spread to explain."""
    total = sum(w for *_, w in points)
    if len(points) < 6 or total <= 0:
        return 0.0, 0.0
    mx, my = sum(x * w for x, _, w in points) / total, sum(y * w for _, y, w in points) / total
    sxx, syy = sum(w * (x - mx) ** 2 for x, _, w in points), sum(w * (y - my) ** 2 for _, y, w in points)
    sxy = sum(w * (x - mx) * (y - my) for x, y, w in points)
    if sxx <= 0 or syy / total < 1.0:      # errors that spread less than 1 point
        return 0.0, 0.0
    return sxy / sxx, sxy * sxy / (sxx * syy)


def pulse_source(vi: VeInput) -> Optional[Tuple[Sequence[float], str, bool]]:
    """Effective pulse, or the best stand-in the log has: values, name, and whether they are ms."""
    log, rpm = vi.log, vi.rpm
    epw, pw, dead, duty = (log.find(k) for k in ("epw", "pw", "Injection Deadtime", "duty"))
    if epw is not None:
        return log.held(epw), epw.name, True
    if pw is not None and dead is not None:
        return [max(0.0, a - b) for a, b in zip(log.held(pw), log.held(dead))], f"{pw.name} less {dead.name}", True
    if pw is not None:
        return log.held(pw), f"{pw.name} (dead time included)", True
    if duty is not None:
        return ([d * 1200 / r if r > 0 else 0.0 for d, r in zip(log.held(duty), rpm)],
                f"{duty.name} and engine speed, for one injection in two turns", True)
    mp = log.find("map")
    if vi.table is not None and mp is not None and mp.quantity == "pressure":      # fuel.md section 1, Load=MAP
        return [vi.table.at(x, y) * m / 1000 if m > 0 and x == x and y == y else 0.0      # NaN: no place in the table
                for x, y, m in zip(rpm, vi.load, log.in_base(mp))], "table value x MAP", False
    return None


def other_cause(log: Log, good: Dict[Tuple[int, int], Cell], place: Dict[Tuple[int, int], List[float]],
                name: str, in_ms: bool) -> Tuple[str, str]:
    """(a cause outside the table whose pattern the cell errors follow, or ''; the dead time fit as a line).

    Dead time error: the same ms on every pulse, so error = ms x 100 / pulse. Supply: lean, and leaner with fuel flow
    (pulse x speed), while no live Fuel Pressure is in the log to rule it out. One point per cell."""
    pts = [(place[k][1] / place[k][0], place[k][2] / place[k][0], 100 * (c.factor - 1), min(c.w, 5.0))
           for k, c in good.items() if place[k][1] > 0]
    ms, r2 = trend([(100 / pw, e, w) for pw, _, e, w in pts])
    size = f"{ms:+.2f} ms" if in_ms else "of unknown size"
    line = f"dead time considered: {size}, r2 {fmt(r2, 2)} (error over 1 / {name})"
    reach = abs(ms) * (max(100 / p[0] for p in pts) - min(100 / p[0] for p in pts)) if pts else 0.0
    if r2 > 0.5 and (abs(ms) >= 0.04 if in_ms else reach >= 2):
        return (f"the error follows 1 / {name} (r2 {fmt(r2, 2)}): that is the pattern of a dead time or short pulse width "
                f"error {size}, not of a table. Check the injector data and the supply voltage first (fuel-2.md)",
                line)
    fp = log.find("Fuel Pressure")
    if fp is None or not max(log.values(fp), default=0) > 0:
        slope, r2 = trend([(flow, e, w) for _, flow, e, w in pts])
        most = max((flow for _, flow, _, _ in pts), default=0)
        high = [e for _, flow, e, _ in pts if flow > 0.6 * most]
        if slope > 0 and r2 > 0.5 and high and statistics.median_high(high) >= 3:
            return (f"the engine runs leaner the more fuel it takes (r2 {fmt(r2, 2)}) and no live Fuel Pressure is in the "
                    f"log: a supply that runs out looks the same as a table that is short. Log Fuel Pressure and MGP", line)
    return "", line


def fuel_mode(log: Log) -> str:
    c = log.find("Air per Cylinder Estimated")
    if c is None:
        return "not known from this log"
    return ("a Modelled mode (Air per Cylinder Estimated is live)" if any(v > 0 for v in log.held(c)) else
            "Traditional (Air per Cylinder Estimated stays 0) [assumed: one sample log]")


def width(axis: Sequence[float], v: float) -> float:
    ks = [k for k, _ in ld.weights(axis, v)]
    return axis[ks[-1]] - axis[ks[0]] if len(ks) == 2 else math.inf


def find_delay(vi: VeInput, args, rej: Reject) -> Tuple[Optional[float], str]:
    """Lambda delay in s and where it comes from; the longer one of target steps and fuel cuts, else the cell fit."""
    if args.delay is not None:
        return args.delay, "given"
    log = vi.log
    # rej.steps has the throttle moves: they make the target steps, without them noise picks the delay.
    # A closed loop trim makes mixture steps of its own: lambda follows target / trim, the mixture asked for.
    asked = [t / (1 + v / 100) if v > -100 else NAN for t, v in zip(vi.tgt, vi.trim)]
    found = [(estimate_delay(log, vi.lam, asked, rej.steps),
              f"from target {'and trim ' if any(vi.trim) else ''}steps in this log")]
    cut, pw = log.find("fuelcut"), log.find("pw") or log.find("epw")
    if cut is not None or pw is not None:
        mask = [v >= 99.5 for v in log.held(cut)] if cut is not None else [v <= 0 for v in log.held(pw)]
        run = [m and r > 900 for m, r in zip(mask, vi.rpm)]
        found.append((delay_from_cuts(log, vi.lam, vi.tgt, run), "from the ends of fuel cuts in this log"))
    known = [f for f in found if f[0] is not None]
    if known:
        return max(known)
    keys = [(max(ld.weights(vi.ys, y), key=lambda w: w[1])[0], max(ld.weights(vi.xs, x), key=lambda w: w[1])[0]) if k else None
            for k, x, y in zip(rej.keep, vi.rpm, vi.load)]
    factor = [a / b * (1 + t / 100) if b > 0 else NAN for a, b, t in zip(vi.lam, vi.tgt, vi.trim)]
    return delay_from_cells(log, factor, keys), "the shift that fits the cells best"


def run_ve(log: Log, args) -> dict:
    """The analysis behind `ve`, without printing. verdict: a key of VERDICTS."""
    vi, rej = VeInput(log, args), Reject(log.n)
    upset, clip, clip_name = ve_masks(vi, args, rej)
    xs, ys = vi.xs, vi.ys
    delay, source = find_delay(vi, args, rej)
    settle = max(args.settle, 1.2 * delay + 0.3) if delay is not None else args.settle
    if delay is None:
        vi.warn.append(f"the lambda delay cannot be measured in this log: {fmt(settle, 2)} s settle time is assumed. A longer "
                       f"delay puts errors into the wrong cells; give it with --delay if you know it")
    rej.drop(f"settling: less than {fmt(settle, 2)} s after one of the above", spread_forward(log, upset, settle))
    # The operating point must stay within half a cell while the gas travels; its mean over that time is used, which
    # places the sample half a settle time back.  [assumed: covers the delay, lambda-2.md section 8]
    rr, rm = rolling(log, vi.rpm, settle)
    yr, ym = rolling(log, vi.load, settle)
    tr, tm = rolling(log, vi.tgt, settle)
    fm = rolling(log, vi.trim, settle)[1] if any(vi.trim) else vi.trim
    sm = rolling(log, vi.stay, settle)[1] if any(vi.stay) else vi.stay
    rej.drop(f"engine speed or load moved more than {fmt(100 * args.steady, 0)}% of a cell within {fmt(settle, 2)} s",
             [a > max(args.steady * width(xs, b), 60.0) or c > max(args.steady * width(ys, d), 2.0)
              for a, b, c, d in zip(rr, rm, yr, ym)])
    rej.drop("lambda target moved more than 0.02 within that time", [v > 0.02 for v in tr])
    rej.drop(f"lambda beyond {fmt(args.lambda_min)} to {fmt(args.lambda_max)}" + (" (AFR / 14.7)" if vi.afr else ""),
             [not args.lambda_min <= v <= args.lambda_max for v in vi.lam])
    dt = log.dt()
    samples: List[tuple] = []
    src = pulse_source(vi)
    pulse = src[0] if src else [0.0] * log.n
    if src is None or not src[2]:
        vi.warn.append("no injection pulse width and no duty in the log: dead time could not be checked as the cause"
                       + (", only for its pattern over table value x MAP" if src else "") + ". A dead time error looks like a "
                       "table error at small pulses. Log Injection Effective PW")
    place: Dict[Tuple[int, int], List[float]] = {}        # per cell: weight, weight x pulse, weight x fuel flow
    cells: Dict[Tuple[int, int], Cell] = {}
    pins: Dict[Tuple[int, int], List[float]] = {}         # trim at its highest and still lean: weight, weight x lean share
    trims = [v for v in vi.trim if v == v]
    top_trim = max(trims, default=0.0)
    if trims and top_trim - min(trims) < 1:     # a trim that never moved did not run into anything
        top_trim = 0.0
    on_target = [0.0, 0.0]
    visits: List[Tuple[float, List[float]]] = []
    last_row, last_key = -2, None
    for i, k in enumerate(rej.keep):
        if not k or not dt[i]:
            continue
        ratio = vi.lam[i] / tm[i]
        f = ratio * (1 + (sm[i] + fm[i]) / 100) / (1 + sm[i] / 100)      # fuel.md section 1
        on_target[abs(ratio - 1) < 0.015] += dt[i]
        ws = [((r, c), wr * wc) for r, wr in ld.weights(ys, ym[i]) for c, wc in ld.weights(xs, rm[i]) if wr * wc > 0]
        samples.append((ws, f, dt[i]))
        main = max(ws, key=lambda x: x[1])[0]
        if main != last_key or i != last_row + 1:
            j = log.row_at(log.time[i] - settle)
            visits.append((vi.lam[j] / tm[i] * (1 + vi.trim[j] / 100) if vi.lam[j] > 0.1 else NAN, []))
        visits[-1][1].append(f)
        last_row, last_key = i, main
        for key, w in ws:
            c = cells.setdefault(key, Cell())
            c.w += w * dt[i]
            c.sum += w * dt[i] * f
            if top_trim >= 1 and vi.trim[i] >= top_trim - 0.1 and ratio > 1.015:
                q = pins.setdefault(key, [0.0, 0.0])
                q[0] += w * dt[i]
                q[1] += w * dt[i] * (ratio - 1)
            e = place.setdefault(key, [0.0, 0.0, 0.0])
            e[0] += w * dt[i]
            e[1] += w * dt[i] * pulse[i]
            e[2] += w * dt[i] * pulse[i] * rm[i]
            if w >= 0.4:
                c.near += dt[i]
                c.visits += log.time[i] - c.last > 2.0
                c.last = log.time[i]
    if cells:
        solve(samples, cells)
    clip_text = "" if clip is None else (
        f"{clip_name} is CLIPPED at {fmt(clip.level, 1)} for {fmt(clip.seconds, 1)} s: the fuel there is computed from a wrong "
        f"load, those samples are left out")
    top = max((v for v in vi.load if v == v), default=math.inf)      # the clipped level on the load axis
    lost = [r for r in range(len(ys)) if clip is not None and vi.load_c.name in ("MAP", "MGP") and (
        r + 1 == len(ys) or ys[r + 1] > top)]
    if lost:
        clip_text += f", and the {vi.load_c.name} rows {', '.join(fmt(ys[r]) for r in lost)} get no value"
    if clip is not None:
        if vi.load_c.name in ("MAP", "MGP"):
            clip_text += (". Above that level the fuel falls short with MAP as load, and MAP Limit and closed loop boost "
                          "do not see the pressure rise")
        clip_text += ". Fix the sensor or its calibration for that range before the next pull there"
    whole = {k: c for k, c in cells.items() if k[0] not in lost}
    good = {k: c for k, c in whole.items() if c.w >= args.min_time and c.near >= args.min_time / 2}
    res = {"vi": vi, "rej": rej, "used": len(samples), "seconds": sum(d for *_, d in samples), "delay": delay,
           "settle": settle, "clip": clip, "cells": good, "thin": sum(1 for c in whole.values() if c.near > 0) - len(good),
           "source": source, "dead_time": "", "single": 0, "rows": [], "common": NAN,
           "verdict": "UNDECIDED", "mismatch": None}
    why: List[str] = []
    res["why"] = why
    if not good:
        big = max((r for r in rej.rows if r[2]), key=lambda r: r[2], default=None)
        why += [clip_text] if clip else []
        why.append(f"no table cell with {fmt(args.min_time)} s of usable data"
                   + (f"; most samples were lost to: {big[0]} ({big[2]} of {log.n})" if big else ""))
        return res
    pct = {k: 100 * (c.factor - 1) for k, c in good.items()}
    # one vote per cell: a long cruise must not decide what the whole table looks like
    same = max(sum(1 for v in pct.values() if v > 1), sum(1 for v in pct.values() if v < -1)) / len(pct)
    mid = statistics.median_high(pct.values())
    common = same >= 0.85 and abs(mid) >= args.min_change
    res["common"] = mid if common else NAN
    for (r, c), cell in sorted(good.items()):
        p, note, withheld_by = pct[(r, c)], [], None
        change = 0.0 if abs(p) < args.min_change else math.copysign(min(abs(p), args.max_change), p)
        if cell.scatter > args.max_scatter / 100:
            note, change, withheld_by = [f"scatter {fmt(100 * cell.scatter, 1)}%: no value"], 0.0, "scatter"
        elif change and cell.visits < 2:
            note.append("one visit only")
            if abs(p) < args.single:
                note, change, withheld_by = [f"one visit, under {fmt(args.single)}%: no value"], 0.0, "one_visit"
            elif delay is not None and delay >= 0.5:      # the tail of the last transition reaches into the visit
                note, change, withheld_by = [f"one visit with a lambda delay of {fmt(delay, 2)} s: no value"], 0.0, "one_visit"
        elif change and abs(p) < 200 * cell.scatter / math.sqrt(cell.visits):
            note, change, withheld_by = ([f"scatter {fmt(100 * cell.scatter, 1)}% on {cell.visits} visits: no value"], 0.0,
                                         "scatter")   # samples of one visit are not independent
        if abs(p) > args.max_change and change:
            note.append("CAPPED: find the cause first")
        res["rows"].append({"r": r, "c": c, "x": xs[c], "y": ys[r], "seconds": cell.w, "visits": cell.visits,
                            "error": p, "change": change, "note": note, "withheld_by": withheld_by,
                            "old": vi.table.cells[r][c] if vi.table else None})
    changing = [x for x in res["rows"] if x["change"]]
    pinned = [(x, pins[(x["r"], x["c"])]) for x in res["rows"] if x["error"] >= args.min_change and (x["r"], x["c"]) in pins]
    pinned = [(x, 100 * p[1] / p[0]) for x, p in pinned if p[0] >= 0.5 * x["seconds"]]
    if pinned:
        lean = [v for _, v in pinned]
        vi.warn.append(f"closed loop trim sits at its highest value in this log ({top_trim:+.1f}%) in {len(pinned)} of the "
                       f"cells that are short of fuel, and lambda still read {fmt(min(lean), 1)} to {fmt(max(lean), 1)}% leaner "
                       f"than target there. If that value is the closed loop clamp, the trim cannot cover more and the "
                       f"shortage is larger than it shows; if the sensor reads right, the engine is lean there")
    other, res["dead_time"] = other_cause(log, good, place, src[1], src[2]) if src else ("", "")
    single = [x for x in res["rows"] if x["withheld_by"] == "one_visit"]
    res["single"] = len(single)
    withheld = [x for x in res["rows"] if x["withheld_by"] == "scatter"]
    mism = res["mismatch"] = table_mismatch(vi, rej.keep)
    if mism and mism[0] > 0.2:
        why.append(f"the logged Fuel Table 1 value differs from this .lte in {fmt(100 * mism[0], 0)}% of {mism[1]} rows: "
                   f"another tune, another table, or another unit of the load axis")
    elif (changing or single) and settle_too_short(visits):
        why.append(f"lambda still moves within the visits, away from the mixture before them: {fmt(settle, 2)} s settle time is "
                   f"shorter than the lambda delay here. Measure the delay (end of an overrun cut) and give it with --delay, or "
                   f"hold the points longer")
    elif other and changing and not args.causes_checked:
        why.append(other)
    elif common and len(pct) < 5 and not args.causes_checked:
        why.append(f"all {len(pct)} cell(s) with data are off by about {mid:+.1f}%: too few to tell a table error from an error "
                   f"that is the same everywhere (sensor, fuel data). Log more of the table")
    elif common and not args.causes_checked:
        res["verdict"] = "COMMON ERROR"
        why.append(f"the fuel is {'short' if mid > 0 else 'too much'} by about {fmt(abs(mid), 1)}%, in the same direction "
                   f"in {fmt(100 * same, 0)}% of the {len(pct)} cells with data: one common error, not a table shape. Check "
                   f"first: lambda sensor calibration and ground offset, exhaust leak, Master Fuel (Traditional), or "
                   f"injector flow, fuel pressure, density, stoichiometric ratio and engine capacity (Modelled). Ask for the "
                   f"results; --causes-checked is for after they were reported. If the sensor is right, correct the data, not "
                   f"the table: Master Fuel x {1 + mid / 100:.3f} (Traditional), or the entered flow x "
                   f"{1 / (1 + mid / 100):.3f} if the flow is what is wrong (Modelled). lambda-2.md section 8")
    elif changing and not vi.trim_seen and on_target[1] > on_target[0]:
        why.append("CL Lambda Fuel Corr. is not logged and most samples sit on target: a closed loop trim may hide the "
                   "size of the error. Log it with CL Lambda LT corr., or switch closed loop off")
    elif changing:
        res["verdict"] = "CHANGE"
        lo, hi = min(x["change"] for x in changing), max(x["change"] for x in changing)
        why.append(f"{len(changing)} of {len(pct)} cells with data need " + (f"{lo:+.1f}%" if lo == hi else
                                                                            f"{lo:+.1f} to {hi:+.1f}%")
                   + (f"; {len(single)} more, off by less than {fmt(args.single)}% or with a long lambda delay, need a second "
                      f"visit" if single else ""))
    elif not vi.trim_seen:
        why.append("lambda is on target, but CL Lambda Fuel Corr. is not logged: a closed loop trim may hide a table "
                   "error. Log it with CL Lambda LT corr.")
    elif single:
        off = [x["error"] for x in single]
        why.append(f"{len(single)} cell(s) are off by {min(off):+.1f} to {max(off):+.1f}% but were seen on one visit only: each "
                   f"needs a second visit" + (f"; {len(withheld)} more are too scattered" if withheld else ""))
    elif withheld:
        why.append(f"{len(withheld)} of {len(pct)} cells with data are too scattered; the "
                   f"others are within {fmt(args.min_change)}%")
    elif len(pct) < max(5, res["thin"]):
        why.append(f"only {len(pct)} cell(s) could be judged, these are within {fmt(args.min_change)}%")
    else:
        res["verdict"] = "NO CHANGE"
        why.append(f"no correction needed: all {len(pct)} cells with data are within {fmt(args.min_change)}%")
    if res["thin"] and res["verdict"] != "COMMON ERROR":
        why[-1] += f"; {res['thin']} more cell(s) were touched for less than {fmt(args.min_time)} s and are not judged"
    if clip is not None:
        why.append(clip_text)
    return res


def ve_json(res: dict, args) -> dict:
    vi = res["vi"]
    cells = []
    for x in res["rows"]:
        if x["change"]:
            cell = {"x": x["x"], "y": x["y"], "scale_percent": round(x["change"], 2)}
            if x["old"] is not None:
                cell["old"] = x["old"]
            cells.append(cell)
    return {"format": "link_table changes 1", "title": f"Fuel table from {Path(vi.log.path).name}",
            "x_axis": vi.table.axis("x") if vi.table else vi.rpm_c.name,      # the names link_table.py compares
            "y_axis": vi.table.axis("y") if vi.table else vi.load_c.name,
            "verdict": res["verdict"], "why": res["why"], "need_second_visit": res["single"],
            "one_visit": sum(1 for x in res["rows"] if x["change"] and x["visits"] < 2),
            "changes": [{"cells": cells, "reason": f"measured / target lambda x percent trims, {res['used']} samples, "
                                                   f"{fmt(res['seconds'], 1)} s; capped at {fmt(args.max_change)}%"}]}


VERDICTS = {"NO CHANGE": "", "CHANGE": "", "COMMON ERROR": ", no table values", "UNDECIDED": ", no table values"}


def cmd_ve(args) -> int:
    log = load(args)
    if args.out:
        ld.new_file(args.out, [args.log] + ([args.table] if args.table else []))
    res = run_ve(log, args)
    vi, rej = res["vi"], res["rej"]
    give = res["verdict"] == "CHANGE"
    changes = ve_json(res, args) if give else None
    if args.out and changes:
        ld.write_new(args.out, (json.dumps(changes, indent=1) + "\n").encode("utf-8"), [args.log])
    if args.json:
        ld.print_json({"verdict": res["verdict"], "why": res["why"], "used": res["used"], "seconds": res["seconds"],
                       "rejected": [{"reason": a, "flagged": b, "removed": c} for a, b, c in rej.rows],
                       "delay": res["delay"], "delay_source": res["source"] if res["delay"] is not None else None,
                       "dead_time": res["dead_time"], "not_judged": res["thin"], "need_second_visit": res["single"],
                       "warnings": vi.warn, "cells": res["rows"], "changes": changes,
                       "notes": log.notes})
        return 0
    print(f"{res['verdict']}{VERDICTS[res['verdict']]}: " + ". ".join(res["why"]))
    if vi.warn:
        print("\n".join(f"warning: {w}" for w in vi.warn))
    print(f"used {res['used']} of {log.n} samples ({fmt(res['seconds'], 1)} s); sensor {title(vi.lam_c)}, target "
          f"{title(vi.tgt_c)}, closed loop trims {'included' if vi.trim_seen else 'NOT LOGGED'}; lambda delay "
          + (f"{fmt(res['delay'], 2)} s ({res['source']})" if res["delay"] is not None else "not measurable in this log")
          + f", settle time {fmt(res['settle'], 2)} s")
    print("samples left out ('alone' = rows the check flags by itself, 'more' = rows no check above it had):")
    print(text_table([["-" if b is None else str(b), "-" if b is None else str(c),
                       a + (": NOT CHECKED, not logged" if b is None else "")] for a, b, c in rej.rows
                      if b is None or b], ["alone", "more", "check"]))
    old = vi.table is not None and give
    rows = []
    for x in res["rows"]:
        if x["change"] or x["note"] or args.all_cells:
            rows.append([fmt(x["y"]), fmt(x["x"]), fmt(x["seconds"], 1), str(x["visits"]), f"{x['error']:+.1f}"]
                        + ([f"{x['change']:+.1f}"] if give else [])
                        + ([fmt(x["old"], 1), fmt(x["old"] * (1 + x["change"] / 100), 1)] if old else [])
                        + ["; ".join(x["note"])])
    if rows:
        unit = ld.AXIS_UNITS.get(vi.load_c.name, vi.load_c.unit)
        print(text_table(rows, [f"{vi.load_c.name} [{unit}]", "RPM", "seconds", "visits", "error %"]
                         + (["change %"] if give else []) + (["old", "new"] if old else []) + ["note"]))
        print("error % = fuel missing (+) or too much (-) with the closed loop trim counted in"
              + ("" if give else "; evidence, not a proposal"))
        if give and any(x["change"] and x["visits"] < 2 for x in res["rows"]):
            print("one visit only: normal in a steady sweep with one hold per cell. The value stands; the next log confirms it")
    rest = [x["y"] for x in res["rows"] if not (x["change"] or x["note"] or args.all_cells)]
    if rest:
        at = f" in the {vi.load_c.name} rows {', '.join(fmt(y) for y in sorted(set(rest)))}" if len(vi.ys) > 1 else ""
        right = "right, " if res["verdict"] in ("CHANGE", "NO CHANGE") else ""
        print(f"{len(rest)} more cells with data are {right}within {fmt(args.min_change)}%{at} (--all-cells lists them)")
    if give and res["dead_time"]:
        print(res["dead_time"])
    fp = log.find("Fuel Pressure")
    if give and (fp is None or not max(log.values(fp), default=0) > 0):
        print("note: no live Fuel Pressure in the log: a lean area at high load can also be the supply")
    if vi.table is not None and res["mismatch"] is None and res["used"]:
        print("note: Fuel Table 1 (value) is not in the log: not verified that this .lte is the table that ran")
    print(f"fuel equation mode: {fuel_mode(log)}")
    if give:
        print("next: " + (f"link_table.py apply {args.table or 'TABLE.lte'} {args.out} -o NEW.lte" if args.out else
                          "--out FILE.json writes the changes for link_table.py apply")
              + "; smooth into the cells without data; set the long term trim table to 0 if it is in use; log again")
    elif args.out:
        print(f"{args.out} not written: there is no proposal")
    print("\n".join(head(log)))
    return 0


# ============================================================================ decode


def cmd_decode(args) -> int:
    key, out = args.name.lower().strip(), []
    for text in args.number:
        try:
            v = int(text, 0)
        except ValueError:
            die(f"'{text}' is not a whole number")
        if key in ("fault", "faults", "fault code", "fault codes"):
            out.append(f"fault code {v}: {ld.fault_text(v)} [help: ecu_fault_codes]")
        elif key in ("flags", "limits flags word"):
            out.append(f"Limits Flags Word {v} (0x{v:04X}): {', '.join(ld.flag_names(v)) or 'no limit'} "
                       f"[help: limit_runtimes]. No bit exists for gear shift, torque management, power management, "
                       f"engine kill")
        elif key in ("lambda error", "lambda-error"):
            out.append(f"lambda error {v}: {ld.LAMBDA_ERRORS.get(v, 'not in the help')} [help: lambda_errors]")
        else:
            s = ld.states_of(args.name)
            if s is None:
                die(f"no state list for '{args.name}'. Known: fault, flags, lambda-error, pins (Aux 1, DI 1, An Volt 1), "
                    f"Trigger 1 State, {', '.join(sorted({n for n in WATCHED if ld.states_of(n)}))}")
            sure = s.certain(v)
            basis = ld.BASIS["doc" if sure else "order" if s.basis == "doc" else s.basis]
            out.append(f"{args.name} {v}: {s.texts.get(v) or 'no text known for this number'} {s.source}, number "
                       f"{basis}" + ("" if sure else ". Confirm: read the text in PCLink at the same cursor time"))
    print("\n".join(out))
    return 0


# ============================================================================ command line


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="link_log.py", description=__doc__, formatter_class=raw)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("log", metavar="LOG", help="CSV export, .llg5 or .llgx")
    common.add_argument("--metric", action="store_true", help="convert psi, bar, F and mph to kPa, C and km/h first; "
                        "AFR is left (the log does not hold the stoichiometric ratio)")
    common.add_argument("--rate", type=float, metavar="HZ", help="read on a fixed grid (for very large native logs); "
                        "short events between two grid points are lost")
    common.add_argument("--min-rpm", type=float, default=400, help="engine counts as running from here (default 400, "
                        "the crank to run threshold of the help)")
    common.add_argument("--keep-damaged", action="store_true", help="do not leave out data after a damaged point")
    common.add_argument("--json", action="store_true", help="machine-readable output")
    when = argparse.ArgumentParser(add_help=False)
    when.add_argument("--from", dest="t_from", type=float, metavar="S", help="start time, s")
    when.add_argument("--to", dest="t_to", type=float, metavar="S", help="end time, s")
    sel = argparse.ArgumentParser(add_help=False)
    sel.add_argument("--channels", "-c", metavar="A,B", help="channels by alias or name (default: a core set). Aliases: "
                     "rpm map mgp tps aps ect iat vbat lambda target cl duty gear ...; full list in link_log.py --help")
    sel.add_argument("--where", metavar="EXPR", help="filter, for example 'vbat < 9' or '\"Engine Speed\" > 4000 and tps > "
                     "90': a name with spaces needs its own quotes. Syntax in link_log.py --help")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, text, example, func, parents=(), more=""):
        return ld.add_command(sub, name, text, "link_log.py " + example, func, [common, *parents], more, as_json=False)

    add("info", "source, versions, duration, rates, missing channels, damaged data", "info run.llg5", cmd_info)
    p = add("channels", "search channels", "channels run.csv 'knock level'", cmd_channels)
    p.add_argument("text", nargs="?", help="words that must be in the name")
    p.add_argument("--live", action="store_true", help="only channels that change")
    p.add_argument("--limit", type=int, default=60, help="channels shown (default 60)")
    p.add_argument("--pclink", metavar="DIR", help="PCLink program folder: adds the name in "
                   "DefaultParameterConfig.rtcr by parameter id (native logs)")
    add("pins", "pin functions from the channel headings", "pins run.csv", cmd_pins)
    add("stats", "time-weighted statistics", "stats run.csv -c rpm,map,lambda --where 'tps > 90'", cmd_stats, [sel, when])
    p = add("show", "rows around a time or a condition", "show run.csv --at 12.4 -c rpm,map,lambda,target", cmd_show,
            [sel, when])
    p.add_argument("--at", type=float, metavar="S", help="show rows around this time")
    p.add_argument("--window", type=float, default=1.0, metavar="S", help="s on either side of --at (default 1)")
    p.add_argument("--every", type=float, metavar="S", help="one row per S seconds")
    p.add_argument("--max-rows", type=int, default=40, help="rows shown (default 40)")
    p = add("events", "timeline of cuts, limits, faults, trigger errors and states", "events run.llg5 --problems",
            cmd_events, [when], more="A cut is matched with the limiter states and the Limits Flags Word of the same moment. "
            "Gear shift has no cut\nchannel of its own. Fault codes: the channel steps through the stored codes, so "
            "each code is listed once\nwith its first and last time. By design: rev, speed, launch, anti-lag, "
            "traction, cyclic idle, overrun, gear\nshift and torque or power management cuts. The GP RPM limits count as "
            "problems, as protections are built with\nthem. Exit code 1 only when a problem was found.")
    p.add_argument("--kind", help=f"comma list: {', '.join(EVENT_KINDS)}")
    p.add_argument("--problems", action="store_true", help="only events marked as a problem")
    p.add_argument("--channels", "-c", metavar="A,B", help="engine state shown with each event")
    p.add_argument("--limit", type=int, default=80, help="events shown (default 80)")
    p.add_argument("--per-channel", type=int, default=12, help="a state that changes more often gets one line "
                   "(default 12)")
    p.add_argument("--gap", type=float, default=0.3, help="join cuts and counts closer than this, s (default 0.3)")
    p.add_argument("--duty", type=float, default=95, help="injector duty that is reported, %% (default 95, the hard "
                   "warning of PCLink)")
    p.add_argument("--volts", type=float, default=11, help="battery voltage reported when running (default 11) "
                   "[assumed]")
    p = add("trims", "closed loop lambda trims by rpm and load", "trims run.csv", cmd_trims)
    p.add_argument("--rpm-step", type=float, default=1000, help="RPM per column (default 1000)")
    p.add_argument("--load-step", type=float, help="in the unit of the file (default 20 kPa, 3 psi or 10 %%)")
    p.add_argument("--min-time", type=float, default=0.5, help="s per cell (default 0.5)")
    add("knock", "knock counts, levels and trims per allocation", "knock run.csv", cmd_knock)
    p = add("clipped", "sensors at a constant end of their range", "clipped run.csv", cmd_clipped,
            more="A live signal touches its highest value for a moment; a clipped one sits exactly on it for a long "
            "time while\nengine speed changes. MAP within 4 kPa of BAP is reported as 'maybe' (full throttle of a "
            "naturally aspirated\nengine). Constant values no sensor can give (2559.4 kph) are fillers. Exit code 1 "
            "when something was found.")
    p.add_argument("--channels", "-c", metavar="A,B", help="check these instead of all pressures, "
                   "lambdas, throttles and pins")
    p.add_argument("--min-time", type=float, default=0.5, help="s at the end value (default 0.5) [assumed]")
    p = add("ve", "fuel table correction from measured lambda", "ve run.csv --table fuel.lte --out fuel.json", cmd_ve,
            more="""factor = measured / target x (1 + S/100) / (1 + S0/100)   (fuel.md section 1)
S = all percent trims in the sample, S0 = IAT, 4D and 5D trims, which stay active; the difference is the short
plus long term closed loop trim. Percent trims add, they do not multiply. The rule is the same in all fuel
equation modes, and in AFR the ratio is the same as in lambda.

The four verdicts
  CHANGE        cells that differ, with a value each. More than --max-change is capped and marked: find the
                cause first.
  NO CHANGE     the cells with data are right.
  COMMON ERROR  85% of the cells are off in the same direction. A sensor that reads wrong looks exactly like
                a table that is wrong everywhere; the log cannot tell them apart. No values: have the
                sensor and the fuel data checked, then correct the data (lambda-2.md section 8). --causes-checked
                gives values, only after the tuner has reported those checks. A log that only visits a wrong
                area gives this verdict too: log more of the table.
  UNDECIDED     one of these: fewer than 5 cells could be judged, or fewer than were touched too briefly to
                judge; every cell that is off falls under the one visit rule below; the .lte is not the table
                that ran; the closed loop trim is not logged; the lambda delay is longer than the settle time;
                the error follows the pulse width (dead time); or it follows the fuel flow and no fuel pressure
                is logged (supply). --causes-checked gives values for the last two.

One visit: a cell seen once gets its value, marked 'one visit only', when the error is at least --single (5%) and
the lambda delay is not known to be 0.5 s or more. A steady sweep holds each cell once, so this is normal there. A
smaller error, or a longer delay, gives no value until a second visit; those cells are counted.

--out holds the changes with verdict, why, need_second_visit (cells left without a value by that rule) and
one_visit (values that rest on one visit). --json has the same words in "verdict". --out is written for CHANGE only.

A clipped MAP or load channel does not stop the rest: the samples at the clip and the rows from there up are
left out and named on the first line.

What it cannot see: a sensor error that differs by load (exhaust pressure at a sensor before the turbine), an
exhaust leak, a misfire without a cut, and an error of an IAT, 4D or 5D trim.
Transport delay: it is measured from target steps, from the ends of fuel cuts, or as the shift that fits the
cells best; a warning says when none works. A sample is used only if engine speed, load and target stayed
within half a cell for the settle time (--settle, or 1.2 x delay + 0.3 s if longer), and is placed at the mean
point of that time.
Banks: with Lambda 1 or 2 and both bank trims in use, the trim of the bank with that number counts [assumed:
Bank n Source is a setting]. The axes of an .lte are taken as kPa and % [assumed].
Without --table: percent changes on --rpm-axis and --load-axis (kPa, or % for TPS).""")
    p.add_argument("--table", metavar="LTE", help="exported fuel table (right click > Import/Export > Export to File)")
    p.add_argument("--rpm-axis", metavar="N,N,..", help="without --table: RPM breakpoints")
    p.add_argument("--load-axis", metavar="N,N,..", help="without --table: load breakpoints, kPa or %%; write "
                   "--load-axis=-80,.. when the first is negative")
    p.add_argument("--load", metavar="CHANNEL", help="channel of the table's Y axis: MGP, "
                   "MAP or TPS (Main) (default: from the table). Not the load source of the fuel equation")
    p.add_argument("--x-channel", metavar="CHANNEL", help="channel of the X axis if it is not Engine Speed")
    p.add_argument("--lambda", dest="lambda_channel", metavar="CHANNEL", help="sensor (default: the only live one, "
                   "else Lambda Avg)")
    p.add_argument("--out", metavar="JSON", help="write the changes for link_table.py apply; never overwrites")
    p.add_argument("--max-change", type=float, default=15, help="cap per cell and step, %% (default 15)")
    p.add_argument("--min-change", type=float, default=3, help="smaller errors are left, %% (default 3) [assumed: "
                   "sensor and engine scatter]")
    p.add_argument("--single", type=float, default=5, help="smallest error that gives a value after one visit, %% "
                   "(default 5) [assumed]")
    p.add_argument("--min-time", type=float, default=0.5, help="weighted s of data per cell (default 0.5) [assumed]")
    p.add_argument("--max-scatter", type=float, default=6, help="no value for a cell whose samples scatter more, %% "
                   "(default 6) [assumed]")
    p.add_argument("--min-ect", type=float, default=70, help="C (default 70, the ECT Lockout in the Quick Tune picture "
                   "of the help); samples must also be within 10 C of the highest ECT")
    p.add_argument("--settle", type=float, default=0.6, help="s (default 0.6) [assumed]")
    p.add_argument("--delay", type=float, help="exhaust delay in s if you know it (default: estimated)")
    p.add_argument("--steady", type=float, default=0.5, help="allowed movement in the settle time, share of a cell "
                   "(default 0.5) [assumed]")
    p.add_argument("--tps-rate", type=float, default=2.0, help="%%/100ms (default 2) [assumed]")
    p.add_argument("--closed-tps", type=float, default=3.0, help="%%, closed throttle, only used without %% Fuel Cut")
    p.add_argument("--max-duty", type=float, default=95, help="injector duty from which a lean mixture is not the "
                   "table's fault (default 95)")
    p.add_argument("--pressure-drop", type=float, default=8, help="%% below the part load fuel pressure that counts "
                   "as a supply problem (default 8) [assumed]")
    p.add_argument("--lambda-min", type=float, default=0.6, help="(default 0.6) [assumed]")
    p.add_argument("--lambda-max", type=float, default=1.4, help="(default 1.4) [assumed]")
    p.add_argument("--allow-table2", action="store_true", help="keep samples with Fuel Table 2 active too")
    p.add_argument("--causes-checked", action="store_true", help="give values although the pattern fits a cause "
                   "outside the table (sensor, fuel data, dead time, supply); only after the tuner has checked it and "
                   "reported the result")
    p.add_argument("--all-cells", action="store_true", help="also list cells without a change")
    p = sub.add_parser("decode", help="text of a state number, fault code, lambda error or flags word",
                       description="Text of a number, with its basis. No log needed.", formatter_class=raw,
                       epilog="examples: link_log.py decode fault 59\n          link_log.py decode flags 2050\n"
                              "          link_log.py decode 'CL Lambda Status 1' 3\n"
                              "          link_log.py decode lambda-error 35")
    p.add_argument("name", help="fault, flags, lambda-error or a state channel")
    p.add_argument("number", nargs="+")
    p.set_defaults(func=cmd_decode)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    return ld.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
