"""Tests for emupro_basemap.py on a synthetic client folder with one base map and one preset."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/emu-pro/scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_basemap as tool  # noqa: E402
from test_emupro_defs import build_client, run_tool  # noqa: E402


class BasemapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.client = str(build_client(Path(cls.temp.name) / "client"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_tool(self, *args: str) -> tuple:
        return run_tool(tool.main, *args)

    def test_list(self):
        code, out = self.run_tool("list", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("Test Four  (file Test Four - v1.1.emupro-basemap)", out)
        self.assertIn("fueling PORT, requires client 261.0", out)
        self.assertIn("ECU: EMU_PRO variants 16 (manifest), firmware 261.0", out)
        self.assertIn("project: A -> A/A_Base.emupro + parts Vehicle\\Car", out)
        self.assertIn("option Gearbox: Manual (Manual_v1)", out)
        self.assertIn("add-on device: Helper Box firmware 2.0", out)
        self.assertIn("variant 8, 4 cylinders, 2000 ccm", out)
        self.assertNotIn("(manifest says", out)
        self.assertEqual(out.count("variant: manifest says PRO-16, project says variant 8"), 2)  # one per project
        self.assertIn("firing order: Cyl 1, Cyl 3, Cyl 4, Cyl 2", out)
        self.assertIn("rail 1 injection: Manifold", out)

    def test_show(self):
        code, out = self.run_tool("show", "four", "--client", self.client)
        self.assertEqual(code, 0)
        self.assertIn("** Test map **", out)
        self.assertIn("Extra/part.emupropart", out)
        code, out = self.run_tool("show", "nothing", "--client", self.client)
        self.assertEqual(code, 1)

    def test_rank(self):
        code, out = self.run_tool("rank", "--cylinders", "4", "--firing-order", "1-3-4-2", "--fueling", "PORT",
                                  "--displacement", "2000", "--client", self.client)
        self.assertEqual(code, 0)
        first = out.splitlines()[1]
        self.assertTrue(first.startswith(" 4.0  Test Four :: A/A_Base.emupro"), first)
        self.assertIn("firing order 1-2-4-2: no", out)  # project B has another order
        code, out = self.run_tool("rank", "--client", self.client)
        self.assertEqual(code, 2)

    def test_injectors(self):
        code, out = self.run_tool("injectors", "--client", self.client, "--search", "alt456")
        self.assertEqual(code, 0)
        self.assertIn("TEST123: Maker M-1; engine X9; car Testcar; equivalents ALT456", out)
        self.assertIn("values encrypted", out)
        self.assertIn("cannot be read here", out)
        code, out = self.run_tool("injectors", "--client", self.client, "--search", "zzz")
        self.assertEqual(code, 1)

    def test_no_source(self):
        code, out = self.run_tool("list")
        self.assertEqual(code, 2)
        self.assertIn("--client", out)


    def test_rank_compares_raw_firing_order_without_client(self):
        folder = str(Path(self.client) / "Resources/Content/BASE_MAPS")
        code, out = self.run_tool("rank", "--firing-order", "1-3-4-2", "--folder", folder)
        self.assertEqual(code, 0, out)
        self.assertIn("firing order 1-3-4-2: yes", out)
        self.assertIn("firing order 1-2-4-2: no", out)

    def test_member_size_cap(self):
        import emupro_defs as ed
        with mock.patch.object(ed, "MAX_BYTES", 10):
            code, out = self.run_tool("list", "--client", self.client)
        self.assertEqual(code, 2, out)
        self.assertIn("member manifest.xml larger than", out)

    def test_variant_mismatch_line(self):
        line = ("variant: manifest says PRO-16, project says variant 8; which one the client uses on load is not "
                "documented [pdf: guide p7-p8], check with emupro_project.py check")
        for args in (("list",), ("show", "four"), ("rank", "--variant", "8")):
            code, out = self.run_tool(*args, "--client", self.client)
            self.assertEqual(code, 0, out)
            self.assertIn(line, out, args)
            self.assertNotIn("project decides", out)
        m = tool.BaseMap(Path("x"), {}, "", {"variants": "8"}, "", [], [], [], "", [])
        self.assertIsNone(tool.variant_note(m, tool.ProjectFacts("p", variant="8")))
        self.assertIsNone(tool.variant_note(m, tool.ProjectFacts("p", variant="")))

    def test_script_writes_no_bytecode(self):
        import shutil
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            for name in ("emupro_basemap.py", "emupro_defs.py"):
                shutil.copy(SCRIPTS / name, d)
            env = {k: v for k, v in __import__("os").environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
            run = subprocess.run([sys.executable, str(Path(d) / "emupro_basemap.py"), "--help"], env=env,
                                 capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertFalse((Path(d) / "__pycache__").exists())


if __name__ == "__main__":
    unittest.main()
