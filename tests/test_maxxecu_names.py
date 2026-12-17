"""Schema check of the MaxxECU name dictionary that the scripts fall back to."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

NAMES = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts/maxxecu_names.json"
SETTING_BASIS = {"help", "inferred"}
CHANNEL_BASIS = {"log", "maps", "help", "mtune", "inferred"}
PAGE = re.compile(r"^[a-z0-9_]+(-[a-z0-9_]+)*$")


class NamesSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(NAMES.read_text(encoding="utf-8"))

    def check_common(self, where: str, entry: dict, keys: set[str]) -> None:
        self.assertLessEqual(set(entry), keys, where)
        for key in ("label", "page", "unit", "basis"):
            self.assertIsInstance(entry.get(key), str, f"{where}: {key}")
        self.assertIn(entry["basis"], SETTING_BASIS, where)
        self.assertRegex(entry["page"], PAGE, where)
        self.assertLess(len(entry.get("note", "")), 160, where)

    def test_top_level(self) -> None:
        self.assertLessEqual({"settings", "tables", "channels"}, set(self.data))
        self.assertGreater(len(self.data["settings"]), 200)
        self.assertEqual(len(self.data["tables"]), 376)
        self.assertGreater(len(self.data["channels"]), 150)

    def test_settings(self) -> None:
        keys = {"label", "page", "unit", "note", "values", "values_basis", "evidence", "basis"}
        for name, entry in self.data["settings"].items():
            where = f"setting {name}"
            self.check_common(where, entry, keys)
            self.assertNotIn(" data", name, where)
            values = entry.get("values", {})
            self.assertIsInstance(values, dict, where)
            for number, text in values.items():
                self.assertRegex(number, r"^-?\d+$", where)
                self.assertTrue(text, where)
            if "values_basis" in entry:
                self.assertIn(entry["values_basis"], SETTING_BASIS, where)
                self.assertTrue(values, f"{where}: values_basis without values")
                self.assertTrue(entry.get("evidence"), f"{where}: inferred values need evidence")

    def test_index_placeholder(self) -> None:
        for name in self.data["settings"]:
            self.assertNotRegex(name.replace("{n}", ""), r"[{}]", name)

    def test_tables(self) -> None:
        keys = {"label", "page", "unit", "x", "y", "z", "size", "note", "basis"}
        for name, entry in self.data["tables"].items():
            where = f"table {name}"
            self.assertFalse(name.endswith(" data"), where)
            self.check_common(where, entry, keys)
            self.assertIsInstance(entry["x"], str, where)
            self.assertIsInstance(entry["y"], str, where)
            if "size" in entry:
                self.assertRegex(entry["size"], r"^\d+x\d+(x\d+)?$", where)

    def test_channels(self) -> None:
        for number, entry in self.data["channels"].items():
            where = f"channel {number}"
            self.assertRegex(number, r"^\d+$", where)
            self.assertLessEqual(set(entry), {"name", "unit", "basis", "values", "note"}, where)
            self.assertTrue(entry["name"], where)
            self.assertIsInstance(entry["unit"], str, where)
            self.assertIn(entry["basis"], CHANNEL_BASIS, where)
            for code in entry.get("values", {}):
                self.assertRegex(code, r"^-?\d+$", where)

    def test_known_ids(self) -> None:
        """IDs read from the header of a real log must keep their names."""
        channels = self.data["channels"]
        for number, name in {"61": "RPM", "20": "MAP", "19": "Throttle position", "5": "Lambda",
                             "584": "Fuel cut reason", "585": "Ignition cut reason"}.items():
            self.assertEqual(channels[number]["name"], name)


if __name__ == "__main__":
    unittest.main()
