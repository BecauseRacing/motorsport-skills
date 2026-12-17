import unittest

from support import RepoTestCase

import sync_shared


class SyncSharedTest(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.source = self.write("shared/scripts/tool.py", "print('v1')\n")
        self.declare('acme-one = ["tool.py"]')
        self.copy = self.skill("acme-one") / "scripts" / "tool.py"

    def declare(self, line: str) -> None:
        self.write("shared/scripts.toml", f"[skills]\n{line}\n")

    def test_copies_to_declaring_skill_only(self):
        other = self.skill("acme-two")
        self.assertEqual(self.run_tool(sync_shared)[0], 0)
        self.assertEqual(self.copy.read_text(), "print('v1')\n")
        self.assertFalse((other / "scripts").exists())
        self.assertEqual(self.run_tool(sync_shared, "--check")[0], 0)

    def test_check_fails_on_missing_copy_without_writing(self):
        code, output = self.run_tool(sync_shared, "--check")
        self.assertEqual(code, 1)
        self.assertIn("acme-one/scripts/tool.py: missing or differs", output)
        self.assertFalse(self.copy.exists())

    def test_check_fails_on_edited_copy_and_sync_restores_it(self):
        self.run_tool(sync_shared)
        self.copy.write_text("edited\n")
        self.assertEqual(self.run_tool(sync_shared, "--check")[0], 1)
        self.run_tool(sync_shared)
        self.assertEqual(self.copy.read_text(), "print('v1')\n")

    def test_check_fails_when_executable_bit_is_lost(self):
        self.source.chmod(0o755)
        self.run_tool(sync_shared)
        self.copy.chmod(0o644)
        self.assertEqual(self.run_tool(sync_shared, "--check")[0], 1)

    def test_undeclared_copy_fails_check_and_is_removed(self):
        self.run_tool(sync_shared)
        own = self.write("plugins/ecu/skills/acme-one/scripts/own.py", "own\n")
        self.declare("")
        code, output = self.run_tool(sync_shared, "--check")
        self.assertEqual(code, 1)
        self.assertIn("not declared", output)
        self.run_tool(sync_shared)
        self.assertFalse(self.copy.exists())
        self.assertTrue(own.exists(), "a skill's own script must be left alone")

    def test_unknown_skill_fails(self):
        self.declare('nope = ["tool.py"]')
        code, output = self.run_tool(sync_shared)
        self.assertEqual(code, 1)
        self.assertIn("no skill named 'nope'", output)

    def test_unknown_or_escaping_script_fails(self):
        for script in ("nope.py", "../scripts.toml"):
            with self.subTest(script=script):
                self.declare(f'acme-one = ["{script}"]')
                code, output = self.run_tool(sync_shared)
                self.assertEqual(code, 1)
                self.assertIn("is not in shared/scripts/", output)

    def test_invalid_toml_fails(self):
        self.declare("acme-one = [")
        self.assertEqual(self.run_tool(sync_shared, "--check")[0], 1)


if __name__ == "__main__":
    unittest.main()
