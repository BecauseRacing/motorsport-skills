"""Tests for emupro_log.py on synthetic CSV exports, a synthetic client folder and a synthetic project.

Nothing here comes from vendor files: ids, names and option texts are made up in the layout the
reader expects (see emupro_defs.py). The CSV dialects are guesses too, which is the point: the
reader must report what it detected.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-pro/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_log as tool  # noqa: E402
import emupro_project  # noqa: E402
from test_emupro_defs import MANIFEST, basemap_bytes, build_client, run_tool, zip_project  # noqa: E402

DEFINITION = """<?xml version="1.0" encoding="utf-8"?>
<project>
  <family value="261" />
  <help value="261" />
  <configuration>
    <scope name="Engine" id="engine">
      <channel name="State" id="state" type="eRun" freq="10"/>
      <channel name="RPM" id="rpm" type="u16" unit="rpm" freq="50">
        <channel name="Rate" id="rpmRate" type="s16" unit="rpm/s" freq="25"/>
      </channel>
      <channel name="Efficiency load" id="efficiencyLoad" type="u16" divider="10" unit="%" freq="25">
        <channel name="Rate" id="efficiencyLoadRate" type="s16" divider="10" unit="%/s" freq="25"/>
      </channel>
      <variable name="Load type" id="efficiencyLoadType" type="eLoad" default="0"/>
      <channel name="Cut" id="cylinderCut" type="u8" unit="%" freq="10"/>
      <channel name="Cut source" id="cylinderCutSource" type="eCylindersCutSource" freq="10"/>
      <scope name="Volumetric efficiency" id="volumetricEff">
        <channel name="Average" id="^" type="u16" divider="10" unit="%" freq="25"/>
        <channel name="Bank 1" id="bank1" type="u16" divider="10" unit="%" freq="25"/>
        <variable name="Bank 2 mode" id="bank2Mode" type="eBankMode" default="0"/>
        <table name="Base" id="base" type="u12" divider="10" unit="%" min="0" max="2000"
               xBins="engine/efficiencyLoad" yBins="engine/rpm"/>
      </scope>
    </scope>
    <scope name="Fuel" id="fuel">
      <channel name="Fuel cut source" id="cutSource" type="eFuelCutSource" freq="10"/>
      <scope name="Lambda target" id="lambdaTarget">
        <channel name="Value" id="^" type="u16" divider="1000" unit="λ" freq="25"/>
        <table name="Base" id="base" type="u12" divider="1000" unit="λ" min="500" max="2000"
               xBins="engine/efficiencyLoad" yBins="engine/rpm"/>
      </scope>
      <scope name="Short term trim" id="shortTermTrim">
        <variable name="Enable" id="enable" type="bool" default="0"/>
        <variable name="RPM rate max" id="engRpmRateMax" type="u16" unit="rpm/s" default="2000"/>
        <variable name="Load rate max" id="engLoadRateMax" type="u16" unit="%/s" default="200"/>
        <variable name="Recovery" id="recoveryDelay" type="u8" divider="10" unit="s" default="10"/>
        <channel name="Correction $" id="correction$" type="s16" divider="10" unit="%" count="2" freq="10"/>
        <channel name="Trim state $" id="state$" type="eTrimState" count="2" freq="10"/>
        <channel name="Delayed target" id="lambdaTarget" type="u16" divider="1000" unit="λ" freq="10"/>
      </scope>
      <scope name="Rail 1" id="rail1"><channel name="Duty" id="injDutyCycleAvg" type="u16" divider="10" unit="%"
        freq="10"/></scope>
      <scope name="Film" id="film"><channel name="Film state" id="state" type="eFilm" freq="10"/></scope>
      <scope name="Corrections" id="corrections">
        <channel name="Correction source" id="source" type="eFuelCorr" freq="10"/>
      </scope>
    </scope>
    <scope name="Trigger" id="trigger">
      <channel name="Sync state" id="syncState" type="eSyncState" freq="10"/>
      <channel name="Sync lost count" id="syncLostCount" type="u8" freq="10"/>
    </scope>
    <scope name="Sensors" id="sensors">
      <variable name="Manifold pressure" id="map" type="ePress"/>
      <variable name="Coolant temperature" id="clt" type="eTemp"/>
      <variable name="Lambda $" id="lambda" type="eLam" count="2"/>
    </scope>
  </configuration>
  <structures>
    <struct name="ePress">
      <channel name="Value" id="^" type="u16" divider="10" unit="kPa"/>
      <variable name="Fail-safe" id="failSafe" type="u16" divider="10" unit="kPa" default="1000"/>
      <table name="Calibration" id="calibration" type="u16" divider="10" unit="kPa"/>
    </struct>
    <struct name="eTemp">
      <channel name="Value" id="^" type="s16" divider="10" unit="C"/>
      <variable name="Fail-safe" id="failSafe" type="s16" divider="10" unit="C" default="200"/>
    </struct>
    <struct name="eLam">
      <channel name="Value" id="^" type="u16" divider="1000" unit="λ"/>
      <channel name="Diagnostics" id="diagnostics" type="eLamDiag"/>
      <variable name="Source" id="source" type="eLamSrc" default="0"/>
      <variable name="Fail-safe" id="failSafe" type="u16" divider="1000" default="990"/>
    </struct>
  </structures>
  <paramlists>
    <paramlist name="eRun"><item value="0" name="Stopped"/><item value="1" name="Cranking"/>
      <item value="2" name="Running"/></paramlist>
    <paramlist name="eLoad"><item value="0" name="Pressure based"/><item value="3" name="Air mass / Test"/></paramlist>
    <paramlist name="eCylindersCutSource"><item value="0" name="None"/><item value="9" name="Limiter"/></paramlist>
    <paramlist name="eBankMode"><item value="0" name="Disabled"/><item value="1" name="Bank 2 base"/>
      <item value="2" name="Bank 2 correction"/></paramlist>
    <paramlist name="eFuelCutSource" bitfield="1"><item value="0" name="Start"/><item value="1" name="Coast"/>
      <item value="2" name="Hard limit"/></paramlist>
    <paramlist name="eTrimState"><item value="-2" name="Blocked: test"/><item value="-1" name="Suspended: test"/>
      <item value="0" name="Disabled"/><item value="1" name="No trim"/>
      <item value="2" name="Positive trim"/><item value="4" name="Maximum trim"/></paramlist>
    <paramlist name="eFilm"><item value="0" name="Disabled"/><item value="1" name="Adding"/></paramlist>
    <paramlist name="eFuelCorr" bitfield="1"><item value="3" name="Warm"/><item value="5" name="Short term trim"/>
      <item value="7" name="Injection too long"/>
      <item value="6" name="Long term trim"/></paramlist>
    <paramlist name="eSyncState"><item value="0" name="Lost"/><item value="3" name="Looking"/>
      <item value="5" name="Synced"/>
    </paramlist>
    <paramlist name="eLamDiag"><item value="-1" name="Error: test"/><item value="1" name="Not ready"/>
      <item value="2" name="OK"/></paramlist>
    <paramlist name="eLamSrc"><item value="0" name="None"/><item value="41" name="External"/></paramlist>
  </paramlists>
</project>
"""

UNITS = """<?xml version="1.0" encoding="utf-8"?>
<units>
  <quantity name="Pressure">
    <unit name="kPa" exponent="3" default="1"/>
    <unit name="bar" exponent="5"/>
    <unit name="psi" exponent="0" multiplier="6895"/>
  </quantity>
  <quantity name="Temperature">
    <unit name="C" exponent="0" multiplier="180" default="1"/>
    <unit name="F" exponent="0" multiplier="100" offset="3200"/>
  </quantity>
</units>
"""

LOADS = [20, 40, 60, 80, 100]
RPMS = [1000, 2000, 3000, 4000, 5000]
VE = [[400 + 30 * r + 20 * c for c in range(5)] for r in range(5)]          # raw, /10
TARGET = [[950 - 20 * c for c in range(5)] for r in range(5)]                # raw, /1000


def project_xml(target=TARGET, stt_enable=0) -> str:
    def data(grid):
        return " ".join(str(v) for row in grid for v in row)
    loads = " ".join(str(v * 10) for v in LOADS)
    rpms = " ".join(str(v) for v in RPMS)
    channels = "".join(f'<channel id="{c}" base="{b}" custom="{b}"/>' for c, b in (
        ("state", 10), ("rpm", 50), ("rpmRate", 25), ("efficiencyLoad", 25), ("efficiencyLoadRate", 25),
        ("cylinderCut", 10), ("cylinderCutSource", 10)))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<project version="0.261.5" family="0.261" clientVersion="0.261.5" platform="EMUPRO" variant="16">
  <scopes>
    <scope id="engine">
      <variable id="efficiencyLoadType" value="0" type="eLoad"/>
      <variable id="volumetricEff" type="x">
        <variable id="bank2Mode" value="0" type="eBankMode"/>
        <table id="base" type="u12">
          <x size="5" signed="0" channel="engine/efficiencyLoad" data="{loads}"/>
          <y size="5" signed="0" channel="engine/rpm" data="{rpms}"/>
          <v data="{data(VE)}"/>
        </table>
        <channel id="^" base="25" custom="25"/>
      </variable>
      {channels}
    </scope>
    <scope id="fuel">
      <variable id="lambdaTarget" type="x">
        <table id="base" type="u12">
          <x size="5" signed="0" channel="engine/efficiencyLoad" data="{loads}"/>
          <y size="5" signed="0" channel="engine/rpm" data="{rpms}"/>
          <v data="{data(target)}"/>
        </table>
        <channel id="base" base="25" custom="25"/>
      </variable>
      <variable id="shortTermTrim" type="x">
        <variable id="enable" value="{stt_enable}" type="bool"/>
        <variable id="engRpmRateMax" value="2000" type="u16"/>
        <variable id="engLoadRateMax" value="200" type="u16"/>
        <variable id="recoveryDelay" value="5" type="u8"/>
        <channel id="lambdaTarget" base="10" custom="10"/>
      </variable>
      <channel id="cutSource" base="10" custom="10"/>
    </scope>
    <scope id="trigger">
      <channel id="syncState" base="10" custom="10"/>
      <channel id="syncLostCount" base="10" custom="10"/>
    </scope>
    <scope id="sensors">
      <variable id="map" type="ePress">
        <variable id="failSafe" value="1000" type="u16"/>
        <table id="calibration" type="u16">
          <x size="2" signed="0" channel="sensors/map/voltage" data="0 4095"/>
          <v data="100 2500"/>
        </table>
        <channel id="^" base="50" custom="50"/>
      </variable>
      <variable id="clt" type="eTemp">
        <variable id="failSafe" value="200" type="s16"/>
        <channel id="^" base="5" custom="5"/>
      </variable>
      <arrayVariable id="lambda" type="eLam">
        <item><variable id="source" value="41" type="eLamSrc"/><variable id="failSafe" value="990" type="u16"/>
          <channel id="^" base="25" custom="25"/><channel id="diagnostics" base="5" custom="5"/></item>
        <item><variable id="source" value="0" type="eLamSrc"/><variable id="failSafe" value="990" type="u16"/>
          <channel id="^" base="" custom=""/></item>
      </arrayVariable>
    </scope>
  </scopes>
</project>
"""


def interp(grid, load, rpm):
    def w(axis, v):
        if v <= axis[0]:
            return [(0, 1.0)]
        if v >= axis[-1]:
            return [(len(axis) - 1, 1.0)]
        k = max(i for i in range(len(axis)) if axis[i] <= v)
        f = (v - axis[k]) / (axis[k + 1] - axis[k])
        return [(k, 1 - f), (k + 1, f)]
    return sum(a * b * grid[r][c] for r, a in w(RPMS, rpm) for c, b in w(LOADS, load))


COLUMNS = [  # id, key, unit, display name
    ("engine/state", "state", "", "Engine / State"), ("engine/rpm", "rpm", "rpm", "RPM"),
    ("engine/rpmRate", "rpmrate", "rpm/s", "RPM / Rate"),
    ("engine/efficiencyLoad", "load", "%", "Efficiency load"),
    ("engine/efficiencyLoadRate", "loadrate", "%/s", "Efficiency load / Rate"),
    ("sensors/map", "map", "kPa", "Manifold pressure"), ("sensors/clt", "clt", "C", "Coolant temperature"),
    ("sensors/lambda1", "lam", "λ", "Lambda 1"), ("sensors/lambda1/diagnostics", "diag", "", "Lambda 1 / Diagnostics"),
    ("fuel/shortTermTrim/lambdaTarget", "tgt", "λ", "Delayed target"),
    ("fuel/lambdaTarget/base", "tgt", "λ", "Lambda target / Base"),
    ("engine/volumetricEff", "ve", "%", "Volumetric efficiency / Average"),
    ("fuel/film/state", "film", "", "Film state"), ("engine/cylinderCut", "cut", "%", "Engine / Cut"),
    ("engine/cylinderCutSource", "why", "", "Engine / Cut source"), ("fuel/cutSource", "fcs", "", "Fuel cut source"),
    ("fuel/corrections/source", "corr", "", "Correction source"), ("trigger/syncState", "sync", "", "Sync state"),
    ("trigger/syncLostCount", "lost", "", "Sync lost count"),
]
ENUM_TEXT = {"state": {2: "Running"}, "diag": {2: "OK"}, "film": {0: "Disabled"}, "why": {0: "None", 9: "Limiter"},
             "sync": {5: "Synced", 3: "Looking"}}
LEAN_CELL = (3000, 60)   # rpm, load: lambda reads 10 % lean around here


def synthetic_rows():
    random.seed(7)
    rows, t, dt = [], 0.0, 0.02
    points = [(r, ld) for r in RPMS for ld in LOADS]
    for rpm0, load0 in points:
        for _ in range(int(4 / dt)):                    # 4 s steady at each cell centre
            rpm = rpm0 + random.uniform(-40, 40)
            load = load0 + random.uniform(-1.5, 1.5)
            tgt = interp(TARGET, load, rpm) / 1000
            lean = 1.10 if (rpm0, load0) == LEAN_CELL else 1.0
            row = dict(t=t, state=2, rpm=rpm, rpmrate=0.0, load=load, loadrate=0.0, map=load * 1.0, clt=85.0,
                       lam=tgt * lean, diag=2, tgt=tgt, ve=interp(VE, load, rpm) / 10, film=0, cut=0, why=0, fcs=0,
                       corr=0, sync=5, lost=0)
            rows.append(row)
            t += dt
    for row in rows:                                    # a cut and a sync loss
        if 30 <= row["t"] < 30.5:
            row.update(cut=100, why=9, fcs=4)
        if row["t"] >= 60:
            row["lost"] = 1
        if 59.9 <= row["t"] < 60.1:
            row["sync"] = 3
        if 70 <= row["t"] < 73:                          # MAP flat at its calibration end
            row["map"] = 250.0
    return rows


def write_dialect(path: Path, rows, dialect: str) -> None:
    if dialect == "comma":       # "." / "," export, id paths with |, units in brackets, time in s
        head = ["Time [s]"] + [c[0].replace("/", "|") + (f" [{c[2]}]" if c[2] else "") for c in COLUMNS]
        lines = [",".join(head)]
        for r in rows:
            lines.append(",".join([f"{r['t']:.3f}"] + [f"{r[c[1]]:.5f}" if isinstance(r[c[1]], float)
                                                        else str(r[c[1]]) for c in COLUMNS]))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif dialect == "semicolon":  # system / ; export on a comma locale: preamble, display names, unit row, texts
        lines = ["Log export;;", "", "Time;" + ";".join(c[3] for c in COLUMNS),
                 "ms;" + ";".join(c[2] for c in COLUMNS)]
        for n, r in enumerate(rows):
            cells = []
            for c in COLUMNS:
                v = r[c[1]]
                if c[1] in ("clt", "film", "sync", "lost", "diag") and n % 5:
                    cells.append("")                    # slower channels: empty cells
                elif c[1] in ENUM_TEXT and v in ENUM_TEXT[c[1]]:
                    cells.append(ENUM_TEXT[c[1]][v])
                elif c[1] == "map":
                    cells.append(f"{v / 100:.5f}".replace(".", ","))    # exported in bar
                elif isinstance(v, float):
                    cells.append(f"{v:.5f}".replace(".", ","))
                else:
                    cells.append(str(v))
            lines.append(f"{round(r['t'] * 1000)};" + ";".join(cells))
        lines[3] = lines[3].replace(";kPa;", ";bar;")
        path.write_text("\ufeff" + "\n".join(lines) + "\n", encoding="utf-8")
    else:                         # tab, dotted ids, raw integers, time in ms without a unit
        scale = {"load": 10, "loadrate": 10, "map": 10, "clt": 10, "lam": 1000, "tgt": 1000, "ve": 10}
        lines = ["Timestamp\t" + "\t".join(c[0].replace("/", ".") for c in COLUMNS)]
        for r in rows:
            lines.append(f"{round(r['t'] * 1000)}\t" + "\t".join(
                str(round(r[c[1]] * scale.get(c[1], 1))) for c in COLUMNS))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class LogCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        client = build_client(cls.dir / "client", basemaps=False)
        (client / "Xml/PRO/Project/project0_261_05.xml").write_text(DEFINITION, encoding="utf-8")
        (client / "Xml/PRO/Units").mkdir(parents=True)
        (client / "Xml/PRO/Units/units0_261_05.xml").write_text(UNITS, encoding="utf-8")
        (client / "Resources/LogPresets").mkdir(parents=True)
        (client / "Resources/LogPresets/default.emuprologpreset").write_text(
            '<logPreset projectVersion="0.261">' + "".join(f'<channel id="{c[0]}" base="10" custom="10"/>'
                                                          for c in COLUMNS) + "</logPreset>", encoding="utf-8")
        cls.client = str(client)
        cls.project = cls.dir / "car.emupro"
        cls.project.write_bytes(zip_project(project_xml()))
        other = [[v - 80 for v in row] for row in TARGET]
        cls.other = cls.dir / "other.emupro"
        cls.other.write_bytes(zip_project(project_xml(other)))
        rows = synthetic_rows()
        cls.csv = {}
        for d in ("comma", "semicolon", "tab"):
            cls.csv[d] = cls.dir / f"{d}.csv"
            write_dialect(cls.csv[d], rows, d)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)

    def with_project(self, cmd: str, dialect: str = "comma", *extra: str) -> tuple:
        return self.run_tool(cmd, str(self.csv[dialect]), "--client", self.client, "--project", str(self.project),
                             *extra)


class ReaderTest(LogCase):
    def test_comma_dialect(self):
        code, out = self.with_project("info")
        self.assertEqual(code, 0, out)
        self.assertIn("column separator: comma", out)
        self.assertIn("decimal mark: '.'", out)
        self.assertIn("columns matched: 19 of 19", out)
        self.assertIn("time: column 'Time', unit s", out)
        self.assertEqual(out.count("untested"), 1)

    def test_semicolon_dialect(self):
        code, out = self.with_project("info", "semicolon")
        self.assertEqual(code, 0, out)
        self.assertIn("column separator: semicolon", out)
        self.assertIn("decimal mark: ','", out)
        self.assertIn("header row: line 3", out)
        self.assertIn("unit row: yes", out)
        self.assertIn("unit ms converted to s", out)
        self.assertIn("sensors/map: bar -> kPa", out)
        self.assertIn("option texts mapped to numbers", out)
        self.assertIn("empty cells", out)
        self.assertIn("display name", out)

    def test_raw_tab_dialect(self):
        code, out = self.with_project("info", "tab")
        self.assertEqual(code, 0, out)
        self.assertIn("column separator: tab", out)
        self.assertIn("read as ms [assumed]", out)
        self.assertIn("values: raw (auto", out)
        code, out = self.with_project("stats", "tab", "-c", "lambda1,map", "--json")
        lam = json.loads(out)["stats"][0]
        self.assertEqual(lam["channel"], "sensors/lambda1")
        self.assertLess(lam["max"], 2.0)      # scaled from raw

    def test_values_agree_between_dialects(self):
        means = []
        for d in ("comma", "semicolon", "tab"):
            code, out = self.with_project("stats", d, "-c", "map", "--json")
            self.assertEqual(code, 0, out)
            means.append(json.loads(out)["stats"][0]["mean"])
        self.assertAlmostEqual(means[0], means[1], delta=0.05)
        self.assertAlmostEqual(means[0], means[2], delta=0.1)

    def test_binary_log_is_refused(self):
        path = self.dir / "x.emuprolog"
        path.write_bytes(b"\x01\x00\x02binary")
        code, out = self.run_tool("info", str(path))
        self.assertEqual(code, 2)
        self.assertIn("not documented", out)
        self.assertIn("-csv-export", out)
        self.assertIn("untested", out)

    def test_without_client(self):
        code, out = self.run_tool("info", str(self.csv["comma"]))
        self.assertEqual(code, 0, out)
        self.assertIn("no --client", out)
        self.assertIn("id path (not checked: no --client)", out)

    def test_help_says_untested(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            tool.main(["--help"])
        self.assertIn("UNTESTED", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            tool.main(["ve", "--help"])
        self.assertIn("untested", out.getvalue())


class AnalysisTest(LogCase):
    def test_stats_where(self):
        code, out = self.with_project("stats", "comma", "-c", "rpm", "--where", "rpm > 3500 and load < 50", "--json")
        self.assertEqual(code, 0, out)
        s = json.loads(out)["stats"][0]
        self.assertGreater(s["min"], 3500)

    def test_show_at(self):
        code, out = self.with_project("show", "comma", "--at", "30.2", "--window", "0.03", "-c", "rpm,fuel/cutSource")
        self.assertEqual(code, 0, out)
        self.assertIn("4 Hard limit", out)

    def test_events(self):
        for d in ("comma", "semicolon"):
            code, out = self.with_project("events", d)
            self.assertEqual(code, 1, out)          # the sync loss counter rose
            self.assertIn("+Hard limit", out)
            self.assertIn("-Hard limit", out)
            self.assertIn("0 None -> 9 Limiter", out)
            self.assertIn("5 Synced -> 3 Looking", out)
            self.assertIn("0 -> 1 (+1)", out)
            self.assertIn("cut episodes (1)", out)

    def test_clipped_map(self):
        code, out = self.with_project("clipped")
        self.assertEqual(code, 1, out)
        self.assertIn("sensors/map: at 250 = calibration table maximum", out)
        self.assertNotIn("sensors/clt", out)

    def test_decode(self):
        code, out = self.run_tool("decode", "eFuelCutSource", "6", "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("bit 1: Coast", out)
        self.assertIn("bit 2: Hard limit", out)
        code, out = self.run_tool("decode", "engine/state", "2", "--client", self.client)
        self.assertIn("2 = Running", out)
        code, out = self.run_tool("decode", "nothing", "2", "--client", self.client)
        self.assertEqual(code, 2)

    def test_match(self):
        code, out = self.with_project("match")
        self.assertEqual(code, 0, out)
        self.assertIn("verdict: fits", out)
        code, out = self.run_tool("match", str(self.csv["comma"]), "--client", self.client, "--project",
                                  str(self.other))
        self.assertEqual(code, 1, out)
        self.assertIn("does not fit", out)


class VeTest(LogCase):
    def test_lean_spot_raises_its_cells_only(self):
        out_json = self.dir / "ve_changes.json"
        code, out = self.with_project("ve", "comma", "--out", str(out_json), "--min-clt", "60")
        self.assertEqual(code, 0, out)
        self.assertIn("every step is [assumed]".lower(), out.lower())
        self.assertIn("Test:", out)
        spec = json.loads(out_json.read_text(encoding="utf-8"))
        cells = spec["changes"][0]["cells"]
        self.assertEqual(spec["changes"][0]["path"], "engine/volumetricEff/base")
        changed = {(c["row"], c["col"]): c["value"] for c in cells}
        r, c = RPMS.index(LEAN_CELL[0]), LOADS.index(LEAN_CELL[1])
        self.assertIn((r, c), changed)
        self.assertAlmostEqual(changed[(r, c)], VE[r][c] / 10 * 1.10, delta=VE[r][c] / 10 * 0.02)
        far = {(0, 0), (4, 4), (0, 4), (4, 0)}
        self.assertFalse(far & set(changed))
        # the cut samples are excluded
        self.assertIn("cylinders cut", out)
        # emupro_project.py apply accepts the file
        new = self.dir / "new.emupro"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = emupro_project.main(["apply", str(self.project), str(out_json), "-o", str(new),
                                        "--client", self.client])
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("engine/volumetricEff/base", buf.getvalue())

    def test_step_cap(self):
        code, out = self.with_project("ve", "comma", "--max-step", "3", "--min-clt", "60", "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        r, c = RPMS.index(LEAN_CELL[0]), LOADS.index(LEAN_CELL[1])
        cell = [x for x in data["changes"]["changes"][0]["cells"] if (x["row"], x["col"]) == (r, c)][0]
        self.assertLessEqual(cell["value"], VE[r][c] / 10 * 1.03 + 0.1)

    def test_min_samples(self):
        code, out = self.with_project("ve", "comma", "--min-samples", "1e9", "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["changes"]["changes"][0]["cells"], [])

    def test_ve_needs_project(self):
        code, out = self.run_tool("ve", str(self.csv["comma"]), "--client", self.client)
        self.assertEqual(code, 2)
        self.assertIn("--project", out)

    def test_ve_refuses_air_mass_load(self):
        p = self.dir / "maf.emupro"
        p.write_bytes(zip_project(project_xml().replace('id="efficiencyLoadType" value="0"',
                                                        'id="efficiencyLoadType" value="3"')))
        code, out = self.run_tool("ve", str(self.csv["comma"]), "--client", self.client, "--project", str(p))
        self.assertEqual(code, 2)
        self.assertIn("VE is not used", out)

    def test_semicolon_dialect_gives_the_same_lean_cell(self):
        code, out = self.with_project("ve", "semicolon", "--min-clt", "60", "--json")
        self.assertEqual(code, 0, out)
        cells = json.loads(out)["changes"]["changes"][0]["cells"]
        r, c = RPMS.index(LEAN_CELL[0]), LOADS.index(LEAN_CELL[1])
        self.assertIn((r, c), {(x["row"], x["col"]) for x in cells})


class HelperTest(unittest.TestCase):
    def test_unit_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "Xml/PRO/Units").mkdir(parents=True)
            (Path(d) / "Xml/PRO/Units/units0_261_05.xml").write_text(UNITS, encoding="utf-8")
            u = tool.Units(Path(d), "261_05")
            self.assertAlmostEqual(u.converter("F", "C")(212.0), 100.0, places=6)
            self.assertAlmostEqual(u.converter("psi", "kPa")(14.5), 99.98, places=2)
            self.assertIsNone(u.converter("C", "kPa"))

    def test_text_to_value_bitfield(self):
        from emupro_defs import Option, Paramlist
        pl = Paramlist("x", {0: Option(0, "A"), 2: Option(2, "C")}, bitfield=True)
        self.assertEqual(tool.text_to_value(pl, "A, C"), 5.0)
        self.assertEqual(tool.text_to_value(pl, "C"), 4.0)  # one flag: its bit value, not the bit number
        self.assertEqual(tool.text_to_value(pl, "A"), 1.0)
        self.assertTrue(math.isnan(tool.text_to_value(pl, "B")))


def write_rows(path: Path, header: list, rows: list) -> Path:
    path.write_text("\n".join([",".join(header)] + [",".join(str(x) for x in r) for r in rows]) + "\n",
                    encoding="utf-8")
    return path


class ReviewFixesTest(LogCase):
    def test_held_is_per_column_not_per_label(self):
        log = tool.Log("x", time=[0.0, 1.0])
        a, b = tool.Column("same"), tool.Column("same")
        a.values.extend([1.0, 2.0])
        b.values.extend([5.0, 6.0])
        self.assertEqual(log.held(a), [1.0, 2.0])
        self.assertEqual(log.held(b), [5.0, 6.0])

    def test_encodings(self):
        text = "Time,engine/rpm,Note\n0,1000,caf\u00e9\n0.1,1100,x\n"
        for name, data, label in (("cp.csv", text.encode("cp1252"), "Windows-1252"),
                                  ("u16.csv", text.encode("utf-16"), "UTF-16"),
                                  ("bom.csv", b"\xef\xbb\xbf" + text.encode(), "UTF-8 with BOM")):
            (self.dir / name).write_bytes(data)
            code, out = self.run_tool("info", str(self.dir / name), "--client", self.client)
            self.assertEqual(code, 0, out)
            self.assertIn(f"encoding: {label}", out)
            self.assertIn("columns matched: 1 of 2", out)

    def test_events_json_keeps_the_cap_and_the_count(self):
        code, out = self.with_project("events", "comma", "--json", "--per-channel", "1")
        data = json.loads(out)
        cut = [e for e in data["events"] if e["channel"] == "fuel/cutSource"][0]
        self.assertEqual(len(cut["changes"]), 1)
        self.assertEqual(cut["count"], 2)
        code, out = self.with_project("events", "comma", "--per-channel", "1")
        self.assertIn("fuel/cutSource (Fuel / Fuel cut source), 2 change(s)", out)
        self.assertIn("  ... 1 more", out)

    def test_ve_bank2_needs_a_readable_mode(self):
        p = self.dir / "nobank.emupro"
        p.write_bytes(zip_project(project_xml().replace('<variable id="bank2Mode" value="0" type="eBankMode"/>', "")))
        code, out = self.run_tool("ve", str(self.csv["comma"]), "--client", self.client, "--project", str(p),
                                  "--bank", "2")
        self.assertEqual(code, 2, out)
        self.assertIn("--bank 2: the project has no engine/volumetricEff/bank2Mode value", out)
        code, out = self.run_tool("ve", str(self.csv["comma"]), "--client", self.client, "--project", str(p),
                                  "--min-clt", "60")
        self.assertEqual(code, 0, out)
        self.assertIn("bank 2 mode taken as Disabled", out)

    def test_log_project_without_version(self):
        p = self.dir / "nover.emupro"
        p.write_bytes(zip_project(project_xml().replace('<project version="0.261.5" ', "<project ")))
        code, out = self.run_tool("info", str(self.csv["comma"]), "--client", self.client, "--project", str(p))
        self.assertEqual(code, 0, out)
        self.assertIn("no version attribute; read with project0_261_05.xml", out)

    def test_ve_drops_clipped_load_and_delivery_limits(self):
        rows = synthetic_rows()
        names = [c[0] for c in COLUMNS] + ["fuel/rail1/injDutyCycleAvg"]
        out_rows = []
        for r in rows:
            at_lean = (abs(r["rpm"] - LEAN_CELL[0]) < 100 and abs(r["load"] - LEAN_CELL[1]) < 5)
            corr = 128 if at_lean and r["t"] % 1 < 0.5 else r["corr"]          # 'Injection too long' bit 7
            duty = 99.0 if at_lean and r["t"] % 1 >= 0.5 else 40.0
            out_rows.append([f"{r['t']:.3f}"] + [corr if c[1] == "corr" else round(r[c[1]], 5) for c in COLUMNS]
                            + [duty])
        csv_path = write_rows(self.dir / "limits.csv", ["Time [s]"] + names, out_rows)
        code, out = self.run_tool("ve", str(csv_path), "--client", self.client, "--project", str(self.project),
                                  "--min-clt", "60", "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        ex = data["excluded"]
        self.assertGreater(ex["load sensor at a calibration end, definition limit or fail-safe value (clipped: true "
                              "load unknown) [assumed, see clipped]"], 0)          # MAP at 250 for 3 s
        self.assertGreater(ex["load or RPM beyond the ends of the VE table axes"], 0)
        self.assertGreater(ex["fuel correction source Injection too long [enum: eFuelCorrectionSource]"], 0)
        self.assertGreater(ex["injector duty 95 % or more (fuel/rail1/injDutyCycleAvg) [assumed]"], 0)
        self.assertTrue(any(w.startswith("fuel delivery at a limit in") for w in data["warnings"]), data["warnings"])
        r, c = RPMS.index(LEAN_CELL[0]), LOADS.index(LEAN_CELL[1])
        cells = {(x["row"], x["col"]) for x in data["changes"]["changes"][0]["cells"]}
        self.assertNotIn((r, c), cells)           # the lean spot was a delivery limit, not a VE error

    def test_ve_notes_high_load_samples_it_cannot_use(self):
        rows = synthetic_rows()
        for r in rows:
            if r["load"] > 80:
                r["map"] = 250.0                  # MAP at its calibration end over the top quarter of the load axis
        names = [c[0] for c in COLUMNS]
        csv_path = write_rows(self.dir / "high.csv", ["Time [s]"] + names,
                              [[f"{r['t']:.3f}"] + [round(r[c[1]], 5) for c in COLUMNS] for r in rows])
        code, out = self.run_tool("ve", str(csv_path), "--client", self.client, "--project", str(self.project),
                                  "--min-clt", "60")
        self.assertEqual(code, 0, out)
        self.assertIn("high-load samples (load 80 or more) removed because the load sensor is clipped", out)

    def test_clipped_separates_end_stops(self):
        rows, t = [], 0.0
        for k in range(400):
            throttle = 0 if k < 150 else (100 if k >= 300 else (k - 150) * 0.6)
            rows.append([f"{t:.2f}", 3000 + k % 7, f"{throttle:.1f}"])
            t += 0.02
        path = write_rows(self.dir / "stops.csv", ["Time [s]", "engine/rpm [rpm]", "Throttle [%]"], rows)
        code, out = self.run_tool("clipped", str(path), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("no clipped channel found", out)
        self.assertIn("2 flat run(s) at a channel's own minimum or maximum (end stops, standstill: Throttle)", out)
        code, out = self.run_tool("clipped", str(path), "--client", self.client, "--all")
        self.assertEqual(code, 0, out)
        self.assertIn("Throttle: at 0 = its minimum", out)
        self.assertIn("Throttle: at 100 = its maximum", out)


class ChangesTest(LogCase):
    def test_script_writes_no_bytecode(self):
        import os
        import shutil
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            for name in ("emupro_log.py", "emupro_defs.py"):
                shutil.copy(SCRIPTS / name, d)
            env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
            run = subprocess.run([sys.executable, str(Path(d) / "emupro_log.py"), "--help"], env=env,
                                 capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertFalse((Path(d) / "__pycache__").exists())

    def test_decode_takes_the_definition_from_the_project(self):
        old = Path(self.client) / "Xml/PRO/Project/project0_232.xml"
        old.write_text(DEFINITION.replace('name="Coast"', 'name="Coast 232"'), encoding="utf-8")
        self.addCleanup(old.unlink)
        p = self.dir / "v232.emupro"
        p.write_bytes(zip_project(project_xml().replace('version="0.261.5" family="0.261"',
                                                        'version="0.232" family="0.230"')))
        code, out = self.run_tool("decode", "eFuelCutSource", "2", "--client", self.client, "--project", str(p))
        self.assertEqual(code, 0, out)
        self.assertIn("definition used: project0_232.xml (from project version 0.232 of", out)
        self.assertIn("bit 1: Coast 232", out)
        code, out = self.run_tool("decode", "eFuelCutSource", "2", "--client", self.client)
        self.assertIn("definition used: project0_261_05.xml (the newest in the client", out)
        self.assertIn("bit 1: Coast\n", out)
        code, out = self.run_tool("decode", "eFuelCutSource", "2", "--client", self.client, "--version", "0.232")
        self.assertIn("definition used: project0_232.xml (from --version 0.232)", out)
        code, out = self.run_tool("decode", "eFuelCutSource", "2", "--client", self.client, "--version", "0.232",
                                  "--project", str(p))
        self.assertEqual(code, 2, out)

    def test_show_lists_a_time_window_every_step(self):
        code, out = self.with_project("show", "comma", "--from", "36.0", "--to", "38.0", "--every", "0.1", "-c",
                                      "rpm", "--json")
        self.assertEqual(code, 0, out)
        times = [r["t"] for r in json.loads(out)["rows"]]
        self.assertEqual(len(times), 21, times)            # 36.0, 36.1 ... 38.0: float sums must not drop rows
        for k, t in enumerate(times):
            self.assertAlmostEqual(t, 36.0 + 0.1 * k, delta=0.011)
        code, out = self.with_project("show", "comma", "--from", "36.0", "--to", "38.0", "--every", "0.1", "-c",
                                      "rpm")
        self.assertIn("rows: 21 (36 to 38 s, one row per 0.1 s)", out)
        # --at keeps --from/--to: the window is the overlap
        code, out = self.with_project("show", "comma", "--at", "37", "--window", "1", "--from", "37.5", "-c", "rpm",
                                      "--json")
        times = [r["t"] for r in json.loads(out)["rows"]]
        self.assertTrue(times and min(times) >= 37.5 and max(times) <= 38.0, times)

    def test_ve_lists_every_exclusion_and_ends_with_a_verdict(self):
        code, out = self.with_project("ve", "comma", "--min-clt", "60")
        self.assertEqual(code, 0, out)
        lines = out.rstrip("\n").splitlines()
        self.assertRegex(lines[-1], r"^verdict: \d+ cells changed$")
        self.assertIn("  flagged  removed  exclusion", out)
        self.assertRegex(out, r"\n +- +- +injector duty 95 % or more \(fuel/railN/injDutyCycleAvg or Max not "
                              r"logged\)")
        self.assertRegex(out, r"\n +\d+ +\d+ +load sensor at a calibration end")
        code, out = self.with_project("ve", "comma", "--min-clt", "60", "--min-change", "50")
        self.assertEqual(code, 0, out)
        self.assertRegex(out.rstrip("\n").splitlines()[-1],
                         r"^verdict: no usable VE change in this log \(\d+ cell\(s\) with enough samples changed "
                         r"less than 50 %")
        code, out = self.with_project("ve", "comma", "--min-samples", "1e9")
        self.assertIn("verdict: no usable VE change in this log", out.splitlines()[-1])

    def test_ve_counts_a_check_hidden_by_an_earlier_one(self):
        rows = synthetic_rows()
        names = [c[0] for c in COLUMNS] + ["fuel/rail1/injDutyCycleAvg"]
        out_rows = [[f"{r['t']:.3f}"] + [round(r[c[1]], 5) for c in COLUMNS] + [99.0 if r["map"] == 250.0 else 40.0]
                    for r in rows]
        csv_path = write_rows(self.dir / "hidden.csv", ["Time [s]"] + names, out_rows)
        code, out = self.run_tool("ve", str(csv_path), "--client", self.client, "--project", str(self.project),
                                  "--min-clt", "60", "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        duty = "injector duty 95 % or more (fuel/rail1/injDutyCycleAvg) [assumed]"
        self.assertEqual(data["excluded"][duty], 0)          # the clipped-MAP check removed those rows first
        self.assertEqual(data["flagged"][duty], sum(1 for r in rows if r["map"] == 250.0))
        self.assertTrue(data["verdict"].startswith("verdict: "))


class SecondReviewTest(LogCase):
    def ve_json(self, csv_path: Path, *extra: str) -> dict:
        code, out = self.run_tool("ve", str(csv_path), "--client", self.client, "--project", str(self.project),
                                  "--min-clt", "60", "--json", *extra)
        self.assertEqual(code, 0, out)
        return json.loads(out)

    def test_ve_rows_add_up(self):
        """Every row is used or removed by exactly one listed check, also the rows whose delayed lambda
        falls past the end of the log (fuel/shortTermTrim/lambdaTarget not logged, --delay applies)."""
        rows = synthetic_rows()
        keep = [("fuel/lambdaTarget",) + c[1:] if c[0] == "fuel/shortTermTrim/lambdaTarget" else c for c in COLUMNS]
        undelayed = write_rows(self.dir / "undelayed.csv", ["Time [s]"] + [c[0] for c in keep],
                               [[f"{r['t']:.3f}"] + [round(r[c[1]], 5) for c in keep] for r in rows])
        for path, extra in ((self.csv["comma"], ()), (undelayed, ("--delay", "0.5"))):
            data = self.ve_json(path, *extra)
            self.assertEqual(len(rows), data["used"] + sum(data["excluded"].values()), path)
        late = [k for k in data["excluded"] if k.startswith("lambda 0.5 s later")]
        self.assertEqual(len(late), 1, data["excluded"])
        self.assertGreater(data["excluded"][late[0]], 0)
        self.assertIn("no VE table cell for the load or RPM (not a number)", data["excluded"])

    def test_ve_range_checks_the_delayed_lambda(self):
        """With --delay the correction uses lambda read later, so that reading must pass
        --lambda-min/--lambda-max too, not only the reading at the row's own time."""
        rows = synthetic_rows()
        for r in rows:                     # lean cell: on target for half a second, then 3.0 (fuel cut)
            if abs(r["rpm"] - LEAN_CELL[0]) < 100 and abs(r["load"] - LEAN_CELL[1]) < 5:
                r["lam"] = 3.0 if r["t"] % 1 >= 0.5 else r["tgt"]
        keep = [("fuel/lambdaTarget",) + c[1:] if c[0] == "fuel/shortTermTrim/lambdaTarget" else c for c in COLUMNS]
        path = write_rows(self.dir / "late_spike.csv", ["Time [s]"] + [c[0] for c in keep],
                          [[f"{r['t']:.3f}"] + [round(r[c[1]], 5) for c in keep] for r in rows])
        data = self.ve_json(path, "--delay", "0.5")
        late = [k for k in data["excluded"] if k.startswith("lambda 0.5 s later")]
        self.assertEqual(len(late), 1, data["excluded"])
        self.assertIn("--lambda-max", late[0])
        self.assertGreater(data["excluded"][late[0]], 0)
        r, c = RPMS.index(LEAN_CELL[0]), LOADS.index(LEAN_CELL[1])
        cells = {(x["row"], x["col"]) for x in data["changes"]["changes"][0]["cells"]}
        self.assertNotIn((r, c), cells)    # no lean correction from the 3.0 readings

    def test_show_every_must_be_positive(self):
        for step in ("0", "-1", "nan"):
            code, out = self.with_project("show", "comma", "--every", step)
            self.assertEqual(code, 2, out)
            self.assertIn("give a step of more than 0 s", out)

    def test_project_may_be_a_base_map_name(self):
        maps = Path(self.client) / "Resources/Content/BASE_MAPS"
        maps.mkdir(parents=True, exist_ok=True)
        bm = maps / "Car Nine - v1.0.emupro-basemap"
        bm.write_bytes(basemap_bytes({"N/Nine.emupro": project_xml()}, MANIFEST))
        self.addCleanup(bm.unlink)
        note = f"note: nine resolved to {bm}"
        csv = str(self.csv["comma"])
        for cmd in (["events", csv], ["clipped", csv], ["match", csv], ["ve", csv, "--min-clt", "60"],
                    ["decode", "eFuelCutSource", "2"]):
            code, out = self.run_tool(*cmd, "--client", self.client, "--project", "nine")
            self.assertIn(code, (0, 1), out)
            self.assertIn(note, out, cmd)
        code, out = self.run_tool("events", csv, "--client", self.client, "--project", "/nonexistent/nine")
        self.assertEqual(code, 2, out)



class ThirdReviewTest(LogCase):
    def test_array_index_header_is_not_a_unit(self):
        header = ["Time [s]", "engine/rpm", "sensors/lambda[1]", "sensors/lambda[2] [λ]"]
        path = write_rows(self.dir / "array.csv", header,
                          [[0, 1000, 0.9, 1.1], [0.1, 1000, 0.9, 1.1], [0.2, 1000, 0.9, 1.1]])
        code, out = self.run_tool("stats", str(path), "--client", self.client, "-c", "lambda1,lambda2", "--json")
        self.assertEqual(code, 0, out)
        stats = {s["channel"]: s["mean"] for s in json.loads(out)["stats"]}
        self.assertEqual(stats, {"sensors/lambda1": 0.9, "sensors/lambda2": 1.1})

    def test_clock_time_in_whole_seconds_is_not_ms(self):
        path = write_rows(self.dir / "clock.csv", ["Time", "engine/rpm"],
                          [[f"0:00:0{k}", 1000] for k in range(1, 5)])
        code, out = self.run_tool("info", str(path))
        self.assertEqual(code, 0, out)
        self.assertIn("time: column 'Time', h:mm:ss clock time", out)
        self.assertIn("median time step: 1 s", out)

    def test_where_empty_cell_is_false_inside_and_or_not(self):
        path = write_rows(self.dir / "gaps.csv", ["Time [s]", "engine/rpm", "engine/cylinderCut"],
                          [[0, 4000, ""], [1.5, 4000, ""], [3, 4000, ""], [4.5, 4000, 0], [6, 4000, 5]])
        expected = {'"engine/cylinderCut"': 1, '"engine/cylinderCut" and rpm > 3000': 1,
                    '"engine/cylinderCut" or rpm > 9000': 1, 'not "engine/cylinderCut"': 1,
                    'not "engine/cylinderCut" and rpm > 3000': 1}
        for where, rows in expected.items():
            code, out = self.run_tool("show", str(path), "--where", where)
            self.assertEqual(code, 0, out)
            self.assertIn(f"rows: {rows} ", out, where)


class FourthReviewTest(LogCase):
    def test_where_not_of_a_comparison_skips_empty_cells(self):
        path = write_rows(self.dir / "rpm_gaps.csv", ["Time [s]", "engine/rpm", "sensors/map"],
                          [[0, "", 50], [1.5, "", 50], [3, "", 50], [4.5, 2000, 50], [6, 4000, 50]])
        expected = {"rpm > 3000": 1, "rpm <= 3000": 1, "not rpm > 3000": 1, "not (rpm > 3000)": 1,
                    "not (rpm > 3000 and rpm > 0)": 1, "not (rpm > 3000 or rpm < 0)": 1,
                    # a known side decides: false 'and' anything is false, true 'or' anything is true
                    '"sensors/map" > 10 or rpm > 3000': 5, 'not ("sensors/map" < 10 and rpm > 3000)': 5,
                    '"sensors/map" > 10 and rpm > 3000': 1}
        for where, rows in expected.items():
            code, out = self.run_tool("show", str(path), "--where", where)
            self.assertEqual(code, 0, out)
            self.assertIn(f"rows: {rows} ", out, where)

    def test_where_bit_min_max_skip_empty_cells(self):
        path = write_rows(self.dir / "cut_gaps.csv", ["Time [s]", "engine/rpm", "fuel/cutSource"],
                          [[0, 4000, ""], [1.5, 4000, ""], [3, 4000, ""], [4.5, 4000, 0], [6, 4000, 2]])
        expected = {'bit("fuel/cutSource", 1)': 1, 'not bit("fuel/cutSource", 1)': 1,
                    'max(1, "fuel/cutSource") == 1': 1, 'max("fuel/cutSource", 1) == 1': 1,
                    'min(5, "fuel/cutSource") == 0': 1, 'not min(1, "fuel/cutSource")': 1}
        for where, rows in expected.items():
            code, out = self.run_tool("show", str(path), "--where", where)
            self.assertEqual(code, 0, out)
            self.assertIn(f"rows: {rows} ", out, where)

    def test_events_kind_all_keeps_the_standard_kinds(self):
        code, out = self.with_project("events", "comma", "--kind", "all")
        self.assertEqual(code, 1, out)          # the sync loss counter still counts
        self.assertIn("+Hard limit", out)
        self.assertIn("0 None -> 9 Limiter", out)
        self.assertIn("5 Synced -> 3 Looking", out)
        self.assertIn("0 -> 1 (+1)", out)

    def test_bitfield_texts_with_a_comma_decimal_mark(self):
        lines = ["Time;engine/rpm;fuel/cutSource", "0;1000,5;None"] + \
                [f"{k / 10:.1f}".replace(".", ",") + ";1000,5;Coast, Hard limit" for k in range(1, 6)]
        path = self.dir / "bits_comma.csv"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        code, out = self.run_tool("info", str(path), "--client", self.client)
        self.assertEqual(code, 0, out)
        self.assertIn("decimal mark: ','", out)
        self.assertIn("5 option texts mapped to numbers", out)
        code, out = self.run_tool("stats", str(path), "--client", self.client, "-c", "fuel/cutSource,rpm", "--json")
        stats = {s["channel"]: s for s in json.loads(out)["stats"]}
        self.assertEqual(stats["fuel/cutSource"]["max"], 6)
        self.assertEqual(stats["engine/rpm"]["mean"], 1000.5)


if __name__ == "__main__":
    unittest.main()
