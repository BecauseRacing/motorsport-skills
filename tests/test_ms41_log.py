"""Tests for plugins/ecu/skills/bmw-ms41/scripts/ms41_log.py.

Every log, definition and image here is synthetic. The column names are those of e36cli and of the BimmerStein logger
definition, item names and storage scalings those of the public definitions. The engine is a small model with a known
fuel error, so the tests can compare the result with the truth.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms41/scripts"
sys.path.insert(0, str(SCRIPTS))

import ms41_bin  # noqa: E402
import ms41_log as ml  # noqa: E402

BS = {"rpm": "Engine RPM", "maf": "Mass Air Flow", "mafv": "MAF Sensor Voltage", "load": "Engine Load", "tps": "Throttle Position", "clt": "Coolant Temp",
      "vs": "Vehicle Speed", "vb": "Battery Voltage", "ti": "Injector PW", "st1": "Fuel Trim ST", "st2": "Fuel Trim ST B2", "lt1": "Fuel Trim LT",
      "lt2": "Fuel Trim LT B2", "add1": "Fuel Trim Additive", "add2": "Fuel Trim Additive B2", "o1": "Front O2 B1 Voltage", "o2": "Front O2 B2 Voltage",
      "e989": "Ignition Advance", "e98d": "Knock Retard", "e9d9": "Knock Retard (Global)", "wb": "Wideband AFR"}
E36 = {"rpm": "rpm", "maf": "maf", "mafv": "maf_volts?", "load": "load?", "tps": "tps", "clt": "coolant_temp", "vs": "vss", "vb": "battery", "ti": "inj_pw?",
       "st1": "stft_b1?", "st2": "stft_b2?", "lt1": "ltft_b1?", "lt2": "ltft_b2?", "add1": "add_b1?", "add2": "add_b2?", "o1": "o2_front_b1?",
       "o2": "o2_front_b2?", "e989": "ignition_advance", "e98d": "knock_retard?", "e9d9": "knock_retard_global?"}
NO_WB = [k for k in BS if k != "wb"]
RPM, LOAD = [640, 1120, 2016, 3008, 4000, 6016], [100, 200, 300, 400, 600]
MS_PER_MG = 0.024
STEP = 1389 / 65535


def curve(volts: float) -> float:
    return round((volts / 5) ** 2 * 1000 * 64) / 64


def volts_of(kg: float) -> float:
    return 5 * math.sqrt(max(kg, 0) / 1000)


class Engine:
    """Rows at 5 Hz. The DME computes base = load x 0.024; the engine needs (1 + error) times that."""

    HZ = 5

    def __init__(self, error=(8.0, 8.0), adapted=(3.0, 3.0), clt=90.0, mode="adaptation"):
        self.error, self.adapted, self.clt, self.mode, self.rows = error, adapted, clt, mode, []

    def hold(self, seconds, rpm, load, tps, state="closed", lam=0.88, spark=20.0, **more):
        for _ in range(int(seconds * self.HZ)):
            n = len(self.rows)
            wave = 1 if n % 6 < 3 else -1           # the controller works around the error, the sensor switches
            row = {"t": n / self.HZ, "rpm": rpm + 4 * (n % 3), "tps": tps, "clt": self.clt, "vs": 0 if rpm < 1200 else 60, "vb": 14.1, "e9d9": -48.0}
            row["maf"] = load * row["rpm"] / 5555.6
            row["mafv"], row["load"] = volts_of(row["maf"]), load
            row["e989"], row["e98d"] = 24.144, spark
            for b in (1, 2):
                control = self.error[b - 1] - self.adapted[b - 1] + 1.0 * wave if state == "closed" else 0.0
                total = self.adapted[b - 1] + control
                row[f"st{b}"], row[f"lt{b}"] = control, self.adapted[b - 1] if self.mode == "adaptation" else round((1 + total / 100) * 4096) / 40.96 - 100
                row[f"add{b}"] = 0.0
                row[f"o{b}"] = {"closed": 4.7 if wave > 0 else 0.5, "full": 0.3 + 0.02 * (n % 5), "cut": 4.8, "off": 4.6}[state]
                if b == 1:
                    row["ti"] = 0.0 if state in ("cut", "off") else load * MS_PER_MG * (1 + total / 100) * (1 / lam if state == "full" else 1)
            row["wb"] = 14.7 * {"closed": 1.0 + 0.01 * wave, "full": lam * (1 + 0.002 * wave), "cut": 1.4, "off": 1.4}[state]
            row.update({k: v(n, row) if callable(v) else v for k, v in more.items()})
            self.rows.append(row)
        return self


def drive(**kw) -> Engine:
    e = Engine(**kw)
    return (e.hold(8, 700, 110, 0, spark=17.25).hold(10, 2000, 200, 10).hold(10, 3000, 300, 20).hold(4, 3000, 60, 0, "cut").hold(8, 700, 110, 0, spark=17.25)
            .hold(8, 4000, 400, 35))


def csv(rows, names, digits=5, keys=None, time="Time", stamp=False) -> str:
    keys = keys or [k for k in names if k in rows[0]]
    lines = [",".join([time, *(["Datetime"] if stamp else []), *(names[k] for k in keys)])]
    for r in rows:
        cells = ["" if r[k] is None else f"{r[k]:.{digits}g}" for k in keys]
        lines.append(",".join([f"{r['t']:.3f}", *(["2026-01-31 12:00:00.000"] if stamp else []), *cells]))
    return "\n".join(lines) + "\n"


class Definition:
    """A 24 KB partial of ID59 (or ID12) and its XDF: number of points before each axis, pointers before each table."""

    def __init__(self, family="ID59", speeds=RPM, loads=LOAD, fuel=MS_PER_MG, percent=False, trims_off=False):
        self.family = family
        self.data, self.items, self.at = bytearray(b"\xff" * 0x6000), [], 0x200
        self.data[0:2] = (0x100).to_bytes(2, "little")
        self.data[0x0C:0x12] = b"065901" if family == "ID59" else b"091201"
        rpm, load = self.axis(speeds, 1, "X*32"), self.axis(loads, 2, f"X*{STEP}")
        base = [[v * fuel for v in loads] for _ in speeds]
        self.table("ip_tib__n__maf", base, 2, "X*349.52/65535", 349.52 / 65535, 0, rpm, load)
        self.table("ip_ti_ivvt__n__maf", [[0.0] * len(loads)] * len(speeds), 2, "(X-32768)*349.52/65535", 349.52 / 65535, 32768, rpm, load)
        self.table("ip_igab__n__maf", [[20.0] * len(loads)] * len(speeds), 1, "(X*0.375)-23.625", 0.375, 63, rpm, load)
        self.table("ip_iga_ivvt__n__maf", [[2.25] * len(loads)] * len(speeds), 1, "(X-128)*0.375", 0.375, 128, rpm, load)
        self.table("ip_igab_is__n__maf", [[15.0] * len(loads)] * len(speeds), 1, "(X*0.375)-23.625", 0.375, 63, rpm, load)
        if percent:                     # as Rustle's RomRaider file has it
            self.table("ip_ti_fl__n", [[13.6]] * len(speeds), 1, "X*0.392", 0.392, 0, rpm, units="Enrichment (%)")
        else:
            self.table("ip_ti_fl__n", [[0.136]] * len(speeds), 1, "X/256", 1 / 256, 0, rpm)
        if trims_off:
            for name in ("c_lam_max", "c_lam_min", "c_ti_ad_fac_max", "c_ti_ad_fac_min", "c_ti_ad_add_max", "c_ti_ad_add_min"):
                self.table(name, [[0]], 2, "(X-32768)*100/65535", 100 / 65535, 32768)
        self.table("id_pvs_fl__n", [[60.0]] * len(speeds), 1, "X*119.5/255", 119.5 / 255, 0, rpm)
        volts, warm = self.axis([6, 10, 14, 16], 1, "X*0.102"), self.axis([-30, 0, 60, 90], 1, "X*0.75-48")
        self.table("ip_ti_add_dly__vb", [[3.5], [1.0], [0.55], [0.4]], 1, "X*10.87/255", 10.87 / 255, 0, volts)
        self.table("ip_n_sp_is__tco", [[1120], [800], [720], [700]], 1, "X*10", 10, 0, warm)
        kmh = self.axis([10, 40, 90, 110, 120], 1, "X")
        if family == "ID12":
            for box, last in (("Manual", 6496), ("Automatic", 6496)):
                for kind, more in (("Hard Limiter", 0), ("Immediate", 96)):
                    self.table(f"Engine Speed Limiter ({kind}) vs Vehicle Speed - {box} (new)",
                               [[(6720 if box == "Manual" else 6496) + more]] * 4 + [[last + more]], 1, "X*32", 32, 0, kmh)
        else:
            self.table("c_n_max", [[6496]], 1, "X*32", 32, 0)
            self.table("c_n_max_max", [[6592]], 1, "X*32", 32, 0)
        self.table("c_n_max_vs_diag", [[5248]], 1, "X*32", 32, 0)
        self.table("c_vs_max", [[210]], 1, "X", 1, 0)
        self.table("c_tco_min_fl", [[75]], 1, "X*0.75-48", 0.75, 64)
        self.table("c_vs_min_fl", [[120]], 1, "X", 1, 0)
        self.table(ml.md.MAF_CURVE, [[curve(k * 4 * 5 / 1023) for k in range(256)]], 2, "X/64", 1 / 64, 0)

    def put(self, values, size) -> int:
        at = self.at
        raw = b"".join(int(v).to_bytes(size, "little") for v in values)
        self.data[at:at + len(raw)] = raw
        self.at = at + len(raw) + (at + len(raw)) % 2
        return at

    def axis(self, points, size, equation):
        inverse = {"X*32": lambda v: v / 32, f"X*{STEP}": lambda v: v / STEP, "X*0.102": lambda v: v / 0.102, "X": lambda v: v, "X*0.75-48": lambda v: (v + 48) / 0.75}[equation]
        self.at += size % 2
        head = self.put([len(points)] + [round(inverse(p)) for p in points], size)
        return head, len(points), size, equation

    def table(self, name, rows, size, equation, slope, offset, y=None, x=None, units=""):
        for a in (x, y):
            if a:
                self.put([a[0]], 2)
        at = self.put([round(v / slope + offset) for r in rows for v in r], size)
        axes = ""
        for key, a in (("x", x), ("y", y)):
            if a:
                axes += (f'<XDFAXIS id="{key}"><EMBEDDEDDATA mmedaddress="0x{a[0] + a[2]:X}" mmedelementsizebits="{8 * a[2]}" mmedcolcount="{a[1]}"/>'
                         f'<MATH equation="{a[3]}"/></XDFAXIS>')
        self.items.append(f'<XDFTABLE uniqueid="0x{len(self.items) + 1:X}"><title>{name}</title>{axes}<XDFAXIS id="z"><EMBEDDEDDATA mmedaddress="0x{at:X}" '
                          f'mmedelementsizebits="{8 * size}" mmedrowcount="{len(rows)}" mmedcolcount="{len(rows[0])}"/><units>{units}</units><MATH equation="{equation}"/></XDFAXIS></XDFTABLE>')

    def write(self, folder: Path):
        (folder / "cal.bin").write_bytes(self.data)
        (folder / "cal.xdf").write_text('<XDFFORMAT><XDFHEADER><deftitle>Siemens MS41 ' + self.family + '</deftitle></XDFHEADER>' + "".join(self.items) + "</XDFFORMAT>", encoding="utf-8")
        return ["--def", str(folder / "cal.xdf"), "--bin", str(folder / "cal.bin")]


class LogTestCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def file(self, text: str) -> str:
        path = self.dir / "log.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_log(self, command, text, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ml.main([command, self.file(text), *args])
        self.assertNotIn("internal error", err.getvalue())
        return code, out.getvalue(), err.getvalue()

    def data(self, command, text, *args):
        code, out, err = self.run_log(command, text, "--json", *args)
        self.assertTrue(out, err)
        return code, json.loads(out)

    def refuse(self, command, text, *args) -> str:
        code, _, err = self.run_log(command, text, *args)
        self.assertEqual(code, 2, err)
        return err

    @staticmethod
    def corrections(blob):
        return [c["correction"] for c in blob["cells"]]


def said(blob, part, where="problems") -> bool:
    return any(part in t for t in blob[where])


class Reading(LogTestCase):
    def test_bimmerstein_and_e36cli(self):
        rows = drive().rows
        for names, time, stamp, style in ((BS, "Time", True, "BimmerStein"), (BS, "Time", False, "BimmerStein"), (E36, "t", False, "e36cli")):
            code, blob = self.data("summary", csv(rows, names, time=time, stamp=stamp))
            self.assertEqual((blob["style"], blob["rows"]), (style, len(rows)))
            self.assertAlmostEqual(blob["channels"]["maf"]["max"], max(r["maf"] for r in rows), delta=0.01)

    def test_units_in_brackets_are_converted(self):
        rows = [dict(r, maf=r["maf"] / 3.6, clt=r["clt"] * 1.8 + 32, tps=r["tps"] * 1.195) for r in drive().rows]
        names = {"rpm": "Engine Speed (rpm) [P8]", "maf": "Mass Airflow (g/s) [P12]", "clt": "Coolant Temperature (F) [P2]", "tps": "Throttle Position (\u00b0)", "load": "Load [mg/stroke]"}
        names["load"] = "Engine Load [mg/stroke]"
        _, blob = self.data("summary", csv([dict(r, t=r["t"] * 1000) for r in rows], names, time="Time (msec)"))
        self.assertEqual(blob["style"], "other CSV")
        self.assertAlmostEqual(blob["channels"]["clt"]["max"], 90, delta=0.1)
        self.assertAlmostEqual(blob["channels"]["tps"]["max"], 35, delta=0.1)
        self.assertTrue(said(blob, "load fits air mass / speed", "held"))

    def test_semicolons_and_decimal_commas(self):
        text = csv(drive().rows, BS).replace(",", ";").replace(".", ",")
        self.assertAlmostEqual(self.data("summary", text)[1]["channels"]["vb"]["max"], 14.1, delta=0.01)

    def test_unknown_or_missing_unit_is_not_guessed(self):
        rows = drive().rows
        for heading, part in (("Mass Airflow (flurbs)", "'flurbs' is not known"), ("Mass Airflow", "no unit")):
            text = csv(rows, {"rpm": "Engine Speed (rpm)", "maf": heading}, time="Time (s)")
            code, blob = self.data("summary", text)
            self.assertEqual(code, 1)
            self.assertNotIn("maf", blob["channels"])
            self.assertTrue(said(blob, part), blob["problems"])
        _, blob = self.data("summary", text, "--unit", "maf=kg/h")
        self.assertIn("maf", blob["channels"])
        self.assertIn("unknown unit", self.refuse("summary", text, "--unit", "maf=flurbs"))
        self.assertIn("does not fit", self.refuse("summary", text, "--unit", "maf=V"))

    def test_map_by_hand(self):
        text = csv(drive().rows, {"rpm": "Engine Speed (rpm)", "maf": "Luft (kg/h)"}, time="Time (s)")
        self.assertIn("maf", self.data("summary", text, "--map", "maf=Luft (kg/h)")[1]["channels"])
        self.assertIn("no column", self.refuse("summary", text, "--map", "maf=Luftt"))
        self.assertIn("KEY=VALUE", self.refuse("summary", text, "--map", "air=Luft (kg/h)"))

    def test_gaps_joins_and_dropped_rows(self):
        rows = drive().rows
        head, *lines = csv(rows, E36, time="t").splitlines()
        blank = lines[50].split(",")[0] + "," * head.count(",")
        joined = [head, *lines[:50], blank, *[x for x in lines[80:120]], "12.3,55", head, *lines[:60]]
        code, blob = self.data("summary", "\n".join(joined))
        self.assertEqual((code, blob["dropped"], blob["joined"], blob["empty"], len(blob["gaps"])), (1, 1, 1, 1, 1))
        _, blob = self.data("summary", "\n".join([head, *lines[:50], "t,rpm,maf", *["1,2,3"] * 5]))
        self.assertTrue(said(blob, "different columns"))

    def test_bad_files(self):
        self.assertIn("header line", self.refuse("summary", "Time\n1\n"))
        self.assertIn("first column must be the time", self.refuse("summary", "rpm,maf\n1,2\n2,3\n"))
        self.assertIn("no engine speed", self.refuse("summary", "t,maf\n1,2\n2,3\n"))
        self.assertIn("JSON", self.refuse("summary", '{"t": 1}\n{"t": 2}\n'))
        self.assertIn("does not advance", self.refuse("summary", "t,rpm\n1,2\n1,3\n"))
        self.assertIn("repeat", self.refuse("summary", "t,rpm,rpm\n1,2,2\n2,3,2\n"))

    def test_hostile_cells(self):
        head, *lines = csv(drive().rows, BS).splitlines()
        self.assertIn("not closed", self.refuse("summary", "\n".join([head, *lines[:50], '"' + lines[50], *lines[51:]])))
        self.assertIn("field larger", self.refuse("summary", "\n".join([head, *lines, "x" * 200000])))
        for bad in ("nan", "inf", "1e308", "-1e308", "abc", ""):
            broken = [",".join([line.split(",")[0], *[bad if (i + k) % 40 == 0 else c for k, c in enumerate(line.split(",")[1:])]]) for i, line in enumerate(lines)]
            for command in ("summary", "fuel", "duty", "idle", "spark"):
                self.run_log(command, "\n".join([head, *broken]))
        self.assertEqual(self.data("summary", "\r".join([head, *lines]))[1]["rows"], len(lines))
        tabs = csv(drive().rows, BS).replace(",", "\t").replace(".", ",")
        self.assertEqual(self.data("summary", tabs)[1]["rows"], len(lines))


class ChannelRules(LogTestCase):
    def test_frozen_advance_is_no_angle(self):
        _, blob = self.data("spark", csv(drive().rows, BS))
        self.assertTrue(said(blob, "this is no angle", "corrected"))
        self.assertTrue(all(c["max"] <= 20 for c in blob["cells"]))
        self.assertTrue(said(blob, "no proof of no knock", "notes"))

    def test_both_spark_channels_moving_is_not_decided(self):
        rows = [dict(r, e989=20 + i % 4, e98d=-(i % 3)) for i, r in enumerate(drive().rows)]
        code, blob = self.data("spark", csv(rows, BS))
        self.assertEqual(code, 1)
        self.assertTrue(blob["withheld"])
        self.assertTrue(self.data("spark", csv(rows, BS), "--spark", "e989")[1]["cells"])

    def test_retard_in_the_correction_channel(self):
        rows = drive().rows
        for r in rows[60:63]:
            r["e989"] = 0.373 * 114 - 23.6
        code, blob = self.data("spark", csv(rows, BS))
        self.assertEqual((code, len(blob["corrections"]), blob["corrections"][0]["lowest"]), (1, 1, -5.25))

    def test_raw_zero_is_no_angle(self):
        rows = drive().rows
        rows[45]["e98d"] = -48.0
        _, blob = self.data("spark", csv(rows, BS))
        self.assertGreater(min(c["min"] for c in blob["cells"]), 0)

    def test_summary_shows_the_values_in_use(self):
        rows = [dict(r, load=r["maf"] * 0.08478) for r in drive(mode="total").rows]
        _, blob = self.data("summary", csv(rows, BS))
        load = blob["channels"]["load"]
        self.assertGreater(load["max"], 300)
        self.assertLess(load["logged"][2], 40)
        self.assertIsNone(blob["channels"]["maf"]["logged"])
        out = self.run_log("summary", csv(rows, BS))[1]
        self.assertRegex(next(t for t in out.splitlines() if t.split()[:1] == ["load"]), r"corrected, logged [\d.]+ to [\d.]+$")

    def test_knock_retard_column_that_is_the_angle(self):
        text = "'Knock Retard' is the ignition angle, as on a 1429373. This log holds no knock retard"
        self.assertTrue(said(self.data("summary", csv(drive().rows, BS))[1], text, "corrected"))
        rows = [dict(r, e989=20 + (i % 5), e98d=0.0) for i, r in enumerate(drive().rows)]
        self.assertFalse(said(self.data("summary", csv(rows, BS))[1], "holds no knock retard", "corrected"))

    def test_load_with_the_wrong_address_is_rebuilt(self):
        for factor in (0.25 ** -1 * 0.021195, 7.0):
            rows = [dict(r, load=r["maf"] * factor) for r in drive().rows]
            _, blob = self.data("summary", csv(rows, BS))
            self.assertTrue(said(blob, "load rebuilt", "corrected") and said(blob, "the air mass", "corrected"), blob["corrected"])
        _, blob = self.data("summary", csv([dict(r, load=r["clt"] + 3 * r["tps"]) for r in drive().rows], BS))
        self.assertTrue(said(blob, "load rebuilt", "corrected"))
        self.assertTrue(said(self.data("summary", csv(drive().rows, BS))[1], "load fits", "held"))

    def test_load_off_by_a_plain_factor_is_not_decided(self):
        """2048 kg/h mode (2) or g/s taken for kg/h (3.6): the air mass is wrong, not the load."""
        for factor in (2, 3.6):
            text = csv([dict(r, maf=r["maf"] / factor) for r in drive().rows], BS, keys=NO_WB)
            code, blob = self.data("fuel", text)
            self.assertEqual((code, set(self.corrections(blob))), (1, {None}))
            self.assertTrue(said(blob, f"{factor} times air mass / speed at every load") and said(blob, "--load log", "withheld"))
            code, blob = self.data("fuel", text, "--load", "log")
            self.assertEqual({c["load"] for c in blob["cells"]}, {100, 200, 300, 400})
            self.assertTrue(all(abs(c - 8) < 0.4 for c in self.corrections(blob)))

    def test_battery_of_the_wrong_address_stays_out(self):
        for volts in (0.1, 2.0, 5.0):
            _, blob = self.data("summary", csv([dict(r, vb=volts) for r in drive().rows], BS))
            self.assertNotIn("vb", blob["channels"])
            self.assertTrue(said(blob, "0xFB45 is right", "corrected"))

    def test_1429373_logged_with_the_column_of_1429861(self):
        """Total factor in the scale of the adaptation, additive trim with an offset it does not have, battery 0."""
        rows = []
        for r in drive(mode="total").rows:
            r = dict(r, vb=0.1, load=r["maf"] * 0.08478)
            for b in "12":
                r["lt" + b] = (round((r["lt" + b] + 100) * 40.96) - 32768) / 655.35
                r["add" + b] = (0 - 32768) * 0.00534
            rows.append(r)
        _, blob = self.data("fuel", csv(rows, BS, digits=8, keys=NO_WB))
        for text in ("total fuel factor", "a value without offset", "0xFB45 is right", "load rebuilt"):
            self.assertTrue(said(blob, text, "corrected"), text)
        self.assertTrue(blob["cells"])
        for c in self.corrections(blob):
            self.assertAlmostEqual(c, 8, delta=0.4)

    def test_total_factor_does_not_get_the_short_trim_added(self):
        rows = drive(mode="total").rows
        _, blob = self.data("fuel", csv(rows, E36, time="t"))
        for c in self.corrections(blob):
            self.assertAlmostEqual(c, 8, delta=0.4)

    def test_short_trim_high_byte(self):
        rows = [dict(r, st1=math.floor(r["st1"] / 100 * 256) * 100 / 256) for r in drive(error=(8, 9.7)).rows]
        for i, r in enumerate(rows):
            r["st1"] += (i % 5) * 100 / 256
        self.assertTrue(said(self.data("summary", csv(rows, BS))[1], "read as its high byte", "corrected"))

    def test_swapped_bytes_of_a_trim_are_refused(self):
        rows = [dict(r, st1=[-43.0, 12.0, 47.0][i % 3]) for i, r in enumerate(drive().rows)]
        _, blob = self.data("fuel", csv(rows, BS, keys=NO_WB))
        self.assertTrue(said(blob, "byte order"))
        self.assertFalse(blob["cells"])

    def test_total_factor_that_reads_raw_zero(self):
        names = dict(BS, lt1="Lambda Integrator B1", lt2="Lambda Integrator B2")
        image = Definition().write(self.dir)
        commands = (("fuel",), ("fuel", "--by", "maf"), ("fuel", "--bank", "2"), ("fuel", *image), ("maps", *image), ("warmup", *image), ("duty",), ("idle",))
        clean = drive(mode="total").rows
        for dead in (range(len(clean)), range(60, 75), range(60, 160, 7), (62,)):
            text = csv([dict(r, lt1=-100.0) if i in dead else r for i, r in enumerate(clean)], names, keys=NO_WB)
            for command, *more in commands:
                with self.subTest(command=command, more=more, dead=len(dead)):
                    code, blob = self.data(command, text, *more)
                    self.assertEqual(code, 1)
                    self.assertTrue(said(blob, "long trim 1 reads -100 % (raw 0)"), blob["problems"])
        for c in self.corrections(self.data("fuel", text)[1]):
            self.assertAlmostEqual(c, 8, delta=0.4)

    def test_raw_zero_with_the_engine_off_is_no_problem(self):
        rows = Engine(mode="total").hold(3, 0, 0, 0, "off", lt1=-100.0).rows + drive(mode="total").rows
        rows = [dict(r, t=i / Engine.HZ) for i, r in enumerate(rows)]
        _, blob = self.data("duty", csv(rows, dict(BS, lt1="Lambda Integrator B1", lt2="Lambda Integrator B2")))
        self.assertFalse(said(blob, "raw 0"))
        self.assertTrue(said(blob, "with the engine off", "corrected"))

    def test_raw_zero_spikes_do_not_make_an_adaptation_the_total_factor(self):
        rows = [dict(r, lt1=-100.0) if i % 20 == 5 else r for i, r in enumerate(drive().rows)]
        _, blob = self.data("fuel", csv(rows, BS, keys=NO_WB))
        self.assertFalse(said(blob, "long trim 1 is the total fuel factor", "corrected"))
        self.assertTrue(said(blob, "long trim 1 reads -100 % (raw 0)"))

    def test_slow_adaptation_with_one_decimal_is_no_total_factor(self):
        """9.1 to 9.6 % all pass for multiples of 1/4096, because 0.1 % is close to four of them."""
        rows = drive(error=(12.0, 12.0)).rows
        for i, r in enumerate(rows):
            r["lt1"] = r["lt2"] = round(9.15 + 0.4 * i / len(rows), 1)
        self.assertGreaterEqual(len({r["lt1"] for r in rows}), 4)
        code, blob = self.data("fuel", csv(rows, BS, keys=NO_WB))
        self.assertFalse(said(blob, "is the total fuel factor", "corrected"), blob["corrected"])
        self.assertEqual((code, blob["withheld"]), (0, []))
        self.assertTrue(blob["cells"])

    def test_channel_number_left_in_the_voltage(self):
        rows = [dict(r, o1=(round(r["o1"] * 204.6) + (6 << 12)) / 204.6) for r in drive().rows]
        _, blob = self.data("summary", csv(rows, BS, digits=8))
        self.assertTrue(said(blob, "top 4 bits", "corrected"))
        self.assertEqual(blob["channels"]["bank1"]["sensor"], "swings")

    def test_percent_lambda_of_newer_e36cli_files(self):
        rows = [dict(r, o1=100 - r["o1"] * 20, o2=100 - r["o2"] * 20) for r in drive().rows]
        _, blob = self.data("summary", csv(rows, dict(E36, e98d="ignition_angle"), time="t"))
        self.assertTrue(said(blob, "swings from 0.5 to 4.8 V", "held"), blob["held"])

    def test_percent_is_seen_without_other_new_names(self):
        """A dead sensor then reads about 2, which looks like volts."""
        rows = [dict(r, o1=100 - 4.88 * 20, o2=100 - r["o2"] * 20) for r in drive().rows]
        _, blob = self.data("summary", csv(rows, E36, time="t"))
        self.assertTrue(said(blob, "sensor 1 stands still at 4.88 V"), blob["problems"])
        self.assertTrue(said(blob, "sensor 2 swings from 0.5 to 4.8 V", "held"))

    def test_healthy_log_has_no_problem(self):
        code, blob = self.data("summary", csv([dict(r, vanos=18.73) for r in drive().rows], dict(BS, vanos="VANOS Measured Angle")))
        self.assertEqual((code, blob["problems"]), (0, []))
        self.assertTrue(said(blob, "meaning open", "notes"))


class Fuel(LogTestCase):
    trims = NO_WB

    def fuel(self, rows, *args, keys=None):
        return self.data("fuel", csv(rows, BS, keys=keys or self.trims), *args)

    def test_known_error_is_found(self):
        code, blob = self.fuel(drive().rows)
        self.assertEqual((code, blob["withheld"], blob["problems"]), (0, [], []))
        self.assertGreaterEqual(len(blob["cells"]), 4)
        for c in self.corrections(blob):
            self.assertAlmostEqual(c, 8, delta=0.4)
        self.assertGreater(blob["excluded"]["overrun"], 10)
        self.assertGreater(blob["excluded"]["transient"], 3)
        self.assertIn("warm", blob["thresholds_assumed"])

    def test_additive_trim_is_shown_apart(self):
        for mode in ("adaptation", "total"):        # the adaptation itself, or the term in use = adaptation x 800 / rpm
            rows = []
            for r in drive(mode=mode).rows:
                term = 0.2 * 800 / r["rpm"]
                rows.append(dict(r, **{f"add{b}": term if mode == "total" else 0.2 for b in (1, 2)}, ti=r["ti"] + term if r["ti"] else 0.0))
            _, blob = self.fuel(rows)
            for c in blob["cells"]:
                want = 0.2 * 800 / c["rpm"] / (c["load"] * MS_PER_MG) * 100
                if c["rpm"] >= 2000:
                    self.assertAlmostEqual(c["additive"], want, delta=0.3)
                self.assertAlmostEqual(c["correction"], 8 + c["additive"], delta=0.4)

    def test_only_used_rows_count_for_the_edge_cell(self):
        rows = drive().hold(8, 3000, 1000, 20).rows      # beyond the last load of the plain grid, 1400, is not
        note = "beyond the last breakpoint"
        self.assertNotIn(note, self.run_log("fuel", csv(rows, BS, keys=self.trims))[1])
        high = drive().hold(8, 3000, 1500, 20).rows
        self.assertIn(f"38 rows lie {note}", self.run_log("fuel", csv(high, BS, keys=self.trims))[1])
        stuck = [dict(r, st1=27.99, st2=27.99) if r["load"] > 1400 else r for r in high]
        self.assertNotIn(note, self.run_log("fuel", csv(stuck, BS, keys=self.trims))[1])

    def test_load_that_reads_zero_is_rebuilt(self):
        _, blob = self.fuel([dict(r, load=0.0) for r in drive().rows])
        self.assertTrue(said(blob, "load rebuilt as air mass", "corrected"), blob["corrected"])

    def test_dead_sensor_that_looks_lean(self):
        for level in (4.89, 0.1):
            rows = [dict(r, o1=level + 0.005 * (i % 3)) for i, r in enumerate(drive().rows)]
            code, blob = self.fuel(rows)
            self.assertEqual((code, blob["cells"]), (1, []))
            self.assertTrue(said(blob, "only bank 2", "withheld"))
            self.assertTrue(said(blob, "lambda sensor 1 stands still"))
            _, blob = self.fuel(rows, "--bank", "2")
            self.assertTrue(blob["cells"] and said(blob, "bank 2 alone"))

    def test_open_loop_on_one_bank(self):
        code, blob = self.fuel([dict(r, st1=0.0) for r in drive().rows])
        self.assertEqual((code, blob["cells"]), (1, []))
        self.assertTrue(any("bank 1: open loop" in k for k in blob["excluded"]))

    def test_controller_at_its_limit(self):
        code, blob = self.fuel([dict(r, st1=27.99, st2=27.99) for r in drive().rows])
        self.assertEqual((code, blob["cells"]), (1, []))
        self.assertTrue(any("at its limit" in k for k in blob["excluded"]))

    def test_limit_in_part_of_a_cell(self):
        rows = [dict(r, st1=27.99, st2=27.99) if i % 3 == 0 else dict(r, st1=27.0, st2=27.0 + 0.1 * (i % 2)) for i, r in enumerate(drive().rows)]
        code, blob = self.fuel(rows)
        self.assertEqual((code, set(self.corrections(blob))), (1, {None}))
        self.assertTrue(said(blob, "at its limit in", "withheld"))

    def test_saturated_controller_is_no_dead_sensor(self):
        rows = [dict(r, st1=28.0, st2=28.0, o1=4.8, o2=4.8) for r in drive().rows]
        code, blob = self.fuel(rows)
        self.assertEqual((code, blob["cells"]), (1, []))
        self.assertTrue(said(blob, "the mixture is really off") and not said(blob, "open circuit"))

    def test_noisy_dead_sensor(self):
        _, blob = self.fuel([dict(r, o1=4.88 + 0.03 * (i % 7 - 3)) for i, r in enumerate(drive().rows)])
        self.assertEqual(blob["cells"], [])
        self.assertTrue(said(blob, "lambda sensor 1 never switches"))

    def test_joined_recordings_with_another_error(self):
        one, same, other = (csv(drive(error=(e, e)).rows, BS, keys=self.trims) for e in (8.0, 8.0, 3.5))
        code, blob = self.data("fuel", one + other)
        self.assertEqual((code, set(self.corrections(blob))), (1, {None}))
        self.assertTrue(said(blob, "joined recordings give", "withheld"))
        code, blob = self.data("fuel", one + same)
        self.assertEqual((code, blob["withheld"]), (0, []))
        self.assertTrue(said(blob, "2 joined recordings agree", "notes"))

    def test_meter_error_or_map_error(self):
        def log(error):
            e = Engine()
            for rpm, load in ((1500, 200), (2000, 150), (3000, 100), (1500, 300), (2000, 225), (3000, 150), (2000, 300), (3000, 200)):
                value = error(rpm, load)
                e.error = (value, value)
                e.hold(6, rpm, load, 10)
            return e.rows
        for by in ("map", "maf"):
            for error, fits in ((lambda rpm, load: 14 - rpm * load / 5e4, "meter"), (lambda rpm, load: 9 if rpm == 3000 else 1, "map"), (lambda rpm, load: 8, None)):
                code, blob = self.fuel(log(error), "--by", by)
                self.assertEqual(blob.get("meter_or_map", {}).get("fits"), fits, (by, blob.get("meter_or_map")))
                self.assertEqual(said(blob, "into the meter curve"), (by, fits) == ("maf", "map"))
        e = Engine(error=(2, 2)).hold(8, 2000, 200, 10)
        e.error = (9, 9)
        self.assertIn("no meter voltage was held at two speeds", self.run_log("fuel", csv(e.hold(8, 3000, 300, 20).rows, BS, keys=self.trims))[1])

    @staticmethod
    def spots(error, places):
        """Steady points (rpm, volts); error(rpm, load, volts) in %."""
        e = Engine()
        for rpm, volts in places:
            load = (volts / 5) ** 2 * 1000 * 5555.6 / rpm
            e.error = (error(rpm, load, volts),) * 2
            e.hold(6, rpm, load, 10)
        return e.rows

    PLACES = [(rpm, volts) for volts in (1.4, 1.5, 1.6, 1.7) for rpm in (2016, 3008, 4000)]

    def test_dip_of_the_curve_and_a_low_cell_in_one_log(self):
        def error(rpm, load, volts):
            return ((1.08 if volts in (1.5, 1.6) else 1.0) * (1.07 if rpm == 3008 and volts in (1.6, 1.7) else 1.0) - 1) * 100
        found = self.fuel(self.spots(error, self.PLACES))[1]["meter_or_map"]
        self.assertEqual((found["fits"], len(found["meter"]), found["undecided"], found["one_speed"]), ("both", 1, [], []), found)
        dip = found["meter"][0]
        self.assertAlmostEqual(dip["low"], 8, delta=0.5)
        self.assertAlmostEqual(dip["high"], 8, delta=0.5)
        self.assertEqual((round(dip["from"], 1), round(dip["to"], 1), dip["speeds"]), (1.5, 1.6, 2))
        self.assertEqual({r["rpm"] for r in found["map"]}, {3000})
        for r in found["map"]:
            self.assertAlmostEqual(r["error"], 7, delta=0.6)

    def test_wrong_cells_at_every_speed_of_a_voltage(self):
        """This cannot be told from a wrong curve: the number of speeds is stated, with a warning when it is two."""
        text = csv(self.spots(lambda rpm, load, volts: 8 if volts in (1.5, 1.6) else 0, [p for p in self.PLACES if p[0] < 4000]), BS, keys=self.trims)
        self.assertIn("the same at 2 speeds or more. Two speeds are weak support", self.run_log("fuel", text)[1])

    def test_voltage_at_one_speed_or_without_majority_stays_open(self):
        found = self.fuel(self.spots(lambda rpm, load, volts: 8 if volts == 1.8 else 0, [(2016, 1.4), (3008, 1.4), (3008, 1.8)]))[1]["meter_or_map"]
        self.assertEqual((found["fits"], len(found["one_speed"]), found["meter"], found["map"]), (None, 1, [], []))
        self.assertAlmostEqual(found["one_speed"][0]["volts"], 1.8, delta=0.02)
        found = self.fuel(self.spots(lambda rpm, load, volts: {2016: 5, 3008: 10}[rpm], [(2016, 1.8), (3008, 1.8)]))[1]["meter_or_map"]
        self.assertEqual((found["fits"], len(found["undecided"])), (None, 1))
        # two speeds agree on an error, the third is right: two wrong cells, or a wrong curve and a cell that hides it
        found = self.fuel(self.spots(lambda rpm, load, volts: 0 if rpm == 4000 else 8, [p for p in self.PLACES if p[1] == 1.6]))[1]["meter_or_map"]
        self.assertEqual((found["fits"], len(found["unconfirmed"]), found["map_block"]), (None, 1, []))

    def test_one_factor_everywhere_and_one_cell(self):
        found = self.fuel(self.spots(lambda rpm, load, volts: 13 if rpm == 3008 and volts > 1.55 else 6, self.PLACES))[1]["meter_or_map"]
        self.assertAlmostEqual(found["factor"], 6, delta=0.5)
        self.assertEqual((found["fits"], found["meter"], len(found["map"])), ("map", [], 1))

    def test_line_about_the_sign(self):
        for mode, text in (("adaptation", "short + long"), ("total", "the logged total factor holds it")):
            out = self.run_log("fuel", csv(drive(mode=mode).rows, BS, keys=self.trims))[1]
            line = next(t for t in out.splitlines() if t.startswith("positive = "))
            self.assertTrue("the DME adds fuel" in line and "1 + correction / 100" in line and text in line, line)

    CLIMB = [(rpm, 0.7 + 0.2 * k) for k in range(12) for rpm in ((1500, 2500) if k in (2, 4) else (2500, 4000) if k in (7, 9) else (900 + 150 * k,))]

    @staticmethod
    def climb(rpm, load, volts):
        """+3 % at 0.7 V to +15 % at 2.9 V, whatever the speed."""
        return 3 + 12 * (volts - 0.7) / 2.2

    def test_error_that_follows_the_voltage(self):
        rows = self.spots(self.climb, self.CLIMB)
        for by in ("map", "maf"):
            _, blob = self.fuel(rows, "--by", by)
            found = blob["follows_voltage"]
            self.assertEqual((found["at_two_speeds"], found["bank"], found["idle_left_out"]), (4, None, False))
            self.assertLess(found["from"], 5)
            self.assertAlmostEqual(found["to"], 15, delta=0.5)
            self.assertLess(found["apart"], 0.6)
        out = self.run_log("fuel", csv(rows, BS, keys=self.trims))[1]
        lines = out.splitlines()
        first = next(k for k, t in enumerate(lines) if "The error follows the meter voltage" in t)
        self.assertIn("check the air meter, the intake path and the fuel pressure before any map cell", lines[first])
        self.assertLess(first, next(k for k, t in enumerate(lines) if "proven voltage by voltage" in t))
        self.assertNotIn("undecided", out)
        out = self.run_log("fuel", csv(rows, BS, keys=self.trims), "--by", "maf")[1]
        self.assertNotIn("undecided", out)
        self.assertIn("do not put the numbers of these voltages into the meter curve", out)

    def test_error_that_follows_the_voltage_beside_an_idle_error(self):
        rows = self.spots(self.climb, self.CLIMB)
        idle = Engine(error=(20, 20)).hold(10, 700, 110, 0).rows
        rows = idle + [dict(r, t=r["t"] + 10) for r in rows]
        found = self.fuel(rows)[1]["follows_voltage"]
        self.assertTrue(found["idle_left_out"])
        self.assertIn("idle does not follow and is left out", self.run_log("fuel", csv(rows, BS, keys=self.trims))[1])
        leak = [dict(r, add1=0.2, add2=0.2, ti=r["ti"] + 0.2 * 800 / r["rpm"]) for r in self.spots(self.climb, self.CLIMB)]
        self.assertIn("follows_voltage", self.fuel(leak)[1])

    def test_error_that_follows_the_voltage_on_one_bank(self):
        rows = self.spots(self.climb, self.CLIMB)
        dead = [dict(r, o2=4.88) for r in rows]
        for some, args, bank in ((rows, ("--bank", "2"), 2), (dead, (), 1), (dead, ("--bank", "1"), 1)):
            _, blob = self.fuel(some, *args)
            self.assertEqual(blob["follows_voltage"]["bank"], bank)
            self.assertIn(f"Only bank {bank} supports it", self.run_log("fuel", csv(some, BS, keys=self.trims), *args)[1])
            self.assertNotIn("curve_start", blob)

    def test_what_contradicts_an_error_of_the_voltage(self):
        def says(error, places=self.CLIMB, **bank):
            rows = [dict(r, st2=r["st2"] + bank.get("more", 0)) for r in self.spots(error, places)]
            return "follows_voltage" in self.fuel(rows)[1]
        self.assertTrue(says(self.climb))
        self.assertTrue(says(lambda *a: -self.climb(*a)))
        self.assertFalse(says(self.climb, more=14))                                             # the banks disagree
        self.assertFalse(says(lambda r, l, v: self.climb(r, l, v) + (6 if r == 4000 else 0)))   # one speed differs
        self.assertFalse(says(lambda r, l, v: 3 if v < 1.8 else 12))                            # a step
        self.assertFalse(says(lambda r, l, v: 9 if 1.4 < v < 2.2 else 0))                       # a dip
        self.assertFalse(says(lambda r, l, v: 8))                                               # a factor
        self.assertFalse(says(self.climb, [p for p in self.CLIMB if p[0] not in (1500, 4000)])) # no voltage at two speeds

    def test_error_over_speed_or_load_does_not_follow_the_voltage(self):
        """The second speed is only a few hundred rpm away, so the voltages held twice hardly differ."""
        near = [(900 + 300 * k + more, 0.7 + 0.2 * k) for k in range(12) for more in ((0, 480) if k in (2, 5, 8) else (0,))]
        self.assertNotIn("follows_voltage", self.fuel(self.spots(lambda r, l, v: 3 + 12 * (r - 900) / 3300, near))[1])
        near = [(900 + 230 * k + more, 0.7 + 0.2 * k) for k in range(12) for more in ((0, 400) if k in (3, 6, 9) else (0,))]
        self.assertNotIn("follows_voltage", self.fuel(self.spots(lambda r, l, v: 3 + 12 * (l - 100) / 500, near))[1])

    def test_no_sentence_when_cells_disagree(self):
        """The means of the banks are alike, their cells are not; and two recordings with another error each."""
        rows = [dict(r, st1=r["st1"] + 12 * (r["mafv"] - 1.8), st2=r["st2"] - 12 * (r["mafv"] - 1.8)) for r in self.spots(self.climb, self.CLIMB)]
        _, blob = self.fuel(rows)
        self.assertTrue(said(blob, "the banks are", "withheld"))
        self.assertNotIn("follows_voltage", blob)
        one, other = (csv(self.spots(lambda *a: self.climb(*a) + more, self.CLIMB), BS, keys=self.trims) for more in (0, 9))
        _, blob = self.data("fuel", one + other)
        self.assertTrue(said(blob, "joined recordings give", "withheld"))
        self.assertNotIn("follows_voltage", blob)

    def test_sentence_states_what_it_leaves_out(self):
        steep = self.spots(lambda r, l, v: 3 + 30 * (v - 1.4), [(r, v + d * (-1) ** k) for k, v in enumerate((1.4, 1.5, 1.6, 1.7, 1.8, 1.9)) for r, d in ((2016, -0.04), (3008, 0.04))])
        out = self.run_log("fuel", csv(steep, BS, keys=self.trims))[1]
        self.assertIn("% at most beyond the change with voltage", out)
        self.assertNotIn("the speeds disagree", out)
        self.assertEqual(self.fuel(steep)[1]["meter_or_map"]["undecided"], [])
        self.assertNotIn("without the additive part", out)
        leak = [dict(r, add1=0.3, add2=0.3, ti=r["ti"] + 0.3 * 800 / r["rpm"]) for r in self.spots(self.climb, self.CLIMB)]
        self.assertIn("V over 12 voltages, without the additive part", self.run_log("fuel", csv(leak, BS, keys=self.trims))[1])

    def test_idle_that_is_left_out_is_not_counted(self):
        idle = Engine(error=(20, 20)).hold(10, 700, 110, 0).rows
        rows = idle + [dict(r, t=r["t"] + 10) for r in self.spots(self.climb, [p for p in self.CLIMB if p[1] > 0.8])]
        found, out = self.fuel(rows)[1], self.run_log("fuel", csv(rows, BS, keys=self.trims))[1]
        self.assertTrue(found["follows_voltage"]["idle_left_out"])
        self.assertRegex(out, r"\n  11 voltages from 0\.9 to 2\.9 V are not proven by themselves")
        self.assertRegex(out, r"seen at one speed only: 0\.59 V \(\+20\.\d %\)\. Hold")

    def test_long_trim_that_never_moves(self):
        for command in ("summary", "fuel"):
            _, blob = self.data(command, csv(drive().rows, BS, keys=self.trims))
            self.assertTrue(said(blob, "long trim 1 stands at exactly +3 %", "notes") or said(blob, "long trim 1 stands at exactly +3.00 %", "notes"), blob["notes"])
            self.assertTrue(said(blob, "does not prove it is switched off", "notes"))
        moving = [dict(r, lt1=3 + 0.1 * (i // 40), lt2=3 + 0.1 * (i // 40)) for i, r in enumerate(drive().rows)]
        self.assertFalse(said(self.fuel(moving)[1], "stands at exactly", "notes"))
        self.assertFalse(said(self.fuel([dict(r, st1=0.0, st2=0.0) for r in drive().rows])[1], "stands at exactly", "notes"))    # open loop

    def test_small_additive_part_gets_no_cause(self):
        for ms, part in ((0.03, "says nothing about a cause"), (0.3, "air behind the meter"), (-0.3, "Too much fuel at idle")):
            rows = [dict(r, add1=ms, add2=ms, ti=r["ti"] + ms * 800 / r["rpm"] if r["ti"] else 0.0) for r in drive().rows]
            out = self.run_log("fuel", csv(rows, BS, keys=self.trims))[1]
            self.assertIn(part, out)
            self.assertIn("% at most", out)

    def test_open_tank_vent_is_named(self):
        text = csv([dict(r, evap=20.0) for r in drive().rows], dict(BS, evap="EVAP Purge Duty"), keys=[*self.trims, "evap"])
        self.assertTrue(said(self.data("fuel", text)[1], "tank vent open", "notes"))

    def test_adaptation_at_its_limit_is_named(self):
        for mode in ("adaptation", "total"):
            code, blob = self.fuel(drive(error=(15, 15), adapted=(12, 12), mode=mode).rows)
            self.assertEqual(code, 1)
            self.assertTrue(said(blob, "adaptation of bank 1 stands at +12.0 %"), (mode, blob["problems"]))
            for c in self.corrections(blob):
                self.assertAlmostEqual(c, 15, delta=0.5)

    def test_banks_that_disagree(self):
        code, blob = self.fuel(drive(error=(2, 14), adapted=(2, 2)).rows)
        self.assertEqual(code, 1)
        self.assertEqual(set(self.corrections(blob)), {None})
        self.assertTrue(blob["withheld"])

    def test_cold_engine_and_missing_coolant(self):
        code, blob = self.fuel(drive(clt=50).rows)
        self.assertEqual((code, blob["cells"]), (1, []))
        rows = drive().rows
        code, blob = self.fuel(rows, keys=[k for k in self.trims if k != "clt"])
        self.assertEqual((code, blob["cells"]), (1, []))
        _, blob = self.fuel(drive(clt=50).rows, "--set", "warm=40")
        self.assertTrue(blob["cells"] and said(blob, "limit was lowered"))

    def test_frozen_channel(self):
        rows = drive().rows
        for key in ("maf", "ti", "rpm"):
            stuck = [dict(r, **({key: rows[30][key]} if i >= 30 else {})) for i, r in enumerate(rows)]
            code, blob = self.fuel(stuck, "--load", "log")
            self.assertTrue(said(blob, "frozen, these rows"), key)
            self.assertLessEqual(blob["used"], 30)

    def test_frozen_short_trim(self):
        code, blob = self.fuel([dict(r, st1=6.0) for r in drive().rows])
        self.assertEqual((code, blob["cells"]), (1, []))
        self.assertTrue(said(blob, "short trim 1 stands at +6.0 %"))

    def test_sensor_that_dies_halfway(self):
        rows = drive().rows
        _, blob = self.fuel([dict(r, o2=4.88) if i > 85 else r for i, r in enumerate(rows)])
        self.assertLessEqual(blob["used"], 85)
        self.assertTrue(any("lambda sensor stands still" in k for k in blob["excluded"]))

    def test_missing_long_trim(self):
        code, blob = self.fuel(drive().rows, keys=[k for k in self.trims if k not in ("lt1", "lt2")])
        self.assertEqual((code, blob["cells"]), (1, []))

    def test_short_visits_are_not_shown(self):
        _, blob = self.fuel(drive().hold(1.6, 5000, 500, 45).rows)
        self.assertFalse([c for c in blob["cells"] if c["rpm"] >= 5000])
        self.assertGreater(blob["small_cells"], 0)

    def test_by_meter_voltage(self):
        _, blob = self.fuel(drive().rows, "--by", "maf")
        self.assertTrue(all("volts" in c and abs(c["correction"] - 8) < 0.4 for c in blob["cells"]))

    def test_cells_of_the_image(self):
        _, blob = self.fuel(drive().rows, *Definition().write(self.dir))
        self.assertEqual(blob["map"], "ip_tib__n__maf")
        cell = next(c for c in blob["cells"] if c["rpm"] == 3008)
        self.assertEqual((cell["row"], cell["col"]), (3, 2))


def pull(lam=0.88, **kw) -> Engine:
    """A drive with full load at lambda lam; the adaptation adds 3 % there too."""
    return drive(**kw).hold(6, 5000, 590, 70, "full", lam=lam)


class Wideband(LogTestCase):
    def fuel(self, rows, *args, names=BS):
        return self.data("fuel", csv(rows, names), *args)

    def test_full_load_against_a_target(self):
        for target in ("0.88lambda", "12.94AFR", "12.94"):
            code, blob = self.fuel(pull(lam=0.924).rows, "--target", target)
            self.assertEqual((blob["source"], code), ("wideband", 0), blob["problems"])
            self.assertEqual(len(blob["cells"]), 1)
            self.assertAlmostEqual(blob["cells"][0]["correction"], (1.03 * 0.924 / 0.88 - 1) * 100, delta=0.4)
            self.assertTrue(said(blob, "goes lean in the fuel cut", "held") and said(blob, "in closed loop", "held"))

    @staticmethod
    def sweep(seconds=5.0, hz=10, **more):
        """Two pulls in one gear from 2500 to 6000 rpm at steady throttle, the gas 0.3 s late; 5 % lean at 2500, 12 % at 6000."""
        rows, at = drive().rows, {}
        for _ in range(2):
            t0, n = rows[-1]["t"] + 0.2, int(seconds * hz)
            for k in range(n):
                rpm = 2500 + 3500 * k / n
                late = 2500 + 3500 * max(k / hz - 0.3, 0) / seconds
                load = 560 + 8 * math.sin(k)
                rows.append(dict(rows[60], t=t0 + k / hz, rpm=rpm, tps=78.0, load=load, maf=load * rpm / 5555.6, mafv=volts_of(load * rpm / 5555.6), ti=load * 0.0281,
                                 st1=0.0, st2=0.0, o1=0.3 + 0.03 * (k % 4), o2=0.3 + 0.03 * (k % 3), wb=14.7 * 0.88 * (1.05 + 0.07 * (late - 2500) / 3500) / 1.03, **more))
            for k in range(20):
                rows.append(dict(rows[-1], t=rows[-1]["t"] + 0.2, rpm=3000 - 100 * k, tps=0.0, load=60, maf=60 * (3000 - 100 * k) / 5555.6,
                                 mafv=volts_of(60 * (3000 - 100 * k) / 5555.6), ti=0.0, wb=20.0))
        return rows

    def test_pull_in_one_gear(self):
        for seconds, hz in ((9, 10), (5, 10), (9, 2.1)):
            code, blob = self.fuel(self.sweep(seconds, hz), "--target", "0.88lambda")
            self.assertEqual((code, blob["withheld"]), (0, []), (seconds, hz, blob["problems"]))
            self.assertGreaterEqual(len(blob["cells"]), 3)
            self.assertGreater(blob["moving_rpm_rows"], 0)
            for c in blob["cells"]:
                self.assertAlmostEqual(c["correction"], 5 + 7 * (c["rpm"] - 2500) / 3500, delta=1.0)

    def test_pull_that_is_too_slow_or_no_pull(self):
        code, blob = self.fuel(self.sweep(5, 1), "--target", "0.88lambda")
        self.assertEqual((code, self.corrections(blob)), (1, []))
        self.assertTrue(said(blob, "fewer channels", "withheld"), blob["withheld"])
        opening = [dict(r, tps=50 + 5 * (i % 10)) if r["tps"] == 78.0 else r for i, r in enumerate(self.sweep())]
        code, blob = self.fuel(opening, "--target", "0.88lambda")
        self.assertEqual((code, blob["cells"]), (1, []))
        self.assertTrue(said(blob, "--source trims", "withheld"))

    def test_trims_of_1429373_that_hold_at_full_load(self):
        """The short trim beside the total factor keeps its last value: the total factor shows the open loop."""
        rows = [dict(r, st1=4.0, st2=4.0) if r["tps"] == 70 else r for r in pull(lam=0.924, mode="total").rows]
        code, blob = self.fuel(rows, "--target", "0.88lambda")
        self.assertEqual(code, 0, blob["withheld"])
        self.assertAlmostEqual(blob["cells"][0]["correction"], 8.1, delta=0.5)

    def test_closed_loop_cannot_be_excluded_without_trims(self):
        keys = [k for k in BS if k[:2] not in ("st", "lt")]
        for rpm, lam in ((2500, 0.95), (5000, 1.0)):
            rows = drive().hold(8, rpm, 590, 70, "full", lam=lam).rows
            code, blob = self.data("fuel", csv(rows, BS, keys=keys), "--target", "0.88lambda")
            self.assertEqual((code, blob["cells"]), (1, []), rpm)
        code, blob = self.data("fuel", csv(pull(lam=0.924).rows, BS, keys=keys), "--target", "0.88lambda")
        self.assertAlmostEqual(blob["cells"][0]["correction"], 5, delta=0.4)

    def test_small_offset_and_stoich(self):
        rows = [dict(r, wb=r["wb"] / 14.7 * 14.1) for r in pull(lam=0.924).rows]
        code, blob = self.fuel(rows, "--target", "0.88lambda")
        self.assertEqual(code, 1)
        self.assertTrue(said(blob, "off by about -4") and said(blob, "--stoich 14.1", "notes"))
        code, blob = self.fuel(rows, "--target", "0.88lambda", "--stoich", "14.1")
        self.assertEqual((code, blob["stoich"]), (0, 14.1))
        self.assertAlmostEqual(blob["cells"][0]["correction"], 8.1, delta=0.5)
        self.assertIn("+4.3 % different", self.run_log("fuel", csv(rows, BS), "--target", "0.88lambda")[1])
        self.assertIn("cancels out", self.run_log("fuel", csv(rows, BS), "--target", "12.4AFR")[1])
        lam = [dict(r, wb=r["wb"] / 14.7) for r in pull().rows]
        self.assertNotIn("AFR is converted", self.run_log("fuel", csv(lam, dict(BS, wb="Wideband [lambda]")), "--target", "0.88")[1])

    def test_target_from_the_full_load_table(self):
        _, blob = self.fuel(pull(lam=0.88).rows, *Definition().write(self.dir))
        self.assertAlmostEqual(blob["cells"][0]["correction"], 3, delta=0.6)

    def test_target_in_the_other_unit(self):
        rows = [dict(r, wb=r["wb"] / 14.7) for r in pull().rows]
        names = dict(BS, wb="Wideband [lambda]")
        self.assertIn("looks like AFR", self.refuse("fuel", csv(rows, names), "--target", "12.8"))
        self.assertIn("looks like lambda", self.refuse("fuel", csv(pull().rows, BS), "--target", "0.87"))
        self.assertIn("not a possible", self.refuse("fuel", csv(rows, names), "--target", "12.8lambda"))
        self.assertIn("no target", self.refuse("fuel", csv(rows, names)))

    def test_wrong_unit_of_the_column(self):
        rows = [dict(r, wb=r["wb"] / 14.7) for r in pull().rows]
        self.assertIn("Wrong unit", self.refuse("fuel", csv(rows, BS), "--target", "12.9AFR"))
        self.assertIn("Wrong unit", self.refuse("fuel", csv(pull().rows, dict(BS, wb="Wideband [lambda]")), "--target", "0.88"))
        code, blob = self.fuel(rows, "--target", "0.88lambda", names=dict(BS, wb="Wideband"))
        self.assertEqual(blob["source"], "trims")
        self.assertTrue(said(blob, "AFR, lambda or V?"))

    def test_scale_that_is_off_in_closed_loop(self):
        rows = [dict(r, wb=r["wb"] / 14.7 * 15.9) for r in pull().rows]
        self.assertIn("closed loop rows", self.refuse("fuel", csv(rows, BS), "--target", "12.9AFR"))

    def test_volts(self):
        rows = [dict(r, wb=(r["wb"] - 10) / 2) for r in pull(lam=0.924).rows]
        names = dict(BS, wb="Wideband [V]")
        self.assertIn("--wb-volts", self.refuse("fuel", csv(rows, names), "--target", "0.88lambda"))
        _, blob = self.fuel(rows, "--target", "0.88lambda", "--wb-volts", "10,2", "--wb-unit", "AFR", names=names)
        self.assertAlmostEqual(blob["cells"][0]["correction"], 8.1, delta=0.5)

    def test_dead_wideband(self):
        self.assertIn("stands still", self.refuse("fuel", csv([dict(r, wb=13.0) for r in pull().rows], BS), "--target", "12.9AFR"))
        rows = [dict(r, wb=14.0 + 0.1 * (i % 9)) for i, r in enumerate(pull().rows)]
        self.assertIn("only air passes", self.refuse("fuel", csv(rows, BS), "--target", "12.9AFR"))

    def test_trims_can_be_asked_for(self):
        _, blob = self.fuel(pull().rows, "--source", "trims")
        self.assertEqual(blob["source"], "trims")
        self.assertFalse([c for c in blob["cells"] if c["rpm"] == 5000])

    def test_target_channel(self):
        rows = [dict(r, target=0.88 * 14.7) for r in pull(lam=0.924).rows]
        _, blob = self.fuel(rows, names=dict(BS, target="AFR Target"))
        self.assertAlmostEqual(blob["cells"][0]["correction"], 8.1, delta=0.5)
        code, blob = self.fuel([dict(r, target=8.25) for r in rows], names=dict(BS, target="AFR Target"))
        self.assertEqual((code, blob["cells"]), (1, []))

    def test_unproven_wideband_is_said(self):
        rows = Engine().hold(8, 5000, 590, 70, "full", wb=lambda n, r: 12.9 + 0.05 * (n % 5)).rows
        code, blob = self.fuel(rows, "--target", "0.88lambda")
        self.assertEqual(code, 1)
        self.assertTrue(said(blob, "not proven"))


def gears_to(limit, kmh_per_rpm=(1 / 60, 1 / 40), full=70.0, **more):
    """A pull in each gear from 4000 rpm; at the limit injection time 0 and an engine that hangs there."""
    e = drive()
    for ratio in kmh_per_rpm:
        for k in range(60):
            rpm = min(4000 + 60 * k, limit(ratio) + 40 * (k % 2) - 10)
            load, cut = 480, rpm >= limit(ratio)
            e.hold(0.2, rpm, load, full, "cut" if cut else "full", vs=rpm * ratio, **more)
        e.hold(4, 2000, 60, 0, "cut")
    for r in e.rows:
        if r["tps"] == full:
            r["rpm"] = round(r["rpm"])
    return e.rows


class Limiter(LogTestCase):
    def limiter(self, rows, *args, keys=None):
        return self.data("limiter", csv(rows, BS, keys=keys or NO_WB), *args)

    def test_same_speed_in_two_gears(self):
        rows = gears_to(lambda ratio: 6500)
        code, blob = self.limiter(rows)
        self.assertEqual((code, blob["same_rpm_in_gears"], len(blob["groups"])), (0, True, 2), blob)
        for r, ratio in zip(blob["groups"], (60, 40)):
            self.assertAlmostEqual(r["gear_ratio"], ratio, delta=1)
            self.assertAlmostEqual(r["starts"][0]["rpm"], 6530, delta=15)
        code, blob = self.limiter(rows, *Definition().write(self.dir))
        self.assertEqual((code, blob["problems"]), (0, []))
        self.assertTrue(said(blob, "fits the limits of the image, 6496/6592", "held"))

    def test_one_early_cut_beside_normal_ones(self):
        rows = gears_to(lambda ratio: 6500)
        early = next(i for i, r in enumerate(rows) if r["tps"] == 70 and r["rpm"] >= 4480)
        rows = [dict(r, ti=0.0) if i == early else r for i, r in enumerate(rows)]
        code, blob = self.limiter(rows, *Definition().write(self.dir))
        logged = {r["rpm"] for r in rows}
        starts = [[round(x["rpm"]) for x in r["starts"]] for r in blob["groups"]]
        self.assertEqual(([len(s) for s in starts], blob["same_rpm_in_gears"], code), ([2, 1], True, 1), starts)
        self.assertTrue({v for s in starts for v in s} <= logged, starts)
        self.assertTrue(said(blob, f"cut from {starts[0][0]} rpm") and said(blob, "fits the limits", "held"), blob["problems"])
        early_too = [i for i, r in enumerate(rows) if r["tps"] == 70 and 4480 <= r["rpm"] <= 4600]
        self.assertTrue(early_too)
        # one start each at 4480 and 6530: never a value in between
        few = [r for r in rows if not (r["tps"] == 70 and r["rpm"] > 6540)]
        self.assertTrue({round(x["rpm"]) for g in self.limiter(few)[1]["groups"] for x in g["starts"]} <= logged)

    def test_cut_below_the_limit_is_a_number(self):
        code, blob = self.limiter(gears_to(lambda ratio: 5900), *Definition().write(self.dir))
        self.assertEqual(code, 1)
        self.assertTrue(said(blob, "rpm below the hard limit. This log does not say why"), blob["problems"])

    def test_cut_below_the_limit_that_the_log_explains(self):
        image = Definition().write(self.dir)
        _, blob = self.limiter([dict(r, vs=0) for r in gears_to(lambda ratio: 5250)], *image)
        self.assertTrue(said(blob, "limit for a speed signal fault"), blob["problems"])
        _, blob = self.limiter(gears_to(lambda ratio: 5250), *image)
        self.assertFalse(said(blob, "speed signal fault"))
        _, blob = self.limiter(gears_to(lambda ratio: 210 / ratio, (1 / 28,)), *image)
        self.assertTrue(said(blob, "c_vs_max 210 km/h"), blob["problems"])

    def test_curves_over_road_speed(self):
        """ID12: 6720 rpm in the low gear, 6496 from 120 km/h in the manual car."""
        image = Definition("ID12").write(self.dir)
        code, blob = self.limiter(gears_to(lambda ratio: 6720 if ratio < 1 / 64 else 6496, (1 / 80, 1 / 40)), *image)
        self.assertEqual((code, blob["same_rpm_in_gears"]), (0, False), blob["problems"])
        self.assertTrue(said(blob, "6720/6816 manual", "held") and said(blob, "6496/6592 manual", "held"), blob["held"])

    def test_no_cut_and_no_throttle(self):
        code, blob = self.limiter(pull().rows)
        self.assertEqual((code, [r["cuts"] for r in blob["groups"]]), (0, [0]))
        self.assertIn("no cut seen", self.run_log("limiter", csv(pull().rows, BS))[1])
        code, blob = self.limiter(drive().rows)
        self.assertEqual((code, len(blob["withheld"])), (1, 1))
        self.assertIn("no injection time", self.refuse("limiter", csv(drive().rows, BS, keys=[k for k in NO_WB if k != "ti"])))

    def test_lifting_the_throttle_is_no_cut(self):
        rows = pull().rows
        last = max(i for i, r in enumerate(rows) if r["tps"] >= 50)
        rows = [dict(r, ti=0.0) if i == last else r for i, r in enumerate(rows)]
        code, blob = self.limiter(rows)
        self.assertEqual((code, blob["throttle_moved"], sum(r["cuts"] for r in blob["groups"])), (0, 1, 0))

    def test_opening_the_throttle_out_of_overrun_is_no_cut(self):
        """The first rows of the pull still carry the injection time and the load of the closed throttle."""
        rows = pull().hold(3, 2500, 60, 0, "cut").hold(6, 4000, 450, 70, "full", vs=100).rows
        first = max(i for i, r in enumerate(rows) if r["tps"] == 0) + 1
        rows[first] = dict(rows[first], ti=0.0, load=60)
        rows[first + 1] = dict(rows[first + 1], load=60)
        code, blob = self.limiter(rows, "--load", "log")
        self.assertEqual((code, blob["throttle_moved"], sum(r["cuts"] for r in blob["groups"])), (0, 1, 0), blob)


class WithImage(LogTestCase):
    def setUp(self):
        super().setUp()
        self.image = Definition().write(self.dir)

    def test_maps_fit(self):
        code, blob = self.data("maps", csv(pull().rows, BS), *self.image)
        self.assertEqual(code, 0, blob["problems"])
        for c in blob["cells"]:
            self.assertLess(abs(c["ti_off"]), 1.5, c)
        self.assertTrue(any(c["full_load"] and abs(c["enrichment"] - 0.137) < 0.01 for c in blob["cells"]))
        self.assertTrue(said(blob, "fit the curve of the image", "held"))
        idle = next(c for c in blob["cells"] if c["idle_map"])
        self.assertEqual((idle["spark"], idle["spark_map_vanos"]), (17.25, 17.25))

    def test_wiped_fuel_map(self):
        image = Definition(fuel=0).write(self.dir)
        _, blob = self.data("fuel", csv(drive().rows, BS, keys=NO_WB), *image)
        self.assertTrue(said(blob, "a wiped or damaged image"), blob["problems"])
        _, blob = self.data("maps", csv(pull().rows, BS), *image)
        self.assertEqual(blob["cells"], [])
        self.assertIn("the fuel map of the image is 0 there", blob["excluded"])
        _, blob = self.data("warmup", csv(drive().rows, BS, keys=NO_WB), *image)
        self.assertTrue(said(blob, "a wiped or damaged image"), blob["problems"])

    def test_fuel_with_the_image_of_another_car(self):
        rows, trims = drive().rows, NO_WB
        self.assertEqual(self.data("fuel", csv(rows, BS, keys=trims), *self.image)[1]["withheld"], [])
        for change, text in ((dict(mafv=0.85), "another curve"), (dict(ti=0.6), "times the fuel map of the image")):
            other = csv([dict(r, **{k: r[k] * f for k, f in change.items()}) for r in rows], BS, keys=trims)
            code, blob = self.data("fuel", other, *self.image)
            self.assertEqual((code, set(self.corrections(blob))), (1, {None}))
            self.assertTrue(said(blob, text) and said(blob, "does not fit the image", "withheld"))

    def test_start_values_for_the_curve(self):
        """Interpolated between the measured voltages, nothing outside, and in the form ms41_bin.py apply takes."""
        rows = Fuel.spots(lambda rpm, load, volts: {1.4: 0, 1.5: 6, 1.6: 10, 1.7: 0}[volts], Fuel.PLACES)
        code, blob = self.data("fuel", csv(rows, BS, keys=NO_WB), *self.image)
        start = blob["curve_start"]
        volts = [c["volts"] for c in start["cells"]]
        self.assertTrue(1.39 < min(volts) and max(volts) < 1.72 and len(volts) > 13, volts)
        for c in start["cells"]:
            change = (c["value"] / c["old"] - 1) * 100
            want = 60 * (c["volts"] - 1.4) if c["volts"] < 1.5 else 6 + 40 * (c["volts"] - 1.5) if c["volts"] < 1.6 else 10 - 100 * (c["volts"] - 1.6)
            self.assertAlmostEqual(change, want, delta=0.9)
        ecu = ml.Ecu(self.image[1], self.image[3])
        edits = ms41_bin.plan(ecu.defs, ecu.image, start["changes"])
        self.assertEqual(len(edits), len(volts))
        old, ecu.image.mem, ecu.meter = ecu.air(1.5), bytes(ms41_bin.write_values(ecu.defs, ecu.image, edits)), None
        self.assertAlmostEqual(ecu.air(1.5) / old, 1.06, delta=0.01)
        out = self.run_log("fuel", csv(rows, BS, keys=NO_WB), *self.image)[1]
        self.assertTrue('{"changes": [{"name": ' in out and "Order: 1. the curve, 2. a new log, 3. the map" in out)
        self.assertNotIn("curve_start", self.data("fuel", csv(rows, BS, keys=NO_WB))[1])
        other = [dict(r, mafv=r["mafv"] * 0.9) for r in rows]
        self.assertNotIn("curve_start", self.data("fuel", csv(other, BS, keys=NO_WB), *self.image)[1])

    SPEEDS, LOADS = [640, 1120, 1600, 2112, 2592, 3104, 3616, 4096, 5024, 6016], [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]

    def curve_and_block(self, dip, volts, speeds):
        """Two map rows (3104 and 3616 rpm) at 600 to 800 mg/stk are 11.7 % low, with the DME interpolating between the cells; the
        meter curve reads up to 9 % low from 1.7 to 2.4 V, with flanks."""
        def share(v, points):               # weight of the wrong breakpoints beside v
            k = max(j for j, p in enumerate(points) if p <= v)
            w = (v - points[k]) / (points[k + 1] - points[k])
            return lambda bad: (1 - w) * (points[k] in bad) + w * (points[k + 1] in bad)

        def error(rpm, load, v):
            cell = 11.7 * share(rpm, self.SPEEDS)((3104, 3616)) * share(load, self.LOADS)((600, 700, 800))
            meter = dip * max(0, min(1, (v - 1.6) / 0.15, (2.45 - v) / 0.15))
            return ((1 + cell / 100) * (1 + meter / 100) - 1) * 100
        places = [(rpm, v) for v in volts for rpm in ((2112, 2592, 3104, 3616, 4096) if v < 2.65 else speeds) if 90 < (v / 5) ** 2 * 1000 * 5555.6 / rpm < 900]
        image = Definition(speeds=self.SPEEDS, loads=self.LOADS).write(self.dir)
        text = csv(Fuel.spots(error, places), BS, keys=NO_WB)
        return self.data("fuel", text, *image)[1], self.run_log("fuel", text, *image)[1]

    def test_dip_of_the_curve_and_a_block_of_the_map(self):
        blob, out = self.curve_and_block(9, [k / 10 for k in range(14, 37)], (3104, 3616))
        found = blob["meter_or_map"]
        self.assertEqual((found["fits"], len(found["meter"])), ("both", 1), found)
        self.assertTrue(1.6 <= found["meter"][0]["from"] and found["meter"][0]["to"] <= 2.45, found["meter"])
        self.assertTrue(found["map_block"], found)
        self.assertEqual({r for b in found["map_block"] for r in b["rpm"]}, {3104, 3616})
        self.assertTrue({c["rpm"] for c in found["map"]} >= {3104, 3616}, found["map"])
        self.assertLess(max(c["volts"] for c in blob["curve_start"]["cells"]), 2.6)
        self.assertIn("map block more likely than the curve", out)
        self.assertNotIn("follows_voltage", blob)
        self.assertNotIn("steps back", out)

    def test_block_of_the_map_alone(self):
        """With two speeds, with a third that is right or a fourth, and over a few voltages only."""
        long = [k / 10 for k in range(14, 37)]
        for volts, speeds in ((long, (3104, 3616)), (long, (3104, 3616, 4096)), (long, (2592, 3104, 3616, 4096)), ([2.8, 2.9, 3.0, 3.1, 3.2, 3.3, 3.4], (3104, 3616))):
            blob, out = self.curve_and_block(0, volts, speeds)
            self.assertEqual((blob["meter_or_map"]["fits"], blob["meter_or_map"]["meter"]), ("map", []), blob["meter_or_map"])
            self.assertNotIn("curve_start", blob)
            self.assertNotIn("steps back", out)

    def test_error_over_speed_or_load_gives_no_start_values(self):
        """Speeds near each other show nearly one error at each voltage, on a map that is wrong over speed or load."""
        image = Definition(speeds=self.SPEEDS, loads=self.LOADS).write(self.dir)
        near = [(1200 + 1100 * k / 10 + more, 1.2 + k / 10) for k in range(12) for more in (0, 400)]
        for error, axis, name in ((lambda r, l, v: 10 * (r - 900) / 3000, "rpm", "engine speed"), (lambda r, l, v: 14 * (l - 200) / 500, "load", "load")):
            text = csv(Fuel.spots(error, near), BS, keys=NO_WB)
            code, blob = self.data("fuel", text, *image)
            found = blob["meter_or_map"]
            self.assertEqual((code, found["fits_as_well"], found["meter"], found["fits"] in (None, "map")), (1, axis, [], True), found)
            self.assertTrue(found["curve_or_map"])
            self.assertNotIn("curve_start", blob)
            self.assertNotIn("follows_voltage", blob)
            self.assertTrue(said(blob, f"start values for the meter curve: the error fits the {name} as well", "withheld"), blob["withheld"])
            for by in ("map", "maf"):
                out = self.run_log("fuel", text, "--by", by, *image)[1]
                self.assertNotIn("  meter curve, ", out)
                self.assertNotIn('{"changes"', out)
                self.assertIn("  open, curve or map, ", out)
                self.assertIn("Hold the same voltage at clearly different speeds", out)
            self.assertIn("curve or map cells is undecided at", out)

    def test_two_speeds_at_one_voltage_between_good_ones(self):
        rows = Fuel.spots(lambda rpm, load, v: 11.7 if v == 1.6 else 0, [(rpm, v) for v in (1.4, 1.5, 1.6, 1.7, 1.8) for rpm in (2016, 3008)])
        blob = self.data("fuel", csv(rows, BS, keys=NO_WB), *self.image)[1]
        self.assertEqual(([b["rpm"] for b in blob["meter_or_map"]["map_block"]], blob["meter_or_map"]["meter"]), ([[2016, 3008]], []), blob["meter_or_map"])
        self.assertNotIn("curve_start", blob)

    def dip(self, change=lambda i, r: r, errors=(0, 6, 9, 6, 0), speeds=(2016, 3008, 4000), args=(), image=True, first=1.4):
        """fuel on steady points every 0.1 V, all speeds with the same error of the curve."""
        volts = [round(first + k / 10, 1) for k in range(len(errors))]
        rows = Fuel.spots(lambda rpm, load, v: errors[volts.index(v)], [(r, v) for v in volts for r in speeds])
        text = csv([change(i, r) for i, r in enumerate(rows)], BS, keys=NO_WB)
        args = [*args, *(self.image if image else [])]
        return self.data("fuel", text, *args)[1], self.run_log("fuel", text, *args)[1]

    def test_no_start_values_when_the_result_is_in_doubt(self):
        def limited(i, r):          # a third of the rows of one voltage
            return dict(r, st1=28.0, st2=28.0) if 1.58 < r["mafv"] < 1.62 and i % 3 == 0 else r
        for by in ("map", "maf"):
            blob, out = self.dip(args=("--by", by))
            self.assertTrue("curve_start" in blob and '{"changes"' in out, by)
            for change, args, why in ((lambda i, r: dict(r, st2=r["st2"] + 14), (), "the banks disagree"), (lambda i, r: r, ("--bank", "1"), "one bank alone"),
                                      (lambda i, r: dict(r, ti=r["ti"] * 1.4), (), "does not fit the image"), (limited, (), "at its limit")):
                blob, out = self.dip(change, args=("--by", by, *args))
                self.assertNotIn("curve_start", blob, (by, why))
                self.assertNotIn('{"changes"', out)
                self.assertTrue(any("start values" in w and why in w for w in blob["withheld"]), (by, why, blob["withheld"]))

    def test_one_speed_between_two_rows_is_one_speed(self):
        """2512 rpm is the middle of the rows 2016 and 3008."""
        blob, _ = self.dip(speeds=(2508, 2514))
        self.assertNotIn("curve_start", blob)
        self.assertEqual(blob.get("meter_or_map", {}).get("meter", []), [])
        blob, _ = self.dip(speeds=(2300, 2900))
        self.assertEqual(blob["meter_or_map"]["fits"], "meter")

    def test_flank_with_speeds_a_little_apart(self):
        """A true dip of the curve: beside its flanks two speeds a few hundredths of a volt apart differ, and that is no block."""
        for apart in (0.01, 0.02, 0.03, 0.04):
            for top in ((1.6, 1.8), (1.6, 1.6), (1.6, 1.7)):
                def error(rpm, load, v):
                    return 9 * max(0, min(1, (v - top[0] + 0.15) / 0.15, (top[1] + 0.15 - v) / 0.15))
                places = [(rpm, k / 10 + s * apart) for k in range(13, 21) for rpm, s in ((2016, -1), (3008, 1))]
                for sign in (1, -1):
                    rows = Fuel.spots(error, [(r, v if sign > 0 else 2 * round(v, 1) - v) for r, v in places])
                    found = self.data("fuel", csv(rows, BS, keys=NO_WB), *self.image)[1]["meter_or_map"]
                    self.assertEqual((found["map_block"], found["map"]), ([], []), (apart, top, sign, found))

    def test_falling_curve_is_not_offered(self):
        blob, out = self.dip(errors=(0, 15, 0, 0), first=2.4)
        self.assertGreater(len(blob["curve_start"]["falls_at"]), 2)
        self.assertNotIn("changes", blob["curve_start"])
        self.assertNotIn('{"changes"', out)
        self.assertTrue(any("a meter curve must rise" in w for w in blob["withheld"]))
        blob, out = self.dip(errors=(12, 12, 12, 12))           # the same everywhere is no error of the curve
        self.assertNotIn("curve_start", blob)
        blob, out = self.dip(errors=(0, 6, 12, 12))             # the range ends inside the error: the step back is a fall
        self.assertTrue(blob["curve_start"]["falls_at"] and "steps back" in out and '{"changes"' not in out)

    def test_blocks_and_open_voltages_in_the_text(self):
        pair = dict(speeds=(2016, 3008), errors=(0, 0, 11.7, 0, 0))
        blob, out = self.dip(**pair)
        self.assertTrue(blob["meter_or_map"]["map_block"])
        self.assertNotIn("no error of the curve or of a cell", out)
        blob, _ = self.dip(**pair, args=("--by", "maf"))
        self.assertTrue(said(blob, "map cells are wrong at 1.6 V: do not put"), blob["problems"])
        blob, out = self.dip(speeds=(2016, 4000), errors=(0, 0, 11.7, 0, 0), args=("--by", "maf"))
        self.assertTrue(said(blob, "undecided at 1.6 V: do not put"), (blob["problems"], blob["meter_or_map"]))
        self.assertNotIn("no error of the curve or of a cell", out)

    def test_support_in_the_start_values(self):
        for rpm, weak in (((2016, 3008, 4000), False), ((2016, 3008), True)):
            rows = Fuel.spots(lambda r, load, v: {1.4: 0, 1.5: 6, 1.6: 6, 1.7: 0}[v], [p for p in ((r, v) for v in (1.4, 1.5, 1.6, 1.7) for r in rpm)])
            text = csv(rows, BS, keys=NO_WB)
            self.assertEqual({c["support"] for c in self.data("fuel", text, *self.image)[1]["curve_start"]["cells"]}, {len(rpm)})
            self.assertEqual("2 weak" in self.run_log("fuel", text, *self.image)[1], weak)

    def test_full_throttle_in_the_summary(self):
        rows = pull(lam=0.9).rows
        throttle = self.data("summary", csv(rows, BS), *self.image)[1]["throttle"]
        full = sum(r["tps"] == 70 for r in rows)
        self.assertAlmostEqual(throttle["max_deg"], 70 * 1.195, delta=0.01)
        self.assertEqual((throttle["plateau"], throttle["above_table"], throttle["coolant_or_speed_met"]), (True, full, full))
        cold = self.data("summary", csv([dict(r, clt=60.0, vs=80) for r in rows], BS), *self.image)[1]["throttle"]
        self.assertEqual((cold["above_table"], cold["coolant_or_speed_met"], cold["coolant_or_speed_unknown"]), (full, 0, 0))
        fast = self.data("summary", csv([dict(r, clt=60.0, vs=130) for r in rows], BS), *self.image)[1]["throttle"]
        self.assertEqual(fast["coolant_or_speed_met"], full)
        out = self.run_log("summary", csv(rows, BS))[1]
        self.assertIn("\nthis log reaches full throttle: 70 % = 83.7 deg", out)
        self.assertIn("[assumed: the sensor ends below 100 %]", out)
        self.assertIn("\nno full throttle in this log: highest 35 % = 41.8 deg", self.run_log("summary", csv(drive().rows, BS))[1])
        part = [dict(r, tps=55.0) if r["tps"] == 70 else r for r in rows]       # held, but no open plate
        self.assertIn("\nno full throttle in this log: highest 55 %", self.run_log("summary", csv(part, BS))[1])
        for some, text in ((rows, "Full throttle was reached, 70 % = 83.7 deg"), (part, "No full throttle, highest 55 % = 65.7 deg")):
            self.assertIn(text, self.run_log("limiter", csv(some, BS))[1])

    def test_single_bad_throttle_rows(self):
        rows = pull().rows
        first = next(k for k, r in enumerate(rows) if r["tps"] == 70)
        bad = [dict(r, tps=99.0) if k in (first + 3, first + 9) else r for k, r in enumerate(rows)]
        for command, text in (("summary", "this log reaches full throttle: 70 % = 83.7 deg"), ("limiter", "Full throttle was reached, 70 % = 83.7 deg")):
            out = self.run_log(command, csv(bad, BS))[1]
            self.assertIn(text + " (single rows up to 99 % do not count)", out)
        short = [dict(r, tps=30.0) if k > first + 1 and r["tps"] == 70 else r for k, r in enumerate(rows)]      # open for two rows only
        self.assertRegex(self.run_log("limiter", csv(short, BS))[1], r"No full throttle, highest 35 % = 41\.8 deg \(single rows up to 70 % do not count\): below 50 %")
        short = [dict(r, tps=30.0) if k > first + 2 and r["tps"] == 70 else r for k, r in enumerate(rows)]
        self.assertIn("No full throttle, highest 70 % = 83.7 deg: no plateau: it stands there for 0.4 s", self.run_log("limiter", csv(short, BS))[1])

    def test_block_without_speeds_that_agree(self):
        """Two speeds more than the split apart, joined into the curve by the voltage beside them."""
        rows = Fuel.spots(lambda r, l, v: 4 * max(0.0, min(1.0, (l - 400) / 100, (700 - l) / 100)), [(r, v) for v in (2.3, 2.4, 2.5, 2.6) for r in (2112, 2592)])
        code, blob = self.data("fuel", csv(rows, BS, keys=NO_WB), *Definition(speeds=self.SPEEDS, loads=self.LOADS).write(self.dir))
        found = blob["meter_or_map"]
        self.assertTrue(found["map_block"] or found["unconfirmed"], found)

    def test_rows_beyond_the_map(self):
        """What is measured is that the injection time fits the edge cell, not how the DME reads beyond the axis."""
        for pulse, text in ((1.0, "so it fits the edge cell"), (1.2, "so it does not fit the edge cell")):
            rows = drive().hold(10, 3008, 700, 40).rows
            rows = [dict(r, ti=r["ti"] * 600 / 700 * pulse) if r["load"] == 700 else r for r in rows]
            _, blob = self.data("maps", csv(rows, BS), *self.image)
            self.assertTrue(said(blob, text) and not said(blob, "the DME holds"), blob["problems"])

    def test_curve_and_the_2048_mode(self):
        """The definition shows the curve in the 1024 kg/h format; the mode byte of the program says whether that is the real one."""
        rows = drive().rows
        for factor, mode, held, text in ((2, 2048, True, "twice what the definition shows"), (1, 2048, True, "twice the logged one"), (1.3, 2048, False, "not this image"),
                                         (2, 1024, False, "set to 1024"), (2, 0, False, "cannot be read"), (1, 1024, True, "rows)")):
            log = csv([dict(r, maf=r["maf"] * factor) for r in rows], BS)
            with mock.patch.object(ml.md.Image, "maf_scale", mode):
                blob = self.data("maps", log, "--load", "log", *self.image)[1]
            found = said(blob, "curve of the image", "held" if held else "problems")
            self.assertTrue(found and said(blob, text, "held" if held else "problems"), (factor, mode, blob["problems"], blob["held"]))

    def test_doubts_about_the_image_are_reported(self):
        text = csv(drive().rows, BS)
        self.assertFalse(said(self.data("maps", text, *self.image)[1], "firmware", "notes"))
        with mock.patch.object(ml.md.Image, "community", "SS1v2"), mock.patch.object(ml.md.Defs, "fit", lambda d: (None, "nothing to compare")):
            for command in ("maps", "summary", "fuel"):
                blob = self.data(command, text, *self.image)[1]
                self.assertTrue(said(blob, "community firmware", "notes") and said(blob, "not proven: nothing to compare", "notes"), blob["notes"])

    def test_idle_alone_proves_no_image(self):
        code, blob = self.data("maps", csv(Engine().hold(10, 700, 110, 0, spark=17.25).rows, BS), *self.image)
        self.assertTrue(code == 1 and said(blob, "only idle cells"))

    def test_maps_of_another_calibration(self):
        rows = [dict(r, ti=r["ti"] * 0.6, maf=r["maf"] * 1.3, load=r["load"] * 1.3, e98d=r["e98d"] - 9) for r in drive().rows]
        code, blob = self.data("maps", csv(rows, BS), *self.image)
        self.assertEqual(code, 1)
        for text in ("another curve", "injection time -", "spark -"):
            self.assertTrue(said(blob, text), text)

    def test_maps_needs_both_files(self):
        self.assertIn("both --def and --bin", self.refuse("maps", csv(drive().rows, BS)))
        self.assertIn("both --def and --bin", self.refuse("maps", csv(drive().rows, BS), *self.image[:2]))

    def test_duty_adds_the_dead_time(self):
        rows = pull(lam=0.7).rows
        ti = max(r["ti"] * r["rpm"] / 1200 for r in rows)
        code, blob = self.data("duty", csv(rows, BS), *self.image)
        top = max(blob["bands"], key=lambda r: r["duty"])
        self.assertAlmostEqual(top["duty_logged"], ti, delta=0.1)
        self.assertAlmostEqual(top["duty"] - top["duty_logged"], 0.55 * 5000 / 1200, delta=0.15)
        self.assertEqual(code, 1)
        self.assertTrue(said(blob, "duty "))
        self.assertEqual(self.data("duty", csv(drive().rows, BS), "--dead-time", "1")[1]["dead_time"], 1)
        self.assertIn("dead time is NOT in the logged value", self.run_log("duty", csv(rows, BS))[1])

    def test_empty_battery_cell_does_not_hide_the_duty(self):
        e = Engine().hold(8, 700, 110, 0).hold(10, 2000, 200, 10).hold(6, 5000, 500, 80, ti=lambda n, _: 20.0 + 0.01 * (n % 5))
        first = next(i for i, r in enumerate(e.rows) if r["rpm"] >= 5000)
        peak = max(range(len(e.rows)), key=lambda i: e.rows[i]["ti"] * e.rows[i]["rpm"])
        want = max(b["duty"] for b in self.data("duty", csv(e.rows, BS), *self.image)[1]["bands"])
        self.assertGreater(want, 85)
        for empty in ({0}, {first}, {peak}, set(range(len(e.rows))) - {3}):
            with self.subTest(empty=len(empty), row=min(empty)):
                rows = [dict(r, vb=None) if i in empty else r for i, r in enumerate(e.rows)]
                code, blob = self.data("duty", csv(rows, BS), *self.image)
                self.assertEqual(code, 1)
                self.assertTrue(said(blob, "duty "), blob["problems"])
                self.assertAlmostEqual(max(b["duty"] for b in blob["bands"]), want, delta=0.1)
        self.assertIn("battery voltage missing in", self.run_log("duty", csv(rows, BS), *self.image)[1])

    def test_idle_against_the_target(self):
        _, blob = self.data("idle", csv(drive().rows, BS), *self.image)
        band = blob["bands"][0]
        self.assertAlmostEqual(band["target"], 700, delta=5)
        self.assertAlmostEqual(band["trim1"], 8, delta=0.5)
        rows = drive().rows
        code, blob = self.data("idle", csv([dict(r, rpm=r["rpm"] + 250) for r in rows], BS), *self.image)
        self.assertTrue(code == 1 and said(blob, "the target table has"))

    def test_warmup(self):
        e = Engine(clt=20.0).hold(3, 0, 0, 0, "off")
        for clt in range(20, 90, 10):
            e.clt = clt
            e.hold(6, 800, 120, 0, "closed" if clt >= 50 else "full", lam=1 / (1 + (90 - clt) / 200))
        code, blob = self.data("warmup", csv(e.rows, BS, keys=NO_WB), *self.image)
        over = {b["coolant"]: b["over_map"] for b in blob["bands"]}
        self.assertAlmostEqual(over[20], 35, delta=1.5)
        self.assertAlmostEqual(over[60], 0, delta=1.0)
        self.assertAlmostEqual(blob["closed_loop_bank1"], 18, delta=1)


class DefinitionsAndSwitchedOffTrims(LogTestCase):
    def test_enrichment_in_percent_or_as_a_fraction(self):
        text = csv(drive().hold(8, 5000, 590, 70, "full", lam=1 / 1.137).rows, BS)
        for percent in (False, True):
            image = Definition(percent=percent).write(self.dir)
            code, blob = self.data("maps", text, *image)
            self.assertFalse(said(blob, "off the map"), (percent, blob["problems"]))
            full = [c for c in blob["cells"] if c["full_load"]]
            self.assertTrue(full, percent)
            self.assertTrue(all(abs(c["enrichment"] - 0.137) < 0.001 for c in full), full)
            code, blob = self.data("fuel", text, "--source", "wideband", *image)
            self.assertNotIn("no possible target", blob["excluded"])
            self.assertTrue(blob["cells"], (percent, blob))

    def test_limits_of_zero_are_no_limit_to_stand_at(self):
        image = Definition(trims_off=True).write(self.dir)
        for mode in ("adaptation", "total"):
            rows = drive(error=(0, 0), adapted=(0, 0), mode=mode).rows
            for r in rows:
                r["st1"] = r["st2"] = r["lt1"] = r["lt2"] = 0.0
            for args in ((), ("--lt", "total")):
                _, blob = self.data("fuel", csv(rows, BS), "--target", "1.0lambda", *args, *image)
                self.assertFalse(said(blob, "its limit"), (mode, args, blob["problems"]))
                self.assertFalse(any("at its limit" in k for k in blob["excluded"]), blob["excluded"])

    def test_dead_sensor_with_the_trims_switched_off(self):
        image = Definition(trims_off=True).write(self.dir)
        rows = [dict(r, st1=0.0, st2=0.0, lt1=0.0, lt2=0.0, o1=4.89) for r in drive().rows]
        _, blob = self.data("summary", csv(rows, BS), *image)
        self.assertTrue(said(blob, "open circuit") and not said(blob, "really off"), blob["problems"])


class Output(LogTestCase):
    def test_text_output(self):
        rows = drive().rows
        for command in ("summary", "show", "fuel", "duty", "spark", "idle", "warmup"):
            code, out, _ = self.run_log(command, csv(rows, BS, keys=NO_WB))
            self.assertIn("checked and held", out, command)
            self.assertIn("thresholds [assumed]", out)
            self.assertNotIn("nan", out.lower())

    def test_set(self):
        text = csv(drive().rows, BS)
        self.assertIn("--set", self.refuse("summary", text, "--set", "nothing=1"))
        self.assertIn("not a number", self.refuse("summary", text, "--set", "warm=x"))

    def test_large_log_with_a_still_sensor_is_quick(self):
        rows = [dict(r, t=i / 5, o1=4.88) for i, r in enumerate(drive().rows * 60)]
        self.assertGreater(len(rows), 14000)
        self.assertEqual(self.data("summary", csv(rows, BS))[1]["rows"], len(rows))

    def test_long_log_is_not_quadratic(self):
        cpu = time.process_time()
        rows = [dict(r, t=i / 5) for i, r in enumerate(drive().rows * 60)]
        self.assertTrue(self.data("fuel", csv(rows, BS, keys=NO_WB))[1]["cells"])
        self.assertLess(time.process_time() - cpu, 15)

    def test_channels_that_are_not_logged_cost_nothing(self):
        """No additive trims, coolant, meter voltage or second bank in 60,000 rows: a blank column built per access takes minutes."""
        rows = [dict(r, t=i / 5) for i, r in enumerate(drive().rows * 250)][:60000]
        text = csv(rows, BS, keys=["rpm", "maf", "load", "tps", "ti", "st1", "lt1"])
        cpu = time.process_time()
        self.assertTrue(self.data("fuel", text, "--bank", "1", "--set", "warm=0")[1]["cells"])
        self.assertLess(time.process_time() - cpu, 12)

    @unittest.skipUnless(os.path.exists("/dev/full"), "needs /dev/full")
    def test_full_disk_is_one_line(self):
        with open("/dev/full", "w") as full:
            done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "ms41_log.py"), "summary", self.file(csv(drive().rows, BS))], stdout=full, stderr=subprocess.PIPE,
                                  universal_newlines=True)
        self.assertEqual((done.returncode, done.stderr.count("\n"), done.stderr[:7]), (2, 1, "error: "), done.stderr)

    def test_window_beside_a_row(self):
        """Always the direct neighbours, others within 0.5 s and 50 rows, never across a break."""
        log = ml.Log("")
        log.t = [0, 0.2, 0.4, 0.6, 5, 9, 9.1] + [20 + k / 200 for k in range(120)]
        log.breaks = [0, 5, 7]
        near = ml.nearby(log)
        self.assertEqual(near[:7], [(0, 3), (0, 4), (0, 4), (1, 5), (3, 5), (5, 7), (5, 7)])
        self.assertEqual((near[7], near[67], near[126]), ((7, 58), (17, 118), (76, 127)))


if __name__ == "__main__":
    unittest.main()
