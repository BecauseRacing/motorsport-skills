"""Tests for plugins/ecu/skills/bmw-ms45/scripts/ms45_log.py.

Every log, XDF and image here is synthetic. The channel names, units and steps are those of the two public ADX files,
the item names and storage scalings those of the public XDF files. None of the logs was recorded from a car, so these
tests show that the script reads the formats as understood and finds planted faults, not that its thresholds suit a car.
"""

from __future__ import annotations

import contextlib
import io
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms45/scripts"
sys.path.insert(0, str(SCRIPTS))

import ms45_log as ml  # noqa: E402

HZ = 20
# channel: ADX id, title, unit, step, lowest value
ADX = {
    "rpm": ("ENGINESPEED", "Engine Speed", "rpm", 32, 0), "load": ("LOAD(MG/STK)", "Load (mg/stk)", "mg/stk", 0.021194458, 0),
    "maf": ("MASSAIRFLOW", "Mass Air Flow", "kg/hr", 0.03125, 0), "mafv": ("MAFVOLTAGE", "MAF Voltage", "V", 0.01953, 0),
    "pedal": ("PVS", "Accelerator Pedal", "%", 0.390625, 0), "tps": ("THROTTLEPOSITI", "Throttle Position", "\u00b0", 1.8671875, 0),
    "iga": ("IGNITIONTIMING", "Ignition Timing - Cyl 1", "\u00b0KW", 0.001953125, -64),
    "ti": ("INJECTIONTIME-", "Injection Time - Cyl 1", "ms", 0.004, 0),
    "stft1": ("STFTBANK1", "STFT Bank 1", "%", 0.78125, -100), "stft2": ("STFTBANK2", "STFT Bank 2", "%", 0.78125, -100),
    "afr1": ("AFR-BANK1", "AFR - Bank 1", "AFR", 14.7 / 32768, 0), "afr2": ("AFR-BANK2", "AFR - Bank 2", "AFR", 14.7 / 32768, 0),
    "cam_in": ("INTAKEVANOS", "Intake Vanos", "\u00b0KW", 0.375, 60), "cam_ex": ("EXHAUSTVANOS", "Exhaust Vanos", "\u00b0KW", 0.375, -136),
    "clt": ("TCO", "Coolant Temp", "C", 0.75, -48), "iat": ("INTAKEAIRTEMP", "Intake Air Temp", "C", 0.75, -48),
    "oil": ("OILTEMPERATURE", "Oil Temperature", "C", 1, -40), "vb": ("BATTERYVOLTAGE", "Battery Voltage", "V", 0.1015625, 0),
    "amp": ("AMP", "Ambient Pressure", "hpa", 21.2265625, 0), "gear": ("GEAR", "Gear", "", 1, 0),
    "vs": ("VEHICLESPEED", "Vehicle Speed", "km/h", 1, 0),
    **{f"k{c}": (f"KNOCKVOLTAGE{c}", f"Knock voltage - Cyl {c}", "V", 0.01953, 0) for c in range(1, 7)},
}
RPM = [1024, 2048, 3072, 4096, 5024, 6016]
LOAD = [100, 200, 300, 400, 500, 600]
MAF_STEP, LAMB_STEP = 0.021195, 0.000977


# ---------------------------------------------------------------------------- synthetic XDF and image

class Definition:
    """A 116K partial with the maps that the log script reads, and its XDF. Values are given in physical units."""

    def __init__(self, family="4560BO00", title="Siemens MS45.0 456BO02S Partial"):
        self.data, self.items, self.at = bytearray(0x1D000), [], 0x1000
        self.data[0x10:0x21] = f"004{family}S0LK2B".encode()
        self.title = title
        self.rpm = self.points(RPM, 1, 32)
        self.load = self.points(LOAD, 2, MAF_STEP)

    def put(self, values, size, step, low=0.0):
        """Store big-endian; the address. Larger values start at an even address, as in the real files."""
        self.at += self.at % 2 if size > 1 else 0
        at = self.at
        for v in values:
            self.data[self.at:self.at + size] = round((v - low) / step).to_bytes(size, "big")
            self.at += size
        return at

    def points(self, values, size, step):
        """Axis points, with their number stored in front of them as in the real files."""
        self.put([len(values)], size, 1)
        return self.put(values, size, step)

    def axis(self, key, at, count, bits, step, unit):
        if at is None:
            return f'<XDFAXIS id="{key}"><units>-</units><indexcount>1</indexcount><LABEL index="0" value=""/></XDFAXIS>'
        return (f'<XDFAXIS id="{key}"><EMBEDDEDDATA mmedaddress="0x{at:X}" mmedelementsizebits="{bits}"/><units>{unit}</units>'
                f'<indexcount>{count}</indexcount><MATH equation="{step} * X"><VAR id="X"/></MATH></XDFAXIS>')

    def map(self, name, value, step=0.375, low=-35.625, size=1, turned=False):
        """value(rpm, load) over the common axes; turned: rpm is the x axis."""
        n, m = self.axis("{}", self.rpm, len(RPM), 8, 32, "rpm"), self.axis("{}", self.load, len(LOAD), 16, MAF_STEP, "mg/stk")
        points = [value(r, v) for v in LOAD for r in RPM] if turned else [value(r, v) for r in RPM for v in LOAD]
        x, y = (n, m) if turned else (m, n)
        self.table(name, points, len(RPM), step, low, size, x.format("x") + y.format("y"))

    def curve(self, name, value, step, low=0.0, size=1):
        self.table(name, [value(r) for r in RPM], 1, step, low, size,
                   self.axis("x", self.rpm, len(RPM), 8, 32, "rpm") + self.axis("y", None, 1, 8, 1, ""))

    def table(self, name, values, rows, step, low, size, axes):
        at = self.put(values, size, step, low)
        self.items.append(f'<XDFTABLE uniqueid="0x0"><title>{name}</title>{axes}<XDFAXIS id="z"><EMBEDDEDDATA mmedaddress="0x{at:X}" '
                          f'mmedelementsizebits="{8 * size}" mmedrowcount="{rows}" mmedcolcount="{len(values) // rows}"/>'
                          f'<MATH equation="{step} * X + {low}"><VAR id="X"/></MATH></XDFAXIS></XDFTABLE>')

    def constant(self, name, value, step=1.0, low=0.0, size=2):
        at = self.put([value], size, step, low)
        self.items.append(f'<XDFCONSTANT uniqueid="0x0"><title>{name}</title><EMBEDDEDDATA mmedaddress="0x{at:X}" mmedelementsizebits='
                          f'"{8 * size}"/><MATH equation="{step} * X + {low}"><VAR id="X"/></MATH></XDFCONSTANT>')

    def write(self, folder):
        xdf, image = folder / "car.xdf", folder / "car.bin"
        xdf.write_text(f'<XDFFORMAT version="1.70"><XDFHEADER><deftitle>{self.title}</deftitle><BASEOFFSET offset="0" subtract="0"/>'
                       '<DEFAULTS signed="0" lsbfirst="1"/></XDFHEADER>' + "".join(self.items) + "</XDFFORMAT>", encoding="utf-8")
        image.write_bytes(self.data)
        return ["--xdf", str(xdf), "--bin", str(image)]


def ron98(n, m):
    return 34 - m * 0.04 + n * 0.0015


def curve(volts):
    """Air mass of a voltage; the end is 1024 kg/h less one count."""
    return min(1024 * (volts / 4.98) ** 3, 1023.984375)


def cam_in(n, m):
    return 126 - m * 0.05


def cam_ex(n, m):
    return -105 + m * 0.02


def definition(folder, family="4560BO00", title="Siemens MS45.0 456BO02S Partial", cylinders=None):
    """cylinders: the names and values of the injection time factor of the cylinders, as {name: values}."""
    d = Definition(family, title)
    for name, values in (cylinders or {}).items():
        d.table(name, values, 1, 0.0078125, 0, 1, d.axis("x", None, 1, 8, 1, "") + d.axis("y", None, 1, 8, 1, ""))
    d.map("ip_iga_bas_ron_98__n__maf", ron98)
    d.map("ip_iga_bas_ron_91__n__maf", lambda n, m: ron98(n, m) - (6 if m >= 300 else 0))
    d.map("ip_mff_cor_1", lambda n, m: 1.1, 0.0009765625, 0, 2, turned=True)
    d.map("ip_lamb_bas_1", lambda n, m: 1.0, 0.00006103515625, 0, 2)
    d.curve("ip_lamb_fl__n", lambda n: 0.88, LAMB_STEP, 0, 2)
    d.curve("ip_pv_max_fl__n", lambda n: 80.078125, 0.390625)
    d.curve("ip_eff_vol_slop_max", lambda n: 575 * n / 5555.6 / 1000, 0.000184, 0, 2)
    for k in (1, 2):
        d.map(f"ip_cam_sp_{k}_in_pl__n__maf_ivvt", cam_in, 0.375, 60)
        d.map(f"ip_cam_sp_{k}_ex_pl__n__maf_ivvt", cam_ex, 0.375, -136)
        d.curve(f"ip_cam_sp_{k}_in_fl__n", lambda n: cam_in(n, 550), 0.375, 60)
        d.curve(f"ip_cam_sp_{k}_ex_fl__n", lambda n: cam_ex(n, 550), 0.375, -136)
    for name, value, step, low in (("c_cam_ini_in", 126, 0.375, 60), ("c_cam_ini_ex", -104.875, 0.375, -136), ("c_vb_min_ivvt", 10.5, 0.1, 0),
                                   ("c_toil_sub_diag", 145, 1, -40), ("c_tia_sub_tol", 60, 0.75, -48), ("c_tia_sub_bol", 0, 0.75, -48),
                                   ("c_n_min_fl_dly", 1216, 32, 0), ("c_vs_max", 250, 1, 0)):
        d.constant(name, value, step, low)
    if family.startswith("4560"):
        d.constant("c_lam_max", 30.0, 0.0015259, -50)
        d.constant("c_lam_min", -28.0, 0.0015259, -50)
    else:
        d.constant("c_lam_out_max", 28.0, 0.0015259, -50)
        d.constant("c_lam_out_min", -25.0, 0.0015259, -50)
    # injection time of drive(): load x 0.0225 / lambda + 0.6 = load x 0.06726 / lambda x 1.1 x 0.3041 + 0.6
    d.constant("c_mff_fac", 0.07053, 0.000002)
    d.constant("c_fac_mff_ti_stnd_1", 0.3041, 0.000006)
    volts, stub = d.points([6, 10, 14, 18], 1, 0.1), d.points([3, 6], 1, 1)
    d.table("ip_ti_add_dly", [4.0, 4.0, 1.2, 1.2, 0.6, 0.6, 0.4, 0.4], 4, 0.004, 0, 2,
            d.axis("x", stub, 2, 8, 1, "hPa") + d.axis("y", volts, 4, 8, 0.1, "V"))
    axes = d.axis("x", None, 1, 8, 1, "") + d.axis("y", None, 1, 8, 1, "")
    d.table("id_maf_tab", [curve(i * 0.01953) for i in range(256)], 16, 0.015625, 0, 2, axes)
    short = d.points([round(v / 5.447) for v in LOAD], 1, 1)  # one-byte load axis that the definition gives the two-byte factor
    d.table("ip_fac_thd_knk_0__n__maf", [1.0] * 36, 6, 0.0078125, 0, 1,
            d.axis("x", short, 6, 8, MAF_STEP, "mg/stk") + d.axis("y", d.rpm, 6, 8, 32, "rpm"))
    at = d.put([6528] * 9, 2, 1)
    d.items.append(f'<XDFTABLE uniqueid="0x0"><title>id_n_max_mt</title><XDFAXIS id="z"><EMBEDDEDDATA mmedaddress="0x{at:X}" '
                   'mmedelementsizebits="16" mmedrowcount="1" mmedcolcount="9"/><MATH equation="X"><VAR id="X"/></MATH></XDFAXIS></XDFTABLE>')
    return d.write(folder)


# ---------------------------------------------------------------------------- synthetic logs

def drive(seed=1):
    """Two minutes with a warm engine: idle, three cruise points with slow pedal movement, a pull in third gear and an overrun, twice.
    Rows in physical units, before the steps of the ADX."""
    rnd, rows = random.Random(seed), []

    def add(seconds, rpm, load, pedal, cut=False, full=False):
        for i in range(int(seconds * HZ)):
            x = i / max(seconds * HZ - 1, 1)
            n = rpm[0] + (rpm[1] - rpm[0]) * x + rnd.uniform(-12, 12)
            m = (load[0] + (load[1] - load[0]) * x) * rnd.uniform(0.995, 1.005)
            lam = 1.9 if cut and i > 5 else 0.88 if full and i > 5 else 1.0
            rows.append({
                "t": len(rows) / HZ, "rpm": n, "load": m, "maf": m * n / 5555.6, "mafv": 4.98 * (m * n / 5555.6 / 1024) ** (1 / 3),
                "pedal": pedal, "tps": 84 if full else 4 + pedal * 0.6, "iga": ron98(n, m) - 0.5 + rnd.uniform(-0.4, 0.4),
                "ti": 0.0 if cut else m * 0.0225 / lam * 1.0 + 0.6, "stft1": 0 if cut or full else rnd.uniform(-3, 3),
                "stft2": 0 if cut or full else rnd.uniform(-3, 3), "afr1": 14.7 * lam * rnd.uniform(0.99, 1.01),
                "afr2": 14.7 * lam * rnd.uniform(0.99, 1.01), "cam_in": cam_in(n, min(m, 600)), "cam_ex": cam_ex(n, min(m, 600)),
                "clt": 90 + rnd.uniform(-1, 1), "iat": 30 + rnd.uniform(-1, 1), "oil": 95 + rnd.uniform(-1, 1), "vb": 14.0, "amp": 1000,
                "gear": 3, "vs": n / 60, **{f"k{c}": (0.4 + 0.05 * c + n / 5000) * rnd.uniform(0.9, 1.1) for c in range(1, 7)}})
    for _ in range(2):
        add(8, (700, 700), (90, 90), 0)
        add(10, (1500, 2100), (180, 220), 12)
        add(10, (2100, 3000), (240, 300), 20)
        add(12, (3000, 2000), (300, 200), 18)
        add(10, (2500, 6300), (560, 590), 100, full=True)
        add(5, (6000, 2500), (60, 60), 0, cut=True)
        add(5, (2000, 1500), (180, 170), 12)
    return rows


def save(path, rows, by=1, sep=",", decimal=".", units=False, extra=(), drop=()):
    """The rows as TunerPro would export them: names from the ADX (by 0: ids, 1: titles), values in its steps."""
    keys = [k for k in ADX if k in rows[0] and k not in drop]
    lines = [sep.join(["Time"] + [ADX[k][by] for k in keys] + list(extra))]
    if units:
        lines.append(sep.join(["s"] + [ADX[k][2] for k in keys] + [""] * len(extra)))
    for r in rows:
        cells = [f"{r['t']:.3f}"]
        for k in keys:
            step, low = ADX[k][3:]
            cells.append(f"{low + round((r[k] - low) / step) * step:.5f}" if r[k] is not None else "")
        lines.append(sep.join(c.replace(".", decimal) for c in cells + [f"{r[k]:.4f}" for k in extra]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def change(rows, start=0.0, end=1e9, **values):
    """Overwrite channels between two times; a value may be a function of the row."""
    for r in rows:
        if start <= r["t"] < end:
            r.update({k: v(r) if callable(v) else v for k, v in values.items()})
    return rows


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def log(self, rows, **how):
        return save(self.dir / "log.csv", rows, **how)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ml.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def json_cli(self, *args, codes=(0, 1)):
        code, out, err = self.run_cli(*args, "--json")
        self.assertIn(code, codes, err)
        return json.loads(out)

    def events(self, rows, *args, ecu=True, family=None, **how):
        """(events that are problems, all, notes)"""
        what = (("4570LO00", "Siemens MS45.1 457LO02S Partial") if family == "ms45.1" else ()) if ecu else None
        out = self.json_cli("events", self.log(rows, **how), "--all", *(definition(self.dir, *what) if ecu else ()), *args)
        return [e for e in out["events"] if e["problem"]], out["events"], " ".join(out["notes"])

    def one(self, found, kind, text):
        hits = [e for e in found if e["kind"] == kind and text in e["text"]]
        self.assertTrue(hits, f"no {kind} event with {text!r} in {[(e['kind'], e['text']) for e in found]}")
        return hits[0]


class Reading(Base):
    def test_titles_ids_units_row_and_decimal_comma(self):
        for how in ({"by": 1}, {"by": 0}, {"by": 1, "units": True}, {"by": 0, "sep": ";", "decimal": ","}, {"by": 1, "sep": "\t"}):
            with self.subTest(how):
                out = self.json_cli("info", self.log(drive(), **how))
                self.assertEqual(out["unmatched_columns"], ["Time"] if "time" not in out["mapping"] else [])
                self.assertEqual(len(out["mapping"]), len(ADX) + 1)
                self.assertAlmostEqual(out["rate_hz"], HZ, delta=0.5)
                self.assertEqual(out["faults"], [])

    def test_clock_stamps_are_seconds_at_any_step(self):
        for name in ("Time", "Time (ms)"):
            for step in (1, 10):
                for day in ("", "2026-01-01T"):
                    with self.subTest(name=name, step=step, day=day):
                        lines = [f"{name},Engine Speed (rpm)"]
                        lines += [f"{day}10:{i * step // 60:02d}:{i * step % 60:02d}.000,{2000 + i}" for i in range(60)]
                        path = self.dir / "clock.csv"
                        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                        log = ml.read_log(str(path))
                        self.assertAlmostEqual(log.time[-1], 59 * step)
                        self.assertNotIn("has no unit", " ".join(log.notes))

    def test_every_adx_name_maps_to_its_own_key(self):
        names = [n for _, ns in ml.CHANNELS.values() for n in ns]
        self.assertEqual(len(names), len(set(names)))
        for ident, title, *_ in ADX.values():
            keys = [k for k, (_, ns) in ml.CHANNELS.items() if ml.norm(ident) in ns or ml.norm(title) in ns]
            self.assertEqual(len(keys), 1, (ident, title, keys))

    def test_tunerpro_recordings_are_named(self):
        path = self.dir / "drive.xdl"
        path.write_bytes(b"\x03\0\0\0")
        code, _, err = self.run_cli("info", path)
        self.assertEqual(code, 2)
        self.assertIn("export CSV", err)

    def test_image_and_variant(self):
        out = self.json_cli("info", self.log(drive()), *definition(self.dir))
        self.assertEqual((out["image"]["variant"], out["image"]["family"]), ("MS45.0", "4560BO00"))
        self.assertTrue(any("narrowband" in n for n in out["notes"]))
        code, _, err = self.run_cli("info", self.log(drive()), *definition(self.dir), "--variant", "ms45.1")
        self.assertEqual(code, 2)
        self.assertIn("the image is MS45.0", err)

    def test_definition_of_the_other_dme_is_refused(self):
        args = definition(self.dir, "4570LO00")  # the title says MS45.0
        for command in ("info", "events", "trims"):
            code, _, err = self.run_cli(command, self.log(drive()), *args)
            self.assertEqual(code, 2)
            self.assertIn("does not fit", err)

    def test_rescaled_load_axis_is_named(self):
        with mock.patch(f"{__name__}.LOAD", [200, 400, 600, 800, 1000, 1200]):
            args = definition(self.dir)
        self.assertIn("rescaled load", " ".join(self.json_cli("info", self.log(drive()), *args)["notes"]))

    def test_filters_show_stats_histogram(self):
        path = self.log(drive())
        out = self.json_cli("stats", path, "--where", "pedal > 80 and rpm > 4000", "-c", "load,iga")
        self.assertGreater(out["stats"][0]["min"], 500)
        self.assertEqual(self.run_cli("show", path, "--every", "10")[0], 0)
        code, text, _ = self.run_cli("histogram", path, "iga", *definition(self.dir))
        self.assertEqual(code, 0)
        self.assertIn("axes of ip_iga_bas_ron_98__n__maf", text)
        self.assertIn("NOT the axes", self.run_cli("histogram", path, "iga")[1])

    def test_exact_column_name_wins_over_one_with_another_unit(self):
        path = self.dir / "units.csv"
        path.write_text("Time (s),Load (%),Load (mg/stk),Engine Speed (rpm)\n0.0,10,400,2000\n0.1,20,500,2100\n0.2,30,600,2200\n",
                        encoding="utf-8")
        log = ml.read_log(str(path))
        self.assertEqual(list(ml.column(log, "Load (mg/stk)")), [400, 500, 600])
        self.assertEqual(list(ml.column(log, "Load (%)")), [10, 20, 30])
        self.assertEqual(list(ml.column(log, "engine speed")), [2000, 2100, 2200])

    def test_a_bug_is_reported_as_internal_error(self):
        with mock.patch.object(ml, "health", side_effect=KeyError("x")):
            self.assertEqual(self.run_cli("info", self.log(drive()))[0], 3)


class Events(Base):
    def test_clean_log_has_no_problem(self):
        for family in (None, "ms45.1"):
            bad, every, notes = self.events(drive(), family=family)
            self.assertEqual(bad, [])
            self.assertEqual({e["kind"] for e in every} - {"overrun", "limiter", "gap", "pull"}, set())
        self.assertIn("lambda target from ip_lamb_fl__n", notes)

    def test_lean_and_rich_on_ms451(self):
        rows = change(drive(), 45, 48, afr1=lambda r: r["afr1"] * 1.12)
        change(rows, 105, 108, afr2=lambda r: r["afr2"] * 0.9)
        bad, _, _ = self.events(rows, family="ms45.1")
        self.assertEqual({e["kind"] for e in bad}, {"lambda"})
        self.assertIn("against 0.88", self.one(bad, "lambda", "bank 1 lean")["text"])
        self.one(bad, "lambda", "bank 2 rich")

    def test_lambda_is_judged_in_a_slow_log(self):
        """Rows further apart than the sensor delay and its allowance: lambda is read in the nearest row."""
        for every in (12, 14, 16, 20, 24, 40):  # 0.6 to 2 s per row
            for delay in ("0.2", "1"):
                with self.subTest(step=every / HZ, delay=delay):
                    bad, _, notes = self.events(drive()[::every], "--delay", delay, family="ms45.1")
                    self.assertEqual([e for e in bad if e["kind"] == "lambda"], [])
                    self.assertIn("slow log", notes)
                    rows = change(drive(), 40, 50, afr1=lambda r: r["afr1"] * 1.12)
                    bad, _, _ = self.events(rows[::every], "--delay", delay, family="ms45.1")
                    self.one(bad, "lambda", "bank 1 lean")
        self.assertNotIn("slow log", self.events(drive(), family="ms45.1")[2])

    def test_last_reading_counts_once(self):
        """Rows whose lambda would come after the end of the log are not judged on its last row."""
        for every, delay in ((8, "0.2"), (2, "0.5"), (12, "1")):  # 0.4, 0.1 and 0.6 s per row
            for bad in (-3, -1):
                with self.subTest(step=every / HZ, delay=delay, bad=bad):
                    rows = drive()[::every]
                    rows[bad]["afr1"] = 14.7 * 1.2
                    found, _, _ = self.events(rows, "--delay", delay, family="ms45.1")
                    self.assertEqual([e for e in found if e["kind"] == "lambda"], [])

    def test_afr_channels_are_no_measurement_on_ms450(self):
        rows = change(drive(), 45, 48, afr1=17.0)
        bad, _, notes = self.events(rows)
        self.assertEqual(bad, [])
        self.assertIn("narrowband", notes)
        _, _, notes = self.events(rows, ecu=False)
        self.assertIn("--variant", notes)

    def test_external_wideband_on_ms450(self):
        for unit, stoich in (("Wideband lambda", 1.0), ("Wideband (AFR)", 14.7)):
            rows = drive()
            for r in rows:
                r[unit] = r["afr1"] / 14.7 * stoich * (1.1 if 45 <= r["t"] < 48 else 1)
            bad, _, _ = self.events(rows, extra=(unit,))
            self.assertEqual({e["kind"] for e in bad}, {"lambda"}, unit)

    def test_wideband_in_a_wrong_unit_gives_no_lambda_verdict(self):
        rows = drive()
        for r in rows:
            r["Wideband (lambda)"] = r["afr1"]
        bad, _, _ = self.events(rows, extra=("Wideband (lambda)",))
        self.assertEqual({e["kind"] for e in bad}, {"sensor"})
        self.one(bad, "sensor", "say afr")
        for r in rows:
            r["Wideband (V)"] = r["afr1"] / 6
        _, _, notes = self.events(rows, extra=("Wideband (V)",))
        self.assertIn("--wb-volts", notes)
        _, _, notes = self.events(rows, "--wb-volts", "0,6", "--wb-unit", "afr", extra=("Wideband (V)",))
        self.assertIn("lambda bank 1 from", notes)

    def test_dead_lambda_channel_is_not_used(self):
        def deaf(r):  # a setpoint: right at full load, does not see the fuel cut
            return 14.7 * (0.88 if r["pedal"] > 90 else 1.0) + (r["t"] % 1) * 0.01
        for value, text in ((14.7, "stands at"), (deaf, "within 0.1 AFR"), (lambda r: deaf(r) * 1.03, "in 2 fuel cut(s)"), (0.0, "no usable reading")):
            bad, _, notes = self.events(change(drive(), afr1=value, afr2=value), family="ms45.1")
            self.one(bad, "sensor", text)
            self.assertNotIn("lambda", {e["kind"] for e in bad})

    def test_target_given_as_afr_is_refused(self):
        code, _, err = self.run_cli("events", self.log(drive()), "--variant", "ms45.1", "--target-lambda", "12.8")
        self.assertEqual(code, 2)
        self.assertIn("not a lambda", err)

    def test_lambda_is_not_judged_where_the_pedal_is_unknown(self):
        full = [r["t"] for r in drive() if r["pedal"] > 90]
        blank = lambda: change(drive(), full[0] + 1, full[-1] - 1, pedal=None)  # noqa: E731
        for extra in ((), ("--target-lambda", "1")):
            for name, rows, how in (("logged", drive(), {}), ("empty cells", blank(), {}), ("no column", drive(), {"drop": ("pedal",)})):
                with self.subTest(pedal=name, extra=extra):
                    bad, _, notes = self.events(rows, *extra, family="ms45.1", **how)
                    self.assertEqual([e for e in bad if e["kind"] in ("lambda", "sensor")], [])
                    self.assertEqual("lambda not checked: no pedal in the log" in notes, name == "no column")

    def test_pull_without_pedal_is_not_a_wrong_lambda_scale(self):
        pull = [r for r in drive() if r["pedal"] > 90]
        bad, _, notes = self.events(pull, family="ms45.1", drop=("pedal",))
        self.assertEqual([e for e in bad if e["kind"] in ("lambda", "sensor")], [])
        self.assertIn("is not proven: no warm cruise", notes)

    def test_knock_of_one_cylinder(self):
        bad, _, _ = self.events(change(drive(), 46, 46.3, k5=3.9))
        self.assertEqual({e["kind"] for e in bad}, {"knock"})
        self.assertIn("cylinder 5", bad[0]["text"])

    def test_noise_on_all_cylinders_is_no_knock(self):
        louder = {f"k{c}": (lambda r, c=c: r[f"k{c}"] * 2.2) for c in range(1, 7)}
        bad, _, _ = self.events(change(drive(), 46, 46.3, **louder))
        self.assertEqual(bad, [])

    def test_timing_under_the_maps(self):
        rows = change(drive(), 44, 46, iga=lambda r: r["iga"] - 5)
        bad, every, _ = self.events(rows)
        self.assertEqual(bad, [])
        self.one(every, "timing", "under the RON98 map")
        bad, _, _ = self.events(change(drive(), 44, 46, iga=lambda r: r["iga"] - 11))
        self.one(bad, "timing", "under the RON91 map")
        bad, _, _ = self.events(change(drive(), iga=lambda r: r["iga"] + 6))
        self.one(bad, "timing", "is this the image")

    def test_load_past_the_axes_and_duty(self):
        def boost(r):
            return dict(load=r["load"] * 1.3, maf=r["maf"] * 1.3, ti=17.0)
        rows = drive()
        for r in rows:
            if r["pedal"] > 90:
                r.update(boost(r))
        bad, _, _ = self.events(rows)
        self.assertIn("ip_iga_bas_ron_98__n__maf", self.one(bad, "load-axis", "past the last column 600")["text"])
        self.one(bad, "duty", "injector duty up to 8")

    def test_air_mass_at_the_end_of_the_curve(self):
        rows = change(drive(), 45, 47, rpm=6000.0, maf=1024.0, load=1024 * 5555.6 / 6000)
        self.one(self.events(rows)[0], "load-axis", "the end of id_maf_tab (1024)")

    def test_vanos_stuck_at_rest(self):
        bad, _, _ = self.events(change(drive(), cam_in=126.0, vb=lambda r: 9.9 if 44 < r["t"] < 46 else 14.0))
        self.assertIn("rest position", self.one(bad, "vanos", "intake cam")["text"])
        self.assertFalse([e for e in bad if "exhaust" in e["text"]])
        self.one(bad, "battery", "9.9 V")

    def test_throttle_closed_at_full_pedal(self):
        bad, _, _ = self.events(change(drive(), 44, 45, tps=30.0))
        self.one(bad, "throttle", "torque limit")
        self.assertEqual({e["kind"] for e in bad}, {"throttle"})
        rows = change(drive(), 49, 50, rpm=6528.0, tps=20.0, maf=lambda r: r["load"] * 6528 / 5555.6)
        bad, every, _ = self.events(rows)
        self.one(bad, "throttle", "rev limiter")
        self.one(every, "limiter", "at the limit 6528 (id_n_max_mt)")

    def test_trims_out_of_range_and_at_the_limit(self):
        bad, _, _ = self.events(change(drive(), 9, 40, stft1=14.0, stft2=lambda r: 14 + r["stft2"]))
        self.one(bad, "trim", "bank 2")  # bank 1 stands still and is named as frozen
        self.assertFalse([e for e in bad if e["kind"] == "trim" and "bank 1" in e["text"]])
        bad, _, _ = self.events(change(drive(), 9, 40, stft2=lambda r: 30.0 - 0.78 * (r["t"] % 2 < 1)))
        self.one(bad, "trim", "at the limit of the controller")

    def test_joined_logs_and_gaps(self):
        rows = drive()
        second = [dict(r) for r in rows]
        bad, _, _ = self.events(rows + second)
        self.assertEqual({e["kind"] for e in bad}, {"gap"})
        self.assertIn("the log is joined", bad[0]["text"])
        _, every, _ = self.events([r for r in drive() if not 20 < r["t"] < 24])
        self.one(every, "gap", "no rows for")

    def test_blank_first_time_stamp_is_no_join(self):
        path = self.dir / "blank.csv"
        path.write_text("time,rpm\n,2000\n0.0,2000\n0.1,2000\n0.2,2000\n0.3,2000\n", encoding="utf-8")
        log = ml.read_log(str(path))
        self.assertTrue(all(b > a for a, b in zip(log.time, log.time[1:])), log.time)
        self.assertNotIn("logs were joined", " ".join(log.notes))
        self.assertLess(log.time[-1], 1)

    def test_kind_and_time_filters(self):
        rows = change(drive(), 46, 46.3, k5=3.9)
        self.assertEqual(self.events(rows, "--kind", "lambda")[1], [])
        self.assertEqual(self.events(rows, "--to", "40", "--kind", "knock")[1], [])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            ml.main(["events", "x.csv", "--kind", "nonsense"])

    def test_without_an_image_it_says_what_was_not_checked(self):
        bad, _, notes = self.events(drive(), ecu=False)
        self.assertEqual(bad, [])
        for text in ("timing against", "load past", "VANOS", "rev limiter"):
            self.assertIn(text, notes)


class Sensors(Base):
    """A dead sensor or a wrong unit must be named, and must not end as a fuel correction."""

    def trims(self, rows, *args, ecu=True, **how):
        return self.run_cli("trims", self.log(rows, **how), *(definition(self.dir) if ecu else ()), *args)

    def test_faults_over_the_whole_log_stop_trims(self):
        cases = {
            "load in % of 1000 mg/stk": (dict(load=lambda r: r["load"] / 10), "wrong unit or scaling"),
            "rpm as raw counts": (dict(rpm=lambda r: 0.0 if r["rpm"] < 0 else r["rpm"] / 32), "raw counts"),
            "dead load": (dict(load=250.0), "stands at"),
            "air mass 0": (dict(maf=0.0, mafv=0.0), "air m"),
            "trim as raw counts": (dict(stft1=lambda r: 99.0, stft2=lambda r: 98.0), "not a trim in percent"),
            "trim -100": (dict(stft1=-100.0, stft2=-100.0), "not a trim in percent"),
        }
        for name, (values, text) in cases.items():
            with self.subTest(name):
                rows = change(drive(), **values)
                code, out, err = self.trims(rows, *(["--min-rpm", "10"] if "raw counts" == text else []))
                self.assertEqual((code, out), (2, ""))
                self.assertIn(text, err)
                bad, _, _ = self.events(rows, *(["--min-rpm", "10"] if "raw counts" == text else []))
                self.one(bad, "sensor", text)
                self.assertFalse([e for e in bad if e["kind"] in ("trim", "lambda")])

    def test_anyway_is_marked(self):
        code, out, _ = self.trims(change(drive(), load=lambda r: r["load"] * 1.5), "--anyway")
        self.assertEqual(code, 0)
        self.assertIn("! NOT A CORRECTION: from 0.0 s: load is 1.50 times", out)

    def test_faults_outside_the_result_are_not_blamed(self):
        clipped = dict(maf=1023.98, mafv=4.98, load=lambda r: 1023.98 * 5555.6 / r["rpm"])
        dead = dict(maf=0.0, mafv=0.0)
        end, early = "at the end of id_maf_tab", ("--to", "40")
        for name, start, stop, values, args, said in (
                ("clipped later", 106, 110, clipped, (*early, "--anyway"), ""),
                ("clipped rows rejected as full load", 106, 110, clipped, ("--anyway",), ""),
                ("clipped rows used", 20, 24, clipped, ("--anyway",), end),
                ("dead later", 60, 1e9, dead, (*early, "--anyway"), ""),
                ("dead later, not asked for", 60, 1e9, dead, early, ""),
                ("dead rows used", 60, 1e9, dead, ("--anyway",), "from 60.0 s")):
            with self.subTest(name):
                code, out, err = self.trims(change(drive(), start, stop, **values), *args)
                self.assertEqual(code, 0, err)
                self.assertNotIn("rows left out", out)
                if said:
                    self.assertRegex(out, f"! NOT A CORRECTION: .*{said}")
                else:
                    self.assertNotIn("NOT A CORRECTION", out)

    def test_air_meter_fails_in_the_middle(self):
        rows = change(drive(), 60, maf=0.0, mafv=0.0, stft1=lambda r: 20 + r["stft1"], stft2=lambda r: 20 + r["stft2"])
        code, out, _ = self.trims(rows)
        self.assertEqual(code, 0)
        self.assertIn("sensor fault", out)
        self.assertIn("WARNING: rows left out", out)
        mean = float(out.split(" rows, mean ")[1].split("%")[0])
        self.assertLess(abs(mean), 1.5)

    def test_frozen_trim_is_not_averaged(self):
        rows = change(drive(), 10, stft1=12.5)
        self.assertLess(abs(float(self.trims(rows)[1].split(" rows, mean ")[1].split("%")[0])), 1.5)
        code, out, _ = self.trims(rows, "--bank", "2")
        self.assertEqual(code, 0)
        self.assertNotIn("sensor fault", out)
        self.one(self.events(rows)[0], "sensor", "frozen, not a trim")

    def trim_faults(self, rows):
        log = ml.read_log(self.log(rows))
        return [(log.time[f.first], log.time[f.last]) for f in ml.health(log, None, 500) if "not a trim" in f.text]

    def test_repeated_trim_in_a_slow_log_is_not_frozen(self):
        for every in (10, 20, 40):  # 0.5, 1 and 2 s per row
            rows = drive()[::every]
            start = next(i for i in range(len(rows)) if max(r["rpm"] for r in rows[i:i + 8]) - min(r["rpm"] for r in rows[i:i + 8]) >= 600)
            for r in rows[start:start + 8]:
                r["stft1"] = 1.5625
            with self.subTest(every=every):
                self.assertEqual(self.trim_faults(rows), [])
        self.assertEqual(len(self.trim_faults(change(drive()[::20], 10, stft1=12.5))), 1)

    def test_held_cells_are_no_readings_of_a_frozen_trim(self):
        for every, want in ((16, 0), (2, 1)):  # 0.8 and 0.1 s between readings
            rows = self.sparse(change(drive(), 16, 24, stft1=12.5), every, "stft1")
            with self.subTest(every=every):
                self.assertEqual(len(self.trim_faults(rows)), want)

    def test_frozen_trim_counts_again_when_it_moves(self):
        rows = change(drive(), 16, 24, stft1=12.5)
        (first, last), = self.trim_faults(rows)
        self.assertGreaterEqual(first, 15.9)
        self.assertLess(last, 24.1)
        change(rows, 80, 88, stft1=12.5)
        self.assertEqual(len(self.trim_faults(rows)), 2)

    def test_equal_values_on_both_sides_of_a_gap_are_not_frozen(self):
        path = self.dir / "gap.csv"
        for frozen, want in ((range(99, 101), []), (range(80, 120), [(80, 119)])):  # one equal pair; 4 s of rows
            lines = ["Time (s),Engine Speed (rpm),Load (mg/stk)"]
            for i in range(200):
                late = i >= 100
                lines.append(f"{0.1 * i + 5 * late:.1f},{3500 if late else 2000},{400 if i in frozen else 200 + i % 50}")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.subTest(rows=len(frozen)):
                self.assertEqual(ml.stills(ml.read_log(str(path)), "load"), want)

    def split(self, rows, at, how):
        """The rows as they are, with 30 s missing at a time, or with the clock starting again there."""
        shift = {"whole": 0, "gap": 30, "join": -at}[how]
        return change(rows, at, t=lambda r: r["t"] + shift)

    def test_time_missing_from_the_log_is_no_duration(self):
        for how in ("whole", "gap", "join"):
            for name, value, kind, text in (("stft1", 12.5, "trim", "short-term trim"), ("mafv", 0.0, "sensor", "air meter voltage")):
                with self.subTest(how=how, channel=name):  # one row on each side
                    rows = change(drive(), 19.94, 20.04, **{name: value})
                    self.assertEqual(sum(r[name] == value for r in rows), 2)
                    bad = self.events(self.split(rows, 20.0, how))[0]
                    self.assertFalse([e for e in bad if e["kind"] == kind and text in e["text"]], bad)
        rows = change(drive(), 15, 20.04, stft1=lambda r: 12.5 + 0.78 * (r["t"] % 1 < 0.5))  # 5 s before the gap are enough
        hit = self.one(self.events(self.split(rows, 20.0, "gap"))[0], "trim", "bank 1 short-term trim")
        self.assertLess(hit["t1"], 20.0)

    def sparse(self, rows, every, *keys):
        """The rows with a reading of these channels in every so many rows only."""
        for i, r in enumerate(rows):
            if i % every:
                r.update({k: None for k in keys})
        return rows

    def test_empty_cells_between_readings_do_not_hide_a_fault(self):
        lean = {"afr1": lambda r: r["afr1"] * 1.12}
        for channel, fault, kind, span in (("afr1", lean, "lambda", (40, 50)), ("stft1", {"stft1": lambda r: 14 + 0.37 * r["t"] % 3}, "trim", (9, 39)),
                                           ("vb", {"vb": 11.0}, "battery", (10, 30)), ("mafv", {"mafv": 0.0}, "sensor", (10, 30)),
                                           ("cam_in", {"cam_in": 60.0}, "vanos", (10, 38))):
            whole = [e for e in self.events(change(drive(), *span, **fault), family="ms45.1")[0] if e["kind"] == kind]
            self.assertTrue(whole, channel)
            for every in (2, 4, 20):  # 20: readings 1 s apart
                with self.subTest(channel=channel, every=every):
                    bad, _, notes = self.events(self.sparse(change(drive(), *span, **fault), every, channel), family="ms45.1")
                    hits = [e for e in bad if e["kind"] == kind]
                    self.assertTrue(hits, bad)
                    self.assertLessEqual(len(hits), len(whole))
                    self.assertAlmostEqual(hits[0]["t0"], whole[0]["t0"], delta=1.05)
                    self.assertIn("hold the last reading", notes)
                    self.assertNotIn("no reading in", notes)

    def test_empty_cells_make_no_fault(self):
        for every in (2, 4, 20):
            with self.subTest(every=every):
                bad = self.events(self.sparse(drive(), every, "afr1", "afr2", "stft1", "stft2", "vb"), family="ms45.1")[0]
                self.assertEqual(bad, [])

    def test_where_filters_on_held_readings(self):
        rows = change(drive(), 10, 30, vb=11.0)
        for i, r in enumerate(rows):  # the two channels of the filter never have a reading in the same row
            r["vb" if i % 4 != 0 else "iat"] = None
            if i % 4 != 2:
                r["iat"] = None
        bad = self.events(rows, "--where", "vb < 12 and iat < 200", family="ms45.1")[0]
        self.assertIn("battery", {e["kind"] for e in bad})

    def test_readings_too_far_apart_are_named(self):
        _, _, notes = self.events(self.sparse(change(drive(), stft1=14.0), 40, "stft1"))
        self.assertIn("WARNING: no reading in 'STFT Bank 1' (98% of the rows)", notes)
        out = self.json_cli("info", self.log(self.sparse(drive(), 40, "stft1")))
        self.assertIn("WARNING: no reading in 'STFT Bank 1'", " ".join(out["notes"]))
        self.assertNotIn("reading", " ".join(self.json_cli("info", self.log(drive()))["notes"]))

    def test_info_counts_running_time_on_held_readings(self):
        def running(rows):
            return self.json_cli("info", self.log(rows))["running_s"]
        self.assertAlmostEqual(running(self.sparse(drive(), 4, "rpm")), running(drive()), delta=0.5)

    def test_readings_are_not_held_over_a_break(self):
        for how, want in (("whole", 0), ("gap", 4), ("join", 4)):
            with self.subTest(how=how):
                rows = change(drive(), 19.89, 20.09, vb=None)
                log = ml.read_log(self.log(self.split(rows, 20.0, how)))
                self.assertEqual(sum(not ml.finite(v) for v in ml.filled(log).col("vb")), want)
                self.assertEqual(sum(not ml.finite(v) for v in log.col("vb")), 4)  # the log itself stays as read

    def test_trims_count_only_rows_with_a_reading(self):
        def used(rows):
            code, out, err = self.trims(rows)
            self.assertEqual(code, 0, err)
            return int(re.search(r"(\d+) rows, mean", out).group(1))
        self.assertAlmostEqual(used(self.sparse(drive(), 4, "stft1", "stft2")) / used(drive()), 0.25, delta=0.03)

    def test_trims_filter_on_held_readings(self):
        def used(rows):
            code, out, err = self.trims(rows, "--where", "iat < 200")
            self.assertEqual(code, 0, err)
            return int(re.search(r"(\d+) rows, mean", out).group(1))
        self.assertAlmostEqual(used(self.sparse(drive(), 4, "iat")), used(drive()), delta=3)  # no hold after the last reading

    def test_short_fuel_cuts_around_a_gap_do_not_reject_the_wideband(self):
        for how in ("whole", "gap", "join"):
            with self.subTest(how=how):
                rows = drive()
                for i, r in enumerate(rows):
                    r["Wideband (lambda)"] = (1.0 if r["pedal"] < 80 else 1.05) + 0.002 * (i % 3)
                    if r["ti"] == 0:
                        r.update(ti=5.0 + 0.1 * (i % 3), pedal=15)  # no other fuel cut
                change(rows, 19.6, 20.4, ti=0.0, pedal=0)
                bad = self.events(self.split(rows, 20.0, how), extra=("Wideband (lambda)",))[0]
                self.assertFalse([e for e in bad if "never passes lambda" in e["text"]], bad)
                self.one(bad, "lambda", "lean")

    def test_settling_starts_again_after_a_break(self):
        for how, want in (("whole", 5), ("gap", 0), ("join", 0)):
            with self.subTest(how=how):
                log = ml.read_log(self.log(self.split(drive(), 20.0, how)))
                rows = ml.held(log, [395 <= i < 405 for i in range(log.n)], 0.24)
                self.assertEqual(sum(rows[400:405]), want)

    def test_coolant_out_of_range_goes_on_after_a_gap(self):
        log = ml.read_log(self.log(self.split(change(drive(), 15, 25, clt=-48), 20.0, "gap")))
        fault = next(f for f in ml.health(log, None, 500) if "end of its range" in f.text)
        self.assertGreater(log.time[fault.last], 54)

    def test_open_loop_or_fuel_cut_does_not_hide_a_later_frozen_signal(self):
        rows = change(drive(), 60, stft1=12.5)  # the trims stand at 0 in the pull and the overrun before
        self.assertLess(abs(float(self.trims(rows)[1].split(" rows, mean ")[1].split("%")[0])), 1.5)
        self.one(self.events(rows)[0], "sensor", "frozen, not a trim")
        self.one(self.events(change(drive(), 60, ti=6.0))[0], "sensor", "stands at 6 while rpm moves")
        self.assertNotIn("sensor", {e["kind"] for e in self.events(drive())[1]})

    def test_trim_that_stands_at_the_controller_limit_is_not_frozen(self):
        for value, ecu in ((29.6875, True), (-28.125, True), (28.125, False), (-25.0, False)):
            with self.subTest(value=value, ecu=ecu):
                rows = change(drive(), 9, 40, stft1=value)
                code, out, err = self.trims(rows, "--bank", "1", ecu=ecu)
                self.assertEqual(code, 0, err)
                self.assertIn("NOT A CORRECTION", out)
                self.assertIn("limit!", out)
                self.assertNotIn("sensor fault", out)
                bad = self.events(rows, ecu=ecu)[0]
                self.one(bad, "trim", "at the limit of the controller")
                self.assertFalse([e for e in bad if e["kind"] == "sensor"])

    def clip(self, volts, first=3100, last=6500):
        """A pull of 5 s with air mass at the end of the curve, then a cruise with trims 15 % too high."""
        rows = change(drive(), 44, 49, pedal=100, tps=84.0, rpm=lambda r: first + (last - first) * (r["t"] - 44) / 5, maf=1023.984375,
                      mafv=volts)
        change(rows, 44, 49, load=lambda r: r["maf"] * 5555.6 / r["rpm"], ti=lambda r: 36000 / r["rpm"])
        return change(rows, 60, stft1=lambda r: r["stft1"] and 15 + r["stft1"], stft2=lambda r: r["stft2"] and 15 + r["stft2"])  # 0: open loop

    def test_air_mass_that_stands_at_the_end_of_the_curve_is_not_dead(self):
        for volts in (4.8, 4.98, lambda r: 4.8 + 0.036 * (r["t"] - 44)):
            for ecu in (True, False):
                with self.subTest(volts=volts, ecu=ecu):
                    rows = self.clip(volts)
                    bad = self.events(rows, ecu=ecu)[0]
                    self.assertFalse([e for e in bad if e["kind"] == "sensor"])
                    self.assertTrue([e for e in bad if e["kind"] == "load-axis" and "id_maf_tab" in e["text"]])
                    self.assertTrue([e for e in bad if e["kind"] == "trim"])
                    self.assertNotIn("sensor fault", self.trims(rows, ecu=ecu)[1])

    def test_air_meter_shorted_to_its_supply_is_still_a_fault(self):
        rows = change(drive(), 10, maf=1023.984375, mafv=4.98)
        bad = self.events(rows)[0]
        self.assertTrue([e for e in bad if e["kind"] == "sensor" and "Mass Air Flow" in e["text"]])
        self.assertTrue([e for e in bad if e["kind"] == "sensor" and "air meter voltage reads" in e["text"]])
        dead = change(self.clip(4.8), 60, maf=300.0)  # a clip before it does not hide a dead signal
        self.assertTrue([e for e in self.events(dead)[0] if e["kind"] == "sensor" and "stands at 300" in e["text"]])

    def test_substitute_temperatures(self):
        bad, _, _ = self.events(change(drive(), 10, oil=145.0, iat=60.0))
        self.one(bad, "sensor", "stays at 145 C, the substitute value")
        self.one(bad, "sensor", "stays at 60 C, the substitute value")
        bad, _, _ = self.events(change(drive(), clt=-48.0))
        self.one(bad, "sensor", "an end of its range")

    def test_fahrenheit(self):
        self.assertIn("converted from F", " ".join(self.json_cli("info", self.with_header("Coolant Temp", "Coolant Temp (F)"))["notes"]))
        out = self.json_cli("info", self.with_header("Coolant Temp", "Coolant Temp"))
        self.assertIn("Fahrenheit", out["faults"][0]["text"])

    def test_exhaust_temperature_in_fahrenheit(self):
        path = self.dir / "egt.csv"
        path.write_text("Time (s),Engine Speed (rpm),EGT Temp - Bank 1 (F),EGT Temp - Bank 2 (F)\n"
                        + "".join(f"{i / 10},3000,1472,1652\n" for i in range(50)), encoding="utf-8")
        log = ml.read_log(str(path))
        self.assertAlmostEqual(log.col("egt1")[0], 800)
        self.assertAlmostEqual(log.col("egt2")[0], 900)

    def with_header(self, old, new):
        path = Path(self.log(change(drive(), clt=lambda r: r["clt"] * 1.8 + 32)))
        path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return str(path)

    def test_throttle_scaling_and_repeated_packets(self):
        bad, _, _ = self.events(change(drive(), tps=lambda r: r["tps"] * 4))
        self.assertEqual({e["kind"] for e in bad}, {"sensor"})
        self.one(bad, "sensor", "4 times too high")
        rows = drive()
        held = {k: v for k, v in rows[45 * HZ].items() if k != "t"}
        bad, _, _ = self.events(change(rows, 45, 47, **held))
        self.one(bad, "sensor", "repeats its last packet")

    def left_out(self, rows, bad):
        """Every row of these (start, end) times is left out of the fuel numbers, and no other row."""
        log = ml.read_log(self.log(rows))
        good = ml.fuel_rows(log, ml.health(log, None, 500))
        for t, ok in zip(log.time, good):
            if not any(abs(t - edge) < 0.1 for span in bad for edge in span):  # the edges depend on which row counts as a repeat
                self.assertEqual(ok, not any(a <= t < b for a, b in bad), t)

    def test_every_coolant_dropout_is_left_out(self):
        bad, rows = [(10, 14), (22, 26), (70, 86)], drive()
        for a, b in bad:
            change(rows, a, b, clt=143.25)
        self.left_out(rows, bad)
        self.assertEqual(len([e for e in self.events(rows)[0] if "end of its range" in e["text"]]), 3)

    def test_every_repeated_packet_is_left_out(self):
        bad, rows = [(t, t + 2) for t in (9, 12, 15, 19, 22, 25, 29, 32, 35)], drive()
        for a, b in bad:
            change(rows, a, b, **{k: v for k, v in rows[a * HZ].items() if k != "t"})
        self.left_out(rows, bad)
        for command in (("info",), ("trims",), ("histogram", "rpm")):
            with self.subTest(command=command[0]):
                code, out, err = self.run_cli(command[0], self.log(rows), *command[1:])
                self.assertEqual(code, 0, err)
                self.assertEqual(out.count("repeats its last packet"), 3)  # the message is short, the rows are all left out
                self.assertIn("6 more of the same kind", out)

    def test_iso_stamps_with_any_number_of_decimals(self):
        whole = ml.parse_clock("2024-01-01T10:00:00")
        for fraction in (".5", ".50", ".500", ".5000", ".50000", ".500000", ".5000000", ",5", ",5000000"):
            for zone in ("", "Z", "+00:00"):
                with self.subTest(fraction=fraction, zone=zone):
                    self.assertAlmostEqual(ml.parse_clock("2024-01-01T10:00:00" + fraction + zone) - whole, 0.5, places=5)

    def test_trims_as_factors(self):
        rows = change(drive(), stft1=lambda r: 1 + r["stft1"] / 100, stft2=lambda r: 1 + r["stft2"] / 100)
        for r in rows:
            r["STFT1"], r["STFT2"] = r["stft1"], r["stft2"]
        code, out, _ = self.trims(rows, extra=("STFT1", "STFT2"), drop=("stft1", "stft2"))
        self.assertEqual(code, 0)
        self.assertIn("read as a factor", out)
        self.assertLess(abs(float(out.split(" rows, mean ")[1].split("%")[0])), 1)

    def test_one_count_of_trim_is_percent_not_a_factor(self):
        for title, value, percent in (("STFT Bank 1", 0.78, 0.78), ("STFTBANK1", 0.78, 0.78),
                                      ("STFT Bank 1 (factor)", 1.04, 4), ("STFT1", 1.04, 4)):
            with self.subTest(title=title):
                path = self.dir / "trim.csv"
                path.write_text(f"Time (s),Engine Speed (rpm),{title}\n" + "".join(f"{i / 10},800,{value}\n" for i in range(50)),
                                encoding="utf-8")
                self.assertAlmostEqual(ml.read_log(str(path)).col("stft1")[0], percent)


class Trims(Base):
    def test_one_byte_load_axis_is_corrected(self):
        code, out, err = self.run_cli("trims", self.log(drive()), *definition(self.dir), "--table", "ip_fac_thd_knk_0__n__maf")
        self.assertEqual(code, 0, err)
        self.assertEqual([round(float(v)) for v in re.findall(r"(?m)^(\d+(?:\.\d+)?) ", out)], [98, 202, 300])

    def test_cells_on_the_axes_of_the_fuel_map(self):
        rows = change(drive(), stft1=lambda r: r["stft1"] and r["stft1"] + 6, stft2=lambda r: r["stft2"] and r["stft2"] + 6)
        out = self.json_cli("trims", self.log(rows), *definition(self.dir))
        self.assertEqual(out["axes"], "axes of ip_mff_cor_1")
        self.assertEqual([round(v) for v in out["rpm_axis"]], RPM)
        for c in out["cells"]:
            self.assertAlmostEqual(c["trim"], 6, delta=1.5)
        self.assertIn("full load", out["rejected"])
        self.assertIn("fuel cut", out["rejected"])
        self.assertEqual(out["verdict"], [])
        self.assertIn("learned trims are not in the log", " ".join(out["notes"]))

    def test_limit_is_no_correction(self):
        rows = change(drive(), 8, 40, stft1=lambda r: 30 - (r["t"] % 1 < 0.5) * 0.8)
        code, out, _ = self.run_cli("trims", self.log(rows), *definition(self.dir), "--bank", "1")
        self.assertEqual(code, 0)
        self.assertIn("NOT A CORRECTION", out)
        self.assertIn("!/", out)

    def test_banks_that_cancel_are_reported(self):
        rows = change(drive(), stft1=lambda r: r["stft1"] and r["stft1"] + 9, stft2=lambda r: r["stft2"] and r["stft2"] - 9)
        self.assertIn("the banks differ", self.run_cli("trims", self.log(rows), *definition(self.dir))[1])

    def test_open_loop_says_nothing(self):
        code, _, err = self.run_cli("trims", self.log(change(drive(), stft1=0.0, stft2=0.0)), *definition(self.dir))
        self.assertEqual(code, 2)
        self.assertIn("open loop", err)

    def test_cold_engine(self):
        code, _, err = self.run_cli("trims", self.log(change(drive(), clt=lambda r: 20 + r["t"] / 10)), *definition(self.dir))
        self.assertEqual(code, 2)
        self.assertIn("cold", err)


class Audit(Base):
    """Logs that once gave a plausible but wrong number. Rows of that kind are left out and named."""

    def trims(self, rows, *args, ecu=True, family=None, **how):
        what = definition(self.dir, *(("4570LO00", "Siemens MS45.1 457LO02S Partial") if family else ())) if ecu else []
        return self.run_cli("trims", self.log(rows, **how), *what, *args)

    def mean(self, out):
        return float(re.search(r" rows, mean ([+-]?[\d.]+)%", out)[1])

    def text(self, old, new, rows=None):
        path = Path(self.log(rows or drive()))
        path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return str(path)

    def test_trims_pinned_at_the_lower_limit(self):
        rows = change(drive(), 8, 40, **{k: (lambda r: -25.0 + (r["t"] % 1 < 0.5) * 0.4) for k in ("stft1", "stft2")})
        for ecu, family in ((True, "ms45.1"), (False, None)):
            code, out, err = self.trims(rows, ecu=ecu, family=family)
            self.assertIn("NOT A CORRECTION", out, err)
            self.assertIn("!/", out)

    def test_rows_at_the_end_of_the_air_meter_curve_are_left_out(self):
        rnd = random.Random(2)
        rows = change(drive(), 24, 28, rpm=lambda r: 5000 + rnd.uniform(-9, 9), pedal=70, maf=lambda r: rnd.uniform(1021.5, 1023.9),
                      stft1=lambda r: 16 + r["stft1"], stft2=lambda r: 16 + r["stft2"])
        change(rows, 24, 28, load=lambda r: r["maf"] * 5555.6 / r["rpm"], mafv=4.8)
        for ecu in (True, False):
            code, out, err = self.trims(rows, ecu=ecu)
            self.assertEqual(code, 0, err)
            self.assertIn("id_maf_tab", out)
            self.assertLess(abs(self.mean(out)), 1.5)

    def test_second_header_with_another_column_order(self):
        first = Path(self.log(drive())).read_text(encoding="utf-8")
        lines = [line.split(",") for line in first.splitlines()]
        turned = "\n".join(",".join([c[0]] + c[:0:-1]) for c in lines) + "\n"
        path = self.dir / "joined.csv"
        path.write_text(first + turned, encoding="utf-8")
        code, out, _ = self.run_cli("trims", path, *definition(self.dir))
        self.assertEqual(code, 0)
        self.assertLess(abs(self.mean(out)), 1.5)
        volts = self.json_cli("stats", path, "-c", "vb")["stats"][0]
        self.assertGreater(volts["min"], 13.5)
        path.write_text(first + turned.replace("Battery Voltage", "Something Else", 1), encoding="utf-8")
        self.assertIn("WARNING", self.run_cli("trims", path, *definition(self.dir))[1])
        self.assertEqual(self.json_cli("info", path)["rows"], len(lines) - 1)

    def test_repeated_header_without_units_row_keeps_every_row(self):
        parts = [[f"{t},{2000 + t}" for t in range(start, start + 5)] for start in (0, 10, 20)]
        path = self.dir / "joined.csv"
        path.write_text("".join("\n".join(["Time (s),Engine Speed (rpm)"] + p) + "\n" for p in parts), encoding="utf-8")
        self.assertEqual(self.json_cli("info", path)["rows"], 15)
        path.write_text("Time,RPM\ns,rpm\n0,2000\nTime,RPM\n10,2010\nTime,RPM\nmin,rpm\n20,2020\n", encoding="utf-8")
        self.assertIn("instead of s", " ".join(self.json_cli("info", path)["notes"]))

    def test_overrun_without_zero_injection_time(self):
        lifted = {k: (lambda r, k=k: 12.0 + r["t"] % 1 if r["pedal"] == 0 and r["rpm"] > 1300 else r[k]) for k in ("stft1", "stft2")}
        rows = change(drive(), ti=lambda r: max(r["ti"], 0.9), **lifted)
        code, out, err = self.trims(rows)
        self.assertEqual(code, 0, err)
        self.assertLess(abs(self.mean(out)), 1.0)
        bad, _, _ = self.events(rows, family="ms45.1")
        self.assertNotIn("lambda", {e["kind"] for e in bad})

    def test_wideband_on_another_afr_scale_or_unitless(self):
        rows = drive()
        for r in rows:
            r["Wideband (AFR)"], r["Wideband"] = r["afr1"] / 14.7 * 9.8, r["afr1"] / 14.7
        bad, _, _ = self.events(rows, extra=("Wideband (AFR)",))
        self.assertEqual({e["kind"] for e in bad}, {"sensor"})
        bad, _, notes = self.events(rows, extra=("Wideband",))
        self.assertEqual({e["kind"] for e in bad} - {"sensor"}, set())
        self.assertIn("--wb-unit", notes + " ".join(e["text"] for e in bad))

    def test_setpoint_copy_and_unproven_lambda(self):
        rows = [r for r in drive() if r["ti"] > 0]
        for i, r in enumerate(rows):
            r["t"] = i / HZ
        _, _, notes = self.events(rows, family="ms45.1")
        self.assertIn("WARNING", notes)
        bad, _, _ = self.events(change(rows, afr1=lambda r: 14.7 * (0.88 if r["pedal"] > 90 else 1.0)), family="ms45.1")
        self.assertTrue([e for e in bad if e["kind"] == "sensor" and "bank 1" in e["text"].lower()], bad)

    def test_ms450_afr_channel_mapped_as_wideband(self):
        rows = change(drive(), 45, 48, afr1=17.0)
        code, out, err = self.run_cli("events", self.log(rows), *definition(self.dir), "--map", "wb1=AFR - Bank 1")
        self.assertNotIn("lean", out)
        self.assertIn("narrowband", out + err)

    def test_load_without_unit_and_air_mass(self):
        path = self.text("Load (mg/stk)", "Load", change(drive(), load=lambda r: r["load"] / 10))
        out = Path(path).read_text(encoding="utf-8").replace("Mass Air Flow", "Other", 1)
        Path(path).write_text(out, encoding="utf-8")
        code, out, err = self.run_cli("trims", path, *definition(self.dir))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("states no unit", err)

    def test_air_mass_in_grams_per_second(self):
        path = self.text("Mass Air Flow", "Mass Air Flow (g/s)", change(drive(), maf=lambda r: r["maf"] / 3.6))
        code, out, err = self.run_cli("trims", path, *definition(self.dir))
        self.assertEqual(code, 0, err)
        self.assertGreater(self.json_cli("stats", path, "-c", "maf")["stats"][0]["max"], 500)

    def test_fahrenheit_warm_up_and_no_coolant(self):
        path = self.log(change(drive(), clt=lambda r: 90 + r["t"] * 0.4))
        code, out, err = self.run_cli("trims", path, *definition(self.dir))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("Fahrenheit", err)
        self.assertIn("NOT A CORRECTION", self.trims(drive(), drop=("clt",))[1])
        rows = change(drive(), 0, 30, afr1=lambda r: r["afr1"] * 0.85, afr2=lambda r: r["afr2"] * 0.85)
        bad, _, notes = self.events(rows, family="ms45.1", drop=("clt",))
        self.assertNotIn("lambda", {e["kind"] for e in bad})
        self.assertIn("coolant", notes)

    def test_one_bank_is_not_called_the_average(self):
        self.assertIn("bank 2 is not in the log", self.trims(drive(), drop=("stft2",))[1])
        rows = change(drive(), stft1=lambda r: r["stft1"] and r["stft1"] + 5, stft2=0.0)
        code, out, err = self.trims(rows)
        self.assertIn("--bank 1", out + err)
        self.assertFalse(code == 0 and self.mean(out) < 4, out)

    def test_image_with_another_air_meter_curve(self):
        path = self.log(drive())
        with mock.patch(f"{__name__}.curve", lambda v, real=curve: min(1.35 * real(v), 1023.98)):
            args = definition(self.dir)
        code, out, err = self.run_cli("trims", path, *args)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("id_maf_tab", err)
        self.assertIn("4560BO00", self.trims(drive())[1])

    def test_air_meter_curve_listed_twice(self):
        """The RomRaider definition has the curve to 1024 and to 2048 kg/h at one address; the log tells which one runs."""
        args = definition(self.dir)
        xdf = Path(args[1])
        text = xdf.read_text(encoding="utf-8")
        item = re.search(r"<XDFTABLE uniqueid=\"0x0\"><title>id_maf_tab</title>.*?</XDFTABLE>", text)[0]
        double = item.replace("0.015625 * X", "0.03125 * X")
        self.assertNotEqual(item, double)
        xdf.write_text(text.replace(item, double + item.replace("id_maf_tab", "other name")), encoding="utf-8")
        code, out, err = self.run_cli("trims", self.log(drive()), *args)
        self.assertEqual(code, 0, err)
        self.assertNotIn("sensor fault", out)

    def test_thousands_separators_and_text_cells(self):
        path = Path(self.log(drive(), sep=";", decimal=","))
        lines = [line.split(";") for line in path.read_text(encoding="utf-8").splitlines()]
        for row in lines[1:]:
            if len(row[1].split(",")[0]) == 4:
                row[1] = row[1][0] + "." + row[1][1:]
        path.write_text("\n".join(map(";".join, lines)), encoding="utf-8")
        self.assertGreater(self.json_cli("stats", path, "-c", "rpm")["stats"][0]["max"], 6000)
        for row in lines[100:300]:
            row[1] = "n/a"
        path.write_text("\n".join(map(";".join, lines)), encoding="utf-8")
        self.assertIn("WARNING", self.run_cli("trims", path, *definition(self.dir))[1])

    def test_histogram_leaves_faulty_rows_out(self):
        rows = change(drive(), 60, maf=0.0, mafv=0.0, stft1=lambda r: 20 + r["stft1"])
        code, out, _ = self.run_cli("histogram", self.log(rows), "stft1", *definition(self.dir))
        self.assertEqual(code, 0)
        self.assertIn("left out", out)

    def test_full_throttle_is_80_not_84(self):
        bad, _, _ = self.events(change(drive(), tps=lambda r: min(r["tps"], 80.3)))
        self.assertNotIn("throttle", {e["kind"] for e in bad})
        bad, _, _ = self.events(change(drive(), 44, 45, tps=74.7))
        self.one(bad, "throttle", "")


class Review(Base):
    def shown(self, image, xdf, name):
        out = subprocess.run([sys.executable, str(SCRIPTS / "ms45_bin.py"), "show", image, "--def", xdf, name, "--json"],
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)["items"][0]

    def test_cell_goes_into_a_changes_file(self):
        """row, col and map of --json, written by ms45_bin.py apply, land in the cell with that rpm and load."""
        args, path = definition(self.dir), self.log(drive())
        for command, table in (("histogram iga", "ip_iga_bas_ron_98__n__maf"), ("trims", "ip_iga_bas_ron_98__n__maf"),
                               ("trims", "ip_mff_cor_1")):  # rows are rpm in the first, load in the second
            with self.subTest(command=command, table=table):
                name, *rest = command.split()
                out = self.json_cli(name, path, *rest, *args, "--table", table)
                self.assertEqual(out["map"], table)
                cell = next(c for c in out["cells"] if c["rpm"] == 2048 and 190 < c["load"] < 210)
                before = self.shown(args[3], args[1], table)
                value = 20.25 if "iga" in table else 1.25
                changes, new = self.dir / "c.json", self.dir / "new.bin"
                new.unlink(missing_ok=True)
                changes.write_text(json.dumps({"title": "t", "changes": [{"name": out["map"], "reason": "t", "cells": [
                    {"row": cell["row"], "col": cell["col"], "value": value}]}]}), encoding="utf-8")
                done = subprocess.run([sys.executable, str(SCRIPTS / "ms45_bin.py"), "apply", args[3], str(changes), "--def", args[1],
                                       "-o", str(new)], capture_output=True, text=True, check=False)
                self.assertTrue(new.exists(), done.stderr)
                after = self.shown(str(new), args[1], table)
                moved = [(y, x) for y, (a, b) in enumerate(zip(before["values"], after["values"])) for x in range(len(a)) if a[x] != b[x]]
                self.assertEqual(len(moved), 1)
                y, x = moved[0]
                at = {after["y"]["unit"]: after["y"]["values"][y], after["x"]["unit"]: after["x"]["values"][x]}
                self.assertAlmostEqual(at["rpm"], cell["rpm"])
                self.assertAlmostEqual(at["mg/stk"], cell["load"], places=2)

    def test_no_row_and_col_without_a_map(self):
        out = self.json_cli("histogram", self.log(drive()), "iga")
        self.assertEqual(out["map"], "")
        self.assertNotIn("row", out["cells"][0])

    def grouped(self, tail=""):
        lines = ["Time (s);Engine Speed (rpm);Load (mg/stk)"] + [f"{i};{800 + i};200" for i in range(60)]
        lines += [f"{i};3,{i:03};200" for i in range(500, 520)] + ([tail] if tail else [])
        path = self.dir / "th.csv"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.json_cli("stats", path, "-c", "rpm")["stats"][0]["max"], " ".join(self.json_cli("info", path)["notes"])

    def test_separator_that_first_shows_after_forty_rows(self):
        top, notes = self.grouped()
        self.assertEqual(top, 859)  # not 3.5 and not guessed
        self.assertIn("20 cells of 'Engine Speed (rpm)' such as '3,500' are left out", notes)
        self.assertEqual(self.grouped("521;3,521;200.5")[0], 3521)
        self.assertLess(self.grouped("521;3,521;200,5")[0], 860)  # a decimal comma: 3.521

    def test_air_mass_units(self):
        for unit, factor in (("lb/min", 27.21554), ("lb/hr", 0.45359237)):
            path = Path(self.log(change(drive(), maf=lambda r: r["maf"] / factor)))
            path.write_text(path.read_text(encoding="utf-8").replace("Mass Air Flow", f"Mass Air Flow ({unit})", 1), encoding="utf-8")
            self.assertGreater(self.json_cli("stats", path, "-c", "maf")["stats"][0]["max"], 600)
            self.assertEqual(self.json_cli("info", path)["faults"], [])
        path.write_text(path.read_text(encoding="utf-8").replace("lb/hr", "furlong", 1), encoding="utf-8")
        self.assertIn("the unit 'furlong' of 'Mass Air Flow (furlong)' is not known", " ".join(self.json_cli("info", path)["notes"]))

    def test_lambda_at_its_end_in_a_fuel_cut_keeps_the_channel(self):
        rows = change(drive(), afr1=lambda r: 29.4 if r["ti"] == 0 else r["afr1"], afr2=lambda r: 29.4 if r["ti"] == 0 else r["afr2"])
        change(rows, 105, 108, afr1=lambda r: r["afr1"] * 1.12)  # after the first fuel cut
        bad, _, _ = self.events(rows, family="ms45.1")
        self.assertEqual({e["kind"] for e in bad}, {"lambda"})
        self.one(bad, "lambda", "bank 1 lean")

    def test_lambda_that_stands_still_for_a_while_is_left_out_there(self):
        rows = change(drive(), 8, 38, afr1=20.0)
        change(rows, 105, 108, afr1=lambda r: r["afr1"] * 1.12)
        bad, _, _ = self.events(rows, family="ms45.1")
        self.assertLess(self.one(bad, "sensor", "not used as lambda there")["t1"], 39)
        self.assertEqual([e["t0"] > 100 for e in bad if e["kind"] == "lambda"], [True])

    def test_throttle_closed_through_the_pull_is_not_the_limiter(self):
        rows = change(drive(), 40, 50, tps=lambda r: 56.0 if r["pedal"] > 90 else r["tps"],
                      rpm=lambda r: 2500 + (r["t"] - 40) * 410)
        change(rows, 40, 50, maf=lambda r: r["load"] * r["rpm"] / 5555.6, mafv=lambda r: 4.98 * (r["maf"] / 1024) ** (1 / 3))
        bad, _, _ = self.events(rows)
        text = self.one(bad, "throttle", "torque limit")["text"]
        self.assertIn("not the rev limiter", text)
        self.assertFalse([e for e in bad if e["kind"] == "throttle" and ": rev limiter" in e["text"]])

    def test_full_load_air_against_the_manifold_model(self):
        _, every, notes = self.events(drive())
        self.assertNotIn("air", {e["kind"] for e in every})
        self.assertRegex(notes, r"full throttle is (0\.9[89]|1\.0[012]) times ip_eff_vol_slop_max")
        low = {k: (lambda r, k=k: r[k] * 0.8) for k in ("load", "maf")}
        rows = change(drive(), **low)
        change(rows, mafv=lambda r: 4.98 * (r["maf"] / 1024) ** (1 / 3))
        bad, every, _ = self.events(rows)
        self.assertNotIn("air", {e["kind"] for e in bad})
        self.assertIn("both sides can be wrong", self.one(every, "air", "is 0.8")["text"])
        thin = change(rows, amp=800)  # the same air at altitude is what the model asks for
        self.assertNotIn("air", {e["kind"] for e in self.events(thin)[1]})
        self.assertIn("not compared", self.events(drive(), drop=("amp",))[2])


class BlindTests(Base):
    """What readers of real-looking logs missed in the output."""

    def text(self, rows, kind, **how):
        return [e["text"] for e in self.events(rows, **how)[1] if e["kind"] == kind]

    def test_setpoint_copy_is_proven_on_ms450(self):
        def copy(r):
            return 14.7 * (0.88 if r["pedal"] > 90 else 1.0)
        rows = change(drive(), afr1=copy, afr2=copy)
        _, _, notes = self.events(rows)
        self.assertRegex(notes, r"equals the full load table ip_lamb_fl__n within 0\.0\d AFR in (\d+) of \1 rows: it repeats the setpoint")
        self.assertIn("stays at 14.70 through 2 fuel cut(s)", notes)
        self.assertIn("it repeats the setpoint", " ".join(self.json_cli("info", self.log(rows), *definition(self.dir))["notes"]))
        _, _, notes = self.events(drive())  # a sensor behind the same name
        self.assertNotIn("Proof", notes)
        self.assertIn("[assumed]", notes)

    def test_knock_names_the_usual_level(self):
        text = self.one(self.events(change(drive(), 46, 46.3, k5=3.9))[0], "knock", "cylinder 5")["text"]
        found = re.search(r"voltage 3\.9\d V, usual there (\d\.\d+) V, x (\d\.\d),", text)
        self.assertAlmostEqual(3.9 / float(found[1]), float(found[2]), delta=0.1)

    def low_air(self, *trims):
        rows = change(drive(), load=lambda r: r["load"] * 0.8, maf=lambda r: r["maf"] * 0.8,
                      ti=lambda r: r["ti"] and (r["ti"] - 0.6) * 0.8 + 0.6)
        change(rows, mafv=lambda r: 4.98 * (r["maf"] / 1024) ** (1 / 3))
        for key, trim in zip(("stft1", "stft2"), trims):
            change(rows, **{key: lambda r, key=key, trim=trim: r[key] and trim(r["maf"]) + r[key] / 3})
        return self.text(rows, "air")[0]

    def test_low_air_with_numbers_and_the_trend_of_the_trims(self):
        def grow(m):
            return min(m / 12, 9)

        def fade(m):
            return max(9 - m / 12, 0)
        text = self.low_air(grow, grow)
        found = re.search(r"for example (\d+) mg/stk measured and (\d+) expected at \d+ rpm", text)
        self.assertAlmostEqual(int(found[1]) / int(found[2]), 0.8, delta=0.03)
        self.assertIn("grow with air mass", text)
        self.assertIn("a meter that reads low", text)
        self.assertIn("a leak behind the meter", self.low_air(fade, fade))
        for quiet in ((grow, fade), (grow, lambda m: 0), (lambda m: 5, lambda m: 5)):
            self.assertNotIn("In this log", self.low_air(*quiet))

    def test_injection_time_against_the_file(self):
        _, every, notes = self.events(drive())
        self.assertNotIn("fuel-time", {e["kind"] for e in every})
        self.assertRegex(notes, r"injection time at full throttle is (0\.9[89]|1\.0\d)( to 1\.0\d)? times")
        text = self.text(change(drive(), ti=lambda r: r["ti"] and (r["ti"] - 0.6) * 1.12 + 0.6), "fuel-time")[0]
        self.assertRegex(text, r"throttle is 1\.1[123]( to 1\.1[234])? times")
        self.assertRegex(text, r"One factor from 2\d{3} to 6\d{3} rpm: the size of a learned trim")
        even = change(drive(), load=500.0, ti=lambda r: r["ti"] and 500 * 0.06726 / 0.88 * 1.1 * 0.3041 * 1.2 + 0.6)
        change(even, load=lambda r: r["load"] + r["t"] % 1, ti=lambda r: r["ti"] and r["ti"] * (1 + (r["t"] % 1) / 500), maf=lambda r: 500 * r["rpm"] / 5555.6)
        change(even, mafv=lambda r: 4.98 * (r["maf"] / 1024) ** (1 / 3))
        self.assertRegex(self.text(even, "fuel-time")[0], r"throttle is 1\.(19|20) times what")
        # a factor at low rpm only must not come out as a median that fits neither half
        text = self.text(change(drive(), ti=lambda r: r["ti"] and (r["ti"] - 0.6) * (1.12 if r["rpm"] < 3600 else 1.0) + 0.6), "fuel-time")[0]
        self.assertIn("one learned trim alone does not explain it", text)
        bad, every, notes = self.events(change(drive(), ti=lambda r: r["ti"] * 1.2), family="ms45.1")
        self.assertNotIn("times what the file gives", notes + " ".join(e["text"] for e in every))

    def test_injection_time_with_a_factor_of_the_cylinders(self):
        """Six constants in the XDF, one table of six in RomRaider."""
        log = self.log(change(drive(), ti=lambda r: r["ti"] and (r["ti"] - 0.6) * 1.203125 + 0.6))
        for cylinders in ({f"c_ti_as_cyl[{k}]": [1.203125] for k in range(6)}, {"c_ti_as_cyl": [1.203125] * 6}):
            out = self.json_cli("events", log, "--all", *definition(self.dir, cylinders=cylinders))
            self.assertNotIn("fuel-time", {e["kind"] for e in out["events"]})
            self.assertRegex(" ".join(out["notes"]), r"injection time at full throttle is (0\.9[89]|1\.0\d)( to 1\.0\d)? times")

    def test_pulls_with_cams(self):
        rows = change(drive(), 60, gear=4)
        texts = self.text(change(rows, cam_in=lambda r: r["cam_in"] - 5 if r["pedal"] > 90 else r["cam_in"]), "pull")
        self.assertEqual(len(texts), 2)
        self.assertRegex(texts[0], r"gear 3, 2\d{3} to 6\d{3} rpm, \d+ to \d+ km/h; intake cam within [678] deg of ip_cam_sp_1_in_fl__n, "
                                   r"exhaust cam within [12] deg of")
        self.assertIn("gear 4", texts[1])
        out = self.json_cli("info", self.log(rows))
        self.assertEqual([p["gears"] for p in out["full_load_pulls"]], [[3], [4]])
        self.assertGreater(out["full_load_pulls"][0]["to_s"], 49)
        self.assertIn("gear 3, ", self.run_cli("info", self.log(rows))[1])
        self.assertIsNone(self.json_cli("info", self.log(rows, drop=("pedal",)))["full_load_pulls"])

    def test_lean_past_the_end_of_the_air_meter_curve(self):
        def rows(lean, adds):
            out = drive()
            for r in out:
                if r["pedal"] > 90 and r["rpm"] > 5000:
                    r.update(maf=1024.0, load=1024 * 5555.6 / r["rpm"], mafv=4.8)
                elif r["pedal"] > 90:
                    r.update(maf=r["rpm"] * 0.2, load=0.2 * 5555.6, mafv=4.98 * (r["rpm"] * 0.2 / 1024) ** (1 / 3))
                if r["pedal"] > 90 and r["rpm"] > 5300:
                    r.update({k: r[k] * lean for k in ("afr1", "afr2")}, stft1=adds, stft2=adds)
            return out
        text = " ".join(self.text(rows(1.05, 4.0), "load-axis", family="ms45.1"))
        self.assertRegex(text, r"lambda bank 1 0\.8[789] before, 0\.9[234] at the end of it \(target 0\.88\)")
        self.assertIn("short-term trim bank 2 +0.0 to +", text)
        self.assertIn("it goes lean there although the controller adds fuel", text)
        text = " ".join(self.text(rows(1.0, 0.0), "load-axis", family="ms45.1"))
        self.assertIn("at the end of it", text)
        self.assertNotIn("goes lean", text)
        self.assertNotIn("lambda", " ".join(self.text(rows(1.05, 4.0), "load-axis")))  # MS45.0 does not measure it

    def test_one_cylinder_that_is_always_louder(self):
        _, _, notes = self.events(drive())
        self.assertNotIn("higher knock voltage", notes)
        base = {"k2": lambda r: 1.65 * sum(r[f"k{c}"] for c in (1, 3, 4, 5, 6)) / 5}
        _, _, notes = self.events(change(drive(), **base))
        self.assertRegex(notes, r"cylinder 2 has a higher knock voltage all the time.*idle x 1\.6\d.*fuel cut x 1\.6\d")
        rows = change(change(drive(), **base), k2=lambda r: r["k2"] * (1.5 if r["pedal"] > 90 else 1))
        self.assertNotIn("higher knock voltage", self.events(rows)[2])

    def half_open(self, later):
        """Throttle over rpm in the pull in third gear; later: what it is in the pull in fourth."""
        rows = change(drive(), 60, gear=4)
        return self.text(change(change(rows, 0, 60, tps=lambda r: 65 - r["rpm"] / 700 if r["pedal"] > 90 else r["tps"]), 60,
                                tps=lambda r: later(r["rpm"]) if r["pedal"] > 90 else r["tps"]), "throttle")[0]

    def test_throttle_that_follows_rpm_not_gear(self):
        self.assertIn("follows rpm, not gear", self.half_open(lambda n: 65 - n / 700))
        text = self.half_open(lambda n: 40 + n / 700)
        self.assertNotIn("follows rpm", text)
        self.assertIn("torque limit, gearbox or DSC", text)

    def test_a_short_closure_does_not_get_the_cause_of_the_pulls(self):
        rows = change(change(drive(), 60, gear=4), tps=lambda r: 65 - r["rpm"] / 700 if r["pedal"] > 90 else r["tps"])
        change(rows, 85, 86, pedal=100, gear=2, tps=lambda r: 12.0 if 85.35 <= r["t"] < 85.95 else 84.0)
        texts = self.text(rows, "throttle")
        self.assertEqual(["follows rpm" in text for text in texts], [True, False, True], texts)
        self.assertIn("torque limit, gearbox or DSC", texts[1])

    def test_pull_ends_at_a_gap(self):
        rows = change(drive(), 45, t=lambda r: r["t"] + 60)
        pulls = self.json_cli("info", self.log(rows), *definition(self.dir))["full_load_pulls"]
        self.assertEqual(len(pulls), 3)
        self.assertLess(pulls[0]["to_s"], 45.1)
        self.assertGreater(pulls[1]["from_s"], 104.9)

    def test_slow_log_has_no_gaps(self):
        """Steps over 1 s are the normal rate of a slow log: they neither end a pull nor reject a trim."""
        path = self.log(drive()[::24])  # 1.2 s per row
        self.assertEqual(len(self.json_cli("info", path)["full_load_pulls"]), 2)
        code, out, err = self.run_cli("trims", path)
        self.assertEqual(code, 0, err)
        self.assertNotIn("after a gap", out + err)

    def joined(self, *parts):
        """Recordings without a time column, joined with a repeated header."""
        path = self.dir / "joined.csv"
        lines = [Path(self.log(rows)).read_text(encoding="utf-8").splitlines() for rows in parts]
        path.write_text("\n".join(line.split(",", 1)[1] for part in lines for line in part) + "\n", encoding="utf-8")
        return path

    def test_pull_ends_where_another_recording_starts(self):
        full = [r for r in drive() if r["pedal"] > 90 and r["t"] < 60]
        cruise = [r for r in drive() if r["pedal"] <= 90][:200]
        for short, want in ((60, 2), (16, 0)):  # rows of full load on each side of the join; 16 are under PULL_S
            half = full[20:20 + short]
            path = self.joined(cruise + half, half + cruise)
            pulls = self.json_cli("info", path, "--rate", str(HZ))["full_load_pulls"]
            self.assertEqual(len(pulls), want, pulls)
        # full load that stops one row before the join is not merged with the next recording either
        path = self.joined(cruise + half + cruise[-1:], half + cruise)
        self.assertEqual(self.json_cli("info", path, "--rate", str(HZ))["full_load_pulls"], [])

    def test_trims_settle_again_where_another_recording_starts(self):
        path = self.joined(drive(), drive())
        self.assertIn("after a gap 1", "".join(self.run_cli("trims", path, "--rate", str(HZ))[1:]))

    def test_duty_shows_the_row_with_the_peak(self):
        rows = change(drive(), 40, 50, ti=lambda r: 19.0 if r["rpm"] < 5700 else 18.0)
        found = re.search(r"up to (\d+)% at (\d+) rpm, load \d+, (\d+\.\d) ms", self.text(rows, "duty")[0])
        self.assertAlmostEqual(int(found[1]), int(found[2]) * float(found[3]) / 1200, delta=0.6)

    def test_pressure_channels_without_a_sensor(self):
        rows = drive()
        for r in rows:
            r["Manifold Pressure"], r["Fuel Pressure"] = 100.0, 0.0
        out = self.json_cli("channels", self.log(rows, extra=("Manifold Pressure", "Fuel Pressure")))
        flags = {c["column"]: c["flags"] for c in out["channels"]}
        self.assertEqual(flags["Manifold Pressure"], ["constant", "no sensor"])
        self.assertEqual(flags["Fuel Pressure"], ["constant", "no sensor"])
        self.assertIn("says nothing about boost", " ".join(out["notes"]))
        self.assertIn("says nothing about rail pressure", " ".join(out["notes"]))
        for r in rows:  # an external sensor that hangs is still a fault
            r["Fuel Pressure"] = 350.0
        out = self.json_cli("channels", self.log(rows, extra=("Fuel Pressure",)))
        self.assertIn("stuck while running", next(c["flags"] for c in out["channels"] if c["column"] == "Fuel Pressure"))

    def test_raised_model_with_stock_load_setpoints(self):
        real = Definition.write

        def with_model(asked, factor):
            def write(d, folder):
                d.items = [i for i in d.items if "ip_eff_vol_slop_max" not in i]
                d.curve("ip_eff_vol_slop_max", lambda n: factor * 0.7 * n / 6016, 0.000184, 0, 2)
                d.map("ip_maf_sp", lambda n, m: asked * m / 600, MAF_STEP, 0, 2)
                return real(d, folder)
            with mock.patch.object(Definition, "write", write):
                return self.half_open(lambda n: 50)
        self.assertIn("the model was raised, the load setpoints were not", with_model(940, 1.7))
        self.assertNotIn("the model was raised", with_model(1300, 1.7))
        self.assertNotIn("the model was raised", with_model(940, 1.0))


if __name__ == "__main__":
    unittest.main()
