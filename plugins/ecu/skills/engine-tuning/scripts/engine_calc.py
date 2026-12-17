#!/usr/bin/env python3
"""Engine tuning arithmetic that is easy to get wrong, for any ECU.

Subcommands: units (pressure|temp|flow), lambda, airflow, injector (size|pressure|duty|pw), boost,
ve, piston (speed|knock|deg2ms|ms2deg), fuelswitch. Each prints the inputs, the formula with the
numbers put in, the result and the assumptions. It reads nothing and talks to no ECU.

Ambiguous or implausible input stops with an error message and exit code 2: gauge against
absolute pressure, percent against fraction, negative values, missing units. Nothing is guessed.
Fuel properties are typical values with a real spread (see FUELS). Override any of them with
--set gasoline.stoich=14.5, or measure your fuel.

Python 3.9+, standard library only.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from typing import Dict, List, Optional, Tuple

LB_G = 453.59237        # g per lb (exact, definition)
PSI_KPA = 6.894757      # kPa per psi (standard conversion)
HP_KW = 0.745699872     # kW per mechanical horsepower
R_AIR = 287.05          # J/(kg K), dry air, standard value
C_K = 273.15

# Fuel properties: stoichiometric AFR (mass air / mass fuel) and liquid density in g/cc at about 15-20 C.
# Typical values, none is a guarantee for the fuel in the tank. Sources and spread: references/fuels.md.
#   gasoline without ethanol: stoich 14.2-15, density 0.72-0.78. Pump E10 is about 14.1.
#   ethanol and methanol: pure substances, little spread.
#   diesel: density 0.81-0.89. lpg: propane/butane mix, density 0.50-0.58.
# CNG is a gas, so it has no cc/min injector flow and is not supported here.
FUELS: Dict[str, Dict[str, float]] = {
    "gasoline": {"stoich": 14.7, "density": 0.745},
    "ethanol": {"stoich": 9.0, "density": 0.789},
    "methanol": {"stoich": 6.45, "density": 0.796},
    "diesel": {"stoich": 14.5, "density": 0.835},
    "lpg": {"stoich": 15.4, "density": 0.54},
}
RATING_DENSITY = 0.745   # g/cc, gasoline-like injector test fluid [assumed; n-heptane is about 0.68]
GAMMA_AIR = 1.4          # cold air [assumed textbook value, falls to about 1.35 when hot]
KNOCK_GAMMA = 1.3        # burned gas [assumed]
KNOCK_R = 287.0          # J/(kg K), burned gas about equal to air [assumed]
KNOCK_T = 2400.0         # K, mean burned-gas temperature near knock [assumed, spread about +-300 K]
BESSEL = [(1, 0, 1.8412), (2, 0, 3.0542), (0, 1, 3.8317), (3, 0, 4.2012)]  # zeros of J'_m: (m, n, root)


class Fail(Exception):
    """Bad or ambiguous input. Prints the message, exits 2."""


class Report:
    SECTIONS = ("Inputs", "Formula", "Result", "Assumptions", "Warnings")

    def __init__(self, title: str):
        self.title = title
        self.rows: Dict[str, List[str]] = {s: [] for s in self.SECTIONS}

    def add(self, section: str, text: str) -> None:
        self.rows[section].append(text)

    def show(self) -> None:
        print(f"== {self.title}")
        for section in self.SECTIONS:
            if self.rows[section]:
                print(f"{section}:")
                for line in self.rows[section]:
                    print(f"  {line}")


# ------------------------------------------------------------------ input checks
def check(name: str, v: float, lo: float, hi: float, hint: str = "") -> float:
    if not math.isfinite(v) or not lo <= v <= hi:
        raise Fail(f"{name} = {v:g} is outside the plausible range {lo:g} to {hi:g}. {hint}".strip())
    return v


def pct(name: str, v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """A percent value. 0 is allowed; 0 < |v| <= 1 is refused because it may be a fraction."""
    if 0 < abs(v) <= 1:
        raise Fail(f"{name} = {v:g} could be a fraction or 1 percent. Give percent as a number above 1 "
                   "(85 for 85 percent).")
    return check(name, v, lo, hi, "Percent, not a fraction.")


def rpm_of(v: float) -> float:
    return check("--rpm", v, 100, 30000, "Engine revolutions per minute.")


def baro_of(v: float) -> float:
    return check("--baro", v, 50, 110, "Absolute kPa (101.3 at sea level), not bar, psi or gauge.")


def cycle_deg(strokes: int) -> int:
    return 720 if strokes == 4 else 360


def cycle_ms(rpm: float, strokes: int) -> float:
    return 60000 / rpm * (2 if strokes == 4 else 1)


def qty(text: str, units: Dict[str, float], name: str) -> Tuple[float, str]:
    """Parse '15psi' or '440 cc/min' to (value in the base unit, unit text). A unit is required."""
    m = re.fullmatch(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*([A-Za-z/%]*)\s*", text)
    if not m:
        raise Fail(f"{name}: cannot read '{text}'. Write a number and a unit, for example 15psi.")
    unit = m.group(2).lower()
    if unit not in units:
        raise Fail(f"{name}: '{text}' needs a unit, one of: {', '.join(units)}.")
    v = float(m.group(1)) * units[unit]
    if not math.isfinite(v):
        raise Fail(f"{name}: '{text}' is not a finite number.")
    return v, unit


PRESSURE = {"kpa": 1.0, "bar": 100.0, "psi": PSI_KPA}
POWER_KW = {"kw": 1.0, "hp": HP_KW}
BSFC_GKWH = {"g/kwh": 1.0, "lb/hp/h": LB_G / HP_KW}
FLOW_MASS_GS = {"g/s": 1.0, "g/min": 1 / 60, "kg/h": 1000 / 3600, "lb/min": LB_G / 60, "lb/h": LB_G / 3600}
FLOW_UNITS = list(FLOW_MASS_GS) + ["cc/min"]


# ------------------------------------------------------------------ fuels
def check_fuel(label: str, stoich: float, rho: float) -> None:
    check(f"{label} stoich AFR", stoich, 3, 20, "Mass of air per mass of fuel.")
    check(f"{label} density", rho, 0.4, 1.1, "g/cc, for example 0.745 (not kg/m3).")


def fuel_table(overrides: Optional[List[str]]) -> Dict[str, Dict[str, float]]:
    table = {k: dict(v) for k, v in FUELS.items()}
    for item in overrides or []:
        m = re.fullmatch(r"(\w+)\.(stoich|density)=([-+]?\d+\.?\d*(?:[eE][-+]?\d+)?)", item)
        if not m or m.group(1) not in table:
            raise Fail(f"--set '{item}': write NAME.stoich=VALUE or NAME.density=VALUE, NAME one of {', '.join(table)}.")
        table[m.group(1)][m.group(2)] = float(m.group(3))
        check_fuel(m.group(1), table[m.group(1)]["stoich"], table[m.group(1)]["density"])
    return table


def resolve_fuel(spec: str, table: Dict[str, Dict[str, float]]) -> Tuple[str, float, float]:
    """Named fuel or eNN (NN volume percent ethanol in gasoline). Returns (label, stoich AFR, g/cc).

    Blend by mass: m_i = vol fraction * density; stoich = sum(m_i * stoich_i) / sum(m_i);
    density = sum(m_i) (ideal volume mixing, a small error)."""
    s = spec.lower()
    if re.fullmatch(r"e\d*\.\d+", s):
        raise Fail(f"fuel '{spec}': ethanol content is whole volume percent, e85 not e0.85.")
    m = re.fullmatch(r"e(\d{1,3})", s)
    if m:
        x = int(m.group(1))
        if x > 100:
            raise Fail(f"fuel '{spec}': ethanol content is {x} percent.")
        g, e = table["gasoline"], table["ethanol"]
        mg, me = (1 - x / 100) * g["density"], x / 100 * e["density"]
        rho = mg + me
        stoich = (mg * g["stoich"] + me * e["stoich"]) / rho
        check_fuel(spec, stoich, rho)
        return f"E{x} ({x} vol% ethanol in gasoline)", stoich, rho
    if s in table:
        return s, table[s]["stoich"], table[s]["density"]
    raise Fail(f"fuel '{spec}' is unknown. Use one of {', '.join(table)}, eNN (e85), or --stoich.")


def add_fuel_args(p: argparse.ArgumentParser, stoich: bool = True, density: bool = True) -> None:
    p.add_argument("--fuel", help="gasoline, ethanol, methanol, diesel, lpg, or eNN (e85 = 85 vol%% ethanol)")
    if stoich:
        p.add_argument("--stoich", type=finite, help="stoichiometric AFR, mass of air per mass of fuel (14.7); overrides --fuel")
    if density:
        p.add_argument("--density", type=finite, help="liquid fuel density in g/cc (0.745, not 745 kg/m3); overrides --fuel")


def get_fuel(a: argparse.Namespace, stoich: bool = False, density: bool = False) -> Tuple[str, Optional[float], Optional[float]]:
    """Fuel properties. Only the wanted ones are required; an option that would be ignored is refused."""
    s, d = getattr(a, "stoich", None), getattr(a, "density", None)
    if s is not None and not stoich:
        raise Fail("--stoich is not used by this command; remove it.")
    if d is not None and not density:
        raise Fail("--density is not used by this command; remove it.")
    label: str = "custom fuel"
    table = fuel_table(a.overrides)
    if a.fuel:
        label, fs, fd = resolve_fuel(a.fuel, table)
        s, d = (fs if s is None else s), (fd if d is None else d)
    if stoich and s is None:
        raise Fail("name the fuel: --fuel gasoline|ethanol|methanol|diesel|lpg|eNN, or give --stoich.")
    if density and d is None:
        raise Fail("this needs the fuel density: use --fuel or --density (g/cc).")
    if s is not None:
        check("stoich AFR", s, 3, 20, "Mass of air per mass of fuel.")
    if d is not None:
        check("density", d, 0.4, 1.1, "g/cc, for example 0.745 (not kg/m3).")
    return label, (s if stoich else None), (d if density else None)


def fuel_inputs(r: Report, label: str, stoich: Optional[float], rho: Optional[float]) -> None:
    parts = ([f"stoich AFR {stoich:.3f}"] if stoich else []) + ([f"density {rho:.4f} g/cc"] if rho else [])
    r.add("Inputs", f"fuel {label}: " + ", ".join(parts))
    r.add("Assumptions", "fuel properties are typical values with real spread (see FUELS in the script); "
                         "measure or override with --stoich/--density/--set")


def lambda_check(v: float, fuel: Optional[str] = None) -> float:
    diesel = (fuel or "").lower() == "diesel"
    check("lambda", v, 0.4, 10.0 if diesel else 2.0,
          "Lambda is about 1.0 at stoich. Above 2 is almost always an AFR typed as lambda (use --afr); "
          "only diesel runs that lean (--fuel diesel).")
    return v


# ------------------------------------------------------------------ units
def cmd_pressure(a):
    v, _ = qty(a.value, PRESSURE, "value")
    baro = None if a.baro is None else baro_of(a.baro)
    if a.kind == "gauge":
        if baro is None:
            raise Fail("a gauge pressure needs --baro (absolute kPa) to become absolute.")
        gauge, absolute = v, v + baro
    else:
        absolute, gauge = v, (v - baro if baro is not None else None)
    check("absolute pressure (kPa)", absolute, 0.1, 2500, "Below zero is below a perfect vacuum.")
    r = Report("pressure conversion")
    r.add("Inputs", f"{a.value} as {a.kind}" + (f", baro {baro:g} kPa" if baro is not None else ""))
    r.add("Formula", f"absolute = gauge + baro; gauge = absolute - baro; kPa = bar x 100 = psi x {PSI_KPA}")
    for name, f in (("kPa", 1.0), ("bar", 0.01), ("psi", 1 / PSI_KPA)):
        g = "n/a (needs --baro)" if gauge is None else f"{gauge * f:.3f}"
        r.add("Result", f"{name:>3}: absolute {absolute * f:.3f}, gauge {g}")
    return r


def cmd_temp(a):
    m = re.fullmatch(r"\s*([-+]?\d+\.?\d*)\s*([cfk])\s*", a.value.lower())
    if not m:
        raise Fail(f"cannot read '{a.value}'. Write the unit: 90c, 194f or 363k.")
    v, u = float(m.group(1)), m.group(2)
    c = v if u == "c" else (v - 32) / 1.8 if u == "f" else v - C_K
    check("temperature (C)", c, -90, 1500, "Check the unit letter.")
    r = Report("temperature conversion")
    r.add("Inputs", a.value)
    r.add("Formula", "F = C x 1.8 + 32; K = C + 273.15")
    r.add("Result", f"{c:.2f} C = {c * 1.8 + 32:.2f} F = {c + C_K:.2f} K")
    return r


def cmd_flow(a):
    v, unit = qty(a.value, dict(FLOW_MASS_GS, **{"cc/min": 1.0}), "value")
    check("flow", v, 0, 1e7, "Negative or absurd flow.")
    volume_in = unit == "cc/min"
    r = Report("flow conversion")
    r.add("Inputs", a.value)
    rho = None
    if a.fuel or a.density is not None or volume_in:
        label, _, rho = get_fuel(a, density=True)
        r.add("Inputs", f"density {rho:.4f} g/cc ({label})")
    gs = v / 60 * rho if volume_in else v
    if rho is not None:
        r.add("Formula", f"g/s = cc/min / 60 x density = {v:g} / 60 x {rho:g}" if volume_in
              else f"cc/min = g/s x 60 / density = {gs:g} x 60 / {rho:g}")
        r.add("Result", f"{gs * 60 / rho:.2f} cc/min")
    else:
        r.add("Warnings", "no --fuel/--density, so no cc/min: mass flow does not convert to volume without a density")
    for name, f in FLOW_MASS_GS.items():
        r.add("Result", f"{gs / f:.4f} {name}")
    r.add("Assumptions", "1 lb = 453.59237 g; an injector's lb/h rating is for its test fluid, not necessarily your fuel")
    return r


# ------------------------------------------------------------------ lambda
def cmd_lambda(a):
    label, stoich, rho = get_fuel(a, stoich=True)
    r = Report("lambda and AFR")
    fuel_inputs(r, label, stoich, rho)
    if a.lam is not None:
        lam = lambda_check(a.lam, a.fuel)
        afr = lam * stoich
        r.add("Inputs", f"lambda {lam:g}")
        r.add("Formula", f"AFR = lambda x stoich = {lam:g} x {stoich:.3f}")
    else:
        check("AFR", a.afr, 2, 80, "Mass of air per mass of fuel.")
        lam = lambda_check(a.afr / stoich, a.fuel)
        afr = a.afr
        r.add("Inputs", f"AFR {afr:g}")
        r.add("Formula", f"lambda = AFR / stoich = {afr:g} / {stoich:.3f}")
    r.add("Result", f"lambda {lam:.4f}, AFR {afr:.3f}:1 on this fuel")
    r.add("Result", f"mass of fuel per g of air {1 / afr:.5f} g")
    if a.afr is not None and abs(stoich - 14.7) > 0.5:
        r.add("Warnings", f"many gauges and logs show AFR on the gasoline scale whatever the fuel. If {afr:g} came from one "
                          f"scaled for 14.7, the real lambda is {afr / 14.7:.3f}, not {lam:.3f}. Find out which before using this")
    if lam < 0.65 or lam > 1.3:
        r.add("Warnings", "lambda outside 0.65 to 1.3 is unusual for spark ignition (diesel runs lean)")
    return r


# ------------------------------------------------------------------ airflow
def cmd_airflow(a):
    litres = check("--displacement (litres, total)", a.displacement, 0.02, 30, "Litres, not cc (2.0 not 2000).")
    cyl = check("--cylinders", a.cylinders, 1, 24)
    rpm = rpm_of(a.rpm)
    ve = pct("--ve", a.ve, 10, 200)
    mp, _ = qty(a.map, PRESSURE, "--map")
    if mp < 0:
        raise Fail(f"--map = {mp:g} kPa is negative: this looks like a gauge/vacuum reading. Give ABSOLUTE pressure.")
    check("--map (absolute kPa)", mp, 5, 700, "Absolute pressure at the intake manifold.")
    iat = check("--iat (C)", a.iat, -50, 250, "Charge temperature at the port, in Celsius.")
    tk = iat + C_K
    vcyl = litres / 1000 / cyl
    m_cycle = ve / 100 * mp * 1000 * vcyl / (R_AIR * tk) * 1000
    cps = rpm / 60 / (2 if a.strokes == 4 else 1)
    gs = m_cycle * cyl * cps
    r = Report("air mass flow")
    r.add("Inputs", f"{litres:g} L, {cyl} cyl, {rpm:g} rpm, VE {ve:g}%, MAP {mp:g} kPa abs, charge {iat:g} C, {a.strokes}-stroke")
    r.add("Formula", f"m_cyl = VE x MAP x Vcyl / (R x T) = {ve / 100:g} x {mp * 1000:g} Pa x {vcyl:.6g} m3 / ({R_AIR} x {tk:.2f} K)")
    r.add("Formula", f"g/s = m_cyl x cylinders x cycles/s = {m_cycle:.4f} g x {cyl} x {cps:.3f}")
    r.add("Result", f"air per cylinder per cycle {m_cycle:.4f} g ({m_cycle * 1000:.1f} mg)")
    r.add("Result", f"air flow {gs:.2f} g/s = {gs * 60 / LB_G:.2f} lb/min = {gs * 3.6:.1f} kg/h")
    if a.lam is not None:
        label, stoich, rho = get_fuel(a, stoich=True)
        lam = lambda_check(a.lam, a.fuel)
        fuel_mg = m_cycle * 1000 / (lam * stoich)
        fuel_inputs(r, label, stoich, rho)
        r.add("Formula", f"fuel = air / (lambda x stoich) = {m_cycle * 1000:.2f} mg / ({lam:g} x {stoich:.3f})")
        r.add("Result", f"fuel per cylinder per cycle {fuel_mg:.3f} mg, total {fuel_mg / 1000 * cyl * cps:.3f} g/s")
    elif a.fuel or a.stoich is not None:
        raise Fail("--fuel/--stoich are only used with --lambda (fuel flow); add --lambda or remove them.")
    r.add("Assumptions", f"dry air, R = {R_AIR}; VE is relative to the MAP and temperature given here "
                         "(a VE table is only valid for the definition its ECU uses)")
    if ve > 125 and a.strokes == 4:
        r.add("Warnings", "VE above 125% is rare for a four-stroke without boost; check MAP is absolute and VE is percent")
    return r


# ------------------------------------------------------------------ injector
def inj_size(a):
    n = check("--injectors", a.injectors, 1, 24)
    duty = pct("--max-duty", a.max_duty, 30, 100)
    air = a.air_gs is not None
    label, stoich, rho = get_fuel(a, stoich=air, density=True)
    if air and (a.lam is None or a.bsfc is not None):
        raise Fail("--air-gs needs --lambda (the richest WOT target) and does not use --bsfc.")
    if not air and (a.bsfc is None or a.lam is not None):
        raise Fail("--power needs --bsfc (0.55lb/hp/h or 335g/kwh) and does not use --lambda.")
    r = Report("injector size")
    fuel_inputs(r, label, stoich, rho)
    if not air:
        kw, _ = qty(a.power, POWER_KW, "--power")
        bs, _ = qty(a.bsfc, BSFC_GKWH, "--bsfc")
        check("power (kW)", kw, 1, 4000, "Crank power, with unit: 400hp or 300kw.")
        check("BSFC (g/kWh)", bs, 200, 1000, "Brake specific fuel consumption on this fuel, about 0.45-0.65 lb/hp/h on gasoline [assumed].")
        gs = kw * bs / 3600
        r.add("Inputs", f"power {a.power} ({kw:.1f} kW), BSFC {a.bsfc} ({bs:.1f} g/kWh)")
        r.add("Formula", f"fuel g/s = kW x BSFC / 3600 = {kw:.1f} x {bs:.1f} / 3600")
    else:
        lam = lambda_check(a.lam, a.fuel)
        gs = check("--air-gs", a.air_gs, 0.1, 5000, "Engine air flow in g/s.") / (lam * stoich)
        r.add("Inputs", f"air {a.air_gs:g} g/s, lambda {lam:g}")
        r.add("Formula", f"fuel g/s = air / (lambda x stoich) = {a.air_gs:g} / ({lam:g} x {stoich:.3f})")
    per = gs / n / (duty / 100)
    r.add("Inputs", f"{n} injectors, max duty {duty:g}%")
    r.add("Formula", f"per injector g/s = total / N / duty = {gs:.4f} / {n} / {duty / 100:g}")
    r.add("Result", f"total fuel {gs:.3f} g/s = {gs * 3600 / LB_G:.1f} lb/h")
    r.add("Result", f"required injector flow {per * 60 / rho:.1f} cc/min = {per * 3600 / LB_G:.1f} lb/h (of THIS fuel, at the pressure it is tested at)")
    rating = per * 60 / rho * math.sqrt(rho / RATING_DENSITY)
    r.add("Result", f"look for a rating of at least {rating:.0f} cc/min measured with gasoline or a similar test fluid "
                    f"({RATING_DENSITY:g} g/cc): a denser fuel flows fewer cc/min, by sqrt(density)")
    r.add("Assumptions", "flow is needed at rail-to-manifold pressure differential; convert rated flow with 'injector pressure'. "
                         "Round up to the next size. Dead time and the lowest usable pulse width are separate checks")
    if duty > 85:
        r.add("Warnings", "max duty above 85% leaves little margin; many tuners design to 80% or less [assumed]")
    return r


def inj_pressure(a):
    flow, unit = qty(a.flow, dict.fromkeys(FLOW_UNITS, 1.0), "--flow")
    rated, _ = qty(a.rated_dp, PRESSURE, "--rated-dp")
    actual, _ = qty(a.actual_dp, PRESSURE, "--actual-dp")
    check("--flow", flow, 0.1, 1e6, "Injector flow with its unit.")
    check("rated pressure differential (kPa)", rated, 10, 2000)
    check("actual pressure differential (kPa)", actual, 10, 20000, "Differential across the injector: rail minus manifold pressure if the regulator is not boost referenced.")
    ratio = math.sqrt(actual / rated)
    r = Report("injector flow at another pressure")
    r.add("Inputs", f"rated {a.flow} at {rated:.1f} kPa differential, actual {actual:.1f} kPa")
    r.add("Formula", f"flow = rated x sqrt(actual / rated) = {flow:g} x sqrt({actual:.1f} / {rated:.1f})")
    r.add("Result", f"multiplier {ratio:.4f}, flow {flow * ratio:.2f} {unit}")
    r.add("Assumptions", "flow ~ sqrt(pressure differential); ignores dead-time change and fuel viscosity")
    if not 0.5 <= actual / rated <= 2.0:
        r.add("Warnings", "pressure far from the rating: sqrt scaling and dead time get unreliable; use manufacturer data [assumed]")
    return r


def inj_duty(a):
    pw = check("--pw (ms)", a.pw, 0.05, 200, "Pulse width in milliseconds.")
    rpm = rpm_of(a.rpm)
    ev = check("--events", a.events, 1, 8, "Injections per injector per engine cycle: 1 sequential, 2 batch.")
    cyc = cycle_ms(rpm, a.strokes)
    d = pw * ev / cyc * 100
    if d > 100:
        raise Fail(f"duty would be {d:.0f}%: {ev} x {pw:g} ms does not fit in the {cyc:.1f} ms cycle. "
                   "Either the units or event count are wrong, or the injector is already fully open and too small.")
    r = Report("injector duty")
    r.add("Inputs", f"pulse width {pw:g} ms, {rpm:g} rpm, {a.strokes}-stroke, {ev} injection(s) per cycle")
    r.add("Formula", f"cycle = 60000 / rpm x {2 if a.strokes == 4 else 1} = {cyc:.3f} ms; duty = pw x events / cycle")
    r.add("Result", f"duty {d:.1f}%")
    r.add("Assumptions", "pulse width is the total commanded (includes dead time); batch fire = 2 events per cycle at half the fuel each")
    if d > 85:
        r.add("Warnings", "above 85% duty the injector is near its limit")
    return r


def inj_pw(a):
    ev = check("--events", a.events, 1, 8, "Injections per injector per engine cycle: 1 sequential, 2 batch.")
    flow = check("--flow (cc/min)", qty(a.flow, {"cc/min": 1.0}, "--flow")[0], 10, 20000)
    dead = check("--deadtime (ms)", a.deadtime, 0, 5, "Injector dead time at this voltage and pressure.")
    rpm = rpm_of(a.rpm)
    air = a.air_mg is not None
    if air == (a.lam is None):
        raise Fail("--air-mg needs --lambda; --fuel-mg does not use it.")
    label, stoich, rho = get_fuel(a, stoich=air, density=True)
    fmg = a.air_mg / (lambda_check(a.lam, a.fuel) * stoich) if air else a.fuel_mg
    check("fuel mg per cycle", fmg, 0.01, 5000, "Milligrams per cylinder per cycle.")
    r = Report("pulse width")
    fuel_inputs(r, label, stoich, rho)
    openms = fmg / ev / rho / flow * 60
    total = openms + dead
    cyc = cycle_ms(rpm, a.strokes)
    d = total * ev / cyc * 100
    r.add("Inputs", f"fuel {fmg:.3f} mg per cylinder per cycle, flow {flow:g} cc/min, dead time {dead:g} ms, {ev} event(s), {rpm:g} rpm, {a.strokes}-stroke")
    r.add("Formula", f"open = mg / events / density / flow x 60 = {fmg:.3f} / {ev} / {rho:g} / {flow:g} x 60; pw = open + dead time")
    r.add("Result", f"open time {openms:.3f} ms, pulse width {total:.3f} ms, duty {d:.1f}%, window per event {cyc / ev:.2f} ms")
    r.add("Assumptions", "--flow is for THIS fuel, not the gasoline rating; constant flow while open; dead time as given (it changes with battery voltage and pressure)")
    if d > 100:
        raise Fail(f"duty {d:.0f}% exceeds 100%: the injector cannot deliver this fuel at {rpm:g} rpm.")
    if openms < 1.0:
        r.add("Warnings", "open time below about 1 ms: injector flow is non-linear there [assumed]")
    return r


# ------------------------------------------------------------------ boost
def cmd_boost(a):
    baro = baro_of(a.baro)
    if a.boost is not None:
        boost, _ = qty(a.boost, PRESSURE, "--boost")
        p_man, given = baro + boost, f"boost {boost:.1f} kPa GAUGE (above atmosphere)"
    else:
        p_man, _ = qty(a.map, PRESSURE, "--map")
        boost, given = p_man - baro, f"manifold pressure {p_man:.1f} kPa ABSOLUTE"
    check("boost (kPa gauge)", boost, 0.5, 600, "Must be above atmosphere: --boost is gauge, --map is absolute and must exceed --baro. "
          "For a naturally aspirated engine use 'airflow'.")
    il = check("--inlet-loss (kPa)", a.inlet_loss, 0, 30, "Pressure lost before the compressor (filter, pipe).")
    cl = check("--ic-loss (kPa)", a.ic_loss, 0, 100, "Pressure lost between the compressor and the manifold.")
    amb = check("--ambient (C)", a.ambient, -40, 60)
    eta = pct("--comp-eff", a.comp_eff, 30, 90) / 100
    gamma = check("--gamma", a.gamma, 1.2, 1.45, "Ratio of specific heats of air, about 1.4.")
    if a.ic_coolant is not None and a.ic_eff is None:
        raise Fail("--ic-coolant is only used with --ic-eff; add --ic-eff or remove it.")
    if (a.ref_temp_k is not None or a.ref_press_kpa is not None) and a.mass_flow is None:
        raise Fail("--ref-temp-k/--ref-press-kpa are only used with --mass-flow; add it or remove them.")
    p_in = baro - il
    p_out = p_man + cl
    pr = p_out / p_in
    check("pressure ratio", pr, 1.0, 6.0, "More than 6 from one stage needs a deliberate design.")
    k = (gamma - 1) / gamma
    tin = amb + C_K
    tout = tin * (1 + (pr ** k - 1) / eta)
    tafter = tout
    r = Report("boost and charge temperature")
    r.add("Inputs", f"{given}, baro {baro:g} kPa, inlet loss {il:g}, post-compressor loss {cl:g}, ambient {amb:g} C, compressor efficiency {eta * 100:g}%")
    r.add("Formula", f"PR = (manifold + loss) / (baro - inlet loss) = {p_out:.1f} / {p_in:.1f} = {pr:.4f}")
    r.add("Formula", f"T_out = T_in x (1 + (PR^((g-1)/g) - 1) / eff) = {tin:.2f} x (1 + ({pr:.4f}^{k:.4f} - 1) / {eta:g}), g = {gamma:g}")
    r.add("Result", f"manifold absolute pressure {p_man:.1f} kPa (boost {boost:.1f} kPa gauge); compressor outlet {tout - C_K:.1f} C")
    if a.ic_eff is not None:
        e = pct("--ic-eff", a.ic_eff, 0, 100) / 100
        cool = tin if a.ic_coolant is None else check("--ic-coolant (C)", a.ic_coolant, -40, 120) + C_K
        tafter = tout - e * (tout - cool)
        r.add("Formula", f"T_after = T_out - eff x (T_out - T_coolant) = {tout:.2f} - {e:g} x ({tout:.2f} - {cool:.2f})")
        r.add("Result", f"after intercooler {tafter - C_K:.1f} C")
    else:
        r.add("Warnings", "no --ic-eff given: charge temperature shown is the compressor outlet")
    r.add("Formula", "density ratio = (P_manifold / T_charge) / (baro / T_ambient)")
    r.add("Result", f"air density {(p_man / tafter) / (baro / tin):.3f} x ambient at the manifold (naturally aspirated at the same VE = 1.000)")
    if a.mass_flow is not None:
        if a.ref_temp_k is None or a.ref_press_kpa is None:
            raise Fail("corrected flow needs --ref-temp-k and --ref-press-kpa: the reference conditions printed on YOUR compressor map "
                       "(vendors differ).")
        w = check("--mass-flow (g/s)", qty(a.mass_flow, FLOW_MASS_GS, "--mass-flow")[0], 1, 2000)
        tref = check("--ref-temp-k", a.ref_temp_k, 250, 330, "Kelvin, not Celsius.")
        pref = check("--ref-press-kpa", a.ref_press_kpa, 50, 110, "Absolute kPa.")
        wc = w * math.sqrt(tin / tref) / (p_in / pref)
        r.add("Formula", f"W_corr = W x sqrt(T_in / T_ref) / (P_in / P_ref) = {w:g} x sqrt({tin:.2f} / {tref:g}) / ({p_in:.1f} / {pref:g})")
        r.add("Result", f"corrected flow {wc:.2f} g/s = {wc * 60 / LB_G:.2f} lb/min (plot this against the map's PR, in the map's flow unit)")
    r.add("Assumptions", "compressor inlet temperature = ambient (no heat soak); isentropic efficiency is a single number, "
                         "read it off the map at this flow and PR; intercooler coolant = ambient unless --ic-coolant; "
                         "gamma 1.4 is the cold-air textbook value")
    return r


# ------------------------------------------------------------------ VE correction
def cmd_ve(a):
    old = pct("--old-ve", a.old_ve, 10, 200)
    meas, tgt = lambda_check(a.measured_lambda), lambda_check(a.target_lambda)
    trim = pct("--trim (percent)", a.trim, -30, 30) if a.trim else 0.0
    limit = check("--max-change (percent)", a.max_change, 1, 50)
    new = old * (1 + trim / 100) * meas / tgt
    change = (new / old - 1) * 100
    r = Report("VE correction")
    r.add("Inputs", f"old VE {old:g}%, measured lambda {meas:g}, target {tgt:g}, trim {trim:+g}%, limit {limit:g}%")
    r.add("Formula", f"new VE = old x (1 + trim) x measured / target = {old:g} x {1 + trim / 100:g} x {meas:g} / {tgt:g}")
    if abs(change) > limit:
        raise Fail(f"proposed VE change {change:+.1f}% exceeds the {limit:g}% limit (new VE {new:.1f}). Do not apply it: "
                   "an error this large usually has another cause: check the "
                   "sensor, steady state, fuel pressure and injector data first. Raise --max-change only on purpose."
                   + (" The engine is far too lean here: stay out of this cell until it is fixed." if meas > tgt * 1.05 else ""))
    check("new VE", new, 10, 200, "Result is implausible.")
    r.add("Result", f"new VE {new:.2f}% ({change:+.2f}%)")
    r.add("Assumptions", "fuel delivered scales with VE; measured lambda is steady-state, delay-corrected and from a wideband "
                         "set to the right fuel; a lean reading raises VE. For MAF or alpha-N the same ratio applies to that table")
    if change < -limit / 2:
        r.add("Warnings", f"removes fuel by over half the {limit:g}% limit: at high load apply half, re-measure, repeat")
    elif change > limit / 2:
        r.add("Warnings", "the cell needs much more fuel: apply all of it before any load here, and find out why")
    return r


# ------------------------------------------------------------------ piston, knock, crank angle
def pis_speed(a):
    stroke = check("--stroke (mm)", a.stroke, 10, 400, "Millimetres, not cm or inches.")
    rpm = rpm_of(a.rpm)
    v = 2 * stroke / 1000 * rpm / 60
    r = Report("mean piston speed")
    r.add("Inputs", f"stroke {stroke:g} mm, {rpm:g} rpm")
    r.add("Formula", f"Sp = 2 x stroke x rpm / 60 = 2 x {stroke / 1000:g} m x {rpm:g} / 60")
    r.add("Result", f"{v:.2f} m/s")
    r.add("Assumptions", "mean, not peak; what limit is safe depends on the build, so see references/limits.md (no limit is asserted here)")
    if v > 30:
        r.add("Warnings", "above 30 m/s is outside normal engines: check stroke and rpm")
    return r


def pis_knock(a):
    bore = check("--bore (mm)", a.bore, 20, 250, "Millimetres.")
    temp = check("--gas-temp-k", a.gas_temp_k, 500, 3500, "Kelvin, not Celsius.")
    gamma = check("--gamma", a.gamma, 1.2, 1.45, "Ratio of specific heats of the burned gas, about 1.3.")
    gas_r = check("--gas-r", a.gas_r, 250, 320, "Gas constant in J/(kg K), about 287.")
    c = math.sqrt(gamma * gas_r * temp)
    r = Report("knock frequency estimate")
    r.add("Inputs", f"bore {bore:g} mm, gas {temp:g} K, gamma {gamma:g}, R {gas_r:g} J/(kg K)")
    r.add("Formula", f"c = sqrt(gamma x R x T) = {c:.1f} m/s; f(m,n) = root(m,n) x c / (pi x bore)")
    for m_, n_, root in BESSEL:
        r.add("Result", f"mode ({m_},{n_}) root {root}: {root * c / (math.pi * bore / 1000):.0f} Hz")
    r.add("Assumptions", "Draper's equation for a flat cylinder of the bore diameter, as used in SAE 2014-01-1272 (Sandia); gas temperature [assumed] is a rough burned-gas value and moves the answer "
                         "by about +-7% for +-300 K. Use it to place a knock filter, then confirm on a real "
                         "knock-sensor spectrum. Pre-ignition and block resonances are not covered")
    return r


def pis_deg2ms(a):
    rpm = rpm_of(a.rpm)
    cyc = cycle_deg(a.strokes)
    deg = check("--deg", a.deg, 0, cyc, f"One {a.strokes}-stroke cycle is {cyc} crank degrees.")
    ms = deg / 360 * 60000 / rpm
    r = Report("crank degrees to time")
    r.add("Inputs", f"{deg:g} crank degrees at {rpm:g} rpm")
    r.add("Formula", f"ms = deg / 360 x 60000 / rpm = {deg:g} / 360 x 60000 / {rpm:g}")
    r.add("Result", f"{ms:.3f} ms ({ms / cycle_ms(rpm, a.strokes) * 100:.1f}% of a {a.strokes}-stroke cycle)")
    return r


def pis_ms2deg(a):
    rpm = rpm_of(a.rpm)
    ms = check("--ms", a.ms, 0, 1000, "Milliseconds.")
    deg = ms * rpm * 6 / 1000
    if deg > cycle_deg(a.strokes):
        raise Fail(f"{ms:g} ms at {rpm:g} rpm is {deg:.0f} crank degrees, more than one {a.strokes}-stroke cycle ({cycle_deg(a.strokes)}).")
    r = Report("time to crank degrees")
    r.add("Inputs", f"{ms:g} ms at {rpm:g} rpm")
    r.add("Formula", f"deg = ms x rpm x 6 / 1000 = {ms:g} x {rpm:g} x 6 / 1000")
    r.add("Result", f"{deg:.2f} crank degrees")
    return r


# ------------------------------------------------------------------ fuel switch
def cmd_fuelswitch(a):
    if (a.pw is None) != (a.deadtime is None):
        raise Fail("--pw and --deadtime go together: the dead time is not scaled, so it must be given.")
    table = fuel_table(a.overrides)
    f1, s1, d1 = resolve_fuel(a.src, table)
    f2, s2, d2 = resolve_fuel(a.dst, table)
    mass = s1 / s2
    vol = mass * d1 / d2
    time = mass * math.sqrt(d1 / d2)  # at equal pressure, mass flow through an orifice ~ sqrt(density)
    r = Report("fuel switch at equal lambda")
    r.add("Inputs", f"from {f1}: stoich {s1:.3f}, {d1:.4f} g/cc; to {f2}: stoich {s2:.3f}, {d2:.4f} g/cc")
    r.add("Formula", f"mass multiplier = stoich_from / stoich_to = {s1:.3f} / {s2:.3f}")
    r.add("Formula", f"volume multiplier = mass x density_from / density_to = {mass:.4f} x {d1:.4f} / {d2:.4f}")
    r.add("Formula", f"open time multiplier = mass x sqrt(density_from / density_to) = {mass:.4f} x sqrt({d1:.4f} / {d2:.4f})")
    r.add("Result", f"fuel mass x{mass:.3f}, fuel volume (pump, tank) x{vol:.3f}, injector open time x{time:.3f}")
    if a.pw is not None:
        pw = check("--pw (ms)", a.pw, 0.05, 200, "Pulse width in milliseconds.")
        dead = check("--deadtime (ms)", a.deadtime, 0, 5, "Injector dead time in milliseconds.")
        if dead >= pw:
            raise Fail("--deadtime is not below --pw.")
        r.add("Result", f"pulse width {pw:g} ms -> {(pw - dead) * time + dead:.3f} ms (dead time {dead:g} ms kept)")
    r.add("Assumptions", "same lambda, same injectors and pressure difference; ideal volume mixing for eNN; "
                         "pump ethanol content varies, measure it; injectors are rated on a test fluid; "
                         "it is a starting point: re-tune with a wideband")
    if time > 1.25:
        r.add("Warnings", "injector capacity needed rises by the open time factor: check duty at peak with 'injector duty'")
    return r


# ------------------------------------------------------------------ command line
def finite(text: str) -> float:
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a number")
    if not math.isfinite(v):
        raise argparse.ArgumentTypeError(f"'{text}' is not a finite number")
    return v


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="engine_calc.py", description=__doc__.split("\n\n")[0])
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--set", dest="overrides", action="append", metavar="NAME.KEY=VALUE",
                        help="override a fuel property for this run: gasoline.stoich=14.5 or ethanol.density=0.79 (repeatable)")
    top = ap.add_subparsers(dest="cmd", required=True)

    def leaf(parent, name, fn, help, **kw):
        p = parent.add_parser(name, parents=[common], help=help, description=help, **kw)
        p.set_defaults(func=fn)
        return p

    def group(name, help):
        return top.add_parser(name, help=help).add_subparsers(dest="mode", required=True, metavar="MODE")

    def req(p, flag, help, type=finite, **kw):
        p.add_argument(flag, type=type, required=True, help=help, **kw)

    def strokes(p):
        p.add_argument("--strokes", type=int, choices=(2, 4), required=True, help="2 or 4 (strokes per cycle)")

    u = group("units", "pressure | temp | flow conversion")
    p = leaf(u, "pressure", cmd_pressure, "convert pressure and gauge/absolute")
    p.add_argument("value", help="pressure with unit: 15psi, 1.2bar, 100kpa")
    p.add_argument("--kind", choices=("abs", "gauge"), required=True, help="is the value absolute (0 = vacuum) or gauge (0 = atmosphere)?")
    p.add_argument("--baro", type=finite, help="barometric pressure in absolute kPa (101.3 at sea level); needed for gauge")
    leaf(u, "temp", cmd_temp, "convert temperature").add_argument("value", help="temperature with unit letter: 90c, 194f, 363k")
    p = leaf(u, "flow", cmd_flow, "convert mass and volume flow")
    p.add_argument("value", help="flow with unit: g/s, g/min, kg/h, lb/min, lb/h, cc/min (440cc/min)")
    add_fuel_args(p, stoich=False)

    p = leaf(top, "lambda", cmd_lambda, "lambda <-> AFR for a fuel")
    x = p.add_mutually_exclusive_group(required=True)
    x.add_argument("--lambda", dest="lam", type=finite, help="lambda, about 1.0 at stoich (not AFR)")
    x.add_argument("--afr", type=finite, help="air-fuel ratio, mass of air per mass of fuel (12.5)")
    add_fuel_args(p, density=False)

    p = leaf(top, "airflow", cmd_airflow, "air mass per cylinder per cycle and engine air flow")
    req(p, "--displacement", "total engine displacement in litres (2.0, not 2000 cc)")
    req(p, "--cylinders", "number of cylinders (count)", int)
    req(p, "--rpm", "engine speed in rpm")
    req(p, "--ve", "volumetric efficiency in percent (85, not 0.85)")
    req(p, "--map", "manifold ABSOLUTE pressure with unit: 100kpa, 1.5bar, 14.5psi", str)
    req(p, "--iat", "charge temperature at the port in degrees C")
    strokes(p)
    p.add_argument("--lambda", dest="lam", type=finite, help="also print fuel flow at this lambda (needs --fuel or --stoich)")
    add_fuel_args(p, density=False)

    i = group("injector", "size | pressure | duty | pw")
    p = leaf(i, "size", inj_size, "injector flow needed for a fuel demand")
    x = p.add_mutually_exclusive_group(required=True)
    x.add_argument("--power", help="crank power with unit: 400hp or 300kw (with --bsfc)")
    x.add_argument("--air-gs", type=finite, help="engine air flow in g/s (with --lambda)")
    p.add_argument("--bsfc", help="brake specific fuel consumption with unit: 0.55lb/hp/h or 335g/kwh")
    p.add_argument("--lambda", dest="lam", type=finite, help="richest wanted lambda at peak (with --air-gs)")
    req(p, "--injectors", "number of injectors (count)", int)
    p.add_argument("--max-duty", type=finite, default=80.0, help="highest allowed duty in percent, default 80")
    add_fuel_args(p)
    p = leaf(i, "pressure", inj_pressure, "injector flow at another pressure differential")
    req(p, "--flow", "rated flow with unit: 440cc/min, 42lb/h", str)
    req(p, "--rated-dp", "pressure differential of the rating with unit: 3bar, 43.5psi, 300kpa", str)
    req(p, "--actual-dp", "pressure differential in use (rail minus manifold) with unit", str)
    p = leaf(i, "duty", inj_duty, "duty cycle from pulse width")
    req(p, "--pw", "total pulse width in ms")
    req(p, "--rpm", "engine speed in rpm")
    req(p, "--events", "injections per injector per engine cycle (count): 1 sequential, 2 batch", int)
    strokes(p)
    p = leaf(i, "pw", inj_pw, "pulse width from fuel mass and injector flow")
    x = p.add_mutually_exclusive_group(required=True)
    x.add_argument("--fuel-mg", type=finite, help="fuel per cylinder per cycle in mg")
    x.add_argument("--air-mg", type=finite, help="air per cylinder per cycle in mg (with --lambda)")
    p.add_argument("--lambda", dest="lam", type=finite, help="target lambda (with --air-mg)")
    req(p, "--flow", "injector flow for THIS fuel with unit: 440cc/min", str)
    req(p, "--deadtime", "injector dead time in ms")
    req(p, "--rpm", "engine speed in rpm")
    req(p, "--events", "injections per injector per engine cycle (count)", int)
    strokes(p)
    add_fuel_args(p)

    p = leaf(top, "boost", cmd_boost, "pressure ratio, compressor and charge temperature, density")
    x = p.add_mutually_exclusive_group(required=True)
    x.add_argument("--boost", help="boost as GAUGE pressure with unit: 15psi, 1bar, 100kpa")
    x.add_argument("--map", help="manifold ABSOLUTE pressure with unit: 200kpa, 29psi")
    req(p, "--baro", "barometric pressure in absolute kPa (101.3 at sea level)")
    req(p, "--ambient", "ambient (compressor inlet) temperature in degrees C")
    req(p, "--comp-eff", "compressor isentropic efficiency in percent, from the map (72)")
    p.add_argument("--inlet-loss", type=finite, default=0.0, help="pressure lost before the compressor in kPa, default 0")
    p.add_argument("--ic-loss", type=finite, default=0.0, help="pressure lost from compressor to manifold in kPa, default 0")
    p.add_argument("--ic-eff", type=finite, help="intercooler effectiveness in percent (70)")
    p.add_argument("--ic-coolant", type=finite, help="intercooler coolant inlet temperature in degrees C (with --ic-eff), default ambient")
    p.add_argument("--gamma", type=finite, default=GAMMA_AIR, help="ratio of specific heats, 1.2 to 1.45, default 1.4")
    p.add_argument("--mass-flow", help="compressor air flow with mass unit (40lb/min, 30g/s) for corrected flow")
    p.add_argument("--ref-temp-k", type=finite, help="map reference temperature in K (with --mass-flow)")
    p.add_argument("--ref-press-kpa", type=finite, help="map reference pressure in absolute kPa (with --mass-flow)")

    p = leaf(top, "ve", cmd_ve, "VE correction from a lambda error")
    req(p, "--old-ve", "current VE in percent (80)")
    req(p, "--measured-lambda", "measured lambda (not AFR)")
    req(p, "--target-lambda", "target lambda (not AFR)")
    p.add_argument("--trim", type=finite, default=0.0, help="fuel trim in percent the ECU applied while measuring, + adds fuel; default 0")
    p.add_argument("--max-change", type=finite, default=15.0, help="largest accepted change in percent, default 15")

    m = group("piston", "speed | knock | deg2ms | ms2deg")
    p = leaf(m, "speed", pis_speed, "mean piston speed")
    req(p, "--stroke", "stroke in mm")
    req(p, "--rpm", "engine speed in rpm")
    p = leaf(m, "knock", pis_knock, "knock resonance frequency estimate")
    req(p, "--bore", "bore in mm")
    p.add_argument("--gas-temp-k", type=finite, default=KNOCK_T, help="mean burned-gas temperature in K, default %(default)s")
    p.add_argument("--gamma", type=finite, default=KNOCK_GAMMA, help="burned-gas ratio of specific heats, 1.2 to 1.45, default %(default)s")
    p.add_argument("--gas-r", type=finite, default=KNOCK_R, help="burned-gas constant in J/(kg K), 250 to 320, default %(default)s")
    p = leaf(m, "deg2ms", pis_deg2ms, "crank degrees to milliseconds")
    req(p, "--rpm", "engine speed in rpm")
    req(p, "--deg", "crank angle in degrees (within one cycle)")
    strokes(p)
    p = leaf(m, "ms2deg", pis_ms2deg, "milliseconds to crank degrees")
    req(p, "--rpm", "engine speed in rpm")
    req(p, "--ms", "time in milliseconds")
    strokes(p)

    p = leaf(top, "fuelswitch", cmd_fuelswitch, "pulse width multiplier between two fuels at equal lambda")
    p.add_argument("--from", dest="src", required=True, help="current fuel: gasoline, ethanol, ... or eNN")
    p.add_argument("--to", dest="dst", required=True, help="new fuel: gasoline, ethanol, ... or eNN")
    p.add_argument("--pw", type=finite, help="current pulse width in ms (with --deadtime)")
    p.add_argument("--deadtime", type=finite, help="injector dead time in ms (with --pw)")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        report = a.func(a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ArithmeticError, ValueError):
        print("error: a value is out of numeric range; check the units.", file=sys.stderr)
        return 2
    report.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
