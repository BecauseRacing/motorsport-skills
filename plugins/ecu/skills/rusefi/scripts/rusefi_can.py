#!/usr/bin/env python3
"""rusefi_can - offline CAN capture analysis for rusEFI tuning sessions.

Reads capture files only (never talks to hardware, never writes input files).
Python 3.9+ standard library only. See `rusefi_can.py --help` and
`rusefi_can.py <subcommand> --help`.
"""
import argparse
import bisect
import collections
import csv
import io
import json
import math
import os
import re
import struct
import sys
from typing import Dict, List, NamedTuple, Optional, Tuple

DESCRIPTION = """\
Offline CAN capture analysis for rusEFI work. Reads files only.

INPUT FORMATS (auto-detected from content; force with --format NAME):
  pcan      PCAN-View .trc v1.1 / v2.0 / v2.1 (time in ms; header bit rate is read)
  canhacker CANHacker-style .trc starting "@ TEXT @" (tab fields, CR separated,
            seconds-in-minute with comma decimal, wrap-around is unwrapped)
  candump   Linux can-utils: -L log "(1721070301.92) can0 329#0026..." and the
            default screen form "can0  329   [8]  00 26 ..." (optional -t a time)
  savvycan  SavvyCAN/GVRET CSV "Time Stamp,ID,Extended,Dir,Bus,LEN,D1..D8" (us)
  snapshot  Per-ID tables without a frame stream: CSV with ID+Count columns
            (e.g. Bus;Dir;ID;Count;Time;Len;D0..D7;Period) and the tab table
            "CH Flags ID DLC Data Period Count". Rates come from the file.
  busmaster BUSMASTER .log ("***DEC***" / "***HEX***" sets the number base of the ID and data)
  vector    Vector ASCII .asc ("base hex timestamps absolute"; ID with trailing x = ext)
  slcan     Raw Lawicel ASCII from the rusEFI SLCAN sniffer: t/T/r/R lines,
            optional bus prefix (& = can1, $ = can2), optional 4-hex-digit
            timestamp in microseconds mod 65536 (the firmware's format; it wraps
            every 65.536 ms, so a silent gap longer than that is undercounted)
  slcan-ms  The same lines from a generic Lawicel adapter, whose timestamp is
            milliseconds mod 60000. Never auto-detected: pass --format slcan-ms
  rusefi    rusEFI console text from verboseCan/verboseCan2: "CAN1 RX: ID 1f9(505)
            DLC 8: ..." and "Sending CAN1 message: ID=1f9/l=8 0 26 ..." (no timing)
  kvaser    Kvaser CanKing text dump (decimal IDs and bytes)
  idlist    "ID=640,Type=D,Length=8,Data=0117..." lines (decimal ID, no timing)

Each frame is (time_s, bus, id, extended, dlc, data, direction rx/tx, rtr).
Lines that do not parse are counted ("N unparsed lines"; --verbose shows 3).

Output is plain aligned text for reading by an AI or human; add --json to any
subcommand for machine-readable output. Heuristics (counter/checksum guess, bitrate
lower bound, correlation) are labelled [assumed]: verify them against the vehicle.
IDs are hex everywhere on the command line (0x prefix optional).
Exit code 2 and one line on stderr for any bad input.
"""

COMMON_BITRATES = (125000, 250000, 500000, 1000000)
BUS_LOAD_FORMULA = ("bits/frame: std = 47 + 8*dlc + (34+8*dlc-1)//4 ; "
                    "ext = 67 + 8*dlc + (54+8*dlc-1)//4 (worst-case bit stuffing incl. IFS)")
ASSUMED = "[assumed]"
SAMPLE_CAP = 2000   # frames per ID used for counter/checksum guessing


class ToolError(Exception):
    """Bad input; message is printed as one line, exit code 2."""


class Frame(NamedTuple):
    t: Optional[float]
    bus: Optional[str]
    id: int
    ext: bool
    dlc: int
    data: bytes
    dir: Optional[str]
    rtr: bool


class Capture:
    def __init__(self, path: str):
        self.path = path
        self.name = os.path.basename(path)
        self.frames: List[Frame] = []
        self.fmt = "?"
        self.bitrate: Optional[int] = None
        self.unparsed = 0
        self.unparsed_samples: List[str] = []
        self.error_frames = 0
        self.skipped: Dict[str, int] = collections.Counter()
        self.warnings: List[str] = []
        self.has_time = True
        self.inventory: Optional[Dict[tuple, dict]] = None  # snapshot formats
        self.backsteps = 0                       # time steps backwards seen in file order
        self.declared_duration: Optional[float] = None   # seconds, from a file header

    def add(self, t, bus, cid, ext, data, dlc=None, direction=None, rtr=False):
        data = bytes(data)
        if dlc is None:
            dlc = len(data)
        if not rtr:
            data = data[:dlc]
        self.frames.append(Frame(t, bus, cid, bool(ext), dlc, data, direction, rtr))

    def bad(self, line: str):
        self.unparsed += 1
        if len(self.unparsed_samples) < 3:
            self.unparsed_samples.append(line.strip()[:100])

    def finish(self):
        self.has_time = bool(self.frames) and all(f.t is not None for f in self.frames)
        if self.has_time:
            late = sum(b.t < a.t for a, b in zip(self.frames, self.frames[1:]))
            self.backsteps += late
            if late:
                self.warnings.append("time runs backwards %d time(s): clock reset, merged files or unordered "
                                     "recorder; periods and jitter are unreliable" % late)
            t0 = self.frames[0].t
            self.frames = [f._replace(t=f.t - t0) for f in self.frames]

    def buses(self) -> List[Optional[str]]:
        return sorted({f.bus for f in self.frames}, key=lambda b: (b is None, str(b)))

    def duration(self) -> Optional[float]:
        if not self.has_time or len(self.frames) < 2:
            return None
        ts = [f.t for f in self.frames]
        return max(ts) - min(ts)


def split_lines(text: str) -> List[str]:
    return re.split(r"\r\n|\r|\n", text)


def hexbytes(s: str, n: Optional[int] = None, base: int = 16) -> bytes:
    out = []
    for tok in s.split():
        try:
            out.append(int(tok, base) & 0xFF)
        except ValueError:
            break
    return bytes(out if n is None else out[:n])


# ------------------------------------------------------------------ parsers

def parse_pcan(text, cap):
    m = re.search(r";\s*\$FILEVERSION\s*=\s*(\d+)\.(\d+)", text[:2000])
    ver = (int(m.group(1)), int(m.group(2))) if m else (1, 1)
    cap.fmt = "pcan trc v%d.%d" % ver
    cols = None
    rate = re.compile(r"(\d+(?:\.\d+)?)\s*kBit/s", re.I)
    v1 = re.compile(r"^\s*(\d+)\)\s+(-?[\d.]+)\s+(\S+)\s+([0-9A-Fa-f]+)\s+(\d+)\s*((?:[0-9A-Fa-f]{2}\s*)*)$")
    for i, line in enumerate(split_lines(text)):
        if not line.strip():
            continue
        if ";" in line and (i == 0 or line.lstrip().startswith(";")):
            mc = re.search(r"\$COLUMNS=([A-Za-z,]+)", line)
            if mc:
                cols = mc.group(1).split(",")
            mr = rate.search(line)
            if mr and cap.bitrate is None:
                cap.bitrate = int(float(mr.group(1)) * 1000)
            continue
        if ver[0] >= 2:
            tok = line.split()
            order = cols or (["N", "O", "T", "I", "d", "l", "D"] if ver[1] == 0
                             else ["N", "O", "T", "B", "I", "d", "R", "L", "D"])
            if not tok or not tok[0].isdigit():
                cap.bad(line)
                continue
            try:
                row = {}
                pos = 0
                for c in order:
                    if c == "D":
                        row["D"] = tok[pos:]
                        break
                    row[c] = tok[pos]
                    pos += 1
                typ = row.get("T", "DT")
                if typ not in ("DT", "RR"):
                    cap.error_frames += 1
                    continue
                raw = row["I"]
                cid = int(raw, 16)
                ext = len(raw) >= 8 or cid > 0x7FF
                dlc = int(row.get("l", row.get("L", "0")))
                d = row.get("d") or row.get("R")
                direction = d.lower() if d and d.lower() in ("rx", "tx") else None
                if direction is None and row.get("R", "").lower() in ("rx", "tx"):
                    direction = row["R"].lower()
                cap.add(float(row["O"]) / 1000.0, row.get("B"), cid, ext,
                        hexbytes(" ".join(row.get("D", [])), dlc), dlc, direction, typ == "RR")
            except (KeyError, IndexError, ValueError):
                cap.bad(line)
        else:
            mm = v1.match(line)
            if not mm:
                if re.match(r"^\s*\d+\)", line) and re.search(r"err|warn", line, re.I):
                    cap.error_frames += 1
                else:
                    cap.bad(line)
                continue
            typ = mm.group(3).lower()
            if typ not in ("rx", "tx"):
                cap.error_frames += 1
                continue
            cid = int(mm.group(4), 16)
            dlc = int(mm.group(5))
            cap.add(float(mm.group(2)) / 1000.0, None, cid, len(mm.group(4)) >= 8 or cid > 0x7FF,
                    hexbytes(mm.group(6), dlc), dlc, typ)


def parse_canhacker(text, cap):
    cap.fmt = "canhacker trc (@ TEXT @)"
    mh = re.search(r"@ TEXT @[^\r\n\t]*?@\s*(\d+):(\d+):(\d+)\.(\d+)\s*@", text[:400])
    if mh:
        cap.declared_duration = int(mh.group(1)) * 3600 + int(mh.group(2)) * 60 + int(mh.group(3)) + \
            int(mh.group(4)) / 10 ** len(mh.group(4))
    rec = re.compile(r"(\d+)[,.](\d+)\t(\d+)\t([0-9A-Fa-f]+)\t([0-9A-Fa-f]+)\t(\d+)\t([^\t]*)")
    newest = None
    for line in split_lines(text):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = rec.search(line)
        if not m:
            if not s.startswith("@"):
                cap.bad(line)
            continue
        sec = float("%s.%s" % (m.group(1), m.group(2)))
        # Seconds within the minute, not always in order: take the minute that puts
        # this frame closest to the newest one so far.
        if newest is not None:
            sec += 60.0 * round((newest - sec) / 60.0)
        newest = sec if newest is None else max(newest, sec)
        cid = int(m.group(5), 16)
        dlc = int(m.group(6))
        cap.add(sec, m.group(3), cid, len(m.group(5)) > 3 or cid > 0x7FF,
                hexbytes(m.group(7), dlc), dlc)
    # These recorders do not always write frames in time order. Equal times keep file order.
    late = sum(b.t < a.t for a, b in zip(cap.frames, cap.frames[1:]))
    cap.backsteps += late
    if late:
        cap.frames.sort(key=lambda f: f.t)
        cap.warnings.append("%d frames were out of time order in the file; sorted by time" % late)
    if newest is not None and newest >= 60:
        cap.warnings.append("time field wraps every minute; unwrapped")


def parse_candump(text, cap):
    cap.fmt = "candump"
    ml = re.compile(r"^\s*\((\d+(?:\.\d+)?)\)\s+(\S+)\s+([0-9A-Fa-f]+)(#{1,2})(.*)$")
    ms = re.compile(r"^\s*(?:\((\d+(?:\.\d+)?)\)\s+)?(\S+)\s+([0-9A-Fa-f]+)\s+\[(\d+)\]\s*((?:[0-9A-Fa-f]{2}\s*)*)$")
    for line in split_lines(text):
        if not line.strip():
            continue
        m = ml.match(line)
        if m:
            t, bus, sid, hh, rest = m.groups()
            bus = None if bus.lower() == "canunknown" else bus
            if len(hh) == 2:
                cap.skipped["CAN FD"] += 1
                continue
            rest = rest.strip().replace(".", "")
            cid = int(sid, 16)
            if len(sid) == 8 and cid & 0x20000000:  # CAN_ERR_FLAG: candump -e error frame
                cap.error_frames += 1
                continue
            ext = len(sid) > 3 or cid > 0x7FF
            if rest[:1] in ("R", "r"):
                n = int(rest[1:]) if rest[1:].isdigit() else 0
                cap.add(float(t), bus, cid, ext, b"", n, None, True)
            else:
                try:
                    data = bytes.fromhex(rest)
                except ValueError:
                    cap.bad(line)
                    continue
                cap.add(float(t), bus, cid, ext, data)
            continue
        m = ms.match(line)
        if m:
            t, bus, sid, dlc, rest = m.groups()
            bus = None if bus.lower() == "canunknown" else bus
            cid = int(sid, 16)
            if len(sid) == 8 and cid & 0x20000000:  # CAN_ERR_FLAG: candump -e error frame
                cap.error_frames += 1
                continue
            cap.add(float(t) if t else None, bus, cid, len(sid) > 3 or cid > 0x7FF,
                    hexbytes(rest, int(dlc)), int(dlc))
            continue
        cap.bad(line)


def _truth(s: str) -> bool:
    return s.strip().lower() in ("true", "1", "yes", "x")


def parse_savvy(text, cap):
    cap.fmt = "savvycan/gvret csv"
    rows = list(csv.reader(io.StringIO(text)))
    head = [h.strip().lower() for h in rows[0]]
    ix = {n: i for i, n in enumerate(head)}
    need = ("time stamp", "id", "len")
    if any(n not in ix for n in need):
        raise ToolError("savvycan csv header lacks Time Stamp/ID/LEN columns")
    d0 = ix.get("d1", ix["len"] + 1)
    raw = []
    for r in rows[1:]:
        if not r or not "".join(r).strip():
            continue
        try:
            tt = int(r[ix["time stamp"]])
            cid = int(r[ix["id"]].strip(), 16)
            dlc = int(r[ix["len"]])
            ext = _truth(r[ix["extended"]]) if "extended" in ix else cid > 0x7FF
            data = bytes(int(x, 16) for x in r[d0:d0 + min(dlc, 8)] if x.strip())
            direction = r[ix["dir"]].strip().lower() if "dir" in ix else None
            bus = r[ix["bus"]].strip() if "bus" in ix and r[ix["bus"]].strip() else None
            raw.append((tt, bus, cid, ext, data, dlc, direction if direction in ("rx", "tx") else None))
        except (ValueError, IndexError, KeyError):
            cap.bad(",".join(r))
    if not raw:
        return
    ts = [r[0] for r in raw]
    secs = [t / 1e6 for t in ts]
    if max(ts) > 1e15 or any(b < a for a, b in zip(ts, ts[1:])):
        t0 = ts[0]
        rel = []
        for t in ts:
            d = (t - t0) % (1 << 64)
            rel.append((d - (1 << 64) if d > (1 << 63) else d) / 1e6)
        if all(b >= a for a, b in zip(rel, rel[1:])):
            secs = rel
            cap.warnings.append("absurd/non-monotonic timestamps; using time relative to first row")
        else:
            secs = [None] * len(raw)
            cap.warnings.append("timestamps unusable (non-monotonic); timing dropped")
    for s, r in zip(secs, raw):
        cap.add(s, r[1], r[2], r[3], r[4], r[5], r[6])


def _snap_add(cap, bus, direction, cid, ext, dlc, data, count, period_s, t=None):
    cap.add(t, bus, cid, ext, data, dlc, direction)
    if cap.inventory is None:
        cap.inventory = {}
    cap.inventory[(bus, cid, ext)] = {"count": count, "period_ms": None if period_s is None else period_s * 1000.0}


def parse_snapshot(text, cap):
    cap.fmt = "snapshot table (per-ID inventory)"
    lines = [l for l in split_lines(text) if l.strip()]
    delim = "\t" if "\t" in lines[0] else (";" if ";" in lines[0] else ",")
    head = [h.strip().lower() for h in lines[0].split(delim)]
    ix = {n: i for i, n in enumerate(head)}
    for line in lines[1:]:
        c = [x.strip() for x in line.split(delim)]
        try:
            if "dlc" in ix:     # Xterra-style tab table: period in ms with comma decimal
                dlc = int(c[ix["dlc"]])
                data = hexbytes(c[ix["data"]], dlc)
                per = float(c[ix["period"]].replace(",", ".")) / 1000.0 if c[ix["period"]] else None
                bus, dirn = c[ix["ch"]], None
            else:               # Bus;Dir;ID;Count;Time;Len;D0..;Period (seconds)
                dlc = int(c[ix["len"]])
                d0 = ix["d0"]
                data = bytes(int(x, 16) for x in c[d0:d0 + dlc] if x)
                per = float(c[ix["period"]].replace(",", ".")) if c[ix["period"]] else None
                bus = c[ix["bus"]] if "bus" in ix else None
                dn = c[ix["dir"]].lower() if "dir" in ix else ""
                dirn = {"in": "rx", "out": "tx"}.get(dn)
            sid = c[ix["id"]]
            cid = int(sid, 16)
            _snap_add(cap, bus, dirn, cid, cid > 0x7FF, dlc, data, int(c[ix["count"]]), per)
        except (ValueError, IndexError, KeyError):
            cap.bad(line)
    cap.warnings.append("snapshot: one row per ID, rates/periods come from the file, not frame timing")


def parse_busmaster(text, cap):
    cap.fmt = "busmaster log"
    base = 16
    rx = re.compile(r"^(\d+):(\d+):(\d+):(\d+)\s+(Rx|Tx)\s+(\d+)\s+(?:0x)?([0-9A-Fa-f]+)\s+(\w+)\s+(\d+)\s*(.*)$", re.I)
    prev, day = None, 0
    for line in split_lines(text):
        s = line.strip()
        if not s:
            continue
        if s.startswith("***"):
            if s.upper().startswith("***DEC"):
                base = 10
            elif s.upper().startswith("***HEX"):
                base = 16
            mb = re.search(r"CHANNEL\s+\d+.*?-\s*(\d+)\s*bps", s, re.I)
            if mb and cap.bitrate is None:
                cap.bitrate = int(mb.group(1))
            continue
        m = rx.match(s)
        if not m:
            cap.bad(line)
            continue
        h, mi, se, fr = m.group(1, 2, 3, 4)
        t = int(h) * 3600 + int(mi) * 60 + int(se) + int(fr) / (10 ** len(fr))
        if prev is not None and t < prev - 43200:
            day += 1
        prev = t
        typ = m.group(8).lower()
        try:
            cid = int(m.group(7), base)  # HEX mode writes 0x316, DEC mode 0790
        except ValueError:
            cap.bad(line)
            continue
        dlc = int(m.group(9))
        rtr = typ.endswith("r")
        cap.add(t + 86400 * day, m.group(6), cid, typ.startswith("x"), hexbytes(m.group(10), dlc, base),
                dlc, m.group(5).lower(), rtr)


def parse_vector(text, cap):
    cap.fmt = "vector asc"
    base = 16
    mb = re.search(r"^base\s+(hex|dec)", text, re.M)
    if mb and mb.group(1) == "dec":
        base = 10
    # "timestamps relative": each event's time is the delta from the previous event
    relative = re.search(r"^base\s+\w+\s+timestamps\s+relative", text, re.M | re.I) is not None
    tacc = 0.0
    fr = re.compile(r"^\s*(\d+\.\d+)\s+(\d+)\s+(\w+?)(x?)\s+(Rx|Tx)\s+([dr])\s*(\d*)\s*(.*)$")
    for line in split_lines(text):
        s = line.strip()
        if not s or re.match(r"(date|base|internal|no internal|//|Begin Triggerblock|End TriggerBlock)", s, re.I):
            continue
        mt = re.match(r"^(\d+\.\d+)\s", s)
        if relative and mt:  # every timed event advances the clock, frames or not
            tacc += float(mt.group(1))
        if re.search(r"Start of measurement", s):
            continue
        if re.match(r"^\d+\.\d+\s+\d+\s+ErrorFrame", s):
            cap.error_frames += 1
            continue
        if re.match(r"^\d+\.\d+\s+CANFD", s):
            cap.skipped["CAN FD"] += 1
            continue
        m = fr.match(line)
        if not m:
            cap.bad(line)
            continue
        try:
            cid = int(m.group(3), base)
            dlc = int(m.group(7)) if m.group(7) else 0
            body = m.group(8).split("Length")[0]
            cap.add(tacc if relative else float(m.group(1)), m.group(2), cid, bool(m.group(4)) or cid > 0x7FF,
                    hexbytes(body, dlc, base), dlc, m.group(5).lower(), m.group(6) == "r")
        except ValueError:
            cap.bad(line)


def parse_slcan(text, cap, ms=False):
    # rusEFI sends uint16(NT2US(now)): us mod 65536 [fw: controllers/can/can_sniffer.cpp:87].
    # Generic Lawicel adapters send ms mod 60000.
    cap.fmt = "slcan raw (generic Lawicel, ms timestamps)" if ms else "slcan raw (rusEFI sniffer)"
    pre = {"&": "can1", "$": "can2", "*": "can0"}
    rx = re.compile(r"^([&$*]?)([tTrR])([0-9A-Fa-f]+)$")
    items = []
    for line in split_lines(text):
        s = line.strip().strip("\x00\x07")
        if not s:
            continue
        m = rx.match(s)
        if not m:
            cap.bad(line)
            continue
        p, kind, body = m.groups()
        il = 3 if kind in "tr" else 8
        rtr = kind in "rR"
        try:
            cid = int(body[:il], 16)
            dlc = int(body[il], 16)
            nd = 0 if rtr else 2 * dlc
            rest = body[il + 1:]
            if len(rest) == nd:
                ts = None
            elif len(rest) == nd + 4:
                ts = int(rest[nd:], 16)
            else:
                raise ValueError
            data = bytes.fromhex(rest[:nd]) if nd else b""
        except (ValueError, IndexError):
            cap.bad(line)
            continue
        items.append((p, ts, cid, kind in "TR", data, dlc, rtr))
    anyp = any(i[0] for i in items)
    wraps, prev = 0, None
    all_ts = bool(items) and all(i[1] is not None for i in items)
    for p, ts, cid, ext, data, dlc, rtr in items:
        t = None
        if all_ts:
            if ms:
                if prev is not None and ts < prev - 30000:
                    wraps += 1
                t = ts / 1000.0 + 60.0 * wraps
            else:
                if prev is not None and ts < prev:
                    wraps += 1
                t = (ts + 65536 * wraps) / 1e6
            prev = ts
        bus = pre[p] if p else ("can0" if anyp else None)
        cap.add(t, bus, cid, ext, data, dlc, None, rtr)
    if not all_ts:
        cap.warnings.append("no timestamps in SLCAN stream: rates/duration unavailable")
    elif ms:
        if wraps:
            cap.warnings.append("SLCAN ms timestamp wraps at 60000; unwrapped %d time(s)" % wraps)
    else:
        cap.warnings.append("SLCAN timestamps are us mod 65536 (rusEFI sniffer); a gap over 65.5 ms between "
                            "frames is undercounted. For a generic adapter's ms timestamps use --format slcan-ms")


def parse_slcan_ms(text, cap):
    parse_slcan(text, cap, ms=True)


def parse_rusefi(text, cap):
    cap.fmt = "rusEFI console text (verboseCan)"
    rx = re.compile(r"CAN(\d)\s+RX:\s+ID\s+([0-9a-fA-F]+)(\(\d+\))?\s+DLC\s+(\d+):\s*((?:[0-9a-fA-F]{2}\s*)*)")
    tx = re.compile(r"Sending\s+CAN(\d)\s+message:\s*ID=([0-9a-fA-F]+)/l=(\d+)((?:\s+[0-9a-fA-F]{1,2})*)")
    for line in split_lines(text):
        if not line.strip():
            continue
        m = rx.search(line)
        if m:
            cid = int(m.group(2), 16)
            dlc = int(m.group(4))
            cap.add(None, "can%d" % (int(m.group(1)) - 1), cid, m.group(3) is None, hexbytes(m.group(5), dlc), dlc, "rx")
            continue
        m = tx.search(line)
        if m:
            cid = int(m.group(2), 16)
            dlc = int(m.group(3))
            cap.add(None, "can%d" % (int(m.group(1)) - 1), cid, cid > 0x7FF, hexbytes(m.group(4), dlc), dlc, "tx")
            continue
        cap.bad(line)
    cap.warnings.append("console text has no timing: rates/duration unavailable")


def parse_kvaser(text, cap):
    cap.fmt = "kvaser cankling text"
    for line in split_lines(text)[1:]:
        tok = line.split()
        if not tok:
            continue
        try:
            chn, cid = tok[0], int(tok[1])
            i = 2
            flags = ""
            while not tok[i].isdigit():
                flags += tok[i]
                i += 1
            dlc = int(tok[i])
            data = bytes(int(x) & 0xFF for x in tok[i + 1:i + 1 + dlc])
            t = float(tok[i + 1 + dlc])
            d = tok[i + 2 + dlc].upper() if len(tok) > i + 2 + dlc else ""
            cap.add(t, chn, cid, "X" in flags.upper() or cid > 0x7FF, data, dlc,
                    {"R": "rx", "T": "tx"}.get(d))
        except (ValueError, IndexError):
            cap.bad(line)


def parse_idlist(text, cap):
    cap.fmt = "idlist (ID=..,Type=..,Length=..,Data=..)"
    rx = re.compile(r"^ID=(\d+),Type=(\w),Length=(\d+),Data=([0-9A-Fa-f]*)")
    for line in split_lines(text):
        if not line.strip():
            continue
        m = rx.match(line.strip())
        if not m:
            cap.bad(line)
            continue
        cid = int(m.group(1))
        cap.add(None, None, cid, cid > 0x7FF, bytes.fromhex(m.group(4)) if len(m.group(4)) % 2 == 0 else b"", int(m.group(3)))
    cap.warnings.append("idlist has no timing: rates/duration unavailable")


PARSERS = {"pcan": parse_pcan, "canhacker": parse_canhacker, "candump": parse_candump,
           "savvycan": parse_savvy, "snapshot": parse_snapshot, "busmaster": parse_busmaster,
           "vector": parse_vector, "slcan": parse_slcan, "slcan-ms": parse_slcan_ms, "rusefi": parse_rusefi,
           "kvaser": parse_kvaser, "idlist": parse_idlist}


def detect_format(text: str) -> Optional[str]:
    head = text[:4000]
    if "@ TEXT @" in head:
        return "canhacker"
    if ";$FILEVERSION" in head[:300] or re.search(r";\s*\$FILEVERSION", head):
        return "pcan"
    lines = [l for l in split_lines(head)[:60] if l.strip()]
    if not lines:
        return None
    first = lines[0].strip().lower()
    if first.startswith("time stamp,id"):
        return "savvycan"
    cols = [c.strip() for c in re.split(r"[;\t,]", first)]
    if "id" in cols and "count" in cols:
        return "snapshot"
    if any(l.startswith("***") for l in lines) or "BUSMASTER" in head:
        return "busmaster"
    if re.search(r"^base\s+(hex|dec)", head, re.M):
        return "vector"
    if first.startswith("chn ") and "identifier" in first:
        return "kvaser"
    if re.search(r"CAN\d\s+RX:\s+ID\s|Sending\s+CAN\d\s+message:\s*ID=", head):
        return "rusefi"
    if any(re.match(r"^\s*\(\d+(\.\d+)?\)\s+\S+\s+[0-9A-Fa-f]+#", l) for l in lines[:10]) or \
            any(re.match(r"^\s*(\(\d+(\.\d+)?\)\s+)?\S+\s+[0-9A-Fa-f]+\s+\[\d+\]", l) for l in lines[:10]):
        return "candump"
    if sum(bool(re.match(r"^[&$*]?[tTrR][0-9A-Fa-f]{4,}$", l.strip())) for l in lines[:10]) >= max(1, min(3, len(lines))):
        return "slcan"
    if re.match(r"^ID=\d+,Type=", lines[0]):
        return "idlist"
    if re.search(r"[\r\n]", head) and re.match(r"^\s*(\(\d+(\.\d+)?\)\s+)?[&$*]?[tT][0-9A-Fa-f]{4,}", lines[0]):
        return "slcan"
    return None


def load_capture(path: str, fmt: Optional[str] = None, verbose: bool = False) -> Capture:
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        raise ToolError("cannot read %s: %s" % (path, e.strerror or e))
    text = raw.decode("latin-1")
    name = fmt or detect_format(text)
    if name is None or name not in PARSERS:
        raise ToolError("%s: unrecognised capture format (try --format %s)" % (path, "|".join(PARSERS)))
    cap = Capture(path)
    PARSERS[name](text, cap)
    cap.finish()
    if not cap.frames:
        raise ToolError("%s: no CAN frames found as format '%s' (%d unparsed lines)" % (path, name, cap.unparsed))
    return cap


def filter_bus(cap: Capture, bus: Optional[str]) -> Capture:
    if bus is None:
        return cap
    want = bus.lower()
    keep = [f for f in cap.frames if f.bus is not None and f.bus.lower() == want]
    if not keep:
        raise ToolError("no frames on bus '%s' (buses in file: %s)" % (bus, ", ".join(str(b) for b in cap.buses())))
    cap.frames = keep
    if cap.inventory:
        cap.inventory = {k: v for k, v in cap.inventory.items() if k[0] is not None and k[0].lower() == want}
    return cap


def capture_note(cap: Capture, verbose: bool) -> List[str]:
    out = ["file: %s  format: %s  declared bitrate: %s" % (
        cap.name, cap.fmt, "%d bit/s" % cap.bitrate if cap.bitrate else "none in file")]
    extra = []
    if cap.unparsed:
        extra.append("%d unparsed lines" % cap.unparsed)
    if cap.error_frames:
        extra.append("%d error/status frames skipped" % cap.error_frames)
    for k, v in cap.skipped.items():
        extra.append("%d %s frames skipped" % (v, k))
    if extra:
        out.append("note: " + "; ".join(extra))
    if verbose and cap.unparsed_samples:
        out.append("first unparsed: " + " | ".join(cap.unparsed_samples))
    for w in cap.warnings:
        out.append("warning: " + w)
    return out


# ------------------------------------------------------------------ helpers

def frame_bits(ext: bool, dlc: int, rtr: bool = False) -> int:
    n = 0 if rtr else min(dlc, 8)
    if ext:
        return 67 + 8 * n + (54 + 8 * n - 1) // 4
    return 47 + 8 * n + (34 + 8 * n - 1) // 4


def parse_int(s) -> int:
    if isinstance(s, int):
        return s
    t = str(s).strip().lower()
    try:
        return int(t, 16)
    except ValueError:
        raise ToolError("bad hex number '%s'" % s)


def idstr(cid: int, ext: bool) -> str:
    return "%08X" % cid if ext else "%03X" % cid


def group_frames(cap: Capture) -> Dict[tuple, List[Frame]]:
    g: Dict[tuple, List[Frame]] = collections.OrderedDict()
    for f in cap.frames:
        g.setdefault((f.bus, f.id, f.ext), []).append(f)
    return g


def table(headers: List[str], rows: List[List[str]], right=()) -> str:
    cells = [headers] + [[str(c) for c in r] for r in rows]
    w = [max(len(r[i]) for r in cells) for i in range(len(headers))]
    out = []
    for n, r in enumerate(cells):
        out.append("  ".join(c.rjust(w[i]) if i in right else c.ljust(w[i]) for i, c in enumerate(r)).rstrip())
        if n == 0:
            out.append("  ".join("-" * x for x in w))
    return "\n".join(out)


def emit(args, data: dict, text: str):
    if getattr(args, "json", False):
        print(json.dumps(data, indent=1, default=str))
    else:
        print(text)


def mean_std(xs: List[float]) -> Tuple[float, float]:
    if not xs:
        return 0.0, 0.0
    m = sum(xs) / len(xs)
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def pick_even(seq: list, n: int) -> list:
    if len(seq) <= n:
        return list(seq)
    if n <= 1:
        return seq[:1]
    return [seq[round(i * (len(seq) - 1) / (n - 1))] for i in range(n)]


# ----------------------------------------------------- counter / checksum guess

def crc8(data: bytes, poly: int, init: int, xorout: int) -> int:
    c = init
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c ^ xorout


def _nib_sum(bs: bytes) -> int:
    return sum((b >> 4) + (b & 15) for b in bs)


def checksum_algos():
    def honda(c, with_id):
        def f(others: bytes, last_hi: int, cid: int, ext: bool) -> int:
            s = _nib_sum(others) + last_hi
            if with_id:
                s += _nib_sum(cid.to_bytes(4 if ext else 2, "big"))
            return (c - s) & 0xF
        return f
    return [
        ("sum8", lambda o, *a: sum(o) & 0xFF, False),
        ("xor8", lambda o, *a: _xor(o), False),
        ("crc8-j1850(0x1D,ff,ff)", lambda o, *a: crc8(o, 0x1D, 0xFF, 0xFF), False),
        ("crc8-autosar(0x2F,ff,ff)", lambda o, *a: crc8(o, 0x2F, 0xFF, 0xFF), False),
        ("honda-nibble(0x10-sum)", honda(0, False), True),
        ("honda-nibble(8-sum)", honda(8, False), True),
        ("honda-nibble(0x10-sum+id)", honda(0, True), True),
        ("honda-nibble(8-sum+id)", honda(8, True), True),
    ]


def _xor(bs: bytes) -> int:
    r = 0
    for b in bs:
        r ^= b
    return r


def guess_counter(frames: List[Frame]) -> Optional[str]:
    fr = frames[:SAMPLE_CAP]
    best = None
    for pos in range(max(f.dlc for f in fr)):
        pairs = [(a.data[pos], b.data[pos]) for a, b in zip(fr, fr[1:])
                 if len(a.data) > pos and len(b.data) > pos and a.dlc == b.dlc]
        if len(pairs) < 8:
            continue
        for name, shift, bits in (("", 0, 8), ("lo", 0, 4), ("hi", 4, 4)):
            if bits == 8 and len({p[1] for p in pairs}) < 32:
                continue    # a small value range is a nibble counter, handled below
            mask = (1 << bits) - 1
            for mod in ((256,) if bits == 8 else (16, 8, 4)):
                ok = sum(1 for a, b in pairs if ((b >> shift) & mask) % mod == (((a >> shift) & mask) + 1) % mod
                         and (((a >> shift) & mask) < mod))
                if ok / len(pairs) >= 0.9:
                    cand = (mod, "b%d%s 0-%d" % (pos, name, mod - 1))
                    if best is None or cand[0] > best[0]:
                        best = cand
                    break
    return "cnt " + best[1] if best else None


def guess_checksum(frames: List[Frame]) -> Optional[str]:
    fr = [f for f in frames[:SAMPLE_CAP] if f.dlc >= 2 and len(f.data) == f.dlc]
    if len(fr) < 8:
        return None
    for where in ("last", "first"):
        idx = (lambda f: f.dlc - 1) if where == "last" else (lambda f: 0)
        if len({f.data[idx(f)] for f in fr}) < 3:
            continue
        for name, fn, nibble in checksum_algos():
            ok = 0
            for f in fr:
                i = idx(f)
                others = f.data[:i] + f.data[i + 1:]
                last = f.data[i]
                if nibble:
                    if fn(others, last >> 4, f.id, f.ext) == (last & 0xF):
                        ok += 1
                elif fn(others) == last:
                    ok += 1
            if ok / len(fr) >= 0.95:
                return "chk %s=%s" % (where, name)
    return None


# ------------------------------------------------------------------ summary

def key_stats(frames: List[Frame], has_time: bool, inv: Optional[dict]) -> dict:
    n = len(frames)
    dlcs = sorted({f.dlc for f in frames})
    maxd = max(f.dlc for f in frames)
    vals = [set() for _ in range(maxd)]
    for f in frames:
        for i, b in enumerate(f.data[:maxd]):
            vals[i].add(b)
    r = {"count": n, "dlc": dlcs, "changing": "".join("X" if len(v) > 1 else "." for v in vals),
         "distinct": [len(v) for v in vals], "period_ms": None, "jitter_ms": None, "rate_hz": None}
    if inv and inv.get("count"):
        r["count"] = inv["count"]
        if inv.get("period_ms"):
            r["period_ms"] = inv["period_ms"]
            r["rate_hz"] = 1000.0 / inv["period_ms"]
    elif has_time and n > 1:
        d = [b.t - a.t for a, b in zip(frames, frames[1:])]
        m, s = mean_std(d)
        # Median: a recorder that drops blocks of frames would spoil a mean. Jitter shows the gaps.
        r["period_ms"], r["jitter_ms"] = sorted(d)[len(d) // 2] * 1000, s * 1000
        r["rate_hz"] = 1.0 / m if m > 0 else None
    notes = []
    if n >= 10:
        for g in (guess_counter(frames), guess_checksum(frames)):
            if g:
                notes.append(g)
    r["notes"] = notes
    return r


def find_gaps(cap: Capture) -> List[Tuple[float, float]]:
    """Up to 3 longest silent gaps (start, length): > 10x median inter-frame gap and > 0.2 s."""
    if not cap.has_time or len(cap.frames) < 3 or cap.inventory:
        return []
    ts = sorted(f.t for f in cap.frames)
    d = [b - a for a, b in zip(ts, ts[1:])]
    med = sorted(d)[len(d) // 2]
    big = [(ts[i], g) for i, g in enumerate(d) if g > 10 * med and g > 0.2]
    return sorted(big, key=lambda x: -x[1])[:3]


def fnum(x, fmt="%.1f"):
    return "-" if x is None else fmt % x


def cmd_summary(args):
    cap = filter_bus(load_capture(args.file, args.format, args.verbose), args.bus)
    groups = group_frames(cap)
    rows, jrows = [], []
    for (bus, cid, ext), fr in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][2], str(kv[0][0]))):
        inv = cap.inventory.get((bus, cid, ext)) if cap.inventory else None
        st = key_stats(fr, cap.has_time, inv)
        st.update(bus=bus, id=cid, ext=ext)
        jrows.append(st)
    shown = jrows if args.all else jrows[:args.limit]
    for st in shown:
        rows.append([st["bus"] or "-", idstr(st["id"], st["ext"]), "X" if st["ext"] else "", st["count"],
                     fnum(st["period_ms"]), fnum(st["jitter_ms"], "%.2f"), fnum(st["rate_hz"]),
                     ",".join(map(str, st["dlc"])), st["changing"], ",".join(map(str, st["distinct"])),
                     "; ".join(st["notes"]) + (" " + ASSUMED if st["notes"] else "")])
    lines = capture_note(cap, args.verbose)
    dur = cap.duration()
    per_bus = collections.OrderedDict()
    for f in cap.frames:
        e = per_bus.setdefault(f.bus, [0, 0])
        e[0] += 1
        e[1] += frame_bits(f.ext, f.dlc, f.rtr)
    total = sum(v[0] for v in per_bus.values()) if not cap.inventory else sum(i["count"] for i in cap.inventory.values())
    lines.append("frames: %d  unique (bus,id): %d  duration: %s" % (
        total, len(jrows), "%.3f s" % dur if dur else "n/a (no timing)"))
    load = {}
    if dur and not cap.inventory:
        lines.append("bus load estimate (%s)" % BUS_LOAD_FORMULA)
        for bus, (n, bits) in per_bus.items():
            rates = [100.0 * bits / dur / br for br in COMMON_BITRATES]
            load[str(bus)] = {"frames_per_s": n / dur, "load_pct": dict(zip(map(str, COMMON_BITRATES), rates))}
            lines.append("  bus %s: %.1f frames/s; load %%: %s%s" % (
                bus or "-", n / dur, "  ".join("%dk=%.1f" % (b // 1000, r) for b, r in zip(COMMON_BITRATES, rates)),
                "   (declared %d: %.1f%%)" % (cap.bitrate, 100.0 * bits / dur / cap.bitrate) if cap.bitrate else ""))
    gaps, dur_note = find_gaps(cap), None
    if cap.backsteps:
        lines.append("time steps backwards in file order: %d (before sorting/unwrapping); rates uncertain" % cap.backsteps)
    if gaps:
        lines.append("silent gaps (no frame on any bus, > 10x median inter-frame gap and > 0.2 s): " + "; ".join(
            "%.3f s long at t=%.3f s" % (g[1], g[0]) for g in gaps) + " -> rates are lower bounds")
    if cap.declared_duration and dur and abs(dur - cap.declared_duration) > 0.1 * cap.declared_duration:
        dur_note = "header declares %.3f s but data spans %.3f s (>10%% apart): rates uncertain" % (
            cap.declared_duration, dur)
        lines.append("warning: " + dur_note)
    hint = None
    if cap.bitrate:
        lines.append("bitrate: %d bit/s declared in file header" % cap.bitrate)
    elif dur and not cap.inventory:
        best = 0.0
        ut = sorted({f.t for f in cap.frames})
        res = min((b - a for a, b in zip(ut, ut[1:])), default=0.0)   # timestamp quantum
        for bus, _ in per_bus.items():
            fs = [f for f in cap.frames if f.bus == bus]
            for a, b in zip(fs, fs[1:]):
                gap = b.t - a.t + res
                if gap > 0:
                    best = max(best, min(frame_bits(a.ext, a.dlc, a.rtr), frame_bits(b.ext, b.dlc, b.rtr)) / gap)
        if best > 1.05e6:
            lines.append("bitrate: not derivable from frame timestamps (min-gap bound exceeds 1 Mbit/s, so "
                         "timestamps are not wire-accurate, e.g. software/batched)")
        else:
            hint = best
            lines.append("bitrate: not derivable from frame timestamps; lower bound from min inter-frame gap: "
                         ">= %.0f bit/s %s" % (best, ASSUMED))
    lines.append("")
    lines.append(table(["bus", "id(hex)", "ext", "count", "per_ms", "jit_ms", "Hz", "dlc", "chg_bytes", "distinct/byte", "notes"],
                       rows, right=(3, 4, 5, 6)))
    lines.append("columns: per_ms=median period, jit_ms=stdev of period, Hz=mean rate, chg_bytes: X=byte varies '.'=constant "
                 "(b0 first), distinct/byte=number of distinct values per byte; cnt bNlo/bNhi=nibble counter; "
                 "chk=checksum guess over first %d frames" % SAMPLE_CAP)
    if len(jrows) > len(shown):
        lines.append("... %d more IDs not shown (use --limit N or --all)" % (len(jrows) - len(shown)))
    emit(args, {"file": cap.name, "format": cap.fmt, "declared_bitrate": cap.bitrate, "frames": total,
                "duration_s": dur, "unparsed_lines": cap.unparsed, "error_frames": cap.error_frames,
                "warnings": cap.warnings + ([dur_note] if dur_note else []), "bus_load": load,
                "time_backsteps": cap.backsteps, "declared_duration_s": cap.declared_duration,
                "silent_gaps": [{"start_s": g[0], "length_s": g[1]} for g in gaps], "bitrate_lower_bound_assumed": hint,
                "ids": jrows}, "\n".join(lines))


# ------------------------------------------------------------------ compare

def _tv(p: collections.Counter, q: collections.Counter) -> float:
    np_, nq = sum(p.values()), sum(q.values())
    return 1.0 - sum(min(p[v] / np_, q[v] / nq) for v in set(p) | set(q))


def cmd_compare(args):
    if len(args.files) < 2:
        raise ToolError("compare needs at least two files")
    labels = args.labels.split(",") if args.labels else [os.path.splitext(os.path.basename(f))[0] for f in args.files]
    if len(labels) != len(args.files):
        raise ToolError("--labels count (%d) != files (%d)" % (len(labels), len(args.files)))
    caps = [filter_bus(load_capture(f, args.format), args.bus) for f in args.files]
    data = []   # per file: key -> list of frames
    for c in caps:
        g: Dict[tuple, List[Frame]] = {}
        for f in c.frames:
            g.setdefault((f.id, f.ext), []).append(f)
        data.append(g)
    allkeys = sorted(set().union(*[set(g) for g in data]))
    lines = ["files: " + "  ".join("%s=%s(%s)" % (l, c.name, c.fmt) for l, c in zip(labels, caps))]
    only = []
    for k in allkeys:
        present = [l for l, g in zip(labels, data) if k in g]
        if len(present) < len(labels):
            only.append({"id": k[0], "ext": k[1], "in": present})
    items, ratechg = [], []
    for k in allkeys:
        if not all(k in g for g in data):
            continue
        rates = []
        for c, g in zip(caps, data):
            fr = g[k]
            d = (fr[-1].t - fr[0].t) if c.has_time and len(fr) > 1 else None
            rates.append((len(fr) - 1) / d if d else None)
        if all(r is not None for r in rates) and min(rates) > 0 and (max(rates) - min(rates)) / min(rates) > 0.2:
            ratechg.append({"id": k[0], "ext": k[1], "rates_hz": rates})
        maxd = max(f.dlc for g in data for f in g[k])
        for pos in range(maxd):
            cnts = [collections.Counter(f.data[pos] for f in g[k] if len(f.data) > pos) for g in data]
            if any(not c for c in cnts) or all(set(cnts[0]) == set(c) for c in cnts):
                continue
            sep = min(_tv(cnts[i], cnts[j]) for i in range(len(cnts)) for j in range(i + 1, len(cnts)))
            items.append({"id": k[0], "ext": k[1], "pos": pos, "kind": "byte", "sep": sep,
                          "nvals": [len(c) for c in cnts], "typical": [c.most_common(1)[0][0] for c in cnts],
                          "clean": sep >= 0.999})
            if sep < 0.999:
                for bit in range(8):
                    ps = [sum(n for v, n in c.items() if v >> bit & 1) / sum(c.values()) for c in cnts]
                    bs = min(abs(ps[i] - ps[j]) for i in range(len(ps)) for j in range(i + 1, len(ps)))
                    if bs >= 0.9:
                        items.append({"id": k[0], "ext": k[1], "pos": pos, "kind": "bit%d" % bit, "sep": bs,
                                      "nvals": [2] * len(cnts), "typical": [int(p > 0.5) for p in ps],
                                      "clean": False})
    items.sort(key=lambda i: (-round(i["sep"], 3), sum(i["nvals"]), i["id"], i["pos"]))
    shown = items if args.all else items[:args.limit]
    lines.append("IDs only in some files: %d%s" % (len(only), "" if not only else " (first %d)" % min(len(only), 15)))
    for o in only[:15]:
        lines.append("  %s in: %s" % (idstr(o["id"], o["ext"]), ",".join(o["in"])))
    lines.append("")
    lines.append("differing bytes ranked by separation (1.00 = value sets disjoint = cleanest state signal; "
                 "then fewer distinct values first). typical = most common value per file")
    rows = []
    for i in shown:
        fmtv = (lambda v: "%02X" % v) if i["kind"] == "byte" else (lambda v: str(v))
        rows.append([idstr(i["id"], i["ext"]), "b%d%s" % (i["pos"], "" if i["kind"] == "byte" else "." + i["kind"][3:]),
                     "%.2f" % i["sep"], " | ".join(fmtv(v) for v in i["typical"]),
                     "/".join(map(str, i["nvals"])), "clean" if i["clean"] else ""])
    lines.append(table(["id", "pos", "sep", "typical (%s)" % " | ".join(labels), "distinct", ""], rows, right=(2,)))
    if len(items) > len(shown):
        lines.append("... %d more (use --limit N or --all)" % (len(items) - len(shown)))
    lines.append("rate changes > 20%%: %d" % len(ratechg))
    for r in ratechg[:15]:
        lines.append("  %s: %s Hz" % (idstr(r["id"], r["ext"]), " | ".join("%.1f" % x for x in r["rates_hz"])))
    if len(ratechg) > 15:
        lines.append("  ... %d more (see --json)" % (len(ratechg) - 15))
    emit(args, {"labels": labels, "only_in_some": only, "differences": items if args.all else shown,
                "rate_changes": ratechg}, "\n".join(lines))


# ------------------------------------------------------------------ watch

def parse_range(s: Optional[str]) -> Optional[Tuple[int, int]]:
    if s is None:
        return None
    m = re.match(r"^(\d+)(?:-(\d+))?$", s.strip())
    if not m:
        raise ToolError("--bytes must look like 2 or 2-3 (0-based, inclusive)")
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    if b < a or b > 7:
        raise ToolError("--bytes range must be within 0-7 and ascending")
    return a, b


def select_id(cap: Capture, idtext: str, want_ext: Optional[bool]) -> List[Frame]:
    cid = parse_int(idtext)
    fr = [f for f in cap.frames if f.id == cid and (want_ext is None or f.ext == want_ext)]
    if not fr:
        near = sorted({f.id for f in cap.frames})[:12]
        raise ToolError("ID 0x%X not in capture (first IDs: %s)" % (cid, " ".join("%X" % i for i in near)))
    return fr


def decode_int(b: bytes, big: bool, signed: bool) -> int:
    return int.from_bytes(b, "big" if big else "little", signed=signed)


def cmd_watch(args):
    cap = filter_bus(load_capture(args.file, args.format), args.bus)
    if cap.inventory:
        raise ToolError("watch needs a frame stream; this file is a per-ID snapshot")
    fr = select_id(cap, args.id, True if args.ext else None)
    rng = parse_range(args.bytes)
    a, b = rng if rng else (0, max(f.dlc for f in fr) - 1)
    rows, prev = [], None
    for i, f in enumerate(fr):
        sel = f.data[a:b + 1]
        if args.all or sel != prev or prev is None:
            rows.append((i, f, sel))
        prev = sel
    total = len(rows)
    if args.every:
        rows = rows[::args.every]
    rows = pick_even(rows, args.max_rows)
    decode = rng is not None and (args.be or args.le or args.signed or args.scale is not None or args.offset is not None)
    lines = capture_note(cap, args.verbose)
    lines.append("id 0x%X: %d frames, %d rows %s, showing %d (skipped %d)  bytes b%d-b%d" % (
        fr[0].id, len(fr), total, "(all)" if args.all else "(changes only)", len(rows), total - len(rows), a, b))
    hdr = ["#", "t_s", "bus", "dlc"] + ["b%d" % i for i in range(a, b + 1)] + (["value"] if decode else [])
    out, jout = [], []
    for i, f, sel in rows:
        r = [i, fnum(f.t, "%.4f") if f.t is not None else "-", f.bus or "-", f.dlc] + \
            [("%02X" % sel[j]) if j < len(sel) else "--" for j in range(b - a + 1)]
        val = None
        if decode and len(sel) == b - a + 1:
            val = decode_int(sel, not args.le, args.signed) * (args.scale if args.scale is not None else 1) \
                + (args.offset or 0)
            r.append("%g" % val)
        elif decode:
            r.append("-")
        out.append(r)
        jout.append({"index": i, "t": f.t, "bus": f.bus, "dlc": f.dlc, "data": sel.hex(), "value": val})
    lines.append(table(hdr, out, right=(0, 1)))
    if decode:
        lines.append("value = %s-endian %s int of bytes b%d-b%d * scale + offset" % (
            "little" if args.le else "big", "signed" if args.signed else "unsigned", a, b))
    emit(args, {"id": fr[0].id, "frames": len(fr), "rows_total": total, "rows": jout}, "\n".join(lines))


# ------------------------------------------------------------------ DBC decode

class Signal:
    def __init__(self, name, start, length, intel, signed, factor, offset, unit, mux):
        self.name, self.start, self.length = name, start, length
        self.intel, self.signed, self.factor, self.offset, self.unit = intel, signed, factor, offset, unit
        self.mux = mux          # None, "M" (multiplexor) or int (multiplexed by value)
        self.values: Dict[int, str] = {}
        self.float_kind = 0     # 1 = float32, 2 = double


class Message:
    def __init__(self, cid, ext, name, dlc):
        self.id, self.ext, self.name, self.dlc = cid, ext, name, dlc
        self.signals: List[Signal] = []


SG_RE = re.compile(r"^\s*SG_\s+(\w+)\s*(M|m\d+M?)?\s*:\s*(\d+)\|(\d+)@([01])([+-])\s*"
                   r"\(\s*([^,\s]+)\s*,\s*([^)\s]+)\s*\)\s*\[[^\]]*\]\s*\"([^\"]*)\"")


def _dbc_id(tok: str) -> Tuple[int, bool]:
    v = int(tok, 0)
    if v & 0x80000000:
        return v & 0x1FFFFFFF, True
    return v, v > 0x7FF


def parse_dbc(path: str) -> Dict[Tuple[int, bool], Message]:
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("latin-1")
    except OSError as e:
        raise ToolError("cannot read DBC %s: %s" % (path, e.strerror or e))
    msgs: Dict[Tuple[int, bool], Message] = collections.OrderedDict()
    cur = None
    byraw: Dict[str, Message] = {}
    sigfloat = []
    vals = []
    for line in split_lines(text):
        s = line.strip()
        m = re.match(r"^BO_\s+(\S+)\s+(\w+)\s*:\s*(\d+)", s)
        if m:
            try:
                cid, ext = _dbc_id(m.group(1))
            except ValueError:
                cur = None
                continue
            cur = Message(cid, ext, m.group(2), int(m.group(3)))
            msgs[(cid, ext)] = cur
            byraw[str(int(m.group(1), 0))] = cur
            continue
        m = SG_RE.match(line)
        if m and cur is not None:
            mux = m.group(2)
            muxv = "M" if mux == "M" else (int(re.match(r"m(\d+)", mux).group(1)) if mux else None)
            try:
                cur.signals.append(Signal(m.group(1), int(m.group(3)), int(m.group(4)), m.group(5) == "1",
                                          m.group(6) == "-", float(m.group(7)), float(m.group(8)), m.group(9), muxv))
            except ValueError:
                pass
            continue
        if s.startswith("VAL_ "):
            vals.append(s)
        elif s.startswith("SIG_VALTYPE_"):
            sigfloat.append(s)
        elif s and not s.startswith(("SG_", "BO_")):
            cur = cur if line[:1] in " \t" else None
    for s in vals:
        m = re.match(r"^VAL_\s+(\S+)\s+(\w+)\s+(.*);\s*$", s)
        if m:
            try:
                msg = msgs.get(_dbc_id(m.group(1)))
            except ValueError:
                continue
            for sg in (msg.signals if msg else []):
                if sg.name == m.group(2):
                    sg.values = {int(a): b for a, b in re.findall(r'(-?\d+)\s+"([^"]*)"', m.group(3))}
    for s in sigfloat:
        m = re.match(r"^SIG_VALTYPE_\s+(\S+)\s+(\w+)\s*:\s*(\d)", s)
        if m:
            try:
                msg = msgs.get(_dbc_id(m.group(1)))
            except ValueError:
                continue
            for sg in (msg.signals if msg else []):
                if sg.name == m.group(2):
                    sg.float_kind = int(m.group(3))
    return msgs


def extract_raw(sig: Signal, data: bytes) -> Optional[int]:
    n = len(data) * 8
    if sig.intel:
        if sig.start + sig.length > n:
            return None
        v = (int.from_bytes(data, "little") >> sig.start) & ((1 << sig.length) - 1)
    else:
        byte, bit, v = sig.start // 8, sig.start % 8, 0
        for _ in range(sig.length):
            if byte >= len(data):
                return None
            v = (v << 1) | ((data[byte] >> bit) & 1)
            bit -= 1
            if bit < 0:
                bit, byte = 7, byte + 1
    return v


def decode_signal(sig: Signal, data: bytes) -> Optional[float]:
    v = extract_raw(sig, data)
    if v is None:
        return None
    if sig.float_kind and sig.length in (32, 64):
        raw = v.to_bytes(sig.length // 8, "little")
        x = struct.unpack("<f" if sig.length == 32 else "<d", raw)[0]
        return x * sig.factor + sig.offset
    if sig.signed and v >= 1 << (sig.length - 1):
        v -= 1 << sig.length
    return v * sig.factor + sig.offset


def decode_message(msg: Message, data: bytes, only: Optional[set] = None) -> Dict[str, Tuple[float, str]]:
    """name -> (physical value, label or '')."""
    out = {}
    muxsig = next((s for s in msg.signals if s.mux == "M"), None)
    muxval = None
    if muxsig is not None:
        raw = extract_raw(muxsig, data)
        if raw is not None:
            muxval = raw
    for s in msg.signals:
        if s.mux is not None and s.mux != "M" and s.mux != muxval:
            continue
        if only is not None and s.name.lower() not in only:
            continue
        v = decode_signal(s, data)
        if v is None:
            continue
        label = ""
        if s.values and float(v).is_integer() and s.factor == 1 and s.offset == 0:
            label = s.values.get(int(v), "")
        out[s.name] = (v, label)
    return out


def fmt_val(v: float) -> str:
    return "%.6g" % v


def cmd_decode(args):
    cap = filter_bus(load_capture(args.file, args.format), args.bus)
    msgs = parse_dbc(args.dbc)
    if not msgs:
        raise ToolError("no BO_ messages found in %s" % args.dbc)
    shift = 0
    if args.base is not None:
        shift = parse_int(args.base) - min(m.id for m in msgs.values())
    # A shifted ID above 0x7FF can only be 29-bit; --ext forces 29-bit for all (rusefiVerbose29b
    # sends the verbose block as 29-bit frames [fw: controllers/can/can_verbose.cpp:262]).
    table_ = {(m.id + shift, m.ext or args.ext or m.id + shift > 0x7FF): m for m in msgs.values()}
    idsel = {parse_int(x) for part in (args.id or []) for x in part.split(",") if x}
    sigsel = {x.lower() for part in (args.signal or []) for x in part.split(",") if x} or None
    stats: Dict[Tuple[str, str], dict] = collections.OrderedDict()
    series = []    # (t, Message, frame) per decoded frame, formatted only if shown
    seen_msgs = set()
    for f in cap.frames:
        m = table_.get((f.id, f.ext))
        if m is None or (idsel and f.id not in idsel) or f.rtr:
            continue
        seen_msgs.add(m.name)
        decoded = decode_message(m, f.data, sigsel)
        if args.rows and decoded:
            series.append((f.t, m, f))
        for name, (v, label) in decoded.items():
            st = stats.get((m.name, name))
            if st is None:
                st = stats[m.name, name] = {"count": 0, "min": v, "max": v, "sum": 0.0, "last": v, "label": "",
                                            "unit": next(s.unit for s in m.signals if s.name == name)}
            st["count"] += 1
            st["min"], st["max"] = min(st["min"], v), max(st["max"], v)
            st["sum"] += v
            st["last"], st["label"] = v, label
    lines = capture_note(cap, args.verbose)
    lines.append("DBC %s: %d messages%s; %d seen in capture; %d signals decoded" % (
        os.path.basename(args.dbc), len(msgs), " (ids shifted by %+d, base %s)" % (shift, args.base) if args.base else "",
        len(seen_msgs), len(stats)))
    if not stats:
        lines.append("nothing decoded: no capture ID matches the DBC (check --base / --bus / --ext)")
    if args.rows:
        rows = [((t, m.name), ["%s=%s%s" % (sn, fmt_val(v), "(%s)" % lab if lab else "")
                               for sn, (v, lab) in decode_message(m, f.data, sigsel).items()])
                for t, m, f in pick_even(series, args.rows)]
        lines.append("decoded series: %d frames, showing %d" % (len(series), len(rows)))
        for (t, mn), parts in rows:
            lines.append("%10s  %-24s %s" % ("-" if t is None else "%.4f" % t, mn, "  ".join(parts[:12])))
        jdata = [{"t": k[0], "message": k[1], "signals": p} for k, p in rows]
    else:
        items = [(k, v) for k, v in stats.items()]
        shown = items if args.all else items[:args.limit]
        rows = [[k[0], k[1], v["unit"], v["count"], fmt_val(v["min"]), fmt_val(v["max"]),
                 fmt_val(v["sum"] / v["count"]), fmt_val(v["last"]) + (" (%s)" % v["label"] if v["label"] else "")]
                for k, v in shown]
        lines.append(table(["message", "signal", "unit", "count", "min", "max", "mean", "last"], rows, right=(3, 4, 5, 6)))
        if len(items) > len(shown):
            lines.append("... %d more signals (use --limit N, --all, or --signal NAME)" % (len(items) - len(shown)))
        jdata = [{"message": k[0], "signal": k[1], **{a: b for a, b in v.items() if a != "sum"},
                  "mean": v["sum"] / v["count"]} for k, v in items]
    emit(args, {"dbc_messages": len(msgs), "id_shift": shift, "signals": jdata}, "\n".join(lines))


# ------------------------------------------------------------------ conflicts

DASH_NAMES = ["NONE", "FIAT", "VAG", "MAZDA RX8", "BMW E46", "W202", "BMW E90", "Haltech", "VAG MQB",
              "Nissan VQ35", "Genesis Coupe", "Honda K", "AiM", "MS Simplified Broadcast"]
VSS_NAMES = ["BMW_e46", "W202", "BMW E8x/E9x MK60e5", "Nissan 350", "Hyundai PB", "Honda Civic9"]
VSS_IDS = [[0x1F0], [0x200], [0x1A0], [0x284, 0x285], [0x1F1], [0x309]]
VERBOSE_PERIODS = [(10, 5), (20, 10), (50, 20), (100, 50), (200, 100), (250, 200), (500, 250), (1000, 500)]


def _haltech():
    d = {}
    for ids, per in (
        (["360", "361", "362:6", "3E5", "3EA", "3EB", "3EC", "3ED:2", "471:6"], 20),
        (["363:4", "368", "369", "36A:4", "36B", "36C", "36D", "36E", "36F:4", "370", "3E6", "3E7", "3E8",
          "3E9", "3EE", "3EF", "470", "472"], 50),
        (["371:4", "372", "373", "374", "375", "376"], 100),
        (["3E0", "3E1:6", "3E2:2", "3E3", "3E4"], 200)):
        for t in ids:
            a, _, b = t.partition(":")
            d[int(a, 16)] = (int(b or 8), per)
    return [(i, v[0], v[1]) for i, v in sorted(d.items())]


DASH_FRAMES = {
    "BMW E46": [(0x316, 8, 10), (0x329, 8, 10)],
    "FIAT": [(0x561, 8, 50)],
    "VAG": [(0x280, 8, 10), (0x288, 8, 10), (0x420, 8, 10), (0x3D0, 8, 10)],
    "MAZDA RX8": [(0x300, 8, 50), (0x201, 8, 50), (0x212, 8, 50), (0x420, 8, 50)],
    "W202": [(0x308, 8, 20), (0x608, 8, 100), (0x210, 8, 200), (0x310, 8, 200)],
    "BMW E90": [(0x130, 5, 50), (0x34F, 2, 50), (0x175, 3, 50), (0x1D0, 8, 50), (0x0D7, 2, 100), (0x19E, 8, 100),
                (0x0C0, 2, 100), (0x349, 5, 100), (0x1D2, 6, 100), (0x1A6, 8, 100), (0x39E, 8, None)],
    "Haltech": _haltech(),
    "VAG MQB": [(0x3C0, 4, 50), (0x107, 8, 50)],
    "Nissan VQ35": [(0x1F9, 8, 50), (0x551, 8, 50), (0x23D, 8, 50)],
    "Genesis Coupe": [(0x316, 8, 50), (0x329, 8, 50)],
    "Honda K": [(i, d, 20) for i, d in ((0x1DC, 4), (0x158, 8), (0x17C, 8), (0x166, 4), (0x039, 2), (0x18E, 3),
                                         (0x333, 8), (0x1A4, 8), (0x324, 8))],
    "AiM": [(0x5F0 + i, 8, 10) for i in range(8)],
    "MS Simplified Broadcast": [(0x5E8 + i, 8, 10) for i in range(5)],
}
QC_IDS = (0x770002, 0x77000C, 0x770011, 0x770012, 0x77000F)
BOOT_ID = 0x00010667


def _norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def _unq(v):
    if isinstance(v, str):
        return v.strip().strip('"').strip()
    return v


def enum_index(v, labels: List[str], keys: Optional[dict] = None) -> Optional[int]:
    v = _unq(v)
    if v is None or v == "":
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        pass
    n = _norm(v)
    for i, l in enumerate(labels):
        if _norm(l) == n:
            return i
    for i, l in enumerate(labels):
        if n and (n in _norm(l) or _norm(l) in n):
            return i
    for key, i in (keys or {}).items():
        if key in n:
            return i
    return None


def truthy(v) -> bool:
    v = _unq(v)
    if isinstance(v, (int, float)):
        return v != 0
    return str(v).strip().lower() in ("1", "yes", "true", "on", "enable", "enabled", "x")


class RSettings:
    def __init__(self):
        self.verbose = False
        self.base = 0x200
        self.v29 = False
        self.vbus = 0
        self.vperiod = 50
        self.dash = None
        self.aim_bus = 0
        self.wbo = []            # list of (kind, index)
        self.wbo_bus = 0
        self.aem_status = False
        self.egt = False
        self.ext_bcast = False
        self.obd = None          # None = unknown
        self.tsovercan = False
        self.msio = None
        self.vss = None          # index
        self.imu = False
        self.known = False
        self.from_flags = False
        self.extra_tx = []       # (id, ext, bus index or None, period_ms or None) from --tx-id
        self.missing = []        # msq settings needed but absent (nothing is invented)


def settings_from_msq(path: str) -> RSettings:
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import rusefi_msq  # lazily; sits next to this script
    except ImportError as e:
        raise ToolError("--msq needs rusefi_msq.py next to this script (%s)" % e)
    try:
        tune = rusefi_msq.load_msq(path)
    except rusefi_msq.FileError as e:
        raise ToolError(str(e))

    def g(name):
        c = tune.constants.get(name)
        return None if c is None else c.value

    s = RSettings()
    s.known = True
    s.verbose = truthy(g("enableVerboseCanTx") or 0)
    if s.verbose:
        need = ("canWriteEnabled", "verboseCanBaseAddress", "canSleepPeriodMs", "canBroadcastUseChannel")
        s.missing = [n for n in need if g(n) is None]
        if s.missing:
            s.verbose = False      # not invented: the tune lacks what is needed to predict the frames
        elif not truthy(g("canWriteEnabled")):
            s.verbose = False
    if g("verboseCanBaseAddress") is not None:
        try:
            s.base = int(float(_unq(g("verboseCanBaseAddress"))))
        except (TypeError, ValueError):
            pass
    s.v29 = "29" in str(g("rusefiVerbose29b")) or truthy(g("rusefiVerbose29b") or 0)
    s.vbus = enum_index(g("canBroadcastUseChannel"), ["Primary CAN", "Secondary CAN", "Third CAN"],
                        {"second": 1, "third": 2}) or 0
    try:
        s.vperiod = int(float(_unq(g("canSleepPeriodMs")))) if g("canSleepPeriodMs") is not None else 50
    except (TypeError, ValueError):
        pass
    di = enum_index(g("canNbcType"), DASH_NAMES)
    s.dash = DASH_NAMES[di] if di else None
    s.aim_bus = s.vbus
    s.aem_status = truthy(g("enableAemXSeries") or 0)
    wb = g("widebandOnSecondBus")
    s.wbo_bus = 1 if wb is not None and (truthy(wb) or "2" in str(wb)) and "CAN1" not in str(wb) else 0
    for n in ("canWbo1", "canWbo2"):
        t = _unq(g(n + "_type"))
        if t is None or not s.aem_status:
            continue
        tn = _norm(t)
        kind = "aem" if "aem" in tn or tn == "1" else ("rusefi" if "rusefi" in tn or tn == "0" else None)
        if kind:
            rid = _unq(g(n + ("_aemId" if kind == "aem" else "_reId")))
            idx = 0
            if rid is not None:
                m = re.search(r"ID(\d+)", str(rid))
                idx = int(m.group(1)) - 1 if m else (int(float(rid)) if re.match(r"^-?\d+(\.0*)?$", str(rid)) else 0)
            s.wbo.append((kind, idx))
    s.egt = truthy(g("enableAemXSeriesEgt") or 0)
    s.ext_bcast = truthy(g("enableExtendedCanBroadcast") or 0)
    s.obd = truthy(g("canReadEnabled")) if g("canReadEnabled") is not None else None
    if truthy(g("enableCanVss") or 0):
        s.vss = enum_index(g("canVssNbcType"), VSS_NAMES, {"e46": 0, "w202": 1, "mk60": 2, "e8x": 2, "350": 3,
                                                          "hyundai": 4, "civic": 5})
    s.imu = "mm5" in _norm(_unq(g("imuType")) or "")
    mi = _unq(g("msIoBox0_id"))
    if mi is not None:
        mm = re.search(r"0x([0-9A-Fa-f]+)", str(mi))
        if mm:
            s.msio = int(mm.group(1), 16)
        elif str(mi).strip().isdigit() and int(float(mi)) in (1, 2, 3):
            s.msio = (0x200, 0x220, 0x240)[int(float(mi)) - 1]
    return s


def settings_from_args(args) -> RSettings:
    s = settings_from_msq(args.msq) if args.msq else RSettings()
    cli = False
    if args.verbose_base is not None:
        s.verbose, s.base, cli = True, parse_int(args.verbose_base), True
    if args.verbose_ext:
        s.v29, cli = True, True
    if args.verbose_bus is not None:
        s.vbus, cli = args.verbose_bus, True
    if args.verbose_period is not None:
        s.vperiod, cli = args.verbose_period, True
    if args.dash:
        i = enum_index(args.dash, DASH_NAMES)
        if not i:
            raise ToolError("unknown --dash '%s' (choose: %s)" % (args.dash, ", ".join(DASH_NAMES[1:])))
        s.dash, cli = DASH_NAMES[i], True
    if args.wbo:
        s.wbo, cli = [], True
        for part in args.wbo.split(","):
            kind, _, idx = part.strip().lower().partition(":")
            if kind not in ("rusefi", "aem"):
                raise ToolError("--wbo items look like rusefi:0 or aem:0")
            s.wbo.append((kind, int(idx or 0)))
        s.aem_status = True
    if args.wbo_bus is not None:
        s.wbo_bus, cli = args.wbo_bus, True
    if args.egt:
        s.egt, cli = True, True
    if args.extended_broadcast:
        s.ext_bcast, cli = True, True
    if args.obd:
        s.obd, cli = True, True
    if args.tsovercan:
        s.tsovercan, cli = True, True
    if args.msiobox:
        s.msio, cli = (0x200, 0x220, 0x240)[args.msiobox - 1], True
    if args.vss is not None:
        s.vss, cli = enum_index(args.vss, VSS_NAMES, {"e46": 0, "w202": 1, "mk60": 2, "350": 3, "hyundai": 4,
                                                      "civic": 5}), True
    if args.imu:
        s.imu, cli = True, True
    for spec in args.tx_id or []:
        s.extra_tx.append(parse_tx_id(spec))
        cli = True
    s.known = s.known or cli
    s.from_flags = cli
    return s


def parse_tx_id(spec: str):
    """ID[:bus[:period_ms]] -> (id, ext, bus or None, period or None); IDs > 0x7FF or a trailing x are 29-bit."""
    parts = spec.split(":")
    raw = parts[0].strip().lower()
    force = raw.endswith("x")
    if force:
        raw = raw[:-1]
    try:
        cid = parse_int(raw)
        bus = int(parts[1]) if len(parts) > 1 and parts[1] != "" else None
        per = float(parts[2]) if len(parts) > 2 and parts[2] != "" else None
    except ValueError:
        raise ToolError("bad --tx-id '%s' (use ID[:bus[:period_ms]], e.g. 0x300:0:20 or 1F0000x)" % spec)
    if bus not in (None, 0, 1, 2) or (per is not None and per <= 0):
        raise ToolError("bad --tx-id '%s': bus must be 0/1/2 and period > 0" % spec)
    return cid, force or cid > 0x7FF, bus, per


def verbose_period(ms: int) -> int:
    for lim, per in VERBOSE_PERIODS:
        if ms < lim:
            return per
    return 1000


def rusefi_map(s: RSettings) -> List[dict]:
    """Rows: id, ext, role (TX/RX/TX+RX), feature, period_ms, dlc, bus (index or None=any), cond (listen needs setting)."""
    out = []

    def add(cid, ext, role, feat, per=None, dlc=8, bus=None, active=True, danger=None):
        out.append(dict(id=cid, ext=ext, role=role, feature=feat, period_ms=per, dlc=dlc, bus=bus,
                        active=active, danger=danger))
    if s.verbose:
        per = verbose_period(s.vperiod)
        for i in range(12):
            add(s.base + i, s.v29, "TX", "verbose broadcast (enableVerboseCanTx)", per, 1 if i == 11 else 8, s.vbus)
    for cid, ext, bus, per in s.extra_tx:
        add(cid, ext, "TX", "user --tx-id (Lua/other device)", per, 8, bus)
    if s.dash:
        for cid, dlc, per in DASH_FRAMES[s.dash]:
            add(cid, False, "TX", "dash preset " + s.dash, per, dlc, s.aim_bus if s.dash == "AiM" else 0)
    if s.aem_status:
        add(0x0EF50000, True, "TX", "wideband ECU status (enableAemXSeries)", 50, 2, s.wbo_bus)
    if s.ext_bcast:
        for cid in (0x770000, 0x770001, 0x770006, 0x770013, 0x770014):
            add(cid, True, "TX", "board state broadcast", 100, 8, 0)
        for cid in (0x770003, 0x770004, 0x770008, 0x770017):
            add(cid, True, "TX", "board state broadcast", 250, 8, 0)
    if s.obd is not False:
        add(0x7E8, False, "TX", "OBD-II response (on request only)", None, 8, None, s.obd is True or not s.known)
        add(0x7DF, False, "RX-listen", "OBD-II request", None, 8, None, s.obd is True or not s.known)
        add(0x7E0, False, "RX-listen", "UDS request (some builds)", None, 8, None, s.obd is True or not s.known)
    add(0x710, False, "RX-listen", "TunerStudio-over-CAN request", None, 8, 0, s.tsovercan or not s.known)
    add(0x720, False, "TX", "TunerStudio-over-CAN response (on request)", None, 8, 0, s.tsovercan or not s.known)
    for kind, idx in (s.wbo if s.known else [("rusefi", i) for i in range(16)] + [("aem", i) for i in range(16)]):
        if kind == "rusefi":
            base = 0x190 + 2 * idx if idx < 8 else 0x1A0 + 2 * (idx - 8)
            for k in (0, 1):
                add(base + k, False, "RX-listen", "rusEFI wideband #%d" % (idx + 1), None, 8, s.wbo_bus, s.known)
        else:
            add(0x180 + idx, True, "RX-listen", "AEM X-series wideband id%d" % idx, None, 8, s.wbo_bus, s.known)
    add(0x727573, True, "RX-listen", "wideband bootloader ack", None, 8, None, True)
    for cid in range(0x000A0305, 0x000A030B):
        add(cid, True, "RX-listen", "AEM/rusEFI CAN EGT", None, 8, None, s.egt or not s.known)
    for i, ids in enumerate(VSS_IDS):
        if s.vss == i or not s.known:
            for cid in ids:
                add(cid, False, "RX-listen", "CAN VSS " + VSS_NAMES[i], None, 8, None, s.vss == i)
    if s.imu or not s.known:
        for cid in (0x174, 0x178, 0x17C):
            add(cid, False, "RX-listen", "IMU MM5.10", None, 8, None, s.imu)
    if s.msio is not None:
        for k in range(16):
            add(s.msio + k, False, "TX+RX", "MS IO-box block 0x%X" % s.msio, None, 8, 0, True)
    for cid in QC_IDS:
        add(cid, True, "RX-listen", "bench/QC control (acts when byte0==0x66)", None, 8, None, True, "qc")
    add(BOOT_ID, True, "RX-listen", "OpenBLT bootloader entry (FF 00)", None, 2, 0, True, "boot")
    return out


def cmd_conflicts(args):
    cap = filter_bus(load_capture(args.file, args.format), args.bus)
    s = settings_from_args(args)
    rmap = rusefi_map(s)
    seen: Dict[Tuple[int, bool], dict] = {}
    for f in cap.frames:
        e = seen.setdefault((f.id, f.ext), {"count": 0, "buses": set(), "qc": 0, "boot": 0})
        e["count"] += 1
        e["buses"].add(f.bus or "-")
        if f.data[:1] == b"\x66":
            e["qc"] += 1
    cap_as = args.capture_as
    rows, jrows = [], []
    for r in rmap:
        e = seen.get((r["id"], r["ext"]))
        verdict = ""
        if r["role"] == "TX" and r["active"]:
            if e:
                same = cap_as is None or r["bus"] is None or r["bus"] == cap_as
                verdict = "CONFLICT" if same else "other bus (no conflict)"
                if r["period_ms"] is None and same:
                    verdict = "CONFLICT (on-request ID)"
        if r["role"] in ("RX-listen", "TX+RX") and e:
            verdict = ("LISTEN-HIT" if r["active"] else "listen-hit (feature off)") if r["role"] == "RX-listen" else \
                ("CONFLICT (IO-box block)" if (cap_as is None or cap_as == 0) else "other bus (no conflict)")
            if r["danger"] == "qc":
                verdict = "DANGER (byte0=0x66 seen: ECU enters QC mode)" if e["qc"] else "LISTEN-HIT (byte0 != 0x66: ignored)"
            elif r["danger"] == "boot":
                verdict = "DANGER (ECU jumps to bootloader)"
            elif r["role"] == "RX-listen" and not r["active"]:
                verdict = "listen-hit (feature off)"
        if r["role"] == "RX-listen" and not e:
            if not r["active"] and not r["danger"]:
                continue
            if not verdict and not args.all:
                continue
        if not e and r["role"] == "TX+RX" and not args.all:
            continue
        jr = dict(r, in_capture=bool(e), capture_count=e["count"] if e else 0,
                  capture_buses=sorted(e["buses"]) if e else [], verdict=verdict or "ok")
        jrows.append(jr)
        rows.append([idstr(r["id"], r["ext"]), "X" if r["ext"] else "", r["role"], r["feature"],
                     "-" if r["period_ms"] is None else "%d" % r["period_ms"],
                     "-" if r["bus"] is None else "can%d" % r["bus"],
                     ("%d on %s" % (e["count"], ",".join(sorted(e["buses"])))) if e else "no", verdict or "ok"])
    lines = capture_note(cap, args.verbose)
    if s.missing:
        lines.append("note: verbose broadcast is on in the .msq but %s missing there; nothing assumed, "
                     "pass --verbose-base/--verbose-period/--verbose-bus to check it" % ", ".join(s.missing))
    lines.append("rusEFI settings: %s" % ("from %s%s" % (args.msq or "CLI flags", " + flags" if args.msq and s.from_flags else "")
                                         if s.known else "none given (listen IDs shown as potential; pass --msq or flags)"))
    lines.append("")
    shown = jrows if args.all else jrows[:args.limit]
    lines.append(table(["id(hex)", "ext", "role", "feature", "period_ms", "rE bus", "in capture", "verdict"],
                       rows[:len(shown)]))
    if len(jrows) > len(shown):
        lines.append("... %d more rows (use --limit N or --all)" % (len(jrows) - len(shown)))
    tx = [r for r in rmap if r["role"] == "TX" and r["period_ms"]]
    fps = sum(1000.0 / r["period_ms"] for r in tx)
    bits_ps = sum(1000.0 / r["period_ms"] * frame_bits(r["ext"], r["dlc"]) for r in tx)
    rates = [cap.bitrate] if cap.bitrate else list(COMMON_BITRATES)
    lines.append("")
    lines.append("predicted rusEFI periodic TX: %d IDs, %.1f frames/s, +%s bus load (%s)" % (
        len(tx), fps, "  ".join("%.1f%% @%dk" % (100 * bits_ps / b, b // 1000) for b in rates), BUS_LOAD_FORMULA))
    if s.dash == "Haltech":
        lines.append("note: Haltech dashes run at 1 Mbit/s")
    lines.append("note: Lua scripts can transmit/receive any ID; this check cannot see Lua. "
                 "On-request replies (OBD 0x7E8, TS 0x720) are not counted in load.")
    if cap_as is None:
        lines.append("note: capture bus vs rusEFI bus unknown (--capture-as N sets rusEFI bus index 0/1/2); "
                     "same-ID frames are reported as CONFLICT")
    emit(args, {"settings_known": s.known, "tx_frames_per_s": fps, "tx_bits_per_s": bits_ps,
                "rows": jrows if args.all else shown}, "\n".join(lines))


# ------------------------------------------------------------------ find

def read_series(path: str, column: str, tcol: Optional[str], rate: Optional[float]):
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8-sig", "replace")
    except OSError as e:
        raise ToolError("cannot read %s: %s" % (path, e.strerror or e))
    lines = [l for l in split_lines(text) if l.strip()]
    best = None
    for delim in ("\t", ";", ","):
        rows = list(csv.reader(lines[:2000], delimiter=delim))
        for ri, r in enumerate(rows):
            names = [c.strip().strip('"').lower() for c in r]
            if column.lower() in names:
                best = (delim, ri, names)
                break
        if best:
            break
    if not best:
        raise ToolError("column '%s' not found in %s" % (column, path))
    delim, hi, names = best
    ci = names.index(column.lower())
    ti = None
    if tcol:
        if tcol.lower() not in names:
            raise ToolError("time column '%s' not found (columns: %s)" % (tcol, ", ".join(names[:12])))
        ti = names.index(tcol.lower())
    elif "time" in names:
        ti = names.index("time")
    if ti is None and not rate:
        raise ToolError("series has no time column; pass --time-column NAME or --rate SAMPLES_PER_SECOND")
    ts, vs = [], []
    for r in csv.reader(lines[hi + 1:], delimiter=delim):
        try:
            v = float(r[ci])
            t = float(r[ti]) if ti is not None else len(vs) / rate
        except (ValueError, IndexError):
            continue        # units row, blank, text
        ts.append(t)
        vs.append(v)
    if len(vs) < 10:
        raise ToolError("series has only %d numeric rows" % len(vs))
    t0 = ts[0]
    return [t - t0 for t in ts], vs, ti is not None


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 1e-12 or syy <= 1e-12:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy), sxy / sxx, my - sxy / sxx * mx


def candidates(maxd: int):
    for width in (1, 2):
        for pos in range(0, maxd - width + 1):
            for big in ((True,) if width == 1 else (False, True)):
                for signed in (False, True):
                    yield pos, width, big, signed


def cmd_find(args):
    cap = filter_bus(load_capture(args.file, args.format), args.bus)
    if cap.inventory or not cap.has_time:
        raise ToolError("find needs a frame stream with timestamps")
    st, sv, _ = read_series(args.series, args.column, args.time_column, args.rate)
    groups: Dict[tuple, List[Frame]] = {}
    for f in cap.frames:
        if not f.rtr:
            groups.setdefault((f.id, f.ext), []).append(f)
    groups = {k: v for k, v in groups.items() if len(v) >= 10 and len({f.data for f in v}) > 1}
    gt = {k: [f.t for f in v] for k, v in groups.items()}
    if args.offset_search:
        if args.lag_step <= 0:
            raise ToolError("--lag-step must be greater than 0")
        lags = [round(-args.lag_range + i * args.lag_step, 6) for i in range(int(2 * args.lag_range / args.lag_step) + 1)]
        step = max(1, len(st) // 250)
    else:
        lags, step = [args.lag], 1
    idx_s = list(range(0, len(st), step))
    results = []
    for k, frames in groups.items():
        maxd = max(f.dlc for f in frames)
        aligned = []     # per lag: (series index, frame index), shared by every candidate field
        for lag in lags:
            pairs = ((i, bisect.bisect_right(gt[k], st[i] + lag) - 1) for i in idx_s)
            aligned.append((lag, [(i, j) for i, j in pairs if j >= 0]))
        for pos, width, big, signed in candidates(maxd):
            best = None
            vals_cache = {}
            for lag, pairs in aligned:
                xs, ys = [], []
                for i, j in pairs:
                    if j not in vals_cache:
                        d = frames[j].data[pos:pos + width]
                        vals_cache[j] = decode_int(d, big, signed) if len(d) == width else None
                    v = vals_cache[j]
                    if v is not None:
                        xs.append(v)
                        ys.append(sv[i])
                if len(xs) < 10:
                    continue
                p = pearson(xs, ys)
                if p and (best is None or abs(p[0]) > abs(best[0])):
                    best = (p[0], p[1], p[2], lag, len(xs))
            if best:
                results.append([k, pos, width, big, signed, best])
    if args.offset_search and results:     # refine top candidates at full resolution on their best lag
        results.sort(key=lambda r: -abs(r[5][0]))
        for r in results[:max(args.top * 3, 30)]:
            k, pos, width, big, signed, b = r
            xs, ys = [], []
            for i in range(len(st)):
                j = bisect.bisect_right(gt[k], st[i] + b[3]) - 1
                d = groups[k][j].data[pos:pos + width] if j >= 0 else b""
                if len(d) == width:
                    xs.append(decode_int(d, big, signed))
                    ys.append(sv[i])
            p = pearson(xs, ys) if len(xs) >= 10 else None
            if p:
                r[5] = (p[0], p[1], p[2], b[3], len(xs))
    results.sort(key=lambda r: -abs(r[5][0]))
    results = results[:args.top]
    lines = capture_note(cap, args.verbose)
    lines.append("series %s column '%s': %d samples over %.1f s; capture %.1f s; lag %s s %s" % (
        os.path.basename(args.series), args.column, len(sv), st[-1], cap.duration() or 0,
        ("searched %+.1f..%+.1f step %.2f" % (-args.lag_range, args.lag_range, args.lag_step)) if args.offset_search
        else "fixed %.2f" % args.lag, ASSUMED))
    lines.append("candidates: ID x byte-range(1-2 bytes) x endianness x signedness; value = raw*scale + offset; "
                 "lag = capture_time - series_time. Correlation is not proof: confirm on the vehicle %s" % ASSUMED)
    rows = []
    for k, pos, width, big, signed, b in results:
        rows.append([idstr(*k), "b%d" % pos if width == 1 else "b%d-b%d" % (pos, pos + width - 1),
                     "BE" if big and width > 1 else ("LE" if width > 1 else "-"), "s" if signed else "u",
                     "%+.4f" % b[0], "%.6g" % b[1], "%.6g" % b[2], "%+.1f" % b[3], b[4]])
    lines.append(table(["id", "bytes", "order", "sign", "r", "scale", "offset", "lag_s", "n"], rows, right=(4, 5, 6, 7, 8)))
    if not rows:
        lines.append("no candidate had enough varying samples to correlate")
    emit(args, {"assumed": True, "results": [
        {"id": k[0], "ext": k[1], "pos": pos, "width": width, "big_endian": big, "signed": signed,
         "r": b[0], "scale": b[1], "offset": b[2], "lag_s": b[3], "n": b[4]} for k, pos, width, big, signed, b in results]},
        "\n".join(lines))


# ------------------------------------------------------------------ signals

SIG_SCORE_FRAMES = 8000   # frames per ID used for scoring


def field_candidates(frames: List[Frame]):
    """Yield (pos, width, big, values list, times list) for 8-bit and 16-bit unsigned fields."""
    maxd = max(f.dlc for f in frames)
    for pos in range(maxd):
        for width, big in ((1, True), (2, True), (2, False)):
            if pos + width > maxd:
                continue
            vs, ts = [], []
            for f in frames:
                if len(f.data) >= pos + width:
                    vs.append(int.from_bytes(f.data[pos:pos + width], "big" if big else "little"))
                    ts.append(f.t)
            if len(vs) >= 30:
                yield pos, width, big, vs, ts


def score_field(vs: List[int], width: int) -> Optional[dict]:
    lo, hi = min(vs), max(vs)
    distinct = len(set(vs))
    if hi == lo or distinct < 8:
        return None
    d = [abs(b - a) for a, b in zip(vs, vs[1:])]
    nz = sorted(x for x in d if x)
    if len(nz) < 5:
        return None
    mod = 1 << (8 * width)
    steps = collections.Counter((b - a) % mod for a, b in zip(vs, vs[1:]) if b != a)
    if steps and steps.most_common(1)[0][1] >= 0.7 * len(nz):
        return None             # counter: constant step modulo wrap
    smooth = nz[len(nz) // 2] / float(hi - lo)
    if smooth > 0.1:
        return None
    return {"min": lo, "max": hi, "first": vs[0], "last": vs[-1], "distinct": distinct, "smooth": smooth,
            "rank": math.log2(distinct) * (1.0 - min(1.0, smooth * 10))}


def aligned_bonus(pos: int, width: int, big: bool) -> float:
    """Prior: 16-bit fields start on even byte offsets, big-endian slightly more common in OEM frames."""
    return (0.6 if pos % 2 == 0 else 0.0) + (0.05 if big else 0.0) if width == 2 else 0.0


def offset_hint(vs: List[int]) -> Optional[int]:
    lo = min(vs)
    r = int(round(lo / 1000.0)) * 1000
    if r >= 1000 and abs(lo - r) <= 0.05 * r and max(vs) > lo:
        return r
    return None


def sample_grid(series: List[Tuple[list, list]], n: int = 1500):
    t0 = max(t[0] for _, t in series)
    t1 = min(t[-1] for _, t in series)
    if t1 - t0 < 1.0:
        return None
    grid = [t0 + (t1 - t0) * i / (n - 1) for i in range(n)]
    out = []
    for vs, ts in series:
        out.append([vs[max(0, bisect.bisect_right(ts, g) - 1)] for g in grid])
    return out


def fname(c: dict) -> str:
    b = "b%d" % c["pos"] if c["width"] == 1 else "b%d-b%d" % (c["pos"], c["pos"] + 1)
    return "%s %s%s" % (idstr(c["id"], c["ext"]), b, "" if c["width"] == 1 else (" BE" if c["big"] else " LE"))


def cmd_signals(args):
    cap = filter_bus(load_capture(args.file, args.format), args.bus)
    if cap.inventory or not cap.has_time:
        raise ToolError("signals needs a frame stream with timestamps")
    want = parse_int(args.id) if args.id else None
    groups: Dict[Tuple[int, bool], List[Frame]] = {}
    for f in cap.frames:
        if not f.rtr and (want is None or f.id == want):
            groups.setdefault((f.id, f.ext), []).append(f)
    if not groups:
        raise ToolError("no frames for ID 0x%X in capture" % (want or 0))
    chosen = []
    for (cid, ext), fr in sorted(groups.items()):
        fr = fr[:SIG_SCORE_FRAMES]
        if len(fr) < 30:
            continue
        cands = []
        for pos, width, big, vs, ts in field_candidates(fr):
            sc = score_field(vs, width)
            if sc:
                sc["rank"] += aligned_bonus(pos, width, big)
                sc.update(id=cid, ext=ext, pos=pos, width=width, big=big, vs=vs, ts=ts, hint=offset_hint(vs))
                cands.append(sc)
        used = set()      # best-ranked non-overlapping fields per ID (one endianness per byte range)
        for c in sorted(cands, key=lambda c: -c["rank"]):
            span = set(range(c["pos"], c["pos"] + c["width"]))
            if span & used:
                continue
            used |= span
            chosen.append(c)
    chosen.sort(key=lambda c: -c["rank"])
    top = chosen[:args.top]
    lines = capture_note(cap, args.verbose)
    lines.append("candidate smooth physical fields %s: per ID, unsigned 8/16-bit, many distinct values, small "
                 "step/range, not constant, not a counter; scored on first %d frames of each ID" % (ASSUMED, SIG_SCORE_FRAMES))
    rows = []
    for c in top:
        hint = ("offset ~%d?" % c["hint"]) if c["hint"] else ""
        rows.append([idstr(c["id"], c["ext"]), "b%d" % c["pos"] if c["width"] == 1 else "b%d-b%d" % (c["pos"], c["pos"] + 1),
                     "-" if c["width"] == 1 else ("BE" if c["big"] else "LE"), c["min"], c["max"], c["first"], c["last"],
                     c["distinct"], "%.4f" % c["smooth"], "%.1f" % c["rank"], hint])
    lines.append(table(["id", "bytes", "order", "min", "max", "first", "last", "distinct", "smooth", "rank", "hint"],
                       rows, right=(3, 4, 5, 6, 7, 8, 9)))
    lines.append("smooth = median non-zero |step| / range (lower = smoother); rank = log2(distinct)*(1-10*smooth) + 0.6 if a 16-bit field starts on an even byte (alignment prior)")
    if len(chosen) > len(top):
        lines.append("... %d more candidate fields (use --top N)" % (len(chosen) - len(top)))
    # groups of 4+ similar fields in one ID (wheel speeds)
    grp = []
    by = collections.defaultdict(list)
    for c in chosen:
        by[(c["id"], c["ext"], c["width"], c["big"])].append(c)
    for k, cs in by.items():
        if len(cs) >= 4:
            cs = sorted(cs, key=lambda c: -c["rank"])[:8]
            mx = [c["max"] for c in cs]
            if max(mx) <= 1.25 * min(mx):
                off = [c["hint"] for c in cs if c["hint"]]
                grp.append({"id": k[0], "ext": k[1], "fields": [fname(c) for c in sorted(cs, key=lambda c: c["pos"])],
                            "offset_hint": max(set(off), key=off.count) if len(off) >= len(cs) // 2 + 1 else None})
    if grp:
        lines.append("")
        lines.append("groups of 4+ similar fields in one ID (wheel-speed-like) %s:" % ASSUMED)
        for g in grp:
            lines.append("  %s: %d fields (%s)%s" % (idstr(g["id"], g["ext"]), len(g["fields"]),
                         ", ".join(f.split(" ", 1)[1] for f in g["fields"]),
                         "; common offset ~%d? (value-offset = physical, check at standstill)" % g["offset_hint"]
                         if g["offset_hint"] else ""))
    # cross-signal relations among the top candidates
    pairs = []
    seen_pairs = set()
    members = {fname(c): ("grp", g["id"], g["ext"]) for g in grp for c in chosen
               if fname(c) in g["fields"]}

    def gkey(c):
        return members.get(fname(c), ("fld", fname(c)))
    pool = chosen[:20]
    grid = sample_grid([(c["vs"], c["ts"]) for c in pool]) if len(pool) >= 2 else None
    if grid:
        for i in range(len(pool)):
            for j in range(i + 1, len(pool)):
                a, b = pool[i], pool[j]
                ga, gb = gkey(a), gkey(b)
                if ga == gb and ga[0] == "grp":
                    continue        # wheel-speed-like group members: described in the group section
                if (ga, gb) in seen_pairs or (gb, ga) in seen_pairs:
                    continue
                seen_pairs.add((ga, gb))
                p = pearson(grid[i], grid[j])
                if not p or abs(p[0]) < 0.8:
                    continue
                lo, rg = b["min"], b["max"] - b["min"]
                ratios = sorted(x / y for x, y in zip(grid[i], grid[j]) if y and y - lo > 0.05 * rg)
                if not ratios:
                    continue
                ratio = ratios[len(ratios) // 2]
                pairs.append({"a": fname(a), "b": fname(b), "r": p[0], "ratio_a_over_b": ratio,
                              "note": "near-duplicate" if abs(ratio - 1) < 0.02 and abs(p[0]) > 0.99 else ""})
        pairs.sort(key=lambda x: -abs(x["r"]))
    lines.append("")
    lines.append("correlated pairs among top %d candidates (nearest previous frame, |r| >= 0.8) %s; "
                 "ratio = median a/b where b is above 5%% of its range (rpm/speed -> gear, 1.00 -> duplicate):" % (len(pool), ASSUMED))
    shown = pairs if args.all else pairs[:12]
    lines.append(table(["a", "b", "r", "ratio a/b", "note"],
                       [[x["a"], x["b"], "%+.3f" % x["r"], "%.4g" % x["ratio_a_over_b"], x["note"]] for x in shown],
                       right=(2, 3)) if shown else "  none")
    if len(pairs) > len(shown):
        lines.append("... %d more pairs (use --all)" % (len(pairs) - len(shown)))
    emit(args, {"assumed": True, "fields": [{k: v for k, v in c.items() if k not in ("vs", "ts")} for c in top],
                "groups": grp, "pairs": shown}, "\n".join(lines))


# ------------------------------------------------------------------ CLI

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="rusefi_can.py", description=DESCRIPTION,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", metavar="{summary,compare,watch,decode,conflicts,find,signals}")
    sub.required = True

    def common(p, files=True):
        if files:
            p.add_argument("file", help="capture file (format auto-detected)")
        p.add_argument("--format", choices=sorted(PARSERS), help="force input format instead of auto-detect")
        p.add_argument("--bus", help="only frames on this bus name as shown in the 'bus' column (e.g. can0, 1)")
        p.add_argument("--json", action="store_true", help="machine-readable JSON output")
        p.add_argument("--verbose", action="store_true", help="also show the first 3 unparsed lines")

    def lim(p, n=40):
        p.add_argument("--limit", type=int, default=n, help="max rows shown (default %(default)s)")
        p.add_argument("--all", action="store_true", help="show everything (can be very long)")

    R = argparse.RawDescriptionHelpFormatter
    p = sub.add_parser("summary", formatter_class=R, help="per-ID inventory with rates, changing bytes, counter/checksum guesses",
                       description="""Per (bus, id) table, sorted by ID.
Columns: bus; id(hex; ext=X means 29-bit); count; per_ms = median period; jit_ms = stdev of period;
Hz = rate; dlc = set of lengths seen; chg_bytes = one char per byte, X varies / . constant;
distinct/byte = distinct values per byte; notes = counter guess ('cnt b6lo 0-15': low nibble of
byte 6 increments by 1 mod 16 in >=90%% of consecutive frames) or checksum guess ('chk last=sum8'
= last/first byte equals that function of the other bytes in >=95%% of frames: sum8, xor8,
crc8-j1850, crc8-autosar, honda nibble variants). All guesses are [assumed] and use the first
2000 frames per ID. Totals: frames, duration, frames/s and estimated bus load per bus for
125k/250k/500k/1M, bitrate if declared in the header (else only a lower bound from the minimum
inter-frame gap).""")
    common(p)
    lim(p)
    p.set_defaults(fn=cmd_summary)

    p = sub.add_parser("compare", formatter_class=R, help="diff 2+ captures (e.g. brake off vs on) to find a signal",
                       description="""Compare captures of different states. Lists IDs present in only some files,
then byte positions whose value sets differ, ranked by separation: sep = min over file pairs of the
total-variation distance between the byte value distributions (1.00 = no shared values = cleanest
state indicator; ties broken by fewer distinct values). 'typical' = most common value per file in
file order. Rows 'bN.bitK' show single bits that are ~constant but opposite between files
(fraction difference >= 0.9). Also lists IDs whose rate changes by more than 20%%.""")
    p.add_argument("files", nargs="+", help="two or more capture files")
    p.add_argument("--labels", help="comma list of names for the files, same order")
    p.add_argument("--format", choices=sorted(PARSERS))
    p.add_argument("--bus")
    p.add_argument("--json", action="store_true")
    p.add_argument("--verbose", action="store_true")
    lim(p, 25)
    p.set_defaults(fn=cmd_compare)

    p = sub.add_parser("watch", formatter_class=R, help="show one ID's bytes over time (changes only by default)",
                       description="""Print time and bytes for one ID. Columns: # = frame index of that ID, t_s,
bus, dlc, b<N> = byte N hex (0-based), value = optional decoded integer. Default shows only rows where
the selected bytes changed; --all shows every frame. Output is capped at --max-rows (evenly spaced
over the rows, first and last kept) with a note of how many were skipped.
Decode: with --bytes A-B and any of --be/--le/--signed/--scale/--offset, value = int(bytes) * scale + offset
(big-endian unless --le).""")
    common(p)
    p.add_argument("--id", required=True, help="hex CAN ID, e.g. 0x1F9 or 1F9")
    p.add_argument("--ext", action="store_true", help="select the 29-bit ID if both widths exist")
    p.add_argument("--bytes", help="byte range, 0-based inclusive, e.g. 2-3 (default all)")
    p.add_argument("--every", type=int, help="keep every Nth row")
    p.add_argument("--max-rows", type=int, default=60, help="row cap (default %(default)s)")
    p.add_argument("--all", action="store_true", help="every frame, not only changes")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--be", action="store_true", help="decode big-endian (default)")
    g.add_argument("--le", action="store_true", help="decode little-endian")
    p.add_argument("--signed", action="store_true", help="two's complement")
    p.add_argument("--scale", type=float)
    p.add_argument("--offset", type=float)
    p.set_defaults(fn=cmd_watch)

    p = sub.add_parser("decode", formatter_class=R, help="decode signals with a DBC file",
                       description="""Decode a capture with a DBC. Supports BO_/SG_ (Intel @1, Motorola @0 with the
DBC start bit = MSB convention, signed '-', factor/offset), multiplexing (M / mN), float SIG_VALTYPE_,
VAL_ labels, 29-bit IDs (bit 31 stripped). Default output: per signal count/min/max/mean/last (+label) and unit.
--rows N prints up to N decoded frames as 'time message sig=value ...' (evenly spaced).
--base shifts all DBC IDs so the lowest DBC ID becomes BASE (rusEFI verbose DBC has a configurable base).
--ext matches every DBC message as 29-bit; shifted IDs above 0x7FF are always 29-bit.""")
    common(p)
    p.add_argument("--dbc", required=True, help="DBC file")
    p.add_argument("--id", action="append", help="hex ID filter (repeatable or comma list)")
    p.add_argument("--signal", action="append", help="signal name filter (repeatable or comma list)")
    p.add_argument("--stats", action="store_true", help="per-signal statistics (default)")
    p.add_argument("--rows", type=int, help="print decoded time series, at most N frames")
    p.add_argument("--base", help="hex: shift DBC IDs so the lowest becomes this (e.g. 0x300)")
    p.add_argument("--ext", action="store_true",
                   help="match DBC messages against 29-bit frames (rusEFI verbose with rusefiVerbose29b)")
    lim(p, 60)
    p.set_defaults(fn=cmd_decode)

    p = sub.add_parser("conflicts", formatter_class=R, help="check capture IDs against what rusEFI transmits/reacts to",
                       description="""Compare IDs in a capture with the rusEFI CAN map (firmware commit 57e686f) for the
given settings. Settings: --msq tune.msq (labels or indexes) and/or flags below.
Columns: id, ext (X=29-bit), role (TX = rusEFI sends, RX-listen = rusEFI reacts, TX+RX = IO-box block),
feature, period_ms (- = on request), rE bus (can0=CAN1, can1=CAN2; - = any), in capture (count and bus).
Verdicts: CONFLICT = another node already sends an ID rusEFI would transmit (same bus or bus unknown;
set --capture-as to the rusEFI bus index the capture was taken on); LISTEN-HIT = capture has an ID rusEFI
acts on; DANGER = bench/QC IDs 0x770002/77000C/770011/770012/77000F with data byte0 0x66 (ECU enters QC
mode / runs bench commands) or OpenBLT bootloader entry 0x00010667 (engine stops). Prints predicted
rusEFI periodic TX frames/s and added bus load. Lua scripts are invisible to this check.""")
    common(p)
    lim(p, 60)
    p.add_argument("--msq", help="tune .msq file to read CAN settings from")
    p.add_argument("--capture-as", type=int, choices=(0, 1, 2), help="rusEFI bus index (0=CAN1) the capture was taken on")
    p.add_argument("--verbose-base", help="hex verboseCanBaseAddress (enables verbose broadcast), e.g. 0x200")
    p.add_argument("--verbose-ext", action="store_true", help="rusefiVerbose29b: verbose IDs are 29-bit")
    p.add_argument("--verbose-bus", type=int, choices=(0, 1, 2), help="canBroadcastUseChannel 0/1/2")
    p.add_argument("--verbose-period", type=int, help="canSleepPeriodMs (default 50)")
    p.add_argument("--dash", help="canNbcType label, e.g. 'BMW E46', Haltech, AiM")
    p.add_argument("--wbo", help="wideband RX list, e.g. rusefi:0,rusefi:1 or aem:0")
    p.add_argument("--wbo-bus", type=int, choices=(0, 1), help="wideband bus index (0=CAN1)")
    p.add_argument("--egt", action="store_true", help="enableAemXSeriesEgt")
    p.add_argument("--extended-broadcast", action="store_true", help="enableExtendedCanBroadcast")
    p.add_argument("--obd", action="store_true", help="CAN read enabled (OBD-II)")
    p.add_argument("--tsovercan", action="store_true", help="TunerStudio over CAN")
    p.add_argument("--msiobox", type=int, choices=(1, 2, 3), help="MS IO-box ID1/ID2/ID3 (0x200/0x220/0x240)")
    p.add_argument("--vss", help="CAN VSS type label (e46, W202, MK60, Nissan 350, Hyundai, Civic9)")
    p.add_argument("--imu", action="store_true", help="IMU MM5.10")
    p.add_argument("--tx-id", action="append", metavar="ID[:bus[:period_ms]]",
                   help="extra frame planned in Lua or by another device, checked like rusEFI TX (repeatable). "
                        "ID hex; bus = rusEFI index 0/1/2; IDs > 0x7FF or a trailing 'x' (1F0000x) are 29-bit; "
                        "a period adds it to the predicted load")
    p.set_defaults(fn=cmd_conflicts)

    p = sub.add_parser("signals", formatter_class=R, help="list likely smooth physical signals with no reference series",
                       description="""Per ID, look at every unsigned 8-bit field and 16-bit field (big- and little-endian,
byte offsets 0-6) and keep those that look like smooth physical signals: >= 8 distinct values, not
constant, not a counter (constant step modulo wrap), small steps relative to range. Columns: id; bytes;
order BE/LE; min/max/first/last raw value; distinct values; smooth = median non-zero |step| / range
(lower = smoother); rank = log2(distinct)*(1-10*smooth) plus a small prior for even-aligned 16-bit fields; hint 'offset ~N?' when the minimum sits near a
round thousand (e.g. wheel speeds with +10000 offset). Overlapping fields of one ID keep only the
best-ranked one. Then: groups of 4+ similar fields in one ID (wheel speeds) and, for the top 20
candidates aligned in time (nearest previous frame), pairs with |r| >= 0.8 and their median ratio a/b
(rpm/speed ratio = gear; 1.00 = duplicated signal). Everything is [assumed]; raw values only, scale
them yourself or use 'find' with a logged channel.""")
    common(p)
    p.add_argument("--id", help="hex ID: only this ID")
    p.add_argument("--top", type=int, default=15, help="fields shown (default %(default)s)")
    p.add_argument("--all", action="store_true", help="show all correlated pairs")
    p.set_defaults(fn=cmd_signals)

    p = sub.add_parser("find", formatter_class=R, help="find which ID/bytes correlate with a logged channel (e.g. RPM)",
                       description="""Correlate a known series from a TunerStudio/rusEFI CSV/.msl log (tab, ';' or
comma separated; the header row is the first row containing --column; non-numeric rows such as units
are skipped) with every ID x 1-2 byte range x endianness x signedness in the capture. Candidate values
are resampled to the series times (nearest previous frame). Both start at 0 unless --lag S is given
(lag = capture_time - series_time); --offset-search scans +-5 s (--lag-range/--lag-step) on a thinned
series, then refines the best at full resolution. Output: Pearson r, fit value = raw*scale + offset,
lag, n samples. [assumed]: correlation is a lead, not proof. Needs a time column or --rate.""")
    common(p)
    p.add_argument("--series", required=True, help="CSV/MSL log file with the reference channel")
    p.add_argument("--column", required=True, help="channel name, e.g. RPM")
    p.add_argument("--time-column", help="time column name (default: 'Time' if present), seconds")
    p.add_argument("--rate", type=float, help="samples/s when the log has no time column")
    p.add_argument("--lag", type=float, default=0.0, help="fixed lag seconds (default 0)")
    p.add_argument("--offset-search", action="store_true", help="search the lag that maximises correlation")
    p.add_argument("--lag-range", type=float, default=5.0, help="+- seconds for --offset-search (default 5)")
    p.add_argument("--lag-step", type=float, default=0.1, help="step seconds (default 0.1)")
    p.add_argument("--top", type=int, default=10, help="rows to show (default 10)")
    p.set_defaults(fn=cmd_find)
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        args.fn(args)
        sys.stdout.flush()
        return 0
    except ToolError as e:
        print("rusefi_can: error: %s" % e, file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError, MemoryError) as e:
        print("rusefi_can: error: could not process input (%s: %s)" % (type(e).__name__, e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
