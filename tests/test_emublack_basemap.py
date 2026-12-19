"""Tests for emublack_basemap.py on synthetic client folders and base maps (no vendor data)."""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-black/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder

import emublack_basemap as tool  # noqa: E402
import emublack_defs as ed  # noqa: E402

FIRING = "".join(f'<symbol name="firingOrder{i}" storage="ubyte" type="paramList:cylinderIdx" divider="1" default="0" '
                 f'min="0" max="8"/>' for i in range(1, 9))
SYMBOLS = """
      <symbol name="numCylinders" storage="ubyte" type="value" divider="1" default="4" min="1" max="8"/>
      <symbol name="fuelingType" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="1"/>
      <symbol name="injectorsSize" storage="word" type="value" divider="1" unit="cc/min" default="240" min="1" max="5000"/>
      <symbol name="rpmLimit" storage="word" type="value" divider="1" unit="rpm" default="6000" min="1000" max="20000"/>
      <symbol name="primTrigerType" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="9"/>
      <symbol name="primTrigSensorType" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="1"/>
      <symbol name="numTeeth" storage="ubyte" type="value" divider="1" default="60" min="1" max="255"/>
      <symbol name="secTrigerPattern" storage="ubyte" type="paramList" divider="1" default="0" min="0" max="9"/>
      <symbol name="useBuiltInMap" storage="ubyte:1" type="bool" divider="1" default="1" min="0" max="1"/>
      <symbol name="mapAnalogIn" storage="ubyte" type="paramList:analogInputsMAP" divider="1" default="14" min="0" max="20"/>
      <symbol name="dbwType" storage="ubyte" type="value" divider="1" unit="0" default="0" min="0" max="1"/>
      <symbol name="etcIdleRange" storage="ubyte" type="value" divider="4" unit="%" default="12" min="0" max="255"/>
      <paramlist name="fuelingType"><list name="Speed density" value="0"/><list name="Alpha-N" value="1"/></paramlist>
      <paramlist name="primTrigerType"><list name="Toothed wheel with 2 missing teeth" value="0"/>
        <list name="Nissan trigger" value="5"/></paramlist>
      <paramlist name="primTrigSensorType"><list name="VR Sensor" value="0"/><list name="Hall / Optical sensor" value="1"/></paramlist>
      <paramlist name="secTrigerPattern"><list name="Do not use" value="0"/><list name="N+1" value="1"/></paramlist>
      <paramlist name="analogInputsMAP"><list name="Internal MAP analog input" value="14"/>
        <list name="Analog input 1 (B31)" value="7"/></paramlist>
      <paramlist name="cylinderIdx"><list name="None" value="0"/><list name="Cylinder 1" value="1"/>
        <list name="Cylinder 2" value="2"/><list name="Cylinder 3" value="3"/><list name="Cylinder 4" value="4"/>
        <list name="Cylinder 5" value="5"/><list name="Cylinder 6" value="6"/></paramlist>
"""
TABLES = '<symbol name="mapSensorCal" storage="word" width="2" height="1" divider="16" unit="kPa" default="0" min="0" max="65535"/>'
MENU = """<item name="Ignition"><paramblock name="Primary trigger">
  <param name="Trigger type" variable="primTrigerType"/><param name="Num teeth (incl. missing)" variable="numTeeth"/>
  <rule arg1="Trigger type" cond1="neq" arg2="0" action="disable" atrgt1="Num teeth (incl. missing)"/>
</paramblock></item>"""


def definition(firing: bool = True) -> str:
    return (f'<?xml version="1.0"?><project><memorymap><variables>{SYMBOLS}{FIRING if firing else ""}</variables>'
            f"<tables>{TABLES}</tables></memorymap><configuration>{MENU}</configuration></project>")


def build_client(folder: Path, line: str = "V3") -> Path:
    project = folder / "XML" / "Project"
    project.mkdir(parents=True)
    if line == "V3":
        (project / "version3_057.xml").write_text(definition(), encoding="utf-8")
    else:
        (project / "version2_100.xml").write_text(definition(False), encoding="utf-8")
    return folder


def project(version: str, cyl: int, fuel: int, inj: int, trig: int = 0, teeth: int = 60, sensor: int = 0,
            builtin: int = 1, order=(), cal=(54, 4000), map_in: int = 7, rpm: int = 6600) -> str:
    syms = {"numCylinders": cyl, "fuelingType": fuel, "injectorsSize": inj, "rpmLimit": rpm, "primTrigerType": trig,
            "primTrigSensorType": sensor, "numTeeth": teeth, "secTrigerPattern": 1, "useBuiltInMap": builtin,
            "mapAnalogIn": map_in}
    for i, v in enumerate(order, 1):
        syms[f"firingOrder{i}"] = v
    body = "".join(f'<symbol name="{k}" value="{v}" storage="ubyte" type="paramList"/>' for k, v in syms.items())
    table = f'<symbol name="mapSensorCal" storage="word" width="2" height="1" data="{cal[0]:X} {cal[1]:X} "/>'
    return f'<?xml version="1.0"?><project version="{version}"><variables>{body}</variables><tables>{table}</tables></project>'


def crypted_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in ("projectemublackv3.crypted", "variables.crypted", "tables.crypted", "data.crypted"):
            z.writestr(n, b"SECRET-BYTES")
    return buf.getvalue()


def run_tool(*args: str) -> tuple:
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != ed.ENV}
    with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = tool.main(list(args))
    return code, out.getvalue()


class Case(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        for cache in ("_INDEX", "_DEFS", "_NAMES", "_LOGS"):
            getattr(ed, cache, {}).clear()
        self.v3 = build_client(self.dir / "v3client")
        self.v2 = build_client(self.dir / "v2client", "V2")
        base = self.v3 / "Base maps"
        base.mkdir()
        (base / "Six.emub3").write_text(project("3.057", 6, 0, 350, 0, 60, 0, 1, (1, 5, 3, 6, 2, 4), (54, 6660)),
                                        encoding="utf-8")
        (base / "Six.txt").write_text("Stock six\nstock injectors\nthird\nfourth\n", encoding="utf-8")
        (base / "Old.emub3").write_bytes(crypted_zip())
        self.maps = self.dir / "maps"
        (self.maps / "nested").mkdir(parents=True)
        (self.maps / "nested" / "Four.emub").write_text(project("2.100", 4, 1, 440, 5, 36, 1, 0), encoding="utf-8")
        (self.maps / "Six copy.emub3").write_text((base / "Six.emub3").read_text(encoding="utf-8"), encoding="utf-8")
        (self.maps / "Broken.emu").write_text("not a project", encoding="utf-8")
        (self.maps / "readme.pdf").write_text("ignored", encoding="utf-8")
        self.args = ["--client", str(self.v3), "--client", str(self.v2), "--maps", str(self.maps)]


class ListTest(Case):
    def test_list(self):
        code, out = run_tool("list", *self.args)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"Six\.emub3  \[V3 3\.057, definition version3_057\.xml; client [^\]]*v3client\]")
        self.assertIn("engine: 6 cylinders, fueling Speed density, injectors 350 cc/min, RPM limit 6600 rpm", out)
        self.assertIn("trigger: Toothed wheel with 2 missing teeth x60, VR Sensor; cam: N+1", out)
        self.assertIn("MAP: built-in, calibration table top point 416.25 kPa", out)
        self.assertIn("firing order: 1-5-3-6-2-4", out)
        self.assertIn("vendor note (Six.txt): Stock six / stock injectors / third ...", out)
        self.assertIn("Four.emub  [V2 2.100, definition version2_100.xml; --maps]", out)
        self.assertIn("trigger: Nissan trigger, Hall / Optical sensor", out)      # no teeth count for this type
        self.assertIn("MAP: external: Analog input 1 (B31)", out)
        self.assertNotIn("firing order: ", out.split("Four.emub")[1].split("\n\n")[0])
        self.assertIn("(same bytes as", out)                                       # the copy of Six

    def test_encrypted_and_broken(self):
        code, out = run_tool("list", *self.args)
        self.assertIn("Old.emub3  [encrypted", out)
        self.assertIn("zip members: projectemublackv3.crypted, variables.crypted, tables.crypted, data.crypted; "
                      "never opened further, not a start point", out)
        self.assertNotIn("SECRET-BYTES", out)
        self.assertIn("Broken.emu  [unreadable", out)
        self.assertIn("5 file(s): 3 readable, 1 encrypted, 1 unreadable for another reason", out)
        self.assertNotIn("readme.pdf", out)

    def test_without_client_shows_raw_numbers(self):
        code, out = run_tool("list", "--maps", str(self.maps))
        self.assertEqual(code, 0, out)
        self.assertIn("note: no --client: option texts not looked up", out)
        self.assertIn("fueling 1,", out)

    def test_definition_default_and_a_file_as_maps(self):
        p = self.dir / "Default.emub3"
        p.write_text(project("3.057", 4, 0, 300, cal=(0, 0)), encoding="utf-8")   # TABLES default "0" fills both cells
        code, out = run_tool("list", "--client", str(self.v3), "--maps", str(p))
        self.assertEqual(code, 0, out)
        self.assertIn("calibration table top point 0.00 kPa (definition default)", out)
        code, out = run_tool("list", *self.args)
        self.assertNotIn("416.25 kPa (definition default)", out)

    def test_needs_a_folder(self):
        code, out = run_tool("list")
        self.assertEqual(code, 2)
        self.assertIn("no base map folder", out)
        code, out = run_tool("list", "--maps", str(self.dir / "missing"))
        self.assertEqual(code, 2)
        empty = self.dir / "empty"
        empty.mkdir()
        code, out = run_tool("list", "--maps", str(empty))
        self.assertEqual(code, 2)

    def test_inputs_never_modified(self):
        files = sorted(p for p in self.dir.rglob("*") if p.is_file())
        before = {p: p.read_bytes() for p in files}
        run_tool("list", *self.args)
        run_tool("show", "Six", *self.args)
        run_tool("rank", "--cylinders", "6", *self.args)
        self.assertEqual(sorted(p for p in self.dir.rglob("*") if p.is_file()), files)
        self.assertEqual({p: p.read_bytes() for p in files}, before)


class ShowTest(Case):
    def test_show_unique_part(self):
        code, out = run_tool("show", "four", *self.args)
        self.assertEqual(code, 0, out)
        self.assertIn("engine: 4 cylinders, fueling Alpha-N, injectors 440 cc/min", out)
        self.assertIn("vendor note: none next to the file", out)
        code, out = run_tool("show", "Six.emub3", *self.args)
        self.assertIn("vendor note (Six.txt):\nStock six\nstock injectors\nthird\nfourth", out)

    def test_show_ambiguous_and_missing(self):
        code, out = run_tool("show", "emub", *self.args)
        self.assertEqual(code, 1)
        self.assertIn("matches", out)
        code, out = run_tool("show", "zzz", *self.args)
        self.assertEqual(code, 1)
        self.assertIn("no base map matches", out)

    def test_show_encrypted(self):
        code, out = run_tool("show", "Old", *self.args)
        self.assertEqual(code, 0)
        self.assertIn("ENCRYPTED or unreadable", out)
        self.assertNotIn("SECRET-BYTES", out)


class RankTest(Case):
    def test_rank_order_and_reasons(self):
        code, out = run_tool("rank", "--cylinders", "6", "--fueling", "speed", "--trigger", "missing teeth",
                             "--firing-order", "1-5-3-6-2-4", "--injector", "400", *self.args)
        self.assertEqual(code, 0, out)
        lines = [ln for ln in out.splitlines() if ln[:5].strip().replace(".", "").isdigit()]
        self.assertTrue(lines[0].strip().startswith("4.9") and "Six.emub3" in lines[0], lines)
        self.assertIn("cylinders 6: yes; trigger 'Toothed wheel with 2 missing teeth x60, VR Sensor': yes; "
                      "fueling 'Speed density': yes; firing order 1-5-3-6-2-4: yes; injectors 350 cc/min (88% close)",
                      out)
        self.assertIn("firing order not stored (V2 and Classic use ignition events): unknown", out)
        self.assertEqual(sum(1 for ln in out.splitlines() if "Six copy" in ln), 0)    # identical bytes counted once

    def test_encrypted_never_ranked(self):
        code, out = run_tool("rank", "--cylinders", "6", *self.args)
        self.assertIn("unreadable, not a start point (2): Old.emub3 (encrypted), Broken.emu (unreadable)", out)
        ranked = out.split("unreadable, not a start point")[0]
        self.assertNotIn("Old.emub3", ranked)

    def test_line_is_a_scored_fact(self):
        code, out = run_tool("rank", "--line", "V2", *self.args)
        self.assertIn("1.0  Four.emub", out)
        self.assertIn("line V3: no", out)

    def test_bad_input(self):
        code, out = run_tool("rank", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("give at least one fact", out)
        code, out = run_tool("rank", "--firing-order", "a-b", *self.args)
        self.assertEqual(code, 2)
        with self.assertRaises(SystemExit) as raised:        # argparse rejects a line that is not V3, V2 or Classic
            run_tool("rank", "--line", "V9", *self.args)
        self.assertEqual(raised.exception.code, 2)


class PresetsTest(Case):
    def setUp(self) -> None:
        super().setUp()
        trig = self.v3 / "XML" / "triggers"
        trig.mkdir()
        (trig / "VW Test.xml").write_text(
            '<?xml version="1.0"?><project version="1.0"><variables>'
            '<symbol name="numCylinders" value="6" storage="ubyte" type="value"/>'
            '<symbol name="primTrigerType" value="0" storage="ubyte" type="paramList"/>'
            '<symbol name="numTeeth" value="60" storage="ubyte" type="value"/>'
            '<symbol name="primTrigSensorType" value="1" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder1" value="1" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder2" value="5" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder3" value="3" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder4" value="6" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder5" value="2" storage="ubyte" type="paramList"/>'
            '<symbol name="firingOrder6" value="4" storage="ubyte" type="paramList"/>'
            '</variables><tables><symbol name="mapSensorCal" storage="word" width="2" height="1" data="1 2 "/>'
            '</tables></project>', encoding="utf-8")
        (self.v3 / "XML" / "dbw").mkdir()
        (self.v3 / "XML" / "dbw" / "autotune.definition").write_text("<x/>", encoding="utf-8")
        dbw = self.v2 / "XML" / "DBW"
        dbw.mkdir()
        (dbw / "BOSCH 1.emub").write_text(
            '<?xml version="1.0"?><project version="1.0"><variables>'
            '<symbol name="etcIdleRange" value="12" storage="ubyte" type="value"/>'
            '<symbol name="dbwType" value="0" storage="ubyte" type="value"/>'
            '</variables></project>', encoding="utf-8")
        (self.v3 / "XML" / "Sensors.xml").write_text(
            '<definitions><tempSensors><sensor name="CLT Mini"><definition temp1="0" value1="32660"/></sensor>'
            '</tempSensors><injectors><injector name="Inj A"><definition data="C12 9C4"/></injector></injectors>'
            "</definitions>", encoding="utf-8")
        (self.v2 / "XML" / "Sensors.xml").write_text(
            '<definitions><tempSensors><sensor name="CLT Mini"><definition temp1="0" value1="32660"/></sensor>'
            '<sensor name="Only V2"><definition temp1="1" value1="2"/></sensor></tempSensors></definitions>',
            encoding="utf-8")

    def test_triggers(self):
        code, out = run_tool("presets", "--client", str(self.v3), "--client", str(self.v2), "--kind", "triggers")
        self.assertEqual(code, 0, out)
        self.assertIn("VW Test: firing order 1-5-3-6-2-4; numCylinders = 6; primTrigerType = Toothed wheel with 2 "
                      "missing teeth; numTeeth = 60; primTrigSensorType = Hall / Optical sensor", out)
        self.assertIn("tables: mapSensorCal 2x1", out)
        self.assertIn('note: version="1.0" matches no definition file', out)

    def test_dbw(self):
        code, out = run_tool("presets", "--client", str(self.v3), "--client", str(self.v2), "--kind", "dbw")
        self.assertEqual(code, 0, out)
        self.assertIn("no throttle presets (XML/dbw holds only autotune.definition", out)
        self.assertIn("BOSCH 1.emub: etcIdleRange = 3.0 %; dbwType = 0", out)

    def test_sensors_and_search(self):
        code, out = run_tool("presets", "--client", str(self.v3), "--client", str(self.v2), "--kind", "sensors")
        self.assertIn("tempSensors: CLT Mini: temp1=0, value1=32660", out)
        self.assertIn("injectors: Inj A: data=C12 9C4", out)
        self.assertIn("tempSensors: Only V2: temp1=1, value1=2", out)
        self.assertEqual(out.count("CLT Mini"), 1)
        self.assertIn("(1 entry identical to a client listed above, not repeated)", out)
        code, out = run_tool("presets", "--client", str(self.v3), "--search", "inj a")
        self.assertIn("Inj A", out)
        self.assertNotIn("VW Test", out)
        code, out = run_tool("presets", "--client", str(self.v3), "--search", "nothing-like-this")
        self.assertEqual(code, 1)

    def test_needs_client(self):
        code, out = run_tool("presets")
        self.assertEqual(code, 2)
        self.assertIn("needs --client", out)


if __name__ == "__main__":
    unittest.main()
