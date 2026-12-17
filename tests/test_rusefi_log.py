"""Tests for plugins/ecu/skills/rusefi/scripts/rusefi_log.py using small synthetic logs."""

from __future__ import annotations

import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/rusefi/scripts"
sys.path.insert(0, str(SCRIPTS))

import rusefi_log as rl  # noqa: E402

TYPES = {"U08": (0, "B"), "S08": (1, "b"), "U16": (2, "H"), "S16": (3, "h"), "U32": (4, "I"),
         "S32": (5, "i"), "F32": (7, "f")}


def field_v2(name, unit, typ, scale=1.0, transform=0.0):
    d = bytes([TYPES[typ][0]]) + name.encode().ljust(34, b"\0") + unit.encode().ljust(10, b"\0")
    d += b"\0" + struct.pack(">ff", scale, transform) + b"\0" + b"none".ljust(34, b"\0")
    assert len(d) == 89
    return d


def field_v1(name, unit, typ, scale=1.0, transform=0.0):
    d = bytes([TYPES[typ][0]]) + name.encode().ljust(34, b"\0") + unit.encode().ljust(10, b"\0")
    d += b"\0" + struct.pack(">ff", scale, transform) + b"\0"
    assert len(d) == 55
    return d


def make_mlg(fields, rows, info=b"", version=2, markers=None, zero_tail=0):
    """fields: (name, unit, type, scale, transform); rows: engineering values per field."""
    fmt = ">" + "".join(TYPES[f[2]][1] for f in fields)
    rec_len = struct.calcsize(fmt)
    descs = b"".join((field_v2 if version == 2 else field_v1)(*f) for f in fields)
    hdr_len = 24 if version == 2 else 22
    info_start = hdr_len + len(descs) if info else 0
    data_begin = hdr_len + len(descs) + len(info)
    if version == 2:
        head = b"MLVLG\0" + struct.pack(">HIIIHH", 2, 0, info_start, data_begin, rec_len, len(fields))
    else:
        head = b"MLVLG\0" + struct.pack(">HIHIHH", 1, 0, info_start, data_begin, rec_len, len(fields))
    out = bytearray(head + descs + info)
    stamp = 0
    for k, row in enumerate(rows):
        raw = []
        for v, f in zip(row, fields):
            r = v / f[3] - f[4]
            raw.append(r if f[2] == "F32" else int(round(r)))
        body = struct.pack(fmt, *raw)
        out += bytes([0, k & 0xFF]) + struct.pack(">H", stamp & 0xFFFF) + body + bytes([sum(body) & 0xFF])
        stamp += 1000
        if markers and k in markers:
            out += bytes([1, 0, 0, 0]) + markers[k].encode().ljust(50, b"\0")
    out += bytes(zero_tail)
    return bytes(out)


MSQ = """<?xml version="1.0" encoding="ISO-8859-1"?>
<msq xmlns="http://www.msefi.com/:msq">
<versionInfo fileFormat="5.0" firmwareInfo="rusEFI test" nPages="1" signature="rusEFI test.sig"/>
<page number="0">
<constant name="fuelAlgorithm">"Speed Density"</constant>
<constant name="veOverrideMode">"None"</constant>
<constant name="useSeparateVeForIdle">"false"</constant>
<constant cols="1" digits="0" name="veLoadBins" rows="3" units="kPa">
 30.0
 60.0
 100.0
</constant>
<constant cols="1" digits="0" name="veRpmBins" rows="3" units="RPM">
 1000.0
 2000.0
 3000.0
</constant>
<constant cols="3" digits="1" name="veTable" rows="3" units="%">
 50.0 50.0 50.0
 60.0 60.0 60.0
 80.0 80.0 80.0
</constant>
</page>
</msq>
"""


def make_msq(extra: str = "", ve_load_units: str = "kPa") -> str:
    """MSQ with optional extra <constant> lines. Units attributes are written the way TunerStudio
    stores unevaluated expressions, so code must not decide units from them."""
    msq = MSQ.replace('units="kPa"', f'units="{ve_load_units}"')
    return msq.replace("</page>", extra + "</page>")


LAMBDA_TABLE = """<constant cols="2" digits="2" name="lambdaTable" rows="2"
 units="{useLambdaOnInterface ? &quot;lambda&quot; : &quot;afr&quot;}">
 A A
 A A
</constant>
<constant cols="1" digits="0" name="lambdaLoadBins" rows="2" units="{bitStringValue(afrLoadUnitLabels, afrLoadUnitIdx)}">
 L0
 L1
</constant>
<constant cols="1" digits="0" name="lambdaRpmBins" rows="2" units="RPM">
 1000.0
 3000.0
</constant>
<constant name="afrOverrideMode">"None"</constant>
"""


def lambda_table(a: str, l0: str, l1: str) -> str:
    return LAMBDA_TABLE.replace("A", a).replace("L0", l0).replace("L1", l1)


def info_block(tune: bytes) -> bytes:
    return (b'"rusEFI master.2026.12.15.test: rusEFI v20261215@1"\n"Capture Date: test"\n'
            b"\nNEW_INFO_PROVIDER,LogStart_MAIN_TUNE,Type:msqVisible:falseLength:"
            + str(len(tune)).encode() + b"\n" + tune + b"\0")


VE_FIELDS = [
    ("Time", "sec", "U32", 0.001, 0.0),
    ("RPM", "RPM", "U16", 1.0, 0.0),
    ("MAP", "kPa", "U16", 1 / 30, 0.0),
    ("TPS", "%", "S16", 0.01, 0.0),
    ("CLT", "deg C", "S16", 0.01, 0.0),
    ("Lambda", "", "U16", 1e-4, 0.0),
    ("Fuel: target lambda", "", "F32", 1.0, 0.0),
    ("STFT: Bank 1", "%", "F32", 100.0, -1.0),  # raw ratio 1.05 shows as +5 %
    ("Fuel: VE", "%", "F32", 1.0, 0.0),
    ("Fuel: Load", "kPa", "F32", 1.0, 0.0),
]


def ve_rows(n=400, dt=0.02, factor=1.10, stft=0.0, noise=0.004):
    """Steady cruise at 2000 rpm / 60 kPa: the VE there is really `factor` x the table."""
    rows = []
    for k in range(n):
        lam = 1.0 * factor / (1 + stft / 100) + (noise if k % 2 else -noise)
        rows.append([k * dt, 2000, 60.0, 20.0, 90.0, lam, 1.0, stft, 60.0, 60.0])
    return rows


class Case(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)

    def file(self, name, data):
        p = self.dir / name
        p.write_bytes(data if isinstance(data, bytes) else data.encode("latin-1"))
        return str(p)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rl.main(list(args))
        return code, out.getvalue(), err.getvalue()


class ReadTests(Case):
    def test_mlg_v2_scaling_time_and_tune(self):
        tune = MSQ.encode("latin-1")
        p = self.file("a.mlg", make_mlg(VE_FIELDS, ve_rows(5), info_block(tune)))
        log = rl.read_log(p)
        self.assertEqual(log.fmt, "mlg v2")
        self.assertEqual(log.n, 5)
        self.assertAlmostEqual(log.time[3], 0.06, places=6)
        self.assertAlmostEqual(log.col("MAP")[0], 60.0, places=1)
        self.assertAlmostEqual(log.col("STFT: Bank 1")[0], 0.0, places=6)
        self.assertEqual(log.tune_bytes, tune)
        self.assertIn("rusEFI master", log.firmware())
        self.assertEqual(log.issues, [])

    def test_mlg_v1(self):
        p = self.file("b.mlg", make_mlg(VE_FIELDS[:3], [[0, 800, 30], [0.1, 900, 31]], version=1))
        log = rl.read_log(p)
        self.assertEqual(log.fmt, "mlg v1")
        self.assertEqual(list(log.col("RPM")), [800, 900])

    def test_markers_zero_tail_and_bad_checksum(self):
        data = bytearray(make_mlg(VE_FIELDS[:2], [[0, 800], [0.1, 900], [0.2, 950]],
                                  markers={0: "MARK 1"}, zero_tail=64))
        log = rl.read_log(self.file("c.mlg", bytes(data)))
        self.assertEqual(log.n, 3)
        self.assertEqual(log.markers[0][1], "MARK 1")
        self.assertTrue(any("zero-filled" in i for i in log.issues))
        # corrupt one payload byte: value kept, issue reported
        pos = data.index(b"MARK 1") + 50 + 4
        data[pos] ^= 0xFF
        log = rl.read_log(self.file("d.mlg", bytes(data)))
        self.assertTrue(any("checksum" in i for i in log.issues))

    def test_msl_and_csv(self):
        msl = ('"rusEFI test"\n"Capture Date: x"\nTime\tRPM\tCLT\n'
               's\tRPM\tC\n0.0\t800\t20\n0.1\t810\t21\nMARK 000\n0.2\t820\t22\n')
        log = rl.read_log(self.file("e.msl", msl))
        self.assertEqual(log.fmt, "msl")
        self.assertEqual(log.units, ["s", "RPM", "C"])
        self.assertEqual(list(log.col("CLT")), [20, 21, 22])
        self.assertEqual(len(log.markers), 1)
        log = rl.read_log(self.file("f.csv", "Time,RPM\n0,1\n0.5,2\nbad,row\n"))
        self.assertEqual(log.fmt, "csv")
        self.assertEqual(list(log.col("RPM")), [1, 2])
        self.assertTrue(log.issues)

    def test_bom_quoted_header_and_mcp_csv(self):
        # .msl with a UTF-8 byte-order mark
        log = rl.read_log(self.file("bom.msl", b'\xef\xbb\xbf"rusEFI x"\r\nTime\tRPM\r\ns\trpm\r\n0\t800\r\n'))
        self.assertEqual(list(log.col("RPM")), [800])
        # quoted CSV header row is a header, not an info line
        log = rl.read_log(self.file("q.csv", '"Time","RPM","TPS"\n0,800,5\n0.5,900,6\n'))
        self.assertEqual(log.names, ["Time", "RPM", "TPS"])
        self.assertEqual(list(log.time), [0, 0.5])
        # MslToCsv (MCP convert_log_to_csv): "name (unit)" headers, quoted when they hold a comma
        csv = 'Time (s),RPM (rpm),"Fuel: a, b (%)",Lambda\n0.000,1000,1,1\n0.500,1100,2,1\n1.000,1200,3,1\n'
        log = rl.read_log(self.file("conv.csv", csv))
        self.assertEqual(log.names, ["Time", "RPM", "Fuel: a, b", "Lambda"])
        self.assertEqual(log.units, ["s", "rpm", "%", ""])
        self.assertEqual(list(log.time), [0, 0.5, 1.0])
        self.assertEqual(list(rl.get(log, "rpm")), [1000, 1100, 1200])
        self.assertFalse(log.issues)
        # without a Time (unit) column, parenthesised names are left alone
        log = rl.read_log(self.file("p.csv", "Time,Duty (2nd)\n0,1\n"))
        self.assertEqual(log.names, ["Time", "Duty (2nd)"])

    def test_bad_input_is_one_line_exit_2(self):
        p = self.file("g.mlg", b"MLVLG\0\0\x09" + bytes(30))
        code, out, err = self.run_cli("info", p)
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error:"))
        self.assertNotIn("Traceback", err)
        code, _, err = self.run_cli("info", str(self.dir / "missing.mlg"))
        self.assertEqual(code, 2)


class FilterTests(Case):
    def log(self):
        msl = ("Time\tRPM\tTPS\tFuel: VE\tEngine\n" "0\t1000\t10\t40\t1\n" "0.1\t3500\t90\t80\t2\n"
               "0.2\t3600\t95\t82\t1\n")
        return rl.read_log(self.file("f.msl", msl))

    def test_expressions(self):
        log = self.log()
        self.assertEqual(rl.Expr("RPM > 3000 and TPS > 80", log).mask(), [False, True, True])
        self.assertEqual(rl.Expr('"Fuel: VE" < 50 or not rpm > 3550', log).mask(), [True, True, False])
        self.assertEqual(rl.Expr("bit(Engine, 1)", log).mask(), [False, True, False])
        self.assertEqual(rl.Expr("abs(TPS - 92) < 5 && RPM*2 >= 7000", log).mask(), [False, True, True])
        self.assertEqual(rl.Expr("d(RPM) > 1000", log).mask()[1], True)

    def test_never_evaluates_python(self):
        log = self.log()
        for bad in ("__import__('os')", "RPM.__class__", "open('x')", "RPM >", "1 +* 2"):
            with self.assertRaises(rl.LogError):
                rl.Expr(bad, log).mask()
        with self.assertRaises(rl.LogError) as cm:
            rl.Expr("RPMM > 1", log)
        self.assertIn("RPM", str(cm.exception))


class RateTests(Case):
    def test_rate_does_not_span_a_time_reset(self):
        log = rl.Log.__new__(rl.Log)
        log.time = [i * 0.05 for i in range(400)] * 2
        tps = [0.0] * 400 + [5.0 if i < 200 else 80.0 for i in range(400)]
        r = rl.rate(log, tps)
        self.assertGreater(max(r[595:605]), 100)  # the step at t=10 s after the reset is seen
        self.assertEqual(max(abs(v) for v in r[620:]), 0.0)  # and nothing after it while TPS is flat
        self.assertEqual(max(abs(v) for v in r[400:590]), 0.0)


class CommandTests(Case):
    def test_info_json(self):
        rows = [[k * 0.1, 0 if k < 5 else (300 if k < 8 else 900), 30, 1, 80, 1, 1, 0, 50, 30]
                for k in range(40)]
        rows += [[2.0 + k * 0.1, 900, 30, 1, 80, 1, 1, 0, 50, 30] for k in range(10)]  # reset
        rows[30][0] = 1.0
        p = self.file("i.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("info", p, "--json")
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertGreaterEqual(len(res["time_resets"]), 1)
        self.assertEqual(res["engine_starts"], 1)
        self.assertFalse(res["embedded_tune"])
        self.assertIn("idle", res["state_seconds"])

    def test_extract_tune(self):
        tune = MSQ.encode("latin-1")
        p = self.file("t.mlg", make_mlg(VE_FIELDS, ve_rows(3), info_block(tune)))
        out = self.dir / "t.msq"
        code, txt, err = self.run_cli("extract-tune", p)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.read_bytes(), tune)
        code, _, err = self.run_cli("extract-tune", p)
        self.assertEqual(code, 2)
        self.assertIn("exists", err)
        code, _, err = self.run_cli("extract-tune", p, "--out", p, "--force")
        self.assertEqual(code, 2)
        p2 = self.file("n.mlg", make_mlg(VE_FIELDS, ve_rows(3)))
        code, _, err = self.run_cli("extract-tune", p2)
        self.assertEqual(code, 2)
        self.assertIn("no embedded tune", err)

    def test_events(self):
        fields = [("Time", "sec", "U32", 0.001, 0.0), ("RPM", "RPM", "U16", 1.0, 0.0),
                  ("Trigger Error Counter", "", "U32", 1.0, 0.0), ("Fuel: Cut Code", "", "S08", 1.0, 0.0),
                  ("Warning: last", "", "U16", 1.0, 0.0), ("VBatt", "V", "U16", 0.001, 0.0),
                  ("Uptime", "sec", "U32", 1.0, 0.0)]
        rows = []
        for k in range(100):
            terr = 0 if k < 20 else (100 if k < 50 else 101)
            cut = 3 if 60 <= k < 65 else 0
            warn = 9003 if k >= 50 else 0
            vb = 9.0 if 70 <= k < 75 else 13.8
            up = 100 + k // 10 if k < 90 else 0
            rows.append([k * 0.05, 3000, terr, cut, warn, vb, up])
        p = self.file("e.mlg", make_mlg(fields, rows))
        code, out, _ = self.run_cli("events", p, "--json")
        self.assertEqual(code, 0)
        ev = json.loads(out)
        kinds = {e["kind"] for e in ev}
        for k in ("trigger-error", "fuel-cut", "warning", "voltage-dip", "reset"):
            self.assertIn(k, kinds)
        trig = [e["detail"] for e in ev if e["kind"] == "trigger-error"]
        self.assertTrue(any("noise-like" in d for d in trig))
        self.assertTrue(any("tooth count" in d for d in trig))
        self.assertTrue(any("RPM hard limit" in e["detail"] for e in ev if e["kind"] == "fuel-cut"))
        self.assertTrue(any("not enough crank teeth" in e["detail"] for e in ev if e["kind"] == "warning"))

    def test_stats_and_show(self):
        p = self.file("s.mlg", make_mlg(VE_FIELDS, ve_rows(100)))
        code, out, _ = self.run_cli("stats", p, "--where", "RPM > 1500", "-c", "RPM,MAP", "--json")
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertEqual(res["rows"], 100)
        self.assertAlmostEqual(res["channels"][0]["mean"], 2000)
        code, out, _ = self.run_cli("show", p, "--max-rows", "7")
        self.assertEqual(code, 0)
        self.assertIn("7 rows shown", out)
        code, _, err = self.run_cli("show", p, "-c", "nope")
        self.assertEqual(code, 2)

    def test_channels_flags(self):
        rows = [[k * 0.1, 2000, 60, 20, 90 if k != 5 else 0, 1, 1, 0, 60, 60] for k in range(20)]
        p = self.file("c.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("channels", p, "--json")
        res = {c["name"]: c for c in json.loads(out)}
        self.assertTrue(any("exact zeros" in f for f in res["CLT"]["flags"]))
        self.assertTrue(any("constant" in f for f in res["RPM"]["flags"]))


class VeTests(Case):
    def mlg(self, rows, msq=MSQ, fields=VE_FIELDS, name="v.mlg"):
        return self.file(name, make_mlg(fields, rows, info_block(msq.encode("latin-1"))))

    def cell(self, txt, r=1, c=1):
        return [x for x in json.loads(txt)["cells"] if (x["row"], x["col"]) == (r, c)][0]

    def no_target(self, rows):
        """Drop the "Fuel: target lambda" channel so ve must use the tune lambdaTable."""
        fields = [f for f in VE_FIELDS if f[0] != "Fuel: target lambda"]
        k = [f[0] for f in VE_FIELDS].index("Fuel: target lambda")
        return fields, [r[:k] + r[k + 1:] for r in rows]

    def test_target_from_lambda_table_lambda_and_afr_views(self):
        fields, rows = self.no_target(ve_rows(400, factor=1.0))
        lam_view = make_msq('<constant name="useLambdaOnInterface">"Lambda"</constant>\n'
                            + lambda_table("1.0", "20.0", "100.0"))
        code, txt, err = self.run_cli("ve", self.mlg(rows, lam_view, fields), "--json")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(self.cell(txt)["factor"], 1.0, places=3)
        # AFR view with E85 stoich: 14.7 in the table still means lambda 1.0
        afr_view = make_msq('<constant name="useLambdaOnInterface">"AFR"</constant>\n'
                            '<constant digits="1" name="stoichRatioPrimary" units=":1">9.8</constant>\n'
                            + lambda_table("14.7", "20.0", "100.0"))
        code, txt, err = self.run_cli("ve", self.mlg(rows, afr_view, fields, "w.mlg"), "--json")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(self.cell(txt)["factor"], 1.0, places=3)

    def test_knock_fuel_trim_is_an_added_fraction(self):
        # logged 0 = no knock trim; fuel uses 1 + it [fw: controllers/engine_cycle/knock_controller.cpp:131]
        fields = VE_FIELDS + [("Knock: Fuel trim when knock", "multiplier", "F32", 1.0, 0.0)]
        for kft, want in ((0.0, 1.0), (0.1, 1.1)):
            rows = [r + [kft] for r in ve_rows(400, factor=1.0)]
            code, txt, err = self.run_cli("ve", self.mlg(rows, MSQ, fields, "k%g.mlg" % kft), "--json")
            self.assertEqual(code, 0, err)
            self.assertAlmostEqual(self.cell(txt)["factor"], want, places=3)

    def test_blank_knock_fuel_trim_counts_as_none(self):
        fields = VE_FIELDS + [("Knock: Fuel trim when knock", "multiplier", "F32", 1.0, 0.0)]
        rows = [r + [float("nan") if k % 50 == 0 else 0.0] for k, r in enumerate(ve_rows(400, factor=1.1))]
        code, txt, err = self.run_cli("ve", self.mlg(rows, MSQ, fields, "kn.mlg"), "--json")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(self.cell(txt)["factor"], 1.1, places=3)

    def test_imperial_tune_converts_map_to_psi(self):
        # 60 kPa = 8.70 psi; bins 4.35 / 8.70 / 14.5 psi, so the data must land in row 1
        imp = make_msq('<constant name="useMetricOnInterface">"Imperial"</constant>\n'
                       + lambda_table("1.0", "2.9", "14.5"),
                       ve_load_units="{bitStringValue(veLoadUnitLabels, veLoadUnitIdx)}")
        imp = imp.replace(" 30.0\n 60.0\n 100.0\n", " 4.35\n 8.70\n 14.5\n")
        imp = imp.replace('<constant name="useMetricOnInterface">"Imperial"</constant>\n'
                          '<constant cols="2"', '<constant name="useMetricOnInterface">"Imperial"</constant>\n'
                          '<constant name="useLambdaOnInterface">"Lambda"</constant>\n<constant cols="2"')
        code, txt, err = self.run_cli("ve", self.mlg(ve_rows(400, factor=1.06), imp), "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(txt)
        self.assertIn("psi", res["axis"])
        self.assertAlmostEqual(self.cell(txt)["weight"], 395, delta=1)
        self.assertLess(sum(c["weight"] for c in res["cells"] if c["row"] == 2), 1)
        # lambdaTable lookup on a psi axis: no target channel, still on target lambda 1.0
        fields, rows = self.no_target(ve_rows(400, factor=1.0))
        code, txt, err = self.run_cli("ve", self.mlg(rows, imp, fields, "x.mlg"), "--json")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(self.cell(txt)["factor"], 1.0, places=3)

    def idle_fields_rows(self):
        fields = VE_FIELDS + [("Idle: idling", "", "U08", 1.0, 0.0)]
        rows = []
        for k, r in enumerate(ve_rows(400, factor=1.06)):
            idle = 1 if k < 200 else 0
            rows.append(r[:3] + [0.0 if idle else 20.0] + r[4:] + [idle])
        return fields, rows

    IDLE_MSQ = make_msq("""<constant name="useSeparateVeForIdle">"enabled"</constant>
<constant digits="0" name="idlePidDeactivationTpsThreshold" units="%">5.0</constant>
<constant name="idleVeOverrideMode">"None"</constant>
<constant cols="1" digits="0" name="idleVeLoadBins" rows="2" units="load"> 30.0 100.0 </constant>
<constant cols="1" digits="0" name="idleVeRpmBins" rows="2" units="RPM"> 1000.0 3000.0 </constant>
<constant cols="2" digits="1" name="idleVeTable" rows="2" units="%"> 60.0 60.0 60.0 60.0 </constant>
""")

    def test_separate_idle_ve_enabled_label(self):
        fields, rows = self.idle_fields_rows()
        p = self.mlg(rows, self.IDLE_MSQ, fields)
        code, txt, err = self.run_cli("ve", p, "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(txt)
        self.assertAlmostEqual(res["rejected"].get("idling (separate idle VE)"), 200, delta=6)
        code, txt, err = self.run_cli("ve", p, "--json", "--table", "idleVeTable")
        self.assertEqual(code, 0, err)
        res = json.loads(txt)
        self.assertAlmostEqual(res["rows_used"], 196, delta=6)  # idle rows minus the TPS step
        self.assertGreater(res["rejected"]["not pure idle (idling flag off or throttle above half the idle threshold)"], 150)
        # older tunes say "true"
        old = self.IDLE_MSQ.replace('"enabled"', '"true"')
        code, txt, _ = self.run_cli("ve", self.mlg(rows, old, fields, "o.mlg"), "--json")
        self.assertAlmostEqual(json.loads(txt)["rejected"].get("idling (separate idle VE)"), 200, delta=6)

    def test_imperial_idle_ve_axis_stays_in_kpa(self):
        # idleVeLoadBins have a fixed scale of 1, so on an Imperial Speed Density tune the
        # 60 kPa idle samples must land on the 60 row, not be converted to 8.7 psi
        fields, rows = self.idle_fields_rows()
        imp = self.IDLE_MSQ.replace(" 30.0 100.0 ", " 30.0 60.0 ").replace(
            '<constant name="useSeparateVeForIdle">',
            '<constant name="useMetricOnInterface">"Imperial"</constant>\n'
            '<constant name="useSeparateVeForIdle">', 1)
        code, txt, err = self.run_cli("ve", self.mlg(rows, imp, fields, "i.mlg"),
                                      "--json", "--table", "idleVeTable")
        self.assertEqual(code, 0, err)
        cells = json.loads(txt)["cells"]
        self.assertGreater(sum(c["weight"] for c in cells if c["row"] == 1), 150)
        self.assertLess(sum(c["weight"] for c in cells if c["row"] == 0), 1)

    def test_trims_without_units_are_percent(self):
        msl = "Time\tSTFT: Bank 1\n0\t0.77\n0.1\t1.2\n0.2\t-0.5\n"
        log = rl.read_log(self.file("t.msl", msl))
        self.assertAlmostEqual(rl.trim_mult(log, "stft1")[0], 1.0077)
        msl = "Time\tSTFT: Bank 1\nsec\tratio\n0\t0.98\n"
        log = rl.read_log(self.file("u.msl", msl))
        self.assertAlmostEqual(rl.trim_mult(log, "stft1")[0], 0.98)

    def test_out_refuses_to_overwrite(self):
        p = self.mlg(ve_rows(400, factor=1.06))
        out = self.dir / "chg.json"
        out.write_text("keep")
        code, _, err = self.run_cli("ve", p, "--out", str(out))
        self.assertEqual(code, 2)
        self.assertEqual(out.read_text(), "keep")
        code, _, err = self.run_cli("ve", p, "--out", str(out), "--force")
        self.assertEqual(code, 0, err)
        self.assertIn("veTable", out.read_text())
        code, _, err = self.run_cli("ve", p, "--out", p, "--force")
        self.assertEqual(code, 2)

    def test_missing_ve_channel_warns_loudly(self):
        fields = [f for f in VE_FIELDS if f[0] != "Fuel: VE"]
        rows = [r[:8] + r[9:] for r in ve_rows(400, factor=1.06)]
        code, txt, err = self.run_cli("ve", self.mlg(rows, MSQ, fields))
        self.assertEqual(code, 0, err)
        self.assertIn('WARNING: the log has no "Fuel: VE" channel', txt)

    def test_lean_cell_gets_more_ve_and_changes_file(self):
        p = self.mlg(ve_rows(400, factor=1.06))
        out = self.dir / "chg.json"
        code, txt, err = self.run_cli("ve", p, "--out", str(out))
        self.assertEqual(code, 0, err)
        doc = json.loads(out.read_text())
        cells = doc["changes"][0]["cells"]
        self.assertEqual(doc["changes"][0]["name"], "veTable")
        self.assertEqual(len(cells), 1)
        self.assertEqual((cells[0]["row"], cells[0]["col"]), (1, 1))
        self.assertAlmostEqual(cells[0]["value"], 63.6, places=1)

    def test_stft_is_backed_out(self):
        # lambda on target only because STFT adds 5 %: the VE is 5 % short
        p = self.mlg(ve_rows(400, factor=1.05, stft=5.0))
        code, txt, err = self.run_cli("ve", p, "--json")
        self.assertEqual(code, 0, err)
        cell = [c for c in json.loads(txt)["cells"] if (c["row"], c["col"]) == (1, 1)][0]
        self.assertAlmostEqual(cell["factor"], 1.05, places=3)
        self.assertAlmostEqual(cell["new"], 63.0, places=1)

    def test_change_is_clamped_and_small_data_refused(self):
        p = self.mlg(ve_rows(400, factor=1.30))
        code, txt, _ = self.run_cli("ve", p, "--json", "--max-change", "10")
        cell = [c for c in json.loads(txt)["cells"] if (c["row"], c["col"]) == (1, 1)][0]
        self.assertAlmostEqual(cell["new"], 66.0, places=1)
        self.assertIn("clamped", cell["status"])
        p = self.mlg(ve_rows(10, factor=1.30))
        code, txt, _ = self.run_cli("ve", p, "--json")
        cell = [c for c in json.loads(txt)["cells"] if (c["row"], c["col"]) == (1, 1)][0]
        self.assertEqual(cell["status"], "too little data")
        self.assertNotIn("new", cell)

    def test_cold_and_transient_rows_rejected(self):
        rows = ve_rows(200)
        for r in rows[:100]:
            r[4] = 40.0  # cold
        code, txt, _ = self.run_cli("ve", self.mlg(rows), "--json")
        res = json.loads(txt)
        self.assertEqual(res["rejected"].get("CLT below 70"), 100)
        # the last 0.1 s has no delayed lambda sample
        self.assertEqual(res["rows_used"], 95)

    def test_wrong_tune_is_detected(self):
        rows = ve_rows(200)
        for r in rows:
            r[8] = 75.0  # logged VE does not match the tune lookup (60)
        code, txt, _ = self.run_cli("ve", self.mlg(rows), "--json")
        res = json.loads(txt)
        self.assertEqual(res["rows_used"], 0)
        self.assertTrue(any("wrong tune" in n for n in res["notes"]))

    def test_lambda_delay(self):
        rows = ve_rows(400, factor=1.0)
        for k, r in enumerate(rows):
            if k >= 200:
                r[5] = 1.10  # lean only from 4.00 s on
        code, txt, _ = self.run_cli("ve", self.mlg(rows), "--json", "--to", "3.95", "--lambda-delay", "0")
        f0 = [c for c in json.loads(txt)["cells"] if (c["row"], c["col"]) == (1, 1)][0]["factor"]
        code, txt, _ = self.run_cli("ve", self.mlg(rows), "--json", "--to", "3.95", "--lambda-delay", "0.5")
        f1 = [c for c in json.loads(txt)["cells"] if (c["row"], c["col"]) == (1, 1)][0]["factor"]
        self.assertAlmostEqual(f0, 1.0, places=3)
        self.assertGreater(f1, 1.005)

    def test_bank0_without_bank1_lambda_is_a_clean_error(self):
        fields = [("Lambda 2",) + f[1:] if f[0] == "Lambda" else f for f in VE_FIELDS]
        code, _, err = self.run_cli("ve", self.mlg(ve_rows(100), fields=fields), "--bank", "0")
        self.assertEqual(code, 2)
        self.assertIn("no Lambda/AFR channel", err)

    def test_transient_filter_survives_time_reset(self):
        """A second file appended after the first (time restarts at 0) must still have
        its RPM sweep rejected as transient."""
        def run(reset):
            rows = ve_rows(800)
            for k, r in enumerate(rows[400:]):
                r[0] = (k if reset else 400 + k) * 0.02
                r[1] = 2000 + 60 * k  # 3000 rpm/s sweep
            return json.loads(self.run_cli("ve", self.mlg(rows), "--json")[1])
        for res in (run(False), run(True)):
            self.assertGreaterEqual(res["rejected"].get("transient: RPM changing", 0), 395)

    def test_settle_window_does_not_span_a_time_reset(self):
        """A transient just before a time reset must not mark the whole next segment as settling."""
        def run(reset):
            rows = ve_rows(800)
            rows[399][1] = 2600  # RPM blip on the last row of the first segment
            for k, r in enumerate(rows[400:]):
                r[0] = (k if reset else 410 + k) * 0.02
            return json.loads(self.run_cli("ve", self.mlg(rows), "--json")[1])
        steady, reset = run(False), run(True)
        self.assertLess(reset["rejected"].get("settling (< 0.5 s after transient)", 0), 50)
        self.assertGreaterEqual(reset["rows_used"], steady["rows_used"] - 30)

    def test_stuck_lambda_refused(self):
        rows = ve_rows(100, noise=0.0)
        code, _, err = self.run_cli("ve", self.mlg(rows))
        self.assertEqual(code, 2)
        self.assertIn("never moves", err)


class TrackTipinTests(Case):
    def test_idle_and_tipin(self):
        fields = [("Time", "sec", "U32", 0.001, 0.0), ("RPM", "RPM", "U16", 1.0, 0.0),
                  ("TPS", "%", "S16", 0.01, 0.0), ("Idle: Target RPM", "", "U16", 1.0, 0.0),
                  ("Idle: idling", "", "U08", 1.0, 0.0), ("Lambda", "", "U16", 1e-4, 0.0),
                  ("Fuel: target lambda", "", "F32", 1.0, 0.0)]
        rows = []
        for k in range(300):
            t = k * 0.02
            tps = 0.0 if t < 4 else min(60.0, (t - 4) * 600)
            idle = 1 if t < 4 else 0
            rpm = 850 + (40 if (k // 25) % 2 else -40) if t < 4 else 2000
            lam = 1.0 if not (4.05 < t < 4.4) else 1.15
            rows.append([t, rpm, tps, 850, idle, lam, 1.0])
        p = self.file("ti.mlg", make_mlg(fields, rows))
        code, out, err = self.run_cli("track", "idle", p, "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertGreater(res["oscillation_hz"], 0.3)
        self.assertAlmostEqual(res["mae"], 40, delta=1)
        code, out, err = self.run_cli("tipin", p, "--json")
        self.assertEqual(code, 0, err)
        ev = json.loads(out)
        self.assertEqual(len(ev), 1)
        self.assertTrue(ev[0]["verdict"].startswith("lean spike"))


class MatchAndSaturationTests(Case):
    def tune_file(self, extra=""):
        msq = make_msq('<constant name="useLambdaOnInterface">"Lambda"</constant>\n'
                       + lambda_table("1.0", "20.0", "100.0") + extra)
        return self.file("t.msq", msq)

    def test_match_and_mismatch(self):
        p = self.file("m.mlg", make_mlg(VE_FIELDS, ve_rows(200, factor=1.0)))
        code, out, err = self.run_cli("match", p, "--tune", self.tune_file(), "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertEqual(res["verdict"], "match")
        checks = {e["check"]: e["verdict"] for e in res["evidence"]}
        self.assertEqual(checks["VE"], "match")
        self.assertEqual(checks["target lambda"], "match")
        rows = ve_rows(200, factor=1.0)
        for r in rows:
            r[8] = 75.0  # VE from another tune
        p = self.file("n.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("match", p, "--tune", self.tune_file(), "--json")
        res = json.loads(out)
        self.assertEqual(res["verdict"], "mismatch")
        # without a cut-code channel a limit cannot be judged
        bc_tune = self.tune_file('<constant name="boostCutPressure" units="kPa">200.0</constant>\n')
        p = self.file("o.mlg", make_mlg(VE_FIELDS, [r[:2] + [250.0] + r[3:] for r in ve_rows(200)]))
        code, out, _ = self.run_cli("match", p, "--tune", bc_tune, "--json")
        ev = {e["check"]: e["verdict"] for e in json.loads(out)["evidence"]}
        self.assertEqual(ev["boostCutPressure"], "unknown")
        # with the channel, a limit acting differently is supporting evidence only
        fields = VE_FIELDS + [("Fuel: Cut Code", "", "U08", 1.0, 0.0)]
        p = self.file("o2.mlg", make_mlg(fields, [r[:2] + [250.0] + r[3:] + [0] for r in ve_rows(200, factor=1.0)]))
        code, out, _ = self.run_cli("match", p, "--tune", bc_tune, "--json")
        res = json.loads(out)
        ev = {e["check"]: e["verdict"] for e in res["evidence"]}
        self.assertEqual(ev["boostCutPressure"], "mismatch")
        self.assertNotEqual(res["verdict"], "mismatch")  # VE/target lambda decide
        self.assertIn("boostCutPressure", res["note"])

    def test_match_partial_and_changed(self):
        rows = ve_rows(200, factor=1.0)
        for k, r in enumerate(rows):
            if k % 2:
                r[8] = 75.0  # half the VE rows disagree
        p = self.file("h.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("match", p, "--tune", self.tune_file(), "--json")
        res = json.loads(out)
        self.assertEqual({e["check"]: e["verdict"] for e in res["evidence"]}["VE"], "partial")
        self.assertEqual(res["verdict"], "cannot tell")
        # embedded tune with one VE cell edited since: same car, tune changed
        tune = self.tune_file()
        emb = Path(tune).read_bytes().replace(b" 60.0 60.0 60.0", b" 60.0 61.0 60.0")
        p = self.file("e.mlg", make_mlg(VE_FIELDS, ve_rows(200, factor=1.0), info_block(emb)))
        code, out, _ = self.run_cli("match", p, "--tune", tune, "--json")
        res = json.loads(out)
        ev = {e["check"]: e for e in res["evidence"]}
        self.assertEqual(ev["embedded tune veTable"]["verdict"], "changed")
        self.assertIn("1 of 9 cells", ev["embedded tune veTable"]["detail"])
        self.assertEqual(res["verdict"], "match")

    def pull(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            rpm = 3000 + 300 * t
            mp = min(250.0, 100 + 60 * t)
            lam = 0.80 if mp < 250 else 0.80 + 0.05 * (t - 2.5)
            rows.append([t, rpm, mp, 100.0, 90.0, lam, 0.8, 0.0, 100.0, mp])
        return rows

    def test_map_saturated_with_and_without_tune(self):
        p = self.file("s.mlg", make_mlg(VE_FIELDS, self.pull()))
        code, out, err = self.run_cli("events", p, "--json", "--kind", "map-saturated")
        self.assertEqual(code, 0, err)
        ev = json.loads(out)
        self.assertEqual(len(ev), 1)
        self.assertIn("[assumed]", ev[0]["detail"])
        tune = self.tune_file('<constant name="map_sensor_type">"MPX4250"</constant>\n'
                              '<constant name="boostCutPressure" units="kPa">300.0</constant>\n')
        code, out, err = self.run_cli("events", p, "--json", "--kind", "map-saturated", "--tune", tune)
        ev = json.loads(out)
        self.assertEqual(len(ev), 1)
        self.assertIn("MPX4250", ev[0]["detail"])
        self.assertIn("can never trigger", ev[0]["detail"])

    def test_plateau_slightly_above_estimated_ceiling(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            mp = min(251.0, 100 + 150 * t)  # sensor flattens a little above the 4.8 V estimate (245)
            lam = 0.80 if mp < 251 else 0.80 + 0.05 * (t - 1.0)
            rows.append([t, 3000 + 300 * t, mp, 100.0, 90.0, lam, 0.8, 0.0, 100.0, mp])
        p = self.file("s2.mlg", make_mlg(VE_FIELDS, rows))
        tune = self.tune_file('<constant name="map_sensor_type">"MPX4250"</constant>\n')
        code, out, err = self.run_cli("events", p, "--json", "--kind", "map-saturated", "--tune", tune)
        ev = json.loads(out)
        self.assertEqual(len(ev), 1, err)
        self.assertIn("above baro", ev[0]["detail"])

    def test_na_wot_plateau_without_tune_is_not_saturation(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            rows.append([t, 3000 + 300 * t, 98.0, 100.0, 90.0, 0.85, 0.85, 0.0, 100.0, 98.0])
        p = self.file("na.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "map-saturated")
        self.assertEqual(json.loads(out), [])

    def test_lambda_pinned(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            lam = 0.95 + 0.01 * (k % 3) if t < 3 else 0.65  # pinned at the rich end
            rows.append([t, 2000 + 400 * t, 60.0, 20.0, 90.0, lam, 1.0, 0.0, 60.0, 60.0])
        p = self.file("lp.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "lambda-pinned")
        ev = json.loads(out)
        self.assertEqual(len(ev), 1)
        self.assertGreater(ev[0]["dur"], 2.5)

    def test_lambda_pinned_not_on_overrun_and_warn_without_cut(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            lam = 0.95 + 0.01 * (k % 3) if t < 3 else 1.6  # lean-pinned while closed throttle
            rows.append([t, 4000 - 400 * t, 30.0, 2.0, 90.0, lam, 1.0, 0.0, 30.0, 30.0])
        p = self.file("ov.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "lambda-pinned")
        self.assertEqual(json.loads(out), [])
        rows = []
        for k in range(300):
            t = k * 0.02
            lam = 0.95 + 0.01 * (k % 3) if t < 3 else 0.65
            rows.append([t, 2000 + 400 * t, 60.0, 20.0, 90.0, lam, 1.0, 0.0, 60.0, 60.0])
        p = self.file("lw.mlg", make_mlg(VE_FIELDS, rows))
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "lambda-pinned")
        ev = json.loads(out)
        self.assertEqual(ev[0]["sev"], "warn")

    def test_na_wot_at_baro_with_tune_is_not_saturation(self):
        rows = []
        for k in range(300):
            t = k * 0.02
            rows.append([t, 3000 + 300 * t, 100.0, 100.0, 90.0, 0.88, 0.88, 0.0, 100.0, 100.0])
        p = self.file("na2.mlg", make_mlg(VE_FIELDS, rows))
        tune = self.tune_file('<constant name="map_sensor_type">"GM 1 Bar"</constant>\n')
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "map-saturated", "--tune", tune)
        self.assertEqual(json.loads(out), [])

    def test_extract_tune_message_on_stderr(self):
        p = self.file("x.mlg", make_mlg(VE_FIELDS, ve_rows(3), info_block(MSQ.encode("latin-1"))))
        code, txt, err = self.run_cli("extract-tune", p)
        self.assertEqual(code, 0)
        self.assertEqual(txt, "")
        self.assertIn("wrote", err)

    def test_rpm_single_step_is_named(self):
        fields = [("Time", "sec", "U32", 0.001, 0.0), ("RPM", "RPM", "U16", 1.0, 0.0)]
        rows = [[k * 0.01, 3600 if k < 50 else 2800] for k in range(100)]
        rows += [[1.0 + k * 0.01, 3000 if k % 40 != 20 else 3600] for k in range(100)]
        p = self.file("r.mlg", make_mlg(fields, rows))
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "rpm-spike")
        det = [e["detail"] for e in json.loads(out)]
        self.assertTrue(any("single step" in d for d in det))
        self.assertTrue(any("spike that returns" in d for d in det))



class TimeResetTests(Case):
    """Log time going back (ECU reboot or appended file) must not break windowed searches."""

    def reset_csv(self, name, first, second, header="Time,RPM,TPS,MAP,Lambda,Fuel: target lambda"):
        rows = [header] + [first(k) for k in range(10000)] + [second(k) for k in range(2000)]
        return self.file(name, "\n".join(rows) + "\n")

    def test_tipin_after_reset(self):
        def second(k):
            tps = 5 + min(max(k - 1000, 0), 5) * 10
            return f"{k * 0.01:.2f},2000,{tps},{90 if tps > 5 else 50},1.0,1.0"
        p = self.reset_csv("tip.csv", lambda k: f"{k * 0.01:.2f},2000,5,50,1.0,1.0", second)
        code, out, err = self.run_cli("tipin", p, "--json")
        self.assertEqual(code, 0, err)
        ev = json.loads(out)
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["map_to"], 90)

    def test_events_either_side_of_reset_are_kept(self):
        p = self.reset_csv(
            "k.csv",
            lambda k: f"{k * 0.01:.2f},3000,{3 if 5000 <= k < 5100 else 0}",
            lambda k: f"{k * 0.01:.2f},3000,{4 if 1000 <= k < 1100 else 0}",
            header="Time,RPM,Knock: Retard")
        code, out, _ = self.run_cli("events", p, "--json", "--kind", "knock-retard")
        self.assertEqual(sorted(round(e["t"]) for e in json.loads(out)), [10, 50])

    def test_track_lambda_delay_stays_in_segment(self):
        p = self.reset_csv("l.csv", lambda k: f"{k * 0.01:.2f},3000,20,60,0.9,0.9",
                           lambda k: f"{k * 0.01:.2f},3000,20,60,1.0,1.0")
        code, out, _ = self.run_cli("track", "lambda", p)
        self.assertEqual(code, 0)
        self.assertIn("within ±0.02 lambda [assumed deadband]: 100%", out)

    def idle_reset_csv(self):
        rows = ["Time,RPM,TPS"] + [f"{100 + k * 0.1:.1f},900,0" for k in range(200)]
        rows += [f"{k * 0.1:.1f},900,0" for k in range(100)]
        return self.file("idle.csv", "\n".join(rows) + "\n")

    def test_info_durations_are_per_segment(self):
        code, out, err = self.run_cli("info", self.idle_reset_csv(), "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertAlmostEqual(res["duration_s"], 30.0, places=6)
        self.assertAlmostEqual(res["state_seconds"]["idle"], 30.0, places=6)
        self.assertEqual(sorted(round(s[2], 6) for s in res["segments"]), [10.0, 20.0])

    def test_show_every_continues_after_reset(self):
        code, out, err = self.run_cli("show", self.idle_reset_csv(), "-c", "rpm", "--every", "2")
        self.assertEqual(code, 0, err)
        self.assertIn("15 rows shown", out)


if __name__ == "__main__":
    unittest.main()
