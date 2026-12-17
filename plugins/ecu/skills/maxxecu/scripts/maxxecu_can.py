#!/usr/bin/env python3
"""MaxxECU CAN helper: default protocol, capture decoding, the CAN side of a tune, ID conflicts.

Offline, files only. Reads a tune (.MaxxECU-save or .MaxxECU-Zip-log) through maxxecu_save.py
and captures in these formats: candump -L and screen form, SavvyCAN/GVRET CSV, PCAN .trc
(v1.x and v2.x), Vector .asc, BUSMASTER .log, and the MTune CAN analyzer export
(columns Bus;Dir;ID;Count;Time;Len;D0..D7;Period).

Commands:
  protocol            print the default output protocol (1.2 or 1.3) as a table
  decode CAPTURE      decode the default protocol and, with --tune, the tune's user CAN
                      inputs and outputs; prints min/last/max per signal or every frame
  summary CAPTURE     per ID: frames, rate, length, changing bytes, known owner
  tune TUNE           every CAN item enabled in a tune, readable, IDs in hex
  conflicts TUNE [CAPTURE]
                      IDs the ECU sends or listens to against each other, against the
                      vendor's CAN ID list and against the IDs seen on a bus

An MTune export names the ECU bus ('CAN 1', 'CAN 2'); then each tune item is matched only on its
own bus. Other formats do not say which ECU bus a channel is: use --bus with a two-bus capture.

Tune option numbers are bare integers. Their meaning was inferred from base maps of known
cars and the order of the option lists in the help; output marks them "(inferred)".
Exit codes: 0 ok, 1 findings (conflicts found), 2 bad input.
"""

from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maxxecu_defs as defs_mod  # noqa: E402
import maxxecu_save as mx  # noqa: E402

INF = "(inferred)"


class ToolError(Exception):
    """Bad input; printed as one line, exit code 2."""


# ------------------------------------------------------------------ default protocol
# [help: can-default_maxxecu_protocol], [dbc: 0x520] (DBC 1.3). Little endian, 11-bit IDs, 500 kbit/s.
# (id, byte, kind, name, unit, scale, group, version). kind: s16 u16 u8 or b<bit> (bit in byte).
class Sig(NamedTuple):
    id: int
    byte: int
    kind: str
    name: str
    unit: str
    scale: float
    group: str
    ver: str


def _sigs() -> List[Sig]:
    rows = [
        (0x520, "FAST1", "1.2", [("s16", "RPM", "rpm", 1), ("s16", "Throttle position", "%", .1),
                                 ("s16", "MAP", "kPa", .1), ("s16", "Lambda average", "lambda", .001)]),
        (0x521, "FAST2", "1.2", [("s16", "Lambda A", "lambda", .001), ("s16", "Lambda B", "lambda", .001),
                                 ("s16", "Ignition angle", "deg BTDC", .1), ("s16", "Ignition cut", "%", 1)]),
        (0x522, "FAST3", "1.2", [("u16", "Fuel pulsewidth primary", "ms", .001), ("s16", "Fuel duty primary", "%", .1),
                                 ("s16", "Fuel cut", "%", 1), ("s16", "Vehicle speed", "km/h", .1)]),
        (0x523, "FAST4", "1.2", [("s16", "Undriven wheels avg speed", "km/h", .1),
                                 ("s16", "Driven wheels avg speed", "km/h", .1),
                                 ("s16", "Wheel slip", "%", .1), ("s16", "Target slip", "%", .1)]),
        (0x524, "FAST5", "1.2", [("s16", "Traction power limit", "%", .1), ("s16", "Lambda corr A", "%", .1),
                                 ("s16", "Lambda corr B", "%", .1), ("s16", "Firmware version", "", .001)]),
        (0x530, "SLOW1", "1.2", [("s16", "Battery voltage", "V", .01), ("s16", "Baro", "kPa", .1),
                                 ("s16", "Intake air temp", "C", .1), ("s16", "Coolant temp", "C", .1)]),
        (0x531, "SLOW2", "1.2", [("s16", "Total fuel trim", "%", .1), ("u16", "Ethanol", "%", .1),
                                 ("s16", "Total ignition comp", "deg", .1), ("s16", "EGT 1", "C", 1)]),
        (0x532, "SLOW3", "1.2", [("s16", "EGT 2", "C", 1), ("s16", "EGT 3", "C", 1),
                                 ("s16", "EGT 4", "C", 1), ("s16", "EGT 5", "C", 1)]),
        (0x533, "SLOW4", "1.2", [("s16", "EGT 6", "C", 1), ("s16", "EGT 7", "C", 1),
                                 ("s16", "EGT 8", "C", 1), ("s16", "EGT highest", "C", 1)]),
        (0x534, "SLOW5", "1.2", [("s16", "EGT difference", "C", 1), ("s16", "CPU temp", "C", 1),
                                 ("s16", "Error code count", "", 1), ("s16", "Lost sync count", "", 1)]),
        (0x535, "SLOW6", "1.2", [("s16", "User analog input 1", "user", .1), ("s16", "User analog input 2", "user", .1),
                                 ("s16", "User analog input 3", "user", .1), ("s16", "User analog input 4", "user", .1)]),
        (0x536, "SLOW7", "1.2", [("s16", "Gear", "", 1), ("s16", "Boost solenoid duty", "%", .1)]),
        (0x536, "SLOW7", "1.3", [None, None, ("s16", "Oil pressure", "kPa", .1), ("s16", "Oil temp", "C", .1)]),
        (0x537, "SLOW8", "1.3", [("u16", "Fuel pressure 1", "kPa", .1), ("s16", "Wastegate pressure", "kPa", .1),
                                 ("s16", "Coolant pressure", "kPa", .1), ("s16", "Boost target", "kPa", .1)]),
        (0x538, "SLOW9", "1.3", [("u16", "User channel %d" % n, "user", 1) for n in (1, 2, 3, 4)]),
        (0x539, "SLOW10", "1.3", [("u16", "User channel %d" % n, "user", 1) for n in (5, 6, 7, 8)]),
        (0x525, "FAST6", "1.3", [("u16", "User channel %d" % n, "user", 1) for n in (9, 10, 11, 12)]),
        (0x527, "FAST8", "1.3", [("s16", "Acceleration forward", "G", .01), ("s16", "Acceleration right", "G", .01),
                                 ("s16", "Acceleration up", "G", .01), ("s16", "Lambda target", "lambda", .001)]),
        (0x528, "FAST9", "1.3", [("u16", "Knock level all peak", "", 1), ("s16", "Knock correction", "deg", .1),
                                 ("u16", "Knock count", "", 1), ("u16", "Last knock cylinder", "", 1)]),
        (0x541, "SLOW12", "1.3", [("s16", "VVT intake cam 1 position", "deg", .1),
                                  ("s16", "VVT exhaust cam 1 position", "deg", .1),
                                  ("s16", "VVT intake cam 2 position", "deg", .1),
                                  ("s16", "VVT exhaust cam 2 position", "deg", .1)]),
        (0x542, "SLOW13", "1.3", [("s16", "VVT intake cam target", "deg", .1), ("s16", "VVT exhaust cam target", "deg", .1),
                                  ("u16", "ECU error code (rotating)", "", 1), None]),
    ]
    out = []
    for cid, group, ver, fields in rows:
        for i, f in enumerate(fields):
            if f:
                out.append(Sig(cid, 2 * i, f[0], f[1], f[2], f[3], group, ver))
    bits = ["Shiftcut active", "Rev-limit active", "Anti-lag active", "Launch control active",
            "Traction power limiter active", "Throttle blip active", "AC/idle up active", "Knock detected",
            "Brake pedal active", "Clutch pedal active", "Speed limit active", "GP limiter active",
            "User cut active", "ECU is logging", "Nitrous active"]
    for n, name in enumerate(bits):
        out.append(Sig(0x526, n // 8, "b%d" % (n % 8), name, "", 1, "FAST7", "1.3"))
    out.append(Sig(0x526, 4, "s16", "Rev-limit RPM", "rpm", 1, "FAST7", "1.3"))
    out.append(Sig(0x540, 0, "u8", "Active boost table", "", 1, "SLOW11", "1.3"))
    out.append(Sig(0x540, 1, "u8", "Active tune selector", "", 1, "SLOW11", "1.3"))
    for i, (name, unit, sc) in enumerate([("Virtual fuel tank", "L", .01), ("Transmission temp", "C", .1),
                                          ("Differential temp", "C", .1)]):
        out.append(Sig(0x540, 2 + 2 * i, "s16", name, unit, sc, "SLOW11", "1.3"))
    return sorted(out, key=lambda s: (s.id, s.byte, s.kind))


SIGNALS = _sigs()
RATES = {"FAST": 50, "SLOW": 10}  # Hz, default; v1.3 can set both [help: settings-can_protocols]
KMS_IDS = (0x28, 0x29, 0x2A, 0x2B, 0x2C, 0x2D, 0x35)  # [help: can-default_can_output-kms_can_display]
ALIVE_ID = 0x321  # 1 byte, about 10 Hz [help: settings-can-tools-analyzer]; off with `Test setting 4` = 321


def user_can_channel(n: int) -> Optional[int]:
    """Real-time channel of user CAN input n [mtune: ecuRealtimeDataDefinitions.xml]."""
    for first, base in ((1, 296), (13, 759), (25, 1182)):
        if first <= n < first + 12:
            return base + n - first
    return None


class Names:
    """Channel names and scales from the user's MTune folder, when given."""

    def __init__(self, folder: Optional[str]):
        self.channels = {}
        if folder:
            try:
                self.channels = defs_mod.load(folder).channels
            except (ValueError, OSError) as error:
                raise ToolError(str(error))

    def name(self, cid: int) -> str:
        c = self.channels.get(cid)
        return "[%d] %s" % (cid, re.sub(r"\s*\{[xy]\}", "", c.name)) if c else "[%d]" % cid

    def scale(self, cid: int) -> Optional[float]:
        c = self.channels.get(cid)
        return c.scale if c and c.scale else None


def protocol_ids(version: str, offset: int = 0) -> List[int]:
    ids = sorted({s.id for s in SIGNALS if version == "1.3" or s.ver == "1.2"})
    return [i + offset for i in ids]


def raw_field(data: bytes, byte: int, kind: str, big: bool = False) -> Optional[int]:
    if kind.startswith("b"):
        return None if byte >= len(data) else (data[byte] >> int(kind[1:])) & 1
    size = {"s8": 1, "u8": 1, "s16": 2, "u16": 2, "s32": 4, "u32": 4}[kind]
    if byte < 0 or byte + size > len(data):
        return None
    return int.from_bytes(data[byte:byte + size], "big" if big else "little", signed=kind[0] == "s")


def decode_default(cid: int, data: bytes, version: str, offset: int = 0) -> List[Tuple[Sig, float]]:
    out = []
    for s in SIGNALS:
        if s.id + offset != cid or (version == "1.2" and s.ver != "1.2"):
            continue
        raw = raw_field(data, s.byte, s.kind)
        if raw is not None:
            out.append((s, raw * s.scale))
    return out


# ------------------------------------------------------------------ vendor CAN ID list
# Restated from [help: can-id_list]: protocol -> IDs. "V" vehicle bus side, "M" module side.
ID_LIST = [
    ("Audi (ME 7.1.1 / MED 9.1 / ME 7.5)", "V", "10 11 50 C2 1A0 280 288 2A0 320 362 380 38A 480 488 4A0 4A8 520 "
                                                "580 588 5A0 5C6 5D0 5D2 5D8 5E0"),
    ("Audi (ME 7.1.1)", "V", "420"),
    ("Audi (ME 7.5)", "V", "420"),
    ("BMW (MSS52 / MS42 / MS43)", "V", "153 1F0 1F3 1F5 316 329 43B 43F 545 550 610 613 615"),
    ("BMW E shifter", "M", "12F 197 3FD"),
    ("BMW E9x (MSS60)", "V", "A8 A9 AA AC B4 B6 B8 BA BF C4 C8 CE 10A 130 135 175 193 194 198 19E 1A0 1A2 1A3 1A6 "
                             "1B4 1B5 1B6 1D0 1D1 1D2 1D6 1D9 1E1 201 202 21A 226 22A 23A 242 252 27A 2A6 2B2 2B3 "
                             "2C0 2CF 2D2 2F1 2F3 2F6 2F8 2FA 2FC 308 310 311 315 31D 322 326 330 332 335 337 348 "
                             "34A 34C 34E 34F 374 37D 380 381 383 388 399 3A9 3AC 3B1 3B3 3B4 3B9 3BE 3EF 3F7 480 "
                             "492 497 498 4A9 4B9 4DE 580 592 598 5A9 5D6 5E0 5F2 5F8"),
    ("BMW GEN1 DCT", "M", "A8 A9 AA AC B6 B8 BA BF C4 CE 10A 130 197 198 19E 1A0 1A2 1A3 1B4 1D0 1D2 1E1 2B2 2FA "
                          "2FC 308 310 330 332 34F 374 37D 3B1 3D0 3EF 498 4DE 55E 598"),
    ("BMW GEN2 DCT", "M", "A5 A6 A7 D9 EF 12F 173 199 19A 1E1 202 207 254 293 297 328 397 3A0 3F9 3FB 618"),
    ("DSG DQ250/500/5HP24A", "M", "50 AE C2 1A0 1AC 280 288 2A0 320 380 38A 390 3A0 420 440 448 480 488 4A0 4A8 540 "
                                  "548 580 588 5A0 7D0"),
    ("DSG DQ500", "M", "48A 58C"),
    ("Dodge 8HP", "M", "37 101 102 108 10C 112 118 11C 120 122 124 134 140 144 14B 14C 158 170 178 180 2A8 2E0 2E1 "
                       "2E2 2EA 2F8 2F9 31F 334 3D1 3E0 3E4 3E8 3E9 3EA 3EB 3F5 409 44C 4C9 749 7E1 7E9"),
    ("Dodge 8HP (-3)", "M", "1A0 200 210 2A0 381 38A"),
    ("Dodge 8HP (4+)", "M", "179 19F 1FE 29F 2F2 382 38C"),
    ("Dodge 8HP (using Dodge shifter)", "M", "400"),
    ("Ford (ME 9.0)", "V", "80 90 190 200 201 205 20F 211 212 231 240 270 275 280 295 420 428 430 433 460 4B0 4F0 "
                           "4F1 4F2 4F3"),
    ("Ford Mustang 2011 - 2014", "V", "41 47 73 74 80 82 91 200 201 215 217 230 250 255 265 340 350 351 352 415 417 "
                                      "420 423 430 431 432 435 453 454 455 4E0 4FF"),
    ("GM E38 ECM", "V", "110 120 128 130 131 140 144 170 180 280 2F0 300 308 320 330 348 380 388 390 410 420 510 520 "
                        "670"),
    ("Haldex GEN1", "M", "1A0 280 288 2A0 380 480 488 4A0 588"),
    ("Mazda RX8", "V", "41 47 81 201 203 204 212 215 231 240 250 300 321 420 430 4B0 4B1 4C0 620 630 650 700 701 702"),
    ("Mercedes-Benz W203/W209/W211", "V", "100 110 200 208 210 218 230 240 308 310 400 408 608"),
    ("Nissan 350Z (ECCS 2)", "V", "2 1F9 215 216 231 233 23D 23E 280 284 285 29E 2D1 2DE 354 358 35D 551 5C5 60D 625 "
                                  "6F1 6F2 794"),
    ("PDM20 (1)", "M", "40 50 321 6AA 6AB 6AC 6AD 6AE"),
    ("PDM20 (2)", "M", "41 51 321 6BA 6BB 6BC 6BD 6BE"),
    ("Porsche (ME 7.8)", "V", "C0 1A0 280 289 298 2A8 4A1 4E0 4F8 510 520 560 7A0"),
    ("Suzuki Jimny 2018", "V", "114 119 120 122 123 124 13F 1AC 1AF 1B8 1E8 1EF 2A0 2A2 310 314 318 32E 32F 3A0 3A1 "
                               "3A2 3B8 3B9 3BA 3BF 3C3 3D0 3D1 3D4 3D5 3D9 3E2 3E8 460 463 470 500 63B"),
    ("TB48 Y61 (ME C23)", "V", "233 23D 23E 251 253 2D1 2DC 2DE 321"),
    ("Toyota GT86", "V", "18 D0 D1 D2 D3 D4 140 144 152 156 282 370 372 374 375 440 442 4C4 4C6 4C8 4DD 63B 6E1 6E2"),
] + [("PWM (%d)" % n, "M", "%X %X" % (0x110 + n, 0x300 + n)) for n in (1, 2, 3, 4)] \
  + [("WBO (%d)" % n, "M", " ".join("%X" % (0x180 + 8 * (n - 1) + k) for k in range(3))) for n in range(1, 9)] \
  + [("WBO module (all)", "M", "1AA521C0")]
LIST_IDS: Dict[str, List[int]] = {n: [int(x, 16) for x in s.split()] for n, _, s in ID_LIST}
BY_ID: Dict[int, List[str]] = collections.defaultdict(list)
for _n, _ids in LIST_IDS.items():
    for _i in _ids:
        BY_ID[_i].append(_n)

# Tune option numbers, inferred from base maps of known cars (see the 'tune' command help).
OEM = {  # `CAN Protocol OEM` -> (label, ID-list names)
    1: ("Ford Mustang S197 2011-2014", ["Ford Mustang 2011 - 2014"]),
    2: ("VAG ME 7.x, most likely Audi S3 1.8T PQ34 (ME 7.5)", ["Audi (ME 7.1.1 / MED 9.1 / ME 7.5)", "Audi (ME 7.5)"]),
    3: ("Porsche 996 (ME 7.8)", ["Porsche (ME 7.8)"]),
    4: ("BMW E46 330i (MS43)", ["BMW (MSS52 / MS42 / MS43)"]),
    6: ("Ford Focus RS/ST (ME 9.0)", ["Ford (ME 9.0)"]),
    7: ("Corvette C6 (GM E38 ECM)", ["GM E38 ECM"]),
    13: ("Nissan Patrol TB48 Y61 (ME C23)", ["TB48 Y61 (ME C23)"]),
    23: ("Audi RS6 C5 PL45 (ME 7.1.1)", ["Audi (ME 7.1.1 / MED 9.1 / ME 7.5)", "Audi (ME 7.1.1)"]),
    29: ("VAG PL46 (ME 7.1.1): Audi S4 B6 or Golf MK5 R32", ["Audi (ME 7.1.1 / MED 9.1 / ME 7.5)", "Audi (ME 7.1.1)"]),
    32: ("CAN-AM Maverick X3 XRS (not in the vendor ID list)", []),
}
POWERTRAIN = {8: ("Dodge 8HP", ["Dodge 8HP"])}
GENERIC = {0: "disabled", 1: "MaxxECU Default 1.2", 2: "MaxxECU Default 1.3", 3: "KMS CAN display"}
IN_ENABLE = {0: "disabled", 1: "CAN message", 2: "OBD2 mode 01 request", 3: "OBD2 mode 22 request"}
IN_TYPE = {0: "s8", 1: "u8", 2: "s16", 3: "u16"}  # higher codes: 32-bit and 4-bit types, numbering unknown
OUT_TYPE = {0: ("var", "s8"), 1: ("var", "u8"), 2: ("var", "s16"), 3: ("var", "u16"),
            10: ("fixed", "s8"), 11: ("fixed", "u8"), 12: ("fixed", "s16"), 13: ("fixed", "u16")}
# `CANInVal n Scale` (inferred). 0 = the native 0.1 (all files before 1.133; VAG oil temp "raw-60" is stored
# as offset -60, x10 with 0). 101 = 1: the vendor load-in files read Hz, deg C and u8 temperatures with 101 and
# no x10, user tables holding modes 1-6 use it. 102 = 0.01: 0-5.00 V from a 10-bit ADC, and the default of
# `Timer n Scale`, whose StopTime has scale 0.01. 103 = 0.001: lambda and g. The code for an explicit 0.1 was
# not seen.
RESOLUTION = {0: 0.1, 101: 1.0, 102: 0.01, 103: 0.001}
# `Invertbit` is limited to 0..1 [mtune: ecuSettingsDefinitions.xml] although the help lists 4 modes.
DIGITAL_MODE = {0: "momentary", 1: "inverted"}
ANALYZER = {0: "disabled", 1: "incoming only", 2: "outgoing only", 3: "incoming + outgoing"}
DUAL_CAN = ("PRO", "GEN2 RACE", "GEN2 TRACK")  # [help: can-id_list]; RACE etc. have one bus [pdf: quickstart p3]


# ------------------------------------------------------------------ captures
class Frame(NamedTuple):
    t: Optional[float]
    bus: Optional[str]
    id: int
    ext: bool
    data: bytes
    dir: Optional[str]  # "rx" from another node, "tx" from the logger/ECU side, None unknown


class Capture:
    def __init__(self, path: str, fmt: str):
        self.path, self.fmt = path, fmt
        self.frames: List[Frame] = []
        self.unparsed = 0
        self.errors = 0

    def add(self, t, bus, cid, ext, data, direction=None):
        if len(data) > 8:  # classic CAN only
            self.unparsed += 1
            return
        self.frames.append(Frame(t, bus, cid, bool(ext), bytes(data), direction))


def _hex(tokens: List[str], n: int, base: int = 16) -> bytes:
    out = []
    for tok in tokens[:n]:
        try:
            out.append(int(tok, base) & 0xFF)
        except ValueError:
            break
    return bytes(out)


def parse_candump(text: str, cap: Capture) -> None:
    long_form = re.compile(r"^\s*\((\d+(?:\.\d+)?)\)\s+(\S+)\s+([0-9A-Fa-f]+)#(#?)([0-9A-Fa-f.Rr]*)")
    screen = re.compile(r"^\s*(?:\((\d+(?:\.\d+)?)\)\s+)?(\S+)\s+([0-9A-Fa-f]+)\s+\[(\d)\]\s*((?:[0-9A-Fa-f]{2}\s*)*)$")
    for line in text.splitlines():
        if not line.strip():
            continue
        m = long_form.match(line)
        if m:
            t, bus, sid, fd, rest = m.groups()
            cid = int(sid, 16)
            if fd or (len(sid) == 8 and cid & 0x20000000):
                cap.errors += 1  # CAN FD or error frame
                continue
            body = "" if rest[:1] in "Rr" else rest.replace(".", "")
            try:
                cap.add(float(t), bus, cid, len(sid) > 3, bytes.fromhex(body))
            except ValueError:
                cap.unparsed += 1
            continue
        m = screen.match(line)
        if m:
            t, bus, sid, dlc, rest = m.groups()
            cap.add(float(t) if t else None, bus, int(sid, 16), len(sid) > 3, _hex(rest.split(), int(dlc)))
            continue
        cap.unparsed += 1


def parse_savvy(text: str, cap: Capture) -> None:
    rows = list(csv.reader(io.StringIO(text)))
    head = [h.strip().lower() for h in rows[0]]
    ix = {n: i for i, n in enumerate(head)}
    if not all(k in ix for k in ("time stamp", "id", "len")):
        raise ToolError("SavvyCAN CSV header lacks Time Stamp, ID or LEN")
    d0 = ix.get("d1", ix["len"] + 1)
    for r in rows[1:]:
        if not "".join(r).strip():
            continue
        try:
            cid = int(r[ix["id"]], 16)
            n = int(r[ix["len"]])
            ext = r[ix["extended"]].strip().lower() == "true" if "extended" in ix else cid > 0x7FF
            d = r[ix["dir"]].strip().lower() if "dir" in ix else ""
            bus = r[ix["bus"]].strip() if "bus" in ix else None
            cap.add(int(r[ix["time stamp"]]) / 1e6, bus or None, cid, ext, _hex(r[d0:d0 + n], n),
                    d if d in ("rx", "tx") else None)
        except (ValueError, IndexError):
            cap.unparsed += 1


def parse_pcan(text: str, cap: Capture) -> None:
    m = re.search(r";\s*\$FILEVERSION\s*=\s*(\d+)\.(\d+)", text[:3000])
    major, minor = (int(m.group(1)), int(m.group(2))) if m else (1, 1)
    cols = None
    # v1.0 has no Rx/Tx column; v1.1 has it and writes "Error" rows; v1.2 adds a bus column before it
    # and v1.3 a reserved "-" after the ID
    v1 = re.compile(r"^\s*\d+\)\s+(?P<t>-?[\d.]+)\s+%s(?P<id>[0-9A-Fa-f]+)\s+(?:-\s+)?(?P<n>\d+)\s*"
                    r"(?P<data>(?:[0-9A-Fa-f]{2}\s*)*)$"
                    % ("" if (major, minor) == (1, 0) else
                       (r"(?P<bus>\d+)\s+" if minor >= 2 else "") + r"(?P<type>\S+)\s+"))
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(";") or "$FILEVERSION" in s:
            mc = re.search(r"\$COLUMNS=([A-Za-z,]+)", s)
            if mc:
                cols = mc.group(1).split(",")
            continue
        if major >= 2:
            tok = s.split()
            order = cols or (["N", "O", "T", "I", "d", "l", "D"] if minor == 0
                             else ["N", "O", "T", "B", "I", "d", "R", "L", "D"])
            try:
                row = dict(zip(order[:-1], tok))
                if row.get("T", "DT") != "DT":
                    cap.errors += 1
                    continue
                n = int(row.get("l") or row.get("L"))
                d = (row.get("d") or "").lower()
                cap.add(float(row["O"]) / 1000, row.get("B"), int(row["I"], 16), len(row["I"]) >= 8,
                        _hex(tok[len(order) - 1:], n), d if d in ("rx", "tx") else None)
            except (KeyError, ValueError, TypeError):
                cap.unparsed += 1
        else:
            mm = v1.match(s)
            if not mm:
                cap.unparsed += 1
                continue
            g = mm.groupdict()
            d = g.get("type", "").lower()
            if d not in ("", "rx", "tx"):
                cap.errors += 1
                continue
            cap.add(float(g["t"]) / 1000, g.get("bus"), int(g["id"], 16), len(g["id"]) >= 8,
                    _hex(g["data"].split(), int(g["n"])), d or None)


def parse_vector(text: str, cap: Capture) -> None:
    base = 10 if re.search(r"^base\s+dec", text, re.M) else 16
    fr = re.compile(r"^\s*(\d+\.\d+)\s+(\d+)\s+([0-9A-Fa-f]+)(x?)\s+(Rx|Tx)\s+d\s+(\d+)\s*(.*)$")
    for line in text.splitlines():
        s = line.strip()
        if not s or re.match(r"(date|base|internal|no internal|//|begin|end|\d+\.\d+\s+start)", s, re.I):
            continue
        if re.match(r"^\d+\.\d+\s+(\d+\s+)?(ErrorFrame|CANFD)", s):
            cap.errors += 1
            continue
        m = fr.match(s)
        if not m:
            cap.unparsed += 1
            continue
        n = int(m.group(6))
        cap.add(float(m.group(1)), m.group(2), int(m.group(3), base), bool(m.group(4)),
                _hex(m.group(7).split(), n, base), m.group(5).lower())


def parse_busmaster(text: str, cap: Capture) -> None:
    base = 16
    rx = re.compile(r"^(\d+):(\d+):(\d+):(\d+)\s+(Rx|Tx)\s+(\d+)\s+(?:0x)?([0-9A-Fa-f]+)\s+(\w+)\s+(\d+)\s*(.*)$", re.I)
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("***"):
            base = 10 if s.upper().startswith("***DEC") else 16 if s.upper().startswith("***HEX") else base
            continue
        m = rx.match(s)
        if not m:
            cap.unparsed += 1
            continue
        h, mi, se, fr = m.group(1, 2, 3, 4)
        t = int(h) * 3600 + int(mi) * 60 + int(se) + int(fr) / 10 ** len(fr)
        n = int(m.group(9))
        cap.add(t, m.group(6), int(m.group(7), base), m.group(8).lower().startswith("x"),
                _hex(m.group(10).split(), n, base), m.group(5).lower())


def parse_mtune(text: str, cap: Capture) -> None:
    """MTune CAN analyzer 'Save data': one row per frame; Dir 'In' = sent by another node."""
    lines = [x for x in text.splitlines() if x.strip()]
    delim = max((";", "\t", ","), key=lines[0].count)
    head = [h.strip().lower() for h in lines[0].split(delim)]
    ix = {n: i for i, n in enumerate(head)}
    for line in lines[1:]:
        c = [x.strip() for x in line.split(delim)]
        try:
            n = int(c[ix["len"]])
            d0 = ix["d0"]
            data = bytes(int(x, 16) for x in c[d0:d0 + n] if x)
            cid = int(c[ix["id"]], 16)
            t = float(c[ix["time"]].replace(",", ".")) if "time" in ix and c[ix["time"]] else None
            dirn = {"in": "rx", "out": "tx"}.get(c[ix["dir"]].lower()) if "dir" in ix else None
            cap.add(t, c[ix["bus"]] if "bus" in ix else None, cid, cid > 0x7FF, data, dirn)
        except (ValueError, IndexError, KeyError):
            cap.unparsed += 1


PARSERS = {"candump": parse_candump, "savvycan": parse_savvy, "pcan": parse_pcan, "vector": parse_vector,
           "busmaster": parse_busmaster, "mtune": parse_mtune}


def detect_format(text: str) -> Optional[str]:
    head = text[:4000]
    lines = [x for x in head.splitlines() if x.strip()]
    if not lines:
        return None
    first = lines[0].strip().lower()
    if "$FILEVERSION" in head[:400]:
        return "pcan"
    if first.startswith("time stamp,id"):
        return "savvycan"
    cols = [c.strip() for c in re.split(r"[;\t,]", first)]
    if {"bus", "id", "len", "d0"} <= set(cols):
        return "mtune"
    if any(x.startswith("***") for x in lines[:5]) or "BUSMASTER" in head:
        return "busmaster"
    if re.search(r"^base\s+(hex|dec)", head, re.M):
        return "vector"
    if any(re.match(r"^\s*(\(\d+(\.\d+)?\)\s+)?\S+\s+[0-9A-Fa-f]+(#|\s+\[\d\])", x) for x in lines[:10]):
        return "candump"
    return None


def load_capture(path: str, fmt: Optional[str] = None) -> Capture:
    try:
        text = Path(path).read_bytes().decode("latin-1")
    except OSError as error:
        raise ToolError("cannot read %s: %s" % (path, error.strerror or error))
    name = fmt or detect_format(text)
    if name not in PARSERS:
        raise ToolError("%s: unknown capture format (use --format %s)" % (path, "|".join(PARSERS)))
    cap = Capture(path, name)
    PARSERS[name](text, cap)
    if not cap.frames:
        raise ToolError("%s: no CAN frames read as %s (%d lines not understood)" % (path, name, cap.unparsed))
    times = [f.t for f in cap.frames if f.t is not None]
    if times:
        t0 = min(times)
        cap.frames = [f._replace(t=None if f.t is None else f.t - t0) for f in cap.frames]
    return cap


def _busname(name: str) -> str:
    return re.sub(r"^can", "", re.sub(r"[\s_]", "", name.lower()))


def select_bus(cap: Capture, bus: Optional[str]) -> List[Frame]:
    """Frames of one bus; 'can1', 'CAN 1' and '1' all match the label 'CAN 1' (and 'can1')."""
    if bus is None:
        return cap.frames
    keep = [f for f in cap.frames if f.bus is not None and _busname(f.bus) == _busname(bus)]
    if not keep:
        raise ToolError("no frames on bus '%s' (buses: %s)" % (bus, ", ".join(sorted({str(f.bus) for f in cap.frames}))))
    return keep


def ecu_bus(f: Frame) -> Optional[int]:
    """Bus code (0 = CAN1) when the capture names the ECU's bus ('CAN 1' in the MTune export), else None."""
    m = re.fullmatch(r"CAN ([12])", f.bus or "")
    return int(m.group(1)) - 1 if m else None


def on_bus(f: Frame, bus: Optional[int]) -> bool:
    """False only when both the frame's ECU bus and the item's bus are known and differ."""
    b = ecu_bus(f)
    return b is None or bus is None or b == bus


def rate_hz(frames: List[Frame]) -> Optional[float]:
    ts = [f.t for f in frames if f.t is not None]
    if len(ts) < 2 or max(ts) <= min(ts):
        return None
    return (len(ts) - 1) / (max(ts) - min(ts))


# ------------------------------------------------------------------ tune reading
def load_tune(path: str) -> mx.Tune:
    try:
        return mx.load(path)
    except mx.SaveError as error:
        raise ToolError(str(error))


def num(tune: mx.Tune, name: str, default: Optional[float] = None) -> Optional[float]:
    return tune.number(name, default)


def inum(tune: mx.Tune, name: str, default: int = 0) -> int:
    v = tune.number(name)
    return default if v is None else int(v)


def idhex(cid: int) -> str:
    return "0x%08X" % cid if cid > 0x7FF else "0x%03X" % cid


class CanIn(NamedTuple):
    n: int
    mode: int
    bus: int
    id: int
    offset: int
    kind: str
    big: bool
    add: float
    mult: float
    div: float
    res: Optional[float]
    mask: int
    name: str
    unit: str
    dest: int
    digital: List[Tuple[int, int, int]]  # (bitmask, mode, input function)
    timeout: Optional[float]
    pid: int


def can_inputs(tune: mx.Tune) -> List[CanIn]:
    out = []
    for n in range(1, 65):
        p = "CANInVal %d " % n
        if p + "Enable" not in tune.items:
            continue
        mode = inum(tune, p + "Enable")
        if mode not in (1, 2, 3):
            continue
        vt = inum(tune, p + "ValueType")
        digital = []
        for suffix in ("", "2"):
            bm = inum(tune, p + "Bitmask" + suffix)
            fn = inum(tune, p + "Pinfunc" + suffix, 255)
            if bm and bm != 65535 and fn != 255:
                digital.append((bm, inum(tune, p + "Invertbit" + suffix), fn))
        out.append(CanIn(
            n, mode, inum(tune, p + "Bus"), inum(tune, p + "MsgID"), inum(tune, p + "ByteOffset"),
            IN_TYPE.get(vt, "type %d" % vt), inum(tune, p + "ByteOrder") == 1,
            num(tune, p + "ValOffset", 0), num(tune, p + "ValMult", 1), num(tune, p + "ValDiv", 1),
            RESOLUTION.get(inum(tune, p + "Scale")), inum(tune, p + "Mask"),
            tune.items.get(p + "TextName", ""), tune.items.get(p + "TextUnit", ""),
            inum(tune, p + "Destination"), digital,
            num(tune, p + "Timeout Time") if inum(tune, p + "Timeout Enable") == 1 else None,
            inum(tune, p + "OBD2 PID2" if mode == 3 else p + "OBD2 PID")))
    return out


class CanOutVal(NamedTuple):
    kind: str   # var / fixed / "type N"
    size: str   # s8 u8 s16 u16
    src: int
    fixed: float
    add: float
    mult: float
    div: float


class CanOut(NamedTuple):
    n: int
    bus: int
    id: int
    ext: bool
    big: bool
    rate: int
    name: str
    values: List[CanOutVal]
    trigger: int


def can_outputs(tune: mx.Tune) -> List[CanOut]:
    out = []
    for n in range(1, 33):
        p = "CANOutVal %d " % n
        if inum(tune, p + "Enable") != 1:
            continue
        values = []
        for i in range(1, max(0, min(8, inum(tune, p + "ValueCount"))) + 1):
            q = "%s%d " % (p, i)
            vt = inum(tune, q + "ValueType")
            kind, size = OUT_TYPE.get(vt, ("type %d" % vt, "?"))
            values.append(CanOutVal(kind, size, inum(tune, q + "ValSrcIndex"), num(tune, q + "FixedValue", 0),
                                    num(tune, q + "ValOffset", 0), num(tune, q + "ValMult", 1),
                                    num(tune, q + "ValDiv", 1)))
        cid = inum(tune, p + "MsgID")
        out.append(CanOut(n, inum(tune, p + "Bus"), cid, inum(tune, p + "MsgIDType") == 1 or cid > 0x7FF,
                          inum(tune, p + "ByteOrder") == 1, inum(tune, p + "Rate"),
                          tune.items.get("CanOut Textname %d" % n, ""), values, inum(tune, p + "TriggerVar")))
    return out


def out_layout(o: CanOut) -> List[Tuple[int, CanOutVal]]:
    """Byte position of each value: values are packed in order, 1 or 2 bytes each [assumed]."""
    pos, out = 0, []
    for v in o.values:
        out.append((pos, v))
        pos += 2 if v.size.endswith("16") else 1
    return out


def fmtn(x: float) -> str:
    if not math.isfinite(x):
        return str(x)
    return ("%.4f" % x).rstrip("0").rstrip(".") if x != int(x) else str(int(x))


def decode_input(ci: CanIn, data: bytes) -> Optional[dict]:
    if ci.kind not in ("s8", "u8", "s16", "u16"):
        return None
    raw = raw_field(data, ci.offset, ci.kind, ci.big)
    if raw is None:
        return None
    if ci.mask and ci.mask not in (0, 65535):
        raw &= ci.mask
    out = {"raw": raw}
    if ci.res is not None and ci.div:
        out["value"] = ci.res * (raw + ci.add) * ci.mult / ci.div
    for k, (bm, mode, fn) in enumerate(ci.digital, 1):
        out["digital %d (fn %d)" % (k, fn)] = int(bool(raw & bm)) ^ (1 if mode == 1 else 0)
    return out


def ecu_tx(tune: mx.Tune) -> List[Tuple[int, int, str]]:
    """(bus, id, source) the ECU transmits according to the tune. Bus 0 = CAN1."""
    out = []
    gen = inum(tune, "CAN Protocol MaxxECU")
    off = inum(tune, "DefaultCANProtocol ID Offset")
    gbus = inum(tune, "CAN MaxxecuProt Bus")
    if gen in (1, 2):
        ver = "1.2" if gen == 1 else "1.3"
        out += [(gbus, i, "Default protocol %s" % ver) for i in protocol_ids(ver, off)]
    elif gen == 3:
        out += [(gbus, i + off, "KMS CAN display") for i in KMS_IDS]
    for o in can_outputs(tune):
        out.append((o.bus, o.id, "CAN output %d%s" % (o.n, " (%s)" % o.name if o.name else "")))
    return out


def module_ids(tune: mx.Tune) -> List[Tuple[int, int, str]]:
    """(bus, id, owner) for modules, OEM and powertrain protocols, from the vendor ID list."""
    out = []
    mbus = inum(tune, "CAN Modules Bus")
    for n in range(1, 9):
        if inum(tune, "HaveCAN PWM%d" % n) == 1:
            out += [(mbus, i, "PWM module %d" % n) for i in LIST_IDS["PWM (%d)" % n]]
        if inum(tune, "HaveCAN PDM%d" % n) == 1 and "PDM20 (%d)" % n in LIST_IDS:
            out += [(mbus, i, "PDM20 %d" % n) for i in LIST_IDS["PDM20 (%d)" % n]]
    if inum(tune, "HaveCAN Lambda1") == 1:
        out += [(mbus, i, "WBO module 1") for i in LIST_IDS["WBO (1)"]]
    if inum(tune, "HaveCAN DBW1") == 1:
        out += [(mbus, i, "E-throttle module") for i in (0x201, 0x202, 0x203)]
    for n in (1, 2, 3, 4):
        if inum(tune, "Expmod %d" % n) == 1:
            base = inum(tune, "Expmod %d BaseAddr" % n) or 0x2010
            out += [(mbus, base + k, "Expansion module %d" % n) for k in range(0x17)]
    oem = inum(tune, "CAN Protocol OEM")
    if oem in OEM:
        for name in OEM[oem][1]:
            out += [(inum(tune, "CAN OEM Bus"), i, "OEM: " + name) for i in LIST_IDS[name]]
    pt = inum(tune, "CAN Protocol Powertrain")
    if pt in POWERTRAIN:
        poff = inum(tune, "CAN Protocol Powertrain ID Offset")
        for name in POWERTRAIN[pt][1]:
            out += [(inum(tune, "CAN Protocol Powertrain Bus"), i + poff, "Powertrain: " + name)
                    for i in LIST_IDS[name]]
    return out


# ------------------------------------------------------------------ commands
def table(headers: List[str], rows: List[List[str]]) -> str:
    cells = [headers] + [[str(c) for c in r] for r in rows]
    w = [max(len(r[i]) for r in cells) for i in range(len(headers))]
    lines = ["  ".join(c.ljust(w[i]) for i, c in enumerate(r)).rstrip() for r in cells]
    lines.insert(1, "  ".join("-" * x for x in w))
    return "\n".join(lines)


def emit(args, data, text: str) -> None:
    print(json.dumps(data, indent=1, default=str) if args.json else text)


def cmd_protocol(args) -> int:
    rows, data = [], []
    for s in SIGNALS:
        if args.version == "1.2" and s.ver != "1.2":
            continue
        where = "%d.%s" % (s.byte, s.kind[1:]) if s.kind.startswith("b") else "%d-%d" % (
            s.byte, s.byte + (0 if s.kind.endswith("8") else 1))
        cid = s.id + args.offset
        rate = RATES[s.group.rstrip("0123456789")]
        rows.append([idhex(cid), where, "bit" if s.kind.startswith("b") else s.kind, s.name, s.unit,
                     fmtn(s.scale), "%s %dHz" % (s.group, rate), s.ver])
        data.append({"id": cid, "byte": s.byte, "type": s.kind, "name": s.name, "unit": s.unit,
                     "scale": s.scale, "group": s.group, "rate_hz": rate, "since": s.ver})
    note = ("MaxxECU default CAN protocol %s: 11-bit IDs, little endian, value = raw * scale.\n"
            "Ignition angle: positive = BTDC. 0x536 bytes 4-7 and all IDs marked 1.3 need protocol 1.3.\n"
            "IDs above 0x7FF after an offset are sent as 29-bit IDs (DBC note)." % args.version)
    emit(args, data, note + "\n\n" + table(["ID", "bytes", "type", "signal", "unit", "scale", "group", "since"], rows))
    return 0


def cmd_decode(args) -> int:
    cap = load_capture(args.capture, args.format)
    frames = select_bus(cap, args.bus)
    version, offset = args.version, args.offset
    gbus: Optional[int] = None
    names = Names(args.mtune)
    inputs: List[CanIn] = []
    outputs: List[CanOut] = []
    notes = []
    if args.tune:
        tune = load_tune(args.tune)
        gen = inum(tune, "CAN Protocol MaxxECU")
        if args.version_given is None and gen in (1, 2):
            version = "1.2" if gen == 1 else "1.3"
        if args.offset_given is None:
            offset = inum(tune, "DefaultCANProtocol ID Offset")
        gbus = inum(tune, "CAN MaxxecuProt Bus")
        notes.append("tune: generic output %s %s, ID offset %d" % (GENERIC.get(gen, "code %d" % gen), INF, offset))
        inputs = [c for c in can_inputs(tune) if c.mode == 1]
        outputs = can_outputs(tune)
        skipped = [c.n for c in inputs if c.kind not in IN_TYPE.values()]
        if skipped:
            notes.append("CAN inputs %s use a value type whose numbering is unknown; not decoded" % skipped)
        matched = [c.n for c in inputs if any(inum(tune, "CANInVal %d Match %d Type" % (c.n, k)) for k in (1, 2))]
        if matched:
            notes.append("CAN inputs %s use Match conditions, not applied here: every frame of the ID is decoded"
                         % matched)
    want = None
    if args.id:
        try:
            want = {int(x, 16) for x in args.id.split(",")}
        except ValueError:
            raise ToolError("--id takes hex IDs separated by commas")
    series: Dict[Tuple[str, str], List[float]] = collections.OrderedDict()
    rows = []
    dropped = 0
    for f in frames:
        if want and f.id not in want:
            continue
        vals = []
        for s, v in decode_default(f.id, f.data, version, offset) if on_bus(f, gbus) else []:
            vals.append(("%s %s" % (idhex(f.id), s.name), v, s.unit))
        for ci in inputs:
            if ci.id == f.id and on_bus(f, ci.bus):
                d = decode_input(ci, f.data)
                if d:
                    label = "%s CAN input %d %s" % (idhex(f.id), ci.n, ci.name)
                    vals.append((label, d.get("value", d["raw"]), ci.unit if "value" in d else "raw"))
                    for k, v in d.items():
                        if k.startswith("digital"):
                            vals.append(("%s %s" % (label, k), v, "state"))
        for o in outputs:
            if o.id == f.id and on_bus(f, o.bus):
                for pos, v in out_layout(o):
                    raw = raw_field(f.data, pos, v.size, o.big) if v.size != "?" else None
                    if raw is None:
                        continue
                    label = "%s CAN output %d byte %d " % (idhex(f.id), o.n, pos)
                    if v.kind != "var":
                        vals.append((label + "fixed", raw, "raw"))
                        continue
                    sc = names.scale(v.src)
                    if sc and v.mult:  # undo output = in*mult/div + offset, then the channel scale
                        vals.append((label + names.name(v.src), (raw - v.add) * v.div / v.mult * sc, "channel units"))
                    else:
                        vals.append((label + names.name(v.src), raw, "raw"))
        for label, v, unit in vals:
            series.setdefault((label, unit), []).append(v)
            if args.frames:
                if len(rows) < args.limit:
                    rows.append(["" if f.t is None else "%.3f" % f.t, label, fmtn(v), unit])
                else:
                    dropped += 1
    if not series:
        raise ToolError("no frame matched the default protocol %s (offset %d)%s" % (
            version, offset, " or the tune's CAN items" if args.tune else ""))
    if dropped:
        notes.append("--frames: first %d of %d values shown (--limit)" % (len(rows), len(rows) + dropped))
    if args.frames:
        text = table(["time s", "signal", "value", "unit"], rows)
        data = [dict(zip(("t", "signal", "value", "unit"), r)) for r in rows]
    else:
        trows = [[k[0], str(len(v)), fmtn(min(v)), fmtn(v[-1]), fmtn(max(v)), k[1]] for k, v in series.items()]
        text = table(["signal", "frames", "min", "last", "max", "unit"], trows)
        data = [{"signal": k[0], "unit": k[1], "frames": len(v), "min": min(v), "last": v[-1], "max": max(v)}
                for k, v in series.items()]
    head = ["capture: %s (%s, %d frames%s)" % (cap.path, cap.fmt, len(frames),
                                             ", %d lines not understood" % cap.unparsed if cap.unparsed else ""),
            "default protocol %s, ID offset %d" % (version, offset)] + notes
    emit(args, {"notes": head, "signals": data}, "\n".join(head) + "\n\n" + text)
    return 0


def owner(cid: int, offset: int = 0) -> str:
    names = []
    if any(cid == i for i in protocol_ids("1.3", offset)):
        names.append("MaxxECU default protocol")
    if cid == ALIVE_ID:
        names.append("MaxxECU alive message")
    if cid - offset in KMS_IDS:
        names.append("KMS CAN display (if selected)")
    names += BY_ID.get(cid, [])
    return ", ".join(names)


def cmd_summary(args) -> int:
    cap = load_capture(args.capture, args.format)
    frames = select_bus(cap, args.bus)
    groups: Dict[Tuple, List[Frame]] = collections.OrderedDict()
    for f in sorted(frames, key=lambda f: (str(f.bus), f.ext, f.id)):
        groups.setdefault((f.bus, f.id, f.ext), []).append(f)
    rows, data = [], []
    for (bus, cid, ext), fs in groups.items():
        lengths = sorted({len(f.data) for f in fs})
        width = max(lengths)
        changing = "".join(
            "x" if len({f.data[i] for f in fs if i < len(f.data)}) > 1 else "." for i in range(width))
        hz = rate_hz(fs)
        dirs = "/".join(sorted({f.dir for f in fs if f.dir})) or "-"
        rows.append([str(bus or "-"), idhex(cid) if not ext or cid > 0x7FF else "0x%08X" % cid, str(len(fs)),
                     "-" if hz is None else "%.1f" % hz, ",".join(map(str, lengths)), changing, dirs,
                     owner(cid, args.offset)])
        data.append({"bus": bus, "id": cid, "extended": ext, "frames": len(fs), "rate_hz": hz, "lengths": lengths,
                     "changing": changing, "dir": dirs, "known": owner(cid, args.offset)})
    head = "capture: %s (%s), %d frames, %d IDs" % (cap.path, cap.fmt, len(frames), len(groups))
    text = head + "\nchanging: x = byte value changes, . = constant\n\n" + table(
        ["bus", "ID", "frames", "Hz", "len", "changing", "dir", "known use (vendor ID list)"], rows)
    emit(args, {"capture": cap.path, "format": cap.fmt, "ids": data}, text)
    return 0


def tune_report(tune: mx.Tune, names: Optional[Names] = None) -> Tuple[List[str], dict]:
    names = names or Names(None)
    hw = tune.info.get("EcuHWType", "?")
    lines = ["ECU type %s, MTune %s, firmware %s" % (hw, tune.info.get("Softwareversion", "?"),
                                                    tune.info.get("ECUFWVersion", "?"))]
    data: dict = {"ecu": hw}
    buses = []
    for b in (1, 2):
        if "CAN%d BitRate" % b in tune.items:
            rate = inum(tune, "CAN%d BitRate" % b)
            term = tune.items.get("CAN%d Termination Enable" % b)
            buses.append({"bus": b, "bitrate_code": rate, "termination": term})
            lines.append("CAN%d: bitrate option %d%s; termination setting %s (GEN2 only)" % (
                b, rate, " (0 = 500 kbit/s, the default " + INF + ")" if rate == 0 else "", term))
    data["buses"] = buses
    gen = inum(tune, "CAN Protocol MaxxECU")
    gbus = inum(tune, "CAN MaxxecuProt Bus") + 1
    off = inum(tune, "DefaultCANProtocol ID Offset")
    if gen:
        lines.append("Generic output: %s %s on CAN%d, ID offset %d%s" % (
            GENERIC.get(gen, "code %d" % gen), INF, gbus, off,
            "; first ID %s" % idhex((0x520 if gen in (1, 2) else 0x28) + off) if off else ""))
        if inum(tune, "CAN MaxxecuProt UserRate Enable"):
            lines.append("  user rates: FAST %s Hz, SLOW %s Hz" % (tune.items.get("CAN MaxxecuProt UserRate High"),
                                                                 tune.items.get("CAN MaxxecuProt UserRate Low")))
        chans = [(n, inum(tune, "DefaultCANProtocol User CH%d" % n)) for n in range(1, 13)]
        used = ["ch%d=%s" % (n, names.name(c)) for n, c in chans if c]
        if used:
            lines.append("  user channels: " + ", ".join(used))
    data["generic"] = {"code": gen, "bus": gbus, "offset": off}
    if inum(tune, "OBD Enable") == 1:
        lines.append("OBD-II output on CAN%d, VIN '%s', compliance option %s" % (
            inum(tune, "CAN OBD Bus") + 1, tune.items.get("OBD VIN", ""), tune.items.get("OBD Mode")))
    gets = [k for k in ("CLT", "IAT", "TPS", "MAP", "VSS", "Lambda", "Torque", "RPM")
            if any(inum(tune, "Get %s From OBD%s" % (k, s)) for s in ("2", "II", ""))]
    if gets:
        lines.append("OBD-II input used for: " + ", ".join(gets))
    oem = inum(tune, "CAN Protocol OEM")
    if oem:
        label = OEM.get(oem, ("unknown code", []))[0]
        lines.append("Vehicle integration: code %d = %s %s on CAN%d; coding option %s, wheel speed corr %s%%, "
                     "fuel flow corr %s%%" % (oem, label, INF, inum(tune, "CAN OEM Bus") + 1,
                                              tune.items.get("CAN Protocol OEM Coding Option"),
                                              tune.items.get("CAN Protocol WheelSpeedCorr"),
                                              tune.items.get("CAN Protocol FuelFlowCorr")))
    data["oem"] = oem
    for key, label, bus_key, table_ in (("CAN Protocol Powertrain", "Powertrain integration",
                                         "CAN Protocol Powertrain Bus", POWERTRAIN),
                                        ("CAN Protocol Peripheral", "Peripheral integration",
                                         "CAN Protocol Peripheral Bus", {}),
                                        ("CAN Shifter Protocol", "Shifter integration", "CAN Shifter Protocol Bus", {}),
                                        ("Piggyback OEM CAN Protocols", "Piggyback integration",
                                         "Piggyback OEM CAN Protocols Bus", {})):
        code = inum(tune, key)
        if code and code != 255:
            name = table_.get(code, ("meaning not known", []))[0]
            lines.append("%s: code %d = %s %s on CAN%d" % (label, code, name, INF if code in table_ else "",
                                                           inum(tune, bus_key) + 1))
    mods = []
    for key in sorted(k for k in tune.items if k.startswith("HaveCAN ")):
        if inum(tune, key) == 1:
            mods.append(key[8:])
    for n in (1, 2, 3, 4):
        if inum(tune, "Expmod %d" % n) == 1:
            mods.append("Expansion module %d at %s" % (n, idhex(inum(tune, "Expmod %d BaseAddr" % n) or 0x2010)))
    if mods:
        lines.append("Modules on CAN%d: %s" % (inum(tune, "CAN Modules Bus") + 1, ", ".join(mods)))
    data["modules"] = mods
    if inum(tune, "HaveCAN Lambda1") == 1:
        lines.append("  CAN lambda setup page: ID %s, package %s, sensor type %s (values as stored)" % (
            tune.items.get("CANLambda Setup ID"), tune.items.get("CANLambda Setup Package"),
            tune.items.get("CANLambda Setup SensorType")))
    if any(inum(tune, "HaveCAN Keypad%d" % n) == 1 for n in (1, 2)):
        for n in (1, 2):
            keys = [i for i in range(1, 16) if inum(tune, "CAN ECU Keypad %d Func %d" % (n, i), 255) not in (0, 255)]
            if keys:
                lines.append("  keypad %d: %s buttons, keys with an input function: %s" % (
                    n, tune.items.get("CAN ECU Keypad %d Buttoncount" % n), keys))
        lines.append("  keypad bus rate option %s, protocol option %s (values as stored)" % (
            tune.items.get("CAN Keypad Baudrate"), tune.items.get("CAN Keypad Protocol")))
    ins = can_inputs(tune)
    for ci in ins:
        if ci.mode == 1:
            src = "%s on CAN%d byte %d %s %s" % (idhex(ci.id), ci.bus + 1, ci.offset, ci.kind,
                                                "big endian" if ci.big else "little endian")
        else:
            src = "%s PID 0x%X on CAN%d" % (IN_ENABLE[ci.mode], ci.pid, ci.bus + 1)
        conv = "value = %s*(raw%+g)*%g/%g" % (fmtn(ci.res) if ci.res is not None else "?", ci.add, ci.mult, ci.div)
        extra = []
        if ci.mask not in (0, 65535):
            extra.append("mask 0x%X" % ci.mask)
        if ci.dest:
            extra.append("destination class %d" % ci.dest)
        for bm, mode, fn in ci.digital:
            extra.append("bits 0x%X -> input function %d (%s)" % (bm, fn, DIGITAL_MODE.get(mode, "mode %d" % mode)))
        extra.append("timeout %gs" % ci.timeout if ci.timeout is not None else "no timeout")
        chan = user_can_channel(ci.n)
        if chan:
            extra.append("shown as " + names.name(chan))
        lines.append("CAN input %d '%s' [%s]: %s; %s; %s" % (ci.n, ci.name, ci.unit, src, conv, "; ".join(extra)))
    data["inputs"] = [ci._asdict() for ci in ins]
    outs = can_outputs(tune)
    for o in outs:
        vals = []
        for pos, v in out_layout(o):
            if v.kind == "fixed":
                vals.append("b%d %s fixed %s" % (pos, v.size, fmtn(v.fixed)))
            elif v.kind == "var":
                vals.append("b%d %s %s*%g/%g%+g" % (pos, v.size, names.name(v.src), v.mult, v.div, v.add))
            else:
                vals.append("b%d %s" % (pos, v.kind))
        lines.append("CAN output %d '%s': %s%s on CAN%d, %s endian, rate option %d: %s" % (
            o.n, o.name, idhex(o.id), " (29-bit)" if o.ext else "", o.bus + 1, "big" if o.big else "little",
            o.rate, "; ".join(vals)) + ("; trigger channel %s" % names.name(o.trigger) if o.trigger else ""))
    data["outputs"] = [o._asdict() for o in outs]
    for n in range(1, 9):
        rate = inum(tune, "CANOutTest %d Rate" % n, 255)
        if rate != 255:
            lines.append("CAN test output %d: %s, auto send option %d" % (
                n, idhex(inum(tune, "CANOutTest %d MsgID" % n)), rate))
    an = inum(tune, "CAN Analyzer Enable")
    if an:
        lines.append("CAN analyzer: %s %s (slows MTune; normally off)" % (ANALYZER.get(an, "code %d" % an), INF))
    return lines, data


def cmd_tune(args) -> int:
    tune = load_tune(args.tune)
    lines, data = tune_report(tune, Names(args.mtune))
    lines.append("inputs are 1-based; 'CAN1' = bus code 0. Real-time channel IDs in [brackets].")
    emit(args, data, "\n".join(lines))
    return 0


def cmd_conflicts(args) -> int:
    tune = load_tune(args.tune)
    hw = tune.info.get("EcuHWType", "")
    findings: List[str] = []
    notes: List[str] = []
    tx = ecu_tx(tune)
    mods = module_ids(tune)
    users: Dict[Tuple[int, int], List[str]] = collections.defaultdict(list)
    for bus, cid, who in tx + mods:
        if who not in users[(bus, cid)]:
            users[(bus, cid)].append(who)
    for (bus, cid), who in sorted(users.items()):
        if cid == ALIVE_ID and all(w.startswith("PDM20") for w in who):
            continue  # the ECU's own alive message, listed again under each PDM20
        if len({w.split(":")[0] for w in who}) > 1:  # one protocol listed under two names is not a conflict
            findings.append("CAN%d %s used by: %s" % (bus + 1, idhex(cid), "; ".join(who)))
    own_tx = {(b, i) for b, i, _ in tx}
    for ci in can_inputs(tune):
        if ci.mode == 1 and (ci.bus, ci.id) in own_tx:
            findings.append("CAN input %d listens to %s, which this ECU itself sends on CAN%d (%s)" % (
                ci.n, idhex(ci.id), ci.bus + 1, "; ".join(users[(ci.bus, ci.id)])))
        if ci.mode == 1 and ci.id in BY_ID and (ci.bus, ci.id) not in own_tx:
            notes.append("CAN input %d reads %s, an ID the vendor list gives to: %s" % (
                ci.n, idhex(ci.id), ", ".join(BY_ID[ci.id])))
    used_buses = {b for b, _, _ in tx + mods} | {ci.bus for ci in can_inputs(tune)}
    if hw and hw not in DUAL_CAN and any(b >= 1 for b in used_buses):
        findings.append("%s has one CAN bus, but the tune puts items on CAN2" % hw)
    if inum(tune, "CAN Protocol MaxxECU") == 2:
        notes.append("Default 1.3 sends 0x540, which the VAG DSG protocol also uses: use 1.2 on a DSG bus")
    if inum(tune, "CAN Protocol OEM") and inum(tune, "CAN Protocol OEM") not in OEM:
        notes.append("vehicle integration code %d: meaning unknown, its IDs were not checked" %
                     inum(tune, "CAN Protocol OEM"))
    if inum(tune, "Test setting 4") == 321:
        notes.append("0x321 alive message switched off (Test setting 4 = 321)")
    else:
        notes.append("0x%03X (1 byte, about 10 Hz) is sent unless Test setting 4 = 321; it is also in the PDM20, "
                     "Mazda RX8 and Nissan TB48 lists" % ALIVE_ID)
    if args.capture:
        cap = load_capture(args.capture, args.format)
        frames = select_bus(cap, args.bus)
        ecu_ids = {i for _, i, _ in tx}
        for bus, cid in sorted({(b, i) for b, i, _ in tx}):
            fs = [f for f in frames if f.id == cid and on_bus(f, bus)]
            if not fs:
                continue
            where = "CAN%d %s" % (bus + 1, idhex(cid))
            foreign = [f for f in fs if f.dir == "rx"] if cap.fmt == "mtune" else []
            if args.ecu_off:
                findings.append("%s is on the bus with the ECU off; the ECU also sends it (%s)" % (
                    where, "; ".join(w for b, i, w in tx if (b, i) == (bus, cid))))
            elif foreign:
                findings.append("%s arrives from another node (Dir In, %d frames); the ECU sends it too" % (
                    where, len(foreign)))
            hz = rate_hz(fs)
            group = next((s.group for s in SIGNALS if s.id + inum(tune, "DefaultCANProtocol ID Offset") == cid), None)
            if hz and group and not inum(tune, "CAN MaxxecuProt UserRate Enable"):
                expect = RATES[group.rstrip("0123456789")]
                if hz > 1.6 * expect:
                    findings.append("%s at %.0f Hz, expected %d Hz: two senders?" % (where, hz, expect))
        others = sorted({f.id for f in frames} - ecu_ids - {i for _, i, _ in mods} - {ALIVE_ID})
        listed = [cid for cid in others if cid in BY_ID]
        if listed:
            notes.append("IDs on the bus that the vendor list gives to other protocols: " + ", ".join(
                "%s (%s)" % (idhex(c), ", ".join(BY_ID[c])) for c in listed[:40]))
    text = ["tune: %s (%s)" % (args.tune, hw or "?"),
            "ECU sends %d IDs; modules and protocols use %d" % (len({(b, i) for b, i, _ in tx}),
                                                                len({(b, i) for b, i, _ in mods}))]
    text += ["CONFLICT: " + f for f in findings] or ["no conflict found"]
    text += ["note: " + n for n in notes]
    emit(args, {"conflicts": findings, "notes": notes}, "\n".join(text))
    return 1 if findings else 0


# ------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="maxxecu_can.py", description=__doc__, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, capture=True):
        p.add_argument("--json", action="store_true", help="print JSON instead of text")
        p.add_argument("--mtune", metavar="DIR", help="MTune program folder: channel names and scales "
                                                     "(optional; without it channels print as [ID])")
        if capture:
            p.add_argument("--format", choices=sorted(PARSERS), help="capture format (default: detect)")
            p.add_argument("--bus", help="keep one bus/channel of the capture (e.g. can0; 1 matches 'CAN 1'). "
                                          "MTune exports name the ECU bus, so tune items match only their own bus")

    p = sub.add_parser("protocol", help="print the default output protocol as a table", formatter_class=raw,
                       description="Print the MaxxECU default CAN output protocol. Source: help page "
                                   "can-default_maxxecu_protocol and DBC 1.3.")
    p.add_argument("--version", choices=("1.2", "1.3"), default="1.3", help="protocol version (default 1.3)")
    p.add_argument("--offset", type=int, default=0, help="the tune's CAN ID offset, decimal (default 0)")
    common(p, capture=False)
    p.set_defaults(fn=cmd_protocol)

    p = sub.add_parser("decode", help="decode a capture with the default protocol and a tune's CAN items",
                       formatter_class=raw,
                       description="Decode a capture. Without --tune: the default protocol only. With --tune: the "
                                   "tune's protocol version and offset, its user CAN inputs (CAN message mode) and "
                                   "the raw fields of its user CAN outputs.")
    p.add_argument("capture", help="capture file")
    p.add_argument("--tune", help=".MaxxECU-save or .MaxxECU-Zip-log")
    p.add_argument("--version", dest="version_given", choices=("1.2", "1.3"),
                   help="protocol version (default: from --tune, else 1.3)")
    p.add_argument("--offset", dest="offset_given", type=int, help="CAN ID offset, decimal (default: from --tune, else 0)")
    p.add_argument("--id", help="only these hex IDs, comma separated (e.g. 520,530)")
    p.add_argument("--frames", action="store_true", help="print every decoded value instead of min/last/max")
    p.add_argument("--limit", type=int, default=2000, help="rows printed with --frames (default 2000)")
    common(p)
    p.set_defaults(fn=cmd_decode)

    p = sub.add_parser("summary", help="IDs, rates and changing bytes of a capture", formatter_class=raw,
                       description="One row per ID: frames, rate, lengths, which bytes change, direction if the "
                                   "format has it, and who uses the ID per the vendor ID list.")
    p.add_argument("capture", help="capture file")
    p.add_argument("--offset", type=int, default=0, help="default protocol ID offset for labelling (default 0)")
    common(p)
    p.set_defaults(fn=cmd_summary)

    p = sub.add_parser("tune", help="list every CAN item enabled in a tune", formatter_class=raw,
                       description="Bus settings, generic output protocol, OBD-II, vehicle/powertrain/peripheral "
                                   "protocols, modules, keypads, user CAN inputs and outputs, test outputs and the "
                                   "analyzer. Option numbers marked (inferred) were matched against base maps of "
                                   "known cars; others are printed as stored.")
    p.add_argument("tune", help=".MaxxECU-save or .MaxxECU-Zip-log")
    common(p, capture=False)
    p.set_defaults(fn=cmd_tune)

    p = sub.add_parser("conflicts", help="ID conflicts between the tune's CAN items, the vendor ID list and a capture",
                       formatter_class=raw,
                       description="Reports IDs used twice on one bus by the ECU's own output, user CAN outputs, "
                                   "modules and vehicle/powertrain protocols (IDs from the vendor CAN ID list); user "
                                   "CAN inputs that read an ID the ECU itself sends; CAN2 items on a one-bus ECU. "
                                   "With a capture: ECU IDs that another node also sends (MTune export 'In' "
                                   "frames, or anything with --ecu-off), and rates too high for one sender. "
                                   "Exit 1 when a conflict is found.")
    p.add_argument("tune", help=".MaxxECU-save or .MaxxECU-Zip-log")
    p.add_argument("capture", nargs="?", help="optional capture of the bus")
    p.add_argument("--ecu-off", action="store_true", help="the capture was taken with the MaxxECU off or unplugged")
    common(p)
    p.set_defaults(fn=cmd_conflicts)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "decode":
        args.version = args.version_given or "1.3"
        args.offset = 0 if args.offset_given is None else args.offset_given
    try:
        code = args.fn(args)
        sys.stdout.flush()
        return code
    except ToolError as error:
        print("maxxecu_can: error: %s" % error, file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
    except (OSError, ValueError) as error:
        print("maxxecu_can: error: could not process input (%s: %s)" % (type(error).__name__, error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
