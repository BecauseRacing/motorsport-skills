#!/usr/bin/env python3
"""Read, explain, compare, lint and edit MaxxECU tunes (.MaxxECU-save) offline.

Subcommands
  info     TUNE                     MTune version, ECU type, partial or full, engine, trigger,
                                    injectors, fuel, limits and the functions that are enabled
  show     TUNE NAME...             settings and tables with axis values and channel names
  explain  NAME... [--tune T]       what a setting means: label, help page, unit, limits, options,
                                    MTune tooltip, default
  diff     A B [--only PATTERN]     changed settings and table cells only; PATTERN is a prefix
                                    ('Trigger') or a glob ('VE Table*'), comma separated
  defaults TUNE --mtune DIR         what differs from MTune's own default tune: count per group,
           [--only PATTERN]         details for the names given
  origin   TUNE --mtune DIR         the vendor base map (or default tune) closest to TUNE: diff
                                    against it to see what the last tuner changed
  check    TUNE                     configuration lint with severity, evidence and citation
  apply    TUNE CHANGES -o OUT      write a NEW tune from a changes file and print the diff;
           [--partial OUT2]         also write a partial file holding only the changed items
  presets  TUNE|WORD --mtune DIR    search the MTune program folder: base maps, injectors,
                                    sensors and help pages

How a .MaxxECU-save stores data (172 base maps of MTune 1.162.1, see maxxecu_save.py):
  * Settings are <ECUSettingsItem name="...">value</ECUSettingsItem> in display units, except
    that options are bare integers. A curve is a comma separated list.
  * A table is <DynamicTable> with X, Y and Z axes and one data block per Z value. Each axis
    names its input as AxisDataSource = real-time channel ID (the [number] in a log header).
    Fixed-axis tables keep a placeholder source (for example 61 = RPM on a volts axis):
    trust the axis values, not the channel name, on those.
  * Row 0 of a block is the first (normally lowest) Y value. MTune shows the highest load at
    the top; `show` does the same and labels each row with its FILE row index (r0 = first).
  * Changes files and diffs use zero-based z/row/col in FILE order.
  * "Engine Fireorder N" holds a zero-based cylinder number, 255 = unused [maps: inferred].
  * "Fuel StoichAFR" holds AFR x 10 (147 = 14.7) [maps: inferred].
  * Non-ASCII text typed on a Windows PC is in the Windows code page (cp1252).
  * MTune keeps old values in fields the current mode ignores: tooth counts under a decoder other
    than missing tooth / multitooth, dwell time in dwell table mode, a disabled secondary injector
    set, a disabled function's settings. info, show, diff and apply mark them UNUSED; check never
    reasons from them.

Changes file (for apply):
  {"title": "...", "changes": [
     {"name": "Revlimit RPM", "value": 7200, "reason": "..."},
     {"name": "Fuel Injdeadtime TimePt", "value": [1.6, 1.2, 0.9, 0.8, 0.7, 0.6]},
     {"name": "VE Table 1", "cells": [{"row": 0, "col": 3, "z": 0, "value": 55}]},
     {"name": "Lambda Table 1", "table": [[...], ...]},        # Y x X, or Z x Y x X
     {"name": "IgnAdv Table 1", "axis": {"x": [1000, 2000, ...]}}]}
  Raw settings (spec="noscalesave": warning levels, user output compare and hysteresis values,
  bit-builder, PWM and monitor compares) take the RAW integer of the channel they compare
  with: 1020 on CLT (scale 0.1) means 102.0 C. Give the raw number; apply prints what it means.
  6553.5, 65.535, 65535 and -0.1 are memory never written ("not set"), not values.
  Sizes cannot change (resize in MTune). Scripts and Fileinfo cannot be edited. Unknown
  names are refused. With --mtune, values outside the definition's min..max are refused
  (--ignore-limits overrides: some option limits in the definitions are older than the
  options, e.g. Engine Cylcount min 4 while vendor base maps use 2 and 3 cylinders).

--partial: vendor files in BaseMaps/Load in tunes hold <Fileinfo> and the settings of one
  page. MTune reads them with a right click on a settings tree, "load page from another file"
  [help: can-external_devices-canchecked_mce18, software_releases-1_122]. The help documents
  this for whole pages only. It does NOT say what MTune does with settings of that page that
  the file lacks, nor whether such a file may hold tables (no vendor example does). Treat the
  partial file as a review aid and check the result in MTune before writing it to an ECU.

Sources of meaning, all optional except where a subcommand says --mtune is required:
  maxxecu_names.json next to this script: option labels, help pages, notes.
  --mtune DIR, the MTune program folder: limits, scale, units, first version, tooltips,
  channel names and the default tunes. DIR defaults to the install path the help names
  (C:\\Program Files (x86)\\MaxxECU MTune) when that folder exists.

Exit codes: 0 ok, 1 check found error-severity findings (presets: nothing found), 2 bad input.
"""

from __future__ import annotations

import argparse
import copy
import fnmatch
import html
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import maxxecu_can as mcan  # noqa: E402
import maxxecu_defs as md  # noqa: E402
import maxxecu_save as ms  # noqa: E402

HERE = Path(__file__).resolve().parent
NAMES_FILE = HERE / "maxxecu_names.json"
# The help writes "C:\Program (x86)\MaxxECU MTune\" [help: settings-can-inputs]; both are tried.
MTUNE_DEFAULTS = [r"C:\Program Files (x86)\MaxxECU MTune", r"C:\Program (x86)\MaxxECU MTune"]
NOISE_INFO = {"Edittime", "ECUSerial"}

# Channel IDs seen in a log header [log]; used when neither --mtune nor the names file name them.
LOG_CHANNELS = {
    5: "Lambda", 17: "IAT", 18: "CLT", 19: "Throttle position", 20: "MAP", 21: "Battery voltage",
    60: "Ignition angle", 61: "RPM", 64: "Fuel duty primary", 71: "Last error code",
    80: "Total ignition correction", 81: "Lambda target", 108: "Error code count",
    188: "Intake cam 1 position", 192: "Intake cam 1 ctrl duty", 198: "Intake cam target",
    204: "Main throttle 1 position", 207: "Backup pedal position", 401: "User PWM Table 1",
    488: "Knock count", 498: "Log timestamp", 499: "Primary fuel pressure", 584: "Fuel cut reason",
    585: "Ignition cut reason", 656: "Knocklevel all peak", 669: "Knock detected",
    804: "Oil pressure", 805: "Oil temp", 815: "Knock sensitivity",
}

TEMP_CHANNELS = {"17": "IAT", "18": "CLT", "805": "oil temperature"}  # scale 0.1 C

# Built-in MAP sensor, absolute kPa, by <EcuHWType>; also used by maxxecu_basemap.py. GEN2 TRACK: its
# guide gives no figure, so it stays unknown, as does any type not listed.
INTERNAL_MAP = {
    "MINI": (400, "pdf: quickstart p3, v1 p28"), "STREET": (400, "pdf: quickstart p3, v1 p28"),
    "SPORT": (400, "pdf: quickstart p3, v1 p28"), "RACE": (400, "pdf: quickstart p3, v1 p28"),
    "PRO": (400, "pdf: quickstart p3, v1 p28"), "V1": (400, "pdf: v1 p28"),
    "GEN2 RACE": (550, "pdf: race-gen2 p3"), "GEN2 SPORT": (550, "pdf: sport-gen2 p3"),
}

MAP_CH, RPM_CH, VBAT_CH = 20, 61, 21
MAIN_TABLES = ("VE Table 1", "IgnAdv Table 1", "Lambda Table 1")
SEVERITY = {"error": 0, "warn": 1, "info": 2}

# Memory never written by that firmware: 65535 or -1 times the scale [maps: Trigger Adv Crank Tolerance].
NOT_SET = (6553.5, 65.535, 65535.0, -0.1)
# Settings that hold the RAW integer of the channel they compare with (spec="noscalesave"), and the
# sibling setting holding that channel ID [mtune: ecuSettingsDefinitions.xml]. Used without --mtune.
RAW_NAME = re.compile(r"^(.*) (Compare|Hysteresis|Level\d+|MinRTVal|MaxRTVal)$")
RAW_FAMILIES = re.compile(r"^(GPO \d+ In [A-E]|PDM\d+ GPO \d+ In [A-E]|WarnSys CH\d+|BitBuild \d+ Bit \d+|"
                          r"GPPWM\d+ (On|Max)|GPPulse\d+ On|TachMonitor \d+|SpeedoMonitor \d+|"
                          r"(CAN ECU|PDM\d+) Keypad \d+ \d+ LED\d+) ")


# Option numbers read from vendor maps, not from a vendor list [maps: inferred]:
AIN_EXT_MAP, AIN_OIL_PRESSURE = "100", "150"  # USERAIN n Class: user names "MAP"/"External MAP", "Oil Pressure"
DIN_ETHANOL = "112"                            # DIN/Pulse PinFunc on all 4 flex-fuel maps (StoichAFR 1)
STOICH_FLEX = 1.0                              # Fuel StoichAFR 1, outside the 20..220 range: flex fuel
# Fuel StoichAFR (AFR x 10) -> fuel: 147/97/102/90 by map names, 64 [assumed] [maps: Fuel StoichAFR]
STOICH_FUEL = {147: "petrol", 97: "E85", 102: "E75", 90: "E100", 64: "methanol", 1: "flex fuel [inferred]"}


def stoich_fuel(v: Optional[float]) -> str:
    if v is None:
        return ""
    if v in STOICH_FUEL:
        return STOICH_FUEL[v]
    return "petrol-like" if v >= 140 else "alcohol blend" if v >= 20 else "unknown code"
# Built-in knock inputs: RACE, GEN2 RACE, PRO REV10+; none on MINI, STREET, SPORT, V1
# [help: advanced-built_in_knock_control]. GEN2 SPORT/TRACK sheets show knock inputs, so they are not listed.
NO_KNOCK_HW = ("MINI", "STREET", "SPORT", "V1")


def unused(t: ms.Tune, name: str) -> str:
    """Why the current mode ignores this field, or ''. MTune keeps old or default values in such
    fields (64 base maps keep the 60-2 default beside another trigger decoder) [maps: Trigger Wheeltype],
    so nothing may be read from them. Option numbers: see references/tables.md [maps: inferred]."""
    it, base = t.items, short(name)

    def off(gate: str) -> bool:
        return it.get(gate) == "0"
    wheel = it.get("Trigger Wheeltype")
    if base == "Trigger Toothcount" and wheel not in (None, "1", "2") or \
            base == "Trigger Missingtoothcount" and wheel not in (None, "1"):
        return f"Trigger Wheeltype={wheel}: teeth are counted only by missing tooth (1)" + \
            ("" if base == "Trigger Missingtoothcount" else " and multitooth + home (2)")
    mode = it.get("Ign Dwellmode")
    if mode is not None:
        used = {"Ign Dwelltime": "0", "Ign Dwell BattcorrPt": "0", "Ign Dwell VBattPt": "0",
                "Ign Dwell MAPcorr MAPPt": "0", "Ign Dwell MAPcorr CorrPt": "0", "Ign Dwellduty": "1",
                "Dwell Table": "2"}.get(base)
        if used is not None and mode != used:
            return f"Ign Dwellmode={mode} (0 time + corrections, 1 duty, 2 table [inferred])"
    rtype = it.get("Revlimit Rpm Type")  # 0 single, 1 two values by input, 2 table: help order
    need = {"Revlimit RPM": ("0", "1"), "Revlimit Secondary RPM": ("1",), "RevLimit Table": ("2",)}.get(base)
    if rtype is not None and need and rtype not in need:
        return f"Revlimit Rpm Type={rtype} (0 single, 1 two values, 2 table [inferred])"
    for prefix, gate in (("SecFuel ", "SecFuel Enable"), ("Secondary Injectors ", "SecFuel Enable"),
                         ("InjDeadTime Secondary", "SecFuel Enable"), ("BoostCut ", "BoostCut Enable"),
                         ("Launchctrl ", "Launchctrl Enable"), ("KnockCtrl ", "KnockCtrl Enable"),
                         ("DBW ", "DBW Enable"), ("OilPressureCut ", "OilPressureCut Enable")):
        if base.startswith(prefix) and base != gate and off(gate):
            return f"{gate}=0"
    m = re.match(r"^VVT(\d) ", base)
    if m and base != f"VVT{m.group(1)} Enable" and off(f"VVT{m.group(1)} Enable"):
        return f"VVT{m.group(1)} Enable=0"
    return ""


class ToolError(Exception):
    """Bad command-line input; main() prints it as one line and exits 2."""


def die(msg: str) -> None:
    raise ToolError(msg)


def fmt(v) -> str:
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return str(v)
        return ms.number_text(v) if abs(v) < 1e15 else f"{v:g}"
    if v is None:
        return "-"
    return str(v)


def cite(kind: str, where: str) -> str:
    """A source marker built at run time (kept apart so the citation checker does not read it as one)."""
    return f"[{kind}: {where}]"


def to_float(text) -> Optional[float]:
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def unwritten(v: float) -> bool:
    return any(math.isclose(v, n) for n in NOT_SET)


def not_set(text: str) -> bool:
    """True for a value MTune never wrote (all values of a curve)."""
    vals = [to_float(x) for x in str(text).split(",")]
    return bool(vals) and all(v is not None and unwritten(v) for v in vals)


def short(name: str) -> str:
    return name[:-5] if name.endswith(" data") else name


def group_of(name: str) -> str:
    return re.split(r"[ \d]", name, maxsplit=1)[0] or name


def template_of(name: str) -> str:
    return re.sub(r"\d+", "{n}", name)


# --------------------------------------------------------------------------- names file


def _key_regex(key: str) -> Optional[re.Pattern]:
    if "{" not in key:
        return None
    parts = re.split(r"\{\w*\}", key)
    return re.compile("^" + r"(\d+)".join(re.escape(p) for p in parts) + "$", re.IGNORECASE)


class Names:
    """maxxecu_names.json: settings / tables keyed by name ({n} = any index), channels by ID.
    Every part is optional; a missing file gives an empty dictionary."""

    def __init__(self, data: dict, path: str = ""):
        self.path, self.ok = path, bool(data)
        part = {k: data.get(k) if isinstance(data.get(k), dict) else {} for k in ("settings", "tables", "channels")}
        self.settings, self.tables = part["settings"], part["tables"]
        self.channels: Dict[int, dict] = {int(k): v if isinstance(v, dict) else {"name": str(v)}
                                          for k, v in part["channels"].items() if str(k).isdigit()}
        self._patterns = [(rx, k, src) for src in (self.settings, self.tables)
                          for k in src for rx in [_key_regex(k)] if rx]
        self._lower = {k.lower(): (k, src) for src in (self.tables, self.settings) for k in src}

    @classmethod
    def load(cls, path: Optional[str]) -> "Names":
        p = Path(path) if path else NAMES_FILE
        if not p.is_file():
            if path:
                die(f"{path}: names file not found")
            return cls({}, "")
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            if path:
                die(f"{path}: not a readable JSON names file ({e})")
            print(f"note: {p} is unreadable ({e}); continuing without it", file=sys.stderr)
            return cls({}, "")
        return cls(data if isinstance(data, dict) else {}, str(p))

    def entry(self, name: str) -> Tuple[Optional[dict], str]:
        """(entry, key) for a setting or table name as it appears in a tune."""
        for cand in (name, short(name), f"{name} data"):
            hit = self._lower.get(cand.lower())
            if hit and isinstance(hit[1][hit[0]], dict):
                return hit[1][hit[0]], hit[0]
        for cand in (name, short(name)):
            for rx, k, src in self._patterns:
                if rx.match(cand) and isinstance(src[k], dict):
                    return src[k], k
        return None, ""

    def values(self, name: str) -> Dict[str, str]:
        vals = (self.entry(name)[0] or {}).get("values")
        return {str(k): str(v.get("label", "") if isinstance(v, dict) else v)
                for k, v in vals.items()} if isinstance(vals, dict) else {}

    def label(self, name: str, value: str) -> str:
        f = to_float(value)
        key = str(int(f)) if f is not None and f == int(f) else value
        return self.values(name).get(key, "")

    def codes(self, name: str, *words: str) -> List[str]:
        """Option codes whose label holds every word (case-insensitive)."""
        return [k for k, lab in self.values(name).items() if all(w.lower() in lab.lower() for w in words)]

    def channel(self, cid: int) -> str:
        e = self.channels.get(cid)
        return str(e.get("name", "")) if e else ""

    def search(self, word: str) -> List[str]:
        w = word.lower()
        return [k for src in (self.settings, self.tables) for k, e in src.items()
                if w in (k + " " + (json.dumps(e) if isinstance(e, dict) else "")).lower()]


# --------------------------------------------------------------------------- MTune program folder


def preset_tables(root: ET.Element, path: str) -> Dict[str, ms.Table]:
    out = {}
    for e in root.iter("DynamicTable"):
        try:
            out[short(e.get("name", ""))] = ms.parse_table(e, e.get("name", ""), path)
        except ms.SaveError:
            continue
    return out


class MTune:
    def __init__(self, root: Path):
        self.root = root
        self._defs: Optional[md.Defs] = None
        self.defs_error = ""
        self._defaults: Dict[str, Optional[ms.Tune]] = {}
        self._inj: Optional[List[dict]] = None
        self._sens: Optional[List[dict]] = None

    @property
    def defs(self) -> Optional[md.Defs]:
        """None when the definition files are missing or broken; defs_error says why."""
        if self._defs is None and not self.defs_error:
            try:
                self._defs = md.load(self.root)
            except md.DefsError as e:
                self.defs_error = str(e)
        return self._defs

    def default_tune(self, ecu: str = "") -> Tuple[Optional[ms.Tune], str]:
        """MTune's all-defaults tune: default2 for GEN2, default for the rest [mtune: default.MaxxECU-save]."""
        name = "default2.MaxxECU-save" if ecu.upper().startswith("GEN2") else "default.MaxxECU-save"
        if name not in self._defaults:
            try:
                self._defaults[name] = ms.load(self.root / name)
            except ms.SaveError:
                self._defaults[name] = None
        return self._defaults[name], name

    def _scan(self, folder: str) -> List[Tuple[Path, ET.Element]]:
        out = []
        for p in sorted((self.root / folder).glob("*.xml")):
            try:
                out.append((p, md.read_xml(p)))
            except md.DefsError:
                continue
        return out

    def injectors(self) -> List[dict]:
        """Injector presets: items, and tables that carry data (some vendor files hold axes only)."""
        if self._inj is None:
            self._inj = [{"index": (r.findtext("PredefFileIndex") or "").strip(),
                          "name": (r.findtext("PredefFileName") or p.stem).strip(), "file": p.name,
                          "class": (r.findtext("PredefFileClass") or "").strip(),
                          "items": {e.get("name", ""): (e.text or "").strip() for e in r.iter("ECUSettingsItem")},
                          "tables": preset_tables(r, p.name)}
                         for p, r in self._scan("predef")]
        return self._inj

    def sensors(self) -> List[dict]:
        if self._sens is None:
            tags = (("index", "SensorIndex"), ("class", "SensorClass"), ("name", "SensorName"), ("unit", "UnitName"))
            self._sens = [dict({k: (r.findtext(tag) or "").strip() for k, tag in tags}, file=p.name)
                          for p, r in self._scan("sensors")]
        return self._sens

    def basemaps(self) -> List[Path]:
        return sorted((self.root / "BaseMaps").rglob("*.MaxxECU-save"))

    def help_pages(self) -> List[Path]:
        return sorted((self.root / "webhelp").glob("*.htm*"))


def find_mtune(arg: Optional[str], required: bool) -> Optional[MTune]:
    if arg:
        p = Path(arg)
        if not p.is_dir():
            die(f"--mtune {arg}: not a folder")
        if not (p / "BaseMaps").is_dir() and not (p / "ecuSettingsDefinitions.xml").is_file():
            die(f"--mtune {arg}: no BaseMaps or ecuSettingsDefinitions.xml; give the MTune program folder")
        return MTune(p)
    for d in MTUNE_DEFAULTS:
        if Path(d).is_dir():
            return MTune(Path(d))
    if required:
        die("give --mtune DIR, the MTune program folder (normally C:\\Program Files (x86)\\MaxxECU MTune)")
    return None


# --------------------------------------------------------------------------- context


class Ctx:
    def __init__(self, names: Names, mt: Optional[MTune]):
        self.names, self.mt = names, mt

    def setting(self, name: str) -> Optional[md.Setting]:
        return self.mt.defs.setting(name) if self.mt and self.mt.defs else None

    def channel(self, cid: int) -> str:
        if self.mt and self.mt.defs:
            c = self.mt.defs.channels.get(cid)
            if c:
                return c.name
        return self.names.channel(cid) or LOG_CHANNELS.get(cid, "")

    def unit(self, name: str, t: Optional[ms.Tune] = None) -> str:
        if re.match(r"^ClosedBoost Target\d Table$", short(name)):
            # Tagged relpressure, but the meaning follows the mode: 0 target MAP (absolute), 1 above sea-level
            # ambient, 2 above current baro; order of the tooltip [mtune: helpDef.eng.xml] [inferred]
            mode = t.items.get("ClosedBoost BoostTablePressureMode") if t else None
            return {"0": "kPa abs (target MAP, BoostTablePressureMode 0)",
                    "1": "kPa above sea-level ambient (BoostTablePressureMode 1)",
                    "2": "kPa above current baro (BoostTablePressureMode 2)"}.get(
                mode, "kPa: absolute or above ambient, see ClosedBoost BoostTablePressureMode"
                + (f" (={mode}, not a known option)" if mode else ""))
        s = self.setting(name)
        if s and s.unit:
            return s.unit
        e, _ = self.names.entry(name)
        return str((e or {}).get("unit", "") or "")

    def raw_text(self, t: Optional[ms.Tune], name: str, value: str) -> str:
        """For a setting stored as the raw channel integer: what it means, else ''."""
        s = self.setting(name)
        if s is not None and not s.raw:
            return ""
        m = RAW_NAME.match(name)
        if s is None and not (m and RAW_FAMILIES.match(name + " ")):
            return ""
        cid = None
        if m and t is not None:
            for suffix in (" ID", " Index", " RT Index"):
                cid = t.number(m.group(1) + suffix)
                if cid is not None:
                    break
        ch = self.mt.defs.channels.get(int(cid)) if cid is not None and self.mt and self.mt.defs else None
        v = to_float(value)
        if ch is None or v is None:
            where = f" of channel {int(cid)}" if cid is not None else ""
            return f"raw channel number{where}; scale needs --mtune" if not self.mt else f"raw channel number{where}"
        shown = v * (ch.scale or 1)
        return f"raw channel number = {fmt(shown)} {ch.unit} on {ch.name}[{ch.id}]".replace("  ", " ")

    def value_note(self, t: Optional[ms.Tune], name: str, value: str) -> str:
        idle = unused(t, name) if t is not None else ""
        if not_set(value):
            return "not set" + (f"; UNUSED: {idle}" if idle else "")
        return "; ".join(x for x in (self.names.label(name, value), self.raw_text(t, name, value),
                                     f"UNUSED: {idle}" if idle else "") if x)


def context(a) -> Ctx:
    return Ctx(Names.load(getattr(a, "names_file", None)), find_mtune(getattr(a, "mtune", None), False))


def is_full(t: ms.Tune) -> bool:
    return "Engine Cylcount" in t.items and bool(t.tables)


def all_names(t: ms.Tune) -> List[str]:
    return list(t.items) + [short(n) for n in t.tables]


def match_names(patterns: List[str], names: List[str]) -> List[str]:
    lower = {n.lower(): n for n in names}
    out: List[str] = []
    for p in patterns:
        pl = short(p).lower()
        if pl in lower:
            hits = [lower[pl]]
        elif any(c in p for c in "*?["):
            hits = [n for n in names if fnmatch.fnmatchcase(n.lower(), pl)]
        else:
            hits = [n for n in names if pl in n.lower()]
        out += [h for h in hits if h not in out]
    return out


# --------------------------------------------------------------------------- info

KEY_FACTS = [
    ("Engine", ["Engine Type", "Engine Cylcount", "Engine Volume", "Engine Crank RPM", "Ign Method",
                "Fuel Injmethod", "Cylinder TDC Mode"]),
    ("Trigger", ["Trigger Wheeltype", "Trigger Input Type", "Trigger Toothcount", "Trigger Missingtoothcount",
                 "Trigger Firsttoothangle", "Trigger Polarity", "Trigger Pullup"]),
    ("Injectors", ["Fuel InjectorPredef", "Fuel Injflow", "Fuel Injdeadtime BattVPt", "Fuel Injdeadtime TimePt",
                   "Fuel Injdrv Use PHDriver", "Fuel Injdrv Peakcurrent", "Fuel Injdrv Holdcurrent",
                   "MainFuel Injectors Per Output", "MainFuel Injectors Per Cylinder",
                   "Primary Injectors Flow Source", "SecFuel Enable", "SecFuel InjectorPredef", "SecFuel Injflow"]),
    ("Fuel", ["Fuel StoichAFR", "Lambdareg Type", "O2 Sensor Type", "Flexfuel Custom Scale"]),
    ("Ignition", ["Ign Dwellmode", "Ign Dwelltime", "Ign Minsparktime", "Ign Invert", "Ign Crank Angle"]),
    ("Limits", ["Revlimit RPM", "Revlimit Ctrlrange", "Revlimit Type", "Revlimit Rpm Type", "BoostCut Enable",
                "BoostCut MAP level", "Launchctrl Enable", "Launchctrl RPM Limit"]),
]


def fireorder(t: ms.Tune) -> Optional[str]:
    n = t.number("Engine Cylcount")
    if not n or "Engine Fireorder 1" not in t.items:
        return None
    vals = [t.number(f"Engine Fireorder {i}", 255) for i in range(1, int(n) + 1)]
    return "-".join("?" if v is None or v >= 255 else str(int(v) + 1) for v in vals)


def fact_value(t: ms.Tune, ctx: Ctx, name: str) -> str:
    v = t.items[name]
    extra = []
    note = ctx.value_note(t, name, v)
    if note:
        extra.append(note)
    if name.endswith("StoichAFR") and to_float(v) is not None:
        extra.append((f"AFR {to_float(v) / 10:g}, " if to_float(v) >= 20 else "") + stoich_fuel(to_float(v)))
    u = ctx.unit(name)
    return (v + (f" {u}" if u else "") + (f"  ({'; '.join(extra)})" if extra else "")).strip()


def enabled_functions(t: ms.Tune) -> Tuple[List[str], Dict[str, int]]:
    plain, indexed = [], Counter()
    for n, v in t.items.items():
        if not re.search(r"\bEnable$", n) or to_float(v) in (None, 0.0):
            continue
        if re.search(r"\d", n):
            indexed[template_of(n)] += 1
        else:
            plain.append(n if v == "1" else f"{n}={v}")
    return plain, indexed


def wrap(words: List[str], width: int = 100) -> List[str]:
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + len(w) + 2 > width:
            lines.append(cur)
            cur = ""
        cur = f"{cur}, {w}" if cur else w
    return lines + ([cur] if cur else [])


def cmd_info(a) -> int:
    t = ms.load(a.tune)
    ctx = context(a)
    full = is_full(t)
    plain, indexed = enabled_functions(t)
    facts = {title: {n: t.items[n] for n in names if n in t.items} for title, names in KEY_FACTS}
    groups = Counter(map(group_of, t.items))
    if a.json:
        print(json.dumps({"file": a.tune, "fileinfo": t.info, "full": full, "settings": len(t.items),
                          "tables": len(t.tables), "scripts": sorted(t.scripts), "encoding": t.encoding,
                          "firing_order": fireorder(t), "facts": facts, "enabled": plain,
                          "enabled_indexed": indexed, "groups": groups}, indent=1))
        return 0
    i = t.info
    print(f"file        {a.tune}")
    print(f"MTune       {i.get('Softwareversion', '?')}   firmware {i.get('ECUFWVersion', '?')}")
    print(f"ECU         {i.get('EcuHWType', '?')}   hardware rev {i.get('ECUHWVersion', '?')}   "
          f"features {i.get('ECUFeatures', '?')}   edited {i.get('Edittime', '?')}")
    kind = "full tune" if full else "PARTIAL file (settings of some pages, as in BaseMaps/Load in tunes)"
    print(f"content     {kind}: {len(t.items)} settings, {len(t.tables)} tables, {len(t.scripts)} scripts with text")
    if t.encoding != "utf-8":
        print(f"text        non-ASCII names read as {t.encoding} (Windows code page)")
    if not full:
        print("groups      " + ", ".join(f"{g} {c}" for g, c in groups.most_common(12)))
    if not ctx.names.ok:
        print("note        no maxxecu_names.json: option numbers are shown without labels")
    for title, names in KEY_FACTS:
        rows = [n for n in names if n in t.items]
        if not rows:
            continue
        print(f"{title}:")
        if title == "Engine" and fireorder(t):
            print(f"  {'firing order (1-based)':<34} {fireorder(t)}")
        for n in rows:
            print(f"  {n:<34} {fact_value(t, ctx, n)}")
    for tn in MAIN_TABLES:
        tb = t.table(tn)
        if tb:
            print(f"  {tn:<34} {axis_text(tb.x, ctx)} x {axis_text(tb.y, ctx)}"
                  + (f" x {axis_text(tb.z, ctx)}" if len(tb.z.values) > 1 else ""))
    if plain or indexed:
        print("enabled (setting ending in Enable, value not 0):")
        for line in wrap(plain):
            print("  " + line)
        if indexed:
            print("  indexed: " + ", ".join(f"{k} x{c}" for k, c in sorted(indexed.items())))
    return 0


# --------------------------------------------------------------------------- show


def axis_text(ax: ms.Axis, ctx: Ctx) -> str:
    name = ctx.channel(ax.source) or "?"
    lo, hi = (ax.values[0], ax.values[-1]) if ax.values else (0, 0)
    return f"{name}[{ax.source}] {fmt(lo)}..{fmt(hi)} ({len(ax.values)})"


def limits_text(ctx: Ctx, name: str) -> str:
    s = ctx.setting(name)
    if not s:
        return ""
    parts = []
    if s.minimum is not None or s.maximum is not None:
        parts.append(f"{fmt(s.minimum)}..{fmt(s.maximum)}")
    if s.scale:
        parts.append(f"step {fmt(s.scale)}")
    if s.version:
        parts.append(f"since {s.version}")
    return "[" + ", ".join(parts) + "]" if parts else ""


def fixed_axis(table: str, label: str) -> str:
    """Axes whose input is fixed whatever the source field says [help: settings-fuel-fuel_inj_general]."""
    if short(table) in ("InjDeadTime Primary Table", "InjDeadTime Secondary Table"):
        return {"X": "battery voltage", "Y": "fuel pressure"}.get(label, "")
    return ""


def render_table(tb: ms.Table, ctx: Ctx, max_cols: int = 32, t: Optional[ms.Tune] = None) -> List[str]:
    nz, ny, nx = tb.shape
    u = ctx.unit(tb.name, t)
    lines = [f"{short(tb.name)}  [Z{nz} x Y{ny} x X{nx}]{' ' + u if u else ''} {limits_text(ctx, tb.name)}".rstrip()]
    entry, _ = ctx.names.entry(tb.name)
    for label, ax in (("X", tb.x), ("Y", tb.y), ("Z", tb.z)):
        if label == "X" or len(ax.values) > 1:
            src = f"{ctx.channel(ax.source) or 'channel'} [{ax.source}]"
            fixed = fixed_axis(tb.name, label)
            meant = fixed or str((entry or {}).get(label.lower(), "") or "")
            if meant and meant.lower() not in src.lower():
                src += f" (source field; the axis is {meant})"
            lines.append(f"  {label}: {src}  " + ",".join(fmt(v) for v in ax.values))
    if ny > 1:
        lines.append("  rows printed highest Y first; rN = file row index (r0 = first Y value)")
    cells = [[[fmt(v) for v in row] for row in block] for block in tb.data]
    w = max([len(s) for b in cells for r in b for s in r] + [len(fmt(v)) for v in tb.x.values] + [4])
    yw = max([len(fmt(v)) for v in tb.y.values] + [3])
    for zi, block in enumerate(cells):
        if nz > 1:
            lines.append(f"  -- z{zi}: {ctx.channel(tb.z.source) or 'Z'} = {fmt(tb.z.values[zi])}")
        lines.append(" " * (yw + 8) + " ".join(f"{fmt(v):>{w}}" for v in tb.x.values[:max_cols]))
        for yi in range(ny - 1, -1, -1):
            yl = fmt(tb.y.values[yi]) if ny > 1 else ""
            lines.append(f"  r{yi:<3}{yl:>{yw}} |" + " ".join(f"{s:>{w}}" for s in block[yi][:max_cols]))
    if nx > max_cols:
        lines.append(f"  ({nx - max_cols} more columns not shown)")
    return lines


def table_json(tb: ms.Table, ctx: Ctx, t: Optional[ms.Tune] = None) -> dict:
    def ax(a):
        return {"source": a.source, "channel": ctx.channel(a.source), "values": a.values}
    return {"shape": list(tb.shape), "x": ax(tb.x), "y": ax(tb.y), "z": ax(tb.z), "data": tb.data,
            "unit": ctx.unit(tb.name, t)}


def cmd_show(a) -> int:
    t = ms.load(a.tune)
    ctx = context(a)
    names = match_names(a.names, all_names(t))
    if not names:
        die(f"no setting or table matches {' '.join(a.names)} in {a.tune}")
    if a.json:
        out = {}
        for n in names[:a.limit]:
            tb = t.table(n) if n not in t.items else None
            out[n] = table_json(tb, ctx, t) if tb else {"value": t.items[n], "meaning": ctx.value_note(t, n, t.items[n]),
                                                     "unit": ctx.unit(n)}
            out[n]["unused"] = unused(t, n)
        print(json.dumps(out, indent=1))
        return 0
    if len(names) > a.limit:
        top = ", ".join(f"'{g}' {c}" for g, c in Counter(map(group_of, names)).most_common(6))
        print(f"{len(names)} matches; showing first {a.limit}. Narrow it: an exact name, a glob anchored at the "
              f"start ('VE Table*' instead of 've'), or more words; matches by group: {top}. "
              "Or raise --limit.")
    shown = 0
    for n in names[:a.limit]:
        tb = t.table(n) if n not in t.items else None
        if tb and (len(names) == 1 or a.tables or shown < 3):
            shown += 1
            print("\n".join(render_table(tb, ctx, t=t)))
            if unused(t, n):
                print(f"  UNUSED: {unused(t, n)}")
        elif tb:
            print(f"{n:<44} [table {'x'.join(map(str, tb.shape))}] (name it alone or use --tables)")
        else:
            print(f"{n:<44} {fact_value(t, ctx, n)} {limits_text(ctx, n)}".rstrip())
    return 0


# --------------------------------------------------------------------------- explain


def describe(entry: dict) -> List[str]:
    out = []
    for k in ("label", "page", "unit", "x", "y", "z", "size", "note", "basis", "values_basis", "evidence"):
        v = entry.get(k)
        if v in (None, "", [], {}):
            continue
        if k == "page":
            pages = v if isinstance(v, list) else [v]
            v = cite("help", ", ".join(str(p).replace(".html", "") for p in pages))
        out.append(f"  {k:<13} {json.dumps(v) if isinstance(v, (dict, list)) else v}")
    return out


def cmd_explain(a) -> int:
    ctx = context(a)
    t = ms.load(a.tune) if a.tune else None
    defs = ctx.mt.defs.settings if ctx.mt and ctx.mt.defs else {}
    pool = set(ctx.names.settings) | set(ctx.names.tables) | {short(n) for n in defs} | (set(all_names(t)) if t else set())
    results: List[str] = []
    for pat in a.names:
        hits = match_names([pat], sorted(pool)) or ctx.names.search(pat)
        results += [h for h in hits if h not in results]
    if not results:
        srcs = [s for s, ok in (("names file", ctx.names.ok), ("--mtune", bool(ctx.mt)), ("--tune", bool(t))) if ok]
        die(f"nothing matches {' '.join(a.names)}" + (f" in {', '.join(srcs)}" if srcs else
            ": no names file next to the script, and neither --tune nor --mtune given"))
    default, dname = ctx.mt.default_tune(t.info.get("EcuHWType", "") if t else "") if ctx.mt else (None, "")
    out = []
    for n in results[:a.limit]:
        entry, key = ctx.names.entry(n)
        rec: dict = {"name": n, "key": key, "entry": entry or {}, "values": ctx.names.values(n)}
        s = ctx.setting(n)
        if s:
            rec["definition"] = {"type": s.kind, "min": s.minimum, "max": s.maximum, "step": s.scale,
                                 "unit": s.unit, "since": s.version, "gen2_only": s.gen2_only,
                                 "raw_channel_value": s.raw, "scale_link": s.scale_link}
            if s.help:
                rec["tooltip"] = s.help
        if default:
            dtb = default.table(n) if n not in default.items else None
            rec["default"] = (f"table {'x'.join(map(str, dtb.shape))}" if dtb else default.items.get(n))
        if t:
            tb = t.table(n) if n not in t.items else None
            rec["tune"] = (f"table {'x'.join(map(str, tb.shape))}, X {axis_text(tb.x, ctx)}, Y {axis_text(tb.y, ctx)}"
                           if tb else t.items.get(n, "(not in this tune)"))
        out.append(rec)
    if a.json:
        print(json.dumps(out, indent=1))
        return 0
    if not ctx.names.ok:
        print("note: no maxxecu_names.json; showing only what --tune / --mtune provide")
    if len(results) > a.limit:
        print(f"{len(results)} matches; showing first {a.limit} (use --limit)")
    for rec in out:
        print(rec["name"] + (f"   (entry {rec['key']})" if rec["key"] and rec["key"] != rec["name"] else ""))
        lines = describe(rec["entry"])
        if rec["values"]:
            lines.append("  options       " + "; ".join(f"{k} = {v}" for k, v in rec["values"].items()))
        if "definition" in rec:
            d = rec["definition"]
            txt = "  ".join(f"{k}={fmt(v)}" for k, v in d.items() if v not in (None, "", False))
            lines.append(f"  MTune def     {txt}  [mtune: ecuSettingsDefinitions.xml]")
        if "tooltip" in rec:
            lines.append(f"  tooltip       {rec['tooltip'][:400]}  [mtune: helpDef.eng.xml]")
        if rec.get("default") is not None:
            lines.append(f"  default       {rec['default']}  {cite('mtune', dname)}")
        if "tune" in rec:
            val = rec["tune"]
            lab = ctx.value_note(t, rec["name"], val)
            lines.append(f"  in tune       {val}{'  (' + lab + ')' if lab else ''}")
        print("\n".join(lines) if lines else "  (no description in the sources given)")
    return 0


# --------------------------------------------------------------------------- diff


def same(a: str, b: str) -> bool:
    if a == b:
        return True
    fa, fb = to_float(a), to_float(b)
    if fa is not None and fb is not None:
        return math.isclose(fa, fb, rel_tol=1e-9, abs_tol=1e-9)
    la, lb = a.split(","), b.split(",")
    if len(la) == len(lb) > 1:
        return all(same(x.strip(), y.strip()) for x, y in zip(la, lb))
    return False


def diff_tables(ta: ms.Table, tb: ms.Table) -> dict:
    d: dict = {"name": short(ta.name), "shape_a": list(ta.shape), "shape_b": list(tb.shape), "axes": {}, "cells": []}
    for k in "xyz":
        aa, ab = getattr(ta, k), getattr(tb, k)
        if aa.source != ab.source:
            d["axes"][f"{k}_source"] = [aa.source, ab.source]
        if aa.values != ab.values:
            d["axes"][k] = [aa.values, ab.values]
    if ta.shape != tb.shape:
        return d
    for zi, (ba, bb) in enumerate(zip(ta.data, tb.data)):
        for yi, (ra, rb) in enumerate(zip(ba, bb)):
            for xi, (va, vb) in enumerate(zip(ra, rb)):
                if not math.isclose(va, vb, abs_tol=1e-9):
                    d["cells"].append({"z": zi, "row": yi, "col": xi, "x": tb.x.values[xi], "y": tb.y.values[yi],
                                       "zv": tb.z.values[zi], "a": va, "b": vb})
    return d


def name_filter(spec: Optional[str]):
    """--only 'Trigger,VE Table*': a pattern with * ? [ is a glob, else a prefix; any case."""
    pats = [p.strip().lower() for p in (spec or "").split(",") if p.strip()]
    if not pats:
        return lambda n: True
    return lambda n: any(fnmatch.fnmatchcase(short(n).lower(), p) if any(c in p for c in "*?[")
                         else short(n).lower().startswith(p) for p in pats)


def diff_tunes(a: ms.Tune, b: ms.Tune, keep=lambda n: True) -> dict:
    info = {k: [a.info.get(k), b.info.get(k)] for k in sorted(set(a.info) | set(b.info))
            if k not in NOISE_INFO and a.info.get(k) != b.info.get(k)}
    changed: Dict[str, list] = {}
    for n, va in a.items.items():
        if n in b.items and keep(n) and not same(va, b.items[n]):
            changed.setdefault(group_of(n), []).append([n, va, b.items[n]])
    tables = []
    for n, tab in a.tables.items():
        if n in b.tables and keep(n):
            d = diff_tables(tab, b.tables[n])
            if d["axes"] or d["cells"] or d["shape_a"] != d["shape_b"]:
                tables.append(d)
    scripts = sorted(n for n in set(a.scripts) | set(b.scripts) if a.scripts.get(n) != b.scripts.get(n))

    def only(x: ms.Tune, y: ms.Tune) -> List[str]:
        return [n for n in sorted(set(x.items) - set(y.items)) + [short(n) for n in sorted(set(x.tables) - set(y.tables))]
                if keep(n)]
    return {"info": info, "settings": changed, "only_a": only(a, b), "only_b": only(b, a), "tables": tables,
            "scripts": scripts}


def print_diff(d: dict, ctx: Ctx, max_cells: int, la: str = "A", lb: str = "B",
               tune_a: Optional[ms.Tune] = None, tune_b: Optional[ms.Tune] = None) -> None:
    for k, (x, y) in d["info"].items():
        print(f"Fileinfo {k}: {x} -> {y}")
    n_set = sum(len(v) for v in d["settings"].values())
    print(f"{n_set} setting(s) changed, {len(d['tables'])} table(s) changed"
          + (f", {len(d['scripts'])} script(s) changed" if d["scripts"] else ""))
    for g in sorted(d["settings"]):
        print(f"[{g}]")
        for n, x, y in d["settings"][g]:
            lx, ly, u = ctx.value_note(tune_a, n, x), ctx.value_note(tune_b, n, y), ctx.unit(n)
            print(f"  {n}: {x}{' (' + lx + ')' if lx else ''} -> {y}{' (' + ly + ')' if ly else ''}"
                  + (f" {u}" if u else ""))
    for td in d["tables"]:
        print(f"[table] {td['name']}")
        if td["shape_a"] != td["shape_b"]:
            print(f"  size Z x Y x X: {td['shape_a']} -> {td['shape_b']} (cells not compared)")
        for k, (x, y) in td["axes"].items():
            if k.endswith("_source"):
                print(f"  {k[0].upper()} axis source: {ctx.channel(x) or '?'}[{x}] -> {ctx.channel(y) or '?'}[{y}]")
            else:
                print(f"  {k.upper()} axis: {','.join(map(fmt, x))} -> {','.join(map(fmt, y))}")
        cells = td["cells"]
        if not cells:
            continue
        deltas = [c["b"] - c["a"] for c in cells]
        print(f"  {len(cells)} cell(s) changed, change {fmt(min(deltas))}..{fmt(max(deltas))}")
        if len(cells) <= max_cells:
            for c in cells:
                z = f"z{c['z']} " if td["shape_b"][0] > 1 else ""
                print(f"    {z}r{c['row']} c{c['col']} (x={fmt(c['x'])}, y={fmt(c['y'])}): {fmt(c['a'])} -> {fmt(c['b'])}")
        else:
            rows = sorted({c["row"] for c in cells})
            cols = sorted({c["col"] for c in cells})
            print(f"    rows r{rows[0]}..r{rows[-1]}, cols c{cols[0]}..c{cols[-1]} (raise --max-cells to list)")
    for n in d["scripts"]:
        print(f"[script] {n}: text differs")
    for side, key in ((la, "only_a"), (lb, "only_b")):
        if d[key]:
            names = d[key]
            more = f" ... and {len(names) - 30} more" if len(names) > 30 else ""
            print(f"only in {side} ({len(names)}; different MTune versions or a partial file): "
                  + ", ".join(names[:30]) + more)


def cmd_diff(a) -> int:
    ta, tb = ms.load(a.a), ms.load(a.b)
    ctx = context(a)
    d = diff_tunes(ta, tb, name_filter(a.only))
    if a.json:
        print(json.dumps(d, indent=1))
        return 0
    print(f"A {a.a}  (MTune {ta.info.get('Softwareversion', '?')}, {ta.info.get('EcuHWType', '?')})")
    print(f"B {a.b}  (MTune {tb.info.get('Softwareversion', '?')}, {tb.info.get('EcuHWType', '?')})")
    print_diff(d, ctx, a.max_cells, tune_a=ta, tune_b=tb)
    return 0


def idle_names(t: ms.Tune) -> set:
    """Settings and tables the mode ignores, and settings never written."""
    return {n for n, v in t.items.items() if unused(t, n) or not_set(v)} | {n for n in t.tables if unused(t, n)}


def distance(a: ms.Tune, b: ms.Tune, idle_b: Optional[set] = None) -> Tuple[int, int]:
    """(settings, table cells and axis points) that differ. Fields that the mode ignores or that
    were never written, on either side, are skipped: they say nothing about who tuned what.
    idle_b = idle_names(b), passed in when b is compared with many tunes."""
    idle_b = idle_names(b) if idle_b is None else idle_b
    ns = sum(1 for n, vb in b.items.items() if n in a.items and n not in idle_b and not same(a.items[n], vb)
             and not unused(a, n) and not not_set(a.items[n]))
    nc = 0
    for n, tb in b.tables.items():
        ta = a.tables.get(n)
        if ta is None or n in idle_b:
            continue
        if ta.shape != tb.shape:
            nc += tb.shape[0] * tb.shape[1] * tb.shape[2]
            continue
        nc += sum(1 for k in "xyz" for u, v in zip(getattr(ta, k).values, getattr(tb, k).values) if u != v)
        nc += sum(1 for ba, bb in zip(ta.data, tb.data) if ba != bb for ra, rb in zip(ba, bb) if ra != rb
                  for u, v in zip(ra, rb) if not math.isclose(u, v, abs_tol=1e-9))
    return ns, nc


def cmd_origin(a) -> int:
    t = ms.load(a.tune)
    mt = find_mtune(a.mtune, True)
    files = mt.basemaps() + [mt.root / n for n in ("default.MaxxECU-save", "default2.MaxxECU-save")]
    rows, idle_t = [], idle_names(t)
    for p in files:
        try:
            c = ms.load(p)
        except ms.SaveError:
            continue
        if not is_full(c) or p.resolve() == Path(a.tune).resolve():
            continue
        ns, nc = distance(c, t, idle_t)
        rows.append((ns + nc, ns, nc, str(p.relative_to(mt.root))))
    if not rows:
        die(f"{mt.root}: no full base map or default tune to compare with")
    rows.sort()
    top = rows[:a.top]
    if a.json:
        print(json.dumps([{"file": f, "settings": ns, "cells": nc} for _, ns, nc, f in top], indent=1))
        return 0
    print(f"Closest vendor files to {a.tune} (settings, table cells/axis points that differ; unused and "
          "never-written fields skipped):")
    for _, ns, nc, f in top:
        print(f"  {ns:6d} settings {nc:6d} cells  {f}")
    _, ns, nc, f = top[0]
    if ns > 300:
        print("No close match: the tune was not started from a base map of this MTune version, or was reworked.")
    print(f'Next: maxxecu_tune.py diff "{mt.root / f}" "{a.tune}" --mtune "{mt.root}"  '
          "(what changed since that file; add --only PATTERN to narrow)")
    return 0


def cmd_defaults(a) -> int:
    t = ms.load(a.tune)
    mt = find_mtune(a.mtune, True)
    ctx = Ctx(Names.load(a.names_file), mt)
    default, dname = mt.default_tune(t.info.get("EcuHWType", ""))
    if default is None:
        die(f"{mt.root / dname}: missing or unreadable")
    d = diff_tunes(default, t, name_filter(a.only))
    d["only_a"] = []  # settings the tune lacks: older MTune or a partial file, not a choice
    if a.json:
        print(json.dumps(d, indent=1))
        return 0
    print(f"default {dname} (MTune {default.info.get('Softwareversion', '?')}) -> {a.tune} "
          f"(MTune {t.info.get('Softwareversion', '?')}, {t.info.get('EcuHWType', '?')})")
    if a.only:
        print_diff(d, ctx, a.max_cells, "default", "tune", default, t)
        return 0
    # Summary first: a full list runs to hundreds of lines on a real tune.
    groups = sorted(((len(v), g) for g, v in d["settings"].items()), reverse=True)
    tabs = Counter(group_of(td["name"]) for td in d["tables"])
    print(f"{sum(c for c, _ in groups)} setting(s) in {len(groups)} group(s), {len(d['tables'])} table(s) differ "
          "from the default. Settings per group:")
    for line in wrap([f"{g} {c}" for c, g in groups]):
        print("  " + line)
    if tabs:
        print("Tables per group:")
        for line in wrap([f"{g} {c}" for g, c in tabs.most_common()]):
            print("  " + line)
    if d["only_b"]:
        print(f"{len(d['only_b'])} name(s) only in the tune, not in the default file "
              "(another MTune version or ECU generation)")
    print("Details: add --only GROUP[,GROUP] (a prefix like 'Trigger' or a glob like 'VE Table*').")
    return 0


# --------------------------------------------------------------------------- check


@dataclass
class Finding:
    sev: str
    id: str
    title: str
    evidence: str
    why: str
    cite: str

    def as_dict(self) -> dict:
        return {"severity": self.sev, "id": self.id, "title": self.title, "evidence": self.evidence,
                "why": self.why, "cite": self.cite}


CORE_TABLES = tuple(f"{n} data" for n in MAIN_TABLES)
NOT_CHECKED = [
    "output set on an output this ECU type does not have (needs the I/O list per ECU)",
    "staged injection without secondary injector outputs (output function numbers unknown)",
    "known OEM CAN protocol conflicts (OEM protocol numbers unknown)",
    "memory almost full (only MTune can tell)",
    "TPS closed/open order (21 vendor maps use an inverted sensor), fan and stoich choices (no documented limit)",
]
DEADTIME_MAX = 5.0  # ms, maximum of Fuel Injdeadtime TimePt [mtune: ecuSettingsDefinitions.xml]


def descending(vals: List[float]) -> Optional[int]:
    """First index where the next value is lower. Equal neighbours are kept: 10 vendor maps use them."""
    return next((i for i in range(len(vals) - 1) if vals[i + 1] < vals[i]), None)


def map_axis_max(t: ms.Tune) -> Optional[float]:
    vals = [max(tb.y.values) for n in MAIN_TABLES
            for tb in [t.table(n)] if tb and tb.y.source == MAP_CH and len(tb.y.values) > 1]
    return max(vals) if vals else None


def dup_values(t: ms.Tune, pattern: str, ignore: Iterable[str]) -> Dict[str, List[str]]:
    rx, skip = re.compile(pattern), set(ignore)
    seen: Dict[str, List[str]] = {}
    for n, v in t.items.items():
        if rx.match(n) and v not in skip:
            seen.setdefault(v, []).append(n)
    return seen


def rises(xs: List[float], ys: List[float]) -> Optional[int]:
    """First index where ys rises while xs ascends; None if xs is not a usable axis."""
    if len(xs) != len(ys) or len(xs) < 2 or descending(xs) is not None or \
            any(map(unwritten, xs + ys)):
        return None
    return next((i for i in range(len(ys) - 1) if ys[i + 1] > ys[i]), None)


def spikes(tb: ms.Table, limit: float) -> List[Tuple[float, int, int, int]]:
    """Cells more than `limit` above or below every row and column neighbour (at least 2 of them)."""
    out = []
    for zi, blk in enumerate(tb.data):
        for yi, row in enumerate(blk):
            for xi, v in enumerate(row):
                nb = [row[x] for x in (xi - 1, xi + 1) if 0 <= x < len(row)] + \
                     [blk[y][xi] for y in (yi - 1, yi + 1) if 0 <= y < len(blk)]
                if len(nb) >= 2 and (all(v - n > limit for n in nb) or all(n - v > limit for n in nb)):
                    out.append((min(abs(v - n) for n in nb), zi, yi, xi))
    return out


def rev_limit(t: ms.Tune) -> Optional[float]:
    """The RPM limit in force: Revlimit RPM, or the highest cell of RevLimit Table in table mode."""
    source, v = ms.rev_limit(t)
    return None if not v or not_set(t.items.get(source, "")) else v


def num(t: ms.Tune, name: str) -> Optional[float]:
    """A number check rules may reason from: not never-written, not ignored by the current mode."""
    return None if not_set(t.items.get(name, "")) or unused(t, name) else t.number(name)


def on(t: ms.Tune, name: str) -> bool:
    return t.items.get(name) not in (None, "0")


def values_of(t: ms.Tune, pattern: str) -> set:
    return {v for n, v in t.items.items() if re.match(pattern, n)}


def boost_cut(t: ms.Tune) -> Optional[float]:
    return num(t, "BoostCut MAP level") if on(t, "BoostCut Enable") else None


def check_engine(t: ms.Tune, ctx: Ctx, add) -> None:
    """Firing order and TDC angles."""
    it = t.items
    ncyl = num(t, "Engine Cylcount")
    if ncyl and "Engine Fireorder 1" in it:
        n = int(ncyl)
        fo = [num(t, f"Engine Fireorder {i}") for i in range(1, n + 1)]
        if None in fo or sorted(fo) != list(range(n)):
            add("error", "firing-order", "firing order does not name every cylinder exactly once",
                f"Engine Cylcount={n}, Engine Fireorder 1..{n} = {','.join(fmt(v) for v in fo)} "
                "(stored zero-based, 255 = unused [maps])",
                "MTune reports 'Invalid engine firing order'; fuel and spark go to the wrong cylinders.",
                "help: settings-diagnostics-tune_problems-invalid_engine_firing_order")
        mode = num(t, "Cylinder TDC Mode")
        if mode:
            tdc = [num(t, f"Cylinder TDC {i}") for i in range(1, n + 1)]
            if None not in tdc and (tdc[0] != 0 or len(set(tdc)) < n or descending(tdc) is not None or max(tdc) >= 720):
                add("error", "tdc-angles", "manual TDC angles: cylinder 1 must be 0, then unique and ascending below 720",
                    f"Cylinder TDC Mode={fmt(mode)} (not 0, read as manual [maps: inferred]), "
                    f"Cylinder TDC 1..{n} = {','.join(fmt(v) for v in tdc)}",
                    "Wrong event angles put injection and spark at the wrong crank angle.",
                    "help: settings-configuration-engine_settings")
        if n == 1:
            codes = ctx.names.codes("Ign Method", "wasted")
            if codes and it.get("Ign Method") in codes:
                add("error", "wasted-1cyl", "wasted spark on a 1-cylinder setup",
                    f"Engine Cylcount=1, Ign Method={it['Ign Method']}",
                    "Not supported: set 2 cylinders and use ignition output 1 only.",
                    "help: settings-diagnostics-tune_problem-1cyl_wastedspark")


def check_trigger(t: ms.Tune, ctx: Ctx, add) -> None:
    it = t.items
    if it.get("Trigger Wheeltype") == "1":
        teeth, gap = num(t, "Trigger Toothcount"), num(t, "Trigger Missingtoothcount")
        if teeth is not None and gap is not None and not 1 <= gap <= teeth - 2:
            add("error", "trigger-teeth", f"missing tooth wheel {fmt(teeth)}-{fmt(gap)} is impossible",
                f"Trigger Wheeltype=1 (missing tooth), Trigger Toothcount={fmt(teeth)}, Trigger Missingtoothcount={fmt(gap)}",
                "The decoder needs 1-6 missing teeth (definition range) and real teeth to count.",
                "mtune: ecuSettingsDefinitions.xml")

    # Error 21: sequential (COP) on a missing tooth wheel with no home input. Ign Method 2 = COP and
    # Camsync 0 = none are inferred; Fuel Injmethod numbers are not resolved, so fuel is not checked.
    if it.get("Trigger Wheeltype") == "1" and it.get("Trigger Missing tooth Camsync") == "0" \
            and it.get("Ign Method") == "2":
        add("error", "sequential-no-home", "coil on plug (sequential) on a missing tooth wheel without a home/cam input",
            "Trigger Wheeltype=1 (missing tooth), Trigger Missing tooth Camsync=0 (none), Ign Method=2 (COP) "
            "[maps: inferred; no vendor map has this]",
            "Error 21 stops the misconfigured function: no spark, no start. Sequential fuel has the same rule; "
            "check Fuel > Fuel Inj General by hand.", "help: information-error_codes-21")


def check_io(t: ms.Tune, ctx: Ctx, add) -> None:
    """Outputs and inputs used more than allowed."""
    it, ecu = t.items, t.info.get("EcuHWType", "")
    for v, names in dup_values(t, r"^GPO PinFunc (AUX|IGN|INJ) \d+$", {"0", "10"}).items():
        if len(names) > 4:
            add("error", "output-over-4", f"output function {v} set on {len(names)} outputs (max 4)",
                ", ".join(names) + " (0 and 10 read as unassigned [maps: inferred])",
                "MaxxECU drives one output function on at most 4 outputs.",
                "help: settings-diagnostics-tune_problems-output_function_used_on_more_than_4_outputs")
    for pat, ign, cid, page, what in (
            (r"^USERAIN \d+ Class$", {"0", "1"}, "ain-class-twice", "ain_class_used_on_2_inputs", "AIN class"),
            (r"^Pulse \d+ PinFunc$", {"0", "255"}, "pulse-func-twice", "pulse_function_used_on_2_inputs",
             "pulse input function")):
        for v, names in dup_values(t, pat, ign).items():
            if len(names) > 1:
                add("error", cid, f"{what} {v} set on {len(names)} inputs", ", ".join(names)
                    + f" (values {'/'.join(sorted(ign))} skipped: unassigned or repeated in vendor maps [maps: inferred])",
                    "Two inputs write one channel; MTune flags this as a tune problem.",
                    f"help: settings-diagnostics-tune_problems-{page}")
    for v, names in dup_values(t, r"^DIN PinFunc \d+$", {"0", "255"}).items():
        if len(names) > 1:
            add("warn", "din-func-twice", f"digital input function {v} set on {len(names)} inputs", ", ".join(names),
                "Two inputs feeding one function is a tune problem (the help shows two front speed inputs).",
                "help: settings-diagnostics-tune_problems, "
                "settings-diagnostics-tune_problems-channels_assigned_by_multiple_sources")
    if ecu.startswith("GEN2"):
        used = [n for n, v in it.items() if re.match(r"^DIN PinFunc \d+$", n) and v not in ("0", "255")]
        if used:
            add("warn", "din-on-gen2", "digital input functions set on a GEN2 ECU, which has Pulse inputs instead",
                ", ".join(used[:6]), "A GEN1 tune loaded into GEN2 keeps functions on inputs that do not exist.",
                "help: settings-diagnostics-tune_problems-input_function_assigned_to_an_unavailable_input")


def check_injectors(t: ms.Tune, ctx: Ctx, add) -> None:
    it = t.items
    for side, src in (("primary", "Primary Injectors Flow Source"), ("secondary", "Secondary Injectors Flow Source")):
        if it.get(src) == "2" and not unused(t, src):
            add("error", "flow-tracking-invalid", f"{side} injector flow tracking is the INVALID option",
                f"{src}=2 (third list entry, labelled INVALID SETTING since MTune 1.145 [help screenshot])",
                "Before 1.145 this entry ignored the flow table; choose fixed flow or flow table.",
                "help: settings-diagnostics-tune_problems-primarly_injector_flow_tracking_invalid")
    for pre, label in (("MainFuel", "Fuel"), ("SecFuel", "SecFuel")):
        if pre == "SecFuel" and it.get("SecFuel Enable") != "1":
            continue
        per_out = num(t, f"{pre} Injectors Per Output")
        ph = it.get(f"{label} Injdrv Use PHDriver")
        peak = num(t, f"{label} Injdrv Peakcurrent")
        if per_out and per_out > 3:
            add("error", "inj-per-output", f"{fmt(per_out)} injectors per output ({pre})",
                f"{pre} Injectors Per Output={fmt(per_out)}",
                "Any MaxxECU drives at most 3 high-impedance injectors per output.", "help: settings-fuel-fuel_inj_general")
        elif per_out and per_out > 2 and ph == "1":
            add("warn", "inj-per-output", f"{fmt(per_out)} peak-and-hold injectors per output ({pre})",
                f"{pre} Injectors Per Output={fmt(per_out)}, {label} Injdrv Use PHDriver=1",
                "At most 2 peak-and-hold injectors per output (PRO, RACE, V1 rev7+).", "help: settings-fuel-fuel_inj_general")
        if peak and peak > 5000 and (per_out or 1) < 2:
            add("warn", "inj-peak-current", f"peak current {fmt(peak)} mA with one injector per output",
                f"{label} Injdrv Peakcurrent={fmt(peak)}, {pre} Injectors Per Output={fmt(per_out or 1)}",
                "Above 5 A per output is allowed only with 2 injectors per output.", "help: settings-fuel-fuel_inj_general")
        dv, dt = t.numbers(f"{label} Injdeadtime BattVPt"), t.numbers(f"{label} Injdeadtime TimePt")
        big = [v for v in dt if v > DEADTIME_MAX and not unwritten(v)]
        if big:
            add("error", "deadtime-range", f"{label} dead time {fmt(max(big))} ms is above {fmt(DEADTIME_MAX)} ms",
                f"{label} Injdeadtime TimePt={it[f'{label} Injdeadtime TimePt']}",
                "Dead time is in ms, 0.1-5; a value in microseconds or a typing error adds that time to every pulse.",
                "mtune: ecuSettingsDefinitions.xml")
        i = rises(dv, dt)
        if i is not None:
            add("warn", "deadtime-rises", f"{label} injector dead time rises with battery voltage",
                f"{fmt(dv[i])} V: {fmt(dt[i])} ms -> {fmt(dv[i + 1])} V: {fmt(dt[i + 1])} ms",
                "An injector opens faster at higher voltage; a rising curve is a typing error or wrong data.", "assumed")
        pre_idx = it.get(f"{label} InjectorPredef")
        preset = next((p for p in ctx.mt.injectors() if p["index"] == pre_idx), None) \
            if ctx.mt and pre_idx not in (None, "0") else None
        flow, pflow = num(t, f"{label} Injflow"), to_float((preset or {}).get("items", {}).get("Fuel Injflow"))
        if flow and pflow and abs(flow - pflow) > 0.05 * pflow:
            bar = 3 * (flow / pflow) ** 2  # flow ~ sqrt(pressure); presets are rated at 3 bar [mtune: predef]
            add("warn" if not 2 <= bar <= 7 else "info", "inj-flow-preset",
                f"{label} injector flow {fmt(flow)} differs from its preset {fmt(pflow)} cc/min",
                f"{label} InjectorPredef={pre_idx} ({preset['name']}), {label} Injflow={fmt(flow)}: "
                f"that is the preset at {bar:.1f} bar (flow ~ square root of pressure)",
                "Fuel scales with 1/flow. Between 2 and 7 bar this is likely a pressure correction; outside it, "
                "a flow from another injector.", "mtune: predef")


def check_ignition(t: ms.Tune, ctx: Ctx, add) -> None:
    it, ncyl = t.items, num(t, "Engine Cylcount")
    m = num(t, "Ign Minsparktime")
    if m is not None and 0 < m < 0.5:
        add("warn", "min-discharge", f"minimum discharge time {fmt(m)} ms", f"Ign Minsparktime={fmt(m)}",
            "Below 0.5 ms raises the chance of spark overlap and misfire.", "help: settings-ignition-ignition_settings")
    if it.get("Ign Invert") not in (None, "0"):
        add("warn", "ign-inverted", "ignition outputs inverted",
            f"Ign Invert={it['Ign Invert']} (0 = normal: default and all but one vendor map [maps: inferred])",
            "Only some CDI systems want this; inductive coils or modules are damaged by inverted outputs.",
            "help: settings-ignition-ignition_settings")
    bv, bc = t.numbers("Ign Dwell VBattPt"), t.numbers("Ign Dwell BattcorrPt")
    i = rises(bv, bc) if not unused(t, "Ign Dwell BattcorrPt") else None
    if i is not None:
        add("warn", "dwell-rises", "dwell voltage correction rises with battery voltage",
            f"{fmt(bv[i])} V: {fmt(bc[i])} % -> {fmt(bv[i + 1])} V: {fmt(bc[i + 1])} %",
            "A coil charges faster at higher voltage, so dwell should fall or stay flat.", "assumed")
    # Dwell Table: X battery voltage when the source says so; dead-time tables: X is battery voltage
    # whatever the source field says [help: settings-fuel-fuel_inj_general].
    for tb, what in ((t.table("Dwell Table"), "dwell-rises"), (t.table("InjDeadTime Primary Table"), "deadtime-rises"),
                     (t.table("InjDeadTime Secondary Table"), "deadtime-rises")):
        xs = tb.x.values if tb else []
        if not tb or unused(t, tb.name) or len(set(xs)) < 2 or max(xs) > 30 or descending(xs) is not None or \
                what == "dwell-rises" and tb.x.source != VBAT_CH:
            continue
        bad = [(yi, xi) for yi, row in enumerate(tb.data[0]) for xi in range(len(row) - 1)
               if row[xi + 1] > row[xi] and not unwritten(row[xi + 1])]
        if bad:
            yi, xi = bad[0]
            row = tb.data[0][yi]
            add("warn", what, f"{short(tb.name)} rises with battery voltage in {len(bad)} place(s)",
                f"r{yi}: {fmt(xs[xi])} V {fmt(row[xi])} ms -> {fmt(xs[xi + 1])} V {fmt(row[xi + 1])} ms",
                "Coils charge and injectors open faster at higher voltage.", "assumed")
    dwell, rl, method = num(t, "Ign Dwelltime"), rev_limit(t), ctx.names.label("Ign Method", it.get("Ign Method", ""))
    deg = {"distributor": 720 / ncyl if ncyl else None, "wasted spark": 360, "coil on plug (sequential)": 720}.get(method)
    if dwell and rl and deg:
        top = rl + (num(t, "Revlimit Ctrlrange") or 0)
        window = deg / (top * 0.006)  # ms between two sparks of one coil
        if dwell + (m or 0) > window:
            add("info", "dwell-window", f"dwell {fmt(dwell)} ms + discharge {fmt(m or 0)} ms do not fit "
                f"{window:.2f} ms between sparks of one coil at {fmt(top)} rpm",
                f"Ign Method={it.get('Ign Method')} ({method}: one coil fires every {deg:g} deg), Ign Dwelltime={fmt(dwell)}",
                "MaxxECU then shortens the charge to keep the minimum discharge time: less spark energy at the top.",
                "help: settings-ignition-ignition_settings")
    ign = t.table("IgnAdv Table 1")
    if ign:
        found = spikes(ign, 8)
        if found:
            d, zi, yi, xi = max(found)
            add("warn", "spark-spike", f"IgnAdv Table 1: {len(found)} cell(s) more than 8 deg off all neighbours",
                f"r{yi} c{xi} (z{zi}, {fmt(ign.x.values[xi])} x {fmt(ign.y.values[yi])}) = "
                f"{fmt(ign.data[zi][yi][xi])} deg, at least {fmt(d)} deg from each neighbour",
                "A lone cell that far from all four neighbours is a typing error, not a timing strategy.", "assumed")


def check_axes(t: ms.Tune, ctx: Ctx, add) -> None:
    defs = ctx.mt.defs if ctx.mt else None
    for name, tb in t.tables.items():
        for label in "XYZ":
            ax = getattr(tb, label.lower())
            if len(set(ax.values)) < 2:  # one point, or a constant placeholder axis of an unused table
                continue
            i = descending(ax.values)
            if i is not None:
                add("error" if name in CORE_TABLES else "warn", "axis-order", f"{short(name)}: {label} axis descends",
                    f"{label}[{i}]={fmt(ax.values[i])}, {label}[{i + 1}]={fmt(ax.values[i + 1])}",
                    "Interpolation between breakpoints needs ascending axis values.", "assumed")
            ch = defs.channels.get(ax.source) if defs and name in CORE_TABLES and label != "Z" else None
            if ch and ch.minimum is not None and ch.maximum is not None and ch.maximum > ch.minimum:
                span = ch.maximum - ch.minimum
                if min(ax.values) < ch.minimum - 0.01 * span or max(ax.values) > ch.maximum + 0.01 * span:
                    add("warn", "axis-source-range", f"{short(name)}: {label} axis values do not fit its source {ch.name}",
                        f"{label} source {ch.name}[{ch.id}] reads {fmt(ch.minimum)}..{fmt(ch.maximum)}, "
                        f"axis {fmt(min(ax.values))}..{fmt(max(ax.values))}",
                        "The axis is read from that channel: a wrong source puts every lookup in one edge cell.",
                        "mtune: ecuRealtimeDataDefinitions.xml")


def check_lambda(t: ms.Tune, ctx: Ctx, add) -> None:
    lam = t.table("Lambda Table 1")
    cut = boost_cut(t)
    if lam and lam.y.source == MAP_CH:
        lean = [(lam.y.values[yi], lam.x.values[xi], v) for blk in lam.data for yi, row in enumerate(blk)
                for xi, v in enumerate(row)
                if lam.y.values[yi] > 120 and (cut is None or lam.y.values[yi] <= cut) and v >= 1.0]
        if lean:
            y, x, v = max(lean)
            add("warn", "lambda-lean-boost", f"Lambda Table 1: {len(lean)} cell(s) at lambda 1.0 or leaner above 120 kPa",
                f"e.g. MAP {fmt(y)} kPa, {ctx.channel(lam.x.source) or 'X'} {fmt(x)}: lambda {fmt(v)}",
                "The help gives lambda below 1.00 at high load for power and safety.", "help: settings-tuning-lambda_table")
        # Leaner with more boost, or near stoich high in boost: thresholds chosen so that no vendor map of
        # 1.162.1 is hit [assumed] [maps: Lambda Table 1]
        ys, rise, high = lam.y.values, [], []
        for blk in lam.data:
            for r in range(len(ys)):
                if cut is not None and ys[r] > cut + 20:
                    break
                for c, v in enumerate(blk[r]):
                    if ys[r] >= 180 and v >= 0.92:
                        high.append((ys[r], lam.x.values[c], v))
                    if ys[r] >= 120 and r + 1 < len(ys) and (cut is None or ys[r + 1] <= cut + 20) \
                            and blk[r + 1][c] > v + 0.02:
                        rise.append((ys[r], ys[r + 1], lam.x.values[c], v, blk[r + 1][c]))
        if rise:
            y0, y1, x, v0, v1 = rise[0]
            add("warn", "lambda-leaner-with-boost", f"Lambda Table 1: target gets leaner as MAP rises in {len(rise)} place(s)",
                f"e.g. {ctx.channel(lam.x.source) or 'X'} {fmt(x)}: {fmt(v0)} at {fmt(y0)} kPa -> {fmt(v1)} at {fmt(y1)} kPa "
                "(more than 0.02 leaner, from 120 kPa up) [assumed]",
                "More boost needs the same or a richer target; a leaner step is usually a typing or copy error.", "assumed")
        if high:
            y, x, v = max(high)
            add("warn", "lambda-high-boost", f"Lambda Table 1: {len(high)} cell(s) at lambda 0.92 or leaner from 180 kPa",
                f"e.g. MAP {fmt(y)} kPa, {ctx.channel(lam.x.source) or 'X'} {fmt(x)}: lambda {fmt(v)} [assumed]",
                "Near stoich at high boost is far leaner than any vendor map; EGT and knock rise.", "assumed")
    sto = num(t, "Fuel StoichAFR")
    if sto is not None and sto < 140:
        add("info", "alcohol-tables", f"Fuel StoichAFR {fmt(sto)} = {stoich_fuel(sto)}: the tables were probably made "
            "for that fuel", f"Fuel StoichAFR={fmt(sto)}",
            "On petrol not only stoich is wrong: the whole spark table has too much advance under load (knock), "
            "and VE was settled against this stoich. A petrol tune moved to ethanol is the reverse: its spark is "
            "conservative.", "assumed")
    corr = t.table("Lambda max corr Table")
    if corr and on(t, "Lambdareg Type"):
        high = [(v, corr.y.values[yi]) for b in corr.data for yi, row in enumerate(b) for v in row
                if v > 50 and (corr.y.source != MAP_CH or corr.y.values[yi] > 100)]
        if high:
            add("warn", "lambda-corr-limit", f"closed loop may add up to {fmt(max(high)[0])} % fuel at high load",
                f"Lambda max corr Table: {len(high)} cell(s) above 50 % (default 30 %, vendor maps 40 % at most)",
                "The help warns against large limits at high load: a failed sensor gets that authority.",
                "help: settings-fuel-lambda_control")
    if num(t, "Fuel StoichAFR") == STOICH_FLEX and DIN_ETHANOL not in values_of(t, r"^(DIN PinFunc \d+|Pulse \d+ PinFunc)$"):
        add("warn", "flex-no-sensor", "flex fuel stoich without an ethanol sensor input",
            f"Fuel StoichAFR=1 (flex fuel [maps: inferred]); no DIN/Pulse PinFunc {DIN_ETHANOL} "
            "(ethanol sensor on all 4 flex maps [maps: inferred])",
            "Flex fuel needs the ethanol sensor as a digital input; without it stoich falls back to E85 (9.7).",
            "help: advanced-flexfuel, input_functions-ethanol_sensor")


def check_boost_cut(t: ms.Tune, ctx: Ctx, add) -> None:
    """Boost cut and MAP range."""
    it, ecu, cut = t.items, t.info.get("EcuHWType", ""), boost_cut(t)
    mapmax = map_axis_max(t)
    if "BoostCut Enable" in it:
        if it["BoostCut Enable"] == "0" and (mapmax or 0) > 120:
            add("warn", "boost-cut-off", "boost cut disabled on a tune whose load axis goes into boost",
                f"BoostCut Enable=0, highest MAP breakpoint {fmt(mapmax)} kPa",
                "Nothing cuts power if the boost control fails (wastegate hose, solenoid).", "help: settings-limits-boost_cut")
        if cut is not None:
            imap = INTERNAL_MAP.get(ecu)
            if imap and cut > imap[0] and AIN_EXT_MAP not in values_of(t, r"^USERAIN \d+ Class$"):
                add("warn", "boost-cut-above-sensor",
                    f"boost cut {fmt(cut)} kPa is above the built-in MAP sensor ({imap[0]} kPa)",
                    f"BoostCut MAP level={fmt(cut)}, EcuHWType={ecu}, no USERAIN Class {AIN_EXT_MAP} "
                    "(external MAP [maps: inferred])",
                    "The reading saturates before the cut level, so the cut never acts.", imap[1])
            if mapmax and cut > mapmax:
                add("info", "boost-cut-above-table",
                    f"boost cut {fmt(cut)} kPa is above the highest MAP breakpoint {fmt(mapmax)} kPa",
                    "BoostCut MAP level vs Y axis of VE/IgnAdv/Lambda Table 1",
                    "Between those pressures the tables only repeat their top row.", "assumed")


def check_rev_limits(t: ms.Tune, ctx: Ctx, add) -> None:
    """Rev limits and launch."""
    it, rl = t.items, rev_limit(t)
    if rl:
        cr = num(t, "Revlimit Ctrlrange")
        if cr is not None and not 200 <= cr <= 400:
            add("info", "revlimit-range", f"rev limit control range {fmt(cr)} rpm (help recommends 200-400)",
                f"Revlimit Ctrlrange={fmt(cr)}", "Too small a range gives a hard limiter that loads the driveline.",
                "help: settings-limits-rev_limit")
        top = [max(tb.x.values) for n in ("VE Table 1", "IgnAdv Table 1") for tb in [t.table(n)]
               if tb and tb.x.source == RPM_CH and len(tb.x.values) > 1]
        if top and rl > min(top):
            add("info", "revlimit-above-table", f"rev limit {fmt(rl)} rpm is above the last RPM breakpoint {fmt(min(top))}",
                "Revlimit RPM (or the top of RevLimit Table) vs X axis of VE Table 1 / IgnAdv Table 1",
                "Above the last breakpoint the tables repeat their last column.", "assumed")
        if on(t, "Launchctrl Enable"):
            ll = num(t, "Launchctrl RPM Limit") or 0
            r1, r2 = num(t, "Launchctrl RPM Range") or 0, num(t, "Launchctrl RPM Limit Range") or 0
            sec = num(t, "Revlimit Secondary RPM")
            if ll >= rl:
                add("warn", "launch-above-revlimit", f"launch start RPM {fmt(ll)} is at or above the rev limit {fmt(rl)}",
                    f"Launchctrl RPM Limit={fmt(ll)}, rev limit {fmt(rl)}",
                    "The rev limiter acts first; launch control never holds the engine.",
                    "help: settings-motorsport-launch_control")
            elif ll + r1 + r2 >= rl:
                add("info", "launch-range-revlimit", "launch start RPM plus retard and power-cut ranges reaches the rev limit",
                    f"{fmt(ll)} + Launchctrl RPM Range {fmt(r1)} + Launchctrl RPM Limit Range {fmt(r2)} >= {fmt(rl)} "
                    "(retard range, then drop range: tooltips)",
                    "Power cut starts at start RPM + ignition retard range + power cut range.",
                    "help: settings-motorsport-launch_control; mtune: helpDef.eng.xml")
            if sec and ll >= sec:
                add("warn", "secondary-below-launch", f"secondary rev limit {fmt(sec)} is at or below launch start {fmt(ll)}",
                    f"Revlimit Rpm Type=1 (two values, [inferred]), Revlimit Secondary RPM={fmt(sec)}, "
                    f"Launchctrl RPM Limit={fmt(ll)}",
                    "While the secondary-limit input is on, the rev limiter acts before launch control.",
                    "help: settings-limits-rev_limit, settings-motorsport-launch_control")
    if on(t, "Launchctrl Enable") and it.get("Launchctrl Retard Mode") in ("0", "1"):
        pos = [f"{n}={it[n]}" for n in ("Launchctrl Ign Trim", "Launchctrl Ign Trim 2", "Launchctrl Ign Trim 3")
               if (num(t, n) or 0) > 0]
        if pos:
            add("warn", "launch-retard-sign", "launch ignition retard is positive (advance)", ", ".join(pos)
                + "; Launchctrl Retard Mode 0/1 = direct/linear [inferred]",
                "The setting is a retard angle stored negative (-70..0; all vendor maps negative): positive advances "
                "timing on the line.", "mtune: ecuSettingsDefinitions.xml")


def check_protections(t: ms.Tune, ctx: Ctx, add) -> None:
    """Protections, sensors, knock, actuators."""
    it, ecu, ain = t.items, t.info.get("EcuHWType", ""), values_of(t, r"^USERAIN \d+ Class$")
    ver = to_float(t.info.get("Softwareversion", "")) or 0.0
    if on(t, "KnockCtrl Enable") and num(t, "KnockCtrl Diameter") in (0, None):
        add("error", "knock-diameter", "knock control enabled with cylinder diameter 0", "KnockCtrl Diameter=0",
            "The knock frequency window comes from the bore; the help calls it extremely important.",
            "help: advanced-built_in_knock_control")
    if on(t, "WarnSys Enable"):
        for i in range(1, 17):
            index, level = it.get(f"WarnSys CH{i} Index"), t.number(f"WarnSys CH{i} Level1") or 0
            too_high = int(t.number(f"WarnSys CH{i} LowHigh") or 0) & 1  # [inferred]; 0 = warn when low
            if index in TEMP_CHANNELS and too_high and 0 < level < 300:
                add("warn", "warning-level-raw", f"warning channel {i} ({TEMP_CHANNELS[index]}) is on far too early",
                    f"WarnSys CH{i} Level1={level:g} raw = {level / 10:g} C",
                    "Levels hold the raw channel number: 102 C is 1020. A level typed in degrees keeps the warning on.",
                    "mtune: ecuSettingsDefinitions.xml")
    hw_rev = to_float(t.info.get("ECUHWVersion", ""))
    if on(t, "KnockCtrl Enable") and (ecu in NO_KNOCK_HW or ecu == "PRO" and hw_rev is not None and hw_rev < 10):
        add("warn", "knock-no-input", f"built-in knock control on, but a {ecu} rev {t.info.get('ECUHWVersion', '?')} "
            "has no knock inputs", f"KnockCtrl Enable={it['KnockCtrl Enable']}, EcuHWType={ecu}",
            "Only RACE, GEN2 RACE and PRO REV10+ have built-in knock; the others need external knock control. "
            "The function then guards nothing.", "help: advanced-built_in_knock_control, advanced-external_knock_control")
    if on(t, "OilPressureCut Enable") and AIN_OIL_PRESSURE not in ain:
        add("warn", "oil-cut-no-sensor", "oil pressure cut on, but no analog input is set to oil pressure",
            f"OilPressureCut Enable=1; USERAIN classes {', '.join(sorted(ain - {'0'})) or 'none'}, "
            f"oil pressure = {AIN_OIL_PRESSURE} [maps: inferred]. A CAN source is not checked.",
            "Without a sensor the cut acts on no reading.", "help: settings-limits-oil_pressure_cut")
    off = [n for n in ("LeanPowerCut Enable", "OilPressureCut Enable", "EGT Cut Enable", "KnockCtrl Enable")
           if it.get(n) == "0"]
    if off and is_full(t):
        add("info", "protections-off", f"{len(off)} protection function(s) off", ", ".join(off),
            "Review against the sensors fitted; off is the default for most of them.",
            "help: settings-limits, settings-ignition-knock_control")
    fs = [n for n in ("IATSensor Failsafe", "CLTSensor Failsafe", "TPS Faildetect") if it.get(n) == "0"]
    if fs:
        add("info", "failsafe-off", f"{len(fs)} sensor fail-safe(s) off", ", ".join(fs) + " (28 vendor maps too)",
            "A broken sensor is then used as read instead of a fixed safe value.", "help: settings-inputs-sensors")
    if on(t, "DBW Enable") and it.get("DBW DualPID Mode", "0") == "0" and all(num(t, f"DBW {g} Gain") == 0 for g in "PID"):
        add("error", "dbw-pid-zero", "e-throttle enabled with P, I and D gains all 0",
            "DBW P Gain=DBW I Gain=DBW D Gain=0, DBW DualPID Mode=0 (static gains, not PID tables [inferred])",
            "Only feed-forward and spring compensation move the throttle; it cannot follow the target.",
            "help: settings-ethrottle-throttle_control")
    for k in range(1, 5):
        if on(t, f"VVT{k} Enable") and it.get(f"CamPos {k} Enable") == "0":
            add("warn", "vvt-no-cam", f"VVT{k} control on, but cam position input {k} is off",
                f"VVT{k} Enable={it[f'VVT{k} Enable']}, CamPos {k} Enable=0",
                "The position sensor is needed for the RealTime values and for control.",
                "help: settings-vvt-cam_position_inputs")
    if it.get("HaveCAN TracMod") == "1" and ver >= 1.154:
        add("warn", "tracmod", "old traction CAN module enabled", f"HaveCAN TracMod=1, MTune {fmt(ver)}",
            "MTune 1.154 dropped support for that module; 1.153 is the last with it.",
            "help: settings-diagnostics-tune_problems-discontinued_tracmod_support")
    tc, to = num(t, "TPS Voltage Closed"), num(t, "TPS Voltage Open")
    if tc is not None and to is not None and tc == to and tc >= 0.1:
        add("warn", "tps-cal", "TPS closed and open voltages are equal", f"TPS Voltage Closed=Open={fmt(tc)}",
            "TPS % cannot be computed from a zero span.", "assumed")


CHECKS = (check_engine, check_trigger, check_io, check_injectors, check_ignition, check_axes, check_lambda,
          check_boost_cut, check_rev_limits, check_protections)


def run_checks(t: ms.Tune, ctx: Ctx, limits: bool = False) -> List[Finding]:
    F: List[Finding] = []

    def add(*x):
        F.append(Finding(*x))
    if not is_full(t):
        add("info", "partial-file", "partial file: only rules whose settings are present were run",
            f"{len(t.items)} settings, {len(t.tables)} tables", "A page file holds only some settings.", "assumed")
    for check in CHECKS:
        check(t, ctx, add)
    F += can_checks(t)
    if limits:
        F += limit_checks(t, ctx)
    return F


def can_checks(t: ms.Tune) -> List[Finding]:
    F: List[Finding] = []
    it = t.items
    outs: Dict[Tuple[str, int], List[str]] = {}
    ins: Dict[Tuple[str, int], List[str]] = {}
    for n, v in it.items():
        m = re.match(r"^CAN(Out|In)Val (\d+) Enable$", n)
        if not m or v != "1":
            continue
        idv = to_float(it.get(f"CAN{m.group(1)}Val {m.group(2)} MsgID"))
        if idv is None:
            continue
        key = (it.get(f"CAN{m.group(1)}Val {m.group(2)} Bus", "0"), int(idv))
        (outs if m.group(1) == "Out" else ins).setdefault(key, []).append(f"CAN{m.group(1)}Val {m.group(2)}")
    for (bus, cid), names in outs.items():
        if len(names) > 1:
            F.append(Finding("warn", "can-out-dup", f"{len(names)} user CAN outputs send ID {cid:#x} on bus {bus}",
                             ", ".join(names), "Two messages with one ID on one bus overwrite each other at the receiver.",
                             "assumed"))
        if (bus, cid) in ins:
            F.append(Finding("warn", "can-in-out-same", f"ID {cid:#x} is both sent and received on bus {bus}",
                             ", ".join(names + ins[(bus, cid)]),
                             "The ECU reads back its own message, or collides with the other sender.", "assumed"))
    proto = it.get("CAN Protocol MaxxECU")
    if proto in ("1", "2"):
        off = int(to_float(it.get("DefaultCANProtocol ID Offset", "0")) or 0)
        bus = it.get("CAN MaxxecuProt Bus", "0")
        ids = set(mcan.protocol_ids("1.2" if proto == "1" else "1.3", off))
        for (b, cid), names in list(outs.items()) + list(ins.items()):
            if b == bus and cid in ids:
                F.append(Finding("warn", "can-default-overlap",
                                 f"ID {cid:#x} on bus {bus} is also sent by the MaxxECU default CAN protocol",
                                 f"CAN Protocol MaxxECU={proto} (1 = v1.2, 2 = v1.3 by list order [inferred]), "
                                 f"DefaultCANProtocol ID Offset={off}; " + ", ".join(names),
                                 "Overlapping IDs collide on the bus.",
                                 "help: settings-can_protocols, can-default_maxxecu_protocol"))
    return F


def limit_checks(t: ms.Tune, ctx: Ctx) -> List[Finding]:
    """Values outside the definition's min..max. MTune stores 0 in many unused settings whose
    minimum is above 0, so 0 is never reported."""
    if not ctx.mt or not ctx.mt.defs:
        return []
    F = []
    for n, v in t.items.items():
        s = ctx.mt.defs.setting(n)
        if not s or s.kind in ("string", "miniScript", "userScript"):
            continue
        vals = [to_float(x) for x in v.split(",")] if v else []
        if s.raw or not_set(v):
            continue
        bad = [x for x in vals if x is not None and x != 0 and not unwritten(x) and
               ((s.minimum is not None and x < s.minimum - 1e-9) or (s.maximum is not None and x > s.maximum + 1e-9))]
        if bad:
            F.append(Finding("info", "outside-definition", f"{n} = {fmt(bad[0])} is outside {fmt(s.minimum)}..{fmt(s.maximum)}",
                             f"{n}={v[:60]}", "MTune limits the field to this range; some option limits in the "
                             "definitions are older than the options, so confirm in MTune.",
                             "mtune: ecuSettingsDefinitions.xml"))
    return F


COLLAPSE_OVER = 5


def collapse(F: List[Finding]) -> List[Finding]:
    groups: Dict[str, List[Finding]] = {}
    for f in F:
        groups.setdefault(f.id, []).append(f)
    out, done = [], set()
    for f in F:
        g = groups[f.id]
        if len(g) <= COLLAPSE_OVER:
            out.append(f)
        elif f.id not in done:
            done.add(f.id)
            sev = min((x.sev for x in g), key=SEVERITY.get)
            out.append(Finding(sev, f.id, f"{len(g)} findings of this kind (use --all to list each)",
                               "e.g. " + "; ".join(x.title for x in g[:5]), g[0].why, g[0].cite))
    return out


def cmd_check(a) -> int:
    t = ms.load(a.tune)
    ctx = context(a)
    if a.limits and not ctx.mt:
        die("--limits needs --mtune DIR")
    if a.limits and not ctx.mt.defs:
        die(f"--limits: {ctx.mt.defs_error}")
    F = sorted(run_checks(t, ctx, a.limits), key=lambda f: SEVERITY[f.sev])
    if not a.all:
        F = collapse(F)
    F = [f for f in F if SEVERITY[f.sev] <= SEVERITY[a.min_severity]]
    if a.json:
        print(json.dumps({"file": a.tune, "fileinfo": t.info, "findings": [f.as_dict() for f in F],
                          "not_checked": NOT_CHECKED}, indent=1))
    else:
        c = Counter(f.sev for f in F)
        print(f"{a.tune} (MTune {t.info.get('Softwareversion', '?')}, {t.info.get('EcuHWType', '?')}): "
              f"{c['error']} error, {c['warn']} warn, {c['info']} info")
        for f in F:
            print(f"[{f.sev.upper()}] {f.id}: {f.title}")
            print(f"    evidence: {f.evidence}")
            print(f"    why: {f.why}")
            print(f"    source: [{f.cite}]")
        print("not checked: " + "; ".join(NOT_CHECKED))
    return 1 if any(f.sev == "error" for f in F) else 0


# --------------------------------------------------------------------------- apply


def read_changes(path: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die(f"{path}: not a readable JSON changes file ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("changes"), list) or not data["changes"]:
        die(f'{path}: expected {{"title": ..., "changes": [ ... ]}} with at least one change')
    return data


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class Limits:
    """min..max from the definitions. Vendor maps break several hundred of these limits (option
    lists that grew, e.g. Fuel Injmethod max 3 while maps use 4, 6, 7), so a value outside is
    refused only when it is not an option number (uint8, step 1) and the old value was inside."""

    def __init__(self, ctx: Ctx, ignore: bool):
        self.ctx, self.ignore = ctx, ignore

    def check(self, name: str, values: List[float], notes: List[str], old: Iterable[float] = ()) -> None:
        s = self.ctx.setting(name)
        if not s:
            return

        def outside(v: float) -> bool:
            return (s.minimum is not None and v < s.minimum - 1e-9) or (s.maximum is not None and v > s.maximum + 1e-9)
        out = [v for v in values if outside(v)]
        if out:
            msg = (f"{short(name)}: {fmt(out[0])} is outside {fmt(s.minimum)}..{fmt(s.maximum)} "
                   "[mtune: ecuSettingsDefinitions.xml]")
            stale = any(outside(v) and v != 0 for v in old)
            if s.kind == "uint8" and s.scale == 1 or stale:
                notes.append(msg + (" (the old value is outside too: the limit looks stale)" if stale else
                                    " (option number: option lists outgrow these limits; confirm in MTune)"))
                out = []
        if out:
            if not self.ignore:
                die(msg + "; --ignore-limits overrides")
            notes.append(msg + " (accepted: --ignore-limits)")
        if s.scale and s.kind not in ("string",):
            off = [v for v in values if abs(v / s.scale - round(v / s.scale)) > 1e-6]
            if off and s.scale >= 1 and s.kind.startswith(("uint", "int")) and not self.ignore:
                die(f"{short(name)}: {fmt(off[0])} is not a whole number of steps of {fmt(s.scale)} ({s.kind}) "
                    "[mtune: ecuSettingsDefinitions.xml]; --ignore-limits overrides")
            if off:
                notes.append(f"{short(name)}: {fmt(off[0])} is not a multiple of the stored step {fmt(s.scale)}; "
                             "the ECU rounds it")


def new_item_text(t: ms.Tune, ch: dict, ctx: Ctx, lim: Limits, notes: List[str]) -> str:
    name = ch["name"]
    old = t.items[name]
    if "cells" in ch or "axis" in ch:
        die(f"{name}: is a setting, not a table; use \"value\"")
    val = ch.get("value", ch.get("table"))
    if "," in old and all(to_float(x) is not None for x in old.split(",")):  # a curve, not a text with a comma
        n_old = len(old.split(","))
        if isinstance(val, list) and val and all(isinstance(r, list) and len(r) == 1 for r in val):
            val = [r[0] for r in val]
        if not isinstance(val, list) or not all(is_number(v) for v in val):
            die(f"{name}: is a curve of {n_old} numbers; give \"value\": [..]")
        if len(val) != n_old:
            die(f"{name}: has {n_old} points, got {len(val)}; the size cannot change")
        lim.check(name, [float(v) for v in val], notes, t.numbers(name))
        return ",".join(ms.number_text(v) for v in val)
    if to_float(old) is not None:
        if not is_number(val):
            die(f"{name}: numeric setting, got {json.dumps(val)}")
        opts = ctx.names.values(name)
        key = str(int(val)) if float(val) == int(val) else str(val)
        if len(opts) > 1 and key not in opts:
            notes.append(f"{name}: {fmt(float(val))} is not among the known options "
                         + ", ".join(f"{k}={v}" for k, v in opts.items()) + " (the list may be incomplete; confirm in MTune)")
        if not opts and float(old) == int(float(old)) and float(val) != int(val):
            notes.append(f"{name}: was an integer ({old}); check it is not an option number")
        lim.check(name, [float(val)], notes, [float(old)])
        return ms.number_text(val)
    if not isinstance(val, str):
        die(f"{name}: text setting, got {json.dumps(val)}")
    if any(c in val for c in "\r\n\0"):
        die(f"{name}: line breaks are not allowed in a text setting")
    return val


def new_table(tb: ms.Table, ch: dict, lim: Limits, notes: List[str]) -> ms.Table:
    new = copy.deepcopy(tb)
    nz, ny, nx = tb.shape
    name = short(tb.name)
    if "value" in ch:
        die(f"{name}: is a table; use \"cells\", \"table\" or \"axis\"")
    if not any(k in ch for k in ("cells", "table", "axis")):
        die(f"{name}: give \"cells\", \"table\" or \"axis\"")
    if "cells" in ch and "table" in ch:
        die(f"{name}: give \"cells\" or \"table\", not both (the table would overwrite the cells)")
    if "cells" in ch:
        if not isinstance(ch["cells"], list) or not ch["cells"]:
            die(f"{name}: \"cells\" must be a non-empty list")
        for c in ch["cells"]:
            if not isinstance(c, dict):
                die(f"{name}: each cell is {{\"row\", \"col\", \"z\"?, \"value\"}}")
            r, col, z, v = c.get("row"), c.get("col"), c.get("z", 0), c.get("value")
            if not all(isinstance(i, int) and not isinstance(i, bool) for i in (r, col, z)):
                die(f"{name}: row, col and z must be integers")
            if not (0 <= z < nz and 0 <= r < ny and 0 <= col < nx):
                die(f"{name}: cell z{z} r{r} c{col} is outside Z{nz} x Y{ny} x X{nx}")
            if not is_number(v):
                die(f"{name}: cell z{z} r{r} c{col}: value must be a number")
            new.data[z][r][col] = float(v)
    if "table" in ch:
        data = ch["table"]
        if isinstance(data, list) and data and not isinstance(data[0], list) and ny == 1 and nz == 1:
            data = [data]
        if isinstance(data, list) and data and isinstance(data[0], list) and data[0] \
                and not isinstance(data[0][0], list):
            data = [data]
        ok = (isinstance(data, list) and len(data) == nz
              and all(isinstance(b, list) and len(b) == ny for b in data)
              and all(isinstance(r, list) and len(r) == nx and all(is_number(v) for v in r) for b in data for r in b))
        if not ok:
            die(f"{name}: \"table\" must be {'Z x ' if nz > 1 else ''}Y{ny} x X{nx} numbers; the size cannot change")
        new.data = [[[float(v) for v in r] for r in b] for b in data]
    if "axis" in ch:
        if not isinstance(ch["axis"], dict) or not ch["axis"]:
            die(f"{name}: \"axis\" must be {{\"x\": [..], \"y\": [..], \"z\": [..]}}")
        for k, vals in ch["axis"].items():
            if k.lower() not in ("x", "y", "z"):
                die(f"{name}: unknown axis {k!r}")
            ax = getattr(new, k.lower())
            if not isinstance(vals, list) or not all(is_number(v) for v in vals):
                die(f"{name}: axis {k} must be a list of numbers")
            if len(vals) != len(ax.values):
                die(f"{name}: axis {k} has {len(ax.values)} points, got {len(vals)}; resize it in MTune")
            if len(vals) > 1 and descending(vals) is not None:
                die(f"{name}: axis {k} must not descend")
            ax.values = [float(v) for v in vals]
    lim.check(tb.name, [v for b in new.data for r in b for v in r], notes, [v for b in tb.data for r in b for v in r])
    return new


def build(t: ms.Tune, changes: dict, ctx: Ctx, lim: Limits) -> Tuple[str, List[str], List[str], List[str]]:
    """Return (new text, notes, changed setting names, changed table names)."""
    text, notes, items, tables = t.text, [], [], []
    tabs: Dict[str, ms.Table] = {}
    for i, ch in enumerate(changes["changes"]):
        if not isinstance(ch, dict) or not isinstance(ch.get("name"), str):
            die(f"change {i + 1}: needs a \"name\"")
        name = ch["name"]
        if name in t.scripts or name.endswith("Script") or name in t.info or name == "Fileinfo":
            die(f"{name}: scripts and Fileinfo are not edited by this tool; change them in MTune")
        if name in t.items:
            if name in items:
                die(f"{name}: changed twice in one file")
            new = new_item_text(t, ch, ctx, lim, notes)
            # An all-ASCII file gives no hint; MTune's own data files use the Windows code page.
            enc = t.encoding if not t.text.isascii() else "cp1252"
            try:
                stored = ms.view_text(new, enc)
            except UnicodeEncodeError:
                die(f"{name}: {new!r} cannot be stored as {enc} text")
            text = ms.set_item(text, name, stored)
            items.append(name)
            if unused(t, name):
                notes.append(f"{name}: UNUSED while {unused(t, name)}; the change has no effect")
            rt = ctx.raw_text(t, name, new)
            if rt:
                notes.append(f"{name} = {new} is the RAW channel number ({rt})")
            continue
        tb = t.table(name)
        if tb is None:
            die(f"{name}: no such setting or table in {t.path} (names are exact; see `show`)")
        tabs[tb.name] = new_table(tabs.get(tb.name, tb), ch, lim, notes)
        if unused(t, tb.name) and tb.name not in tables:
            notes.append(f"{short(tb.name)}: UNUSED while {unused(t, tb.name)}; the change has no effect")
        if tb.name not in tables:
            tables.append(tb.name)
    for n in tables:
        text = ms.set_table(text, tabs[n])
    return text, notes, items, tables


def partial_text(t: ms.Tune, new_text: str, items: List[str], tables: List[str]) -> str:
    """Declaration, <Fileinfo> and the changed elements, in file order, like the vendor page files."""
    nl = "\r\n" if "\r\n" in t.text else "\n"
    decl = re.match(r"\s*<\?xml.*?\?>", new_text, re.DOTALL)
    info = re.search(r"[ \t]*<Fileinfo>.*?</Fileinfo>", new_text, re.DOTALL)
    want = set(items) | set(tables)
    parts = [m.group(0) for m in re.finditer(r'[ \t]*<(ECUSettingsItem|DynamicTable) name="([^"]*)".*?</\1>',
                                             new_text, re.DOTALL) if html.unescape(m.group(2)) in want]
    head = decl.group(0).strip() if decl else '<?xml version="1.0" encoding="utf-16"?>'
    return nl.join([head, "<MaxxECUSettingsFile>"] + ([info.group(0)] if info else []) + parts
                   + ["</MaxxECUSettingsFile>"])


def cmd_apply(a) -> int:
    t = ms.load(a.tune)
    ctx = context(a)
    changes = read_changes(a.changes)
    for p in (a.output, a.partial):
        if p and Path(p).exists():
            die(f"{p}: exists; this tool never overwrites")
    if a.partial and Path(a.partial).resolve() == Path(a.output).resolve():
        die("--partial and -o name the same file")
    text, notes, items, tables = build(t, changes, ctx, Limits(ctx, a.ignore_limits))
    nt = ms.parse(text.encode("latin-1"), a.output)
    d = diff_tunes(t, nt)
    if d["only_a"] or d["only_b"] or d["info"]:
        die("internal: the edit changed the file structure; nothing written")
    if changes.get("title"):
        print(f"# {changes['title']}")
    print_diff(d, ctx, a.max_cells, tune_a=t, tune_b=nt)
    for n in notes:
        print(f"note: {n}")
    for c in changes["changes"]:
        if isinstance(c, dict) and c.get("reason"):
            print(f"reason {c['name']}: {c['reason']}")
    if not ctx.mt:
        print("note: no --mtune: limits not checked against MTune's definitions")
    elif not ctx.mt.defs:
        print(f"note: limits not checked against MTune's definitions: {ctx.mt.defs_error}")
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    ms.write(a.output, text)
    print(f"wrote {a.output}")
    if a.partial:
        ptext = partial_text(t, text, items, tables)
        ms.parse(ptext.encode("latin-1"), a.partial)
        ms.write(a.partial, ptext)
        print(f"wrote {a.partial}: Fileinfo + {len(items)} setting(s), {len(tables)} table(s). How MTune "
              "loads a page file, and what it does with settings the file lacks: see --help")
    return 0


# --------------------------------------------------------------------------- presets


def help_title(p: Path) -> str:
    try:
        raw = p.read_bytes()[:20000].decode("utf-8", "replace")
    except OSError:
        return ""
    m = re.search(r"<title>(.*?)</title>", raw, re.DOTALL | re.IGNORECASE)
    return html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else ""


def compare_injector(t: ms.Tune, pre: dict, primary: bool) -> List[Tuple[str, str, str]]:
    out = []
    for n, v in pre["items"].items():
        tn = n if primary else n.replace("Fuel ", "SecFuel ", 1).replace("Primary Injectors", "Secondary Injectors")
        if tn in t.items and not same(t.items[tn], v):
            out.append((tn, t.items[tn], v))
    return out


def presets_for_tune(t: ms.Tune, mt: MTune, path: str) -> dict:
    inj = []
    for key, primary in (("Fuel InjectorPredef", True), ("SecFuel InjectorPredef", False)):
        if key not in t.items or (not primary and t.items.get("SecFuel Enable") != "1"):
            continue
        pre = next((x for x in mt.injectors() if x["index"] == t.items[key]), None)
        inj.append({"setting": key, "value": t.items[key], "file": pre["file"] if pre else None,
                    "name": pre["name"] if pre else None,
                    "differs": compare_injector(t, pre, primary) if pre else []})
    by_index: Dict[str, List[dict]] = {}
    for s in mt.sensors():
        by_index.setdefault(s["index"], []).append(s)
    sens = []
    for n, v in t.items.items():
        if re.search(r"(Sensor|AIN \d+) Predef$", n) and v not in ("0", "") \
                and t.items.get(n[:-len("Predef")] + "Class", "1") != "0":  # skip inputs not in use
            sens.append({"setting": n, "value": v,
                         "sensors": [f"{s['name']} ({s['file']})" for s in by_index.get(v, [])]})
    ncyl, vol = t.number("Engine Cylcount"), t.number("Engine Volume")
    maps = []
    if ncyl and vol:
        for m in mt.basemaps():
            try:  # the two numbers first: parsing every base map in full is slow
                raw = m.read_bytes()
            except OSError:
                continue
            bc, bv = (to_float(x[1]) if x else None for x in
                      (re.search(rb'<ECUSettingsItem name="Engine ' + k + rb'">([^<]*)<', raw) for k in (b"Cylcount", b"Volume")))
            if bc != ncyl or not bv or abs(bv - vol) > 0.1 * vol:
                continue
            try:
                bt = ms.load(m)
            except ms.SaveError:
                continue
            maps.append({"file": str(m.relative_to(mt.root)), "volume": bv,
                         "mtune": bt.info.get("Softwareversion"), "ecu": bt.info.get("EcuHWType")})
        maps.sort(key=lambda m: abs(m["volume"] - vol))
    return {"tune": path, "cylinders": ncyl, "volume": vol, "injectors": inj, "sensors": sens, "basemaps": maps}


def cmd_presets(a) -> int:
    mt = find_mtune(a.mtune, True)
    p = Path(a.what)
    if p.is_file():
        out = presets_for_tune(ms.load(str(p)), mt, str(p))
        out["mtune"] = str(mt.root)
        if a.json:
            print(json.dumps(out, indent=1))
            return 0
        print(f"MTune folder {mt.root}")
        for i in out["injectors"]:
            if not i["file"]:
                print(f"{i['setting']} = {i['value']}: no predef file with that index (user defined or newer MTune)")
                continue
            print(f"{i['setting']} = {i['value']}: {i['name']}  [mtune: predef]")
            for n, tv, pv in i["differs"]:
                print(f"  differs from the preset: {n}: tune {tv}  preset {pv}")
            if not i["differs"]:
                print("  tune values match the preset")
        for s in out["sensors"]:
            print(f"{s['setting']} = {s['value']}: " + ("; ".join(s["sensors"]) or "no sensor file with that index"))
        if out["cylinders"]:
            print(f"base maps with {fmt(out['cylinders'])} cylinders and {fmt(out['volume'])} cc +-10%: "
                  f"{len(out['basemaps'])}")
        else:
            print("no Engine Cylcount / Engine Volume in this tune (partial file?)")
        for m in out["basemaps"][:a.limit]:
            print(f"  {m['file']}  ({fmt(m['volume'])} cc, MTune {m['mtune']}, {m['ecu']})")
        return 0
    words = [w.lower() for w in a.what.split()]

    def hit(s: str) -> bool:
        return all(w in s.lower() for w in words)
    maps = [str(m.relative_to(mt.root)) for m in mt.basemaps() if hit(m.stem)]
    injs = [f"{x['index']} {x['name']}" for x in mt.injectors() if hit(x["name"] + " " + x["file"])]
    sens = [f"{s['index']} {s['class']}: {s['name']}" for s in mt.sensors() if hit(s["name"] + " " + s["file"])]
    pages = []
    for hp in mt.help_pages():
        title = help_title(hp)
        if hit(hp.stem.replace("_", " ").replace("-", " ") + " " + title):
            pages.append(f"{cite('help', hp.stem)} {title}")
    out = {"mtune": str(mt.root), "word": a.what, "basemaps": maps, "injectors": injs, "sensors": sens, "help": pages}
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        print(f"MTune folder {mt.root}; matches for '{a.what}' (all words, any case):")
        for title, rows in (("base maps", maps), ("injectors [mtune: predef]", injs),
                            ("sensors [mtune: sensors]", sens), ("help pages (by name or title)", pages)):
            print(f"{title}: {len(rows)}")
            for r in rows[:a.limit]:
                print(f"  {r}")
            if len(rows) > a.limit:
                print(f"  ... {len(rows) - a.limit} more (use --limit)")
    return 0 if any((maps, injs, sens, pages)) else 1


# --------------------------------------------------------------------------- CLI


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="maxxecu_tune.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(s):
        s.add_argument("--names", dest="names_file", metavar="JSON",
                       help=f"names file (default: {NAMES_FILE.name} next to this script, if present)")
        s.add_argument("--mtune", metavar="DIR", help="MTune program folder: limits, units, tooltips, channel names, defaults")
        s.add_argument("--json", action="store_true", help="machine-readable output")

    s = sub.add_parser("info", help="version, ECU, partial or full, engine facts, enabled functions")
    s.add_argument("tune")
    common(s)
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("show", help="settings and tables; NAME is exact, a glob (VE*) or a substring, any case")
    s.add_argument("tune")
    s.add_argument("names", nargs="+")
    s.add_argument("--limit", type=int, default=60, help="max matches (default 60)")
    s.add_argument("--tables", action="store_true", help="print every matched table in full (default: first 3)")
    common(s)
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("explain", help="what a setting means (names file, --mtune definitions and default, --tune value)")
    s.add_argument("names", nargs="+")
    s.add_argument("--tune", help="also show the value in this tune")
    s.add_argument("--limit", type=int, default=8, help="max matches printed (default 8)")
    common(s)
    s.set_defaults(func=cmd_explain)

    s = sub.add_parser("diff", help="changed settings and cells; Edittime and serial ignored")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--max-cells", type=int, default=40, help="list cells of a table up to this many (default 40)")
    s.add_argument("--only", metavar="PATTERN[,PATTERN]",
                   help="only names starting with a prefix ('Trigger,Fuel Inj') or matching a glob ('VE Table*')")
    common(s)
    s.set_defaults(func=cmd_diff)

    s = sub.add_parser("origin", help="which vendor base map or default tune a tune was started from; needs --mtune")
    s.add_argument("tune")
    s.add_argument("--top", type=int, default=3, help="candidates to list (default 3)")
    common(s)
    s.set_defaults(func=cmd_origin)

    s = sub.add_parser("defaults", help="what differs from MTune's default tune (default2 for GEN2); needs --mtune. "
                                        "Prints a count per group; --only PATTERN lists the details")
    s.add_argument("tune")
    s.add_argument("--max-cells", type=int, default=10)
    s.add_argument("--only", metavar="PATTERN[,PATTERN]", help="list details of these names (prefix or glob)")
    common(s)
    s.set_defaults(func=cmd_defaults)

    s = sub.add_parser("check", help="lint for contradictions; exit 1 when an error is found")
    s.add_argument("tune")
    s.add_argument("--min-severity", choices=["error", "warn", "info"], default="info")
    s.add_argument("--all", action="store_true", help=f"do not fold more than {COLLAPSE_OVER} findings of one kind")
    s.add_argument("--limits", action="store_true",
                   help="also list values outside the --mtune min..max; needs --mtune with readable definitions "
                        "(noisy: 167 of the 172 vendor maps of 1.162.1 break limits of 539 settings; 0 is never listed)")
    common(s)
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("apply", help="write a NEW tune from a changes file and print the diff")
    s.add_argument("tune")
    s.add_argument("changes")
    s.add_argument("-o", "--output", required=True, help="new tune to write (must not exist)")
    s.add_argument("--partial", metavar="OUT2", help="also write a partial file: Fileinfo + changed items only")
    s.add_argument("--dry-run", action="store_true", help="validate and print the diff only")
    s.add_argument("--ignore-limits", action="store_true", help="accept values outside the --mtune min..max")
    s.add_argument("--max-cells", type=int, default=40)
    common(s)
    s.set_defaults(func=cmd_apply)

    s = sub.add_parser("presets", help="search the MTune folder: base maps, injectors, sensors, help pages")
    s.add_argument("what", metavar="TUNE|WORD", help="a tune file, or words that must all match")
    s.add_argument("--limit", type=int, default=25)
    common(s)
    s.set_defaults(func=cmd_presets)
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ToolError, ms.SaveError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"error: {e.filename}: exists; this tool never overwrites", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
    except OSError as e:  # writing: a missing folder, no permission, a full disk
        print(f"error: {e.filename or ''}: {e.strerror or e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
