"""Tests for the MaxxECU tune parser on a small synthetic file."""

from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_save as save  # noqa: E402

TUNE = """<?xml version="1.0" encoding="utf-16"?>
<MaxxECUSettingsFile>
  <Fileinfo>
    <Softwareversion>1.162</Softwareversion>
    <EcuHWType>RACE</EcuHWType>
  </Fileinfo>
  <ECUSettingsItem name="Revlimit RPM">7000</ECUSettingsItem>
  <ECUSettingsItem name="Curve A">1,2.5,0.00001</ECUSettingsItem>
  <ECUSettingsItem name="CANInVal 1 TextName">Oil &amp; gas</ECUSettingsItem>
  <DynamicTable name="VE Table 1 data" AxisPageMemAddr="500" tableSettingsBits="0">
    <DynamicTableAxis name="X" AxisCellCount="3" AxisDataSource="61" StepMode="False">1000,2000,3000</DynamicTableAxis>
    <DynamicTableAxis name="Y" AxisCellCount="2" AxisDataSource="20" StepMode="False">50,100</DynamicTableAxis>
    <DynamicTableAxis name="Z" AxisCellCount="2" AxisDataSource="246" StepMode="False">0,85</DynamicTableAxis>
    <DynamicTableData XSize="3" YSize="2" DynamicMemoryAddress="1">40,50,60
70,80,90</DynamicTableData>
    <DynamicTableData XSize="3" YSize="2" DynamicMemoryAddress="2">41,51,61
71,81,1E-05</DynamicTableData>
  </DynamicTable>
  <MiniScript name="Math 1 Script"><ByteCode></ByteCode><ScriptText>rpm*2</ScriptText></MiniScript>
  <MiniScript name="Math 2 Script"><ByteCode></ByteCode><ScriptText>
</ScriptText></MiniScript>
</MaxxECUSettingsFile>""".replace("\n", "\r\n")


class SaveTest(unittest.TestCase):
    def setUp(self):
        self.tune = save.parse(TUNE.encode("latin-1"))
        self.ve = self.tune.table("VE Table 1")

    def test_reads_settings_info_and_scripts(self):
        self.assertEqual(self.tune.info["EcuHWType"], "RACE")
        self.assertEqual(self.tune.number("Revlimit RPM"), 7000)
        self.assertEqual(self.tune.numbers("Curve A"), [1, 2.5, 0.00001])
        self.assertEqual(self.tune.items["CANInVal 1 TextName"], "Oil & gas")
        self.assertEqual(self.tune.scripts, {"Math 1 Script": "rpm*2"})

    def test_reads_every_block_of_a_4d_table(self):
        self.assertEqual(self.ve.shape, (2, 2, 3))
        self.assertEqual(self.ve.data[1][0], [41, 51, 61])
        self.assertEqual((self.ve.x.source, self.ve.y.source, self.ve.z.source), (61, 20, 246))

    def test_lookup_interpolates_and_holds_edges(self):
        self.assertAlmostEqual(self.ve.lookup(1500, 75, 0), 60)
        self.assertAlmostEqual(self.ve.lookup(1000, 50, 42.5), 40.5)
        self.assertEqual(self.ve.lookup(9000, 10, -5), 60)

    def test_unchanged_table_keeps_the_text(self):
        self.assertEqual(save.set_table(self.tune.text, self.ve), self.tune.text)

    def test_edit_changes_only_its_block(self):
        self.ve.data[0][1][2] = 91.25
        text = save.set_table(self.tune.text, self.ve)
        self.assertEqual(text, self.tune.text.replace("70,80,90<", "70,80,91.25<"))
        self.assertIn("71,81,1E-05<", text)

    def test_set_item_escapes_and_is_exact(self):
        text = save.set_item(self.tune.text, "CANInVal 1 TextName", "A < B")
        self.assertEqual(save.parse(text.encode("latin-1")).items["CANInVal 1 TextName"], "A < B")
        with self.assertRaises(save.SaveError):
            save.set_item(self.tune.text, "Revlimit", "1")

    def test_rev_limit_comes_from_the_table_in_table_mode(self):
        self.assertEqual(save.rev_limit(self.tune), ("Revlimit RPM", 7000))
        self.tune.items["Revlimit Rpm Type"] = "2"
        self.tune.tables["RevLimit Table data"] = self.ve
        self.assertEqual(save.rev_limit(self.tune), ("RevLimit Table", 90))

    def test_resizing_is_refused(self):
        self.ve.x.values.append(4000)
        with self.assertRaises(save.SaveError):
            save.set_table(self.tune.text, self.ve)

    def test_numbers_are_written_like_mtune(self):
        self.assertEqual([save.number_text(v) for v in (7000.0, 0.1 + 0.2, 0.00001, -0.0)],
                         ["7000", "0.3", "1E-05", "0"])

    def test_bad_files_are_refused(self):
        for text in ("no xml", "<msq/>", TUNE.replace("<MaxxECUSettingsFile>", "<!DOCTYPE a><MaxxECUSettingsFile>"),
                     TUNE.replace("40,50,60", "40,50")):
            with self.subTest(text=text[:20]), self.assertRaises(save.SaveError):
                save.parse(text.encode("latin-1"))

    def test_loads_from_a_zip_log_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.MaxxECU-Zip-log"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("a.MaxxECU-log", "RPM [61]\t\r\n")
                archive.writestr("a.MaxxECU-save", TUNE.encode("latin-1"))
            self.assertEqual(save.load(path).number("Revlimit RPM"), 7000)
            with self.assertRaises(FileExistsError):
                save.write(path, "x")


if __name__ == "__main__":
    unittest.main()
