#!/usr/bin/env python3
"""First-start base map helper for MaxxECU: pick a base map, size injectors, write a changes file.

Takes engine facts (flags or a JSON file) and:
  * ranks the vendor base maps in the user's MTune folder (--mtune DIR) as table donors, by what
    the files hold: cylinders, displacement, load axis and boost range, ignition mode, throttle,
    fuel, ECU model, injector flow, decoder; words of --engine match the file name. Each candidate
    shows what fits and what differs
  * --trigger-from MAP copies the trigger, HOME and cam position settings of another base map
  * --injector-preset reads an injector file from MTune's predef folder (flow, dead time, currents)
  * reports what the base car's tuner left: switched Z axes (VTEC), extra tables, user outputs,
    VVT test mode, fuel/ignition inhibit state
  * computes pulse width and injector duty with MaxxECU's own fuel model: fuel load % =
    VE x MAP x corrections / lambda target, turned into a pulse by displacement, fuel and
    injector flow, plus dead time [help: information-fuel_calc_model]
  * converts the injector rating to the "cc/min at 3 bar" that `Fuel Injflow` wants
  * rescales the RPM and MAP axes of VE Table 1, IgnAdv Table 1 and Lambda Table 1 to the
    rev limit and MAP range without changing the table size, and re-interpolates the cells
  * richens lean WOT/boost lambda targets, and cuts spark when an alcohol base map meets petrol
  * or (--generate-tables) writes conservative generated tables, tagged [assumed]
  * runs sanity checks and writes a changes file for `maxxecu_tune.py apply`

Every rule of thumb is tagged [assumed]; option numbers taken from base maps are [inferred].
Spark errs retarded and lambda errs rich: the result is for a first start and light load only.

Exit codes: 0 ok, 1 a sanity check found an error, 2 bad input.
Python 3.9+, standard library only. Reads files only; never writes over an input.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maxxecu_save as ms  # noqa: E402
import maxxecu_tune as mtu  # noqa: E402

# --------------------------------------------------------------------------- constants
R_AIR = 287.05          # J/(kg K)
REF_IAT = 20.0          # C; the help names no reference temperature for "100 %" [assumed]
ECU_DENSITY = 0.75      # g/cc; the ECU's fuel density unless density correction is on [help: settings-fuel-fuel_inj_general]
FLOW_REF_BAR = 3.0      # `Fuel Injflow` is cc/min at 3 bar [help: settings-fuel-fuel_inj_general]
DUTY_PLAN = 0.85        # planning limit; the help says flow stops being linear at 75-90 % [help: information-fuel_calc_model]
BOOST_CUT_MARGIN = 20.0  # kPa above peak MAP [assumed]
SENSOR_MARGIN = 10.0     # kPa under the MAP sensor top [assumed]
SPARK_PER_KPA = 0.15     # deg less per kPa of boost beyond a base table's last row, about 1 deg/psi [assumed]
MAX_VE_NEEDED = 1.30     # a target power that needs more VE than this at the rev limit is not believable [assumed]

# stored = `Fuel StoichAFR` (AFR x 10) [help: settings-fuel-fuel_inj_general] [maps: Fuel StoichAFR];
# rho = real density g/cc, wot / floor = lambda targets: all [assumed]
FUELS = {
    "gasoline": dict(stored=147, afr=14.7, rho=0.745, wot=0.86, floor=0.76),
    "e85": dict(stored=97, afr=9.7, rho=0.785, wot=0.86, floor=0.78),
    "e75": dict(stored=102, afr=10.2, rho=0.78, wot=0.86, floor=0.78),
    "e100": dict(stored=90, afr=9.0, rho=0.79, wot=0.86, floor=0.78),
    "methanol": dict(stored=64, afr=6.4, rho=0.79, wot=0.80, floor=0.72),
    "flex": dict(stored=None, afr=9.7, rho=0.785, wot=0.86, floor=0.78),  # sized for E85
}
GASOLINE_STOICH = FUELS["gasoline"]["stored"]  # `Fuel StoichAFR` of a petrol tune; 90/97/102 are E100/E85/E75, 1 in 4 flex maps [maps: Fuel StoichAFR]
BSFC = {"na": 0.50, "boost": 0.60}  # lb/hp/h on gasoline [assumed]

# Sequential cylinders per model [pdf: quickstart p3] [pdf: sport-gen2 p3]; GEN2 RACE from its
# 12 injector outputs [pdf: race-gen2 p12]. Low-impedance injectors need resistors on MINI/STREET [pdf: quickstart p9].
MAX_SEQ = {"MINI": 4, "STREET": 6, "SPORT": 6, "RACE": 8, "PRO": 12, "GEN2 SPORT": 6, "GEN2 RACE": 12}
HIGH_Z_ONLY = ("MINI", "STREET")
# Option numbers, all [inferred] from base maps (see references/tables.md section 8)
IGN_METHOD = {"distributor": 0, "wasted": 1, "cop": 2}
ENGINE_TYPE = {"piston4": 0, "piston2": 1, "rotary": 2}
MAIN_TABLES, RPM_ID, MAP_ID, TPS_IDS = mtu.MAIN_TABLES, mtu.RPM_CH, mtu.MAP_CH, (19, 204)
# Settings of the user outputs that a tuner sets up [mtune: ecuSettingsDefinitions.xml]
GPO_SETUP = re.compile(r"^GPO (\d+) (In [A-E] (ID|Op|Compare)|Final Op|Expression)$")

# Settings --trigger-from copies: crank and HOME/cam decoding, arming voltages and cam position
# inputs; everything under Inputs > Trigger/Home inputs plus VVT > Cam position inputs [maps]
# [mtune: ecuSettingsDefinitions.xml]. Cylinder TDC angles belong to the engine block, VVT control to the base.
TRIGGER_COPY = re.compile(r"^(Trigger |Home |Trig voltage |CamPos \d+ )")
# Channels that switch a Z axis on and off [mtune: ecuRealtimeDataDefinitions.xml]
GPO_OUT = {**{409 + i: i + 1 for i in range(8)}, 433: 9, **{446 + i: i + 10 for i in range(21)}}
SWITCH_NAME = re.compile(r"GPO out|Internal out|DIN|switch|Active", re.IGNORECASE)

BY_HAND = [
    ("Inputs > Trigger/Home inputs", "decoder, HOME/cam, polarity, first tooth angle (timing light)"),
    ("Fuel > Fuel Inj General", "injection method, flow tracking and pressure tracking mode, dead-time data"),
    ("Outputs > Output config", "injector, coil, pump, fan, idle and boost outputs against your wiring"),
    ("Inputs > Sensors (CLT, IAT, TPS)", "sensor types; TPS closed/open with 'Get current voltage'"),
    ("Inputs > Lambda sensor", "wideband type before the sensor is connected"),
    ("Ignition > Ignition settings", "dwell mode, coil polarity, ignition system delay"),
    ("Idle control", "valve type and open-loop duty"),
    ("Limits", "oil pressure cut, lean power cut once the wideband is trusted; knock before load tuning"),
]


class InputError(Exception):
    """One-line message for the user; exit 2."""


# --------------------------------------------------------------------------- parsing facts
def interp(x: float, pts: List[Tuple[float, float]]) -> float:
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y1 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def quantity(raw, kind: str, key: str) -> float:
    """'1bar' '15psi' '100kpa' -> kPa; '2.0l' '1998cc' -> cc; '550cc' '42lb/hr' -> cc/min; '300hp' -> hp."""
    units = {
        "pressure": {"kpa": 1.0, "bar": 100.0, "psi": 6.89476},
        "volume": {"cc": 1.0, "l": 1000.0},
        "flow": {"cc": 1.0, "cc/min": 1.0, "ccm": 1.0, "lb/hr": 10.5, "lb/h": 10.5, "lb": 10.5},  # 10.5 [assumed]
        "power": {"hp": 1.0, "ps": 0.9863, "kw": 1.341},
    }[kind]
    text = str(raw).strip().lower().replace(" ", "")
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)([a-z/]*)", text)
    if not m:
        raise InputError(f"--{key.replace('_', '-')} '{raw}': not a number with a unit")
    num, unit = float(m.group(1)), m.group(2)
    if not unit:
        if kind == "pressure":
            raise InputError(f"--{key.replace('_', '-')} '{raw}' has no unit; write e.g. {num:g}bar, {num:g}psi or {num:g}kpa")
        if kind == "volume":
            unit = "l" if num <= 12 else "cc" if num >= 50 else ""
            if not unit:
                raise InputError(f"--displacement '{raw}': write it as cc or l")
        unit = unit or next(iter(units))
    if unit not in units:
        raise InputError(f"--{key.replace('_', '-')} '{raw}': unknown unit '{unit}' (use {', '.join(units)})")
    return num * units[unit]


def need_range(key: str, value: float, lo: float, hi: float, unit: str) -> float:
    if not lo <= value <= hi:
        raise InputError(f"--{key.replace('_', '-')} read as {value:g} {unit}; expected {lo:g}..{hi:g} {unit}")
    return value


class Engine:
    KEYS = ["engine", "cylinders", "displacement", "firing_order", "engine_type", "rev_limit", "idle_rpm",
            "aspiration", "max_boost", "baro", "fuel", "injector_flow", "injector_pressure", "fuel_pressure",
            "regulator", "injector_impedance", "injectors_per_cyl", "deadtime", "target_power", "trigger",
            "cam", "ignition", "dwell", "throttle", "map_sensor", "tps_closed", "tps_open", "ecu",
            "compression", "idle_map", "trigger_id", "injector_preset", "trigger_from"]

    def __init__(self, d: Dict):
        g = d.get
        unknown = sorted(set(d) - set(self.KEYS))
        if unknown:
            raise InputError(f"unknown fact(s): {', '.join(unknown)}")
        self.name = str(g("engine") or "")
        self.cyl = int(need_range("cylinders", float(g("cylinders") or 0), 1, 12, "cylinders")) if g("cylinders") else None
        self.cc = need_range("displacement", quantity(g("displacement"), "volume", "displacement"), 25, 65000, "cc") \
            if g("displacement") else None
        if self.cc and self.cyl and not 40 <= self.cc / self.cyl <= 2500:
            raise InputError(f"--displacement {self.cc:g} cc over {self.cyl} cylinders is {self.cc / self.cyl:.0f} cc each")
        self.etype = str(g("engine_type") or "piston4").lower()
        if self.etype not in ENGINE_TYPE:
            raise InputError(f"--engine-type '{self.etype}': use {', '.join(ENGINE_TYPE)}")
        self.order = self._order(g("firing_order"))
        self.rev = need_range("rev_limit", float(g("rev_limit")), 1500, 18000, "rpm") if g("rev_limit") else None
        self.idle = need_range("idle_rpm", float(g("idle_rpm") or 900), 400, 3000, "rpm")
        self.asp = str(g("aspiration") or "na").lower()
        if self.asp not in ("na", "turbo", "supercharged"):
            raise InputError(f"--aspiration '{self.asp}': use na, turbo or supercharged")
        self.boost = quantity(g("max_boost"), "pressure", "max_boost") if g("max_boost") else 0.0
        if self.asp != "na" and not self.boost:
            raise InputError("--max-boost is required with a boosted --aspiration (gauge, with a unit)")
        need_range("max_boost", self.boost, 0, 600, "kPa gauge")
        self.baro = need_range("baro", quantity(g("baro") or "101.3kpa", "pressure", "baro"), 60, 110, "kPa")
        self.peak_map = self.baro + self.boost if self.asp != "na" else self.baro
        self.fuel = str(g("fuel") or "gasoline").lower()
        if self.fuel not in FUELS:
            raise InputError(f"--fuel '{self.fuel}': use {', '.join(FUELS)}")
        self.flow = need_range("injector_flow", quantity(g("injector_flow"), "flow", "injector_flow"), 30, 10000,
                               "cc/min") if g("injector_flow") else None
        self.rated = need_range("injector_pressure", quantity(g("injector_pressure") or "3bar", "pressure",
                                                              "injector_pressure"), 100, 1000, "kPa")
        self.fp = need_range("fuel_pressure", quantity(g("fuel_pressure"), "pressure", "fuel_pressure"), 100, 1000,
                             "kPa") if g("fuel_pressure") else self.rated
        self.reg = str(g("regulator") or "referenced").lower()
        if self.reg not in ("referenced", "returnless"):
            raise InputError(f"--regulator '{self.reg}': use referenced or returnless")
        imp = str(g("injector_impedance") or "").lower()
        if imp and imp not in ("high", "low"):
            ohms = float(imp.rstrip("ohm")) if re.fullmatch(r"[0-9.]+(ohm)?", imp) else None
            if ohms is None:
                raise InputError(f"--injector-impedance '{imp}': use high, low or ohms")
            imp = "low" if ohms < 8 else "high"  # 8 ohm boundary [pdf: quickstart p9]
        self.imp = imp or None
        self.ipc = int(need_range("injectors_per_cyl", float(g("injectors_per_cyl") or 1), 1, 3, ""))
        self.dead = self._dead(g("deadtime"))
        self.power = need_range("target_power", quantity(g("target_power"), "power", "target_power"), 10, 5000,
                                "hp") if g("target_power") else None
        self.trigger = str(g("trigger") or "").lower()
        m = re.fullmatch(r"(\d+)-(\d+)", self.trigger)
        self.teeth = (int(m.group(1)), int(m.group(2))) if m else None
        # `Trigger Wheeltype` number of the decoder, when known from a tune of the same engine
        self.wheel = int(need_range("trigger_id", float(g("trigger_id")), 0, 255, "")) \
            if g("trigger_id") is not None else (1 if self.teeth else None)
        cam = g("cam")
        self.cam = None if cam is None else str(cam).lower() in ("1", "yes", "true", "y")
        self.ign = str(g("ignition") or "").lower() or None
        if self.ign and self.ign not in IGN_METHOD:
            raise InputError(f"--ignition '{self.ign}': use {', '.join(IGN_METHOD)}")
        self.dwell = need_range("dwell", float(g("dwell")), 0.2, 10, "ms") if g("dwell") else None
        self.throttle = str(g("throttle") or "").lower() or None
        if self.throttle and self.throttle not in ("cable", "ethrottle", "itb"):
            raise InputError(f"--throttle '{self.throttle}': use cable, ethrottle or itb")
        ms_ = str(g("map_sensor") or "internal").lower()
        self.map_top = None if ms_ == "internal" else need_range(
            "map_sensor", quantity(ms_, "pressure", "map_sensor"), 100, 1100, "kPa abs")
        self.tps = tuple(need_range(k, float(g(k)), 0, 5, "V") for k in ("tps_closed", "tps_open")) \
            if g("tps_closed") is not None and g("tps_open") is not None else None
        self.ecu = str(g("ecu") or "").upper()
        self.cr = need_range("compression", float(g("compression")), 6, 16, ":1") if g("compression") else None
        self.idle_map = need_range("idle_map", quantity(g("idle_map") or "40kpa", "pressure", "idle_map"), 15, 100, "kPa")
        self.preset_spec = str(g("injector_preset") or "")
        self.trigger_from = str(g("trigger_from") or "")
        self.preset: Optional[Dict] = None

    def _order(self, raw) -> Optional[List[int]]:
        if not raw:
            return None
        try:
            order = [int(x) for x in re.split(r"[-, ]+", str(raw).strip()) if x]
        except ValueError:
            raise InputError(f"--firing-order '{raw}': write it as 1-3-4-2")
        if self.cyl and sorted(order) != list(range(1, self.cyl + 1)):
            raise InputError(f"--firing-order '{raw}' must name each of cylinders 1..{self.cyl} once")
        return order

    @staticmethod
    def _dead(raw) -> Optional[List[Tuple[float, float]]]:
        """'0.9' (ms at 14 V) or '8:2.6,10:1.8,14:1.0' (volts:ms)."""
        if raw in (None, ""):
            return None
        try:
            if ":" in str(raw):
                pts = sorted((float(v), float(t)) for v, t in (p.split(":") for p in str(raw).split(",")))
            else:
                pts = [(14.0, float(raw))]
        except ValueError:
            raise InputError(f"--deadtime '{raw}': ms at 14 V, or volts:ms pairs like 8:2.6,14:1.0")
        if not all(6 <= v <= 22 and 0.05 <= t <= 5 for v, t in pts):
            raise InputError(f"--deadtime '{raw}': volts 6..22 and ms 0.05..5 [mtune: ecuSettingsDefinitions.xml]")
        return pts

    @property
    def boosted(self) -> bool:
        return self.asp != "na"


# --------------------------------------------------------------------------- fuel model
def flow_at(flow3: float, kpa: float) -> float:
    """Flow at a differential pressure from the 3-bar figure: square-root law [assumed]; the
    vendor's 'theoretical curve' is not published [mtune: helpDef.eng.xml]."""
    return flow3 * math.sqrt(kpa / (FLOW_REF_BAR * 100))


def to_3bar(flow: float, rated_kpa: float) -> float:
    return flow * math.sqrt(FLOW_REF_BAR * 100 / rated_kpa)


def across_injector(e: Engine, map_kpa: float) -> float:
    """kPa across the nozzle. Referenced: the set pressure. Returnless: set (gauge) pressure - MAP + baro,
    as MTune's 'Fixed value, fixed pressure' assumes [help: settings-fuel-fuel_inj_general]."""
    return max(50.0, e.fp if e.reg == "referenced" else e.fp - (map_kpa - e.baro))


def air_g(e: Engine, map_kpa: float, ve: float) -> float:
    """Air per cylinder per cycle, g, at the 20 C reference [assumed]."""
    return e.cc / e.cyl * 1e-6 * map_kpa * 1000 / (R_AIR * (273.15 + REF_IAT)) * 1000 * ve / 100


def pulse_ms(e: Engine, flow3: float, ve: float, map_kpa: float, lam: float, dead: float) -> Tuple[float, float]:
    """(open time beyond dead time, total pulse) for one event at Sequential 720."""
    fuel_cc = air_g(e, map_kpa, ve) / (FUELS[e.fuel]["afr"] * lam) / ECU_DENSITY
    open_ms = fuel_cc / (flow_at(flow3, across_injector(e, map_kpa)) / 60000) / e.ipc
    return open_ms, open_ms + dead


def cycle_ms(e: Engine, rpm: float) -> float:
    return (120000 if e.etype == "piston4" else 60000) / rpm


def dead_at14(e: Engine, base: Optional[ms.Tune]) -> Tuple[float, str]:
    if e.dead:
        return interp(14.0, e.dead), "given"
    if base and base.numbers("Fuel Injdeadtime TimePt"):
        return interp(14.0, list(zip(base.numbers("Fuel Injdeadtime BattVPt"),
                                     base.numbers("Fuel Injdeadtime TimePt")))), "base tune list"
    return 1.0, "[assumed]"


def size_injector(e: Engine) -> Optional[float]:
    """cc/min at 3 bar per injector for the target power at the planning duty."""
    if not (e.power and e.cyl):
        return None
    f = FUELS[e.fuel]
    lb_h = e.power * BSFC["boost" if e.boosted else "na"] * 14.7 / f["afr"]
    cc_min = lb_h * 453.6 / 60 / f["rho"]
    return to_3bar(cc_min / (e.cyl * e.ipc * DUTY_PLAN), across_injector(e, e.peak_map))


def ve_needed(e: Engine, rpm: float) -> Optional[float]:
    """VE (fraction) at rpm and peak MAP that the target power needs: air = hp x BSFC x 14.7 x lambda,
    the same model as size_injector [assumed]."""
    if not (e.power and e.cyl and e.cc):
        return None
    air_need = e.power * BSFC["boost" if e.boosted else "na"] * 14.7 * FUELS[e.fuel]["wot"] * 453.6 / 3600
    air_full = air_g(e, e.peak_map, 100) * e.cyl * rpm / (120 if e.etype == "piston4" else 60)
    return air_need / air_full


def lambda_cap(load: float, f: Dict) -> float:
    """Leanest first-start lambda target at a load in kPa (TPS mapped to 20..100) [assumed]."""
    if load > 100:
        return max(f["floor"], f["wot"] - 0.001 * (load - 100))
    return interp(load, [(70, 1.0), (85, 0.95), (100, f["wot"])]) if load > 70 else 9.9


def alcohol_retard(load: float) -> float:
    """Spark taken off an alcohol base map run on petrol: 0 at 60 kPa, 4 deg at 100, +0.05 deg/kPa of boost [assumed]."""
    return interp(load, [(60, 0.0), (100, 4.0)]) + 0.05 * max(0.0, load - 100)


def load_of(y: float, ysrc: int) -> float:
    return y if ysrc == MAP_ID else 20 + 0.8 * y  # TPS % as a rough kPa [assumed]


# --------------------------------------------------------------------------- base maps
def has_main_tables(t: ms.Tune) -> bool:
    return all(t.table(n) for n in MAIN_TABLES) and "Engine Cylcount" in t.items


def facts_of(t: ms.Tune) -> Dict:
    ve = t.table("VE Table 1")
    return {"cyl": t.number("Engine Cylcount"), "cc": t.number("Engine Volume"),
            "wheel": t.number("Trigger Wheeltype"), "teeth": (t.number("Trigger Toothcount"),
                                                              t.number("Trigger Missingtoothcount")),
            "flow": t.number("Fuel Injflow"), "dbw": t.number("DBW Enable", 0) == 1, "ign": t.number("Ign Method"),
            "itb": bool(ve and ve.y.source in TPS_IDS), "map_top": max(ve.y.values) if ve and ve.y.source == MAP_ID else None,
            "boost_cut": t.number("BoostCut Enable", 0) != 0, "stoich": t.number("Fuel StoichAFR"),
            "ecu": t.info.get("EcuHWType", "").upper()}


def name_hits(e: Engine, path: Path) -> float:
    """Words of --engine found in the file name; 'k20a2' half-matches a 'K20' or 'K20Z4' file [assumed]."""
    words = [w for w in re.split(r"\W+", e.name.lower()) if w]
    stem = path.stem.lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", stem) if len(t) >= 3]

    def part(w: str) -> bool:
        return any(re.search(r"\d", w[:k]) and w[:k] == t[:k] for t in tokens
                   for k in [len(os.path.commonprefix([w, t]))] if k >= 3)
    return sum(1.0 if w in stem else 0.5 if part(w) else 0.0 for w in words) / len(words) if words else 0.0


def score(e: Engine, path: Path, f: Dict) -> Tuple[float, List[str], List[str]]:
    """Score a base map as a TABLE donor (VE, spark, lambda shape, load axis); the trigger can come from
    another map (--trigger-from), so the decoder weighs less than aspiration and load axis [assumed]."""
    s, fit, miss = 0.0, [], []

    def mark(ok: bool, text: str, plus: float, minus: float = 0.0):
        nonlocal s
        s += plus if ok else minus
        (fit if ok else miss).append(text)
    hits = name_hits(e, path)
    if hits:
        s += 30 * hits
        fit.append(f"name {hits:.0%}")
    if e.cyl and f["cyl"]:
        mark(f["cyl"] == e.cyl, f"{int(f['cyl'])} cyl", 40, 10 * abs(f["cyl"] - e.cyl) * -1)
    if e.cc and f["cc"]:
        s += 20 * max(0.0, 1 - abs(math.log(f["cc"] / e.cc)) / math.log(1.5))
        (fit if abs(f["cc"] / e.cc - 1) <= 0.1 else miss).append(f"{f['cc']:.0f} cc")
    # Decoder: the tooth fields mean the wheel only with missing tooth (1); beside other decoders
    # 64 maps keep the idle default 60-2 [maps: Trigger Wheeltype, Trigger Toothcount]
    dec = (f"missing tooth {f['teeth'][0]:.0f}-{f['teeth'][1]:.0f}" if f["wheel"] == 1
           else f"decoder {f['wheel']:.0f}" if f["wheel"] is not None else "")
    if e.wheel is not None and f["wheel"] is not None:
        mark(f["wheel"] == e.wheel, dec, 15 + (5 if e.wheel == 1 and e.teeth and f["teeth"] == e.teeth else 0), -5)
    elif dec:
        fit.append(dec + " (trigger not ranked)")
    # Aspiration and load axis: a boosted engine needs a VE table on MAP that reaches into boost
    boost_map = bool(f["map_top"]) and (f["map_top"] > 125 or f["boost_cut"])
    if e.boosted:
        if f["itb"]:
            mark(False, "TPS load axis: no boost range", 0, -30)
        elif f["map_top"]:
            mark(boost_map, f"MAP axis to {f['map_top']:.0f} kPa", 25, -15)
    elif f["map_top"] or f["itb"]:
        want_tps = e.throttle == "itb"
        if f["itb"]:
            mark(want_tps, "TPS load axis", 15, -5)
        else:
            mark(not boost_map and not want_tps, f"MAP axis to {f['map_top']:.0f} kPa", 10, 0)
    if e.ign and f["ign"] is not None:
        names = {v: k for k, v in IGN_METHOD.items()}
        mark(f["ign"] == IGN_METHOD[e.ign], names.get(int(f["ign"]), f"Ign Method {f['ign']:.0f}"), 10, -5)
    if e.throttle:
        mark((e.throttle == "ethrottle") == f["dbw"], "e-throttle" if f["dbw"] else "no e-throttle", 5, -5)
    if e.flow and f["flow"]:
        s += 5 * max(0.0, 1 - abs(math.log(f["flow"] / to_3bar(e.flow, e.rated))) / math.log(2))
        (fit if abs(f["flow"] / to_3bar(e.flow, e.rated) - 1) <= 0.25 else miss).append(f"{f['flow']:.0f} cc/min")
    if f["stoich"] and FUELS[e.fuel]["stored"]:
        alcohol_on_petrol = f["stoich"] != GASOLINE_STOICH and e.fuel == "gasoline"
        mark(f["stoich"] == FUELS[e.fuel]["stored"], f"stoich {f['stoich'] / 10:g}", 5, -10 if alcohol_on_petrol else 0)
    if e.ecu and f["ecu"]:
        mark(f["ecu"] == e.ecu, f["ecu"], 5, 0)
    return s, fit, miss


def rank(e: Engine, mt: "mtu.MTune") -> List[Dict]:
    """Every full base map, best first."""
    out = []
    for p in mt.basemaps():
        try:
            t = ms.load(p)
        except ms.SaveError:
            continue
        if not has_main_tables(t):
            continue  # partial "Load in tunes" files
        f = facts_of(t)
        s, fit, miss = score(e, p, f)
        out.append({"score": round(s, 1), "file": str(p.relative_to(mt.root)), "path": str(p), "fits": fit,
                    "differs": miss, "wheel": f["wheel"], "names": name_hits(e, p), "cyl": f["cyl"]})
    out.sort(key=lambda r: (-r["score"], r["file"]))
    return out


def trigger_matches(e: Engine, ranked: List[Dict]) -> List[Dict]:
    """Maps whose decoder is the best guess for this engine: --trigger-id, else the best name match
    with the same cylinder count (several when such maps disagree)."""
    if e.wheel is not None:
        return [r for r in ranked if r["wheel"] == e.wheel][:1]
    pool = [r for r in ranked if r["names"] > 0 and (not e.cyl or r["cyl"] == e.cyl)]
    best = max((r["names"] for r in pool), default=0)
    return [r for r in pool if r["names"] == best]


# --------------------------------------------------------------------------- axes and tables
def rpm_axis(old: List[float], rev: float, idle: float) -> List[float]:
    """Same count; bins up to idle + 500 kept, the rest spread evenly to rev limit + 200 [assumed].
    An axis that already reaches the rev limit without wasting more than 1000 rpm is kept."""
    if rev <= old[-1] <= rev + 1000:
        return old
    top = math.ceil((rev + 200) / 100) * 100
    keep = [v for v in old if v <= idle + 500][: len(old) - 2]
    n = len(old) - len(keep)
    lo = keep[-1] if keep else min(old[0], idle)
    step = (top - lo) / n
    new = keep + [round((lo + step * (i + 1)) / 50) * 50 for i in range(n)]
    return new if all(b > a for a, b in zip(new, new[1:])) else old


def map_axis(old: List[float], peak: float, boosted: bool) -> List[float]:
    """Same count. NA: unchanged when the top is 95..130 kPa. Boost: bins <= 100 kept (thinned if
    needed), the rest spread evenly to peak MAP + 10 %, at least to the boost cut [assumed]."""
    if not boosted:
        if 95 <= old[-1] <= 130:
            return old
        top = 105.0
    else:
        top = math.ceil(max(peak * 1.1, peak + BOOST_CUT_MARGIN) / 10) * 10
        if top <= old[-1] <= top * 1.35 and sum(v <= 100.5 for v in old) >= 3:
            return old  # the base already covers this boost with room to spare
    n = len(old)
    if n < 3:
        return old
    vac = [v for v in old if v <= 100.5]
    want_boost = 0 if not boosted else max(1, min(n // 2, math.ceil((top - 100) / 40)))
    n_vac = n - want_boost
    if len(vac) > n_vac:  # thin evenly, keep first and last
        vac = [vac[round(i * (len(vac) - 1) / (n_vac - 1))] for i in range(n_vac)]
    elif len(vac) < n_vac:  # base had too few vacuum bins: even spread from the first to 100
        vac = [round(old[0] + (100 - old[0]) * i / (n_vac - 1), 1) for i in range(n_vac)]
    if not boosted:
        vac[-1] = top
        return vac
    hi = [round(100 + (top - 100) * (i + 1) / want_boost) for i in range(want_boost)]
    new = vac + hi
    return new if all(b > a for a, b in zip(new, new[1:])) else old


def resample(tb: ms.Table, nx: List[float], ny: List[float], kind: str, fuel: Dict) -> List[List[List[float]]]:
    """Each Z block on the new axes; beyond the old top MAP row spark and lambda are pulled back [assumed]."""
    old_top = tb.y.values[-1]
    out = []
    for zi in range(len(tb.z.values)):
        sub = ms.Table(tb.name, tb.x, tb.y, ms.Axis(0, [0.0]), [tb.data[zi]])
        block = []
        for y in ny:
            row = []
            for x in nx:
                v = sub.lookup(x, y)
                if tb.y.source == MAP_ID and y > old_top:
                    if kind == "ign":
                        v = max(0.0, v - SPARK_PER_KPA * (y - old_top))
                    elif kind == "lambda":
                        v = max(fuel["floor"], v - 0.001 * (y - old_top))
                row.append(round(v, 3 if kind == "lambda" else 1))
            block.append(row)
        out.append(block)
    return out


def generated(kind: str, e: Engine, nx: List[float], ny: List[float], ysrc: int) -> List[List[float]]:
    """Conservative start tables, all [assumed]. Y is MAP kPa, or TPS % (scaled to 0..100 kPa)."""
    rev = e.rev or max(nx)
    f = FUELS[e.fuel]
    rows = []
    for y in ny:
        load = load_of(y, ysrc)
        row = []
        for x in nx:
            if kind == "ve":
                v = 88 * interp(x / rev, [(0, 0.62), (0.15, 0.72), (0.4, 0.92), (0.65, 1.0), (1, 0.93)]) \
                    * interp(load, [(20, 0.55), (40, 0.75), (70, 0.92), (100, 1.0)])
                row.append(round(v, 1))
            elif kind == "lambda":
                row.append(round(min(1.0, lambda_cap(load, f)), 3))
            else:
                light = interp(x, [(600, 12), (1000, 15), (2000, 30), (4000, 36)])
                wot = interp(x, [(600, 10), (1000, 12), (2500, 20), (4000, 24)]) - max(0.0, (e.cr or 10) - 10)
                a = interp(load, [(40, light), (100, wot)]) if load <= 100 else \
                    max(5.0, wot - SPARK_PER_KPA * (load - 100))
                row.append(round(a, 1))
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- injector presets
def find_preset(mt: "mtu.MTune", spec: str) -> Dict:
    """An injector file in MTune's predef folder by its index (10196) or by words ('ID1050X')."""
    pre = [x for x in mt.injectors() if x["class"].lower() == "injector"]
    words = spec.lower().split()
    hits = [x for x in pre if x["index"] == spec] if spec.isdigit() else \
        [x for x in pre if all(w in (x["name"] + " " + x["file"]).lower() for w in words)]
    if len(hits) != 1:
        some = "; ".join(f"{x['index']} {x['name']}" for x in hits[:8]) or "none"
        raise InputError(f"--injector-preset '{spec}': {len(hits)} presets match ({some}); give the number")
    return hits[0]


def pressure_row(tb: ms.Table, kpa: float) -> List[float]:
    """The table's row at a fuel pressure (Y), interpolated; X stays the table's own."""
    return [round(tb.lookup(x, kpa), 3) for x in tb.x.values]


def preset_facts(e: Engine, pre: Dict):
    """Flow, impedance and dead time from the preset unless given as flags. A volts x pressure dead-time
    table gives its row at the pressure across the injector at idle [assumed: Y = that pressure]."""
    it, tb = pre["items"], pre["tables"].get("InjDeadTime Primary Table")
    e.preset = pre
    if e.flow is None and it.get("Fuel Injflow"):
        e.flow, e.rated = float(it["Fuel Injflow"]), FLOW_REF_BAR * 100  # presets are at 3 bar [mtune: predef]
    if e.imp is None and it.get("Fuel Injdrv Use PHDriver") in ("0", "1"):
        e.imp = "low" if it["Fuel Injdrv Use PHDriver"] == "1" else "high"
    if e.dead is None:
        if it.get("Primary Injectors Deadtime Type") == "1" and tb:
            e.dead = list(zip(tb.x.values, pressure_row(tb, across_injector(e, e.idle_map))))
        elif it.get("Fuel Injdeadtime TimePt"):
            e.dead = sorted(zip([float(v) for v in it["Fuel Injdeadtime BattVPt"].split(",")],
                                [float(v) for v in it["Fuel Injdeadtime TimePt"].split(",")]))


def preset_changes(p: "Plan", e: Engine, base: ms.Tune):
    pre, it = e.preset, e.preset["items"]
    kpa = across_injector(e, e.idle_map)
    src = f"preset {pre['index']} {pre['name']} [mtune: predef]"
    p.say(f"Injector {src}: {it.get('Fuel Injflow')} cc/min at 3 bar, peak/hold {it.get('Fuel Injdrv Peakcurrent')}/"
          f"{it.get('Fuel Injdrv Holdcurrent')} mA, dead time used: "
          + ", ".join(f"{v:g} V {t:.2f} ms" for v, t in e.dead or []))
    for n in ("Fuel Injdrv Peakcurrent", "Fuel Injdrv Holdcurrent"):
        if it.get(n):
            p.set(base, n, float(it[n]), f"mA, from {src}")
    flow_tb = pre["tables"].get("Primary Injector Flow Flow Table")
    if flow_tb and it.get("Fuel Injflow"):
        meas = flow_tb.lookup(across_injector(e, e.peak_map))
        p.say(f"  measured flow at {across_injector(e, e.peak_map):.0f} kPa: {meas:.0f} cc/min; square-root law from "
              f"{it['Fuel Injflow']}: {flow_at(float(it['Fuel Injflow']), across_injector(e, e.peak_map)):.0f}. Flow "
              "tracking stays as in the base (fixed value) [assumed]")
    written = set()
    for name, gate, on in (("InjDeadTime Primary Table", "Primary Injectors Deadtime Type", "1"),
                           ("Fuel PW Adder Table", "Fuel PW Adder Enable", "1"),
                           ("Fuel PW Min Table", "Fuel PW Min Table Enable", "1")):
        tb, btb = pre["tables"].get(name), base.table(name)
        if not tb or it.get(gate) != on:
            continue
        if btb and btb.shape == tb.shape:
            p.changes.append({"name": name, "axis": {"x": tb.x.values, "y": tb.y.values}, "table": tb.data[0],
                              "reason": f"from {src}, same size as the base table"})
        elif btb and btb.shape[1] == 1 and btb.shape[2] == len(tb.x.values) and len(tb.y.values) > 1:
            p.changes.append({"name": name, "axis": {"x": tb.x.values}, "table": [pressure_row(tb, kpa)],
                              "reason": f"row at {kpa:.0f} kPa of {src} (base table has one row) [assumed]"})
        elif name == "InjDeadTime Primary Table":
            continue  # the row went into Fuel Injdeadtime TimePt
        else:
            p.find("NOTE", f"{name}: preset {'x'.join(map(str, tb.shape[1:]))} does not fit the base "
                           f"{'x'.join(map(str, btb.shape[1:])) if btb else 'table'}; enter it in MTune")
            continue
        written.add(name)
        p.set(base, gate, int(on), f"switch on what {src} uses")
    if "InjDeadTime Primary Table" not in written and base.number("Primary Injectors Deadtime Type", 0) != 0:
        p.set(base, "Primary Injectors Deadtime Type", 0, "dead time from the list just written, not the base's table")


# --------------------------------------------------------------------------- trigger from another map
def item_value(text: str):
    """A setting's text as a changes-file value: list for a curve, number, or text."""
    parts = text.split(",")
    try:
        nums = [float(v) for v in parts]
    except ValueError:
        return text
    nums = [int(v) if v == int(v) else v for v in nums]
    return nums if len(parts) > 1 else nums[0]


def trigger_plan(p: "Plan", e: Engine, base: ms.Tune, src: Optional[ms.Tune], src_name: str, matches: List[Dict]):
    if src is not None:
        n0 = len(p.changes)
        for n, v in src.items.items():
            if not TRIGGER_COPY.match(n) or n not in base.items or mtu.same(base.items[n], v) or mtu.not_set(v) \
                    or mtu.unused(src, n):
                continue
            why = f"trigger from {Path(src_name).name} [maps]"
            if n == "Trigger Firsttoothangle":
                why += ": CHECK WITH A TIMING LIGHT before any load (section 6 step 6)"
            p.changes.append({"name": n, "value": item_value(v), "reason": why})
        p.say(f"Trigger: {len(p.changes) - n0} trigger, HOME and cam position settings copied from "
              f"{Path(src_name).name} (Trigger*, Home*, Trig voltage*, CamPos*)")
        if "Trigger Firsttoothangle" in src.items:
            p.find("WARN", f"First tooth angle {src.items['Trigger Firsttoothangle']} copied from another map: check with "
                           "a timing light (lock angle) before any load; base-map.md section 6")
        p.find("NOTE", "cam position inputs copied, VVT control (targets, PID, outputs) stays the base map's: "
                       "check both describe the same cams")
    dec = (src or base).number("Trigger Wheeltype")
    who = Path(src_name).name if src is not None else "the base"
    if e.wheel is not None and dec is not None and dec != e.wheel:
        p.find("WARN", f"{who} uses decoder {dec:.0f}, --trigger-id is {e.wheel}: copy the trigger from a map with "
                       "that decoder (--trigger-from) or set it by hand")
    elif matches and dec is not None and all(r["wheel"] != dec for r in matches):
        best = matches[0]
        p.find("WARN", f"{who} uses decoder {dec:.0f}; the best trigger match {Path(best['file']).name} uses "
                       f"{best['wheel']:.0f}: use --trigger-from, or confirm with the trigger logger")
    decs = {r["wheel"] for r in matches}
    if len(decs) > 1:
        p.find("WARN", "maps of this engine disagree on the decoder: " + "; ".join(
            f"{r['wheel']:.0f} in {Path(r['file']).stem}" for r in matches[:6])
            + ". Decoder numbers are not documented: confirm the wheel with the trigger logger (trigger.md)")


# --------------------------------------------------------------------------- base map leftovers
def review_base(p: "Plan", base: ms.Tune, mt: Optional["mtu.MTune"]):
    """Things the base car's tuner left that a new engine does not want."""
    it = base.items
    chans = mt.defs.channels if mt and mt.defs else {}
    for name in MAIN_TABLES + ("VE Table 2", "IgnAdv Table 2"):
        tb = base.table(name)
        if not tb or len(tb.z.values) < 2:
            continue
        cid = tb.z.source
        cname = chans[cid].name.replace(" {x}", "") if cid in chans else f"GPO out {GPO_OUT[cid]}" if cid in GPO_OUT else f"channel {cid}"
        z = ", ".join(f"{v:g}" for v in tb.z.values)
        text = (f"{name} has {len(tb.z.values)} blocks on a Z axis, {cname} [{cid}] at {z}: at 0 the first block "
                "is used, past the last value the last block; between them they blend [help: mtune-true_4d]. "
                "Any rescaling treats every block alike")
        gpo = GPO_OUT.get(cid)
        if gpo:
            live = any(it.get(f"GPO {gpo} In {k} Op", "0") != "0" for k in "ABCDE") or it.get(f"GPO {gpo} Expression")
            state = "conditions" if live else "NO conditions, so it stays off and only the first block is ever used"
            text += f". User output {gpo} has {state}; output off means the first block [inferred]"
        p.find("WARN" if gpo or SWITCH_NAME.search(cname) else "NOTE", text)
    if it.get("Fuel Inj Type", "0") != "0":
        p.find("WARN", f"Fuel Inj Type={it['Fuel Inj Type']}: VE Table 2 is in use (dual VE) and was not rescaled")
    extra = [f"{n} = {v}" for n, v in it.items()
             if re.match(r"^(Fuel extra table \d+ func|Ign Extra table func|Ign extra table \d+ func)$", n) and v != "0"]
    if extra:
        p.find("NOTE", "extra tables active in the base: " + ", ".join(extra) + ". Function numbers are not "
                       "resolved: open each to see what it adds and which input or user output switches it")
    default = mt.default_tune(base.info.get("EcuHWType", ""))[0] if mt else None
    changed = {int(m.group(1)) for n, v in (default.items.items() if default else ()) for m in [GPO_SETUP.match(n)]
               if m and n in it and not mtu.same(it[n], v)}
    outs = []
    for k in range(1, 41):
        if f"GPO {k} In A ID" not in it:
            continue
        label = it.get(f"GPO {k} Textname", "")
        if label or k in changed:
            outs.append(f"{k}" + (f" '{label}'" if label else ""))
    if outs:
        p.find("NOTE", "user outputs set up by the base car's tuner: " + ", ".join(outs) + ". Check which pin each "
                       "drives (Outputs > Output config) and disable those your wiring does not have")
    for k in range(1, 5):
        if it.get(f"VVT{k} Enable Testmode", "0") != "0":
            p.find("NOTE", f"VVT{k} Enable Testmode={it[f'VVT{k} Enable Testmode']}: the solenoid test is enabled "
                           f"(test duty {it.get(f'VVT{k} Test duty', '?')} %); switch it off once the cam is set up "
                           "[help: settings-vvt-control_intake_or_exhaust_cam]")
    inh = {n: it.get(n) for n in ("Inhibit Fuel", "Inhibit Ignition")}
    if all(v == "0" for v in inh.values()):
        p.find("NOTE", "base has Inhibit Fuel=0 and Inhibit Ignition=0 (fuel and spark live, as in all vendor maps that hold them): "
                       "write it with coils and injectors disconnected, then tick Disable fuel/ignition (section 6)")


# --------------------------------------------------------------------------- the plan
class Plan:
    def __init__(self):
        self.changes: List[Dict] = []
        self.findings: List[Tuple[str, str]] = []  # (ERROR|WARN|NOTE, text)
        self.lines: List[str] = []

    def set(self, t: Optional[ms.Tune], name: str, value, reason: str):
        if t is None:
            return
        if name not in t.items:
            self.find("NOTE", f"{name}: not in the base tune; set it in MTune ({reason})")
            return
        old = t.number(name)
        if old is not None and not isinstance(value, list) and math.isclose(old, float(value)):
            return
        self.changes.append({"name": name, "value": value, "reason": reason})

    def find(self, sev: str, text: str):
        self.findings.append((sev, text))

    def say(self, text: str = ""):
        self.lines.append(text)


def build(e: Engine, base: Optional[ms.Tune], gen_tables: bool, mt: Optional["mtu.MTune"] = None,
          trig: Tuple = (None, "", [])) -> Plan:
    p = Plan()
    ecu = e.ecu or (base.info.get("EcuHWType", "").upper() if base else "")
    f = FUELS[e.fuel]

    # ---- engine block
    if e.order and e.cyl and sorted(e.order) != list(range(1, e.cyl + 1)):
        raise InputError(f"--firing-order must name each of cylinders 1..{e.cyl} once")
    if e.cyl:
        p.set(base, "Engine Cylcount", e.cyl, "cylinders/rotors [help: settings-configuration-engine_settings]")
        if e.cyl < 4:
            p.find("NOTE", "Engine Cylcount below 4: the definitions file says min 4 but vendor base maps hold 2 and 3; "
                           "apply with --ignore-limits [mtune: ecuSettingsDefinitions.xml] [maps: Engine Cylcount]")
    if e.cc:
        p.set(base, "Engine Volume", round(e.cc), "displacement in cc [help: settings-configuration-engine_settings]")
    if e.order and base is not None:
        slots = [o - 1 for o in e.order] + [255] * (12 - len(e.order))
        for i, v in enumerate(slots[:12], 1):
            p.set(base, f"Engine Fireorder {i}", v, "firing order, stored zero based, 255 = unused [inferred: maps]")
    elif e.cyl and base is not None and e.cyl != base.number("Engine Cylcount"):
        p.find("ERROR", "cylinder count changes but no --firing-order: the base map's order is wrong for this engine")
    if base is not None and ENGINE_TYPE[e.etype] != base.number("Engine Type", 0):
        p.set(base, "Engine Type", ENGINE_TYPE[e.etype], "engine type 0/1/2 = 4-stroke/2-stroke/Wankel [inferred: maps]")
    if ecu in MAX_SEQ and e.cyl and e.cyl > MAX_SEQ[ecu]:
        p.find("WARN", f"{ecu} drives {MAX_SEQ[ecu]} cylinders sequentially; {e.cyl} needs wasted spark or paired "
                       "outputs [pdf: quickstart p3]")
    if e.cam is False:
        p.find("NOTE", "no cam sensor: Sequential 720 is not possible; use Sequential 360 or 720 without sync "
                       "[help: settings-fuel-fuel_inj_general]")

    # ---- injectors
    flow3 = to_3bar(e.flow, e.rated) if e.flow else (base.number("Fuel Injflow") if base else None)
    dead, dead_src = dead_at14(e, base)
    base_flow = base.number("Fuel Injflow") if base else None
    new_injector = bool(e.flow) and (base_flow is None or abs(base_flow - flow3) > 0.02 * flow3)
    if e.flow:
        p.say(f"Injector: {e.flow:.0f} cc/min at {e.rated / 100:.2f} bar = {flow3:.0f} cc/min at 3 bar "
              "(square-root law [assumed]); `Fuel Injflow` is cc/min at 3 bar [help: settings-fuel-fuel_inj_general]")
        if base is not None and new_injector:
            if base.number("Fuel InjectorPredef", 0) != 0:
                p.set(base, "Fuel InjectorPredef", 0, "user defined, so Fuel Injflow is used [inferred: maps]")
            p.set(base, "Fuel Injflow", round(flow3), "cc/min at 3 bar [help: settings-fuel-fuel_inj_general]")
            p.say("  VE stays: injector flow enters only after the fuel load %, when the load becomes a pulse "
                  "[help: information-fuel_calc_model]. Dead time and flow must be right for that to hold.")
            if not e.dead:
                p.find("WARN", "injectors change but no --deadtime or --injector-preset: the base list belongs to "
                               "the old injector")
    if e.dead and base is not None and base.numbers("Fuel Injdeadtime BattVPt"):
        volts = base.numbers("Fuel Injdeadtime BattVPt")
        if len(e.dead) >= 2:
            p.set(base, "Fuel Injdeadtime TimePt", [round(interp(v, e.dead), 2) for v in volts],
                  "dead time at the base list's volts, interpolated from the data given")
            low = [v for v in volts if v < e.dead[0][0]]
            if low:
                p.find("NOTE", f"dead time at {', '.join(f'{v:g}' for v in low)} V is held at the {e.dead[0][0]:g} V "
                               "value, shorter than the real one: lean while cranking; give those points")
        else:
            p.find("WARN" if new_injector else "NOTE",
                   f"one dead time ({e.dead[0][1]} ms at 14 V) given; the list vs volts stays the base map's: enter the "
                   "full curve from the injector data in Fuel Injdeadtime")
    if e.preset and base is not None:
        preset_changes(p, e, base)
    elif e.dead and base is not None and base.number("Primary Injectors Deadtime Type", 0) != 0:
        p.set(base, "Primary Injectors Deadtime Type", 0, "dead time from the list just written, not the base's table")
    if e.imp:
        p.set(base, "Fuel Injdrv Use PHDriver", 1 if e.imp == "low" else 0,
              "peak-hold on below 8 ohm, off for high impedance [help: settings-fuel-fuel_inj_general]")
        if e.imp == "low" and any(ecu.startswith(m) for m in HIGH_Z_ONLY):
            p.find("ERROR", f"{ecu} takes high-impedance injectors only; fit about 4.7 ohm series resistors "
                            "[pdf: quickstart p9]")
    if e.fp:
        if not 200 <= e.fp <= 700:
            p.find("ERROR", f"fuel pressure {e.fp / 100:.2f} bar is outside the fixed-value range 2.0-7.0 bar; use a "
                            "flow table or fuel pressure sensor tracking [mtune: ecuSettingsDefinitions.xml]")
        else:
            p.set(base, "Fuel pressureadj", round(e.fp / 100, 1), "base fuel pressure, bar "
                  "[help: settings-fuel-fuel_inj_general]")
        if e.reg == "returnless":
            p.find("NOTE", "returnless: pick 'Fixed value, fixed pressure' (or a fuel pressure sensor) in Fuel pressure "
                           "tracking; its option number is not known, so it is not written [help: settings-fuel-fuel_inj_general]")
    if f["stored"]:
        p.set(base, "Fuel StoichAFR", f["stored"], f"{e.fuel} {f['afr']}, stored x10 [help: settings-fuel-fuel_inj_general]")
    else:
        p.find("NOTE", "flex fuel: set Fuel stoich AFR = flex fuel and the ethanol input in MTune; a failed sensor "
                       "falls back to E85 stoich [help: input_functions-ethanol_sensor]")

    # ---- limits, ignition, sensors
    if e.rev:
        p.set(base, "Revlimit RPM", round(e.rev), "cut starts here; full cut at RPM + control range "
              "[mtune: helpDef.eng.xml]")
        rtype = base.items.get("Revlimit Rpm Type") if base else None
        if rtype == "2":
            p.set(base, "Revlimit Rpm Type", 0, "single value, so Revlimit RPM applies [inferred: help order]")
            p.find("WARN", "the base limited RPM by RevLimit Table; it is switched off (Revlimit Rpm Type 0 [inferred])")
        elif rtype == "1" and (base.number("Revlimit Secondary RPM") or 0) > e.rev:
            p.find("WARN", f"Revlimit Secondary RPM={base.number('Revlimit Secondary RPM'):.0f} from the base is above "
                           f"the {e.rev:.0f} rpm limit and stays live on its input (Revlimit Rpm Type 1 [inferred])")
    sensor_top = e.map_top or (mtu.INTERNAL_MAP.get(ecu) or (None,))[0]
    p.say(f"MAP sensor: {'external' if e.map_top else 'internal'} top "
          + (f"{sensor_top:.0f} kPa abs" if sensor_top else f"unknown for ECU '{ecu or '?'}' (give --ecu or --map-sensor)")
          + f"; peak MAP {e.peak_map:.0f} kPa abs")
    if sensor_top and e.peak_map > sensor_top - SENSOR_MARGIN:
        p.find("ERROR", f"peak MAP {e.peak_map:.0f} kPa is at or above the MAP sensor's usable top {sensor_top:.0f}; "
                        "fit an external sensor on an AIN [pdf: quickstart p7]")
    elif not sensor_top and e.boosted:
        p.find("WARN", f"the range of the built-in MAP sensor of ECU '{ecu or '?'}' is not documented here: check it "
                       "covers the peak MAP; the boost cut is not limited by it")
    if e.boosted:
        cut = min(e.peak_map + BOOST_CUT_MARGIN, sensor_top - SENSOR_MARGIN) if sensor_top else e.peak_map + BOOST_CUT_MARGIN
        if base is not None and base.number("BoostCut Enable", 0) == 0:
            p.set(base, "BoostCut Enable", 1, "boost cut on; 1 is the fuel cut held by 127 base maps [inferred: maps]")
        p.set(base, "BoostCut MAP level", round(cut), f"kPa ABSOLUTE: peak {e.peak_map:.0f} + "
              f"{BOOST_CUT_MARGIN:.0f} [assumed], under the sensor top [mtune: ecuSettingsDefinitions.xml]")
    if e.ign:
        p.set(base, "Ign Method", IGN_METHOD[e.ign], "0/1/2 = distributor/wasted/COP [inferred: maps]")
        if e.ign == "cop" and e.cam is False:
            p.find("WARN", "coil on plug without a cam sensor: see ignition.md section 2 before the first start")
    if e.dwell:
        p.set(base, "Ign Dwelltime", e.dwell, "ms at 14 V [mtune: helpDef.eng.xml]")
    if e.tps:
        p.set(base, "TPS Voltage Closed", e.tps[0], "measured closed [help: settings-inputs-sensors]")
        p.set(base, "TPS Voltage Open", e.tps[1], "measured open [help: settings-inputs-sensors]")
    if base is not None:
        if e.throttle == "ethrottle" and base.number("DBW Enable", 0) != 1:
            p.find("WARN", "e-throttle engine on a cable-throttle base map: set up E-throttle from its own pages")
        if e.throttle in ("cable", "itb") and base.number("DBW Enable", 0) == 1:
            p.find("WARN", "base map has e-throttle on; disable it and free its outputs")
        if ecu and base.info.get("EcuHWType", "").upper() not in ("", ecu):
            p.find("WARN", f"base map saved for {base.info.get('EcuHWType')}, ECU is {ecu}: outputs and inputs the "
                           "ECU lacks stay assigned [maps: EcuHWType]")
        bf = facts_of(base)
        base_boosted = bool(bf["map_top"]) and (bf["map_top"] > 125 or bf["boost_cut"])
        if bf["map_top"] and base_boosted != e.boosted:
            p.find("WARN", f"base map is {'boosted' if base_boosted else 'NA'} (MAP axis to {bf['map_top']:.0f} kPa), "
                           f"engine is {'boosted' if e.boosted else 'NA'}: its spark and VE shape belong to another airpath")
        for n in ("Inhibit Fuel", "Inhibit Ignition", "Ign Enable Lock Angle"):
            if base.number(n, 0) not in (0, None):
                p.find("WARN", f"{n} is on in the base tune")
        review_base(p, base, mt)
        trigger_plan(p, e, base, *trig)
        if base.number("Multiply Lambda", 1) == 0:
            p.find("WARN", "Multiply Lambda is off: VE holds the enrichment, so a richer lambda target adds no fuel; "
                           "richen the WOT and boost VE cells by hand. The numbers below are not real VE "
                           "[help: settings-fuel-fuel_inj_general]")

    # ---- tables
    if base is not None:
        tables(p, e, base, gen_tables)

    # ---- numbers
    if e.cc and e.cyl and flow3:
        numbers(p, e, base, flow3, dead, dead_src, gen_tables)
    return p


def tables(p: Plan, e: Engine, base: ms.Tune, gen: bool):
    f = FUELS[e.fuel]
    stoich = base.number("Fuel StoichAFR")
    # an alcohol (or flex/custom) base map's spark is too far advanced for petrol; flex engines may see petrol
    retard = not gen and stoich is not None and stoich != GASOLINE_STOICH and e.fuel in ("gasoline", "flex")
    if retard:
        p.find("WARN", f"base map fuel is not petrol (Fuel StoichAFR {stoich:g}), engine runs {e.fuel}: spark cut by "
                       f"{alcohol_retard(100):g} deg at 100 kPa, {alcohol_retard(200):g} at 200 kPa, none below 60 [assumed]; "
                       "check knock before any load")
    elif stoich == GASOLINE_STOICH and e.fuel not in ("gasoline", "flex"):
        p.find("NOTE", f"petrol base map, engine runs {e.fuel}: its spark is conservative for this fuel")
    if e.cr and not gen:
        p.find("NOTE", f"compression {e.cr:g}:1 is not stored in a tune; if it is higher than the base engine's, take "
                       "WOT spark off (about 1 deg per point [assumed]) until knock is measured")
    for name, kind in zip(MAIN_TABLES, ("ve", "ign", "lambda")):
        tb = base.table(name)
        nx = rpm_axis(tb.x.values, e.rev, e.idle) if e.rev and tb.x.source == RPM_ID else tb.x.values
        ny = map_axis(tb.y.values, e.peak_map, e.boosted) if tb.y.source == MAP_ID else tb.y.values
        if tb.y.source in TPS_IDS:
            p.find("NOTE", f"{name}: load axis is throttle position, left as it is")
        if gen:
            data = [generated(kind, e, nx, ny, tb.y.source) for _ in tb.z.values]
            how = "generated conservative table [assumed]"
        else:
            data = resample(tb, nx, ny, kind, f)
            how = "base map cells re-interpolated onto the new axes [assumed]"
        richened = 0.0
        for block in data:
            for y, row in zip(ny, block):
                load = load_of(y, tb.y.source)
                for i, v in enumerate(row):
                    if kind == "lambda" and v > lambda_cap(load, f):
                        richened = max(richened, v - lambda_cap(load, f))
                        row[i] = round(lambda_cap(load, f), 3)
                    elif kind == "ign" and retard:
                        row[i] = round(max(min(v, 0.0), v - alcohol_retard(load)), 1)
        if richened:
            p.find("WARN", f"{name}: cells leaner than the first-start limit (lambda {f['wot']} at 100 kPa, richer "
                           f"with boost) were richened by up to {richened:.2f} [assumed]")
        if nx == tb.x.values and ny == tb.y.values and all(
                abs(a - b) < 0.051 for blk, old in zip(data, tb.data) for r, o in zip(blk, old) for a, b in zip(r, o)):
            continue
        if retard and kind == "ign":
            how += "; alcohol spark cut for petrol [assumed]"
        ch = {"name": name, "axis": {}, "table": data if len(data) > 1 else data[0], "reason": how}
        if nx != tb.x.values:
            ch["axis"]["x"] = nx
        if ny != tb.y.values:
            ch["axis"]["y"] = ny
        if not ch["axis"]:
            del ch["axis"]
        p.changes.append(ch)
        p.say(f"{name}: X {nx[0]:g}..{nx[-1]:g} ({len(nx)}), Y {ny[0]:g}..{ny[-1]:g} ({len(ny)}): {how}")


def numbers(p: Plan, e: Engine, base: Optional[ms.Tune], flow3: float, dead: float, dead_src: str, gen: bool = False):
    f = FUELS[e.fuel]
    ve_tb = base.table("VE Table 1") if base and not gen else None
    lam_tb = base.table("Lambda Table 1") if base and not gen else None
    rev = e.rev or (mtu.rev_limit(base) if base else None) or 6500
    # Where the VE figure comes from when not from the base table: say why, not "generated"
    why = ("the generated table [assumed]" if gen else "no base tune" if base is None else
           "estimate [assumed]: base VE is not real VE (Multiply Lambda off)" if base.number("Multiply Lambda", 1) != 1
           else "estimate [assumed]: base VE is on a throttle axis")

    def ve_at(rpm, kpa):
        if ve_tb and ve_tb.y.source == MAP_ID and (base.number("Multiply Lambda", 1) == 1):
            return ve_tb.lookup(rpm, kpa, ve_tb.z.values[0]), "base VE" + (", first Z block" if len(ve_tb.z.values) > 1 else "")
        return generated("ve", e, [rpm, rev], [kpa], MAP_ID)[0][0], why  # rev: scales the table without e.rev

    p.say(f"Dead time at 14 V: {dead:.2f} ms ({dead_src})")
    ve_i, src_i = ve_at(e.idle, e.idle_map)
    o, tot = pulse_ms(e, flow3, ve_i, e.idle_map, 1.0, dead)
    p.say(f"Idle {e.idle:.0f} rpm at {e.idle_map:.0f} kPa, VE {ve_i:.0f} ({src_i}), lambda 1.0: "
          f"{tot:.2f} ms pulse, {o:.2f} ms beyond dead time")
    if o < 1.0:
        p.find("WARN", f"idle opening {o:.2f} ms beyond dead time is in the small-pulse region; fill the pulsewidth "
                       "adder from injector data [help: settings-fuel-fuel_inj_general] [maps: Fuel PW Adder Table]")
    lam_wot = min(lam_tb.lookup(rev, e.peak_map), lambda_cap(e.peak_map, f)) if lam_tb and lam_tb.y.source == MAP_ID \
        else generated("lambda", e, [rev], [e.peak_map], MAP_ID)[0][0]
    ve_w, src_w = ve_at(rev, e.peak_map)
    o, tot = pulse_ms(e, flow3, ve_w, e.peak_map, lam_wot, dead)
    duty = tot / cycle_ms(e, rev)
    p.say(f"Peak: {rev:.0f} rpm at {e.peak_map:.0f} kPa, VE {ve_w:.0f} ({src_w}), lambda {lam_wot:.2f}: "
          f"{tot:.2f} ms, duty {duty * 100:.0f} % (Sequential 720)")
    if duty > 0.95:
        p.find("ERROR", f"injector duty {duty * 100:.0f} % at peak: injectors too small for this airflow")
    elif duty > DUTY_PLAN:
        p.find("WARN", f"injector duty {duty * 100:.0f} % at peak: above {DUTY_PLAN * 100:.0f} % planning limit "
                       "[help: information-fuel_calc_model]")
    need = size_injector(e)
    if need:
        p.say(f"Target {e.power:.0f} hp needs about {need:.0f} cc/min at 3 bar per injector at "
              f"{DUTY_PLAN * 100:.0f} % duty (BSFC {BSFC['boost' if e.boosted else 'na']} lb/hp/h [assumed])")
        if need > flow3:
            p.find("WARN", f"injectors ({flow3:.0f} cc/min at 3 bar) are smaller than the {need:.0f} the target needs")
        vn = ve_needed(e, rev)
        p.say(f"Target {e.power:.0f} hp needs VE about {vn * 100:.0f} % at {rev:.0f} rpm and {e.peak_map:.0f} kPa [assumed]")
        if vn > MAX_VE_NEEDED:
            p.find("WARN", f"target {e.power:.0f} hp needs VE {vn * 100:.0f} % at the rev limit and peak MAP: more boost "
                           "or rpm than given, or the target is too high; injector sizing follows the target")
    if f["rho"] != ECU_DENSITY:
        p.say(f"The ECU converts with {ECU_DENSITY} g/cc unless density correction is on; {e.fuel} is about "
              f"{f['rho']} [assumed], so VE settles about {abs(f['rho'] / ECU_DENSITY - 1) * 100:.0f} % "
              f"{'lower' if f['rho'] > ECU_DENSITY else 'higher'} [help: settings-fuel-fuel_inj_general]")


# --------------------------------------------------------------------------- CLI
def load_facts(a) -> Dict:
    d: Dict = {}
    if a.engine_file:
        try:
            d = json.loads(Path(a.engine_file).read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            raise InputError(f"{a.engine_file}: not a readable JSON file ({err})")
        if not isinstance(d, dict):
            raise InputError(f"{a.engine_file}: expected a JSON object of facts")
    for k in Engine.KEYS:
        v = getattr(a, k, None)
        if v is not None:
            d[k] = v
    return d


def get_base(a, e: Engine, ranked: List[Dict], mt: Optional["mtu.MTune"]) -> Tuple[Optional[ms.Tune], str]:
    spec = a.base
    if spec == "default":
        if not mt:
            raise InputError("--base default needs --mtune DIR")
        t, name = mt.default_tune(e.ecu)
        if t is None:
            raise InputError(f"{mt.root / name}: missing or unreadable")
        return t, str(mt.root / name)
    return load_map(spec or ranked[0]["path"], mt, "--base") if spec or ranked else (None, "")


def report(p: Plan, base_name: str, ranked: List[Dict], out: Optional[str]) -> None:
    if ranked:
        print("Candidate base maps as table donors (score, file; what fits / what differs):")
        for r in ranked:
            print(f"  {r['score']:6.1f}  {r['file']}\n          fits: {', '.join(r['fits']) or '-'}"
                  f"{'; differs: ' + ', '.join(r['differs']) if r['differs'] else ''}")
        print()
    print(f"Base: {base_name or 'none (numbers only; give --base or --mtune for a changes file)'}")
    for line in p.lines:
        print(line)
    if p.findings:
        print("\nChecks:")
        for sev, text in p.findings:
            print(f"  {sev:<5} {text}")
    if p.changes:
        print(f"\nChanges ({len(p.changes)}):")
        for c in p.changes:
            val = "table" if "table" in c else json.dumps(c["value"])
            print(f"  {c['name']:<28} {val:<26} {c['reason']}")
    print("\nSet by hand in MTune:")
    for where, what in BY_HAND:
        print(f"  {where}: {what}")
    print("\nFirst start: write the tune with coils and injectors disconnected (or their supply off), tick Disable "
          "fuel and Disable ignition (Inputs > Trigger/Home inputs) and check Outputs > Output config before "
          "reconnecting them; timing light before any load; see references/base-map.md section 6.")
    if out:
        print(f"\nWrote {out}. Next: maxxecu_tune.py apply BASE {out} -o NEW.MaxxECU-save, then check.")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="MaxxECU first-start base map: rank base maps, size injectors, rescale axes, write a changes "
                    "file for maxxecu_tune.py apply. Pressures need a unit (3bar, 15psi, 250kpa).",
        epilog="Example: maxxecu_basemap.py --engine-file engine.json --mtune 'C:/Program Files (x86)/MaxxECU MTune' "
               "--out changes.json. Exit 0 ok, 1 a check found an error, 2 bad input.")
    ap.add_argument("--engine-file", help="JSON object with the facts below (keys with underscores); flags override it")
    ap.add_argument("--engine", help="engine name words, matched against base map file names (e.g. 'BMW M54')")
    ap.add_argument("--cylinders", type=int)
    ap.add_argument("--displacement", help="total, '1998cc' or '2.0l'")
    ap.add_argument("--firing-order", dest="firing_order", help="1-3-4-2")
    ap.add_argument("--engine-type", dest="engine_type", help="piston4 (default), piston2, rotary")
    ap.add_argument("--rev-limit", dest="rev_limit", type=float, help="rpm")
    ap.add_argument("--idle-rpm", dest="idle_rpm", type=float, help="rpm, default 900")
    ap.add_argument("--idle-map", dest="idle_map", help="idle MAP with unit, default 40kpa [assumed]")
    ap.add_argument("--aspiration", help="na (default), turbo, supercharged")
    ap.add_argument("--max-boost", dest="max_boost", help="peak boost, GAUGE, with unit")
    ap.add_argument("--baro", help="local baro with unit, default 101.3kpa")
    ap.add_argument("--fuel", help=", ".join(FUELS))
    ap.add_argument("--compression", type=float, help="compression ratio: generated spark, and a note on base-map spark")
    ap.add_argument("--injector-flow", dest="injector_flow", help="rated flow per injector, '550cc' or '42lb/hr'")
    ap.add_argument("--injector-pressure", dest="injector_pressure", help="pressure of that rating, default 3bar")
    ap.add_argument("--fuel-pressure", dest="fuel_pressure",
                    help="set pressure with unit: across the injector for a MAP-referenced regulator; rail gauge "
                         "pressure (vs atmosphere) with --regulator returnless. Default: the injector rating pressure")
    ap.add_argument("--regulator", help="referenced (default) or returnless")
    ap.add_argument("--injector-impedance", dest="injector_impedance", help="high, low or ohms")
    ap.add_argument("--injectors-per-cyl", dest="injectors_per_cyl", type=int)
    ap.add_argument("--deadtime", help="ms at 14 V, or volts:ms pairs '8:2.6,10:1.8,14:1.0'")
    ap.add_argument("--injector-preset", dest="injector_preset", metavar="NUMBER|WORDS",
                    help="injector file in the --mtune predef folder (10196 or 'ID1050X'): flow, dead time, drive "
                         "currents; flags given explicitly win")
    ap.add_argument("--target-power", dest="target_power", help="'300hp' or '220kw' at the crank")
    ap.add_argument("--trigger", help="crank wheel as teeth-missing, e.g. 60-2, or a word for ranking")
    ap.add_argument("--trigger-id", dest="trigger_id", type=int,
                    help="`Trigger Wheeltype` number of the decoder (1 = missing tooth [inferred]); see trigger.md")
    ap.add_argument("--trigger-from", dest="trigger_from", metavar="MAP",
                    help="copy the trigger, HOME and cam position settings (Trigger*, Home*, Trig voltage*, CamPos*) "
                         "from this base map: a path, or words of a file name in --mtune BaseMaps")
    ap.add_argument("--cam", help="cam/HOME sensor fitted: yes or no")
    ap.add_argument("--ignition", help="cop, wasted or distributor")
    ap.add_argument("--dwell", type=float, help="ms at 14 V")
    ap.add_argument("--throttle", help="cable, ethrottle or itb")
    ap.add_argument("--map-sensor", dest="map_sensor", help="'internal' (default) or the external top, e.g. 4bar")
    ap.add_argument("--tps-closed", dest="tps_closed", type=float, help="V")
    ap.add_argument("--tps-open", dest="tps_open", type=float, help="V")
    ap.add_argument("--ecu", help="MINI, STREET, SPORT, RACE, PRO, 'GEN2 RACE', ... (default: from the base tune)")
    ap.add_argument("--base", help="the tune to start from: a path (a base map or the user's tune), words of a file "
                                   "name in --mtune BaseMaps, or 'default' (needs --mtune)")
    ap.add_argument("--mtune", help="MTune program folder: ranks its BaseMaps; the best one is the base if --base is absent")
    ap.add_argument("--top", type=int, default=5, help="candidates to list, default 5")
    ap.add_argument("--generate-tables", action="store_true",
                    help="replace VE, spark and lambda with conservative generated tables [assumed]")
    ap.add_argument("--out", help="write the changes JSON here (a new file; never overwritten)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    return ap


def load_map(spec: str, mt: Optional["mtu.MTune"], what: str) -> Tuple[ms.Tune, str]:
    """A tune by path, or by words of a base map file name in the MTune folder."""
    path = Path(spec)
    if not path.is_file():
        words = spec.lower().split()
        hits = [m for m in mt.basemaps() if all(w in m.stem.lower() for w in words)] if mt else []
        if len(hits) != 1:
            raise InputError(f"{what} '{spec}': not a file, and {len(hits)} base map names match"
                             + (f" ({'; '.join(m.stem for m in hits[:6])})" if hits else "")
                             + ("" if mt else " (give --mtune to search by name)"))
        path = hits[0]
    try:
        t = ms.load(path)
    except ms.SaveError as err:
        raise InputError(str(err))
    if not has_main_tables(t):
        raise InputError(f"{path}: a partial file; give a full tune as {what}")
    return t, str(path)


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        try:
            e = Engine(load_facts(a))
        except (ValueError, TypeError) as err:
            raise InputError(f"bad engine fact: {err}") from None
        ranked, mt = [], None
        if a.mtune:
            if not (Path(a.mtune) / "BaseMaps").is_dir() and a.base != "default":
                raise InputError(f"--mtune {a.mtune}: no BaseMaps folder; give the MTune program folder")
            mt = mtu.MTune(Path(a.mtune))
            if (Path(a.mtune) / "BaseMaps").is_dir():
                ranked = rank(e, mt)
        if e.preset_spec:
            if mt is None:
                raise InputError("--injector-preset needs --mtune DIR (the presets are in its predef folder)")
            preset_facts(e, find_preset(mt, e.preset_spec))
        src, src_name = load_map(e.trigger_from, mt, "--trigger-from") if e.trigger_from else (None, "")
        base, base_name = get_base(a, e, ranked, mt)
        if a.out and base is None:
            raise InputError("--out needs a base tune (--base or --mtune)")
        if (e.rev is None or e.cc is None or e.cyl is None) and base is None:
            raise InputError("give --cylinders, --displacement and --rev-limit, or a --base tune")
        if base is not None:
            e.cyl = e.cyl or int(base.number("Engine Cylcount") or 4)
            e.cc = e.cc or base.number("Engine Volume")
        p = build(e, base, a.generate_tables, mt, (src, src_name, trigger_matches(e, ranked)))
        if a.out:
            doc = {"title": f"base map for {e.name or 'engine'} from {Path(base_name).name}", "changes": p.changes}
            with open(a.out, "x", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=1)
    except InputError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    except FileExistsError:
        print(f"error: {a.out}: exists; give a new file name", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"error: {a.out}: {err.strerror or err}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"base": base_name, "candidates": ranked[:a.top], "lines": p.lines,
                          "findings": [{"severity": s, "text": t} for s, t in p.findings],
                          "changes": p.changes}, indent=1))
    else:
        report(p, base_name, ranked[:a.top], a.out)
    return 1 if any(s == "ERROR" for s, _ in p.findings) else 0


if __name__ == "__main__":
    sys.exit(main())
