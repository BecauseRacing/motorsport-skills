#!/usr/bin/env python3
"""Decode the documented CAN streams of Link G4X and G5 ECUs from text captures. Offline, files only.

  layout    [STREAM]            print a documented stream; without a name, the list of streams
  decode    FRAME.. | CAPTURE   decode frames: values per signal, or --frames for each frame
  summary   CAPTURE             IDs, rates, changing bytes and the documented users of each ID
  conflicts                     clashes between the streams set in the ECU (--ecu) and your devices (--device),
                                and with the documented default IDs

IDs: in frames and captures always HEX, as candump writes them (3E8#00...). PCLink shows DECIMAL. On the command
line (--stream, --ecu, --device) plain digits are decimal, 0x3E8 is hex; the output prints both. An 'x' at the end
marks an extended (29 bit) ID: 384x, or range: 384-386x.

Capture lines: '(12.345) can0 3E8#0000AB0364000000' (candump -L), 'can0 3E8 [8] 00 00 AB 03 64 00 00 00' (screen),
or '3E8#0000AB0364000000'. Other lines are counted and skipped.

Streams that are documented byte by byte: generic-dash, dash2pro, gauge-extra, can-lambda, can-lambda-tx,
razor-pdm, di-driver, dynolyze. Their IDs are free or have a default; give yours as STREAM@ID. Without --stream the
usual defaults are tried: 1000, 56 and 1500 (generic-dash, or dash2pro when 1001 to 1003 are there too and 1000 does
not count through Generic Dash frame numbers), 49 to 55, 950 to 958, 2016 to 2019 (not when the capture looks like
OBD-II, which also uses 0x7E0 to 0x7E3). Razor PDM and DI Driver IDs are free choices: name them.
Refused, because the help gives names, IDs or contents but no bytes: haltech-ic7, can-aerospace, aim-strada,
kms-display, microtech, keypad, e888, vehicle modes. User streams (.lcs) are encrypted: ask for a screenshot of the
Streams tab.

Nothing here was checked against a real bus capture. Layouts: can-stream.md, can-stream-2.md.

Exit codes: 0 ok, 1 conflicts found, 2 bad input, 3 internal error.
"""

from __future__ import annotations

import argparse
import functools
import re
import sys
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import link_defs as ld  # noqa: E402
from link_defs import die, fmt, text_table  # noqa: E402

MAX_CAPTURE = 512 * 1024 * 1024


class Sig(NamedTuple):
    """value = raw x scale + offset."""

    ident: int                 # ID minus the base ID of the stream
    mux: Optional[int]         # Data 0 that selects the frame, None: no frame number
    byte: int
    size: int                  # bytes
    name: str
    scale: float
    offset: float
    unit: str
    lo: float = 0.0            # documented range; lo == hi: none given
    hi: float = 0.0
    signed: bool = False
    texts: Optional[Callable[[int], str]] = None   # raw -> text


class Stream(NamedTuple):
    name: str
    title: str
    base: int                  # usual base ID
    ids: Tuple[int, ...]       # ID offsets it occupies
    little: bool
    sigs: List[Sig]
    source: str
    note: str = ""
    free: bool = False         # the ID is a free choice, never decoded without being named


def one_of(texts: Dict[int, str]) -> Callable[[int], str]:
    return lambda raw: texts.get(raw, "not documented")


def bits(names: Dict[int, str]) -> Callable[[int], str]:
    return lambda raw: ", ".join(n for b, n in sorted(names.items()) if raw >> b & 1) or "none"


def family(name: str) -> Dict[int, str]:
    st = ld.states_of(name)
    return dict(st.texts) if st else {}


def status_field(raw: int) -> str:
    """Generic Dash frame 13, bytes 6 and 7 read low byte first: byte 6 = bits 0-7 [help: device_specific_can_informatio]."""
    return "; ".join((f"Traction {family('Traction Status').get(raw & 7, raw & 7)}",
                      f"Launch {family('Launch Control Status').get(raw >> 3 & 3, 'not documented')}",
                      f"Anti-Lag {family('Anti-Lag Status').get(raw >> 5 & 7, 'not documented')}",
                      f"Cruise {family('Cruise Control Status').get(raw >> 12 & 15, 'not documented')}"))


def _dash() -> List[Sig]:
    rows: Dict[int, list] = {   # Data 0: three values in bytes 2-3, 4-5, 6-7  [help: device_specific_can_informatio]
        0: [("Engine Speed", 1, 0, "rpm", 0, 15000), ("MAP", 1, 0, "kPa abs", 0, 650), ("MGP", 1, -100, "kPa gauge", -100, 550)],
        1: [("Barometric Pressure", .1, 0, "kPa", 0, 200), ("TPS", .1, 0, "%", 0, 100), ("Injector DC", .1, 0, "%", 0, 100)],
        2: [("Injector DC (Sec)", .1, 0, "%", 0, 100), ("Injector Pulse Width (Actual)", .001, 0, "ms", 0, 65),
            ("ECT", 1, -50, "deg C", -50, 205)],
        3: [("IAT", 1, -50, "deg C", -20, 205), ("ECU Volts", .01, 0, "V", 0, 65), ("MAF", .1, 0, "g/s", 0, 6500)],
        4: [("Gear Position", 1, 0, "gear (8 and above: letters, numbers not documented)", 0, 0),
            ("Injector Timing", 1, 0, "deg", 0, 719), ("Ignition Timing", .1, -100, "deg", -100, 100)],
        5: [("Cam Inlet Bank 1", .1, 0, "deg", 0, 60), ("Cam Inlet Bank 2", .1, 0, "deg", 0, 60),
            ("Cam Exhaust Bank 1", -.1, 0, "deg", -60, 0)],
        6: [("Cam Exhaust Bank 2", -.1, 0, "deg", -60, 0), ("Lambda 1", .001, 0, "lambda", 0, 3),
            ("Lambda 2", .001, 0, "lambda", 0, 3)],
        7: [("Trig 1 Error Counter", 1, 0, "counts", 0, 255), ("Fault Codes", 1, 0, "code", 0, 255),
            ("Fuel Pressure", 1, 0, "kPa", 0, 6550)],
        8: [("Oil Temp", 1, -50, "deg C", -50, 205), ("Oil Pressure", 1, 0, "kPa", 0, 6550),
            ("LF Wheel Speed", .1, 0, "km/h", 0, 1000)],
        9: [("LR Wheel Speed", .1, 0, "km/h", 0, 1000), ("RF Wheel Speed", .1, 0, "km/h", 0, 1000),
            ("RR Wheel Speed", .1, 0, "km/h", 0, 1000)],
        10: [(f"Knock Level {n}", 5, 0, "units", 0, 1000) for n in (1, 2, 3)],
        11: [(f"Knock Level {n}", 5, 0, "units", 0, 1000) for n in (4, 5, 6)],
        12: [(f"Knock Level {n}", 5, 0, "units", 0, 1000) for n in (7, 8)] + [("Limits Flags", 1, 0, "bits", 0, 0)],
        13: [("APS (Main)", .1, 0, "%", 0, 100), ("% Ethanol", 1, 0, "%", 0, 100), ("Status bit field", 1, 0, "bits", 0, 0)],
    }
    texts = {"Limits Flags": lambda raw: ", ".join(ld.flag_names(raw)) or "none", "Status bit field": status_field,
             "Fault Codes": lambda raw: ld.fault_text(raw)}
    return [Sig(0, mux, 2 + 2 * k, 2, *row, False, texts.get(row[0])) for mux, vals in rows.items()
            for k, row in enumerate(vals)]


DASH2 = [Sig(i, None, b, n, *row) for i, b, n, row in [   # [help: device_specific_can_informatio]
    (0, 0, 2, ("Engine Speed", 1, 0, "rpm", 0, 15000)), (0, 2, 2, ("MGP", 1, -100, "kPa gauge", -100, 550)),
    (0, 4, 1, ("ECT", 1, -50, "deg C", -50, 205)), (0, 5, 1, ("IAT", 1, -50, "deg C", -20, 205)),
    (0, 6, 1, ("ECU Volts", .1, 0, "V", 0, 30)), (0, 7, 1, ("Oil Temp", 1, -50, "deg C", -20, 205)),
    (1, 0, 2, ("TPS", .1, 0, "%", 0, 100)), (1, 2, 2, ("Ignition Angle", .1, -100, "deg", -100, 100)),
    (1, 4, 1, ("Driven Wheel Speed", 1, 0, "km/h", 0, 1000)), (1, 5, 1, ("Oil Pressure", 10, 0, "kPa", 0, 2550)),
    (1, 6, 1, ("Fuel Pressure", 10, 0, "kPa", 0, 2550)), (1, 7, 1, ("ECU Temp", 1, -50, "deg C", -20, 205)),
    (2, 0, 2, ("Lambda 1", .001, 0, "lambda", 0, 3)), (2, 2, 2, ("Lambda 2", .001, 0, "lambda", 0, 3)),
    (2, 4, 2, ("Steering Position", .1, -3000, "deg", -3000, 3000)),
    (2, 6, 2, ("Barometric Pressure", .1, 0, "kPa", 0, 200)),
    (3, 0, 1, ("Gear Position", 1, 0, "gear", 0, 6)), (3, 1, 1, ("Fuel Cut %", 1, 0, "%", 0, 100)),
    (3, 2, 1, ("Ignition Cut %", 1, 0, "%", 0, 100)),
    (3, 3, 2, ("Injector Pulse Width (Actual)", .001, 0, "ms", 0, 65)),
    (3, 5, 1, ("Fault Code Count", 1, 0, "codes", 0, 255)), (3, 6, 2, ("Knock Level Global", 5, 0, "units", 0, 1000))]]

_S = True   # read as signed: which Gauge Extra values are signed is not stated [assumed: can-stream.md section 10]
GAUGE = [Sig(i, None, b, n, name, scale, off, unit, 0, 0, sg) for i, b, n, name, scale, off, unit, sg in [
    (0, 0, 2, "Knock Level Detected", .01, 0, "units", False),
    (0, 2, 2, "Instantaneous Fuel/Distance", .01, 0, "l/100km", False), (0, 4, 2, "Math Block 1", .1, 0, "", _S),
    (0, 6, 2, "Math Block 2", .1, 0, "", _S), (1, 0, 1, "% Ethanol", 1, 0, "%", False),
    (1, 1, 1, "Fuel Temperature", 1, -50, "deg C", False), (1, 2, 2, "Boost Target", 1, 0, "kPa", _S),
    (1, 4, 2, "Knock Level Global", 1, 0, "units", False), (1, 6, 2, "Knock Count Global", 1, 0, "counts", False),
    (2, 0, 2, "Lambda Target", .001, 0, "lambda", False), (2, 2, 2, "Lambda Correction 1", .1, -100, "%", False),
    (2, 4, 2, "Lambda Correction 2", .1, -100, "%", False), (2, 6, 2, "Traction Slip", .1, -100, "%", False),
    (3, 0, 2, "GP Temp 1", 1, -50, "deg C", False), (3, 2, 2, "GP Temp 2", 1, -50, "deg C", False),
    (3, 4, 2, "GP Temp 3", 1, -50, "deg C", False), (3, 6, 2, "GP Pressure 1", 1, 0, "kPa", _S),
    (4, 0, 2, "GP Pressure 2", 1, 0, "kPa", _S), (4, 5, 1, "Driven Wheel Speed", 1, 0, "km/h", False),
    (4, 6, 1, "Driving Wheel Speed", 1, 0, "km/h", False),
    *[(5 + (n - 1) // 4, 2 * ((n - 1) % 4), 2, f"CAN TC {n}", 1, 0, "deg C", False) for n in range(1, 9)]]]
GAUGE.insert(17, Sig(4, None, 4, 1, "GP Input Status", 1, 0, "bits", 0, 0, False, bits({0: "GP Input 1", 1: "GP Input 2"})))

LAMBDA_STATE = family("Lambda 1 Status")
LAMBDA_PROGRAMMING = (100, 101, *range(959, 967))      # must stay free [help: device_specific_can_informatio]
WIRE_ERRORS = {k: v for k, v in ld.LAMBDA_ERRORS.items() if k}
CAN_LAMBDA = [s._replace(ident=n, name=f"Lambda {n + 1} {s.name}") for n in range(8) for s in (
    Sig(0, 50, 1, 1, "Error Code", 1, 0, "", texts=one_of(WIRE_ERRORS)),
    Sig(0, 50, 2, 2, "value", .001, 0, "lambda", 0.67, 10, texts=lambda raw: "NO READING" if raw == 0 else ""),
    Sig(0, 50, 4, 2, "Temperature", 1, 0, "deg C"),
    Sig(0, 50, 6, 1, "Status", 1, 0, "", texts=one_of(LAMBDA_STATE)),
    Sig(0, 51, 2, 2, "Pump Current", .001, 0, "mA", signed=True), Sig(0, 51, 4, 2, "Battery Voltage", .01, 0, "V"),
    Sig(0, 51, 6, 2, "Heater Voltage", .01, 0, "V"))]
LAMBDA_TX = [Sig(0, 85, 2, 2, "Engine Speed", 1, 0, "rpm"),
             Sig(0, 85, 4, 2, "Absolute Exhaust Pressure", .1, 0, "kPa abs"),
             Sig(0, 85, 6, 1, "use exhaust pressure", 1, 0, "", texts=lambda raw: "off" if raw == 0 else "on")]

PIN = dict(enumerate(ld.DIGITAL_IN))        # the PDM page prints the same four [help: link_razor_pdm_can]
AUX = dict(enumerate(ld.OUTPUT[:3]))


def _pdm() -> List[Sig]:
    out = []
    for n in range(16):
        out += [Sig(0, n, 1, 1, f"CAN Aux {n + 1} status", 1, 0, "", texts=one_of(AUX)),
                Sig(0, n, 2, 2, f"CAN Aux {n + 1} Frequency", 1, 0, "Hz"),
                Sig(0, n, 4, 2, f"CAN Aux {n + 1} Duty Cycle", .01, 0, "%", 0, 100)]
    for p in range(4):
        i, k, who = 1 + 2 * p, 2 + 2 * p, f"PDM {p + 1}"
        for n in range(12):
            hp = n < 4
            pin = f"{who} HP Output {n + 1}" if hp else f"{who} ADIO {n - 3}"
            out += [Sig(i, n, 1, 1, f"{pin} status", 1, 0, "", texts=one_of(PIN)),
                    Sig(i, n, 2, 2, f"{pin} frequency", 1, 0, "Hz"),
                    Sig(i, n, 4, 2, f"{pin} duty cycle", .01, 0, "%", signed=hp),
                    Sig(i, n, 6, 2, f"{pin} " + ("current" if hp else "voltage"), .01, 0, "A" if hp else "V", signed=True)]
        out += [Sig(i, 50, 1, 1, f"{who} Temperature", 1, -50, "deg C"), Sig(i, 50, 2, 1, f"{who} Voltage", .1, 0, "V")]
        out += [Sig(k, (n - 1) // 5 if n < 16 else 2, 1 + (n - 1) % 5 if n < 16 else 6, 1, f"{who} Keypad Function {n}", 1, 0,
                    "") for n in range(1, 17)]
    return out


INJ = {0: "LS Short A", 1: "LS Short B", 2: "Timeout A", 3: "Timeout B", 4: "HS Short", 5: "Wiring Fault"}
FPF = {0: "Short", 1: "Timeout", 2: "Wiring Fault"}        # both [help: can_runtimes]
DI_DRIVER = [s._replace(ident=n, name=f"DI Driver {n + 1} {s.name}") for n in range(3) for s in (
    Sig(0, None, 0, 1, "Number of Faults", 1, 0, "faults"), Sig(0, None, 1, 1, "Inj1A/B Faults", 1, 0, "bits", texts=bits(INJ)),
    Sig(0, None, 2, 1, "Inj2A/B Faults", 1, 0, "bits", texts=bits(INJ)), Sig(0, None, 4, 1, "FP Faults", 1, 0, "bits", texts=bits(FPF)),
    Sig(0, None, 5, 1, "DCDC%", 1, 0, "%", 0, 100), Sig(0, None, 6, 1, "Battery Voltage", .1, 0, "V"),
    Sig(0, None, 7, 1, "Temperature", 1, -50, "deg C"))]
DYNO = [Sig(i, None, 2 * k, 2, *row) for i, vals in enumerate((
    [("Power", .1, 0, "hp"), ("Torque", .1, 0, "Nm"), ("Air temp", .01, 0, "deg C"), ("Baro", .1, 0, "mbar")],
    [(f"RPM{n}", .1, 0, "rpm") for n in range(4)],
    [(f"PID {n}", .01, 0, "%") for n in "PID"] + [("Engine RPM", 1, 0, "raw (divider not stated)")],
    [(f"HUB{n} torque", .1, 0, "Nm") for n in range(4)])) for k, row in enumerate(vals)]

HELP = "[help: device_specific_can_informatio]"
STREAMS: Dict[str, Stream] = {s.name: s for s in (
    Stream("generic-dash", "Transmit Generic Dash", 1000, (0,), True, _dash(), HELP,
           "Data 0 = frame number 0 to 13, Data 1 = 0; low byte first; the ID is set in PCLink (1000, 56, 1500 are usual)"),
    Stream("dash2pro", "Generic Dash 2 (mode DASH2PRO)", 1000, (0, 1, 2, 3), False, DASH2, HELP,
           "four IDs from the one entered; high byte first; fixed 20 Hz. One byte cannot hold more than 255 km/h or 25.5 V"),
    Stream("gauge-extra", "Link CAN Gauge Extra", 49, tuple(range(7)), False, GAUGE, HELP,
           "high byte first; the help says 'some' values are signed, not which: math blocks, Boost Target and GP Pressure "
           "are read as signed [assumed]"),
    Stream("can-lambda", "Link CAN-Lambda, module to ECU", 950, tuple(range(8)), False, CAN_LAMBDA,
           HELP + " [pdf: can-lambda-manual p14, p17]",
           "Data 0 = 50 or 51. Lambda 0, or a Status other than 6, is no reading. Pump current read as signed [assumed]"),
    Stream("can-lambda-tx", "Link CAN-Lambda, ECU to modules", 958, (0,), False, LAMBDA_TX,
           HELP + " [pdf: can-lambda-manual p15]", "Data 0 = 85; absolute pressure; at least 500 rpm with Run When Stalled Yes"),
    Stream("razor-pdm", "Link Razor PDM", 500, tuple(range(9)), False, _pdm(), "[help: link_razor_pdm_can]",
           "base ID: ECU to PDM; + 1, 3, 5, 7: pin status of PDM 1 to 4; + 2, 4, 6, 8: keypad values. 500 is only the "
           "vendor's example", True),
    Stream("di-driver", "Link DI Driver", 1100, (0, 1, 2), False, DI_DRIVER, "[help: di_driver_can, can_runtimes]",
           "one ID per driver; 1100 is only the vendor's example. Over temperature raises only the count", True),
    Stream("dynolyze", "DYNOLYZE dyno", 2016, (0, 1, 2, 3), False, DYNO, "[img: hmfile_hash_ffbc3f8f.png]",
           "500 kbit/s; the bus has hp, the ECU runtime Dyno Power is in kW"),
)}
NOT_DOCUMENTED = {
    "haltech-ic7": "the help lists IDs, rates and contents, the bytes are Haltech's own protocol",
    "can-aerospace": "the help gives IDs, quantities and units, no bytes or number type",
    "aim-strada": "'Transmit Link AIM MXS Strada Dash' is a mode of its own, not Generic Dash; only its name and ID 1000 "
                  "are given", "kms-display": "only the parameter list is given", "microtech": "only the name and ID",
    "keypad": "CANopen device; the help gives the ID (384 + Node Id), no bytes", "e888": "only the channels it fills",
    "user-stream": "layout chosen by the tuner: read it from the Streams tab",
}

# (first, last, extended, used by)  can-stream-2.md section 10 [help: device_specific_can_informatio]
KNOWN: List[Tuple[int, int, bool, str]] = [
    (16, 16, False, "MicroTech LTC Dash"), (20, 20, False, "MicroTech LTC Dash, custom Aux stream"),
    (32, 32, False, "KMS UEGO"), (40, 40, False, "KMS Display"), (49, 49, False, "KMS EGT"),
    (49, 55, False, "Link CAN Gauge Extra"), (56, 56, False, "Generic Dash for the Link 52mm gauge"),
    (100, 101, False, "Link CAN-Lambda programming"), (959, 966, False, "Link CAN-Lambda programming"),
    (240, 240, False, "MoTeC E888"), (405, 405, False, "CAN keypad with the default Node Id 21"),
    *[(i, i, False, "CAN Aerospace (fixed)") for i in (500, 524, 528, 532, 536, 548, 628, 630, 632, 634, 684)],
    (500, 508, False, "Link Razor PDM, vendor example"), (716, 717, False, "Haltech TCA thermocouple boxes"),
    (730, 731, False, "Haltech TCA8, other ID set"), (832, 836, False, "Haltech IC7/IC-10 to ECU"),
    (1667, 1667, False, "Haltech IC7 to ECU"),
    # only the IDs the ECU sends; the help lists others, 1000 among them, as not sent
    *[(a, b, False, "Haltech IC7 broadcast (fixed)") for a, b in (
        (0x360, 0x364), (0x368, 0x376), (0x3E0, 0x3E5), (0x3E9, 0x3EB), (0x3EE, 0x3EF), (0x469, 0x469), (0x470, 0x472), (0x477, 0x477),
        (0x6F6, 0x6F7))],
    (950, 958, False, "Link CAN-Lambda (fixed)"),
    (1000, 1000, False, "Generic Dash, or Transmit Link AIM MXS Strada Dash"), (1000, 1003, False, "Generic Dash 2 (DASH2PRO)"),
    (1100, 1102, False, "Link DI Driver, vendor example"), (1120, 1121, False, "MoTeC LTC, LTCD"),
    (1500, 1501, False, "Toucan dash"), (1520, 1520, False, "MoTeC dash, MoTeC's own standard"),
    (1536, 1536, False, "EFI Technology Xw4 Lambda"), (1552, 1553, False, "ECUMaster 8Ch EGT to CAN"),
    (1600, 1601, False, "ECUMaster CAN Switch Board V3"), (1603, 1603, False, "ECUMaster CAN Switch Board V3"),
    (1728, 1729, False, "Mainline dyno to ECU"), (1797, 1799, False, "CANchecked TCCxx"),
    (2016, 2019, False, "DYNOLYZE dyno"), (218038273, 218038274, True, "Ecotrons ALM"),
    (384, 386, True, "AEM X-Series UEGO gauge"), (47616, 47617, True, "AEM EGT 30-2224"),
]


def owners(cid: int, ext: bool) -> List[str]:
    return [who for a, b, x, who in KNOWN if x == ext and a <= cid <= b]


def show_id(cid: int, ext: bool = False) -> str:
    return f"{cid} (0x{cid:X}{' extended' if ext else ''})"


def parse_id(text: str, what: str = "ID") -> Tuple[int, bool]:
    t = text.strip().lower()
    hexa = t.startswith("0x")
    ext = t.endswith("x") and not t == "0x"
    t = t[:-1] if ext else t
    try:
        cid = int(t, 16 if hexa else 10)
    except ValueError:
        die(f"{what} '{text}': decimal digits or 0x... expected (an x at the end for a 29 bit ID)")
    if not 0 <= cid < 1 << 29:
        die(f"{what} '{text}': outside the CAN range")
    return cid, ext or cid > 0x7FF


def stream_key(name: str) -> str:
    return name.strip().lower().replace("_", "-").replace(" ", "-")


def parse_stream(text: str) -> Tuple[Stream, int]:
    name, _, rest = text.partition("@")
    key = stream_key(name)
    if key in NOT_DOCUMENTED:
        die(f"{key} cannot be decoded: {NOT_DOCUMENTED[key]}")
    if key not in STREAMS:
        die(f"no stream '{name}'. Documented: {', '.join(STREAMS)}. Not decodable: {', '.join(NOT_DOCUMENTED)}")
    st = STREAMS[key]
    if not rest and st.free:
        die(f"{key}: the ID is a free choice ({st.base} is only the vendor's example): write {key}@ID with the ID of the "
            f"CAN Setup window")
    base, ext = parse_id(rest, f"{key} ID") if rest else (st.base, False)
    if ext:
        die(f"{key}: the help describes it with normal 11 bit IDs")
    return st, base


class Frame(NamedTuple):
    t: Optional[float]
    bus: str
    id: int
    ext: bool
    data: bytes


LINE_LOG = re.compile(r"^\s*(?:\((\d+(?:\.\d+)?)\)\s+)?(?:(\S+)\s+)?([0-9A-Fa-f]{1,8})#([0-9A-Fa-f. ]*)\s*[RT]?\s*$")
# candump -x puts the direction and two flags before the ID: 'can0  RX - -  3E8   [8]  08 00 ...'
LINE_SCREEN = re.compile(r"^\s*(?:\((\d+(?:\.\d+)?)\)\s+)?(\S+)\s+(?:(?:TX|RX)\S*\s+(?:\S+\s+){0,2})?([0-9A-Fa-f]{1,8})\s+"
                         r"\[(\d+)\]\s*((?:[0-9A-Fa-f]{2}\s*)*)(?:'.*)?$")


def parse_line(line: str) -> Optional[Frame]:
    m = LINE_LOG.match(line)
    if m:
        t, bus, cid, body = m.groups()
        body = re.sub(r"[. ]", "", body)
        if len(body) % 2 or len(body) > 16:
            return None
        return Frame(float(t) if t else None, bus or "", int(cid, 16), len(cid) > 3, bytes.fromhex(body))
    m = LINE_SCREEN.match(line)
    if m:
        t, bus, cid, dlc, body = m.groups()
        data = bytes.fromhex(re.sub(r"\s", "", body))
        if len(data) != int(dlc) or len(data) > 8:
            return None
        return Frame(float(t) if t else None, bus, int(cid, 16), len(cid) > 3, data)
    return None


def read_capture(path: str) -> Tuple[List[Frame], int]:
    raw = ld.read_file(path, MAX_CAPTURE, "capture")
    if b"\0" in raw[:4096]:
        die(f"{path}: a binary file; export the capture as text (candump -L)")
    frames, bad = [], 0
    for line in raw.decode("utf-8", "replace").splitlines():
        if not line.strip() or line.lstrip().startswith(("#", ";", "//")):
            continue
        f = parse_line(line)
        if f is None:
            bad += 1
        else:
            frames.append(f)
    if not frames:
        die(f"{path}: no frame found in {bad} lines; formats: link_can.py --help")
    return frames, bad


def on_bus(frames: List[Frame], bus: Optional[str]) -> List[Frame]:
    if bus:
        got = [f for f in frames if f.bus == bus]
        if not got:
            die(f"no frame on bus '{bus}'; in the capture: {', '.join(sorted({f.bus for f in frames}))}")
        return got
    return frames


OBD_SERVICES = (*range(0x01, 0x0B), 0x10, 0x11, 0x14, 0x19, 0x22, 0x27, 0x3E)


def obd_request(d: bytes) -> bool:
    """An ISO 15765 request: length, service, data, then equal filler bytes; or a flow control frame."""
    if len(d) >= 3 and d[0] in (0x30, 0x31, 0x32):
        return len(set(d[3:])) <= 1
    return len(d) >= 2 and 1 <= d[0] <= 5 and d[0] < len(d) and d[1] in OBD_SERVICES and len(set(d[d[0] + 1:])) <= 1


def guess(frames: Sequence[Frame]) -> Tuple[List[Tuple[Stream, int]], List[str]]:
    """Streams at their usual IDs, and what was assumed."""
    seen: Dict[int, List[bytes]] = {}
    for f in frames:
        if not f.ext:
            seen.setdefault(f.id, []).append(f.data)
    out, notes = [], []
    for base in (1000, 56, 1500):
        if base not in seen:
            continue
        looks = all(len(d) == 8 and d[0] <= 13 and d[1] == 0 for d in seen[base])
        near = base == 1000 and any(i in seen for i in (1001, 1002, 1003))
        # a DASH2PRO with the engine stopped also sends 00 00 first, but only Generic Dash counts Data 0
        counts = looks and len({d[0] for d in seen[base]}) > 1
        if near and not counts:
            out.append((STREAMS["dash2pro"], base))
            notes.append("1000 to 1003 taken as dash2pro, as 1001 to 1003 are used too (Haltech IC7 also sends on them)")
        elif looks:
            out.append((STREAMS["generic-dash"], base))
            notes.append(f"{show_id(base)} taken as generic-dash: Data 0 is 0 to 13 and Data 1 is 0 in every frame"
                         + ("; 1001 to 1003 are from another sender (Haltech IC7 sends on them)" if near else ""))
        else:
            notes.append(f"{show_id(base)} is not a Generic Dash (Data 0 above 13 or Data 1 not 0): not decoded"
                         + ("; an AiM Strada stream on 1000 has no documented bytes" if base == 1000 else ""))
    if sum(1 for i in range(49, 56) if i in seen) >= 2:
        out.append((STREAMS["gauge-extra"], 49))
        notes.append("49 to 55 taken as gauge-extra")
    elif 49 in seen:
        notes.append(f"{show_id(49)} alone: Gauge Extra or a KMS EGT box; name it with --stream gauge-extra to decode")
    if any(950 <= i <= 957 for i in seen):
        out.append((STREAMS["can-lambda"], 950))
    if 958 in seen:
        out.append((STREAMS["can-lambda-tx"], 958))
    dyno = [d for i in range(2016, 2020) for d in seen.get(i, ())]
    if dyno and (any(i == 0x7DF or 0x7E8 <= i <= 0x7EF for i in seen) or all(obd_request(d) for d in dyno)):
        notes.append("2016 to 2019 (0x7E0 to 0x7E3) taken as OBD-II requests of a scan tool: not decoded; name a dyno "
                     "with --stream dynolyze")
    elif dyno:
        out.append((STREAMS["dynolyze"], 2016))
        notes.append("2016 to 2019 taken as dynolyze; OBD-II requests of a scan tool use the same IDs (0x7E0 to 0x7E3)")
    return out, notes


def raw_value(s: Sig, data: bytes, little: bool) -> Optional[int]:
    if len(data) < s.byte + s.size:
        return None
    return int.from_bytes(data[s.byte:s.byte + s.size], "little" if little else "big", signed=s.signed)


def value_text(s: Sig, raw: int) -> str:
    v = raw * s.scale + s.offset
    text = s.texts(raw) if s.texts else ""
    out = f"{fmt(v)}{' ' + s.unit if s.unit and s.unit != 'bits' else ''}"
    if s.unit == "bits":
        return f"0x{raw:0{2 * s.size}X}: {text}"
    if s.lo != s.hi and not s.lo - 1e-9 <= v <= s.hi + 1e-9 and not text:
        text = f"outside the documented {fmt(s.lo)} to {fmt(s.hi)}"
    return out + (f": {text}" if text else "")


@functools.lru_cache(maxsize=None)
def by_ident(name: str) -> Dict[int, List[Sig]]:
    out: Dict[int, List[Sig]] = {}
    for s in STREAMS[name].sigs:
        out.setdefault(s.ident, []).append(s)
    return out


def decode_frame(f: Frame, use: Sequence[Tuple[Stream, int]]) -> List[Tuple[Stream, Sig, int]]:
    out = []
    for st, base in use:
        if f.ext or f.id - base not in st.ids:
            continue
        for s in by_ident(st.name).get(f.id - base, ()):
            if s.mux is None or (f.data and f.data[0] == s.mux):
                raw = raw_value(s, f.data, st.little)
                if raw is not None:
                    out.append((st, s, raw))
    return out


def no_reading(st: Stream, s: Sig, f: Frame, raw: int) -> bool:
    """Lambda of a CAN-Lambda module counts only if it is not 0 and Status is 6 Operating (can-stream-2.md section 3)."""
    return st.name == "can-lambda" and s.unit == "lambda" and (raw == 0 or len(f.data) > 6 and f.data[6] != 6)


def cmd_layout(args) -> int:
    if not args.stream:
        rows = [[s.name, s.title, f"{s.base}" + (f" to {s.base + s.ids[-1]}" if len(s.ids) > 1 else "")
                 + (" (example, free)" if s.free else ""), "low byte first" if s.little else "high byte first"]
                for s in STREAMS.values()]
        print(f"{len(rows)} streams are documented byte by byte")
        print(text_table(rows, ["stream", "PCLink name", "usual ID (decimal)", "byte order"]))
        print("not decodable:\n" + "\n".join(f"  {k}: {v}" for k, v in NOT_DOCUMENTED.items()))
        return 0
    st, base = parse_stream(args.stream if "@" in args.stream or args.stream not in STREAMS else
                            f"{args.stream}@{STREAMS[args.stream].base}")
    if args.json:
        ld.print_json({"stream": st.name, "base": base, "byte_order": "little" if st.little else "big", "source": st.source,
                       "signals": [{"id": base + s.ident, "data0": s.mux, "byte": s.byte, "bytes": s.size, "name": s.name,
                                    "scale": s.scale, "offset": s.offset, "unit": s.unit, "signed": s.signed}
                                   for s in st.sigs]})
        return 0
    print(f"{st.title}: base ID {show_id(base)}, {'low' if st.little else 'high'} byte first, "
          f"value = raw x scale + offset {st.source}")
    print(st.note)
    rows = [[str(base + s.ident), "-" if s.mux is None else str(s.mux),
             str(s.byte) if s.size == 1 else f"{s.byte}-{s.byte + s.size - 1}", s.name, fmt(s.scale), fmt(s.offset),
             s.unit or "-", "signed" if s.signed else ""] for s in st.sigs]
    print(text_table(rows, ["ID", "Data 0", "bytes", "signal", "scale", "offset", "unit", ""]))
    return 0


def cmd_decode(args) -> int:
    bad = 0
    if len(args.input) == 1 and "#" not in args.input[0]:
        if not Path(args.input[0]).is_file():
            die(f"{args.input[0]}: no such file, and not a frame like 3E8#0000AB0364000000 (ID in hex)")
        frames, bad = read_capture(args.input[0])
        frames = on_bus(frames, args.bus)
    else:
        frames = []
        for text in args.input:
            f = parse_line(text)
            if f is None:
                die(f"'{text}' is not a frame like 3E8#0000AB0364000000 (ID in hex, up to 8 bytes)")
            frames.append(f)
    if args.stream:
        use, notes = [parse_stream(s) for s in args.stream], []
    else:
        use, notes = guess(frames)
    taken: Dict[int, str] = {}
    for st, base in use:
        for i in st.ids:
            if base + i in taken:
                die(f"{st.name} and {taken[base + i]} both claim ID {show_id(base + i)}")
            taken[base + i] = st.name
    hits = [(f, decode_frame(f, use)) for f in frames]
    known = sum(1 for _, h in hits if h)
    left = sorted({(f.id, f.ext) for f, h in hits if not h})
    single = len(frames) <= 4 or args.frames
    data = []
    lines: List[str] = []
    if single:
        for n, (f, h) in enumerate(hits[:args.limit]):
            if h:
                lines.append(f"{'' if f.t is None else fmt(f.t, 4) + ' s  '}ID {show_id(f.id, f.ext)} {f.data.hex(' ').upper()}: "
                             f"{h[0][0].name}" + (f" frame {f.data[0]}" if h[0][1].mux is not None else ""))
            for st, s, raw in h:
                void = no_reading(st, s, f, raw)
                lines.append(f"  {s.name} = " + (f"NO READING (raw {raw}; 0, or Status not 6)" if void else value_text(s, raw)))
                data.append({"t": f.t, "id": f.id, "stream": st.name, "signal": s.name, "raw": raw,
                             "value": None if void else raw * s.scale + s.offset, "unit": s.unit,
                             "text": "NO READING" if void else s.texts(raw) if s.texts else None})
        if len(hits) > args.limit:
            lines.append(f"{len(hits) - args.limit} more frames (--limit)")
    else:
        acc: Dict[Tuple[int, str], list] = {}
        for f, h in hits:
            for st, s, raw in h:
                e = acc.setdefault((f.id, s.name), [s, 0, 0, None, None, None])
                e[1] += 1
                if no_reading(st, s, f, raw):
                    e[2], e[5] = e[2] + 1, None
                else:
                    e[3], e[4], e[5] = raw if e[3] is None else min(e[3], raw), raw if e[4] is None else max(e[4], raw), raw
        rows, empty = [], []
        for (cid, name), (s, n, void, lo, hi, last) in acc.items():
            a, b = (None, None) if lo is None else sorted((lo * s.scale + s.offset, hi * s.scale + s.offset))
            rows.append([str(cid), name, str(n), fmt(a), fmt(b), "NO READING" if last is None else value_text(s, last)])
            data.append({"id": cid, "signal": name, "frames": n, "no_reading": void, "min": a, "max": b,
                         "last": None if last is None else last * s.scale + s.offset, "unit": s.unit})
            if void:
                empty.append(f"{name}: no reading in {void} of {n} frames (0, or Status not 6), left out of min and max")
        if rows:
            lines += [text_table(rows, ["ID", "signal", "frames", "min", "max", "last"])] + empty
    if args.json:
        ld.print_json({"frames": len(frames), "decoded": known, "unparsed_lines": bad, "assumed": notes, "signals": data,
                       "not_decoded_ids": [i for i, _ in left]})
        return 0
    print(f"{known} of {len(frames)} frames decoded" + (f" as {', '.join(dict.fromkeys(st.name for st, _ in use))}" if known
                                                        else ""))
    print("\n".join(lines + [f"assumed: {n}" for n in notes]))
    if left:
        print("not decoded: " + ", ".join(show_id(i, x) + (f" [{'; '.join(owners(i, x))}]" if owners(i, x) else "")
                                          for i, x in left[:12]) + (f" and {len(left) - 12} more" if len(left) > 12 else ""))
        print("name a stream at its ID with --stream NAME@ID (decimal, or 0x...)")
    if bad:
        print(f"{bad} lines were not frames and were skipped")
    return 0


def cmd_summary(args) -> int:
    frames, bad = read_capture(args.capture)
    frames = on_bus(frames, args.bus)
    use, notes = guess(frames)
    by: Dict[Tuple[int, bool], List[Frame]] = {}
    for f in frames:
        by.setdefault((f.id, f.ext), []).append(f)
    rows, data = [], []
    for (cid, ext), fs in sorted(by.items()):
        ts = [f.t for f in fs if f.t is not None]
        hz = (len(ts) - 1) / (ts[-1] - ts[0]) if len(ts) > 1 and ts[-1] > ts[0] else None
        length = max(len(f.data) for f in fs)
        moving = [b for b in range(length) if len({f.data[b] for f in fs if len(f.data) > b}) > 1]
        name = next((st.name for st, base in use if not ext and cid - base in st.ids), "")
        who = f"read as {name}" if name else "; ".join(owners(cid, ext)) or "-"
        rows.append([show_id(cid, ext), str(len(fs)), fmt(hz, 1), str(length), ",".join(map(str, moving)) or "none", who])
        data.append({"id": cid, "extended": ext, "frames": len(fs), "hz": hz, "length": length, "changing_bytes": moving,
                     "decoded_as": name or None, "documented_users": owners(cid, ext)})
    if args.json:
        ld.print_json({"frames": len(frames), "ids": data, "assumed": notes, "unparsed_lines": bad})
        return 0
    print(f"{len(frames)} frames, {len(by)} IDs" + (f", {bad} other lines skipped" if bad else ""))
    print(text_table(rows, ["ID", "frames", "Hz", "bytes", "changing", "documented user of this ID"]))
    print("\n".join(f"assumed: {n}" for n in notes))
    print("a documented user is a default ID, not a proof of the device")
    return 0


def cmd_conflicts(args) -> int:
    use: List[Tuple[str, int, bool]] = []          # name, id, extended
    for text in args.ecu or []:
        st, base = parse_stream(text) if stream_key(text.partition("@")[0]) in STREAMS else (None, 0)
        if st is not None:
            use += [(f"ECU {st.name}", base + i, False) for i in st.ids]
            if st.name == "can-lambda" and not any(stream_key(t).startswith("can-lambda-tx") for t in args.ecu):
                use.append(("ECU can-lambda (transmit to the modules)", 958, False))
            continue
        name, _, chosen = text.partition("@")
        name = stream_key(name)
        prefix = {"haltech-ic7": "Haltech IC7", "can-aerospace": "CAN Aerospace", "aim-strada": "Generic Dash, or Transmit",
                  "kms-display": "KMS Display", "microtech": "MicroTech"}.get(name)
        if prefix is None:
            die(f"--ecu {text}: write {', '.join(STREAMS)}, haltech-ic7, can-aerospace, aim-strada, kms-display, microtech, "
                f"with @ID where you chose one; other channels as --device NAME=ID")
        ids = [(i, x) for a, b, x, who in KNOWN if who.startswith(prefix) for i in range(a, b + 1)]
        if chosen:
            if name in ("haltech-ic7", "can-aerospace"):
                die(f"--ecu {text}: the IDs of {name} are fixed, the ID in the CAN Setup window does not move them: write "
                    f"--ecu {name}")
            ids[0] = parse_id(chosen, f"{name} ID")        # the first is the stream itself
        use += [(f"ECU {name}", i, x) for i, x in ids]
    for text in args.device or []:
        name, _, rest = text.rpartition("=")
        for part in rest.split(","):
            a, dash, b = part.partition("-")
            lo, x = parse_id(a, "--device")
            hi = parse_id(b, "--device")[0] if dash else lo
            x = x or b.strip().lower().endswith("x")        # 384-386x is 384x-386x; an end above 2047 alone is not
            if hi < lo or hi - lo > 64:
                die(f"--device {text}: a range of at most 65 rising IDs expected")
            use += [(name or f"device {show_id(lo, x)}", i, x or i > 0x7FF) for i in range(lo, hi + 1)]
    if not use:
        die("give the streams set in the ECU with --ecu STREAM@ID and your devices with --device NAME=ID[,ID,A-B]")
    by: Dict[Tuple[int, bool], List[str]] = {}
    for name, i, x in use:
        by.setdefault((i, x), []).append(name)
    if any(n.startswith("ECU can-lambda") for n, _, _ in use):
        for (i, x), names in by.items():
            if i in LAMBDA_PROGRAMMING and not x and any(not n.startswith("ECU can-lambda") for n in names):
                names.append("Link CAN-Lambda programming (must stay free)")
    clash = [(i, x, names) for (i, x), names in sorted(by.items()) if len(names) > 1]
    hints = []
    for (i, x), names in sorted(by.items()):
        others = [w for w in owners(i, x)]
        device = [n for n in names if not n.startswith("ECU ")]
        if device and others and len(names) == 1:
            hints.append((i, x, device[0], others))
    if args.json:
        ld.print_json({"conflicts": [{"id": i, "extended": x, "users": n} for i, x, n in clash],
                       "documented_defaults": [{"id": i, "device": d, "also": o} for i, _, d, o in hints]})
        return 1 if clash else 0
    print(f"{len(clash)} ID(s) used twice" if clash else f"no clash among {len(by)} IDs")
    if clash:
        print("\n".join(f"  {show_id(i, x)}: {' / '.join(dict.fromkeys(n))}" for i, x, n in clash))
    if hints:
        print("your devices on an ID that is the documented default of something else (a problem only if that is on the "
              "bus as well):")
        print("\n".join(f"  {show_id(i, x)}: {d}; default of {'; '.join(o)}" for i, x, d, o in hints))
    if any(n.startswith("ECU ") for n, _, _ in use):
        print("two receive streams that fill the same CAN DI, CAN An or CAN TC number clash without sharing an ID; that is "
              "not checked here")
    return 1 if clash else 0


def build_parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="link_can.py", description=__doc__, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True)
    bus = argparse.ArgumentParser(add_help=False)
    bus.add_argument("--bus", help="only this interface of the capture, for example can0")
    p = ld.add_command(sub, "layout", "print a documented stream, or the list of streams",
                       "link_can.py layout generic-dash@1500", cmd_layout)
    p.add_argument("stream", nargs="?", metavar="STREAM[@ID]")
    p = ld.add_command(sub, "decode", "decode frames or a capture", "link_can.py decode 3E8#080078005E01E803", cmd_decode, [bus])
    p.add_argument("input", nargs="+", metavar="FRAME|CAPTURE", help="frames as ID#DATA (hex), or one text file")
    p.add_argument("--stream", action="append", metavar="NAME[@ID]", help="stream and its base ID, repeatable (default: "
                   "the usual IDs, see link_can.py --help)")
    p.add_argument("--frames", action="store_true", help="print every frame instead of a value range per signal")
    p.add_argument("--limit", type=int, default=50, help="frames printed (default 50)")
    p = ld.add_command(sub, "summary", "IDs, rates and changing bytes of a capture", "link_can.py summary drive.log",
                       cmd_summary, [bus])
    p.add_argument("capture", metavar="CAPTURE")
    p = ld.add_command(sub, "conflicts", "ID clashes between ECU streams and devices", "link_can.py conflicts --ecu "
                       "generic-dash@1000 --ecu can-lambda --device 'EGT box=1552-1553' --device 0x3E8", cmd_conflicts)
    p.add_argument("--ecu", action="append", metavar="STREAM[@ID]", help="a stream set in the ECU's CAN Setup, repeatable")
    p.add_argument("--device", action="append", metavar="[NAME=]ID[,ID,A-B]", help="IDs a device uses, repeatable")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    return ld.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())
