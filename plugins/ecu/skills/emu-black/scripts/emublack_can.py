#!/usr/bin/env python3
"""CAN and serial settings of EMU Black V3 / V2 and EMU Classic projects, the standard EMU CAN stream.

Subcommands
  project   FILE            everything CAN and serial in a project (.emub3, .emub, .emu): bit rate,
                            terminator, EMU stream enable and base ID, dashboard / OEM stream, serial
                            protocol, imports (PMU analogs, CAN analog, CAN switches, keypads, switch
                            board, EGT / lambda / wheel speed modules, DSG, DBW CAN control), with the
                            vendor's display names and option texts. The user defined CAN stream is one
                            opaque table: reported as present / all zero, non-zero bytes in hex, not read
  conflicts FILE            CAN IDs the project's settings imply that collide (EMU stream range, module
                            IDs named in option texts, keypad / switch board IDs, OEM stream IDs, ID
                            settings). User defined frames are not read, so they are not checked
  plan      --pmu --adu ... CAN IDs each device claims, collisions and bit rates for a build with no project
                            yet (devices as options; IDs and rates from the references, sources printed)
  decode    [ID#DATA ...]   decode frames of the standard EMU stream: ID#DATA arguments, or --file with
                            candump lines, candump -L lines or CSV (time, id, data); --file - reads stdin
  dbc       -o FILE         write a DBC of the standard stream (output must not exist unless --force)

--client DIR is a client program folder holding XML/Project (V3, V2 or Classic client; repeat for
several, or set EMUBLACK_CLIENT). project and conflicts need it for display names and option texts.
decode and dbc need no project: --line V3|V2|Classic and --base-id select the frame set.

Stream layout facts (V3 help CANSerial, hardware manual p10-14, V2 and Classic help emuCANStream): 11-bit
IDs, little endian, base+0 to base+7 (Classic: seven frames, each ID set alone). Where the sources
disagree, decode keeps the choice of references/can-stream.md and prints a note.

Exit codes: 0 ok, 1 conflicts found (conflicts) or nothing decoded (decode), 2 bad input (also an
encrypted project), 3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emublack_defs as ed  # noqa: E402

die = ed.die
MAX_INPUT = 256 * 1024 * 1024
CAN_MENUS = ("CAN, Serial", "Ext. port")      # top menu items: V3 and V2 / Classic
NAME_RX = re.compile(r"^can[A-Z]|CAN|Can[A-Z0-9]")
TEXT_RX = re.compile(r"CAN|0x[0-9A-Fa-f]{3,}")
HEX_RX = re.compile(r"0x([0-9A-Fa-f]{3,8})")


def hexid(v: int, ext: bool = False) -> str:
    return f"0x{v:08X}" if ext else f"0x{v:03X}"


def num(v: float) -> str:
    if v == int(v):
        return str(int(v))
    if abs(v) >= 1000:
        return f"{v:.1f}"
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def parse_id(text: str) -> int:
    t = str(text).strip().lower()
    try:
        if t.startswith("0x"):
            return int(t, 16)
        if t.endswith("h"):
            return int(t[:-1], 16)
        return int(t, 10)
    except ValueError:
        die(f"CAN ID '{text}': write 0x600, 600h or decimal 1536")
    return 0


# --------------------------------------------------------------------------- the standard stream

# One signal of a frame. byte = byte offset, bits = width (8, 16, or 4 for DSG Mode), kind "num",
# "flags" (bit table `table`) or "enum" (value table `table`). lo / hi = the range the sources print.
@dataclass(frozen=True)
class Sig:
    name: str
    byte: int
    bits: int
    signed: bool
    factor: float
    unit: str
    lo: float = 0.0
    hi: float = 0.0
    kind: str = "num"
    table: str = ""
    note: str = ""


def N(name, byte, size, sign, factor, unit, lo, hi, note=""):
    return Sig(name, byte, size * 8, sign == "S", factor, unit, lo, hi, "num", "", note)


AIN = 5 / 1024   # 0.0048828125 V per count [pdf: manual-black p10] [help: CANSerial#CANSerial]

# Every row below is checked against the V3 help (CANSerial, the tables under "EMU stream base ID+n") and
# the hardware manual EMU_BLACK_manual p10-11: same bytes, types, factors and ranges in both.
# Frame order is base+0 .. base+7.
V3_FRAMES: List[List[Sig]] = [
    [N("RPM", 0, 2, "U", 1, "RPM", 0, 16000), N("TPS", 2, 1, "U", 0.5, "%", 0, 100),
     N("IAT", 3, 1, "S", 1, "C", -40, 127), N("MAP", 4, 2, "U", 1, "kPa", 0, 600),
     N("Injector PW", 6, 2, "U", 1 / 62, "ms", 0, 50)],
    [N("AIN #1", 0, 2, "U", AIN, "V", 0, 5), N("AIN #2", 2, 2, "U", AIN, "V", 0, 5),
     N("AIN #3", 4, 2, "U", AIN, "V", 0, 5), N("AIN #4", 6, 2, "U", AIN, "V", 0, 5)],
    [N("VSPD", 0, 2, "U", 1, "km/h", 0, 400), N("BARO", 2, 1, "U", 1, "kPa", 50, 130),
     N("Oil Temperature", 3, 1, "U", 1, "C", 0, 160), N("Oil Pressure", 4, 1, "U", 1 / 16, "bar", 0, 12),
     N("Fuel Pressure", 5, 1, "U", 1 / 16, "bar", 0, 12), N("CLT", 6, 2, "S", 1, "C", -40, 250)],
    [N("Ignition Angle", 0, 1, "S", 0.5, "deg", -60, 60), N("Dwell Time", 1, 1, "U", 0.05, "ms", 0, 10),
     N("Lambda", 2, 1, "U", 1 / 128, "lambda", 0, 2), N("Lambda Correction", 3, 1, "U", 0.5, "%", 75, 125),
     N("EGT1", 4, 2, "U", 1, "C", 0, 1100), N("EGT2", 6, 2, "U", 1, "C", 0, 1100)],
    [N("Gear", 0, 1, "U", 1, "", 0, 7), N("ECU Temperature", 1, 1, "S", 1, "C", -40, 120),
     N("Battery Voltage", 2, 2, "U", 0.027, "V", 0, 20),
     Sig("Error Flag", 4, 16, False, 1, "", kind="flags", table="ERR"),
     Sig("FLAGS 1", 6, 8, False, 1, "", kind="flags", table="FLAGS1"),
     N("Ethanol Content", 7, 1, "U", 1, "%", 0, 100)],
    [N("DBW Position", 0, 1, "U", 0.5, "%", 0, 100), N("DBW Target", 1, 1, "U", 0.5, "%", 0, 100),
     N("TC DRPM RAW", 2, 2, "S", 1, "", 0, 1000, "typed 16-bit S but printed range 0-1000"),
     N("TC DRPM", 4, 2, "U", 1, "", 0, 400), N("TC Torque Reduction", 6, 1, "U", 1, "%", 0, 100),
     N("PIT Limiter Torque Reduction", 7, 1, "U", 1, "%", 0, 100)],
    [N("AIN #5", 0, 2, "U", AIN, "V", 0, 5), N("AIN #6", 2, 2, "U", AIN, "V", 0, 5),
     Sig("OUTFLAGS1", 4, 8, False, 1, "", kind="flags", table="OUT1"),
     Sig("OUTFLAGS2", 5, 8, False, 1, "", kind="flags", table="OUT2"),
     Sig("OUTFLAGS3", 6, 8, False, 1, "", kind="flags", table="OUT3"),
     Sig("OUTFLAGS4", 7, 8, False, 1, "", kind="flags", table="OUT4")],
    [N("Boost Target", 0, 2, "U", 1, "kPa", 0, 600), N("PWM#1 DC", 2, 1, "U", 1, "%", 0, 100),
     Sig("DSG Mode", 3, 4, False, 1, "", kind="enum", table="DSG",
         note="4 bits in byte 3; which nibble is not documented, the low one is read"),
     N("Lambda Target", 4, 1, "U", 0.01, "lambda", 0, 1, "printed range 0-1, the byte can hold up to 2.55"),
     N("PWM#2 DC", 5, 1, "U", 1, "%", 0, 100), N("Fuel Used", 6, 2, "U", 0.01, "liter", 0, 255)],
]

ERR_BITS = ["ERR_CLT", "ERR_IAT", "ERR_MAP", "ERR_WBO", "ERR_EGT1", "ERR_EGT2", "ERR_ALARM", "KNOCKING",
            "FFSENSOR", "ERR_DBW", "ERR_FPR"]
FLAGS1_BITS = ["GEARCUT", "ALS", "LC", "IDLE", "TABLE SET", "TC INTERVENTION", "PIT LIMITER", "BRAKE SWITCH"]
OUT_BITS = {
    "OUT1": ["PO1", "PO2", "PO3", "PO4", "PO5", "VPO1", "VPO2", "VPO3"],
    "OUT2": [f"CANSW{i}" for i in range(1, 9)],
    "OUT3": ["SW1", "SW2", "SW3", "MUXSW1", "MUXSW2", "MUXSW3", "LC MAP SET", "ALS MAP SET"],
    "OUT4": ["FPS", "CF", "ACCLUTCH", "ACFAN", "NITROUS", "STARTER_REQ", "BOOST MAP SET", ""],
}
DSG_MODES = {2: "P", 3: "R", 4: "N", 5: "D", 6: "S", 7: "M", 15: "fault"}
# Classic (1.227) help: bits it names. Others are not documented for Classic.
CLASSIC_BITS = {
    "ERR": ERR_BITS[:10],                                               # [help1: emuCANStream.html] bits 0-9
    "FLAGS1": FLAGS1_BITS[:4] + [""] * 4,                               # bits 0-3
    "OUT1": ["PO1", "PO2", "PO3", "", "", "VPO1", "VPO2", ""],
    "OUT2": OUT_BITS["OUT2"],
    "OUT3": ["", "", "", "MUXSW1", "MUXSW2", "MUXSW3", "", ""],
    "OUT4": OUT_BITS["OUT4"][:5] + ["", "", ""],
}
V3_BITS = {"ERR": ERR_BITS, "FLAGS1": FLAGS1_BITS, **OUT_BITS}
# FLAGS1 bit 7: in the manual [pdf: manual-black p12] and the V2 help [help2: emuCANStream.html], not in the V3
# help [help: CANSerial#CANSerial] (references/can-stream.md section 7). Kept on V3; decode and dbc say so.
BRAKE_NOTE = "listed by the hardware manual and the V2 help, not by the V3 help"


def bit_tables(line: str) -> Dict[str, List[str]]:
    return CLASSIC_BITS if line == "Classic" else V3_BITS


def frames_for(line: str) -> Tuple[List[List[Sig]], List[Tuple[Optional[set], str]]]:
    """(frames, notes) for a firmware line. V2 has the layout of V3 (V2 help emuCANStream.html);
    Classic differs in the places listed in references/can-stream.md and re-checked in its help."""
    frames = [list(f) for f in V3_FRAMES]
    notes: List[Tuple[Optional[set], str]] = [
        ({7}, "Lambda Target factor 0.01 as printed; the V2 help prints '0.01%/bit'"),
        ({5}, "TC DRPM RAW is typed signed with a printed range of 0-1000"),
        ({3}, "ignition angle sign: no source states it; positive is read as advance (the ADU note calls the "
              "channel 'Ignition advance')"),
        (None, "rates: V2 help 20 Hz for all frames; V3 sources give none; DLC is not stated, 8 data bytes are "
               "assumed"),
    ]
    if line == "V3":
        notes.append(({4}, f"FLAGS1 bit 7 BRAKE SWITCH: {BRAKE_NOTE}; kept"))
        notes.append(({6}, "V3 has no parametric or virtual outputs (12 functions instead): what OUTFLAGS1 carries "
                           "is not documented [pdf: migration p12]; the help names the bits PO1-PO5 and VPO1-VPO3"))
    if line == "V2":
        notes.append(({6}, "V2 help: OUTFLAGS3 bit 0 is named SW1 but described as 'MUX switch #1 state'"))
    if line == "Classic":
        frames = frames[:7]
        f0, f2, f4, f6 = frames[0], frames[2], frames[4], frames[6]
        frames[0] = [replace(s, hi=400) if s.name == "MAP" else s for s in f0]
        frames[2] = [replace(s, factor=0.03125, hi=7) if s.name == "Fuel Pressure" else s for s in f2]
        frames[4] = [replace(s, signed=False, note="Classic help types it Unsigned with printed range -40-120")
                     if s.name == "ECU Temperature" else s for s in f4]
        frames[6] = [s for s in f6 if not s.name.startswith("AIN")]
        notes = [(tag, n) for tag, n in notes if not n.startswith("rates:")]
        notes += [
            (None, "rates (Classic help): frames 0x600 to 0x604 at 10 Hz, 0x605 and base+6 at 20 Hz [help1: "
                   "emuCANStream.html]; DLC is not stated, 8 data bytes are assumed"),
            (None, "Classic: seven frames (no base+7); each ID is set alone in decimal, --base-id gives "
                   "consecutive IDs"),
            ({0}, "Classic: MAP range 0-400 kPa [help1: emuCANStream.html]"),
            ({2}, "Classic: Fuel Pressure 1/32 bar (0.03125), V2/V3 1/16 [help1: emuCANStream.html]"),
            ({4}, "Classic: ECU Temperature unsigned although its printed range starts at -40; FLAGS1 documents "
                  "bits 0-3 only (its frame table also names byte 6 'GEARCUT, 8 bits, Bool'); table set was added "
                  "in 1.226 and its bit is not documented"),
            ({6}, "Classic: base+6 bytes 0-3 are empty (no AIN #5 / #6)"),
        ]
    return frames, notes


def check_base(base: int, count: int) -> None:
    if base < 0 or base + count - 1 > 0x7FF:
        die(f"base ID {hexid(base)}: the stream uses {count} consecutive 11-bit IDs, the last would be "
            f"{hexid(base + count - 1)} (above 0x7FF)")


@dataclass
class Decoded:
    name: str
    raw: Optional[int]
    value: Optional[float]
    unit: str
    text: str = ""
    note: str = ""


def decode_frame(sigs: Sequence[Sig], data: bytes, bits: Dict[str, List[str]]) -> List[Decoded]:
    out = []
    for s in sigs:
        size = max(s.bits // 8, 1)
        if s.byte + size > len(data):
            out.append(Decoded(s.name, None, None, s.unit, note=(f"byte {s.byte}" if size == 1 else f"bytes {s.byte}-{s.byte + size - 1}") + " not in the data"))
            continue
        raw = int.from_bytes(data[s.byte:s.byte + size], "little")
        if s.kind == "enum":
            low, high = raw & 0x0F, raw >> 4
            text = DSG_MODES.get(low, "not defined")
            note = f"high nibble {high} also set; nibble position not documented" if high else ""
            out.append(Decoded(s.name, low, float(low), s.unit, text, note))
            continue
        if s.kind == "flags":
            names = bits.get(s.table, [])
            set_names, unknown = [], []
            for i in range(s.bits):
                if raw >> i & 1:
                    label = names[i] if i < len(names) and names[i] else ""
                    (set_names if label else unknown).append(label or f"bit {i}")
            text = ", ".join(set_names + [f"{u} (not documented)" for u in unknown]) or "none set"
            out.append(Decoded(s.name, raw, float(raw), "", text))
            continue
        if s.signed and raw >> (s.bits - 1) & 1:
            raw -= 1 << s.bits
        value = raw * s.factor
        note = ""
        if s.hi > s.lo and not (s.lo - 1e-9 <= value <= s.hi + 1e-9):
            note = f"outside the printed range {num(s.lo)}..{num(s.hi)}"
        out.append(Decoded(s.name, raw, value, s.unit, "", note))
    return out


# --------------------------------------------------------------------------- frame input


@dataclass
class Frame:
    time: str
    can_id: int
    ext: bool
    data: bytes
    source: str


CANDUMP_L = re.compile(r"^\((?P<t>[\d.]+)\)\s+\S+\s+(?P<id>[0-9A-Fa-f]+)#(?P<d>[0-9A-Fa-f.]*)\s*$")
CANDUMP_N = re.compile(r"^\s*(?:\((?P<t>[\d.]+)\)\s+)?\S+\s+(?P<id>[0-9A-Fa-f]{3,8})\s+\[(?P<n>\d+)\]\s*"
                       r"(?P<d>(?:[0-9A-Fa-f]{2}\s*)*)$")
ID_DATA = re.compile(r"^(?P<id>[0-9A-Fa-f]{1,8})#(?P<d>[0-9A-Fa-f.]*)$")


def hex_bytes(text: str, where: str) -> bytes:
    t = re.sub(r"[\s.:,;_-]|0x", "", text, flags=re.IGNORECASE) if text else ""
    if len(t) % 2 or not re.fullmatch(r"[0-9a-fA-F]*", t):
        die(f"{where}: data '{text}' is not whole hex bytes")
    data = bytes.fromhex(t)
    if len(data) > 8:
        die(f"{where}: {len(data)} data bytes; a classic CAN frame has at most 8")
    return data


def frame_of(can_id: str, text: str, time: str, where: str, id_digits_ext: bool) -> Frame:
    value = int(can_id, 16)
    ext = value > 0x7FF or (id_digits_ext and len(can_id) == 8)
    return Frame(time, value, ext, hex_bytes(text, where), where)


def parse_line(line: str, where: str) -> Optional[Frame]:
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    m = CANDUMP_L.match(s)
    if m:
        return frame_of(m["id"], m["d"], m["t"], where, True)
    m = CANDUMP_N.match(line)
    if m:
        return frame_of(m["id"], m["d"] or "", m["t"] or "", where, True)
    m = ID_DATA.match(s)
    if m:
        return frame_of(m["id"], m["d"], "", where, True)
    parts = [p.strip() for p in re.split(r"[,;\t]", s)]
    if len(parts) >= 3:
        tid = parts[1].lower().removeprefix("0x").removesuffix("h")
        if re.fullmatch(r"[0-9a-f]{1,8}", tid):
            return frame_of(tid, " ".join(parts[2:]), parts[0], where, False)
    return None


def read_frames(args) -> List[Frame]:
    frames: List[Frame] = []
    bad: List[str] = []
    for i, tok in enumerate(args.frames or [], 1):
        f = parse_line(tok, f"argument {i}")
        if f is None:
            die(f"argument {i}: '{tok}' is not ID#DATA (hex, e.g. 600#80 0C 5A 28 00 00 00 00 is written "
                f"600#800C5A2800000000)")
        frames.append(f)
    if args.file:
        try:
            if args.file == "-":
                text = sys.stdin.read(MAX_INPUT + 1)
                if len(text) > MAX_INPUT:
                    die(f"{args.file}: larger than {MAX_INPUT // 2**20} MB")
            else:
                p = Path(args.file).expanduser()
                if p.stat().st_size > MAX_INPUT:
                    die(f"{args.file}: larger than {MAX_INPUT // 2**20} MB")
                text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            die(f"{args.file}: {e.strerror or e}")
        for n, line in enumerate(text.splitlines(), 1):
            where = f"{args.file} line {n}"
            try:
                f = parse_line(line, where)
            except ed.ToolError:      # one bad line must not lose the rest of a capture
                f = None
            if f is not None:
                frames.append(f)
            elif line.strip() and not line.strip().startswith("#") and not re.match(r"\s*\W*(time|id)\b", line, re.I):
                bad.append(f"line {n}: {line.strip()[:60]}")
    if not frames:
        die("no frames: give ID#DATA arguments or --file FILE (candump, candump -L or CSV time,id,data; "
            "IDs in hex)" + (f"; first unreadable {bad[0]}" if bad else ""))
    args._skipped = bad
    return frames


# --------------------------------------------------------------------------- decode


def stream_ids(line: str, base: int) -> Tuple[List[List[Sig]], List[Tuple[Optional[set], str]]]:
    frames, notes = frames_for(line)
    check_base(base, len(frames))
    return frames, notes


def cmd_decode(args) -> int:
    base = parse_id(args.base_id)
    frames, notes = stream_ids(args.line, base)
    tables = bit_tables(args.line)
    found = read_frames(args)
    rows, other = [], {}
    for f in found:
        k = f.can_id - base
        if f.ext or not 0 <= k < len(frames):
            other[(f.can_id, f.ext)] = other.get((f.can_id, f.ext), 0) + 1
            continue
        sigs = decode_frame(frames[k], f.data, tables)
        rows.append({"time": f.time, "id": f.can_id, "frame": f"base+{k}", "data": f.data.hex(),
                     "signals": [vars(d) for d in sigs]})
    lines = [f"{args.line} stream, base ID {hexid(base)}: {len(rows)} of {len(found)} frame(s) decoded"]
    for r in rows:
        parts = []
        for d in r["signals"]:
            if d["note"] and d["raw"] is None:
                parts.append(f"{d['name']}: ({d['note']})")
            elif d["text"]:
                parts.append(f"{d['name']} {d['text']}" + (f" [{d['note']}]" if d["note"] else ""))
            else:
                unit = f" {d['unit']}" if d["unit"] else ""
                parts.append(f"{d['name']} {num(d['value'])}{unit}" + (f" [{d['note']}]" if d["note"] else ""))
        stamp = f"{r['time']} " if r["time"] else ""
        lines.append(f"{stamp}{hexid(r['id'])} {r['frame']} {r['data'] or '(no data)'}: " + "; ".join(parts))
    if other:
        lines.append("not part of the stream (counted, not decoded): " + ", ".join(
            f"{hexid(i, e)} x{n}" for (i, e), n in sorted(other.items())))
    if args._skipped:
        lines.append(f"{len(args._skipped)} line(s) not read, first: {args._skipped[0]}")
    seen = {int(r["frame"].split("+")[1]) for r in rows}
    notes = [t for tag, t in notes if tag is None or tag & seen]
    lines += [f"note: {n}" for n in notes]
    emit(args, {"line": args.line, "base_id": base, "frames": rows,
                "other_ids": [{"id": i, "extended": e, "count": n} for (i, e), n in sorted(other.items())],
                "notes": notes}, lines)
    return 0 if rows else 1


# --------------------------------------------------------------------------- DBC


def dbc_name(text: str, used: set) -> str:
    n = re.sub(r"[^A-Za-z0-9_]+", "_", text).strip("_") or "SIG"
    if n[0].isdigit():
        n = "S_" + n
    n, k = n[:32], 2
    base = n
    while n in used:
        n = f"{base[:29]}_{k}"
        k += 1
    used.add(n)
    return n


def build_dbc(line: str, base: int) -> str:
    frames, notes = stream_ids(line, base)
    tables = bit_tables(line)
    out = ['VERSION ""', "", "NS_ :", "", "BS_:", "", "BU_: EMU", ""]
    comments, values = [], []
    used: set = set()
    for k, sigs in enumerate(frames):
        mid = base + k
        out.append(f"BO_ {mid} EMU_{mid:X}: 8 EMU")
        for s in sigs:
            start = s.byte * 8
            if s.kind == "flags":
                for i, label in enumerate(tables.get(s.table, [])[:s.bits]):
                    if label:
                        bit = dbc_name(label, used)
                        out.append(f" SG_ {bit} : {start + i}|1@1+ (1,0) [0|1] \"\" Vector__XXX")
                        if line == "V3" and s.table == "FLAGS1" and label == "BRAKE SWITCH":
                            comments.append(f'CM_ SG_ {mid} {bit} "{BRAKE_NOTE}";')
                continue
            name = dbc_name(s.name, used)
            if s.kind == "enum":
                out.append(f" SG_ {name} : {start}|4@1+ (1,0) [0|15] \"\" Vector__XXX")
                comments.append(f'CM_ SG_ {mid} {name} "{s.note}";')
                values.append(f"VAL_ {mid} {name} " + " ".join(f'{v} "{t}"' for v, t in sorted(DSG_MODES.items()))
                              + " ;")
                continue
            lo, hi = (s.lo, s.hi) if s.hi > s.lo else (0, 0)
            out.append(f" SG_ {name} : {start}|{s.bits}@1{'-' if s.signed else '+'} ({format(s.factor, '.10g')},0) "
                       f"[{num(lo)}|{num(hi)}] \"{s.unit}\" Vector__XXX")
            if s.note:
                comments.append(f'CM_ SG_ {mid} {name} "{s.note}";')
    out.append("")
    out += comments + [""] + values
    out.append(f'CM_ "EMU {line} stream, base ID {hexid(base)}, Intel byte order, 11-bit IDs, written by emublack_can.py. '
               f'DLC 8 is assumed (no source states it)";')
    return "\n".join(out) + "\n"


def cmd_dbc(args) -> int:
    base = parse_id(args.base_id)
    text = build_dbc(args.line, base)
    if not args.output:
        sys.stdout.write(text)
        return 0
    path = Path(args.output).expanduser()
    if path.is_dir():
        die(f"{path}: is a folder")
    if not args.force:
        with open(path, "x", encoding="utf-8", newline="\n") as f:       # FileExistsError: never overwrites
            f.write(text)
    else:
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".dbc-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            mask = os.umask(0)
            os.umask(mask)
            os.chmod(tmp, path.stat().st_mode & 0o777 if path.exists() else 0o666 & ~mask)   # mkstemp made it 0600
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    n = len(frames_for(args.line)[0])
    print(f"wrote {path}: {n} messages, IDs {hexid(base)}-{hexid(base + n - 1)}, {args.line} stream")
    return 0


# --------------------------------------------------------------------------- project reading


class Ctx:
    """A project with its definition and the rule states."""

    def __init__(self, file_arg: str, clients: Sequence[Path]):
        self.p = ed.open_project(file_arg)
        self.defs, self.notes = ed.defs_for(clients, self.p)
        if self.defs is None:
            die("needs --client DIR (or EMUBLACK_CLIENT): display names and option texts come from the client")
        self.states = self.defs.rule_states(self.p.values())

    @property
    def line(self) -> str:
        return self.p.line or self.defs.line

    def raw(self, name: str) -> Optional[int]:
        return self.p.raw(name)

    def option(self, name: str) -> Optional[str]:
        s, v = self.defs.symbol(name), self.p.raw(name)
        if s is None or v is None or not s.paramlist_name:
            return None
        return self.defs.option_text(s, v)

    def shown(self, name: str) -> str:
        v = self.p.variables.get(name)
        s = self.defs.symbol(name)
        if v is None:
            d = ""
            if s is not None and s.default_values():
                d = f"; definition default {s.text_of(s.default_values()[0])}"
            return f"not in the file{d}"
        n = ed.integer(v.value)
        if s is None or n is None:
            return repr(v.value)
        return self.defs.value_text(s, n) + (f" (file value {n})" if s.radix == 16 and not s.paramlist_name else "")

    def menu_of(self, name: str) -> str:
        return self.defs.menu_path(name)

    def in_can_menu(self, name: str) -> bool:
        return any(r.path and r.path[0].startswith(CAN_MENUS) for r in self.defs.refs_of(name))

    def label(self, name: str) -> str:
        refs = self.defs.refs_of(name)
        return refs[0].name if refs else name

    def state(self, name: str) -> str:
        st = self.states.get(name)
        return f"  ({st[0]}: {st[1].split(' -> ')[0]})" if st else ""


def stream_summary(ctx: Ctx) -> List[str]:
    out = []
    base = ctx.raw("canFrame600")
    on = ctx.raw("canBusSendEMUDataOverCAN")
    if ctx.line == "Classic":
        ids = [ctx.raw(f"canFrame{600 + i}") for i in range(7)]
        text = ", ".join(hexid(i) if i is not None else "?" for i in ids)
        dev = ctx.option("extPortDeviceID")
        out.append(f"EMU stream: {'ON' if on else 'off'}; seven frame IDs (decimal fields): {text}; extension port "
                   f"Device = {dev}" + ("" if dev == "CAN-Bus" else " (CAN needs 'CAN-Bus' there)"))
    elif base is not None:
        out.append(f"EMU stream: {'ON' if on else 'off'}; base ID {hexid(base)}, frames {hexid(base)}-{hexid(base + 7)}"
                   + ("; range runs past 0x7FF" if base + 7 > 0x7FF else ""))
    for label, name in (("bit rate", "canBusSpeed"), ("terminator", "canBusTerminator"), ("terminator", "canBusTermination"),
                        ("dashboard / OEM stream", "canBusDashType"), ("serial device", "extPortDeviceID"),
                        ("EMU classic serial compatibility", "emuClassicSerialCompatibility"),
                        ("BTCAN module", "sendEcumasterDataToBTModule"), ("OBD2", "canOBD2Support"),
                        ("Bosch ABS", "canBoschABS"), ("PMU analogs import", "pmuAnalogImport"),
                        ("switch board", "csbEnable"), ("switch board type", "csbType"),
                        ("CAN keypad", "spEnable"), ("PMU keyboard", "pmuKeyboardEnable"),
                        ("DBW CAN control", "enableDBWCANControl"), ("DBW CAN ID", "dbwCANControlID"),
                        ("EWG CAN ID", "ewgCANControlID")):
        if name in ctx.p.variables:
            out.append(f"{label}: {ctx.shown(name)}")
    return out


def can_menu_groups(ctx: Ctx) -> List[Tuple[str, List[str]]]:
    """[(menu path, [variable names])] of the CAN menu items in definition order; the key names a group."""
    groups: Dict[str, List[str]] = {}
    for var, refs in ctx.defs.refs.items():
        for r in refs:
            if r.path and r.path[0].startswith(CAN_MENUS) and r.tag == "param":
                lst = groups.setdefault(" / ".join(r.path), [])
                if var not in lst:
                    lst.append(var)
    return list(groups.items())


def elsewhere(ctx: Ctx) -> Tuple[List[str], List[str]]:
    """(names, selected options): variables outside the CAN menu named after CAN, and variables whose
    selected option text mentions CAN or a hex ID."""
    by_name, by_text = [], []
    for name, v in ctx.p.variables.items():
        if ctx.in_can_menu(name) or ctx.defs.symbol(name) is None or not ctx.menu_of(name):
            continue
        if NAME_RX.search(name):
            by_name.append(name)
            continue
        t = ctx.option(name)
        if t and TEXT_RX.search(t):
            by_text.append(name)
    return by_name, by_text


def user_stream_lines(ctx: Ctx) -> List[str]:
    t = ctx.p.tables.get("userCANStream")
    if t is None:
        return ["user defined CAN stream: no userCANStream table in this project"
                + (" (Classic has none)" if ctx.line == "Classic" else "")]
    vals = [v & 0xFF for v in t.values]
    nz = [(i, v) for i, v in enumerate(vals) if v]
    head = f"user defined CAN stream (userCANStream, {len(vals)} bytes, layout not documented, not interpreted): "
    if not nz:
        return [head + "present, all zero"]
    cells = [f"{i}:{v:02X}" for i, v in nz]
    lines = [head + f"present, {len(nz)} non-zero byte(s) as offset:value"]
    lines += ["  " + " ".join(cells[i:i + 12]) for i in range(0, len(cells), 12)]
    return lines


def project_data(ctx: Ctx) -> Tuple[dict, List[str]]:
    d = ctx.defs
    lines = [f"{ctx.p.label()}: {ctx.line} (by {ctx.p.line_from}), version {ctx.p.version or '-'}, "
             f"definition {d.path.name}"]
    lines += [f"note: {n}" for n in ctx.notes]
    summary = stream_summary(ctx)
    lines += ["summary:"] + [f"  {s}" for s in summary]
    data: dict = {"file": ctx.p.label(), "line": ctx.line, "version": ctx.p.version, "definition": d.path.name,
                  "summary": summary, "menu": [], "elsewhere": []}
    for path, names in can_menu_groups(ctx):
        lines.append(f"{path}:")
        for n in names:
            lines.append(f"  {ctx.label(n)} [{n}] = {ctx.shown(n)}{ctx.state(n)}")
            data["menu"].append({"path": path, "name": ctx.label(n), "variable": n, "value": ctx.shown(n)})
    by_name, by_text = elsewhere(ctx)
    lines.append("CAN-related settings elsewhere in the menu tree (by name):")
    lines += [f"  {ctx.menu_of(n)} [{n}] = {ctx.shown(n)}{ctx.state(n)}" for n in by_name] or ["  none"]
    lines.append("settings whose selected option reads from CAN or names a CAN ID:")
    lines += [f"  {ctx.menu_of(n)} [{n}] = {ctx.shown(n)}{ctx.state(n)}" for n in by_text] or ["  none"]
    for n in by_name + by_text:
        data["elsewhere"].append({"path": ctx.menu_of(n), "variable": n, "value": ctx.shown(n)})
    us = user_stream_lines(ctx)
    lines += us
    data["user_can_stream"] = us
    return data, lines


def cmd_project(args) -> int:
    ctx = Ctx(args.file, ed.clients_of(args, "display names and option texts"))
    data, lines = project_data(ctx)
    emit(args, data, lines)
    return 0


# --------------------------------------------------------------------------- conflicts

# OEM stream transmit IDs by the option text of canBusDashType. Source for every entry: the V3 help,
# Resources/Help/EN/CANSerial.xml, item CANsetup, heading of the stream and its "Transmited IDs" line,
# checked against the V3 option texts in the paramlist canBUSDash. Entries are (IDs, extended 29-bit).
OEM_STREAMS: Dict[str, Tuple[Tuple[int, ...], bool]] = {
    "AEM": ((0x01F0A000, 0x01F0A003, 0x01F0A004), True),                        # help heading AEM
    "Alfa Romeo GT V6 937/947": ((0x361, 0x3A1, 0x561), False),                 # help heading Alfa Romeo GT 937/947
    "Audi / Volkswagen PQ35": ((0x280, 0x284, 0x288, 0x380, 0x480, 0x488, 0x580, 0x588, 0x48A), False),  # Audi / VW
    "BMW E46": ((0x316, 0x329, 0x545), False),                                  # help heading BMW E46, E46 M3, Z4
    "BMW E46 M3": ((0x316, 0x329, 0x545), False),                               # same heading
    "BMW Z4": ((0x316, 0x329, 0x545), False),                                   # same heading
    "BMW E90 series": ((0xA8, 0xA9, 0xAA, 0x1D0), False),                       # help heading BMW E90 series
    "Citroen C2": ((0x208, 0x348, 0x488), False),                               # help heading Citroen C2
    "Colt CZ": ((0x308, 0x608), False),                                         # help heading Colt CZ
    "Fiat Grande Punto 2008": ((0xA28A001, 0xC7CA001, 0xA1CA001, 0xA18A001, 0x618A001, 0x628A001, 0x10A001), True),
    "Fiat 500": ((0xC7CA001, 0xA1CA001, 0xA18A001, 0x618A001, 0x628A001, 0x10A001), True),  # EURO 5 and EURO 6 / US lists
    "Ford Fiesta MK6": ((0x40, 0x200, 0x201, 0x205, 0x231, 0x270, 0x280, 0x420, 0x428, 0x4F1), False),  # heading MK6 + Focus
    "Ford Focus RS/ST": ((0x40, 0x200, 0x201, 0x205, 0x231, 0x270, 0x280, 0x420, 0x428, 0x4F1), False),
    "Ford Fiesta MK7": ((0xFD, 0x201, 0x420), False),                           # help heading FORD FIESTA MK7
    "Ford Mondeo Mk 4": ((0xFD, 0x201, 0x420), False),                          # help prints the MK7 IDs under MONDEO MK 4
    "Lancer EVO X": ((0x210, 0x212, 0x308, 0x312, 0x415, 0x608, 0x6FA, 0x763), False),  # help heading LANCER EVO X
    "Lotus Elise S3": ((0x400, 0x114, 0x102), False),                           # heading ELISE S3, ELISE S3 CUP
    "Lotus Elise S3 CUP": ((0x400, 0x114, 0x102, 0x401), False),                # 0x401 "CUP only"
    "Mazda MX5 NC": ((0x201, 0x420), False),                                    # help heading MAZDA MX-5 NC
    "Mazda RX8": ((0x41, 0x201, 0x300, 0x420, 0x50D, 0x620, 0x630), False),     # help heading MAZDA RX-8
    "Mini Cooper R50/R53": ((0x316, 0x329, 0x336, 0x545, 0x565, 0x61F), False),  # help heading MINI COOPER R50 / R53
    "Opel Corsa VXR": ((0xC9, 0x1BC, 0x1F5, 0x4D1, 0x4C1, 0x1C1, 0x3D1, 0x1BD, 0x3E9, 0x3C9, 0x3F9, 0x2C5), False),
    "Polaris RZR 2024": ((0x18FECA00, 0x18FEFC00, 0x0CFF2100, 0x18F00600, 0x1CFDDF00, 0x0CFF6600, 0x18FEEE00,
                          0x18F00500, 0x18FF6D00, 0x18FEE500, 0x18FEF100), True),  # first ID printed without 0x
    "Porsche 997.1": ((0x242, 0x441), False),                                   # help heading PORSCHE 997.1
    "Renault Clio 3": ((0x511, 0x551, 0x181, 0x161, 0x1F9), False),             # help heading RENAULT CLIO 3 RS
    "Subaru GH": ((0x410, 0x411, 0x600, 0x601), False),                         # help heading SUBARU GH
    "Toyota GT86/ Subaru BRZ": ((0x140, 0x141, 0x142, 0x144, 0x360, 0x361, 0x4C1), False),  # heading Toyota GT86
}
# Fixed IDs of devices and functions. Source in each comment.
BTCAN_ID = 0x7DB                  # help CANSerial#CANsetup, row "Send data to BTCAN module"
PMU_KEYBOARD_ID = 0x662           # help CANSerial#PMUkeyboard ("choose CAN ID to be 0x662"); V2 help CANSerial_CAN.html
EGT_TO_CAN = (0x660, 0x661)       # V2 help CANSerial_CAN.html ("For EGT2CAN module the CAN IDs are 0x660 and 0x661")
# ID spans by the text of a selected option: (regex on the text, number of consecutive IDs, source)
SPANS = [
    (re.compile(r"CSB V3 0x640"), 3),                  # help CANSerial#CANswitchboard: V3 uses 0x640, 0x641, 0x642
    (re.compile(r"GPS .*base ID 0x(400|646)"), 5),     # GPS frames base .. base+4 (references/shared-can-modules.md,
                                                       # GPS to CAN); options 'Ecumaster GPS (base ID 0x400)' and 0x646
]
# A possible second frame at ID+1 by the text of a selected option: Lambda to CAN sends ID+1 when 'Send second frame'
# is set (shared-can-modules.md, Lambda to CAN: that the ID+1 frame depends on it is [assumed] there).
SECOND_FRAME = re.compile(r"LAMBDA to CAN \(id 0x6[46]4\)", re.IGNORECASE)
# Dual H-Bridge: DBW Mode 'Use DUAL H-BRIDGE CAN' -> the ECU sends to the bridge on 0x774 (help DBW#Parameters:
# "The EMU sends control information to the DUAL H-BRIDGE module via CAN using ID 0x774").
HBRIDGE_DBW_ID = 0x774
# EWG output 'Use CAN BUS': the help's bridge picture (Boost#EWG) sets the bridge 'CAN ID' 0x770 and 'CAN Input ID'
# 0x773; the bridge then sends its own stream on 0x770..0x773 (shared-can-modules.md, Dual H-Bridge, ID+0..ID+3).
HBRIDGE_STREAM = (0x770, 4)
DEVICE_LABELS = {"pmuAnalogImport": "PMU analogs import", "csbType": "CAN switch board"}
# ID settings (variable holding the ID, enabling variable, enabling bool value or option text, device label).
# Option gates match on text, not number: the same number means another option in another line (V2 stores
# gearCutCANID and gearCANID too, but its option 3 / 2 are 'Paddle shift staretgy' / 'Calculated (Front wheels)').
ID_SETTINGS = [
    ("dbwCANControlID", "enableDBWCANControl", 1, "DBW CAN control"),    # V3 / V2 / Classic definition: default 0x667
    ("ewgCANControlID", "ewgOutput", "Use CAN BUS", "EWG CAN control"),  # V3 definition: option 1
    ("gearCutCANID", "gearCutSignalSrc", "CAN BUS", "Gear cut CAN source"),     # Classic definition: option 3
    ("gearCANID", "gearDetectionType", "CAN BUS", "Gear detection CAN source"),  # Classic definition: option 2
]


@dataclass
class Claim:
    first: int
    count: int
    ext: bool
    device: str          # label; claims with the same label are one source
    who: str             # the setting that implies it
    source: str
    active: bool = True
    note: str = ""

    def span(self) -> str:
        last = self.first + self.count - 1
        return hexid(self.first, self.ext) + (f"-{hexid(last, self.ext)}" if self.count > 1 else "")


def hbridge_stream_claim(who: str, source: str, note: str = "") -> Claim:
    """The Dual H-Bridge's own stream, ID+0..+3 at its default CAN ID 0x770."""
    return Claim(HBRIDGE_STREAM[0], HBRIDGE_STREAM[1], False, "Dual H-Bridge stream", who, source, True, note)


def second_frame_claim(first: int, device: str, who: str, source: str, active: bool = True) -> Claim:
    """Lambda to CAN: the possible second frame at ID+1."""
    return Claim(first + 1, 1, False, device, who, source, active,
                 "possible second frame (ID+1, 'Send second frame' on the module) [assumed]")


def option_ids(text: str) -> List[int]:
    clean = re.sub(r"\(CANOpen node 0x[0-9A-Fa-f]+\)", "", text)
    return [int(h, 16) for h in HEX_RX.findall(clean) if int(h, 16) != 0]


def claims_of(ctx: Ctx) -> Tuple[List[Claim], List[str]]:
    c: List[Claim] = []
    notes: List[str] = []
    line = ctx.line
    on = ctx.raw("canBusSendEMUDataOverCAN") == 1
    base = ctx.raw("canFrame600")
    if line == "Classic":
        dev = ctx.option("extPortDeviceID")
        for i in range(7):
            v = ctx.raw(f"canFrame{600 + i}")
            if v is not None:
                c.append(Claim(v, 1, False, "EMU stream", f"EMU CAN Data / ID 0x{600 + i} (canFrame{600 + i})",
                               "help1 emuCANStream.html", on and dev == "CAN-Bus"))
        if on and dev not in (None, "CAN-Bus"):
            notes.append(f"Classic: the stream is on but the extension port Device is '{dev}', not 'CAN-Bus'")
    elif base is not None:
        c.append(Claim(base, 8, False, "EMU stream", "EMU stream base ID(HEX) (canFrame600)",
                       "manual-black p10, help CANSerial", on))
        if base + 7 > 0x7FF:
            notes.append(f"the stream range {hexid(base)}-{hexid(base + 7)} runs past 0x7FF; not documented")
    dash = ctx.option("canBusDashType")
    if dash in OEM_STREAMS:
        ids, ext = OEM_STREAMS[dash]
        for i in ids:
            c.append(Claim(i, 1, ext, f"OEM stream {dash}", f"CAN dashboard / stream = {dash}",
                           "V3 help CANSerial#CANsetup", True, "" if line == "V3" else
                           "IDs from the V3 help, matched by option text"))
    elif dash and dash != "None":
        notes.append(f"OEM stream '{dash}': not in the script's ID table (it holds the streams whose IDs the V3 help "
                     f"prints, matched by option text); its IDs are not checked")
    if ctx.raw("sendEcumasterDataToBTModule") == 1:
        c.append(Claim(BTCAN_ID, 1, False, "BTCAN module", "Send data to BTCAN module", "help CANSerial#CANsetup"))
    if ctx.option("dbwMode") == "Use DUAL H-BRIDGE CAN":
        c.append(Claim(HBRIDGE_DBW_ID, 1, False, "Dual H-Bridge", "DBW Mode = Use DUAL H-BRIDGE CAN (sent by the ECU)",
                       "help DBW#Parameters"))
    if ctx.option("ewgOutput") == "Use CAN BUS":
        c.append(hbridge_stream_claim(
                       "EWG output = Use CAN BUS (the bridge's own frames)", "help Boost#EWG picture",
                       "bridge CAN ID 0x770 as the help's picture sets it [assumed]; the EWG CAN ID (input) 0x773 is its "
                       "ID+3 frame there"))
    if ctx.raw("pmuKeyboardEnable") == 1:
        c.append(Claim(PMU_KEYBOARD_ID, 1, False, "PMU keyboard", "PMU keyboard / Enable",
                       "help CANSerial#PMUkeyboard"))
    gates = {"csbType": "csbEnable"}
    egt_seen = False
    for name in ctx.p.variables:
        s = ctx.defs.symbol(name)
        text = ctx.option(name)
        if s is None or not text or name == "canBusDashType":
            continue
        where = f"{ctx.menu_of(name) or name} = {text}"
        if re.match(r"(Any )?CAN EGT", text) and not egt_seen:
            egt_seen = True
            c.append(Claim(EGT_TO_CAN[0], 2, False, "EGT to CAN module", where, "help2 CANSerial_CAN.html"))
        ids = option_ids(text)
        if not ids:
            continue
        active = ctx.states.get(name) is None
        if name in gates:
            gate = gates[name]
            active = active and ctx.raw(gate) == 1
        label = DEVICE_LABELS.get(name) or re.sub(r"\s*\((?:id |base ID |CANOpen node )?0x[0-9A-Fa-f]+[^)]*\)", "",
                                                  text).strip() or text
        if "Keypad" in text and "node " in text:
            label = "CAN keypad node " + text.split("node ")[-1].strip(")")
        span = next((n for rx, n in SPANS if rx.search(text)), 1)
        for i in ids:
            first_span = span if i == ids[0] else 1
            c.append(Claim(i, first_span, False, label, where, "option text of the definition", active))
        if SECOND_FRAME.search(text):
            c.append(second_frame_claim(ids[0], label, where, "shared-can-modules.md Lambda to CAN", active))
    for var, gate, value, label in ID_SETTINGS:
        v = ctx.raw(var)
        if v is not None and ctx.raw(gate) is not None:
            on = ctx.option(gate) == value if isinstance(value, str) else ctx.raw(gate) == value
            c.append(Claim(v, 1, False, label, f"{ctx.menu_of(var) or var} ({var})", "definition " + var, on))
    return c, notes


def overlap(a: Claim, b: Claim) -> bool:
    return a.ext == b.ext and a.first <= b.first + b.count - 1 and b.first <= a.first + a.count - 1


def id_ranges(ids: Sequence[int], ext: bool) -> str:
    out, ids = [], sorted(set(ids))
    start = prev = None
    for i in ids + [None]:
        if start is None:
            start = prev = i
        elif i is not None and i == prev + 1:
            prev = i
        else:
            out.append(hexid(start, ext) + (f"-{hexid(prev, ext)}" if prev > start else ""))
            start = prev = i
    return ", ".join(out)


def find_conflicts(claims: Sequence[Claim]) -> Tuple[List[str], List[str], List[dict]]:
    """(conflicts between active claims, overlaps with an inactive one, structured). One entry per pair
    of sources, with all the IDs they share."""
    pairs: Dict[Tuple[str, str, bool, bool], Tuple[Claim, Claim, set]] = {}
    for i, a in enumerate(claims):
        for b in claims[i + 1:]:
            if not overlap(a, b) or a.device == b.device:
                continue
            shared = set(range(max(a.first, b.first), min(a.first + a.count, b.first + b.count)))
            key = (a.device, b.device, a.active, b.active)
            old = pairs.setdefault(key, (a, b, set()))
            old[2].update(shared)
    hard, soft, data = [], [], []
    for a, b, shared in pairs.values():
        ids = id_ranges(sorted(shared), a.ext)
        text = f"{ids}: {a.device} ({a.who}) and {b.device} ({b.who})"
        if a.active and b.active:
            hard.append(text)
            data.append({"kind": "conflict", "ids": ids, "a": a.device, "b": b.device})
        else:
            soft.append(f"{text}; {a.device if not a.active else b.device} is off")
            data.append({"kind": "inactive", "ids": ids, "a": a.device, "b": b.device})
    return hard, soft, data


def cmd_conflicts(args) -> int:
    ctx = Ctx(args.file, ed.clients_of(args, "option texts and IDs of the definition"))
    claims, notes = claims_of(ctx)
    hard, soft, data = find_conflicts(claims)
    lines = [f"{ctx.p.label()}: {ctx.line}, version {ctx.p.version or '-'}, definition {ctx.defs.path.name}"]
    lines += [f"note: {n}" for n in ctx.notes]
    lines.append(f"CAN IDs the settings imply ({sum(1 for c in claims if c.active)} active of {len(claims)}):")
    for c in sorted(claims, key=lambda x: (x.ext, x.first)):
        lines.append(f"  {c.span()} {c.device}: {c.who}{'' if c.active else '  [off]'}"
                     + (f"; {c.note}" if c.note else ""))
    lines.append("conflicts (two sources on one ID, both active):")
    lines += [f"  {h}" for h in hard] or ["  none found"]
    if soft:
        lines.append("overlaps with a setting that is off:")
        lines += [f"  {s}" for s in soft]
    same = {}
    for c in claims:
        same.setdefault((c.first, c.ext, c.device), []).append(c.who)
    for (i, e, dev), who in same.items():
        if len(who) > 1:
            lines.append(f"shared: {hexid(i, e)} {dev} is read by {len(who)} settings; one module may feed both")
    lines += [f"note: {n}" for n in notes]
    lines.append("not checked: user defined CAN frames (userCANStream layout is not documented), other devices on "
                 "the bus, the bus itself (a setting does not say which bus a frame is on)")
    emit(args, {"file": ctx.p.label(), "claims": [vars(c) for c in claims], "conflicts": data, "notes": notes}, lines)
    return 1 if hard else 0


# --------------------------------------------------------------------------- plan (no project yet)

# Bit rates in kbps. Sources: references/can.md section 10 (bus plan table) and the shared files it cites by
# section: SM = shared-can-modules.md, IO = shared-can-io.md, PA = shared-pmu-adu.md. None = not documented there.
@dataclass
class Rates:
    rates: Optional[Tuple[int, ...]]        # rates the device offers on this bus
    default: Optional[int]
    source: str
    note: str = ""


ALL4 = (1000, 500, 250, 125)
ECU_RATES = Rates(ALL4, 500, "def canBusSpeed, enum canBUSSPeed (can.md s1, s10)",
                  "the V2 default is 1 Mbps")                                 # can.md s1, s10
PLAN_RATES: Dict[str, List[Tuple[str, Rates]]] = {
    "ADU": [("CAN1", Rates((1000,), 1000, "pdf adu-black p2-3; can.md s9, s10; PA 1", "fixed 1 Mbps")),
            ("CAN2", Rates((1000, 500), 500, "pdf adu-black p2-3; can.md s9; PA 1 (CAN2 default 500)"))],
    "PMU": [("CAN1", Rates((1000,), 1000, "PA 1; can.md s10", "fixed 1 Mbps")),
            ("CAN2", Rates(None, 500, "PA 1 (CAN2 default 500 kbps; its rate list is not in these files)"))],
    "CAN keypad": [("", Rates((500, 250, 125), 500, "IO 3; PA 9; can.md s10",
                             "the keypad sheet lists 125, 250, 500 kbps; PA 9 mentions keypads set to 1 Mbps"))],
    "CAN Switch Board": [("", Rates((1000, 500, 250, 125), 500, "IO 2; can.md s10"))],
    "Lambda to CAN": [("", Rates(ALL4, 1000, "SM common facts; can.md s10"))],
    "EGT to CAN": [("", Rates(None, None, "SM EGT to CAN",
                             "rate setting exists; list and default not documented here (screenshot shows 1 Mbps)"))],
    "Wheel Speed to CAN": [("", Rates(ALL4, 1000, "SM common facts; can.md s10"))],
    "GPS to CAN": [("", Rates(ALL4, 1000, "SM common facts; can.md s10", "1 Mbps default is the V2 module's; V1 states "
                                                                        "no default"))],
    "Dual H-Bridge": [("", Rates(ALL4, 1000, "SM common facts; can.md s10"))],
    "BT CAN": [("", Rates((500,), 500, "IO 6; can.md s9, s10", "500 kbps only"))],
}
PMU_STREAM = {"16": (0x668, 8), "24": (0x668, 12)}   # PA 2: PMU-16 #1 base 0x668 (steps by 8); PMU-24 #1 0x668-0x673
PMU_ANALOGS = (0x66A, 0x66B)                         # def pmuAnalogImport options 'Analog 1-8 (0x66a)', '9-16 (0x66b)'
WHEEL_SPEED_ID = 0x663                               # enum wheelsSpeedSource 'Wheel speed to CAN (0x663)'
GPS_BASES = (0x400, 0x646)                           # enum vssSource 'Ecumaster GPS (base ID 0x400)' / '(0x646)'
CSB = {"V3": (0x640, 4), "V1": (0x666, 1)}           # help CANSerial#CANswitchboard, IO 2: V3 0x640-0x642 out, 0x643 in;
                                                     # enum csbType 'CSB V1 0x666'
EWG_ID_DEFAULT = 1907                                # def ewgCANControlID default="1907" (0x773), version3_061.xml
KEYPAD_NODE = 0x15                                   # IO 3, PA 2: factory CANopen node 0x15


def plan_claims(args) -> Tuple[List[Claim], List[str], List[Tuple[str, str, Rates]], List[str]]:
    """Claims, notes, (device, bus, rates) for the devices on the command line, and a collision line for
    each device given twice (claimed once)."""
    c: List[Claim] = []
    notes: List[str] = []
    rates: List[Tuple[str, str, Rates]] = [("EMU Black", "", ECU_RATES)]
    twice: List[str] = []                # the same device given twice: a collision of its own
    keypads: set = set()
    lambdas: set = set()
    base = parse_id(args.stream)
    check_base(base, 8)
    c.append(Claim(base, 8, False, "EMU stream", "EMU Black stream base+0..+7 (ADU and BT CAN read it)",
                   "manual-black p10, help CANSerial"))
    if args.pmu:
        first, n = PMU_STREAM[args.pmu]
        c.append(Claim(first, n, False, "PMU", f"PMU-{args.pmu} #1 standard CAN stream, default base (only if 'Send "
                       f"standard messages to CAN' is ticked)", "shared-pmu-adu.md s2"))
        for i in PMU_ANALOGS:
            c.append(Claim(i, 1, False, "PMU", "EMU 'PMU analogs import' reads it (pmuAnalogImport, default 0x66B)",
                           "def pmuAnalogImport"))
        rates += [(f"PMU-{args.pmu}", bus, r) for bus, r in PLAN_RATES["PMU"]]
    if args.adu:
        rates += [("ADU", bus, r) for bus, r in PLAN_RATES["ADU"]]
        notes.append("ADU: the IDs it sends are not documented here; it reads the EMU stream (can.md s9)")
    for node_text in args.keypad or []:
        node = parse_id(node_text)
        if not 1 <= node <= 0x7F:
            die(f"--keypad {node_text}: a CANopen node 0x01..0x7F (factory 0x15)")
        if node in keypads:
            twice.append(f"0x{0x180 + node:03X}, 0x{0x600 + node:03X}, 0x{0x700 + node:03X}: --keypad 0x{node:02X} "
                         f"given twice: two keypads on the same node send and receive on the same IDs")
            continue
        keypads.add(node)
        label = f"CAN keypad node 0x{node:02X}"
        c.append(Claim(0x180 + node, 1, False, label, "keypad BASE = 0x180 + node", "IO 3; PA 2"))
        c.append(Claim(0x600 + node, 1, False, label, "keypad RCV = 0x600 + node (the ECU sends to it)", "IO 3; PA 2"))
        c.append(Claim(0x700 + node, 1, False, label, "keypad STATUS = 0x700 + node", "IO 3; PA 2"))
        if node != KEYPAD_NODE:
            notes.append(f"keypad node 0x{node:02X}: the V3 list keypadID offers nodes 0x15..0x1F; the old keypad sheet "
                         f"says EMU Black supports only the default IDs 0x195/0x615/0x715 (IO 3)")
        rates.append((label, "", PLAN_RATES["CAN keypad"][0][1]))
    for id_text in args.lambda_can or []:
        i = parse_id(id_text)
        if i in lambdas:
            twice.append(f"0x{i:03X}-0x{i + 1:03X}: --lambda-can 0x{i:03X} given twice: two modules on the same ID "
                         f"send the same frames")
            continue
        lambdas.add(i)
        c.append(Claim(i, 1, False, f"Lambda to CAN 0x{i:03X}", "module frame", "enum lambda2Source, oxygenSensorType"))
        c.append(second_frame_claim(i, f"Lambda to CAN 0x{i:03X}", "module's second frame", "SM Lambda to CAN"))
        if i not in (0x664, 0x644):
            notes.append(f"Lambda to CAN 0x{i:03X}: the EMU lists offer 0x664 and 0x644 only (enum lambda2Source)")
        rates.append((f"Lambda to CAN 0x{i:03X}", "", PLAN_RATES["Lambda to CAN"][0][1]))
    if args.egt:
        c.append(Claim(EGT_TO_CAN[0], 2, False, "EGT to CAN", "EMU Black receives 0x660, 0x661 (Motorola byte order)",
                       "SM EGT to CAN; help2 CANSerial_CAN.html"))
        rates.append(("EGT to CAN", "", PLAN_RATES["EGT to CAN"][0][1]))
    if args.wheel_speed:
        c.append(Claim(WHEEL_SPEED_ID, 1, False, "Wheel Speed to CAN", "module frame", "enum wheelsSpeedSource"))
        rates.append(("Wheel Speed to CAN", "", PLAN_RATES["Wheel Speed to CAN"][0][1]))
    if args.gps:
        g = parse_id(args.gps)
        if g not in GPS_BASES:
            notes.append(f"GPS base 0x{g:03X}: the EMU list vssSource offers 0x400 and 0x646 only")
        c.append(Claim(g, 5, False, "GPS to CAN", "GPS frames base..base+4", "SM GPS to CAN; enum vssSource"))
        if g == 0x400:
            notes.append("0x400 is also the XAP paddle stream (enum paddleOutputs 'XAP CAN stream (ID 0x400)')")
        rates.append(("GPS to CAN", "", PLAN_RATES["GPS to CAN"][0][1]))
    if args.switch_board:
        first, n = CSB[args.switch_board]
        c.append(Claim(first, n, False, f"CAN Switch Board ({args.switch_board} format)",
                       "0x640-0x642 sent, 0x643 received" if args.switch_board == "V3" else "frame 0x666",
                       "help CANSerial#CANswitchboard; IO 2; enum csbType"))
        rates.append(("CAN Switch Board", "", PLAN_RATES["CAN Switch Board"][0][1]))
    if args.dual_hbridge_dbw or args.dual_hbridge_ewg:
        c.append(hbridge_stream_claim("bridge stream ID+0..+3 at CAN ID 0x770 (default)", "SM Dual H-Bridge"))
        rates.append(("Dual H-Bridge", "", PLAN_RATES["Dual H-Bridge"][0][1]))
    if args.dual_hbridge_dbw:
        c.append(Claim(HBRIDGE_DBW_ID, 1, False, "ECU DBW control frame", "DBW Mode 'Use DUAL H-BRIDGE CAN': the ECU "
                       "sends on fixed 0x774 = the bridge's default CAN Input ID", "help DBW#Parameters; SM"))
    if args.dual_hbridge_ewg:
        c.append(Claim(EWG_ID_DEFAULT, 1, False, "ECU EWG control frame", f"EWG output 'Use CAN BUS', ewgCANControlID "
                       f"default {EWG_ID_DEFAULT} = 0x{EWG_ID_DEFAULT:03X}", "def ewgCANControlID"))
        notes.append(f"EWG on a Dual H-Bridge, both at their defaults: the ECU sends the EWG frame on 0x{EWG_ID_DEFAULT:03X}, "
                     f"which is the bridge's own ID+3 stream frame (Position 1), and the bridge listens on 0x774, so "
                     f"they clash (boost-ewg.md, boost.md s2). Two consistent setups per the references:")
        notes.append("  (a) bridge CAN Input ID 0x773, CAN ID 0x770, ECU ewgCANControlID left at 0x773 (the help's "
                     "bridge picture, DIR and PWM on CAN Word W1); the bridge then drops its own ID+3 frame "
                     "(boost-ewg.md)")
        notes.append("  (b) bridge left at CAN Input ID 0x774, ECU ewgCANControlID set to 0x774 (raw 1908); this collides "
                     "with DBW Mode 'Use DUAL H-BRIDGE CAN', which sends on fixed 0x774: with a CAN-driven DBW on the "
                     "same bus use (a) (boost-ewg.md)")
    if args.bt:
        c.append(Claim(BTCAN_ID, 1, False, "BTCAN module", "Send data to BTCAN module", "help CANSerial#CANsetup"))
        rates.append(("BT CAN", "", PLAN_RATES["BT CAN"][0][1]))
    return c, notes, rates, twice


def kbps(x: int) -> str:
    return "1 Mbps" if x == 1000 else f"{x} kbps"


def rate_text(r: Rates) -> str:
    offered = "rates not documented here" if r.rates is None else ", ".join(kbps(x) for x in r.rates)
    d = "not documented here" if r.default is None else kbps(r.default)
    return f"{offered}; default {d}" + (f"; {r.note}" if r.note else "") + f" [{r.source}]"


def common_rates(rates: Sequence[Tuple[str, str, Rates]]) -> Tuple[List[int], List[str]]:
    """Rates every device can run at (a device with two buses counts if either bus can), and the devices
    whose rates are not documented (left out)."""
    by_dev: Dict[str, set] = {}
    unknown: List[str] = []
    for dev, bus, r in rates:
        if r.rates is None:
            if r.default is not None:
                by_dev.setdefault(dev, set()).add(r.default)
            elif not any(d == dev for d, _, x in rates if x.rates):
                unknown.append(dev)
            continue
        by_dev.setdefault(dev, set()).update(r.rates)
    common = set(ALL4)
    for v in by_dev.values():
        common &= v
    return sorted(common, reverse=True), unknown


def cmd_plan(args) -> int:
    claims, notes, rates, twice = plan_claims(args)
    hard, soft, data = find_conflicts(claims)
    hard = twice + hard
    data = [{"kind": "conflict", "given twice": t} for t in twice] + data
    lines = ["CAN plan for EMU Black (no project): IDs at the defaults the references give; one bus, one rate"]
    lines.append("IDs each device claims:")
    for cl in sorted(claims, key=lambda x: (x.ext, x.first)):
        lines.append(f"  {cl.span()} {cl.device}: {cl.who} [{cl.source}]" + (f"; {cl.note}" if cl.note else ""))
    lines.append("collisions (two devices on one ID):")
    lines += [f"  {h}" for h in hard] or ["  none found"]
    lines += [f"note: {n}" if not n.startswith("  ") else n for n in notes]
    lines.append("bit rates:")
    for dev, bus, r in rates:
        lines.append(f"  {dev}{' ' + bus if bus else ''}: {rate_text(r)}")
    common, unknown = common_rates(rates)
    if common:
        txt = ", ".join(kbps(x) for x in common)
        lines.append(f"rates every device listed can use: {txt}" + (f" (left out, rates not documented here: "
                                                                   f"{', '.join(unknown)})" if unknown else ""))
        if 1000 not in common and any(d in ("ADU", f"PMU-{args.pmu}") for d, _, _ in rates):
            lines.append("  ADU and PMU CAN1 run at 1 Mbps only: put them on their CAN2 at the shared rate (PA 1)")
        for dev, bus, r in rates:
            if r.default is not None and r.default not in common and r.rates and len(r.rates) > 1:
                lines.append(f"  {dev}{' ' + bus if bus else ''}: default {kbps(r.default)} is not shared: set its rate "
                             f"({'its own setup' if dev in ('EMU Black', 'ADU') or dev.startswith('CAN keypad') else 'Light Client'})")
    else:
        lines.append("no rate is offered by every device listed: they cannot share one bus as documented here")
    lines.append("not checked: devices not given here, OEM streams, user defined CAN frames")
    emit(args, {"claims": [vars(c) for c in claims], "conflicts": data, "notes": notes,
                "rates": [{"device": d, "bus": b, "rates": r.rates, "default": r.default, "source": r.source,
                           "note": r.note} for d, b, r in rates], "common_rates": common}, lines)
    return 1 if hard else 0


# --------------------------------------------------------------------------- command line


def emit(args, data, lines: List[str]) -> None:
    if getattr(args, "json", False):
        print(json.dumps(ed.clean(data), indent=1, ensure_ascii=False))
    else:
        print("\n".join(lines))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emublack_can.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="machine-readable output")
    proj = argparse.ArgumentParser(add_help=False, parents=[common])
    ed.add_client_arg(proj)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("project", parents=[proj], help="CAN and serial settings of a project",
                       epilog="example: emublack_can.py project car.emub3 --client ~/EMUBlack/app")
    s.add_argument("file")
    s.set_defaults(func=cmd_project)
    s = sub.add_parser("conflicts", parents=[proj], help="CAN IDs the settings imply that collide; exit 1 if any",
                       epilog="example: emublack_can.py conflicts car.emub3 --client DIR")
    s.add_argument("file")
    s.set_defaults(func=cmd_conflicts)
    s = sub.add_parser("plan", parents=[common], help="CAN IDs, collisions and bit rates of a build with no project "
                       "yet; exit 1 on a collision",
                       epilog="example: emublack_can.py plan --pmu 16 --adu --keypad 0x15 --lambda-can 0x664 "
                              "--dual-hbridge-ewg --dual-hbridge-dbw")
    s.add_argument("--stream", default="0x600", metavar="BASE", help="EMU stream base ID (default 0x600)")
    s.add_argument("--pmu", nargs="?", const="16", choices=("16", "24"), help="an ECUMaster PMU-16 (default) or PMU-24")
    s.add_argument("--adu", action="store_true", help="an ECUMaster ADU dash")
    s.add_argument("--keypad", action="append", metavar="NODE", help="CAN keypad with this CANopen node (factory "
                   "0x15); repeatable")
    s.add_argument("--lambda-can", action="append", metavar="ID", help="Lambda to CAN at this ID (0x664 or 0x644); "
                   "repeatable")
    s.add_argument("--egt", action="store_true", help="EGT to CAN module")
    s.add_argument("--wheel-speed", action="store_true", help="Wheel Speed to CAN module")
    s.add_argument("--gps", metavar="BASE", help="GPS to CAN at this base ID (0x400 or 0x646)")
    s.add_argument("--switch-board", choices=("V1", "V3"), help="CAN Switch Board in V1 or V3 format")
    s.add_argument("--dual-hbridge-dbw", action="store_true", help="DBW driven by a CAN Dual H-Bridge")
    s.add_argument("--dual-hbridge-ewg", action="store_true", help="electronic wastegate on a CAN Dual H-Bridge")
    s.add_argument("--bt", action="store_true", help="BT CAN module")
    s.set_defaults(func=cmd_plan)
    s = sub.add_parser("decode", parents=[common], help="decode frames of the standard EMU stream",
                       epilog="example: emublack_can.py decode 600#800C5A2800000000 --base-id 0x600; "
                              "emublack_can.py decode --file trace.log --line V2")
    s.add_argument("frames", nargs="*", metavar="ID#DATA", help="hex ID, #, hex data bytes (600#800C5A2800000000)")
    s.add_argument("--file", help="candump, candump -L or CSV (time,id,data) lines; - reads stdin; IDs in hex")
    s.add_argument("--base-id", default="0x600", help="stream base ID (0x600, 600h or decimal; default 0x600)")
    s.add_argument("--line", choices=ed.LINE_NAMES, default="V3", help="firmware line (default V3)")
    s.set_defaults(func=cmd_decode)
    s = sub.add_parser("dbc", parents=[common], help="write a DBC of the standard stream",
                       epilog="example: emublack_can.py dbc -o emu_black.dbc --base-id 0x600 --line V3")
    s.add_argument("-o", "--output", help="DBC file to write (must not exist unless --force); default stdout")
    s.add_argument("--force", action="store_true", help="replace an existing output file")
    s.add_argument("--base-id", default="0x600", help="stream base ID (default 0x600)")
    s.add_argument("--line", choices=ed.LINE_NAMES, default="V3", help="firmware line (default V3)")
    s.set_defaults(func=cmd_dbc)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
