"""Tests for maxxecu_tune.py on small synthetic tunes and a synthetic MTune folder."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_save as save  # noqa: E402
import maxxecu_tune as tool  # noqa: E402

TUNE = """<?xml version="1.0" encoding="utf-16"?>
<MaxxECUSettingsFile>
  <Fileinfo>
    <Softwareversion>1.162</Softwareversion>
    <ECUFWVersion>1.162</ECUFWVersion>
    <ECUSerial>ABC</ECUSerial>
    <EcuHWType>RACE</EcuHWType>
    <Edittime>2026-01-01 10:00:00</Edittime>
  </Fileinfo>
  <ECUSettingsItem name="Engine Cylcount">4</ECUSettingsItem>
  <ECUSettingsItem name="Engine Volume">2000</ECUSettingsItem>
  <ECUSettingsItem name="Engine Fireorder 1">0</ECUSettingsItem>
  <ECUSettingsItem name="Engine Fireorder 2">2</ECUSettingsItem>
  <ECUSettingsItem name="Engine Fireorder 3">3</ECUSettingsItem>
  <ECUSettingsItem name="Engine Fireorder 4">1</ECUSettingsItem>
  <ECUSettingsItem name="Engine Fireorder 5">255</ECUSettingsItem>
  <ECUSettingsItem name="Ign Method">1</ECUSettingsItem>
  <ECUSettingsItem name="Fuel StoichAFR">147</ECUSettingsItem>
  <ECUSettingsItem name="Fuel InjectorPredef">10001</ECUSettingsItem>
  <ECUSettingsItem name="Fuel Injflow">550</ECUSettingsItem>
  <ECUSettingsItem name="Fuel Injdeadtime BattVPt">8,10,12,14,16,18</ECUSettingsItem>
  <ECUSettingsItem name="Fuel Injdeadtime TimePt">1.5,1.2,1,0.8,0.7,0.6</ECUSettingsItem>
  <ECUSettingsItem name="Revlimit RPM">7000</ECUSettingsItem>
  <ECUSettingsItem name="Revlimit Ctrlrange">300</ECUSettingsItem>
  <ECUSettingsItem name="BoostCut Enable">1</ECUSettingsItem>
  <ECUSettingsItem name="BoostCut MAP level">250</ECUSettingsItem>
  <ECUSettingsItem name="Launchctrl Enable">0</ECUSettingsItem>
  <ECUSettingsItem name="KnockCtrl Enable">0</ECUSettingsItem>
  <ECUSettingsItem name="Ign Minsparktime">1</ECUSettingsItem>
  <ECUSettingsItem name="Ign Invert">0</ECUSettingsItem>
  <ECUSettingsItem name="IATSensor Predef">1</ECUSettingsItem>
  <ECUSettingsItem name="WarnSys CH1 Index">18</ECUSettingsItem>
  <ECUSettingsItem name="WarnSys CH1 Level1">1020</ECUSettingsItem>
  <ECUSettingsItem name="Trigger Adv Crank Tolerance">6553.5</ECUSettingsItem>
  <ECUSettingsItem name="Idle Stepper Enable">1</ECUSettingsItem>
  <ECUSettingsItem name="GPO 1 Enable">1</ECUSettingsItem>
  <ECUSettingsItem name="BoostCtrl Lvl1 Name">Street</ECUSettingsItem>
  <DynamicTable name="VE Table 1 data" AxisPageMemAddr="500" tableSettingsBits="0">
    <DynamicTableAxis name="X" AxisCellCount="3" AxisDataSource="61" StepMode="False">1000,4000,7000</DynamicTableAxis>
    <DynamicTableAxis name="Y" AxisCellCount="2" AxisDataSource="20" StepMode="False">50,200</DynamicTableAxis>
    <DynamicTableAxis name="Z" AxisCellCount="1" AxisDataSource="246" StepMode="False">0</DynamicTableAxis>
    <DynamicTableData XSize="3" YSize="2" DynamicMemoryAddress="1">40,50,60
70,80,90</DynamicTableData>
  </DynamicTable>
  <DynamicTable name="Lambda Table 1 data" AxisPageMemAddr="501" tableSettingsBits="0">
    <DynamicTableAxis name="X" AxisCellCount="2" AxisDataSource="61" StepMode="False">1000,7000</DynamicTableAxis>
    <DynamicTableAxis name="Y" AxisCellCount="2" AxisDataSource="20" StepMode="False">100,200</DynamicTableAxis>
    <DynamicTableAxis name="Z" AxisCellCount="1" AxisDataSource="246" StepMode="False">0</DynamicTableAxis>
    <DynamicTableData XSize="2" YSize="2" DynamicMemoryAddress="2">1,1
0.8,0.78</DynamicTableData>
  </DynamicTable>
  <DynamicTable name="InjDeadTime Primary Table data" AxisPageMemAddr="502" tableSettingsBits="0">
    <DynamicTableAxis name="X" AxisCellCount="2" AxisDataSource="61" StepMode="False">8,16</DynamicTableAxis>
    <DynamicTableAxis name="Y" AxisCellCount="1" AxisDataSource="499" StepMode="False">300</DynamicTableAxis>
    <DynamicTableAxis name="Z" AxisCellCount="1" AxisDataSource="61" StepMode="False">0</DynamicTableAxis>
    <DynamicTableData XSize="2" YSize="1" DynamicMemoryAddress="3">1.5,0.7</DynamicTableData>
  </DynamicTable>
  <MiniScript name="Math 1 Script"><ByteCode></ByteCode><ScriptText>rpm*2</ScriptText></MiniScript>
</MaxxECUSettingsFile>""".replace("\n", "\r\n")

NAMES = {
    "settings": {
        "Ign Method": {"label": "Ignition system type", "page": "settings-ignition-ignition_settings",
                       "values": {"0": "distributor", "1": "wasted spark", "2": "coil on plug"}},
        "WarnSys CH{n} Level{n}": {"label": "level", "unit": "raw"},
        "Revlimit RPM": {"label": "Rev limit RPM", "unit": "rpm", "page": "settings-limits-rev_limit"},
    },
    "tables": {"InjDeadTime Primary Table": {"x": "battery voltage", "unit": "ms"}},
    "channels": {"61": {"name": "RPM"}, "20": {"name": "MAP"}},
}

DEFS = """<?xml version="1.0" encoding="Windows-1252" ?>
<ECUSettingsDefinitions version="1">
<ECUSetting name="Revlimit RPM" minValue="600" maxValue="18000" scale="1" type="uint16" length="1" address="seq" />
<ECUSetting name="Trigger Toothcount" minValue="1" maxValue="180" scale="1" type="uint8" length="1" address="seq" />
<ECUSetting name="Engine Cylcount" minValue="4" maxValue="12" scale="1" type="uint8" length="1" address="seq" />
<ECUSetting name="BoostCut MAP level" minValue="120" maxValue="2000" scale="0.1" type="uint16" unitClass="abspressure"/>
<ECUSetting name="Ign Minsparktime" minValue="0.1" maxValue="5" scale="0.001" type="uint16" />
<ECUSetting name="Trigger Adv Crank Tolerance" minValue="0" maxValue="100" scale="0.1" type="uint16" />
<ECUSetting name="WarnSys CH1 Level1" scale="1" type="int16" version="1.28" spec="noscalesave"/>
<ECUSetting name="VE Table 1 data" minValue="0" maxValue="250" scale="0.1" type="dynamicTable" length="22,22"/>
</ECUSettingsDefinitions>
"""
RT = """<?xml version="1.0" encoding="Windows-1252" ?>
<ECURealtimeDataDefinitions version="1">
<ECURealtimeGroup groupID="2">
  <ECURealtimeDataItem name="Coolant temp" index="18" unitClass="temp" type="int16" scale="0.1"/>
  <ECURealtimeDataItem name="MAP" index="20" unitClass="abspressure" type="int16" scale="0.1" minValue="0" maxValue="600"/>
  <ECURealtimeDataItem name="Battery" index="21" unit="V" type="int16" scale="0.01" minValue="0" maxValue="25"/>
  <ECURealtimeDataItem name="RPM" index="61" unit="rpm" type="int16" scale="1"/>
</ECURealtimeGroup>
</ECURealtimeDataDefinitions>
"""
HELPDEF = """<?xml version="1.0" encoding="Windows-1252"?>
<MaxxECUHelpfile><HelpDef name="Revlimit RPM">Where the limiter starts.</HelpDef></MaxxECUHelpfile>
"""
INJECTOR = """\ufeff<?xml version="1.0" encoding="Windows-1252" ?>
<PredefFile version="1"><PredefFileIndex>10001</PredefFileIndex><PredefFileClass>Injector</PredefFileClass>
<PredefFileName>Acme 550cc</PredefFileName>
<ECUSettingsItem name="Fuel Injflow">560</ECUSettingsItem></PredefFile>
"""
SENSOR = b"""<?xml version="1.0" encoding="Windows-1252" ?>
<ECUSensorDefinition version="1"><SensorClass>NTC</SensorClass><SensorIndex>1</SensorIndex>
<SensorName>Acme NTC</SensorName><UnitName>\xb0C</UnitName></ECUSensorDefinition>
"""


def with_items(text: str, **items) -> str:
    """TUNE with settings replaced or added; keys use _ for spaces."""
    for key, value in items.items():
        name = key.replace("_", " ")
        new = f'<ECUSettingsItem name="{name}">{value}</ECUSettingsItem>'
        if f'name="{name}">' in text:
            start = text.index(f'<ECUSettingsItem name="{name}">')
            text = text[:start] + new + text[text.index("</ECUSettingsItem>", start) + 18:]
        else:
            text = text.replace("  <MiniScript", f"  {new}\r\n  <MiniScript")
    return text


def with_table(text: str, name: str, x: str, y: str, rows: list, xs: int = 61, ys: int = 20) -> str:
    data = "\r\n".join(",".join(map(str, r)) for r in rows)
    table = (f'  <DynamicTable name="{name} data" AxisPageMemAddr="9" tableSettingsBits="0">\r\n'
             f'    <DynamicTableAxis name="X" AxisCellCount="3" AxisDataSource="{xs}" StepMode="False">{x}</DynamicTableAxis>\r\n'
             f'    <DynamicTableAxis name="Y" AxisCellCount="3" AxisDataSource="{ys}" StepMode="False">{y}</DynamicTableAxis>\r\n'
             '    <DynamicTableAxis name="Z" AxisCellCount="1" AxisDataSource="246" StepMode="False">0</DynamicTableAxis>\r\n'
             f'    <DynamicTableData XSize="3" YSize="3" DynamicMemoryAddress="9">{data}</DynamicTableData>\r\n'
             '  </DynamicTable>\r\n')
    return text.replace("  <MiniScript", table + "  <MiniScript")


def run(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tool.main(list(args))
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.tune = self.write("a.MaxxECU-save", TUNE)
        self.names = self.write("names.json", json.dumps(NAMES))
        self.empty_names = self.write("none.json", "{}")
        # never pick up a real install or the real names file
        self._defaults, tool.MTUNE_DEFAULTS = tool.MTUNE_DEFAULTS, [str(self.dir / "no-such-folder")]
        self.addCleanup(setattr, tool, "MTUNE_DEFAULTS", self._defaults)

    def write(self, name: str, text, data: bytes | None = None) -> str:
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if data is not None else text.encode("latin-1") if "\ufeff" not in text
                         else text.encode("utf-8"))
        return str(path)

    def variant(self, name: str, old: str, new: str) -> str:
        self.assertIn(old, TUNE)
        return self.write(name, TUNE.replace(old, new))

    def mtune(self) -> str:
        root = self.dir / "MTune"
        self.write("MTune/ecuSettingsDefinitions.xml", DEFS)
        self.write("MTune/ecuRealtimeDataDefinitions.xml", RT)
        self.write("MTune/helpDef.eng.xml", HELPDEF)
        self.write("MTune/default.MaxxECU-save", TUNE.replace(">7000</ECUSettingsItem>", ">6500</ECUSettingsItem>"))
        self.write("MTune/predef/10001 - Acme.xml", INJECTOR)
        self.write("MTune/sensors/1 - Acme.xml", "", SENSOR)
        self.write("MTune/BaseMaps/Engine/Acme 2.0 turbo.MaxxECU-save", TUNE)
        self.write("MTune/webhelp/settings-limits-rev_limit.html", "<html><title>Rev limit</title></html>")
        return str(root)


class InfoShowTest(Base):
    def test_info_reports_facts_labels_and_enabled(self):
        code, out, _ = run("info", self.tune, "--names", self.names)
        self.assertEqual(code, 0)
        self.assertIn("full tune", out)
        self.assertIn("1-3-4-2", out)
        self.assertIn("wasted spark", out)
        self.assertIn("AFR 14.7", out)
        self.assertIn("Idle Stepper Enable", out)
        self.assertIn("GPO {n} Enable x1", out)

    def test_info_works_without_names(self):
        code, out, _ = run("info", self.tune, "--names", self.empty_names)
        self.assertEqual(code, 0)
        self.assertIn("Ign Method", out)

    def test_partial_file_is_recognised(self):
        part = self.write("p.MaxxECU-save", TUNE.split("<ECUSettingsItem")[0]
                          + '<ECUSettingsItem name="CANInVal 1 Enable">1</ECUSettingsItem>\r\n</MaxxECUSettingsFile>')
        code, out, _ = run("info", part)
        self.assertIn("PARTIAL", out)

    def test_show_prints_highest_y_first_with_file_rows(self):
        code, out, _ = run("show", self.tune, "ve table 1", "--names", self.names)
        self.assertEqual(code, 0)
        lines = out.splitlines()
        r1 = next(i for i, ln in enumerate(lines) if ln.strip().startswith("r1"))
        r0 = next(i for i, ln in enumerate(lines) if ln.strip().startswith("r0"))
        self.assertLess(r1, r0)
        self.assertIn("RPM [61]", out)
        self.assertIn("MAP [20]", out)

    def test_show_glob_and_json(self):
        code, out, _ = run("show", self.tune, "Engine Fire*", "--json")
        self.assertEqual(set(json.loads(out)), {f"Engine Fireorder {i}" for i in range(1, 6)})

    def test_show_marks_not_set_and_raw_values(self):
        _, out, _ = run("show", self.tune, "Trigger Adv Crank Tolerance", "WarnSys CH1 Level1", "--names", self.names)
        self.assertIn("not set", out)
        self.assertIn("raw channel number of channel 18; scale needs --mtune", out)
        _, out, _ = run("show", self.tune, "WarnSys CH1 Level1", "--mtune", self.mtune())
        self.assertIn("= 102 C on Coolant temp[18]", out)

    def test_dead_time_table_axis_is_battery_voltage(self):
        _, out, _ = run("show", self.tune, "InjDeadTime Primary Table")
        self.assertIn("the axis is battery voltage", out)

    def test_unknown_name_exits_2(self):
        code, _, err = run("show", self.tune, "zzz")
        self.assertEqual(code, 2)
        self.assertIn("no setting", err)


class ExplainTest(Base):
    def test_explain_from_names_file(self):
        code, out, _ = run("explain", "Ign Method", "--names", self.names)
        self.assertEqual(code, 0)
        self.assertIn("[help: settings-ignition-ignition_settings]", out)
        self.assertIn("1 = wasted spark", out)

    def test_template_entry_matches_an_index(self):
        _, out, _ = run("explain", "WarnSys CH1 Level1", "--names", self.names, "--tune", self.tune)
        self.assertIn("entry WarnSys CH{n} Level{n}", out)
        self.assertIn("in tune       1020", out)

    def test_explain_with_mtune_shows_limits_tooltip_and_default(self):
        _, out, _ = run("explain", "Revlimit RPM", "--names", self.empty_names, "--mtune", self.mtune())
        self.assertIn("min=600", out)
        self.assertIn("Where the limiter starts.", out)
        self.assertIn("default       6500", out)

    def test_explain_without_any_source_is_bad_input(self):
        code, _, err = run("explain", "Revlimit RPM", "--names", self.empty_names)
        self.assertEqual(code, 2)
        self.assertIn("neither --tune nor --mtune", err)


class DiffTest(Base):
    def test_diff_groups_changes_and_ignores_edit_time(self):
        b = self.write("b.MaxxECU-save", TUNE.replace("2026-01-01 10:00:00", "2026-02-02 10:00:00")
                       .replace(">7000<", ">7200<").replace("70,80,90", "70,85,90")
                       .replace('  <ECUSettingsItem name="Idle Stepper Enable">1</ECUSettingsItem>\r\n', ""))
        code, out, _ = run("diff", self.tune, b)
        self.assertEqual(code, 0)
        self.assertNotIn("Edittime", out)
        self.assertIn("[Revlimit]", out)
        self.assertIn("Revlimit RPM: 7000 -> 7200", out)
        self.assertIn("r1 c1 (x=4000, y=200): 80 -> 85", out)
        self.assertIn("only in A (1", out)

    def test_defaults_lists_changes_from_default_tune(self):
        code, out, _ = run("defaults", self.tune, "--mtune", self.mtune())
        self.assertEqual(code, 0)
        self.assertIn("Revlimit 1", out)  # summary per group first
        self.assertNotIn("6500 -> 7000", out)
        code, out, _ = run("defaults", self.tune, "--mtune", self.mtune(), "--only", "Revlimit")
        self.assertIn("Revlimit RPM: 6500 -> 7000", out)

    def test_diff_only_keeps_prefix_and_glob_matches(self):
        b = self.write("b.MaxxECU-save", TUNE.replace(">7000<", ">7200<").replace("70,80,90", "70,85,90")
                       .replace('Volume">2000<', 'Volume">1998<'))
        code, out, _ = run("diff", self.tune, b, "--only", "revlimit,VE*")
        self.assertIn("Revlimit RPM: 7000 -> 7200", out)
        self.assertIn("[table] VE Table 1", out)
        self.assertNotIn("Engine Volume", out)
        code, out, _ = run("diff", self.tune, b, "--only", "Engine")
        self.assertIn("Engine Volume", out)
        self.assertNotIn("Revlimit", out)

    def test_origin_finds_the_closest_vendor_file(self):
        mt = self.mtune()
        self.write("MTune/BaseMaps/Engine/Far away.MaxxECU-save",
                   with_items(TUNE, Engine_Volume=3000, Fuel_Injflow=1000, Revlimit_Ctrlrange=200).replace("70,80,90", "1,2,3"))
        mine = self.write("mine.MaxxECU-save", TUNE.replace(">7000<", ">7100<"))
        code, out, _ = run("origin", mine, "--mtune", mt)
        self.assertEqual(code, 0)
        lines = [ln for ln in out.splitlines() if "settings" in ln and "cells" in ln and "BaseMaps" in ln or
                 "default" in ln and "cells" in ln]
        self.assertIn("Acme 2.0 turbo", lines[0])
        self.assertIn("     1 settings      0 cells", lines[0])
        self.assertIn("Next: maxxecu_tune.py diff", out)

    def test_origin_skips_unused_and_never_written_fields(self):
        a = save.parse(with_items(TUNE, Trigger_Wheeltype=22, Trigger_Toothcount=60).encode("latin-1"))
        b = save.parse(with_items(TUNE, Trigger_Wheeltype=22, Trigger_Toothcount=12,
                                  Trigger_Adv_Crank_Tolerance=90).encode("latin-1"))
        self.assertEqual(tool.distance(a, b), (0, 0))  # unused teeth; 6553.5 = never written


class CheckTest(Base):
    def ids(self, path: str, *extra: str) -> set:
        code, out, _ = run("check", path, "--json", "--all", "--names", self.names, *extra)
        return {f["id"] for f in json.loads(out)["findings"]}

    def test_clean_tune_has_no_errors(self):
        code, out, _ = run("check", self.tune, "--names", self.names)
        self.assertEqual(code, 0, out)
        self.assertIn("not checked:", out)

    def test_bad_firing_order_is_an_error(self):
        bad = self.variant("b.MaxxECU-save", 'Fireorder 4">1<', 'Fireorder 4">2<')
        code, _, _ = run("check", bad)
        self.assertEqual(code, 1)
        self.assertIn("firing-order", self.ids(bad))

    def test_axis_and_lean_boost_and_deadtime(self):
        bad = self.write("b.MaxxECU-save", TUNE.replace("1000,4000,7000", "1000,4000,3000")
                         .replace("0.8,0.78", "1.02,0.78").replace("1.5,0.7", "0.7,1.5")
                         .replace("1.5,1.2,1,0.8", "1.5,1.2,1.3,0.8"))
        ids = self.ids(bad)
        self.assertTrue({"axis-order", "lambda-lean-boost", "deadtime-rises"} <= ids, ids)

    def test_outputs_over_four_and_duplicate_ain(self):
        extra = "".join(f'  <ECUSettingsItem name="GPO PinFunc AUX {i}">107</ECUSettingsItem>\r\n' for i in range(1, 6))
        extra += "".join(f'  <ECUSettingsItem name="USERAIN {i} Class">202</ECUSettingsItem>\r\n' for i in (1, 2))
        bad = self.write("b.MaxxECU-save", TUNE.replace("  <MiniScript", extra + "  <MiniScript"))
        self.assertTrue({"output-over-4", "ain-class-twice"} <= self.ids(bad))

    def test_boost_cut_above_internal_sensor_and_off(self):
        hi = self.variant("b.MaxxECU-save", ">250<", ">450<")
        self.assertIn("boost-cut-above-sensor", self.ids(hi))
        off = self.variant("c.MaxxECU-save", 'BoostCut Enable">1<', 'BoostCut Enable">0<')
        self.assertIn("boost-cut-off", self.ids(off))

    def test_launch_above_revlimit(self):
        bad = TUNE.replace('Launchctrl Enable">0<', 'Launchctrl Enable">1<').replace(
            "  <MiniScript", '  <ECUSettingsItem name="Launchctrl RPM Limit">7500</ECUSettingsItem>\r\n  <MiniScript')
        self.assertIn("launch-above-revlimit", self.ids(self.write("b.MaxxECU-save", bad)))

    def test_wasted_spark_on_one_cylinder_uses_names_option(self):
        bad = self.variant("b.MaxxECU-save", 'Cylcount">4<', 'Cylcount">1<')
        self.assertIn("wasted-1cyl", self.ids(bad))

    def test_can_output_inside_default_protocol_range(self):
        can = ('  <ECUSettingsItem name="CAN Protocol MaxxECU">2</ECUSettingsItem>\r\n'
               '  <ECUSettingsItem name="CANOutVal 1 Enable">1</ECUSettingsItem>\r\n'
               f'  <ECUSettingsItem name="CANOutVal 1 MsgID">{0x538}</ECUSettingsItem>\r\n')
        bad = self.write("b.MaxxECU-save", TUNE.replace("  <MiniScript", can + "  <MiniScript"))
        self.assertIn("can-default-overlap", self.ids(bad))

    def test_unused_fields_are_labelled_and_not_used(self):
        idle = self.write("b.MaxxECU-save", with_items(TUNE, Trigger_Wheeltype=34, Trigger_Toothcount=60,
                                                        Trigger_Missingtoothcount=0, Ign_Dwellmode=2, Ign_Dwelltime=3))
        code, out, _ = run("info", idle, "--names", self.names)
        self.assertIn("Trigger Toothcount", out)
        self.assertRegex(out, r"Trigger Toothcount +60 +\(UNUSED: Trigger Wheeltype=34")
        self.assertRegex(out, r"Ign Dwelltime +3 +\(UNUSED: Ign Dwellmode=2")
        code, out, _ = run("show", idle, "Trigger Missingtoothcount", "--json")
        self.assertIn("Trigger Wheeltype=34", json.loads(out)["Trigger Missingtoothcount"]["unused"])
        self.assertNotIn("trigger-teeth", self.ids(idle))  # the 0 is not read under another decoder
        live = self.write("c.MaxxECU-save", with_items(TUNE, Trigger_Wheeltype=1, Trigger_Toothcount=60,
                                                        Trigger_Missingtoothcount=0))
        self.assertIn("trigger-teeth", self.ids(live))

    def test_equal_axis_neighbours_are_not_an_error(self):
        flat = self.variant("b.MaxxECU-save", "1000,4000,7000", "1000,4000,4000")
        self.assertNotIn("axis-order", self.ids(flat))  # 10 vendor maps hold equal neighbours

    def test_spark_spike_needs_all_neighbours(self):
        rows = [[10, 12, 14], [12, 14, 16], [14, 16, 18]]
        smooth = self.write("b.MaxxECU-save", with_table(TUNE, "IgnAdv Table 1", "1000,4000,7000", "50,100,200", rows))
        self.assertNotIn("spark-spike", self.ids(smooth))
        rows[1][1] += 15
        spike = self.write("c.MaxxECU-save", with_table(TUNE, "IgnAdv Table 1", "1000,4000,7000", "50,100,200", rows))
        self.assertIn("spark-spike", self.ids(spike))

    def test_dead_time_in_microseconds_is_an_error(self):
        bad = self.variant("b.MaxxECU-save", "1.5,1.2,1,0.8,0.7,0.6", "1500,1200,1000,800,700,600")
        code, _, _ = run("check", bad)
        self.assertEqual(code, 1)
        self.assertIn("deadtime-range", self.ids(bad))

    def test_launch_rules(self):
        sign = with_items(TUNE, Launchctrl_Enable=1, Launchctrl_Retard_Mode=1, Launchctrl_Ign_Trim=20,
                          Launchctrl_RPM_Limit=4000)
        self.assertIn("launch-retard-sign", self.ids(self.write("a1.MaxxECU-save", sign)))
        sec = with_items(sign, Revlimit_Rpm_Type=1, Revlimit_Secondary_RPM=3500)
        self.assertIn("secondary-below-launch", self.ids(self.write("a2.MaxxECU-save", sec)))
        single = with_items(sec, Revlimit_Rpm_Type=0)  # the secondary limit is then unused
        self.assertNotIn("secondary-below-launch", self.ids(self.write("a3.MaxxECU-save", single)))
        # table mode: Revlimit RPM (7000) is unused, the table top (3800) counts
        table = with_table(with_items(single, Revlimit_Rpm_Type=2), "RevLimit Table", "0,50,100", "0,1,2",
                           [[3800] * 3] * 3, xs=18, ys=19)
        self.assertIn("launch-above-revlimit", self.ids(self.write("a4.MaxxECU-save", table)))

    def test_hardware_and_sensor_rules(self):
        sport = self.write("a1.MaxxECU-save", with_items(TUNE.replace(">RACE<", ">SPORT<"), KnockCtrl_Enable=1,
                                                          KnockCtrl_Diameter=86))
        self.assertIn("knock-no-input", self.ids(sport))
        race = self.write("a2.MaxxECU-save", with_items(TUNE, KnockCtrl_Enable=1, KnockCtrl_Diameter=86))
        self.assertNotIn("knock-no-input", self.ids(race))
        oil = with_items(TUNE, OilPressureCut_Enable=1)
        self.assertIn("oil-cut-no-sensor", self.ids(self.write("a3.MaxxECU-save", oil)))
        oil = with_items(oil, USERAIN_1_Class=150)
        self.assertNotIn("oil-cut-no-sensor", self.ids(self.write("a4.MaxxECU-save", oil)))
        flex = with_items(TUNE, Fuel_StoichAFR=1)
        self.assertIn("flex-no-sensor", self.ids(self.write("a5.MaxxECU-save", flex)))
        flex = with_items(flex, **{"Pulse_1_PinFunc": 112})
        self.assertNotIn("flex-no-sensor", self.ids(self.write("a6.MaxxECU-save", flex)))
        ext = with_items(TUNE, BoostCut_MAP_level=450, USERAIN_2_Class=100)  # external MAP sensor
        self.assertNotIn("boost-cut-above-sensor", self.ids(self.write("a7.MaxxECU-save", ext)))
        fs = with_items(TUNE, IATSensor_Failsafe=0)
        self.assertIn("failsafe-off", self.ids(self.write("a8.MaxxECU-save", fs)))

    def test_actuator_and_lambda_rules(self):
        dbw = with_items(TUNE, DBW_Enable=1, DBW_P_Gain=0, DBW_I_Gain=0, DBW_D_Gain=0)
        self.assertIn("dbw-pid-zero", self.ids(self.write("a1.MaxxECU-save", dbw)))
        vvt = with_items(TUNE, VVT1_Enable=1, **{"CamPos_1_Enable": 0})
        self.assertIn("vvt-no-cam", self.ids(self.write("a2.MaxxECU-save", vvt)))
        rows = [[30] * 3, [30] * 3, [100] * 3]
        lam = with_table(with_items(TUNE, Lambdareg_Type=2), "Lambda max corr Table", "1000,4000,7000", "50,100,200", rows)
        self.assertIn("lambda-corr-limit", self.ids(self.write("a3.MaxxECU-save", lam)))
        lam = with_items(lam, Lambdareg_Type=0)
        self.assertNotIn("lambda-corr-limit", self.ids(self.write("a4.MaxxECU-save", lam)))

    def test_warning_level_typed_in_degrees(self):
        level = {"WarnSys_Enable": 1, "WarnSys_CH1_Index": 18, "WarnSys_CH1_LowHigh": 1, "WarnSys_CH1_Level2": 1050}
        bad = with_items(TUNE, **level, WarnSys_CH1_Level1=108)
        self.assertIn("warning-level-raw", self.ids(self.write("w1.MaxxECU-save", bad)))
        good = with_items(TUNE, **level, WarnSys_CH1_Level1=1020)
        self.assertNotIn("warning-level-raw", self.ids(self.write("w2.MaxxECU-save", good)))

    def test_lambda_leaner_with_boost_and_high_lambda_in_boost(self):
        good = with_table(TUNE.replace("Lambda Table 1", "Old Lambda"), "Lambda Table 1", "1000,4000,7000",
                          "100,180,220", [[0.86] * 3, [0.8] * 3, [0.78] * 3])
        found = self.ids(self.write("g.MaxxECU-save", good))
        self.assertFalse({"lambda-leaner-with-boost", "lambda-high-boost"} & found)
        bad = with_table(TUNE.replace("Lambda Table 1", "Old Lambda"), "Lambda Table 1", "1000,4000,7000",
                         "120,180,220", [[0.86] * 3, [0.95] * 3, [0.95] * 3])
        found = self.ids(self.write("b.MaxxECU-save", bad))
        self.assertTrue({"lambda-leaner-with-boost", "lambda-high-boost"} <= found)

    def test_cop_on_missing_tooth_without_home_is_error_21(self):
        t = with_items(TUNE, Trigger_Wheeltype=1, Ign_Method=2, **{"Trigger_Missing_tooth_Camsync": 0})
        self.assertIn("sequential-no-home", self.ids(self.write("s.MaxxECU-save", t)))
        t = with_items(t, **{"Trigger_Missing_tooth_Camsync": 1})
        self.assertNotIn("sequential-no-home", self.ids(self.write("s2.MaxxECU-save", t)))

    def test_alcohol_stoich_is_named_in_check_and_info(self):
        t = self.write("e.MaxxECU-save", with_items(TUNE, Fuel_StoichAFR=97))
        self.assertIn("alcohol-tables", self.ids(t))
        self.assertNotIn("alcohol-tables", self.ids(self.tune))
        self.assertIn("AFR 9.7, E85", run("info", t)[1])

    def test_boost_target_unit_follows_the_pressure_mode(self):
        t = with_table(with_items(TUNE, ClosedBoost_BoostTablePressureMode=0), "ClosedBoost Target1 Table",
                       "0,50,100", "1000,4000,7000", [[100] * 3] * 3, xs=19, ys=61)
        code, out, _ = run("show", self.write("t.MaxxECU-save", t), "ClosedBoost Target1 Table")
        self.assertIn("kPa abs (target MAP", out)
        t = with_items(t, ClosedBoost_BoostTablePressureMode=2)
        self.assertIn("above current baro", run("show", self.write("t2.MaxxECU-save", t), "ClosedBoost Target1 Table")[1])

    def test_show_says_how_to_narrow(self):
        code, out, _ = run("show", self.tune, "e", "--limit", "2")
        self.assertIn("Narrow it", out)

    def test_rules_that_need_mtune(self):
        mt = self.mtune()
        self.assertFalse({"inj-flow-preset", "axis-source-range"} & self.ids(self.tune, "--mtune", mt))
        half = self.variant("b.MaxxECU-save", 'Injflow">550<', 'Injflow">280<')  # preset is 560
        self.assertIn("inj-flow-preset", self.ids(half, "--mtune", mt))
        battery = self.variant("c.MaxxECU-save", 'AxisCellCount="2" AxisDataSource="20" StepMode="False">50,200',
                               'AxisCellCount="2" AxisDataSource="21" StepMode="False">50,200')
        self.assertIn("axis-source-range", self.ids(battery, "--mtune", mt))

    def test_limits_skip_zero_not_set_and_raw(self):
        mt = self.mtune()
        zero = self.variant("b.MaxxECU-save", 'Ign Minsparktime">1<', 'Ign Minsparktime">0<')
        self.assertNotIn("outside-definition", self.ids(zero, "--mtune", mt, "--limits"))
        hi = self.variant("c.MaxxECU-save", 'Ign Minsparktime">1<', 'Ign Minsparktime">9<')
        self.assertIn("outside-definition", self.ids(hi, "--mtune", mt, "--limits"))
        self.assertNotIn("outside-definition", self.ids(hi, "--mtune", mt))


class ApplyTest(Base):
    def changes(self, data) -> str:
        return self.write(f"c{len(list(self.dir.iterdir()))}.json", json.dumps(data))

    def test_apply_writes_new_file_diff_and_partial(self):
        ch = self.changes({"title": "t", "changes": [
            {"name": "Revlimit RPM", "value": 7200, "reason": "r"},
            {"name": "Fuel Injdeadtime TimePt", "value": [1.6, 1.2, 1, 0.8, 0.7, 0.6]},
            {"name": "VE Table 1", "cells": [{"row": 1, "col": 2, "value": 95.5}]},
            {"name": "BoostCtrl Lvl1 Name", "value": "Bühne"}]})
        out, part = str(self.dir / "o.MaxxECU-save"), str(self.dir / "p.MaxxECU-save")
        code, text, err = run("apply", self.tune, ch, "-o", out, "--partial", part)
        self.assertEqual(code, 0, err)
        self.assertIn("Revlimit RPM: 7000 -> 7200", text)
        self.assertIn("r1 c2 (x=7000, y=200): 90 -> 95.5", text)
        new = save.load(out)
        self.assertEqual(new.number("Revlimit RPM"), 7200)
        self.assertEqual(new.items["BoostCtrl Lvl1 Name"], "Bühne")
        self.assertIn(b"B\xfchne", Path(out).read_bytes())  # Windows code page, like MTune's data files
        raw_old, raw_new = Path(self.tune).read_bytes(), Path(out).read_bytes()
        self.assertEqual(raw_old.count(b"\r\n"), raw_new.count(b"\r\n"))
        p = save.load(part)
        self.assertEqual(set(p.items), {"Revlimit RPM", "Fuel Injdeadtime TimePt", "BoostCtrl Lvl1 Name"})
        self.assertEqual(set(p.tables), {"VE Table 1 data"})
        self.assertEqual(p.info["EcuHWType"], "RACE")
        self.assertTrue(Path(part).read_bytes().startswith(b'<?xml version="1.0" encoding="utf-16"?>\r\n'))

    def test_refusals(self):
        out = str(self.dir / "o.MaxxECU-save")
        for change, msg in (
                ({"name": "Nope", "value": 1}, "no such setting"),
                ({"name": "Math 1 Script", "value": "x"}, "scripts"),
                ({"name": "VE Table 1", "axis": {"x": [1, 2]}}, "resize"),
                ({"name": "VE Table 1", "axis": {"x": [1, 3, 2]}}, "descend"),
                ({"name": "VE Table 1", "cells": [{"row": 5, "col": 0, "value": 1}]}, "outside"),
                ({"name": "VE Table 1", "table": [[1, 2], [3, 4]]}, "size cannot change"),
                ({"name": "Fuel Injdeadtime TimePt", "value": [1, 2]}, "size cannot change"),
                ({"name": "Revlimit RPM", "value": "fast"}, "numeric"),
                ({"name": "Revlimit RPM", "value": True}, "numeric")):
            code, _, err = run("apply", self.tune, self.changes({"changes": [change]}), "-o", out)
            self.assertEqual(code, 2, change)
            self.assertIn(msg, err)
        self.assertFalse(Path(out).exists())

    def test_text_with_comma_cells_and_table_steps_and_unused_note(self):
        comma = self.variant("t.MaxxECU-save", ">Street<", ">Street, dry<")
        ch = self.changes({"changes": [{"name": "BoostCtrl Lvl1 Name", "value": "Wet, slow"}]})
        code, text, err = run("apply", comma, ch, "-o", str(self.dir / "o1.MaxxECU-save"))
        self.assertEqual(code, 0, err)  # a text holding a comma is not a curve
        both = self.changes({"changes": [{"name": "VE Table 1", "cells": [{"row": 0, "col": 0, "value": 1}],
                                          "table": [[1, 2, 3], [4, 5, 6]]}]})
        code, _, err = run("apply", self.tune, both, "-o", str(self.dir / "o2.MaxxECU-save"))
        self.assertEqual(code, 2)
        self.assertIn("not both", err)
        half = self.changes({"changes": [{"name": "Revlimit RPM", "value": 7000.5}]})
        code, _, err = run("apply", self.tune, half, "-o", str(self.dir / "o3.MaxxECU-save"), "--mtune", self.mtune())
        self.assertEqual(code, 2)
        self.assertIn("whole number of steps", err)
        idle = self.write("i.MaxxECU-save", with_items(TUNE, Trigger_Wheeltype=34, Trigger_Toothcount=60))
        ch = self.changes({"changes": [{"name": "Trigger Toothcount", "value": 36}]})
        code, text, _ = run("apply", idle, ch, "-o", str(self.dir / "o4.MaxxECU-save"))
        self.assertEqual(code, 0)
        self.assertIn("UNUSED while Trigger Wheeltype=34", text)

    def test_equal_axis_values_are_accepted_and_rows_match_show(self):
        ch = self.changes({"changes": [{"name": "VE Table 1", "axis": {"x": [1000, 4000, 4000]}},
                                       {"name": "VE Table 1", "cells": [{"row": 1, "col": 0, "value": 77}]}]})
        out = str(self.dir / "o.MaxxECU-save")
        code, _, err = run("apply", self.tune, ch, "-o", out)
        self.assertEqual(code, 0, err)
        code, shown, _ = run("show", out, "VE Table 1")
        self.assertRegex(shown, r"r1 +200 \| +77 +80 +90")  # row 1 = second Y value (200), printed first
        old, new = Path(self.tune).read_bytes(), Path(out).read_bytes()
        self.assertEqual(old.replace(b"1000,4000,7000", b"1000,4000,4000").replace(b"\n70,80", b"\n77,80"), new)

    def test_never_overwrites(self):
        ch = self.changes({"changes": [{"name": "Revlimit RPM", "value": 7100}]})
        code, _, err = run("apply", self.tune, ch, "-o", self.tune)
        self.assertEqual(code, 2)
        self.assertIn("exists", err)

    def test_limits_from_mtune(self):
        mt = self.mtune()
        out = str(self.dir / "o.MaxxECU-save")
        ch = self.changes({"changes": [{"name": "Revlimit RPM", "value": 20000}]})
        code, _, err = run("apply", self.tune, ch, "-o", out, "--mtune", mt)
        self.assertEqual(code, 2)
        self.assertIn("600..18000", err)
        code, text, _ = run("apply", self.tune, ch, "-o", out, "--mtune", mt, "--ignore-limits")
        self.assertEqual(code, 0)
        # option-like settings only get a note: option lists outgrow these limits
        ch = self.changes({"changes": [{"name": "Engine Cylcount", "value": 3}]})
        code, text, _ = run("apply", self.tune, ch, "-o", str(self.dir / "o2.MaxxECU-save"), "--mtune", mt)
        self.assertEqual(code, 0)
        self.assertIn("option number", text)

    def test_raw_setting_prints_its_meaning(self):
        ch = self.changes({"changes": [{"name": "WarnSys CH1 Level1", "value": 1050}]})
        code, text, _ = run("apply", self.tune, ch, "-o", str(self.dir / "o.MaxxECU-save"), "--mtune", self.mtune())
        self.assertEqual(code, 0)
        self.assertIn("RAW channel number (raw channel number = 105 C on Coolant temp[18])", text)

    def test_dry_run_writes_nothing(self):
        ch = self.changes({"changes": [{"name": "Revlimit RPM", "value": 7100}]})
        out = str(self.dir / "o.MaxxECU-save")
        code, text, _ = run("apply", self.tune, ch, "-o", out, "--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(Path(out).exists())


class PresetsTest(Base):
    def test_tune_mode_compares_injector_and_finds_maps(self):
        code, out, _ = run("presets", self.tune, "--mtune", self.mtune())
        self.assertEqual(code, 0)
        self.assertIn("Acme 550cc", out)
        self.assertIn("Fuel Injflow: tune 550  preset 560", out)
        self.assertIn("IATSensor Predef = 1: Acme NTC", out)
        self.assertIn("Acme 2.0 turbo", out)

    def test_word_mode_and_missing_folder(self):
        code, out, _ = run("presets", "rev limit", "--mtune", self.mtune())
        self.assertEqual(code, 0)
        self.assertIn("[help: settings-limits-rev_limit]", out)
        code, _, err = run("presets", "acme")
        self.assertEqual(code, 2)
        self.assertIn("--mtune", err)


class LatinTest(Base):
    def test_cp1252_text_from_windows_is_read(self):
        path = self.write("w.MaxxECU-save", "", TUNE.replace("Street", "Öl \xb0C").encode("cp1252"))
        t = save.load(path)
        self.assertEqual(t.items["BoostCtrl Lvl1 Name"], "Öl °C")
        self.assertEqual(t.encoding, "cp1252")
        code, out, _ = run("info", path)
        self.assertIn("cp1252", out)


class ReviewFixesTest(Base):
    def test_default_protocol_ids_are_the_can_tool_ids(self):
        # v1.3 ends at 0x542 with a hole at 0x529..0x52F and none at 0x53A..0x53F [dbc: 0x520]
        for proto, cid, hit in (("2", 0x53A, False), ("2", 0x540, True), ("1", 0x525, False), ("1", 0x524, True)):
            t = save.parse(with_items(TUNE, CAN_Protocol_MaxxECU=proto, CAN_MaxxecuProt_Bus=0,
                                      CANOutVal_1_Enable=1, CANOutVal_1_MsgID=cid, CANOutVal_1_Bus=0).encode("latin-1"))
            self.assertEqual("can-default-overlap" in [f.id for f in tool.can_checks(t)], hit, (proto, hex(cid)))

    def test_write_into_a_missing_folder_is_one_line_exit_2(self):
        ch = self.write("c.json", json.dumps({"changes": [{"name": "Revlimit RPM", "value": 7100}]}))
        code, _, err = run("apply", self.tune, ch, "-o", str(self.dir / "no" / "o.MaxxECU-save"))
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1, err)

    def test_missing_or_broken_definitions(self):
        root = Path(self.mtune())
        ch = self.write("c.json", json.dumps({"changes": [{"name": "Revlimit RPM", "value": 7100}]}))
        for broken in ("<ECUSettingsDefinitions>", None):
            defs = root / "ecuSettingsDefinitions.xml"
            if broken is None:
                defs.unlink()
            else:
                defs.write_text(broken)
            code, _, err = run("check", self.tune, "--limits", "--mtune", str(root))
            self.assertEqual(code, 2, err)
            self.assertIn("--limits", err)
            code, out, err = run("apply", self.tune, ch, "-o", str(self.dir / "x.MaxxECU-save"), "--dry-run",
                                 "--mtune", str(root))
            self.assertEqual(code, 0, err)
            self.assertIn("limits not checked", out)


if __name__ == "__main__":
    unittest.main()
