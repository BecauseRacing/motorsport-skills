#!/usr/bin/env python3
"""Shared module of the Link G4X/G5 scripts: file readers, channel names, units, state and fault tables.

Not a command. Used by link_log.py, link_table.py and link_can.py. Offline, standard library only.

Readers
  read_log(path)        CSV export of PCLink, native .llg5 (G5), .llgx (G4X, UNTESTED: no sample was
                        available, third parties report the same layout) and .llg (G4+, out of scope, read
                        because the block layout is the same)
  read_lte(path)        one exported table (XML)
  Rtcr(folder)          DefaultParameterConfig.rtcr of a PCLink folder: DataId, internal name, gauge limits

Tune files (.pclx, .pcl5, .lcs) are encrypted. They are refused with what to export instead.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import itertools
import json
import os
import re
import struct
import sys
from array import array
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, NoReturn, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts

NAN = float("nan")
MAX_LOG = 1024 * 1024 * 1024
MAX_XML = 32 * 1024 * 1024
MAX_ROWS = 6_000_000


class ToolError(Exception):
    """Bad input: printed as one line, exit code 2."""


def die(msg: str) -> NoReturn:
    raise ToolError(msg)


def finite(v) -> bool:
    return isinstance(v, (int, float)) and v - v == 0


def fmt(v, digits: int = 3) -> str:
    if v is None or not finite(v):
        return "-"
    if v and abs(v) < 10 ** -digits:
        return "0" if abs(v) < 1e-9 else f"{v:.2g}"
    text = f"{v:.{digits}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


_NUMERIC = re.compile(r"^[-+]?[\d.]+(/[\d.]+)?$|^[-.]?$")


def text_table(rows: List[List[str]], header: List[str]) -> str:
    """Columns of numbers to the right, text to the left."""
    out = []
    right = [i > 0 and all(_NUMERIC.match(r[i]) for r in rows) for i in range(len(header))]
    widths = [max(len(r[i]) for r in [header] + rows) for i in range(len(header))]
    for r in [header] + rows:
        out.append("  ".join(c.rjust(w) if k else c.ljust(w) for c, w, k in zip(r, widths, right)).rstrip())
    return "\n".join(out)


# ============================================================================ files that cannot be read

NOT_READABLE = {  # [help: file_types]; entropy 8 bits per byte in every sample seen
    ".pclx": "a G4X tune file", ".pcl5": "a G5 tune file", ".pclr": "a G4+ tune file (older ECU, out of scope)",
    ".lcs": "a CAN stream file", ".pdmc": "a Razor PDM configuration", ".lfp": "a firmware package",
    ".cfgr": "a PCLink data file",
}
INSTEAD = {
    ".lcs": "Ask for a screenshot of the Streams tab of the CAN Setup window",
}
EXPORT_HINT = ("It is encrypted and not read by these scripts. Ask for what the question needs: a table as .lte "
               "(right click the table > Import/Export > Export to File), the log as .llgx/.llg5 or CSV "
               "(Logging > Export), or a screenshot of the settings page")


def refuse_encrypted(path) -> None:
    ext = Path(path).suffix.lower()
    if ext in NOT_READABLE:
        hint = EXPORT_HINT if ext not in INSTEAD else f"It is encrypted and not read here. {INSTEAD[ext]}"
        die(f"{path}: this is {NOT_READABLE[ext]}. {hint}")


def read_file(path, limit: int, what: str = "file") -> bytes:
    """All bytes of an input; refuses encrypted tune files, a missing file and one over `limit` bytes."""
    refuse_encrypted(path)
    p = Path(path)
    if not p.is_file():
        die(f"{path}: no such file")
    if p.stat().st_size > limit:
        die(f"{path}: larger than {limit >> 20} MB, too large for a {what}")
    return p.read_bytes()


def parse_xml(raw: bytes, path) -> ET.Element:
    if b"<!DOCTYPE" in raw[:4096] or b"<!ENTITY" in raw:
        die(f"{path}: has a document type definition, which a Link file never has; not read")
    try:
        return ET.fromstring(raw)
    except ET.ParseError as e:
        die(f"{path}: not readable XML ({e})")


def new_file(path, inputs: Sequence = ()) -> Path:
    """A path that may be written: must not exist and must not be an input."""
    out = Path(path)
    if any(out.resolve() == Path(i).resolve() for i in inputs):
        die(f"{out}: is an input; write to another file")
    if out.exists() or out.is_symlink():
        die(f"{out}: exists; these scripts never overwrite")
    return out


def write_new(path, data: bytes, inputs: Sequence = ()) -> Path:
    out = new_file(path, inputs)
    with open(out, "xb") as fh:
        fh.write(data)
    return out


# ============================================================================ units

# unit text -> (quantity, factor, offset): base value = value x factor + offset.
# Base units as the native log stores them: kPa, C, lambda, km/h.  [assumed: the native samples hold MAP 60.5,
# ECT 89.2, Lambda 0.92 whatever the display units]  Choices of the PCLink options [help: options].
UNITS: Dict[str, Tuple[str, float, float]] = {
    "kpa": ("pressure", 1.0, 0.0), "psi": ("pressure", 6.894757, 0.0), "bar": ("pressure", 100.0, 0.0),
    "mpa": ("pressure", 1000.0, 0.0), "°c": ("temperature", 1.0, 0.0), "c": ("temperature", 1.0, 0.0),
    "°f": ("temperature", 5 / 9, -160 / 9), "f": ("temperature", 5 / 9, -160 / 9),
    "lambda": ("lambda", 1.0, 0.0), "λ": ("lambda", 1.0, 0.0), "la": ("lambda", 1.0, 0.0),
    "kph": ("speed", 1.0, 0.0), "km/h": ("speed", 1.0, 0.0), "mph": ("speed", 1.609344, 0.0),
}
BASE_UNIT = {"pressure": "kPa", "temperature": "C", "lambda": "lambda", "speed": "km/h"}
NATIVE_QUANTITY = {"pressure": "kPa", "temperature": "C", "lambda": "lambda", "speed": "km/h", "distance": "km"}
STOICH = 14.7  # used for a plausibility window only, never to print a converted value


class Channel:
    """One logged value. `values` are in `unit` as the file has them; `times` in s."""

    __slots__ = ("name", "unit", "id", "times", "values", "index", "period", "dup", "mark")

    def __init__(self, name: str, unit: str, times, values, cid: int = 0, index: int = 0, period: float = 0.0):
        self.name = " ".join(name.split())   # headings carry stray double spaces: 'CL Lambda  Fuel  Corr.'
        self.unit = unit.strip()             # and units a leading one: ' BTDC'
        self.id, self.times, self.values, self.index, self.period = cid, times, values, index, period
        self.dup = 0                         # n-th channel with this name, from 1; 0 = the name is unique
        self.mark = ""                       # what the label adds: 'state', 'value', or the number where neither is unique

    @property
    def quantity(self) -> str:
        return UNITS.get(self.unit.lower(), ("afr" if self.unit.upper() == "AFR" else "", 1, 0))[0]

    @property
    def label(self) -> str:
        return f"{self.name}#{self.mark}" if self.dup else self.name

    @property
    def base(self) -> str:
        """The name without the user label: 'An Volt 3 - MAP' -> 'An Volt 3'."""
        return self.name.split(" - ")[0]


def to_base(c: Channel) -> Tuple[float, float]:
    """(factor, offset) from the unit of the file to the base unit; (1, 0) for a unit without conversion."""
    return UNITS.get(c.unit.lower(), ("", 1.0, 0.0))[1:]


def need(c: Channel, quantity: str) -> Tuple[float, float]:
    """Like to_base, but refuses a unit that is not the expected quantity instead of guessing."""
    if c.quantity != quantity:
        die(f"channel '{c.label}' has the unit '{c.unit or 'none'}', expected a {quantity} unit "
            f"({', '.join(k for k, v in UNITS.items() if v[0] == quantity)}); not guessed")
    return to_base(c)


# ============================================================================ channel names

# alias -> candidate names in order. Names as the exports write them [web: sample-pc-log-csv] and as the help
# writes them [help: runtime_values]. '#state' / '#value' picks one of two channels with the same name.
ALIASES: Dict[str, Tuple[str, ...]] = {
    "rpm": ("Engine Speed",), "map": ("MAP",), "mgp": ("MGP",), "bap": ("BAP",), "tps": ("TPS (Main)",),
    "aps": ("APS (Main)",), "ect": ("ECT",), "iat": ("IAT",), "vbat": ("Batt Voltage", "Battery Voltage"),
    "lambda1": ("Lambda 1",), "lambda2": ("Lambda 2",), "lambda": ("Lambda Avg", "Lambda 1"),
    "target": ("AFR/Lambda Target",), "cl": ("CL Lambda Fuel Corr.",), "cl2": ("CL Lambda Fuel Corr. 2",),
    "lt": ("CL Lambda LT corr.",), "lt2": ("CL Lambda LT corr. 2",), "clstate": ("CL Lambda Status 1",),
    "fuelcut": ("% Fuel Cut", "Percentage Fuel Cut"), "igncut": ("% Ignition Cut", "Percentage Ignition Cut"),
    "ign": ("Ignition Angle",), "duty": ("Injector Duty Cycle",), "pw": ("Injection Actual PW",),
    "epw": ("Injection Effective PW",), "accel": ("Accel Fuel",), "tpsdelta": ("TPS Delta",),
    "mapdelta": ("MAP Delta",), "fuelpress": ("Fuel Pressure",), "oilpress": ("Oil Pressure",),
    "ve": ("Fuel Table 1#value",), "gear": ("Gear",), "trigerr": ("Trig1 Err Counter", "Trigger 1 Error Counter"),
    "flags": ("Limits Flags Word",), "faults": ("Fault Codes",), "warmup": ("Warm Up Enrichment",),
    "running": ("Engine Running Time",),
}
# DataId -> name on screen and in exports, for table axes. [pclink: DefaultParameterConfig.rtcr] has the ids; the
# names 1000 to 3042 were read next to their id in the native samples. A name marked * comes from the rtcr only.
AXIS_NAMES: Dict[int, str] = {
    1000: "Engine Speed", 1001: "MAP", 1004: "ECT", 1011: "IAT", 1012: "Oil Pressure", 1013: "Fuel Pressure",
    1014: "Oil Temperature", 1015: "Fuel Temperature", 1078: "TPS (Main)", 1081: "Batt Voltage", 1091: "MGP",
    1650: "APS (Main)", 1653: "E-Throttle 1 Target", 2398: "Differential Fuel Pressure", 2936: "AFR/Lambda Target",
    3001: "Charge Temperature", 3042: "Lambda Avg", 3730: "Multi Fuel Blend", 2587: "Gear", 2662: "Slip",
}
AXIS_UNITS: Dict[str, str] = {  # base unit of an axis. An .lte holds no unit [assumed: base units]
    "Engine Speed": "RPM", "MAP": "kPa", "MGP": "kPa", "ECT": "C", "IAT": "C", "Oil Pressure": "kPa",
    "Fuel Pressure": "kPa", "Oil Temperature": "C", "Fuel Temperature": "C", "TPS (Main)": "%", "APS (Main)": "%",
    "Batt Voltage": "V", "Differential Fuel Pressure": "kPa", "AFR/Lambda Target": "lambda",
    "Charge Temperature": "C", "Lambda Avg": "lambda", "Multi Fuel Blend": "%", "E-Throttle 1 Target": "%",
}


def _key(text: str) -> str:
    return " ".join(text.lower().split())


def find(channels: Sequence[Channel], key: str, loose: bool = False) -> Optional[Channel]:
    """Match by alias, exact name, name without case, name without its user label, then a unique prefix.

    The prefix only with `loose`, for names a person typed: a script that asks for 'Fuel Pressure' must not get
    'Fuel Pressure Target'.

    'Name#state' takes the channel without unit, 'Name#value' the one with a unit, 'Name#2' the second one of
    that name, '@1001' the parameter id (native logs only). Two channels with one name and no selector: the one
    with a unit. A prefix that fits several names is an error, not a guess;
    a selector needs the whole name.
    """
    key = key.strip().strip('"')
    if key.startswith("@") and key[1:].isdigit():
        return next((c for c in channels if c.id == int(key[1:])), None)
    names = ALIASES.get(key.lower(), ())
    if names and key.lower() != names[0].lower() and not any(c.name == key for c in channels):
        for name in names:
            c = find(channels, name)
            if c is not None:
                return c
        return None
    m = re.match(r"(.*)#(state|value|\d+)$", key, re.I)
    sel = m.group(2).lower() if m and not any(c.name == key for c in channels) else ""
    want = " ".join((m.group(1) if sel else key).split())
    low = want.lower()
    for hits in ([c for c in channels if c.name == want], [c for c in channels if c.name.lower() == low],
                 [c for c in channels if c.base.lower() == low]):
        if sel.isdigit():
            if hits:
                return hits[int(sel) - 1] if 0 < int(sel) <= len(hits) else None
        elif sel:
            hits = [c for c in hits if bool(c.unit) == (sel == "value")]
        if hits:
            return next((c for c in hits if c.unit), hits[0])
    if sel or low in ALIASES or not loose:
        return None      # 'MAP' without a MAP channel must not become 'MAP Limit', nor 'MAP Limit#value' the status
    # of channels with one name the last one stays in the dict: the first with a unit, as for a whole name
    ranked = sorted(reversed(channels), key=lambda c: bool(c.unit))
    starts = {c.name: c for c in ranked if c.name.lower().startswith(low)}
    if len(starts) == 1:
        return next(iter(starts.values()))
    if len(starts) > 1 and len(low) > 2:
        die(f"'{key}' fits {len(starts)} channels: {', '.join(sorted(starts)[:8])}; write the whole name, "
            f"inside --where in its own quotes")
    return None


# ============================================================================ states

# Number of a state. The numberings differ by function, so every family has its own table.
# 'doc': the help prints the numbers, for data sent over CAN; that a log uses the same ones is [assumed: it fits
# the samples]. 'seen': order of the help list, partly met in a sample log. 'order': order of the help list only.
# log-channels.md section 3 has the evidence.
BASIS = {"doc": "documented for the CAN bus, a log is assumed to use the same",
         "seen": "assumed: order of the help list, partly met in sample logs",
         "order": "assumed: order of the help list, not met in a log"}
DIGITAL_IN = ["Inactive", "Active", "Off", "Fault"]     # 0-2 [help: dataforcan], 3 [help: can_inputs_outputs]
OUTPUT = ["Inactive", "Active", "Off", "Fault"]         # 0-2 [help: dataforcan], 3 [assumed: weak]
ANALOG_IN = ["Inactive", "Active", "Off", "Fault"]      # 0-2 [help: dataforcan], 3 [assumed: list order]
LIMIT = ["Inactive", "Active", "Off", "Activation Delay", "Cut Decay Time", "Startup Lockout"]  # [help: limit_runtimes]
CLL = ["OFF", "Increase Fuel", "Decrease Fuel", "Max Clamp", "Min Clamp", "Lockout: RPM < 500", "Lockout: ECT",
       "Lockout: Startup Timer", "Lockout: RPM High", "Lockout: RPM Low", "Lockout: MAP", "Lockout: %TPS",
       "Lockout: %TPS Delta", "Lockout: MAP Delta", "Lockout: Anti-Lag", "Lockout: Launch Control",
       "Lockout: Lambda Error", "Engine Cut", "No Signal"]          # [help: cll_runtimes]
TRIGGER = ["Idle", "Blank Time", "Blank Teeth", "First Tooth", "Second Tooth", "Test Gap", "Verify Gap", "Counting",
           "Counting Timeout", "Tooth Before Gap", "Extra Tooth", "Tooth After Gap", "Tooth After Sync",
           "Verify Double Gap", "Tooth in Double Gap", "Tooth After Double Gap", "Start Counting", "Count Small",
           "Count Large", "Count Medium", "Test Wide Tooth", "Test Narrow Tooth", "Count Narrow Teeth",
           "Start Counting Large"]                                  # [help: trigger_runtimes]
LAMBDA_STATUS = ["Off", "Disabled / Diagnostics", "Initialising", "Diagnostics", "Calibration", "Heating",
                 "Operating"]                                       # [help: device_specific_can_informatio]
STAGE = ["OFF", "Active", "Disabled", "Race Timer", "Limiter Active", "RPM Lockout", "MAP Lockout", "TPS Lockout",
         "Gear Lockout", "Slip Lockout", "Nitrous Control Lockout"]  # [help: nitrouscontrol_runtimes]
VVT_SIGNAL = ["Ok", "No Signal"]
VVT_SYS = ["OFF or RPM Zero", "Active", "RPM Lockout", "ECT Lockout", "OFF: CAM Signal Error",
           "OFF: CAM Test Running", "CAM Test - Error", "CAM Test - Hold RPM or ECT", "Startup Lockout"]


class States(NamedTuple):
    pattern: str          # regular expression on the channel name without case
    texts: Dict[int, str]
    basis: str
    source: str
    sure: Tuple[int, ...] = ()    # numbers that are 'doc' in a list whose rest is not

    def certain(self, n: int) -> bool:
        return self.basis == "doc" or n in self.sure


def _seq(items: Sequence[str], start: int = 0) -> Dict[int, str]:
    return {n: t for n, t in enumerate(items, start)}


STATES: List[States] = [
    States(r"trigger 1 state", _seq(TRIGGER), "seen", "[help: trigger_runtimes]"),
    States(r"lambda [12] status", _seq(LAMBDA_STATUS), "doc", "[help: device_specific_can_informatio]"),
    States(r"cl lambda status( [1-4])?", _seq(CLL), "order", "[help: cll_runtimes]"),
    States(r"(fuel|ignition) table ?[12]", {0: "Inactive", 1: "Active", 2: "OFF"}, "seen", "[help: fuel_runtimes]"),
    States(r"anti-lag status", _seq(["OFF", "Armed: AL Active", "OFF: RPM < 500", "Sys Armed: Cyclic OFF",
                                     "Armed: Cyclic Active", "Cyclic Cooldown Active", "Dis-armed: Cyclic Active"]),
           "doc", "[img: hmfile_hash_8e8f6e5b.png]"),
    States(r"launch control status", {0: "OFF", 1: "Active", 2: "Inactive"}, "doc",
           "[help: device_specific_can_informatio]"),
    States(r"traction status", _seq(["OFF", "OFF: RPM Lockout", "OFF: TPS Lockout", "OFF: Speed Lockout", "Ready",
                                     "Active", "Disabled", "OFF: Torque Module"]), "doc",
           "[help: device_specific_can_informatio]"),
    States(r"cruise control status", _seq(["OFF", "Enabled", "Active", "Startup Lockout", "Min RPM", "Max RPM",
                                           "CAN Error"]), "doc", "[help: device_specific_can_informatio]"),
    States(r"gear shift status", _seq([
        "OFF", "Waiting", "RPM Low Lockout", "TPS Low Lockout", "Re-Activation Timeout", "Driven Up Shift",
        "Driven Down Shift", "Overrun Up Shift", "Overrun Down Shift", "Torque Introduction", "RPM High Lockout",
        "End Of Gears", "Speed Lockout", "User Defined Lockout", "Clutch Lockout", "Paddle Hold Time",
        "Compressor Pressure Lockout", "Neutral User Lockout", "Reverse User Lockout", "Neutral Up Shift",
        "Reverse Up Shift", "Paddle Up Shift", "Neutral Down Shift", "First Down Shift", "Paddle Down Shift",
        "TPS High Lockout", "Limiter Hold", "Mis-Shift Wait"]), "order", "[help: gear_shift_runtimes]"),
    States(r"knock system status", _seq([
        "Active", "Lockout - RPM Low", "Lockout - RPM High", "Lockout - TPS Low", "Lockout - TPS Delta",
        "Lockout < 500 RPM", "Error", "Startup Lockout", "OFF", "Disabled", "Lockout - Launch Control"]), "seen",
           "[help: knock_control_runtimes]"),
    States(r"boost status", _seq(["OFF", "RPM Lockout", "MAP Lockout", "Open Loop", "Dome Control", "Deadband",
                                  "CL-Stage 2 Active", "CL-Stage 3 Active", "Integral Clamp Active", "MAP Limit",
                                  "Stage 1 (Pre-Spool)"]), "seen", "[help: boost_control_runtimes]"),
    States(r"ac status", _seq([
        "OFF", "Clutch Engaged", "Clutch Delay", "Pressure Low Lockout", "Pressure High Lockout",
        "Evaporator Cold Lockout", "TPS Clutch Release", "MAP Clutch Release", "Inj DC Clutch Release",
        "APS Clutch Release", "Startup Lockout", "Request OFF", "Pressure Sensor Fault", "Temperature Sensor Fault"]),
           "seen", "[help: chassis_and_body_runtimes]"),
    States(r"race timer", _seq(["Armed", "Active", "Finished", "Paused", "Off"]), "seen", "[help: racetimerrt]"),
    States(r"power management( status)?", _seq(["Inactive", "Active", "Off", "Disabled", "Max Gear Lockout",
                                                "Max Speed Lockout", "On Delay"]), "seen", "[help: powermanagementrt]"),
    States(r"torque management status", _seq(["Inactive", "Active", "Off"]), "seen", "[help: torque_management_runtimes]"),
    States(r"compressor status", _seq(["Inactive", "Active", "Off", "Voltage Lockout", "Startup Lockout",
                                       "RPM Low Lockout", "User Defined Lockout"]), "seen",
           "[help: gear_shift_runtimes]"),
    States(r"nitrous control( status)?", _seq(["OFF", "Active", "Disabled", "RPM Lockout", "ECT Lockout",
                                               "Pressure Low Lockout"]), "order", "[help: nitrouscontrol_runtimes]"),
    States(r"nitrous (control )?(spool )?stage.*status", _seq(STAGE), "order", "[help: nitrouscontrol_runtimes]"),
    States(r"ignition idle status", _seq(["OFF", "Inactive", "Active", "Min Ignition", "Max Ignition",
                                          "Hold - Throttle Open", "RPM Lockout", "Hold - Speed", "Hold - MAP"]),
           "order", "[help: isc_runtimes]"),
    States(r"starter control", {6: "Off"}, "seen", "[web: sample-pc-log-csv]"),
    States(r"(sec|ter) injection lockout", _seq(["Inactive", "Active", "PW Lockout", "RPM Lockout"]), "order",
           "[help: fuel_runtimes]"),
    States(r"fuel calculation", _seq(["OK", "ERROR LOW", "ERROR HIGH", "ERROR MAX DC", "ERROR Staged %"]), "order",
           "[help: ecu_status_runtimes]"),
    States(r"logging status", _seq(["OFF", "Logging", "Logger Armed", "Logging Suspended", "No Log Channels Selected",
                                    "Error When Opening File", "Error When Writing File", "Memory Full",
                                    "Memory Full: Overwriting"]), "order", "[help: ecu_logging_runtimes]"),
    States(r"(inlet|exhaust) bank [12] signal", _seq(VVT_SIGNAL), "order", "[help: vvt_control_runtimes]"),
    States(r"(inlet|exhaust) bank [12] sys status", _seq(VVT_SYS), "order", "[help: vvt_control_runtimes]"),
    States(r"cl stepper status", _seq(["Off", "Fully Open", "Fully Closed", "Active", "Hold", "Fault",
                                       "No Feedback Selected"]), "order", "[help: auxiliary_output_runtimes]"),
    States(r"speed limit switch", _seq(["Inactive", "Limit 1", "Limit 2"]), "order", "[help: limit_runtimes]"),
    States(r"trig[12] signal", _seq(["No", "Yes"]), "seen", "[help: trigger_runtimes]"),
    States(r"(rpm|map|speed|gp rpm|launch|cyclic idle|traction|voltage|e-throttle|rotary oil pump) limit( [12])?|"
           r"under voltage( limit)?|anti-?lag (ignition )?cut|overrun fuel cut( status)?", _seq(LIMIT), "order",
           "[help: limit_runtimes, dataforcan]", (0, 1, 2)),
    States(r"(di|can di) \d+( status)?|gp input \d|brake n[co]|clutch( switch)?|start position|stop( switch)?|"
           r"ignition switch|neutral/park|oil (level|pressure) switch|oil level|power steer switch|"
           r"throttle safety( switch)?|fault code clear switch|ac request|ethanol sensor status",
           _seq(DIGITAL_IN), "doc", "[help: dataforcan, can_inputs_outputs]"),
    States(r"(aux|inj|ign|can aux|virtual aux) \d+( status)?|engine fan \d output|ecu hold power",
           _seq(OUTPUT), "seen", "[help: dataforcan]", (0, 1, 2)),
    States(r"(an volt|an temp|adio) \d+( status)?", _seq(ANALOG_IN), "order", "[help: dataforcan, analog_runtimes]",
           (0, 1, 2)),
    States(r"engine kill( status)?|max ignition|anti theft", _seq(["Inactive", "Active", "Off", "Fault"]), "order",
           "[help: dataforcan, limit_runtimes]", (0, 1, 2)),
]

LAMBDA_ERRORS: Dict[int, str] = {0: "OFF", 1: "OK"}  # 1 = Ok [pdf: can-lambda-manual p17]; 0 = OFF [assumed: sample]
LAMBDA_ERRORS.update({n: "Internal control error (distributor)" for n in
                      (*range(2, 9), 12, *range(19, 26), *range(27, 33))})
LAMBDA_ERRORS.update({  # [help: lambda_errors]
    9: "Heater Control Failure", 10: "Calibration Error", 11: "Calibration Error", 13: "Calibration Resistor Error",
    14: "Internal Error (hardware)", 15: "Calibration Error", 16: "Heated Too Long (heater, wiring, supply)",
    17: "Invalid Pump Current: lambda invalid", 18: "Invalid Pump Current: lambda invalid",
    26: "Battery Under Voltage (below 10.8 V)", 33: "Open Circuit APE-IPE", 34: "Open Circuit RE-IPE",
    35: "Open Circuit RComp (typical with no sensor connected)", 36: "RComp Invalid", 37: "IPE Short to Gnd",
    38: "RE Short to Gnd", 39: "APE Short to Gnd", 40: "IPE or APE Error", 41: "MES Under Voltage",
    42: "MES Over Voltage", 43: "RE Under Voltage", 44: "RE Over Voltage", 45: "IPE Under Voltage",
    46: "IPE Over Voltage", 47: "APE Under Voltage", 48: "APE Over Voltage",
    49: "Overheat Or Pump Cell Resistance Too Low", 50: "Overheat Or Nernst Cell Resistance Too Low",
    51: "Can't Read Switch On", 52: "Can't Read Diagnostics", 53: "Controller Not Found!", 54: "Excess Pump Current",
})
STATES.append(States(r"lambda [12] error", LAMBDA_ERRORS, "doc", "[help: lambda_errors]"))

LIMIT_FLAGS = ["RPM Limit", "MAP Limit", "Speed Limit", "Maximum Ignition Flag", "Anti-lag Cut",
               "High Supply Voltage Limit", "Overrun Flag", "Traction Limit", "Low Supply Voltage Flag",
               "Launch RPM Limit", "Empty", "GP RPM Limit 1", "Rotary Oil Pump Limit", "GP RPM Limit 2",
               "EThrottle Limit", "Cyclic Idle Active"]             # bit 0 first [help: limit_runtimes]


def states_of(name: str) -> Optional[States]:
    low = _key(name.split(" - ")[0]) if not re.match(r"(?i)(inlet|exhaust)", name) else _key(name)
    return next((s for s in STATES if re.fullmatch(s.pattern, low)), None)


def state_text(name: str, value: float) -> str:
    """'3 Max Clamp?' : the number always, the text where a list exists, '?' when the numbering is assumed."""
    if not finite(value):
        return "-"
    n = fmt(value)
    s = states_of(name)
    if s is None or value != int(value):
        return n
    text = s.texts.get(int(value))
    return n if text is None else f"{n} {text}" + ("" if s.certain(int(value)) else "?")


def flag_names(word: float) -> List[str]:
    w = int(word) if finite(word) and 0 <= word < 65536 else 0
    return [n for b, n in enumerate(LIMIT_FLAGS) if w >> b & 1]


# ============================================================================ fault codes [help: ecu_fault_codes]

FAULTS: Dict[int, Tuple[str, str]] = {
    0: ("No Fault", ""),
    3: ("Ethanol Sensor Fault", "ethanol % out of range: sensor or wiring"),
    56: ("MAP Above Fault Code Value", "over-boost or damaged sensor"),
    57: ("MAP Signal Error", "input voltage out of range; the An Volt code names the pin"),
    58: ("Fuel Pressure Signal Error", "input out of range; the An Volt code names the pin"),
    59: ("Oil Pressure Signal Error", "input out of range; the An Volt code names the pin"),
    60: ("Lambda 1 Signal Error", "analog voltage out of range, or the CAN device reports an error: Lambda 1 Error"),
    61: ("Lambda 2 Signal Error", "analog voltage out of range, or the CAN device reports an error: Lambda 2 Error"),
    62: ("ECT Above Fault Code Value", "overheating or damaged sensor"),
    63: ("ECT Signal Error", "input out of range"), 64: ("IAT Signal Error", "input out of range"),
    65: ("Fuel Temperature Signal Error", "input out of range"),
    66: ("Oil Temperature Signal Error", "input out of range"),
    67: ("TPS Signal Error", "TPS (Main) input out of range"),
    68: ("Low Oil Pressure", "Oil Pressure Switch active with the engine running"),
    69: ("E-Throttle 1 Max %DC Limit", "plate movement restricted or motor wiring open"),
    70: ("E-Throttle 1 Min %DC Limit", "plate movement restricted or motor wiring open"),
    71: ("Internal H-Bridge Supply Error", "bridge supply 7.0 V or less"),
    72: ("Analog 5V Supply Error - E-Throttle", "external 5 V at 4.9 V or less"),
    74: ("Analog 5V Supply Error", "wiring fault that loads the 5 V pin"),
    75: ("E-Throttle 1 TPS /Target Error", "TPS/Target Error Accumulator at 100%"),
    76: ("TPS(main) /TPS(sub) tracking Error", "TPS Error Accumulator at 100%"),
    77: ("APS(main) /APS(sub) tracking Error", "APS Error Accumulator at 100%"),
    78: ("TPS(Main) Fault - E-Throttle", "input is or was in fault"),
    79: ("TPS(Sub) Fault - E-Throttle", "input is or was in fault"),
    84: ("Internal H-Bridge 1 Fault", "read Internal H-Bridge 1 Fault"),
    85: ("APS(Main) Fault - E-Throttle", "input is or was in fault"),
    86: ("APS(Sub) Fault - E-Throttle", "input is or was in fault"),
    87: ("Internal H-Bridge 2 Fault", "read Internal H-Bridge 2 Fault"),
    93: ("E-Throttle 2 Max %DC Limit", "as 69 for throttle 2"),
    94: ("E-Throttle 2 Min %DC Limit", "as 70 for throttle 2"),
    95: ("E-Throttle 2 TPS 2 /Target Error", "TPS 2/Target Error Accumulator at 100%"),
    96: ("TPS 2 (Main) Fault - E-Throttle 2", "input is or was in fault"),
    97: ("TPS 2 (Sub) Fault - E-Throttle 2", "input is or was in fault"),
    98: ("TPS 2 (Main) / TPS 2 (Sub) tracking Error", "TPS 2 Error Accumulator at 100%"),
    116: ("Analog 5V Supply Error - E-Throttle 2", "as 72 for throttle 2"),
    118: ("DI Fuel Pump Control Low Pressure Fault", "rail below target by more than Low Pressure Margin"),
    119: ("DI Fuel Pump Control High Pressure Fault", "rail above target by more than High Pressure Margin"),
    120: ("Ethrottle Control Error", "control loop slower than expected"),
    121: ("Ethrottle No Relay Selected", "set the E-Throttle Relay"),
    122: ("Maximum Injector Duty Cycle Reached", "threshold is the setting Injector Duty Cycle Fault Value"),
    123: ("DI Driver Fault", "a CAN DI driver reports a fault"),
    124: ("GP H-Bridge 1 Fault", "Error Accumulator at 100%"),
    125: ("GP H-Bridge 2 Fault", "Error Accumulator at 100%"),
}
_AN = {**{n: 7 + 3 * n for n in range(1, 12)}, **{n: 65 + 3 * n for n in range(12, 17)},
       **{n: 108 + 2 * n for n in range(17, 24)}}  # An Volt n -> its 'high' code; low = high + 1
for _n, _hi in _AN.items():
    FAULTS[_hi] = (f"An Volt {_n} above Error High Value", "pin above Error High for more than 1 s")
    FAULTS[_hi + 1] = (f"An Volt {_n} below Error Low Value", "pin below Error Low for more than 1 s; an "
                                                              "unplugged sensor on a Volt channel does this")
for _n in range(1, 5):
    FAULTS[40 + 3 * _n] = (f"An Temperature {_n} above Error High Value", "an unplugged sensor on a Temp channel "
                                                                          "does this")
    FAULTS[41 + 3 * _n] = (f"An Temperature {_n} below Error Low Value", "pin below Error Low for more than 1 s")
for _n in range(1, 9):
    FAULTS[124 + 2 * _n] = (f"ADIO {_n} above Error High Value", "analog input only")
    FAULTS[125 + 2 * _n] = (f"ADIO {_n} below Error Low Value", "analog input only")


def fault_text(code: int) -> str:
    hit = FAULTS.get(code)
    return "no entry in the help: do not guess, ask a Link dealer" if hit is None else (
        f"{hit[0]}" + (f" ({hit[1]})" if hit[1] else ""))


# ============================================================================ logs


class Log:
    """Channels with their own time stamps, and one common time grid with held values."""

    def __init__(self, path: str, kind: str):
        self.path, self.kind = path, kind
        self.channels: List[Channel] = []
        self.details: Dict[str, str] = {}
        self.markers: List[Tuple[float, str, bool]] = []   # time, name, starts a section
        self.notes: List[str] = []
        self.time: List[float] = []
        self.piece: List[int] = []       # number of the recording piece of each row; time is cut out between pieces
        self.sampled_rows = 0
        self.restarts: List[float] = []  # times at which the file's own time axis started again
        self.resumes: List[float] = []   # --rate: first sample after each hole in the time of the file
        self._held: Dict[int, array] = {}
        self._base: Dict[int, array] = {}
        self._dt: List[float] = []

    @property
    def n(self) -> int:
        return len(self.time)

    def find(self, key: str, loose: bool = False) -> Optional[Channel]:
        return find(self.channels, key, loose)

    def must(self, key: str, why: str) -> Channel:
        c = self.find(key, loose=True)
        if c is None:
            die(f"no channel '{ALIASES.get(key.lower(), (key,))[0]}' in the log, needed for {why}")
        return c

    def finish(self, rate: Optional[float] = None, keep_damaged: bool = False) -> "Log":
        seen: Dict[str, List[Channel]] = {}
        for n, c in enumerate(self.channels):
            c.index = n
            seen.setdefault(c.name, []).append(c)
        for group in seen.values():
            if len(group) > 1:
                for n, c in enumerate(group, 1):
                    c.dup = n
                    alone = sum(bool(o.unit) == bool(c.unit) for o in group) == 1
                    c.mark = ("value" if c.unit else "state") if alone else str(n)
        times = self.channels[0].times if self.channels else []
        if any(c.times is not times for c in self.channels):
            grid = set()
            for ts in {id(c.times): c.times for c in self.channels}.values():
                grid.update(ts)
                if len(grid) > MAX_ROWS and not rate:
                    die(f"more than {MAX_ROWS} different time stamps: use --rate HZ to read it on a coarser grid")
            times = sorted(grid)
        if rate and times:
            hole = self.hole(times)      # each stretch gets its own grid: no held values through a pause
            self.resumes = [b for a, b in zip(times, times[1:]) if b - a > hole]
            ends = [a for a, b in zip(times, times[1:]) if b - a > hole] + [times[-1]]
            times = [lo + k / rate for lo, hi in zip([times[0]] + self.resumes, ends)
                     for k in range(int((hi - lo) * rate + 1e-6) + 1)]
            self.notes.append(f"read on a {fmt(rate)} Hz grid (--rate)")
        self.time = list(times)
        for lo, hi in [] if keep_damaged else self.damage():
            self.notes.append(f"DAMAGED DATA from {fmt(lo)} s: several unrelated channels become impossible together; "
                              f"left out up to {fmt(hi)} s ({fmt(hi - lo, 2)} s; --keep-damaged reads them)")
            self.time = [t for t in self.time if not lo <= t <= hi]
        if not self.time:
            die(f"{self.path}: no samples")
        self.split()
        return self

    def hole(self, times: Sequence[float]) -> float:
        """A longer step than this is a pause of the recording."""
        if self.kind != "csv":           # native PC logs leave out unchanged points: no hole there
            return float("inf")
        steps = sorted(b - a for a, b in zip(times[:4000], times[1:4001]))
        return max(1.0, 20 * steps[len(steps) // 2]) if steps else 1.0

    def split(self) -> None:
        """Pieces: a section start marked Record Start or Record Resume, a reconnect, or a hole in the time."""
        cut = re.compile(r"Record (Start|Resume)|ECU Reconnected|starts again")
        starts = sorted([t for t, name, _ in self.markers if cut.search(name)] + self.resumes)
        hole = self.hole(self.time)
        self.piece, k, p = [], 0, 0
        for i, t in enumerate(self.time):
            new = False
            while k < len(starts) and starts[k] <= t + 1e-6:
                k += 1
                new = i > 0
            if i and t - self.time[i - 1] > hole:
                new = True
            p += new
            self.piece.append(p)
        t, p_ = self.time, self.piece
        self._dt = [t[i + 1] - t[i] if p_[i] == p_[i + 1] else 0.0 for i in range(len(t) - 1)] + [0.0] * bool(t)

    # What cannot be true whatever the engine does, by witness. Channels of one group fail together for one reason (a
    # sensor, a pedal, a cut), so a group counts once.  [assumed: generous limits, only used to find file damage]
    IMPOSSIBLE = {
        "speed": {"Engine Speed": (-1, 30000)}, "supply": {"Batt Voltage": (-1, 50), "Aux 9/10 Supply": (-1, 50)},
        "ect": {"ECT": (-80, 500)}, "iat": {"IAT": (-80, 500)}, "map": {"MAP": (-1, 1500)},
        "throttle": {"TPS (Main)": (-60, 160), "APS (Main)": (-60, 160)},
        "cut": {"% Fuel Cut": (0, 100.5), "% Ignition Cut": (0, 100.5)}, "angle": {"Ignition Angle": (-200, 200)},
        "lambda": {"Lambda Avg": (0, 60), "Lambda 1": (0, 60), "Lambda 2": (0, 60), "AFR/Lambda Target": (0, 60),
                   "Lambda 1 Status": (0, 20), "Lambda 2 Status": (0, 20)},
        "dwell": {"Dwell Time": (0, 200)}, "pulse": {"Injection Actual PW": (-2, 500)},
        "trigger": {"Trigger 1 State": (0, 60), "Trig1 Signal": (0, 5), "Trig2 Signal": (0, 5)}}

    def damage(self) -> List[Tuple[float, float]]:
        """Stretches from the moment three unrelated witnesses are impossible within half a second, to the end of the
        file or to the next restart of the time axis."""
        spans = [self.time[0]] + self.restarts if self.time else []
        first: List[Dict[str, float]] = [{} for _ in spans]
        limits = {name: (group, lim) for group, names in self.IMPOSSIBLE.items() for name, lim in names.items()}
        for c in self.channels:
            if c.name not in limits:
                continue
            group, (lo, hi) = limits[c.name]
            whole = not c.unit                               # a state is a whole number
            if c.quantity == "afr":
                hi *= STOICH
            elif c.quantity in ("pressure", "temperature"):
                k, o = to_base(c)
                lo, hi = (lo - o) / k, (hi - o) / k
            for t, v in zip(c.times, c.values):
                if v == v and (v < lo or v > hi or (whole and v != int(v))):
                    seen = first[bisect.bisect_right(spans, t + 1e-6) - 1]
                    if t < seen.get(group, t + 1):
                        seen[group] = t
        out = []
        for n, seen in enumerate(first):
            ts = sorted(seen.values())
            hit = next((ts[k] for k in range(len(ts) - 2) if ts[k + 2] - ts[k] <= 0.5), None)
            if hit is not None:
                end = spans[n + 1] - 1e-4 if n + 1 < len(spans) else self.time[-1]
                out.append((max(spans[n], hit - 0.1), end))    # a swapped value can be plausible just before
        return out

    def held(self, c: Channel) -> array:
        """Values of a channel on the common grid: the last sample at or before each time, NaN before the first."""
        got = self._held.get(c.index)
        if got is not None:
            return got
        if len(c.times) == self.n and (self.n == 0 or (c.times[0] == self.time[0] and c.times[-1] == self.time[-1])):
            out = c.values if isinstance(c.values, array) else array("d", c.values)
        else:
            out, k, last, times, vals = array("d"), 0, NAN, c.times, c.values
            m = len(times)
            for t in self.time:
                while k < m and times[k] <= t + 1e-7:
                    last = vals[k]
                    k += 1
                out.append(last)
        self._held[c.index] = out
        return out

    def in_base(self, c: Channel) -> array:
        """held() in the base unit of the quantity (kPa, C, lambda, km/h)."""
        k, o = to_base(c)
        if (k, o) == (1.0, 0.0):
            return self.held(c)
        got = self._base.get(c.index)
        if got is None:
            got = self._base[c.index] = array("d", [v * k + o for v in self.held(c)])
        return got

    def dt(self) -> List[float]:
        """Seconds each row stands for; 0 for the last row of a piece."""
        return self._dt

    def values(self, c: Channel, mask: Optional[Sequence[bool]] = None) -> List[float]:
        """held() without empty values, of all rows or of those in the mask."""
        v = self.held(c)
        return [x for x in v if x == x] if mask is None else [x for x, m in zip(v, mask) if m and x == x]

    def in_use(self, name: str, above: float = 0.05) -> Optional[array]:
        """held() of a trim that is not 0 all the time; None when it is absent or never used."""
        c = self.find(name)
        return self.held(c) if c is not None and any(abs(x) > above for x in self.values(c)) else None

    def row_at(self, t: float) -> int:
        """First row at or after a time; the last row after the end."""
        return min(bisect.bisect_left(self.time, t - 1e-6), self.n - 1)


def detail(log: Log, what: str) -> str:
    """A device detail ('ecu', 'firmware', 'serial', 'pclink') by the text of its label. The labels of a CSV export with
    Device Information are not known [assumed: they contain these words]."""
    hits = [(k, v) for k, v in log.details.items() if what in k.lower() and v]
    if what == "ecu":       # 'ECU firmware' and 'ECU Serial Number' are not the model
        hits = [(k, v) for k, v in hits if not re.search(r"(?i)firmware|serial|version|date|time", k)]
    return min(hits, key=lambda h: len(h[0]))[1] if hits else ""


def convert_to_base(log: Log) -> None:
    """--metric: every channel with a known unit to kPa, C, lambda, km/h. AFR stays AFR."""
    left = set()
    for c in log.channels:
        q = c.quantity
        if q in BASE_UNIT:
            k, o = to_base(c)
            if (k, o) != (1.0, 0.0):
                c.values = array("d", [v * k + o for v in c.values])
            c.unit = BASE_UNIT[q]
        elif q == "afr":
            left.add(c.name)
    log._held.clear()
    log._base.clear()
    if left:
        log.notes.append("--metric left AFR channels as AFR: the stoichiometric ratio PCLink used is not in the log")


def filler(c: Channel) -> str:
    """Why a channel that never changes cannot be a measurement, or ''.

    2559.4 kph stood on two wheel speeds of a car at idle in one G5 log [assumed: input not fitted]."""
    lim = {"speed": 700.0, "temperature": 1500.0, "pressure": 100000.0}.get(c.quantity)
    if lim is None:
        return ""
    live = [v for v in c.values if v == v]
    if not live or min(live) != max(live):
        return ""
    k, o = to_base(c)
    v = live[0] * k + o
    return f"constant {fmt(live[0])} {c.unit}: a filler value, not a measurement" if v > lim else ""


def _u16(b: bytes, off: int, size: int = 200) -> str:
    return b[off:off + size].decode("utf-16-le", "replace").split("\0")[0].strip()


# Offsets in the 'ld2' block, UTF-16LE. [assumed: seen in three .llg5 and one .llg, logging.md section 9]
DETAILS = {"ECU": 0x25F, "Download date": 0x16AF, "Download time": 0x1777, "Log date": 0xC87, "Log time": 0xD4F,
           "Firmware": 0x183F, "PCLink": 0x1907, "Data source": 0x19CF, "Serial number": 0x1A97, "Name": 0x1B5F}


def join_restarts(log: Log) -> None:
    """A time axis that starts again (joined recordings) becomes one rising axis with a cut at every restart."""
    axes = {id(c.times): c.times for c in log.channels}
    cuts = {k: [i for i in range(1, len(ts)) if ts[i] < ts[i - 1] - 1e-6] for k, ts in axes.items()}
    count = max((len(v) for v in cuts.values()), default=0)
    if not count:
        return
    odd = [c.name for c in log.channels if len(cuts[id(c.times)]) != count]
    log.channels = [c for c in log.channels if len(cuts[id(c.times)]) == count]
    parts = {k: list(zip([0] + cuts[k], cuts[k] + [len(axes[k])])) for k in axes if len(cuts[k]) == count}
    shift, offsets = 0.0, [0.0]
    for n in range(1, count + 1):
        end = max(axes[k][p[n - 1][1] - 1] for k, p in parts.items())
        begin = min(axes[k][p[n][0]] for k, p in parts.items())
        shift += end - begin + 0.01
        offsets.append(shift)
        log.restarts.append(round(begin + shift, 4))
    new = {k: array("d", [round(t + offsets[n], 4) for n, (a, b) in enumerate(p) for t in axes[k][a:b]])
           for k, p in parts.items()}
    for c in log.channels:
        c.times = new[id(c.times)]
    log.markers += [(t, "time axis starts again", True) for t in log.restarts]
    log.notes.append(f"the time axis starts again {count} times (joined recordings): made one axis, times after the first "
                     f"restart are not those of PCLink" + (f"; left out, as they do not restart alike: {', '.join(odd)}"
                                                           if odd else ""))


def read_native(path, data: bytes) -> Log:
    ext = Path(path).suffix.lower()
    log = Log(str(path), ext.lstrip(".") or "llg5")
    if data[4:6] != b"lf":
        die(f"{path}: not a Link log: no 'lf' block at the start"
            + ("; the file looks encrypted or is another format" if data[:5] != b"\0" * 5 else ""))
    pos, declared = 0, struct.unpack_from("<I", data, 7)[0] if len(data) > 11 else 0
    axes: Dict[bytes, array] = {}           # channels of one rate share their time stamps
    while pos + 7 <= len(data):
        size, tag = struct.unpack_from("<I", data, pos)[0], data[pos + 4:pos + 7]
        if size < 7 or pos + size > len(data) or tag[:2] not in (b"lf", b"ld", b"lm", b"ds"):
            log.notes.append(f"stopped at byte {pos} of {len(data)}: unknown or cut block {tag!r}")
            break
        if tag[:2] == b"lf" and pos:
            log.notes.append(f"a second log starts at byte {pos} of {len(data)}: only the first one is read")
            break
        block = data[pos:pos + size]
        pos += size
        if tag[:2] == b"ld":
            log.details = {k: _u16(block, o) for k, o in DETAILS.items() if _u16(block, o)}
        elif tag[:2] == b"lm" and size >= 0xD8:
            log.markers.append((round(struct.unpack_from("<d", block, 0xD0)[0], 4), _u16(block, 8), block[7] == 0))
        elif tag[:2] == b"ds":
            count = struct.unpack_from("<I", block, 7)[0]
            if pos + 8 * count > len(data):
                log.notes.append(f"channel '{_u16(block, 0xD7)}' is cut short: file incomplete, reading stopped")
                pos = len(data)
                break
            pairs = array("f")
            pairs.frombytes(data[pos:pos + 8 * count])
            if sys.byteorder == "big":
                pairs.byteswap()
            pos += 8 * count
            unit = _u16(block, 0x19F)
            if len(block) > 0x267 and block[0x267] == 1:   # the field holds a quantity, values are in base units
                unit = NATIVE_QUANTITY.get(unit.lower(), unit)
            period = struct.unpack_from("<d", block, 0x26C)[0] if len(block) >= 0x274 else 0.0
            # float32 gives 13.600000381: 7 significant digits are what the file holds
            stamps, raw = pairs[0::2], pairs[1::2]
            key = stamps.tobytes()
            if key not in axes:
                axes[key] = array("d", [round(t, 4) for t in stamps])
            times = axes[key]
            exact = {v: float(f"{v:.7g}") for v in set(raw)}
            vals = array("d", [exact.get(v, v) for v in raw])       # NaN is not found in the dict
            if count:
                log.channels.append(Channel(_u16(block, 0xD7), unit, times, vals,
                                            struct.unpack_from("<I", block, 0xD3)[0], period=period))
            else:
                log.notes.append(f"channel '{_u16(block, 0xD7)}' has no samples")
    log.sampled_rows = sum(len(c.times) for c in log.channels)
    join_restarts(log)
    log.details["bytes"] = f"{pos} of {len(data)} read"
    if declared != len(log.channels):
        log.notes.append(f"the header declares {declared} channels, {len(log.channels)} with samples were found")
    if ext == ".llgx":
        log.notes.insert(0, "UNTESTED FORMAT: no .llgx (G4X) sample was available; the .llg5 layout is used, as third "
                            "parties report it. Compare two values with PCLink before you rely on it")
    if ext == ".llg":
        log.notes.insert(0, "OUT OF SCOPE: .llg is a log of a G4+ or older ECU; names, states and units of this "
                            "skill (G4X, G5) may not apply")
    return log


def _encoding(raw: bytes) -> str:
    """UTF-8 as in the one real sample; Shift-JIS of a Japanese PCLink; else the Windows code page."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    for enc in ("utf-8-sig", "shift_jis", "cp1252"):
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        # every byte from A1 to DF is a half-width letter in Shift-JIS, the degree sign of cp1252 among them: Japanese
        # text also holds full-width characters
        if enc == "shift_jis" and not re.search("[\u3040-\u30ff\u4e00-\u9fff]", text):
            continue
        return enc
    return "latin-1"


def _num(cell: str, comma: bool) -> float:
    cell = cell.strip()
    if comma:
        cell = cell.replace(",", ".")
    try:
        return float(cell)
    except ValueError:
        return NAN


TIME_NAMES = ("file time", "section time")


def read_csv(path, raw: bytes) -> Log:
    """[assumed: layout of one real export, logging.md section 8]"""
    enc = _encoding(raw)
    log = Log(str(path), "csv")
    log.details["encoding"] = enc.replace("-sig", "").upper()
    head = raw[:20000].decode(enc, "ignore")
    delim = max(",;\t", key=lambda d: head.count(f'"{d}"') * 1000 + head.count(d))
    rows = csv.reader(io.TextIOWrapper(io.BytesIO(raw), encoding=enc, errors="replace", newline=""), delimiter=delim)
    names: Optional[List[str]] = None
    units: List[str] = []
    for row in rows:
        cells = [c.strip() for c in row]
        if not any(cells):
            continue
        if any(c.lower() in TIME_NAMES for c in cells[:3]):
            names, units = cells, [c.strip() for c in next(rows, [])]
            break
        if len(cells) == 2 or (len(cells) > 2 and cells[0] and not any(cells[2:])):
            log.details[cells[0]] = cells[1]
            continue
        die(f"{path}: not a PCLink CSV export in a known layout: a header row with 'File Time' or 'Section Time' was "
            f"expected, found {len(cells)} cells starting '{cells[0][:30]}'. PCLink: Logging > Export, Comma "
            f"Separated Value, File Time")
    if names is None:
        die(f"{path}: no header row with 'File Time' or 'Section Time' (PCLink: Logging > Export)")
    if len(units) != len(names) or any(_num(u, False) == _num(u, False) for u in units[1:] if u):
        die(f"{path}: the row after the channel names is not a unit row; values without units are not read")
    flat = array("d")
    bad = texts = 0
    maps = [states_of(n) for n in names]
    first = list(itertools.islice(rows, 400))
    comma = any(re.fullmatch(r"\s*-?\d+,\d+\s*", c) for row in first for c in row)       # one row can be all whole numbers
    for row in itertools.chain(first, rows):
        if not row or not any(row):
            continue
        if len(row) != len(names):
            bad += 1
            continue
        try:
            vals = [float(c) for c in row] if not comma else [float(c.replace(",", ".")) for c in row]
        except ValueError:
            vals = []
            for c, st in zip(row, maps):
                v = _num(c, comma)
                if v != v and c.strip():
                    word = c.strip().lower()
                    v = next((float(k) for k, t in st.texts.items() if t.lower() == word), NAN) if st else NAN
                    texts += v != v
                vals.append(v)
        flat.extend(vals)
    cols = [flat[j::len(names)] for j in range(len(names))]
    if not cols[0]:
        die(f"{path}: the header has {len(names)} channels but no data rows follow")
    if bad:
        log.notes.append(f"{bad} rows with another number of cells were skipped")
    if texts:
        log.notes.append(f"{texts} text cells could not be read as numbers and count as empty")
    lows = [n.lower() for n in names]
    tcol = lows.index("file time") if "file time" in lows else lows.index("section time")
    times, off, back = list(cols[tcol]), 0.0, []
    lost = sum(1 for t in times if t != t)
    if lost:
        die(f"{path}: the time column has {lost} empty or unreadable values in {len(times)} rows; export the log again")
    for i in range(1, len(times)):      # Section Time starts again at every section: make it one axis
        t = times[i] + off
        if t < times[i - 1]:
            off += times[i - 1] - t + 0.025
            t = times[i] + off
            back.append(times[i - 1])
        times[i] = t
    if back:
        log.notes.append(f"Section Time starts again {len(back)} times: joined to one axis, seconds after the first "
                         f"section are not those of PCLink (export with File Time)")
        log.restarts = [round(t + 0.025, 4) for t in back]
        log.markers += [(t, "time axis starts again (new section)", True) for t in log.restarts]
    shared = array("d", times)
    for j, (name, unit) in enumerate(zip(names, units)):
        if lows[j] in TIME_NAMES or not name:      # the unnamed second column is padding
            continue
        log.channels.append(Channel(name, unit, shared, cols[j]))
    log.sampled_rows = len(shared) * len(log.channels)
    if "Name" in log.details and "ECU Internal" in log.details["Name"]:
        log.notes.append("a CSV of an ECU log does not show the Record Resume markers: time may be cut out without a "
                         "trace; the native log is better")
    return log


def read_log(path, rate: Optional[float] = None, metric: bool = False, keep_damaged: bool = False) -> Log:
    raw = read_file(path, MAX_LOG, "log")
    if raw[4:6] == b"lf" or Path(path).suffix.lower() in (".llg", ".llgx", ".llg5"):
        log = read_native(path, raw)
    elif raw.lstrip()[:5] == b"<?xml":
        die(f"{path}: an XML file, not a log (.lte tables: link_table.py)")
    else:
        log = read_csv(path, raw)
    if not log.channels:
        die(f"{path}: no channel with samples")
    log.finish(rate, keep_damaged)
    if metric:
        convert_to_base(log)
    fill = [c.label for c in log.channels if filler(c)]
    if fill:
        log.notes.append(f"filler values, not measurements (constant and impossible): {', '.join(fill)}")
    return log


# ============================================================================ .lte tables


class Table:
    """One exported table [assumed: layout of four vendor and two third-party files, pclink.md section 14]."""

    def __init__(self, path: str, text: str, bom: bool):
        self.path, self.text, self.bom = path, text, bom
        self.x_id = self.y_id = 0
        self.xs: List[float] = []
        self.ys: List[float] = []
        self.cells: List[List[float]] = []       # [row][column], row 0 = first Y value
        self.attrs: Dict[str, str] = {}
        self.x_len = self.y_len = 0              # length of the stored lists, filler included

    @property
    def shape(self) -> Tuple[int, int]:
        return len(self.cells), len(self.cells[0])

    def axis(self, which: str) -> str:
        n = self.x_id if which == "x" else self.y_id
        return "none" if n == 0 else AXIS_NAMES.get(n, f"parameter {n}")

    def axis_label(self, which: str) -> str:
        name = self.axis(which)
        return f"{name} [{AXIS_UNITS[name]}]" if name in AXIS_UNITS else name

    def at(self, x: float, y: float = 0.0) -> float:
        """Bilinear; held at the edge [assumed: tables.md sections 1 and 2]."""
        return sum(wy * wx * self.cells[r][c] for r, wy in weights(self.ys or [0.0], y)
                   for c, wx in weights(self.xs or [0.0], x))


def weights(axis: Sequence[float], v: float) -> List[Tuple[int, float]]:
    if len(axis) == 1 or v <= axis[0]:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    k = bisect.bisect_right(axis, v) - 1
    f = (v - axis[k]) / (axis[k + 1] - axis[k])
    return [(k, 1 - f), (k + 1, f)]


LTE_TAG = "LinkTableImportExportInfoV2"


def _floats(text: str, what: str, path) -> List[float]:
    try:
        out = [float(x) for x in text.split(",")] if text.strip() else []
    except ValueError:
        die(f"{path}: {what} holds something that is not a number")
    if any(not finite(v) for v in out):
        die(f"{path}: {what} holds a value that is not finite")
    return out


def parse_lte(raw: bytes, path) -> Table:
    root = parse_xml(raw, path)
    if root.tag != "LinkStorage" or root.get("Type") != ".lte":
        die(f"{path}: XML, but not a table export (LinkStorage Type=\".lte\"): found {root.tag} Type="
            f"{root.get('Type')}")
    infos = root.findall(LTE_TAG)
    if len(infos) != 1:
        die(f"{path}: {len(infos)} {LTE_TAG} elements, expected 1; another PCLink version? Not guessed")
    a = dict(infos[0].attrib)
    try:
        text = raw.decode("utf-8-sig")
        cols, xid, yid = int(a["ColumnCount"]), int(a["XAxisFunction"]), int(a["YAxisFunction"])
        cells, xs, ys = (_floats(a[k], k, path) for k in ("CellValues", "XAxisValues", "YAxisValues"))
    except KeyError as e:
        die(f"{path}: attribute {e} is missing")
    except (ValueError, UnicodeDecodeError) as e:
        die(f"{path}: {e}")
    if cols < 1 or not cells or len(cells) % cols:
        die(f"{path}: {len(cells)} cells do not fill {cols} columns")
    rows = len(cells) // cols
    if (xs and len(xs) < cols) or (not xs and cols > 1) or (ys and len(ys) < rows) or (not ys and rows > 1):
        die(f"{path}: axis lists ({len(xs)} X, {len(ys)} Y) are shorter than the table ({cols} x {rows})")
    t = Table(str(path), text, raw.startswith(b"\xef\xbb\xbf"))
    t.attrs, t.x_id, t.y_id, t.x_len, t.y_len = a, xid, yid, len(xs), len(ys)
    t.xs, t.ys = xs[:cols], ys[:rows]            # what follows is filler in the third-party files
    t.cells = [cells[r * cols:(r + 1) * cols] for r in range(rows)]
    for which, ax in (("X", t.xs), ("Y", t.ys)):
        if any(b <= c for b, c in zip(ax[1:], ax)):
            die(f"{path}: the {which} axis does not rise from cell to cell: {', '.join(fmt(v) for v in ax)}")
    return t


def read_lte(path) -> Table:
    return parse_lte(read_file(path, MAX_XML, "table"), path)


# ============================================================================ PCLink folder


class Rtcr:
    """DefaultParameterConfig.rtcr: gauge ranges and colours, NOT ECU limits [help: parameters_menu]."""

    def __init__(self, folder):
        base = Path(folder)
        hits = [base] if base.is_file() else sorted(base.glob("DefaultParameterConfig.rtcr")) or sorted(
            base.glob("*/DefaultParameterConfig.rtcr"))
        if not hits:
            die(f"{folder}: no DefaultParameterConfig.rtcr here (give the PCLink program folder)")
        root = parse_xml(read_file(hits[0], MAX_XML, "parameter list"), hits[0])
        self.names: Dict[int, str] = {}
        self.limits: Dict[int, Tuple[float, float]] = {}   # hard low, hard high
        for p in root.iter("Parameter"):
            try:
                cid = int(p.get("DataId", ""))
            except ValueError:
                continue
            self.names[cid] = p.get("Name", "")
            prop = {q.get("Name"): q.get("Value") for q in p.iter("Property")}
            try:
                lo, hi, dlo, dhi = (float(prop[k]) for k in ("LowError", "HighError", "DisplayMin", "DisplayMax"))
            except (KeyError, TypeError, ValueError):
                continue
            # a limit outside the display range is off [help: parameters_menu]; 65500 is the shipped 'off'
            self.limits[cid] = (lo if lo >= dlo else NAN, hi if hi < 65500 and hi != dhi else NAN)


# ============================================================================ running a script


def clean(o):
    """JSON without NaN."""
    if isinstance(o, float):
        return round(o, 6) if finite(o) else None
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [clean(v) for v in o]
    return o


def print_json(o) -> None:
    print(json.dumps(clean(o), indent=1, ensure_ascii=False))


def add_command(sub, name: str, text: str, example: str, func: Callable, parents: Sequence = (), more: str = "",
                as_json: bool = True) -> argparse.ArgumentParser:
    """One subcommand: help line, description, example, --json and the function that runs it."""
    p = sub.add_parser(name, parents=list(parents), help=text, formatter_class=argparse.RawDescriptionHelpFormatter,
                       description=text[0].upper() + text[1:] + "." + ("\n\n" + more if more else ""),
                       epilog="example: " + example)
    if as_json:
        p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=func)
    return p


def run_main(build_parser: Callable, argv=None) -> int:
    """ToolError and file errors 2; closed pipe 0; anything unexpected 3 with one line."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    args = build_parser().parse_args(argv)
    try:
        code = args.func(args)
        sys.stdout.flush()
        return code
    except ToolError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except FileExistsError as e:
        print(f"error: {e.filename}: exists; these scripts never overwrite", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"error: {e.filename or ''}: {e.strerror or e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - last resort: one line, not a traceback
        print(f"internal error: {type(e).__name__}: {e} (a bug: report the command)", file=sys.stderr)
        return 3


if __name__ == "__main__":
    print(__doc__)
