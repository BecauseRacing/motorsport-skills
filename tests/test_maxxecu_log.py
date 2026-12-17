"""Tests for plugins/ecu/skills/maxxecu/scripts/maxxecu_log.py using small synthetic logs and tunes."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_log as ml  # noqa: E402

RPM_AXIS = [1000, 3000, 5000]
MAP_AXIS = [30, 60, 100]
LAMBDA = [[1.0, 1.0, 1.0], [0.95, 0.95, 0.95], [0.88, 0.88, 0.85]]  # rows = MAP
IGN = [[30, 35, 38], [25, 30, 32], [15, 20, 24]]
VE = [[40, 50, 55], [60, 70, 75], [80, 90, 95]]


def table_xml(name, data, x=RPM_AXIS, y=MAP_AXIS, xs=61, ys=20):
    rows = "\r\n".join(",".join(str(v) for v in r) for r in data)
    return (f'<DynamicTable name="{name}">\r\n'
            f'<DynamicTableAxis name="X" AxisDataSource="{xs}">{",".join(map(str, x))}</DynamicTableAxis>\r\n'
            f'<DynamicTableAxis name="Y" AxisDataSource="{ys}">{",".join(map(str, y))}</DynamicTableAxis>\r\n'
            f'<DynamicTableAxis name="Z" AxisDataSource="61">0</DynamicTableAxis>\r\n'
            f'<DynamicTableData>{rows}</DynamicTableData>\r\n</DynamicTable>\r\n')


def tune_xml(lam=LAMBDA, ign=IGN, items=None):
    items = {"Revlimit RPM": 6000, "Revlimit Ctrlrange": 200, "Multiply Lambda": 1, **(items or {})}
    body = "".join(f'<ECUSettingsItem name="{k}">{v}</ECUSettingsItem>\r\n' for k, v in items.items())
    body += table_xml("VE Table 1 data", VE) + table_xml("Lambda Table 1 data", lam) + table_xml("IgnAdv Table 1 data", ign)
    return ('<?xml version="1.0" encoding="utf-16"?>\r\n<MaxxECUSettingsFile>\r\n<Fileinfo><Softwareversion>1.162'
            f'</Softwareversion></Fileinfo>\r\n{body}</MaxxECUSettingsFile>\r\n')


def interp(axis, v):
    if v <= axis[0]:
        return [(0, 1.0)]
    if v >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    for k in range(len(axis) - 1):
        if axis[k] <= v <= axis[k + 1]:
            f = (v - axis[k]) / (axis[k + 1] - axis[k])
            return [(k, 1 - f), (k + 1, f)]


def look(data, rpm, mapv):
    return sum(wy * wx * data[y][x] for y, wy in interp(MAP_AXIS, mapv) for x, wx in interp(RPM_AXIS, rpm))


def make_rows(n=300, lean=1.0, corr=None, cut_at=None, extra=None):
    """Steady engine sweep; lambda = target * lean. Returns header and rows (Log Timestamp first garbage)."""
    names = ["RPM [61]", "MAP [20]", "Throttle position [19]", "Coolant temp [18]", "Lambda [5]",
             "Lambda target [81]", "Ignition angle [60]", "Total ignition correction [80]", "Fuel duty primary [64]",
             "Fuel cut reason [584]", "Battery voltage [21]", "Log Timestamp [498]"]
    if corr is not None:
        names.append("Lambda corr A [102]")
    rows = []
    for i in range(n):
        seg = i // 50
        rpm, mapv = [1500, 2500, 3500, 4500, 2000, 3000][seg % 6], [40, 50, 70, 90, 55, 80][seg % 6]
        tgt = look(LAMBDA, rpm, mapv)
        row = [rpm, mapv, 20, 88, round(tgt * lean, 3), round(tgt, 3), round(look(IGN, rpm, mapv) - 1, 1), -1,
               30, 1 if cut_at == i else 0, 13.8, -0.01 if i == 0 else 100]
        if corr is not None:
            row.append(corr)
        rows.append(row)
    if extra:
        extra(names, rows)
    return names, rows


def write_log(path, names, rows, sep="\t"):
    text = sep.join(names) + sep + "\r\n" + "".join(sep.join(str(v) for v in r) + sep + "\r\n" for r in rows)
    Path(path).write_bytes(text.encode("latin-1"))
    return str(path)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ml.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def log(self, name="a.MaxxECU-Log", **kw):
        return write_log(self.dir / name, *make_rows(**kw))

    def tune(self, name="t.MaxxECU-save", **kw):
        path = self.dir / name
        path.write_bytes(tune_xml(**kw).encode("latin-1"))
        return str(path)


class SensorLimit(Base):
    def test_flat_top_is_an_event(self):
        code, out, _ = self.run_cli("events", self.log(), "--kind", "sensor-limit")
        self.assertEqual(code, 1)
        self.assertIn("MAP [20] sits exactly at its maximum 90", out)


class SyncLoss(Base):
    def test_lean_reading_without_sync_is_called_a_misfire(self):
        names, rows = make_rows()
        names, rows = names + ["In Sync [38]"], [r + [0 if 100 <= i < 110 else 1] for i, r in enumerate(rows)]
        path = write_log(self.dir / "s.MaxxECU-Log", names, rows)
        self.assertIn("is a misfire reading", self.run_cli("events", path, "--kind", "sync")[1])


class Decode(Base):
    def test_reason_bits_and_codes(self):
        self.assertEqual(self.run_cli("decode", 585, 2112)[:2],
                         (0, "Ignition cut reason [585] 2112: Boost-cut+Throttle safety\n"))
        self.assertIn("overvoltage", self.run_cli("decode", 71, 48)[1])
        self.assertEqual(self.run_cli("decode", 20, 5)[0], 2)


class Reading(Base):
    def test_tab_log_time_from_498(self):
        log = ml.read_log(self.log())
        self.assertEqual(log.n, 300)
        self.assertEqual(log.time[0], 0.0)  # row 0 holds a garbage step (-0.01), not used
        self.assertAlmostEqual(log.time[-1], 29.9, places=6)
        self.assertEqual(log.by_id[61], 0)
        self.assertEqual(log.issues, [])

    def test_csv_export_same_as_tab(self):
        names, rows = make_rows()
        log = ml.read_log(write_log(self.dir / "a.csv", names, rows, sep=","))
        self.assertEqual(log.fmt, "csv")
        self.assertEqual(log.col(5)[10], rows[10][4])

    def test_missing_timestamp_falls_back_with_warning(self):
        names, rows = make_rows()
        k = names.index("Log Timestamp [498]")
        names.pop(k)
        for r in rows:
            r.pop(k)
        log = ml.read_log(write_log(self.dir / "b.maxxlog", names, rows), rate_hz=20)
        self.assertAlmostEqual(log.time[-1], 299 / 20)
        self.assertTrue(any("no Log Timestamp" in i for i in log.issues))

    def test_bad_timestamp_steps_replaced(self):
        def spoil(names, rows):
            rows[5][-1] = 0
        log = ml.read_log(write_log(self.dir / "c.maxxlog", *make_rows(extra=spoil)))
        self.assertAlmostEqual(log.time[5] - log.time[4], 0.1)
        self.assertTrue(any("replaced by the median" in i for i in log.issues))

    def test_channels_by_id_not_name(self):
        def rename(names, rows):
            names[0] = "Motordrehzahl [61]"
        log = ml.read_log(write_log(self.dir / "d.maxxlog", *make_rows(extra=rename)))
        self.assertEqual(ml.resolve(log, "rpm"), 61)
        self.assertEqual(ml.resolve(log, "[61]"), 61)
        self.assertEqual(ml.resolve(log, "Motordrehzahl"), 61)
        self.assertIsNone(ml.resolve(log, "Engine speed"))

    def test_not_a_log(self):
        path = self.dir / "x.csv"
        path.write_text("a,b\n1,2\n")
        code, _, err = self.run_cli("info", path)
        self.assertEqual(code, 2)
        self.assertIn("not a MaxxECU log", err)


class Zip(Base):
    def make_zip(self, entries):
        path = self.dir / "z.MaxxECU-Zip-log"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in entries:
                z.writestr(name, data)
        return path

    def test_zip_log_and_tune_and_extract(self):
        log_bytes = Path(self.log()).read_bytes()
        path = self.make_zip([("x/log.maxxlog", log_bytes), ("../../evil.MaxxECU-save", tune_xml())])
        log = ml.read_log(str(path))
        self.assertIsNotNone(log.tune_bytes)
        code, out, _ = self.run_cli("extract-tune", path)
        self.assertEqual(code, 0)
        self.assertTrue((self.dir / "z.MaxxECU-save").is_file())  # named after the log, not the entry
        self.assertFalse((self.dir.parent.parent / "evil.MaxxECU-save").exists())
        code, _, err = self.run_cli("extract-tune", path)
        self.assertEqual(code, 2)
        self.assertIn("exists", err)

    def test_zip_bomb_refused(self):
        path = self.make_zip([("log.maxxlog", b"0" * 3_000_000)])
        code, _, err = self.run_cli("info", path)
        self.assertEqual(code, 2)
        self.assertIn("ratio", err)

    def test_zip_with_two_logs_refused(self):
        data = Path(self.log()).read_bytes()
        code, _, err = self.run_cli("info", self.make_zip([("a.maxxlog", data), ("b.maxxlog", data)]))
        self.assertEqual(code, 2)
        self.assertIn("2 log files", err)


class Filters(Base):
    def test_where(self):
        log = ml.read_log(self.log())
        mask = ml.Expr('rpm > 3000 and "[20]" >= 70', log).mask()
        self.assertEqual(sum(mask), 100)
        self.assertEqual(sum(ml.Expr("abs(lambda - lambda_target) < 0.001", log).mask()), 300)

    def test_no_eval(self):
        log = ml.read_log(self.log())
        for bad in ("__import__('os')", "rpm > ", "nosuch > 1", "rpm ; 1"):
            with self.assertRaises(ml.LogError):
                ml.Expr(bad, log).mask()

    def test_rate(self):
        log = ml.read_log(self.log())
        d = ml.rate(log, log.col(61))
        self.assertGreater(max(d), 1000)  # the step from 1500 to 2500 RPM


class Events(Base):
    def test_cut_reason_bits_decoded(self):
        def add(names, rows):
            rows[100][names.index("Fuel cut reason [584]")] = 65  # Revlimit + Boost-cut
        code, out, _ = self.run_cli("events", write_log(self.dir / "e.maxxlog", *make_rows(extra=add)))
        self.assertEqual(code, 1)
        self.assertIn("Revlimit+Boost-cut", out)

    def test_error_code_and_oil_and_lambda_status(self):
        def add(names, rows):
            names += ["Error code count [108]", "Last error code [71]", "Engine Oil Pressure [804]"]
            for i, r in enumerate(rows):
                r += [1 if i >= 200 else 0, 29 if i >= 200 else 0, 50 if 150 <= i < 160 else 300]
            for i in range(60, 70):
                r = rows[i]
                r[names.index("Lambda [5]")] = 0.002
        code, out, _ = self.run_cli("events", write_log(self.dir / "f.maxxlog", *make_rows(extra=add)),
                                    "--oil-rpm", "1000", "--all")
        self.assertIn("29 MAP sensor", out)
        self.assertIn("oil-pressure", out)
        self.assertIn("sensor ERROR", out)
        self.assertNotIn("lean", out.split("counts:")[1])  # 0.002 is a status, never a rich or lean reading

    def test_fuel_pressure_regulator_and_drop(self):
        def add(names, rows):
            names.append("Primary fuel pressure [499]")
            for i, r in enumerate(rows):  # fixed regulator: differential = 400 - MAP; pump sags at rows 200-209
                r.append(400 - r[1] - (80 if 200 <= i < 210 else 0))
        code, out, _ = self.run_cli("events", write_log(self.dir / "p.maxxlog", *make_rows(extra=add)),
                                    "--kind", "fuel-pressure")
        self.assertEqual(code, 1)
        self.assertIn("fixed regulator", out)
        self.assertIn("below its trend", out)

    def test_channels_flags(self):
        def add(names, rows):
            names.append("Intake cam 1 position [188]")
            for r in rows:
                r.append(999.9)
        code, out, _ = self.run_cli("channels", write_log(self.dir / "g.maxxlog", *make_rows(extra=add)))
        self.assertEqual(code, 0)
        self.assertIn("999.9 = invalid", out)

    def test_units_in_doubt(self):
        def fahrenheit(names, rows):
            for r in rows:
                r[3] = 190
        log = ml.read_log(write_log(self.dir / "h.maxxlog", *make_rows(extra=fahrenheit)))
        self.assertTrue(any("looks like F" in d for d in ml.unit_doubts(log)))


class Match(Base):
    def test_fits(self):
        code, out, _ = self.run_cli("match", self.log(), "--tune", self.tune())
        self.assertEqual(code, 0, out)
        self.assertIn("fits", out)

    def test_other_tune_does_not_fit(self):
        other = [[v - 0.08 for v in r] for r in LAMBDA]
        code, out, _ = self.run_cli("match", self.log(), "--tune", self.tune(lam=other, ign=[[5] * 3] * 3), "--json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data["verdict"], "does not fit")


class Ve(Base):
    def test_lean_log_raises_ve_and_counts_correction(self):
        out_path = self.dir / "changes.json"
        code, out, err = self.run_cli("ve", self.log(lean=1.05, corr=2.0), "--tune", self.tune(), "--out", out_path,
                                      "--json")
        self.assertEqual(code, 0, err)
        cells = json.loads(out)["cells"]
        self.assertTrue(cells)
        for c in cells:  # measured lambda already contains the +2 % correction
            self.assertAlmostEqual(c["factor"], 1.05 * 1.02, delta=0.002)
        changes = json.loads(out_path.read_text())
        self.assertEqual(changes["changes"][0]["name"], "VE Table 1 data")
        self.assertEqual(set(changes["changes"][0]["cells"][0]), {"row", "col", "value"})

    def test_refuses_foreign_tune_and_overwrite(self):
        log = self.log()
        other = [[v - 0.1 for v in r] for r in LAMBDA]
        code, _, err = self.run_cli("ve", log, "--tune", self.tune(lam=other))
        self.assertEqual(code, 2)
        self.assertIn("not the tune that ran", err)
        tune = self.tune()
        code, _, err = self.run_cli("ve", log, "--tune", tune, "--out", tune, "--force")
        self.assertEqual(code, 2)
        self.assertIn("replace an input", err)


class TrackTipin(Base):
    def test_track_lambda(self):
        code, out, _ = self.run_cli("track", self.log(lean=1.0), "lambda", "--json")
        self.assertEqual(code, 0)
        self.assertGreater(json.loads(out)["within"], 0.95)

    def test_track_needs_channels(self):
        code, _, err = self.run_cli("track", self.log(), "boost")
        self.assertEqual(code, 2)
        self.assertIn("[280]", err)

    def test_tipin_lean(self):
        def tip(names, rows):
            tps, lam = names.index("Throttle position [19]"), names.index("Lambda [5]")
            for i in range(120, 150):
                rows[i][tps] = 90
            for i in range(122, 126):
                rows[i][lam] = rows[i][lam] + 0.2
        code, out, _ = self.run_cli("tipin", write_log(self.dir / "t.maxxlog", *make_rows(extra=tip)))
        self.assertEqual(code, 1)
        self.assertIn("lean", out)


def sim_rows(points, ve_true=1.1, corr_loop=False, delay=0.3, hz=10, ys=20, y_axis=MAP_AXIS, ve=None, z=None):
    """Engine model: lambda = target x VE_true / (VE_tune x (1 + corr)), seen `delay` s later.
    points: (seconds, rpm, y value[, z value]). ve_true: factor between the true and the tuned VE."""
    rows, hist, corr = [], [], 0.0
    for p in points:
        dur, rpm, yv = p[:3]
        for _ in range(int(round(dur * hz))):
            vt = sum(wz * wy * wx * (ve or [VE])[zi][yi][xi] for zi, wz in (interp(z["axis"], p[3]) if z else [(0, 1)])
                     for yi, wy in interp(y_axis, yv) for xi, wx in interp(RPM_AXIS, rpm))
            lam = 0.9 * vt * (ve_true(p) if callable(ve_true) else ve_true) / (vt * (1 + corr / 100))
            if corr_loop:
                corr += (lam / 0.9 - 1) * 100 * 0.2
            hist.append(lam)
            seen = hist[max(len(hist) - 1 - int(round(delay * hz)), 0)]
            row = {61: rpm, 20: yv if ys == 20 else 50, 19: yv if ys == 19 else 20, 18: 88, 5: round(seen, 4), 81: 0.9,
                   102: round(corr, 2), 64: 30, 584: 0, 498: -0.01 if not rows else 1000 / hz}
            if z:
                row[z["id"]] = p[3]
            rows.append(row)
    return rows


def write_rows(path, rows, ids, sep="\t", names=None):
    names = names or {}
    head = [f"{names.get(i, 'Ch')} [{i}]" for i in ids]
    return write_log(path, head, [[r.get(i, "") for i in ids] for r in rows], sep=sep)


IDS = [61, 20, 19, 18, 5, 81, 102, 64, 584, 498]
GRID = [(6, r, m) for r in RPM_AXIS for m in MAP_AXIS]


class Planted(Base):
    """Logs with known faults: each subcommand must report the truth."""

    def ve_json(self, rows, ids=IDS, tune=None, *extra):
        path = write_rows(self.dir / "v.MaxxECU-Log", rows, ids)
        code, out, err = self.run_cli("ve", path, "--tune", tune or self.tune(), "--delay", "0.3", "--json",
                                      "--trust-tune", *extra)  # the model holds lambda target 0.9 everywhere
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def factors(self, data):
        return sorted({round(c["factor"], 3) for c in data["cells"]})

    def test_ve_writes_no_change_file_without_changes(self):
        out = self.dir / "none.json"
        data = self.ve_json(sim_rows(GRID, 1.0), IDS, None, "--out", str(out))
        self.assertFalse(out.exists())
        self.assertIn("--out not written", " ".join(data["notes"]))

    def test_ve_direction_open_and_closed_loop(self):
        self.assertEqual(self.factors(self.ve_json(sim_rows(GRID, 1.1))), [1.1])       # lean: VE up
        self.assertEqual(self.factors(self.ve_json(sim_rows(GRID, 0.9))), [0.9])       # rich: VE down
        data = self.ve_json(sim_rows(GRID, 1.1, corr_loop=True))                      # loop hides the error in [102]
        self.assertTrue(all(abs(f - 1.1) < 0.005 for f in self.factors(data)), data["cells"][:2])

    def test_ve_warns_when_correction_not_logged(self):
        data = self.ve_json(sim_rows(GRID, 1.1, corr_loop=True), [i for i in IDS if i != 102])
        self.assertTrue(data["notes"][0].startswith("WARNING: Lambda corr [102] not logged"))

    def test_ve_transport_delay(self):
        truth = lambda p: 1.2 if p[2] == 100 else 0.9  # noqa: E731  a step in error between rows of the table
        rows = sim_rows(GRID, truth)
        for delay, worst in (("0.3", 0.002), ("0", 0.03)):
            path = write_rows(self.dir / "d.MaxxECU-Log", rows, IDS)
            code, out, _ = self.run_cli("ve", path, "--tune", self.tune(), "--delay", delay, "--settle", "0", "--trust-tune",
                                        "--max-change", "30", "--json")
            errors = [abs(c["factor"] - (1.2 if c["row"] == 2 else 0.9)) for c in json.loads(out)["cells"]]
            self.assertLess(max(errors), worst, delay)

    def test_ve_tps_y_axis_and_ethanol_z_axis(self):
        tps_axis = [0, 50, 100]
        tune = self.dir / "tps.MaxxECU-save"
        tune.write_text(tune_xml().replace('name="VE Table 1 data">\r\n<DynamicTableAxis name="X" AxisDataSource="61">'
                                           '1000,3000,5000</DynamicTableAxis>\r\n<DynamicTableAxis name="Y" '
                                           'AxisDataSource="20">30,60,100',
                                           'name="VE Table 1 data">\r\n<DynamicTableAxis name="X" AxisDataSource="61">'
                                           '1000,3000,5000</DynamicTableAxis>\r\n<DynamicTableAxis name="Y" '
                                           'AxisDataSource="19">0,50,100'), encoding="latin-1")
        rows = sim_rows([(6, r, v) for r in RPM_AXIS for v in tps_axis], 1.1, ys=19, y_axis=tps_axis)
        self.assertEqual(self.factors(self.ve_json(rows, IDS, str(tune))), [1.1])
        ve4 = [VE, [[v * 1.2 for v in r] for r in VE]]
        block = "\r\n".join(",".join(str(v) for v in r) for r in ve4[1])
        tune = self.dir / "eth.MaxxECU-save"
        tune.write_text(tune_xml().replace('<DynamicTableAxis name="Z" AxisDataSource="61">0</DynamicTableAxis>\r\n'
                                           '<DynamicTableData>40', '<DynamicTableAxis name="Z" AxisDataSource="246">0,85'
                                           '</DynamicTableAxis>\r\n<DynamicTableData>40', 1)
                        .replace("80,90,95</DynamicTableData>", f"80,90,95</DynamicTableData>\r\n<DynamicTableData>{block}"
                                 "</DynamicTableData>", 1), encoding="latin-1")
        pts = [(6, r, m, e) for e in (0, 85) for r in RPM_AXIS for m in MAP_AXIS]
        rows = sim_rows(pts, lambda p: 1.05 if p[3] == 0 else 1.15, ve=ve4, z={"axis": [0, 85], "id": 246})
        data = self.ve_json(rows, IDS + [246], str(tune))
        self.assertEqual(sorted({(c["z"], round(c["factor"], 3)) for c in data["cells"]}), [(0, 1.05), (1, 1.15)])

    def test_ve_cell_weighting(self):
        data = self.ve_json(sim_rows([(30, 2000, 45)], 1.1))  # halfway on both axes: four cells, a quarter each
        self.assertEqual(sorted((c["row"], c["col"]) for c in data["cells"]), [(0, 0), (0, 1), (1, 0), (1, 1)])
        self.assertEqual(len({round(c["seconds"], 3) for c in data["cells"]}), 1)

    def test_ve_min_seconds_same_at_100hz(self):
        rows = sim_rows(GRID + [(0.4, 2000, 80)], 1.1, hz=100)  # 40 rows at 100 Hz are still only 0.4 s
        cells = self.ve_json(rows)["cells"]
        self.assertEqual(len(cells), 9)
        self.assertTrue(all(c["seconds"] >= 1 for c in cells))

    def test_ve_warns_on_constant_axis(self):
        rows = sim_rows(GRID, 1.1)
        for r in rows:
            r[20] = 0  # e.g. TPS logged as 0 on an e-throttle engine
        data = self.ve_json(rows, IDS, None, "--ignore-units")
        self.assertTrue(any("constant at 0" in n for n in data["notes"]))

    def test_empty_columns_do_not_crash(self):
        rows = sim_rows(GRID, 1.0)
        path = write_rows(self.dir / "e.MaxxECU-Log", rows, IDS + [204, 108, 71, 585, 188])
        code, out, err = self.run_cli("match", path, "--tune", self.tune(items={"DBW Enable": 1, "VVT1 Enable": 1}))
        self.assertNotIn("Traceback", err)
        self.assertNotIn("e-throttle", out)  # no data is no verdict
        self.assertNotIn("VVT", out)
        code, out, err = self.run_cli("events", path)
        self.assertIn(code, (0, 1), err)  # 1 = findings, such as the flat MAP of this log
        self.assertIn("hold no numbers", ml.read_log(path).issues[-1])

    def test_decimal_comma_and_localized_csv(self):
        names, rows = make_rows()
        text = "\t".join(names) + "\t\r\n" + "".join("\t".join(str(v).replace(".", ",") for v in r) + "\t\r\n" for r in rows)
        (self.dir / "c.MaxxECU-Log").write_text(text, encoding="latin-1")
        log = ml.read_log(str(self.dir / "c.MaxxECU-Log"))
        self.assertEqual(log.col(5)[10], rows[10][4])
        self.assertEqual(log.issues, [])
        (self.dir / "c.csv").write_text(text.replace("\t", ","), encoding="latin-1")
        code, _, err = self.run_cli("info", self.dir / "c.csv")
        self.assertEqual(code, 2)
        self.assertIn("decimal mark", err)

    def test_csv_user_label_with_comma(self):
        names, rows = make_rows()
        names[0] = "Engine speed (crank, main) [61]"
        log = ml.read_log(write_log(self.dir / "u.csv", names, rows, sep=","))
        self.assertEqual(log.col(61)[0], 1500)
        self.assertEqual(log.names[0], "Engine speed (crank, main)")

    def test_binary_log_says_how_to_export(self):
        (self.dir / "b.maxxlog").write_bytes(bytes(range(256)) * 20)
        code, _, err = self.run_cli("info", self.dir / "b.maxxlog")
        self.assertEqual(code, 2)
        self.assertIn("export CSV", err)
        self.assertIn("software_releases-1_154", err)

    def test_status_lambda_left_out_of_stats(self):
        def status(names, rows):
            for r in rows[:40]:
                r[names.index("Lambda [5]")] = 0.001
        code, out, _ = self.run_cli("stats", write_log(self.dir / "s.maxxlog", *make_rows(extra=status)), "-c",
                                    "lambda", "--json")
        self.assertGreater(json.loads(out)["stats"][0]["min"], 0.8)

    def test_one_row_log(self):
        names, rows = make_rows(n=1)
        self.assertEqual(ml.read_log(write_log(self.dir / "o.maxxlog", names, rows)).time, [0.0])

    def test_long_step_kept_and_joined_logs(self):
        def gap(names, rows):
            rows[100][-1] = 5000
        log = ml.read_log(write_log(self.dir / "g.maxxlog", *make_rows(extra=gap)))
        self.assertAlmostEqual(log.time[100] - log.time[99], 5.0)
        one = Path(self.log()).read_bytes()
        (self.dir / "j.maxxlog").write_bytes(one + one)
        code, out, _ = self.run_cli("info", self.dir / "j.maxxlog", "--json")
        data = json.loads(out)
        self.assertEqual(data["joined_logs_at_rows"], [300])
        self.assertEqual(len(data["segments"]), 2)
        code, out, _ = self.run_cli("events", self.dir / "j.maxxlog", "--kind", "restart")
        self.assertIn("second log", out)

    def test_ecu_restart_event(self):
        def reset(names, rows):
            names.append("ECU on time [124]")
            for i, r in enumerate(rows):
                r.append(100 + i / 10 if i < 150 else (i - 150) / 10)
        code, out, _ = self.run_cli("events", write_log(self.dir / "r.maxxlog", *make_rows(extra=reset)))
        self.assertEqual(code, 1)
        self.assertIn("ECU restarted", out)

    def test_clipped_map_is_not_good_boost_control(self):
        rows = [{61: 5000, 20: min(250.0, 300.0 if 100 <= i < 200 else 120.0 + i % 3), 280: 250.0 if 100 <= i < 200
                 else 120.0, 498: 100} for i in range(300)]
        path = write_rows(self.dir / "m.MaxxECU-Log", rows, [61, 20, 280, 498])
        code, out, _ = self.run_cli("track", path, "boost")
        self.assertIn("WARNING", out)
        code, out, _ = self.run_cli("channels", path, "map")
        self.assertIn("flat at its maximum 250", out)
        rows = [{61: 5000, 20: 120.0 + i % 7 * 0.3, 498: 100} for i in range(300)]  # moving MAP: no flag
        code, out, _ = self.run_cli("channels", write_rows(self.dir / "n.MaxxECU-Log", rows, [61, 20, 498]), "map")
        self.assertNotIn("flat", out)

    def test_imperial_map_while_running_and_oil_psi(self):
        rows = [{61: 3000, 20: 8 + i % 20 * 0.5, 804: 45, 498: 100} for i in range(100)]
        log = ml.read_log(write_rows(self.dir / "i.MaxxECU-Log", rows, [61, 20, 804, 498]))
        doubts = " ".join(ml.unit_doubts(log))
        self.assertIn("MAP [20] median", doubts)
        self.assertIn("oil pressure [804]", doubts)

    def test_lean_peak_not_capped(self):
        def lean(names, rows):
            k = names.index("Lambda [5]")
            for i in range(180, 190):
                rows[i][k] = 2.1  # MAP 90 here: a real lean reading, far above 1.6
        code, out, _ = self.run_cli("events", write_log(self.dir / "l.maxxlog", *make_rows(extra=lean)), "--kind", "lean")
        self.assertIn("lambda 2.100", out)
        self.assertIn("assumed (options)", out)

    def test_track_lambda_delay_does_not_bridge_a_gap(self):
        rows = [{61: 3000, 5: 1.0 if i < 50 else 0.8, 81: 1.0 if i < 50 else 0.8, 498: 5000 if i == 50 else 100}
                for i in range(100)]
        code, out, _ = self.run_cli("track", write_rows(self.dir / "k.MaxxECU-Log", rows, [61, 5, 81, 498]), "lambda",
                                    "--json")
        self.assertEqual(json.loads(out)["within"], 1.0)

    def test_shuffled_renamed_columns_same_result(self):
        rows = sim_rows(GRID, 1.1)
        first = self.ve_json(rows)["cells"]
        shuffled = [498, 584, 5, 102, 18, 64, 81, 19, 20, 61]
        path = write_rows(self.dir / "s.MaxxECU-Log", rows, shuffled, names={61: "Drehzahl", 5: "Lambda (front, wb)"})
        code, out, err = self.run_cli("ve", path, "--tune", self.tune(), "--delay", "0.3", "--json", "--trust-tune")
        self.assertEqual(json.loads(out)["cells"], first, err)

    def test_overlapping_and_changing_cut_reasons(self):
        def cuts(names, rows):
            names.append("Ignition cut reason [585]")
            k = names.index("Fuel cut reason [584]")
            for i, r in enumerate(rows):
                r[k] = {100: 1, 101: 65, 102: 64}.get(i, 0)
                r.append(1024 if i == 101 else 0)
        code, out, _ = self.run_cli("events", write_log(self.dir / "x.maxxlog", *make_rows(extra=cuts)))
        self.assertIn("Fuel cut reason [584] = Revlimit, Boost-cut, Revlimit+Boost-cut (raw 1,64,65)", out)
        self.assertIn("Ignition cut reason [585] = Shift cut (raw 1024)", out)

    def test_log_list_ignored_when_ecu_logs_everything(self):
        items = {f"LoggingV2 CH{k}": v for k, v in enumerate([61, 20, 999, 998, 997], 1)}
        code, out, _ = self.run_cli("match", self.log(), "--tune", self.tune(items=items))
        self.assertIn("differs  logged channel list", out)
        code, out, _ = self.run_cli("match", self.log(), "--tune", self.tune(items={**items, "Logging Everything Enable": 1}))
        self.assertIn("unknown  logged channel list", out)


class HostileZip(Zip):
    def test_readme_beside_log_and_bad_tune(self):
        log_bytes = Path(self.log()).read_bytes()
        path = self.make_zip([("log.maxxlog", log_bytes), ("readme.txt", b"hello"),
                              ("t.MaxxECU-save", b"0" * (ml.ms.MAX_BYTES + 1))])
        log = ml.read_log(str(path))
        self.assertEqual(log.n, 300)
        self.assertIsNone(log.tune_bytes)
        self.assertTrue(any("tune in the zip not read" in i for i in log.issues))

    def test_binary_log_in_zip(self):
        code, _, err = self.run_cli("info", self.make_zip([("log.maxxlog", bytes(range(256)) * 20)]))
        self.assertEqual(code, 2)
        self.assertIn("export CSV", err)


class WriteErrors(Base):
    def test_write_into_a_missing_folder_is_one_line_exit_2(self):
        path = Zip.make_zip(self, [("log.maxxlog", Path(self.log()).read_bytes()), ("t.MaxxECU-save", tune_xml())])
        for args in (("extract-tune", path), ("ve", self.log(lean=1.05), "--tune", self.tune())):
            code, _, err = self.run_cli(*args, "--out", self.dir / "no" / "o.json")
            self.assertEqual(code, 2, err)
            self.assertEqual(len(err.strip().splitlines()), 1, err)


if __name__ == "__main__":
    unittest.main()
