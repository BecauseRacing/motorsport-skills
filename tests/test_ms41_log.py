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

import ms41_log as ml  # noqa: E402

BS = {"rpm": "Engine RPM", "maf": "Mass Air Flow", "mafv": "MAF Sensor Voltage", "load": "Engine Load", "tps": "Throttle Position", "clt": "Coolant Temp",
      "vs": "Vehicle Speed", "vb": "Battery Voltage", "ti": "Injector PW", "st1": "Fuel Trim ST", "st2": "Fuel Trim ST B2", "lt1": "Fuel Trim LT",
      "lt2": "Fuel Trim LT B2", "add1": "Fuel Trim Additive", "add2": "Fuel Trim Additive B2", "o1": "Front O2 B1 Voltage", "o2": "Front O2 B2 Voltage",
      "e989": "Ignition Advance", "e98d": "Knock Retard", "e9d9": "Knock Retard (Global)", "wb": "Wideband AFR"}
E36 = {"rpm": "rpm", "maf": "maf", "mafv": "maf_volts?", "load": "load?", "tps": "tps", "clt": "coolant_temp", "vs": "vss", "vb": "battery", "ti": "inj_pw?",
       "st1": "stft_b1?", "st2": "stft_b2?", "lt1": "ltft_b1?", "lt2": "ltft_b2?", "add1": "add_b1?", "add2": "add_b2?", "o1": "o2_front_b1?",
       "o2": "o2_front_b2?", "e989": "ignition_advance", "e98d": "knock_retard?", "e9d9": "knock_retard_global?"}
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
    """A 24 KB partial of ID59 and its XDF: number of points before each axis, pointers before each table."""

    def __init__(self):
        self.data, self.items, self.at = bytearray(b"\xff" * 0x6000), [], 0x200
        self.data[0:2] = (0x100).to_bytes(2, "little")
        self.data[0x0C:0x12] = b"065901"
        rpm, load = self.axis(RPM, 1, "X*32"), self.axis(LOAD, 2, f"X*{STEP}")
        base = [[v * MS_PER_MG for v in LOAD] for _ in RPM]
        self.table("ip_tib__n__maf", base, 2, "X*349.52/65535", 349.52 / 65535, 0, rpm, load)
        self.table("ip_ti_ivvt__n__maf", [[0.0] * 5] * 6, 2, "(X-32768)*349.52/65535", 349.52 / 65535, 32768, rpm, load)
        self.table("ip_igab__n__maf", [[20.0] * 5] * 6, 1, "(X*0.375)-23.625", 0.375, 63, rpm, load)
        self.table("ip_iga_ivvt__n__maf", [[2.25] * 5] * 6, 1, "(X-128)*0.375", 0.375, 128, rpm, load)
        self.table("ip_igab_is__n__maf", [[15.0] * 5] * 6, 1, "(X*0.375)-23.625", 0.375, 63, rpm, load)
        self.table("ip_ti_fl__n", [[0.136]] * 6, 1, "X/256", 1 / 256, 0, rpm)
        self.table("id_pvs_fl__n", [[60.0]] * 6, 1, "X*119.5/255", 119.5 / 255, 0, rpm)
        volts, warm = self.axis([6, 10, 14, 16], 1, "X*0.102"), self.axis([-30, 0, 60, 90], 1, "X*0.75-48")
        self.table("ip_ti_add_dly__vb", [[3.5], [1.0], [0.55], [0.4]], 1, "X*10.87/255", 10.87 / 255, 0, volts)
        self.table("ip_n_sp_is__tco", [[1120], [800], [720], [700]], 1, "X*10", 10, 0, warm)
        self.table(ml.md.MAF_CURVE, [[curve(k * 4 * 5 / 1023) for k in range(256)]], 2, "X/64", 1 / 64, 0)

    def put(self, values, size) -> int:
        at = self.at
        raw = b"".join(int(v).to_bytes(size, "little") for v in values)
        self.data[at:at + len(raw)] = raw
        self.at = at + len(raw) + (at + len(raw)) % 2
        return at

    def axis(self, points, size, equation):
        inverse = {"X*32": lambda v: v / 32, f"X*{STEP}": lambda v: v / STEP, "X*0.102": lambda v: v / 0.102, "X*0.75-48": lambda v: (v + 48) / 0.75}[equation]
        self.at += size % 2
        head = self.put([len(points)] + [round(inverse(p)) for p in points], size)
        return head, len(points), size, equation

    def table(self, name, rows, size, equation, slope, offset, y=None, x=None):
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
                          f'mmedelementsizebits="{8 * size}" mmedrowcount="{len(rows)}" mmedcolcount="{len(rows[0])}"/><MATH equation="{equation}"/></XDFAXIS></XDFTABLE>')

    def write(self, folder: Path):
        (folder / "cal.bin").write_bytes(self.data)
        (folder / "cal.xdf").write_text('<XDFFORMAT><XDFHEADER><deftitle>Siemens MS41 ID59</deftitle></XDFHEADER>' + "".join(self.items) + "</XDFFORMAT>", encoding="utf-8")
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
            text = csv([dict(r, maf=r["maf"] / factor) for r in drive().rows], BS, keys=[k for k in BS if k != "wb"])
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
        _, blob = self.data("fuel", csv(rows, BS, digits=8, keys=[k for k in BS if k != "wb"]))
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
        _, blob = self.data("fuel", csv(rows, BS, keys=[k for k in BS if k != "wb"]))
        self.assertTrue(said(blob, "byte order"))
        self.assertFalse(blob["cells"])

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
    trims = [k for k in BS if k != "wb"]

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
                self.assertEqual(said(blob, "do not put these numbers into the meter curve"), (by, fits) == ("maf", "map"))
        e = Engine(error=(2, 2)).hold(8, 2000, 200, 10)
        e.error = (9, 9)
        self.assertIn("no meter voltage was held at two speeds", self.run_log("fuel", csv(e.hold(8, 3000, 300, 20).rows, BS, keys=self.trims))[1])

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

    def test_fuel_with_the_image_of_another_car(self):
        rows, trims = drive().rows, [k for k in BS if k != "wb"]
        self.assertEqual(self.data("fuel", csv(rows, BS, keys=trims), *self.image)[1]["withheld"], [])
        for change, text in ((dict(mafv=0.85), "another curve"), (dict(ti=0.6), "times the fuel map of the image")):
            other = csv([dict(r, **{k: r[k] * f for k, f in change.items()}) for r in rows], BS, keys=trims)
            code, blob = self.data("fuel", other, *self.image)
            self.assertEqual((code, set(self.corrections(blob))), (1, {None}))
            self.assertTrue(said(blob, text) and said(blob, "does not fit the image", "withheld"))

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
        code, blob = self.data("warmup", csv(e.rows, BS, keys=[k for k in BS if k != "wb"]), *self.image)
        over = {b["coolant"]: b["over_map"] for b in blob["bands"]}
        self.assertAlmostEqual(over[20], 35, delta=1.5)
        self.assertAlmostEqual(over[60], 0, delta=1.0)
        self.assertAlmostEqual(blob["closed_loop_bank1"], 18, delta=1)


class Output(LogTestCase):
    def test_text_output(self):
        rows = drive().rows
        for command in ("summary", "show", "fuel", "duty", "spark", "idle", "warmup"):
            code, out, _ = self.run_log(command, csv(rows, BS, keys=[k for k in BS if k != "wb"]))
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
        self.assertTrue(self.data("fuel", csv(rows, BS, keys=[k for k in BS if k != "wb"]))[1]["cells"])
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
