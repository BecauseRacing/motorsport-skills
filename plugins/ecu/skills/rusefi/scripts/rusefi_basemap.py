#!/usr/bin/env python3
"""Deterministic first-start base map calculator for rusEFI.

Takes engine facts (flags or a JSON file) and prints, for an AI or a tuner to read:
  * injector sizing and duty cycle at peak, from target power and from the airflow model
  * airmass, fuel mass, pulse width and duty at chosen points, using the firmware's own
    speed-density and injector formulas
  * a MAP sensor range check and the RPM / load axes
  * a starting VE table, lambda target table and spark table, cranking fuel and priming values
  * a "required fuel" style sanity number
and can write a changes file for `rusefi_tune.py apply`.

Every rule of thumb is printed with the tag [assumed]. Firmware formulas carry [fw: path:line]
(paths under firmware/ at rusEFI commit 57e686f). The numbers are only for a first start and
light-load tuning: spark errs retarded and lambda errs rich. Knock detection (ears, audio
knock gear or a configured knock sensor) is needed before any load or boost tuning.

Python 3.9+, standard library only. Reads files, never talks to an ECU.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rusefi_msq  # noqa: E402  shared parser, ships with this script
from rusefi_msq import FileError, KPA_TO_PSI, LAMBDA_TABLE_STOICH  # noqa: E402

# --------------------------------------------------------------------------- firmware constants
AIR_R = 0.28705            # J/(g K)             [fw: controllers/algo/airmass/speed_density_base.cpp:20]
FW_FUEL_DENSITY = 0.72     # g/cc, cc/min -> g/s [fw: controllers/algo/fuel/fuel_computer.h:39]
STD_ATM = 101.325          # kPa                 [fw: controllers/sensors/impl/map.h:23]
STD_IAT = 20.0             # C                   [fw: controllers/algo/fuel_math.h:14]
C_K = 273.15               # [fw: controllers/algo/fuel_math.h:13]
ALPHAN_K = 273.0           # alpha-N adds 273, not 273.15 [fw: controllers/algo/airmass/alphan_airmass.cpp:23]
LAMBDA_STEP = 1.0 / 147    # lambdaTable raw step (U08, scale 1/147) [ini: lambdaTable]
FW_PRIME_MG = [755, 605, 265, 140, 75, 50, 45, 40]   # [fw: controllers/algo/defaults/default_fuel.cpp:353]
FW_LAMBDA_LOAD = [30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 150, 175, 200, 225, 250]
FW_LAMBDA_ROW = [1, 1, 1, 1, 1, .95, .92, .90, .89, .88, .86, .84, .80, .77, .75, .73]
# ^ default lambda by load [fw: controllers/algo/engine_configuration_defaults.h:108-114]

# MAP sensor presets and the usable-top rule live in rusefi_msq (one table for all scripts).
MAP_SENSORS = rusefi_msq.MAP_SENSORS
MAP_ERROR_HIGH_DEFAULT = 410  # mapErrorDetectionTooHigh [fw: controllers/algo/engine_configuration.cpp:631]

# Fuel facts. Only gasoline 14.7 and E100 9.0 are firmware defaults; the rest is [assumed].
# bsfc: multiplier on gasoline BSFC; spark: extra WOT advance; wot / boost_floor: lambda targets.
FUELS = {
    "gasoline": dict(stoich=14.7, rho=0.74, bsfc=1.00, spark=0.0, boost_floor=0.76, wot=0.86),
    "e85":      dict(stoich=9.8, rho=0.78, bsfc=1.35, spark=3.0, boost_floor=0.78, wot=0.86),
    "e100":     dict(stoich=9.0, rho=0.79, bsfc=1.55, spark=3.0, boost_floor=0.78, wot=0.86),
    "methanol": dict(stoich=6.4, rho=0.79, bsfc=2.10, spark=3.0, boost_floor=0.72, wot=0.80),
    "flex":     dict(stoich=9.8, rho=0.78, bsfc=1.35, spark=0.0, boost_floor=0.76, wot=0.86),
}

# Cam character, all [assumed]: VE vs RPM shape (fraction of rev limit -> fraction of peak VE),
# peak VE %, idle MAP kPa, low-MAP dilution, peak torque as fraction of rev limit.
CAMS = {
    "stock": dict(peak=88.0, shape=[(0.0, 0.62), (0.12, 0.72), (0.35, 0.92), (0.62, 1.0), (0.85, 0.97), (1.0, 0.92)],
                  idle_map=35.0, dilution=0.35, torque_frac=0.62),
    "mild":  dict(peak=92.0, shape=[(0.0, 0.55), (0.12, 0.66), (0.40, 0.90), (0.70, 1.0), (1.0, 0.95)],
                  idle_map=45.0, dilution=0.42, torque_frac=0.70),
    "wild":  dict(peak=98.0, shape=[(0.0, 0.45), (0.12, 0.55), (0.45, 0.85), (0.75, 1.0), (1.0, 0.97)],
                  idle_map=55.0, dilution=0.50, torque_frac=0.75),
}

# Settings this script writes: name -> (rows, cols, lo, hi, digits) as in rusefi_uaefi.ini.
# Pressures are in kPa (the metric display unit); build() converts them for imperial tunes.
SPEC = {
    "veTable": (16, 16, 0, 999, 1),
    "veRpmBins": (16, 1, 0, 18000, 0),
    "veLoadBins": (16, 1, 0, 650, 0),
    "lambdaTable": (16, 16, 0, 25, 2),
    "lambdaRpmBins": (16, 1, 0, 18000, 0),
    "lambdaLoadBins": (16, 1, 0, 650, 0),
    "ignitionTable": (16, 16, -20, 90, 1),
    "ignitionRpmBins": (16, 1, 0, 18000, 0),
    "ignitionLoadBins": (16, 1, 0, 650, 0),
    "crankingCycleBaseFuel": (4, 8, 0, 500, 1),
    "primeValues": (8, 1, 0, 1250, 0),
    "displacement": (None, None, 0, 65, 3),
    "rpmHardLimit": (None, None, 0, 20000, 0),
    "injector_flow": (None, None, 0, 99999, 2),
    "fuelReferencePressure": (None, None, 0, 700000, 1),
    "stoichRatioPrimary": (None, None, 5, 25, 1),
    "mapLowValueVoltage": (None, None, 0, 10, 2),
    "mapHighValueVoltage": (None, None, 0, 10, 2),
    "map_sensor_lowValue": (None, None, -400, 800, 2),
    "map_sensor_highValue": (None, None, -400, 800, 2),
    "boostCutPressure": (None, None, 0, 650, 0),
}
BOOST_CUT_MARGIN = 20.0     # kPa above peak MAP [assumed]
SENSOR_TOP_MARGIN = 10.0    # kPa below the usable sensor top [assumed]

# Settings this script never writes, for the "set by hand" list (see references/base-map.md).
BY_HAND = [
    ("firingOrder", "firing order"),
    ("trigger_type", "trigger wheel, cam input and vvtMode1; then globalTriggerAngleOffset with a timing light"),
    ("injectionPins1..12, ignitionPins1..12", "output pins for this board"),
    ("ignitionMode", "coil layout (default Single Coil)"),
    ("sparkDwellValues", "coil dwell"),
    ("injector_battLagCorrTable", "dead time vs battery voltage from the injector data sheet"),
    ("clt_*, iat_*, tpsMin/tpsMax", "CLT, IAT and TPS calibration"),
    ("enableAemXSeries / afr_type", "wideband input"),
    ("idleMode, cltIdleCorrTable", "idle valve and open-loop position"),
    ("minOilPressureAfterStart, enableOilPressureProtect", "oil pressure protection"),
    ("enableSoftwareKnock, cylinderBore", "knock detection, before any load tuning"),
]


class InputError(Exception):
    """One-line user-facing error."""


# --------------------------------------------------------------------------- helpers
def interp(x: float, pts: List[Tuple[float, float]]) -> float:
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 != x0 else y1
    return pts[-1][1]


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def rnd(v: float, step: float) -> float:
    return round(round(v / step) * step, 6)


UNITS = {
    "pressure": {"kpa": 1.0, "bar": 100.0, "psi": 6.89476},
    "power": {"kw": 1.0, "hp": 0.7457, "ps": 0.7355},
    "flow": {"cc": 1.0, "cc/min": 1.0, "ccm": 1.0, "lb/hr": 10.5, "lb/h": 10.5, "lbhr": 10.5, "lb": 10.5},
}


def parse_quantity(text, default_unit: Optional[str], kind: str, key: str = "") -> float:
    """'1bar' '15psi' '100kpa' -> kPa; '200hp' '150kw' -> kW; '42lb/hr' '440cc' -> cc/min.
    default_unit None: a unit is required (pressures), because 1.2 could be bar or kPa."""
    flag = f"--{key.replace('_', '-')} " if key else ""
    if isinstance(text, bool):
        raise InputError(f"{flag}cannot read {kind} value '{text}'")
    if isinstance(text, (int, float)):
        if default_unit is None:
            raise InputError(f"{flag}'{text}' has no unit; write it with one, e.g. "
                             f"{text}kpa, {text}bar or {text}psi")
        return float(text) * UNITS[kind][default_unit]
    s = str(text).strip().lower().replace(" ", "")
    i = len(s)
    while i > 0 and not (s[i - 1].isdigit() or s[i - 1] == "."):
        i -= 1
    try:
        num = float(s[:i])
    except ValueError:
        raise InputError(f"cannot read {kind} value '{text}'")
    unit = s[i:] or default_unit
    if unit is None:
        raise InputError(f"{flag}'{text}' has no unit; write it with one, e.g. "
                         f"{num:g}kpa, {num:g}bar or {num:g}psi")
    if unit not in UNITS[kind]:
        raise InputError(f"{flag}unknown {kind} unit '{unit}' in '{text}' (use one of {', '.join(UNITS[kind])})")
    return num * UNITS[kind][unit]


def check_range(key: str, raw, value: float, lo: float, hi: float, unit: str, why: str = "") -> float:
    """Plausibility check; the message says what was understood."""
    if not lo <= value <= hi:
        raise InputError(f"--{key.replace('_', '-')} '{raw}' was read as {value:g} {unit}; expected "
                         f"{lo:g}..{hi:g} {unit}{' (' + why + ')' if why else ''}")
    return value


# --------------------------------------------------------------------------- engine model
class Engine:
    FIELDS = ["cylinders", "displacement", "rev_limit", "compression", "aspiration", "max_boost",
              "fuel", "injector_flow", "injector_pressure", "fuel_pressure", "regulator", "injector_count",
              "cam", "intake", "target_power", "idle_rpm", "engine", "baro", "iat", "map_sensor",
              "injection", "deadtime", "load", "mixture_units"]

    def __init__(self, d: Dict):
        self.notes: List[str] = []
        g = d.get

        def need(key):
            if g(key) in (None, ""):
                raise InputError(f"missing --{key.replace('_', '-')} (required)")
            return g(key)

        def num(key, value, cast=float):
            try:
                return cast(value)
            except (TypeError, ValueError):
                raise InputError(f"--{key.replace('_', '-')} must be a number, got '{value}'")

        def choice(key, default, options):
            v = str(g(key) or default).lower()
            if v not in options:
                raise InputError(f"--{key.replace('_', '-')} must be one of {', '.join(options)}")
            return v

        self.engine = choice("engine", "piston", ("piston", "rotary"))
        self.cyl = num("cylinders", need("cylinders"), int)
        if not 1 <= self.cyl <= 12:
            raise InputError("--cylinders must be 1..12 (rusEFI limit; rotary: number of rotors)")
        self.disp = num("displacement", need("displacement"))
        if not 0 < self.disp <= 65:
            raise InputError("--displacement is in litres, 0..65")
        check_range("displacement", g("displacement"), self.disp / self.cyl, 0.05, 2.5, "L per cylinder",
                    "total litres divided by cylinders")
        self.rev = num("rev_limit", need("rev_limit"))
        check_range("rev_limit", g("rev_limit"), self.rev, 1500, 15000, "rpm")
        self.cr = num("compression", need("compression"))
        check_range("compression", g("compression"), self.cr, 6, 18, ":1")
        self.asp = choice("aspiration", "na", ("na", "turbo", "supercharger"))
        self.boosted = self.asp != "na"
        if self.boosted and g("max_boost") in (None, ""):
            raise InputError("--max-boost is required for a boosted engine (gauge, e.g. 1bar, 15psi, 100kpa)")
        if not self.boosted and g("max_boost") not in (None, ""):
            raise InputError("--max-boost given but --aspiration is na")
        self.boost = 0.0
        if self.boosted:
            self.boost = check_range("max_boost", g("max_boost"),
                                     parse_quantity(g("max_boost"), None, "pressure", "max_boost"),
                                     5, 500, "kPa gauge")
        self.fuel = choice("fuel", "gasoline", tuple(FUELS))
        self.f = FUELS[self.fuel]
        if self.fuel == "flex":
            self.notes.append("[assumed] flex: injectors, VE and cranking sized for E85 (stoich 9.8)")
        if self.fuel == "methanol":
            self.notes.append("[assumed] methanol: needs about 2x gasoline fuel flow; check injector and pump "
                              "material compatibility; cold start is hard; treat every number as a rough guess")
        self.inj_rated = check_range("injector_flow", g("injector_flow"),
                                     parse_quantity(need("injector_flow"), "cc", "flow", "injector_flow"),
                                     50, 5000, "cc/min", "port injection; GDI is out of scope")
        self.inj_p_rated = check_range("injector_pressure", g("injector_pressure") or "300kpa", parse_quantity(
            g("injector_pressure") or "300kpa", None, "pressure", "injector_pressure"), 50, 1000, "kPa gauge",
            "port injection; GDI is out of scope")
        if g("injector_pressure") is None:
            self.notes.append("[assumed] injector flow rated at 300 kPa (3 bar) gauge; give --injector-pressure")
        self.fuel_p = self.inj_p_rated
        if g("fuel_pressure") is not None:
            self.fuel_p = check_range("fuel_pressure", g("fuel_pressure"), parse_quantity(
                g("fuel_pressure"), None, "pressure", "fuel_pressure"), 50, 1000, "kPa gauge",
                "port injection; GDI is out of scope")
        if g("fuel_pressure") is None:
            self.notes.append("[assumed] running fuel pressure equals the rating pressure; give --fuel-pressure")
        self.regulator = choice("regulator", "referenced", ("referenced", "fixed"))
        self.n_inj = num("injector_count", g("injector_count") or self.cyl, int)
        if self.n_inj < 1:
            raise InputError("--injector-count must be at least 1")
        self.cam = choice("cam", "stock", tuple(CAMS))
        self.intake = choice("intake", "plenum", ("plenum", "itb"))
        self.load = choice("load", "map", ("map", "tps"))
        if self.load == "tps" and self.boosted:
            raise InputError("--load tps (alpha-N) is not handled here for boosted engines; use map")
        self.power_kw = None
        if g("target_power"):
            self.power_kw = check_range("target_power", g("target_power"), parse_quantity(
                g("target_power"), "hp", "power", "target_power"), 5, 3000, "kW")
        default_idle = 1000.0 if self.cam == "wild" or self.intake == "itb" else 850.0
        self.idle = num("idle_rpm", g("idle_rpm") or default_idle)
        if g("idle_rpm") is None:
            self.notes.append(f"[assumed] warm idle {self.idle:.0f} rpm; give --idle-rpm")
        if not 400 <= self.idle < self.rev / 2:
            raise InputError("--idle-rpm must be 400 rpm or more and below half the rev limit")
        self.baro = STD_ATM
        if g("baro") is not None:
            self.baro = check_range("baro", g("baro"), parse_quantity(g("baro"), None, "pressure", "baro"),
                                    50, 110, "kPa absolute")
        self.iat = num("iat", g("iat") if g("iat") is not None else 30)
        check_range("iat", self.iat, self.iat, -40, 80, "C")
        self.map_sensor = g("map_sensor")
        self.injection = choice("injection", "sequential", ("sequential", "batch", "simultaneous"))
        self.deadtime = num("deadtime", g("deadtime")) if g("deadtime") is not None else 1.0
        check_range("deadtime", g("deadtime") or 1.0, self.deadtime, 0.1, 5, "ms")
        if g("deadtime") is None:
            self.notes.append("[assumed] injector dead time 1.0 ms at 14 V; enter the data-sheet table in "
                              "injector_battLagCorrTable")
        self.mixture_units = choice("mixture_units", "", ("lambda", "afr")) if g("mixture_units") else None
        self.max_map = self.baro + self.boost
        self.vcyl = self.disp / self.cyl
        self.two_stroke = self.engine == "rotary"
        if self.engine == "rotary":
            self.notes.append("[assumed] rotary: one 'cylinder' per rotor and Two Stroke, so each rotor fires once "
                              "per crank turn, as the firmware rotary preset does [fw: config/engines/custom_engine.cpp:426-431]")
        # injector flow at the running pressure: orifice law, flow ~ sqrt(pressure drop) [assumed]
        self.inj_flow = self.inj_rated * math.sqrt(self.fuel_p / self.inj_p_rated)

    def airmass_g(self, ve_pct: float, map_kpa: float, t_c: float) -> float:
        """Cylinder air mass [fw: controllers/algo/airmass/speed_density_base.cpp:22-28]."""
        return (ve_pct / 100.0) * map_kpa * self.vcyl / (AIR_R * (t_c + C_K))

    def standard_charge_g(self) -> float:
        """100 % VE charge at 101.325 kPa, 20 C [fw: controllers/algo/fuel_math.cpp:507-515]."""
        return self.vcyl * STD_ATM / (AIR_R * (STD_IAT + C_K))

    def cycle_ms(self, rpm: float) -> float:
        return (60000.0 if self.two_stroke else 120000.0) / rpm

    def pulses_per_cycle(self) -> int:
        """[fw: controllers/algo/fuel_math.cpp:256-274]"""
        return {"sequential": 1, "batch": 2 if self.cyl > 1 else 1, "simultaneous": self.cyl}[self.injection]

    def mode_multiplier(self) -> float:
        """Share of the cylinder's fuel in one pulse [fw: controllers/algo/fuel_math.cpp:276-302]."""
        return {"sequential": 1.0, "batch": 0.5 if self.cyl > 1 else 1.0, "simultaneous": 1.0 / self.cyl}[self.injection]

    def dp_kpa(self, map_kpa: float) -> float:
        """Pressure drop across the injector."""
        return self.fuel_p if self.regulator == "referenced" else self.fuel_p + self.baro - map_kpa

    def flow_gps(self, rho: float, map_kpa: float) -> float:
        """One injector in g/s. Referenced regulator: constant drop. Fixed rail: drop falls with MAP
        [fw: controllers/algo/fuel/injector_model.cpp:118-123,186-190]."""
        return self.inj_flow * rho / 60.0 * self.dp_ratio(map_kpa)

    def dp_ratio(self, map_kpa: float) -> float:
        """Flow at this MAP relative to flow at the nominal fuel pressure."""
        return math.sqrt(max(self.dp_kpa(map_kpa), 1.0) / self.fuel_p)

    def tcharge(self, rpm: float, tps: float, clt: float = 90.0) -> float:
        """Firmware default RPM+TPS charge temperature [fw: controllers/math/speed_density.cpp:24-35,98;
        controllers/algo/defaults/default_fuel.cpp:412-415]."""
        k_max = interp(tps, [(0, 0.25), (100, 0.9)])
        k = interp(rpm, [(500, 0.25), (8000, k_max)])
        return clt + (self.iat - clt) * k


def load_engine(args) -> Engine:
    d: Dict = {}
    if args.engine_file:
        try:
            with open(args.engine_file, encoding="utf-8") as fh:
                d = json.load(fh)
        except OSError as e:
            raise InputError(f"{args.engine_file}: cannot read ({e.strerror})")
        except ValueError as e:
            raise InputError(f"{args.engine_file}: not valid JSON ({e})")
        if not isinstance(d, dict):
            raise InputError(f"{args.engine_file}: expected a JSON object")
        unknown = [k for k in d if k not in Engine.FIELDS]
        if unknown:
            raise InputError(f"{args.engine_file}: unknown keys {', '.join(unknown)}")
    for k in Engine.FIELDS:
        v = getattr(args, k, None)
        if v is not None:
            d[k] = v
    return Engine(d)


# --------------------------------------------------------------------------- target tune
LOAD_SETTINGS = ("fuelAlgorithm", "veOverrideMode", "afrOverrideMode", "ignOverrideMode")


class Target:
    """Shapes and display units of the tune the changes are meant for."""

    def __init__(self, msq_path: Optional[str], ini_path: Optional[str], eng: Engine):
        self.shapes = {k: (v[0], v[1]) for k, v in SPEC.items()}
        self.limits = {k: (v[2], v[3]) for k, v in SPEC.items()}
        self.digits = {k: v[4] for k, v in SPEC.items()}
        self.source = "built-in 16x16 shapes from rusefi_uaefi.ini"
        self.metric = True
        self.mixture: Optional[str] = None      # "lambda" or "afr"
        self.mass_flow = False
        self.map_sensor_label: Optional[str] = None
        self.map_error_high: Optional[float] = None
        self.load_settings: Dict[str, str] = {}   # fuelAlgorithm and the axis overrides in the tune
        if ini_path:
            ini = rusefi_msq.load_ini(ini_path)
            for name in SPEC:
                c = ini.constants.get(name)
                if c is not None and c.shape:
                    self.shapes[name] = c.shape_rc()
            self.source = f"shapes from {os.path.basename(ini_path)}"
        if msq_path:
            t = rusefi_msq.load_msq(msq_path)
            for name in SPEC:
                c = t.constants.get(name)
                if c is not None and c.rows:
                    self.shapes[name] = (c.rows, c.cols or 1)
            self.source = f"shapes and units from {os.path.basename(msq_path)}"
            self.metric = not rusefi_msq.is_imperial(t)
            if t.get("useLambdaOnInterface") is not None:
                self.mixture = "afr" if rusefi_msq.is_afr(t) else "lambda"
            for name in LOAD_SETTINGS:
                v = t.str(name)
                if v is not None:
                    self.load_settings[name] = v.strip('"')
            self.mass_flow = "gram" in (t.str("injectorFlowAsMassFlow") or "")
            self.map_sensor_label = (t.str("map_sensor_type") or "").strip('"') or None
            self.map_error_high = t.num("mapErrorDetectionTooHigh")
            if self.map_error_high is not None and not self.metric:
                self.map_error_high /= KPA_TO_PSI
        if eng.mixture_units:
            if self.mixture and eng.mixture_units != self.mixture:
                raise InputError(f"--mixture-units {eng.mixture_units} disagrees with the tune "
                                 f"(useLambdaOnInterface shows {self.mixture})")
            self.mixture = eng.mixture_units


# --------------------------------------------------------------------------- axes and tables
def rpm_axis(eng: Engine, n: int) -> List[float]:
    """[assumed] first bin 250 below idle, second at idle, linear to the rev limit, rounded to 50."""
    lo = max(400.0, rnd(eng.idle - 250, 50))
    top = math.ceil(eng.rev / 100.0) * 100
    if n < 3:
        return [lo, top][:n]
    out = [lo, rnd(eng.idle, 50)]
    for i in range(1, n - 2):
        out.append(rnd(out[1] + (top - out[1]) * i / (n - 2), 50))
    out.append(top)
    for i in range(1, n):
        if out[i] <= out[i - 1]:
            out[i] = out[i - 1] + 50
    return out


def map_axis(eng: Engine, n: int) -> List[float]:
    """[assumed] 20 kPa (decel) or 30 kPa (ITB) up to max MAP; boosted: half the bins in vacuum."""
    lo = 30.0 if eng.intake == "itb" else 20.0
    if not eng.boosted:
        top = max(100.0, float(math.ceil(eng.baro + 3)))
        out = [float(round(lo + (top - lo) * i / (n - 1))) for i in range(n)]
    else:
        top = float(math.ceil((eng.max_map + 10) / 10.0) * 10)
        n_vac = max(2, n // 2)
        vac = [lo + (100 - lo) * i / (n_vac - 1) for i in range(n_vac)]
        rest = n - n_vac
        out = [float(round(v)) for v in vac + [100 + (top - 100) * (i + 1) / rest for i in range(rest)]]
    for i in range(1, n):
        if out[i] <= out[i - 1]:
            out[i] = out[i - 1] + 1
    return out


def tps_axis(n: int) -> List[float]:
    if n == 16:
        return [0.0, 2, 4, 6, 8, 10, 13, 16, 20, 25, 30, 40, 50, 65, 80, 100]
    return [float(round(100 * (i / (n - 1)) ** 1.6)) for i in range(n)]


def tps_to_map(eng: Engine, rpm: float, tps: float) -> float:
    """[assumed] ITB: manifold-equivalent pressure rises fast with throttle, slower at high rpm."""
    tau = 3.0 + 12.0 * clamp(rpm / eng.rev, 0, 1)
    return eng.baro * (1 - 0.70 * math.exp(-tps / tau))


def ve_value(eng: Engine, rpm: float, map_kpa: float) -> float:
    cam = CAMS[eng.cam]
    fr = interp(rpm / eng.rev, cam["shape"])
    fm = 1 - cam["dilution"] * (1 - clamp(map_kpa, 0, 100) / 100.0)
    return clamp(cam["peak"] * fr * fm * 1.04, 15, 130)   # +4 % rich bias [assumed]


def lambda_value(eng: Engine, rpm: float, map_kpa: float) -> float:
    f = eng.f
    if map_kpa <= 70:
        lam = 1.0
    elif map_kpa <= 100:
        lam = interp(map_kpa, [(70, 1.0), (95, f["wot"])])
    else:
        lam = max(f["boost_floor"], f["wot"] - 0.10 * (map_kpa - 100) / 100.0)
    if eng.cam == "wild" and rpm <= eng.idle + 400 and map_kpa <= 70:
        lam = min(lam, 0.95)        # [assumed] big cam idle runs better slightly rich
    # never leaner than the firmware default row at the same load
    return min(lam, interp(map_kpa, list(zip(FW_LAMBDA_LOAD, FW_LAMBDA_ROW))))


def wot_advance(eng: Engine) -> float:
    base = clamp(28 - 2.0 * (eng.cr - 9.5), 16, 30)    # [assumed] 91-95 RON pump fuel
    base += eng.f["spark"] - 2.0                         # fuel bonus, first-start margin [assumed]
    if eng.boosted:
        base -= 2.0
    if eng.engine == "rotary":
        base = min(base, 18.0)
    return base


def spark_value(eng: Engine, rpm: float, map_kpa: float, adv_max: float) -> float:
    """Firmware table generator shape [fw: controllers/algo/defaults/default_ignition.cpp:58-79],
    plus boost retard, which the firmware generator lacks (it clamps MAP at 100)."""
    m = min(map_kpa, 100.0)
    if rpm < 600:
        a = 10.0
    elif rpm >= 3000:
        a = adv_max
    else:
        a = interp(rpm, [(600, 10.0), (3000, adv_max)])
    a += 0.1 * (100 - m) * (1 if rpm >= 3000 else rpm / 3000.0)
    if map_kpa > 100:
        a = max(a - 0.15 * (map_kpa - 100), 5.0)        # [assumed] about 1 deg per psi, floor 5
    return clamp(rnd(a, 0.5), -20, 60)


# --------------------------------------------------------------------------- calculations
def operating_points(eng: Engine, extra: List[Tuple[float, float]]):
    cam = CAMS[eng.cam]
    idle_map = 70.0 if eng.intake == "itb" else cam["idle_map"]
    pts = [("idle", eng.idle, idle_map, 0.0),
           ("cruise", 2500.0, 75.0 if eng.intake == "itb" else 50.0, 15.0),
           ("peak torque WOT", rnd(eng.rev * cam["torque_frac"], 100), eng.max_map, 100.0),
           ("rev limit WOT", eng.rev, eng.max_map, 100.0)]
    for rpm, kpa in extra:
        pts.append((f"{rpm:.0f}@{kpa:.0f}", rpm, kpa, 100.0 if kpa >= 0.95 * eng.baro else 30.0))
    return pts


def point_rows(eng: Engine, pts):
    rows = []
    for label, rpm, kpa, tps in pts:
        ve = ve_value(eng, rpm, kpa)
        lam = lambda_value(eng, rpm, kpa)
        tc = eng.tcharge(rpm, tps)
        air = eng.airmass_g(ve, kpa, tc)
        fuel_g = air / (lam * eng.f["stoich"])
        per_pulse = fuel_g / (eng.n_inj / eng.cyl) * eng.mode_multiplier()
        fw_ms = per_pulse / eng.flow_gps(FW_FUEL_DENSITY, kpa) * 1000 + eng.deadtime
        real_ms = per_pulse / eng.flow_gps(eng.f["rho"], kpa) * 1000 + eng.deadtime
        duty = real_ms * eng.pulses_per_cycle() / eng.cycle_ms(rpm) * 100
        rows.append(dict(point=label, rpm=rpm, map_kpa=round(kpa, 1), tps=tps, ve=round(ve, 1),
                         lambda_=round(lam, 3), tcharge_c=round(tc, 1), airmass_mg=round(air * 1000, 1),
                         fuel_mg=round(fuel_g * 1000, 2), pw_fw_ms=round(fw_ms, 2),
                         pw_real_ms=round(real_ms, 2), duty_pct=round(duty, 1), dp_kpa=round(eng.dp_kpa(kpa), 1)))
    return rows


def injector_sizing(eng: Engine):
    if not eng.power_kw:
        return {}
    rho = eng.f["rho"]
    bsfc = (365.0 if eng.boosted else 304.0) * eng.f["bsfc"]   # g/kWh = 0.60 / 0.50 lb/hp/h [wiki: Injectors]
    fuel_gps = eng.power_kw * bsfc / 3600.0
    # 85 % duty planning figure [wiki: Injectors]. The size is quoted at the nominal fuel pressure,
    # so it grows with the smaller drop a fixed-rail regulator gives at peak MAP.
    need_cc = fuel_gps / eng.n_inj / rho * 60.0 / 0.85 / eng.dp_ratio(eng.max_map)
    duty = fuel_gps / eng.n_inj / eng.flow_gps(rho, eng.max_map) * 100
    return {"power": dict(target_kw=round(eng.power_kw, 1), bsfc_g_kwh=round(bsfc), fuel_g_s=round(fuel_gps, 2),
                          needed_cc_min_at_fuel_pressure=round(need_cc), duty_at_target_pct=round(duty, 1))}


def resolve_map_sensor(label: Optional[str]) -> Optional[Dict]:
    """None when unknown or the tune's own Custom calibration; else the two points and usable top."""
    if not label or label == "Custom":
        return None
    custom = label.startswith("custom:")
    if custom:
        try:
            v1, p1, v2, p2 = (float(x) for x in label.split(":")[1:5])
        except ValueError:
            raise InputError("--map-sensor custom:V1:KPA1:V2:KPA2, e.g. custom:0.5:20:4.5:300")
        if v1 == v2:
            raise InputError("--map-sensor custom: the two voltages must differ")
    elif label in rusefi_msq.MAP_SENSOR_UNKNOWN:
        return None
    elif label in MAP_SENSORS:
        v1, p1, v2, p2 = MAP_SENSORS[label]
    else:
        raise InputError(f"unknown MAP sensor '{label}'. For any linear sensor give two points from its data "
                         f"sheet as custom:V1:KPA1:V2:KPA2 (absolute kPa), e.g. custom:0.4:20:4.65:250. "
                         f"Presets: {', '.join(MAP_SENSORS)}")
    top = rusefi_msq.map_line_top(v1, p1, v2, p2)   # [assumed] usable to about 4.8 V
    return dict(label=label, custom=custom, v1=v1, p1=p1, v2=v2, p2=p2, top=top)


def map_check(eng: Engine, label: Optional[str], error_high: Optional[float]) -> List[str]:
    if not label:
        return ["MAP sensor unknown: give --map-sensor (preset name or custom:V1:KPA1:V2:KPA2), or --msq"]
    if label == "Custom":
        return ["tune uses a Custom MAP sensor: check map_sensor_lowValue/highValue and the voltages by hand"]
    if label in rusefi_msq.MAP_SENSOR_UNKNOWN:
        return ["WARN: " + rusefi_msq.MAP_SENSOR_UNKNOWN[label]]
    if label != eng.map_sensor and label not in MAP_SENSORS:
        return [f"WARN: tune MAP sensor '{label}' has no known range here: check its top against max MAP by hand, "
                "or give --map-sensor custom:V1:KPA1:V2:KPA2"]
    sensor = resolve_map_sensor(label)
    v1, p1, v2, p2, top = (sensor[k] for k in ("v1", "p1", "v2", "p2", "top"))
    out = [f"sensor {label}: {p1:g} kPa at {v1:g} V, {p2:g} kPa at {v2:g} V; usable top about {top:.0f} kPa "
           "at 4.8 V [assumed]"]
    margin = (1.05, 1.15) if eng.boosted else (0.98, 1.03)   # [assumed]
    if top < eng.max_map * margin[0]:
        out.append(f"FAIL: max MAP {eng.max_map:.0f} kPa is at or above the usable sensor top; fit a larger sensor")
    elif top < eng.max_map * margin[1]:
        out.append(f"WARN: max MAP {eng.max_map:.0f} kPa is close to the sensor top; little margin")
    else:
        out.append(f"OK: max MAP {eng.max_map:.0f} kPa fits")
    eh = error_high if error_high else MAP_ERROR_HIGH_DEFAULT
    if eh < eng.max_map * 1.1:
        out.append(f"FAIL: mapErrorDetectionTooHigh {eh:.0f} kPa is within 10 % of max MAP: normal boost may be "
                   "flagged as a sensor fault")
    return out


# --------------------------------------------------------------------------- changes file
def build(eng: Engine, target: Target, sensor: Optional[Dict] = None, sensor_from_user: bool = False):
    def fit(name, v):
        lo, hi = target.limits[name]
        return round(clamp(v, lo, hi), target.digits[name])

    def kpa(name, v):
        # Limits and digits are in kPa, the unit the ECU stores. Round there, then show in psi:
        # whole-kPa axes are 0.145 psi steps, and whole psi would merge neighbouring bins.
        v = fit(name, v)
        return v if target.metric else round(v * KPA_TO_PSI, 4)

    def load_axis(n):
        return tps_axis(n) if eng.load == "tps" else map_axis(eng, n)

    def eq_map(rpm, load):
        return tps_to_map(eng, rpm, load) if eng.load == "tps" else load

    def column(name, vals, is_load=False):
        if is_load and eng.load == "map":
            return [[kpa(name, v)] for v in vals]
        return [[fit(name, v)] for v in vals]

    rows_ve, cols_ve = target.shapes["veTable"]
    rows_l, cols_l = target.shapes["lambdaTable"]
    rows_i, cols_i = target.shapes["ignitionTable"]
    ve_rpm, ve_load = rpm_axis(eng, cols_ve), load_axis(rows_ve)
    l_rpm, l_load = rpm_axis(eng, cols_l), load_axis(rows_l)
    i_rpm, i_load = rpm_axis(eng, cols_i), load_axis(rows_i)
    if eng.load == "tps":
        eng.notes.append("[assumed] alpha-N: a TPS-to-manifold-pressure model is used only to shape the tables")
    adv = wot_advance(eng)
    def ve_cell(r, l):
        m = eq_map(r, l)
        if eng.load != "tps":
            return ve_value(eng, r, m)
        # alpha-N VE is filling relative to 101.325 kPa and a fixed 20 C (alphaNUseIat off), while the
        # model's air sits at charge temperature [fw: controllers/algo/airmass/alphan_airmass.cpp:17-29]
        t_ratio = (STD_IAT + ALPHAN_K) / (eng.tcharge(r, l) + C_K)
        return ve_value(eng, r, m) * (m / STD_ATM) * t_ratio

    ve = [[fit("veTable", ve_cell(r, l)) for r in ve_rpm] for l in ve_load]
    lam = [[lambda_value(eng, r, eq_map(r, l)) for r in l_rpm] for l in l_load]
    ign = [[fit("ignitionTable", spark_value(eng, r, eq_map(r, l), adv)) for r in i_rpm] for l in i_load]
    if target.mixture == "afr":
        lam_disp = [[round(rnd(v, LAMBDA_STEP) * LAMBDA_TABLE_STOICH, 1) for v in row] for row in lam]
    else:
        lam_disp = [[round(rnd(v, LAMBDA_STEP), 2) for v in row] for row in lam]

    alcohol = 14.7 / eng.f["stoich"]           # [assumed] cranking scales with stoich
    crank_mg = 60.0 * eng.vcyl * alcohol       # 60 mg per litre of cylinder [fw: integration/rusefi_config.txt:2175]
    cr_rows, cr_cols = target.shapes["crankingCycleBaseFuel"]
    crank = [[fit("crankingCycleBaseFuel", crank_mg)] * cr_cols for _ in range(cr_rows)]
    n_prime = target.shapes["primeValues"][0] or 8
    prime = [fit("primeValues", rnd(v * eng.vcyl / 0.5 * alcohol, 5)) for v in FW_PRIME_MG][:n_prime]

    changes = []

    def add(name, reason, value=None, table=None):
        c = {"name": name}
        if table is not None:
            c["table"] = table
        else:
            c["value"] = value
        c["reason"] = reason
        changes.append(c)

    add("cylindersCount", "engine fact (rotors on a rotary)", value=eng.cyl)
    add("displacement", "engine fact in litres; scales the airmass formula", value=fit("displacement", eng.disp))
    add("rpmHardLimit", "rev limit from the user", value=int(eng.rev))
    flow_val = round(eng.inj_flow, 1)
    if abs(eng.fuel_p - eng.inj_p_rated) < 0.5:
        flow_reason = f"rated flow; running pressure equals the rating pressure ({eng.fuel_p:.0f} kPa), no conversion"
    else:
        flow_reason = (f"flow at running pressure {eng.fuel_p:.0f} kPa: {eng.inj_rated:.0f} cc/min rated at "
                       f"{eng.inj_p_rated:.0f} kPa x sqrt(pressure ratio) [assumed orifice law]")
    if target.mass_flow:
        flow_val = round(eng.inj_flow * eng.f["rho"] / 60.0, 2)
        flow_reason += f"; tune uses g/s, converted with {eng.f['rho']} g/cc [assumed]"
    add("injector_flow", flow_reason, value=flow_val)
    add("fuelReferencePressure", "gauge pressure that injector_flow belongs to; with Fixed rail pressure mode "
        "the firmware also takes it as the rail pressure", value=kpa("fuelReferencePressure", eng.fuel_p))
    add("injectorCompensationMode",
        "MAP-referenced regulator keeps the pressure drop constant" if eng.regulator == "referenced"
        else "rail fixed above atmosphere: firmware corrects flow for MAP",
        value="None" if eng.regulator == "referenced" else "Fixed rail pressure")
    if eng.fuel == "flex":
        add("stoichRatioPrimary", "gasoline stoich, firmware default", value=14.7)
        add("stoichRatioSecondary", "E100 stoich, firmware default [fw: controllers/algo/defaults/default_fuel.cpp:383]",
            value=9.0)
    else:
        add("stoichRatioPrimary", f"{eng.fuel} stoich" + ("" if eng.fuel == "gasoline" else " [assumed]"),
            value=fit("stoichRatioPrimary", eng.f["stoich"]))
    if eng.engine == "rotary":
        add("twoStroke", "rotary: each rotor fires once per crank turn", value="Two Stroke")
    report_extra: Dict = {"boost_cut": None}
    if sensor and sensor_from_user:
        if sensor["custom"]:
            add("map_sensor_type", "custom linear sensor from --map-sensor", value="Custom")
            add("mapLowValueVoltage", "custom MAP point 1 voltage", value=fit("mapLowValueVoltage", sensor["v1"]))
            add("map_sensor_lowValue", "custom MAP point 1 pressure, absolute", value=kpa("map_sensor_lowValue", sensor["p1"]))
            add("mapHighValueVoltage", "custom MAP point 2 voltage", value=fit("mapHighValueVoltage", sensor["v2"]))
            add("map_sensor_highValue", "custom MAP point 2 pressure, absolute",
                value=kpa("map_sensor_highValue", sensor["p2"]))
        else:
            add("map_sensor_type", "MAP preset from --map-sensor [fw: init/sensor/init_map.cpp:45-80]",
                value=sensor["label"])
    if eng.boosted:
        cut = eng.max_map + BOOST_CUT_MARGIN
        why = f"peak MAP {eng.max_map:.0f} kPa + {BOOST_CUT_MARGIN:.0f} kPa margin [assumed]"
        if sensor and cut > sensor["top"] - SENSOR_TOP_MARGIN:
            cut = sensor["top"] - SENSOR_TOP_MARGIN
            why = (f"capped at sensor top {sensor['top']:.0f} kPa - {SENSOR_TOP_MARGIN:.0f} kPa [assumed]; "
                   f"wanted peak MAP + {BOOST_CUT_MARGIN:.0f}")
        report_extra["boost_cut"] = round(cut)
        if not sensor:
            report_extra["boost_cut_uncapped"] = (
                f"boost cut {cut:.0f} kPa is NOT capped at the MAP sensor top: the sensor is Custom or unknown. "
                "If the sensor cannot read that high the cut can never trigger; set it below the sensor top")
        if cut < eng.max_map + 5:
            where = "is BELOW" if cut < eng.max_map else "is under 5 kPa over"
            report_extra["boost_cut_warning"] = (f"boost cut {cut:.0f} kPa {where} peak MAP {eng.max_map:.0f} kPa: "
                                                 "fit a larger MAP sensor before running that boost")
        add("boostCutPressure", f"ABSOLUTE kPa, compared with MAP [fw: controllers/limp_manager.cpp:181-186]; {why}",
            value=kpa("boostCutPressure", cut))
    algo = "Alpha-N" if eng.load == "tps" else "Speed Density"
    add("fuelAlgorithm", "ITB: MAP signal too weak to be the load [assumed]" if eng.load == "tps"
        else "load axes below are MAP in kPa, which is the Speed Density load", value=algo)
    for name in LOAD_SETTINGS[1:]:
        add(name, f"None = the table follows the {algo} load the axes are written for", value="None")
    add("veRpmBins", "RPM axis [assumed]", table=column("veRpmBins", ve_rpm))
    add("veLoadBins", "load axis up to max MAP [assumed]", table=column("veLoadBins", ve_load, True))
    add("veTable", "starting VE with 4 % rich bias [assumed]; first start and light load only", table=ve)
    add("lambdaRpmBins", "RPM axis [assumed]", table=column("lambdaRpmBins", l_rpm))
    add("lambdaLoadBins", "load axis up to max MAP [assumed]", table=column("lambdaLoadBins", l_load, True))
    add("lambdaTable", f"targets in {target.mixture} units (AFR here is gasoline scale, lambda x 14.7); "
        "rich-biased [assumed]", table=lam_disp)
    add("ignitionRpmBins", "RPM axis [assumed]", table=column("ignitionRpmBins", i_rpm))
    add("ignitionLoadBins", "load axis up to max MAP; above the top bin the top row is used",
        table=column("ignitionLoadBins", i_load, True))
    add("ignitionTable", "retard-biased first-start spark [assumed]; no load tuning without knock detection",
        table=ign)
    add("crankingCycleBaseFuel", "60 mg per litre of cylinder [fw: integration/rusefi_config.txt:2175]"
        + ("" if eng.fuel == "gasoline" else " x 14.7/stoich [assumed]"), table=crank)
    add("primeValues", "firmware curve for ~500 cc cylinders [fw: controllers/algo/defaults/default_fuel.cpp:350-356], "
        "scaled to this cylinder [assumed]", table=[[v] for v in prime])

    load_warnings = []
    want = {"fuelAlgorithm": algo, "veOverrideMode": "None", "afrOverrideMode": "None", "ignOverrideMode": "None"}
    for name, have in target.load_settings.items():
        if have != want[name]:
            load_warnings.append(f"LOAD MISMATCH: the tune has {name} = \"{have}\"; the tables here are for "
                                 f"{algo} ({'TPS %' if eng.load == 'tps' else 'MAP kPa'}), so the changes set "
                                 f"{name} = \"{want[name]}\". Confirm with the user before applying.")
    written = {c["name"] for c in changes}
    by_hand = [f"{n}: {d}" for n, d in BY_HAND]
    if "map_sensor_type" not in written:
        by_hand.insert(0, "map_sensor_type: MAP sensor model (give --map-sensor to have it written)"
                       if not target.map_sensor_label else
                       f"map_sensor_type: kept as in the tune ({target.map_sensor_label}); check it")
    if "boostCutPressure" not in written:
        by_hand.append("boostCutPressure: not written for NA; 0 disables it")
    elif report_extra.get("boost_cut_uncapped"):
        by_hand.insert(0, f"boostCutPressure: written as {report_extra['boost_cut']} kPa but uncapped (MAP sensor "
                          "Custom/unknown); check it is below what the sensor reads")
    report = dict(by_hand=by_hand, load_warnings=load_warnings, **report_extra, axes=dict(rpm=ve_rpm, load=ve_load, load_kind="TPS %" if eng.load == "tps" else "kPa"),
                  tables=dict(veTable=ve, lambdaTable=lam_disp, ignitionTable=ign,
                              lambda_units=target.mixture or "lambda"),
                  wot_advance_deg=adv,
                  cranking=dict(crankingCycleBaseFuel_mg=round(crank_mg, 1), primeValues_mg=prime))
    return report, changes


def render(eng: Engine, target: Target, report, points, sizing, map_lines, wide: bool) -> str:
    L: List[str] = []
    w = L.append
    w("rusEFI base map calculator - FIRST START AND LIGHT-LOAD TUNING ONLY")
    w("Spark errs retarded and lambda errs rich. Do not tune load or boost without knock detection.")
    w("A human checks every number before it goes into an ECU.")
    w("")
    kind = "rotor" if eng.engine == "rotary" else "cyl"
    w(f"engine   {eng.cyl} {kind}, {eng.disp:g} L ({eng.vcyl * 1000:.0f} cc each), CR {eng.cr:g}, {eng.asp}"
      f"{f' +{eng.boost:.0f} kPa' if eng.boosted else ''}, fuel {eng.fuel}, cam {eng.cam}, intake {eng.intake}, "
      f"load {eng.load.upper()}, injection {eng.injection}")
    if abs(eng.fuel_p - eng.inj_p_rated) < 0.5:
        w(f"injector {eng.n_inj} x {eng.inj_rated:.0f} cc/min @ {eng.fuel_p:.0f} kPa (rated = running pressure, "
          f"no conversion; {eng.regulator} regulator); dead time {eng.deadtime:g} ms")
    else:
        w(f"injector {eng.n_inj} x {eng.inj_rated:.0f} cc/min @ {eng.inj_p_rated:.0f} kPa -> {eng.inj_flow:.0f} cc/min "
          f"@ {eng.fuel_p:.0f} kPa running ({eng.regulator} regulator); dead time {eng.deadtime:g} ms")
    w(f"tune     {target.source}; mixture units {target.mixture or 'unknown'}; "
      f"{'metric' if target.metric else 'imperial (psi, F)'}")
    w("")
    for line in report["load_warnings"]:
        w("WARN " + line)
    if report["load_warnings"]:
        w("")
    w("Formulas [documented]")
    w("  air g/cyl = VE/100 x MAP kPa x cyl litres / (0.28705 x Tcharge K) [fw: controllers/algo/airmass/speed_density_base.cpp:22-28]")
    w("  fuel g = air / (lambda x stoich)                                  [fw: controllers/algo/fuel/fuel_computer.cpp:22-27]")
    w("  pulse ms = fuel per pulse / (cc/min x 0.72 / 60 x sqrt(dP/ref)) x 1000 + dead time [fw: controllers/algo/fuel/injector_model.cpp:29-40,186-190]")
    w("  Tcharge = CLT + (IAT - CLT) x k; k 0.25 at idle .. 0.9 at 8000 rpm WOT [fw: controllers/math/speed_density.cpp:24-35,98]")
    w(f"  The firmware uses 0.72 g/cc for every fuel; {eng.fuel} is about {eng.f['rho']} g/cc [assumed]. "
      "'pw fw' = what the ECU commands with this VE, 'pw real' = what the engine needs.")
    w("")
    std = eng.standard_charge_g()
    req = std / 14.7 / eng.flow_gps(FW_FUEL_DENSITY, STD_ATM) * 1000
    w(f"Required-fuel sanity: 100 % VE, 101.3 kPa, 20 C, lambda 1 gasoline = {std * 1000:.0f} mg air -> "
      f"{req:.2f} ms open time plus dead time")
    if req < 4:
        w("  WARN: under 4 ms: injectors are large for this cylinder; idle pulses sit near the non-linear region [assumed]")
    elif req > 20:
        w("  WARN: over 20 ms: injectors look small for this cylinder [assumed]")
    w("")
    w(f"Operating points (CLT 90 C, IAT {eng.iat:g} C; VE and lambda from the tables below)")
    fixed = eng.regulator == "fixed"
    w(f"  {'point':<17}{'rpm':>6}{'MAP':>6}{'VE':>6}{'lam':>6}{'Tch':>6}{'air mg':>8}{'fuel mg':>8}"
      f"{'pw fw':>7}{'pw real':>8}{'duty%':>7}" + (f"{'dP kPa':>8}" if fixed else ""))
    for r in points:
        w(f"  {r['point']:<17}{r['rpm']:>6.0f}{r['map_kpa']:>6.0f}{r['ve']:>6.1f}{r['lambda_']:>6.2f}"
          f"{r['tcharge_c']:>6.0f}{r['airmass_mg']:>8.1f}{r['fuel_mg']:>8.2f}{r['pw_fw_ms']:>7.2f}"
          f"{r['pw_real_ms']:>8.2f}{r['duty_pct']:>7.1f}" + (f"{r['dp_kpa']:>8.0f}" if fixed else ""))
    if fixed:
        w("  dP = fuel pressure + baro - MAP across the injector (fixed rail); flow scales with sqrt(dP / reference) "
          "[fw: controllers/algo/fuel/injector_model.cpp:118-123,186-190]")
    peak = max(points, key=lambda r: r["duty_pct"])
    if peak["duty_pct"] > 85:
        w(f"  FAIL: {peak['duty_pct']:.0f} % duty at {peak['point']}: injectors too small. The firmware cuts fuel above "
          "maxInjectorDutySustained (96 %) after 0.5 s [fw: controllers/algo/defaults/default_fuel.cpp:455-460]")
    elif peak["duty_pct"] > 80:
        w(f"  WARN: {peak['duty_pct']:.0f} % duty at {peak['point']}: little headroom [assumed limit 80-85 %]")
    if points[0]["pw_real_ms"] - eng.deadtime < 1.0:
        w(f"  WARN: idle open time {points[0]['pw_real_ms'] - eng.deadtime:.2f} ms beyond dead time: small-pulse "
          "region; check the injector small-pulse data [assumed]")
    w("")
    if sizing.get("power"):
        p = sizing["power"]
        w(f"Injector sizing for {p['target_kw']:.0f} kW ({p['target_kw'] / 0.7457:.0f} hp) crank, BSFC {p['bsfc_g_kwh']} "
          "g/kWh [wiki: Injectors] (0.50 NA / 0.60 boosted lb/hp/h, alcohol factor)")
        w(f"  fuel {p['fuel_g_s']} g/s -> {p['needed_cc_min_at_fuel_pressure']} cc/min per injector rated at {eng.fuel_p:.0f} kPa "
          f"for 85 % duty; yours run {p['duty_at_target_pct']} %")
        if p["duty_at_target_pct"] > 85:
            w("  FAIL: injectors too small for the target power")
        w("")
    w("MAP sensor")
    for line in map_lines:
        w("  " + line)
    if report.get("boost_cut") is not None:
        w(f"  boostCutPressure {report['boost_cut']} kPa ABSOLUTE (peak MAP {eng.max_map:.0f} kPa)")
    if report.get("boost_cut_warning"):
        w("  WARN: " + report["boost_cut_warning"])
    if report.get("boost_cut_uncapped"):
        w("  WARN: " + report["boost_cut_uncapped"])
    ax = report["axes"]
    if eng.load == "map" and ax["load"][-1] < eng.max_map:
        w("  FAIL: load axis top is below max MAP")
    w("")
    w(f"Axes [assumed]: RPM {', '.join(f'{v:.0f}' for v in ax['rpm'])}")
    w(f"                load ({ax['load_kind']}) {', '.join(f'{v:.0f}' for v in ax['load'])}")
    w(f"WOT spark basis {report['wot_advance_deg']:.1f} deg [assumed: 28 - 2 x (CR - 9.5), clamp 16..30, fuel bonus, "
      f"-2 margin{', -2 boosted' if eng.boosted else ''}]; shape from the firmware generator; boost -0.15 deg/kPa, "
      "floor 5 deg [assumed]")
    w("")
    tables = report["tables"]
    for name, title in (("veTable", "VE %"), ("lambdaTable", f"target {tables['lambda_units']}"),
                        ("ignitionTable", "spark deg BTDC")):
        t = tables[name]
        w(f"{name} ({title}); top row printed = highest load; columns = RPM")
        cols = list(range(len(t[0])))
        if not wide and len(cols) > 9:
            cols = sorted(set(round(i * (len(cols) - 1) / 8) for i in range(9)))
        w("        " + "".join(f"{ax['rpm'][c] if c < len(ax['rpm']) else 0:>7.0f}" for c in cols))
        two = name == "lambdaTable" and tables["lambda_units"] != "afr"
        for ri in range(len(t) - 1, -1, -1):
            load = ax["load"][ri] if ri < len(ax["load"]) else 0
            w(f"  {load:>5.0f} " + "".join(f"{t[ri][c]:>7.2f}" if two else f"{t[ri][c]:>7.1f}" for c in cols))
        if not wide and len(t[0]) > 9:
            w("  (some RPM columns hidden; --wide shows all)")
        w("")
    cr = report["cranking"]
    w(f"Cranking: crankingCycleBaseFuel {cr['crankingCycleBaseFuel_mg']:.1f} mg in every cell (60 mg per litre of "
      "cylinder [fw: integration/rusefi_config.txt:2175]); primeValues "
      + ", ".join(f"{v:.0f}" for v in cr["primeValues_mg"]) + " mg over CLT -40..100 C")
    w("  Keep cranking_rpm 550, crankingTimingAngle 6 deg, ignitionDwellForCrankingMs 6 ms (firmware defaults "
      "[fw: controllers/algo/defaults/default_cranking.cpp:7-14]) until a log says otherwise.")
    w("")
    if eng.notes:
        w("Assumptions about inputs")
        for n in eng.notes:
            w("  " + n)
        w("")
    w("You must still set by hand (not in the changes file; see references/base-map.md):")
    for line in report["by_hand"]:
        w("  - " + line)
    return "\n".join(L)


EPILOG = """Engine facts can come from --engine-file (JSON, flag names with underscores), e.g.
  {"cylinders": 4, "displacement": 2.0, "rev_limit": 7000, "compression": 10.5,
   "fuel": "gasoline", "injector_flow": "440cc", "injector_pressure": "3bar"}
Flags override the file. Required: cylinders, displacement, rev limit, compression, injector flow.

Units: every pressure needs a unit: kpa, bar or psi (gauge, except --baro which is absolute);
a bare number is refused because 1.2 could mean bar or kPa. Power hp (default), kw, ps;
injector flow cc (cc/min, default) or lb/hr. Plausibility limits: boost 5-500 kPa, fuel and
injector pressure 50-1000 kPa (port injection only), baro 50-110 kPa, 0.05-2.5 L per cylinder,
compression 6-18, rev limit 1500-15000, injector 50-5000 cc/min, dead time 0.1-5 ms.

--out writes a changes file for rusefi_tune.py apply. Values are in the display units of the tune
given with --msq (lambda or AFR, kPa or psi). Without --msq give --mixture-units. Table shapes come
from --msq, else --ini, else 16x16. AFR in rusEFI's lambdaTable is gasoline scale (lambda x 14.7)
whatever the fuel. Enum settings are written as their TunerStudio labels.

Exit codes: 0 ok, 2 bad input (one line on stderr).

Examples:
  rusefi_basemap.py --cylinders 4 --displacement 1.8 --rev-limit 7200 --compression 10 \\
      --injector-flow 440cc --injector-pressure 3bar --map-sensor MPX4250
  rusefi_basemap.py --engine-file engine.json --msq current.msq --out basemap_changes.json
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rusefi_basemap.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("Python 3.9+")[0].strip(), epilog=EPILOG)
    g = ap.add_argument_group("engine facts")
    g.add_argument("--engine-file", help="JSON file with engine facts")
    g.add_argument("--engine", choices=["piston", "rotary"], help="engine kind (default piston)")
    g.add_argument("--cylinders", type=int, help="cylinder count (rotary: rotors)")
    g.add_argument("--displacement", type=float, help="total displacement, litres")
    g.add_argument("--rev-limit", type=float, help="rev limit, rpm")
    g.add_argument("--compression", type=float, help="static compression ratio")
    g.add_argument("--aspiration", choices=["na", "turbo", "supercharger"], help="default na")
    g.add_argument("--max-boost", help="peak boost, gauge (e.g. 1bar, 15psi, 100kpa)")
    g.add_argument("--fuel", choices=sorted(FUELS), help="default gasoline; flex is sized for E85")
    g.add_argument("--injector-flow", help="rated flow per injector, e.g. 440cc or 42lb/hr")
    g.add_argument("--injector-pressure", help="pressure the flow is rated at, gauge (default 3bar)")
    g.add_argument("--fuel-pressure", help="running base fuel pressure, gauge (default = rated)")
    g.add_argument("--regulator", choices=["referenced", "fixed"],
                   help="referenced = MAP/boost referenced (default); fixed = returnless or unreferenced")
    g.add_argument("--injector-count", type=int, help="injectors in use (default = cylinders)")
    g.add_argument("--cam", choices=sorted(CAMS), help="cam character: stock (default), mild, wild")
    g.add_argument("--intake", choices=["plenum", "itb"], help="plenum (default) or itb")
    g.add_argument("--load", choices=["map", "tps"], help="load axis: map = speed density (default), tps = alpha-N")
    g.add_argument("--target-power", help="target crank power, e.g. 250hp or 180kw")
    g.add_argument("--idle-rpm", type=float, help="warm idle target, rpm")
    g.add_argument("--baro", help="local barometric pressure, absolute (default 101.3kpa)")
    g.add_argument("--iat", type=float, help="intake air temperature for the point table, C (default 30)")
    g.add_argument("--map-sensor", help="MAP preset as named in TunerStudio (e.g. MPX4250, 'GM 3 Bar', 'Bosch 2.5'), or any "
                   "linear sensor as custom:V1:KPA1:V2:KPA2 from its data sheet, e.g. custom:0.4:20:4.65:250")
    g.add_argument("--injection", choices=["sequential", "batch", "simultaneous"], help="default sequential")
    g.add_argument("--deadtime", type=float, help="injector dead time at 14 V, ms (default 1.0)")
    g.add_argument("--mixture-units", choices=["lambda", "afr"], help="lambdaTable units of the target tune")
    o = ap.add_argument_group("files and output")
    o.add_argument("--msq", help="current tune: table shapes, display units, MAP sensor")
    o.add_argument("--ini", help="TunerStudio .ini for table shapes when there is no --msq")
    o.add_argument("--point", action="append", default=[], metavar="RPM@KPA", help="extra operating point, repeatable")
    o.add_argument("--out", help="write a changes file for rusefi_tune.py apply")
    o.add_argument("--force", action="store_true", help="let --out replace an existing file")
    o.add_argument("--json", action="store_true", help="print the report as JSON")
    o.add_argument("--wide", action="store_true", help="print every table column")
    args = ap.parse_args(argv)

    try:
        eng = load_engine(args)
        extra = []
        for p in args.point:
            try:
                rpm, kpa = p.lower().replace("kpa", "").split("@")
                extra.append((float(rpm), float(kpa)))
            except ValueError:
                raise InputError(f"--point '{p}' must look like 3000@80")
            if extra[-1][0] <= 0 or extra[-1][1] <= 0:
                raise InputError(f"--point '{p}' needs positive rpm and kPa")
        target = Target(args.msq, args.ini, eng)
        label = eng.map_sensor or target.map_sensor_label
        map_lines = map_check(eng, label, target.map_error_high)
        # only a label the user typed may be rejected; one read from the tune may be newer than the preset table
        sensor = resolve_map_sensor(label) if eng.map_sensor or label in MAP_SENSORS else None
        report, changes = build(eng, target, sensor, bool(eng.map_sensor))
        pts = point_rows(eng, operating_points(eng, extra))
        sizing = injector_sizing(eng)
        if args.out:
            if target.mixture is None:
                raise InputError("cannot write lambdaTable without knowing its units: give --msq or --mixture-units")
            title = (f"rusefi_basemap: {eng.cyl} x {eng.vcyl * 1000:.0f} cc {eng.asp} {eng.fuel} first-start base "
                     "map (retarded spark, rich lambda; not for load tuning without knock detection)")
            rusefi_msq.write_changes(args.out, title, changes, force=args.force,
                                     inputs=(args.msq, args.ini, args.engine_file))
        if args.json:
            print(json.dumps(dict(report=report, points=pts, sizing=sizing, map_check=map_lines, notes=eng.notes,
                                  changes=[c["name"] for c in changes], by_hand=report["by_hand"],
                                  out=args.out), indent=1))
        else:
            print(render(eng, target, report, pts, sizing, map_lines, args.wide))
            if args.out:
                print(f"\nwrote {len(changes)} changes to {args.out}")
    except (InputError, FileError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
