import json
import unittest

from support import RepoTestCase

import build_manifests

MARKET = """
[marketplace]
name = "test-market"
display_name = "Test Market"
description = "Market"
repository = "https://example.com/repo"
license = "MIT"
[marketplace.owner]
name = "Owner"
"""
PLUGIN = """
[[plugins]]
name = "{name}"
version = "1.2.3"
display_name = "Plugin"
short_description = "Short"
description = "Plugin {name}"
category = "Productivity"
keywords = ["k"]
"""


class BuildManifestsTest(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.catalog(MARKET + PLUGIN.format(name="ecu") + PLUGIN.format(name="pdm"))
        self.write("plugins/pdm/README.md", "none yet\n")
        self.skill("acme-one", plugin="ecu")

    def catalog(self, text: str) -> None:
        self.write("tools/catalog.toml", text)

    def load(self, path: str) -> dict:
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def test_generates_consistent_manifests(self):
        self.assertEqual(self.run_tool(build_manifests)[0], 0)
        claude = self.load(".claude-plugin/marketplace.json")
        codex = self.load(".agents/plugins/marketplace.json")
        self.assertEqual(claude["owner"], {"name": "Owner"})
        self.assertEqual(claude["plugins"][0]["source"], "./plugins/ecu")
        self.assertEqual(
            codex["plugins"][0]["source"], {"source": "local", "path": "./plugins/ecu"}
        )
        self.assertEqual(
            set(codex["plugins"][0]["policy"]), {"installation", "authentication"}
        )
        for path in build_manifests.PLUGIN_MANIFESTS:
            manifest = self.load(f"plugins/ecu/{path}")
            self.assertEqual((manifest["name"], manifest["version"]), ("ecu", "1.2.3"))
        self.assertEqual(self.run_tool(build_manifests, "--check")[0], 0)

    def test_plugin_is_listed_only_once_it_has_a_skill(self):
        marketplaces = (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json")
        self.run_tool(build_manifests)
        for path in marketplaces:
            self.assertEqual([p["name"] for p in self.load(path)["plugins"]], ["ecu"])
        self.assertFalse((self.root / "plugins/pdm/plugin.json").exists())

        self.skill("acme-pdm", plugin="pdm")
        self.assertEqual(self.run_tool(build_manifests, "--check")[0], 1)
        self.run_tool(build_manifests)
        for path in marketplaces:
            self.assertEqual([p["name"] for p in self.load(path)["plugins"]], ["ecu", "pdm"])

    def test_check_fails_on_missing_files_without_writing(self):
        self.assertEqual(self.run_tool(build_manifests, "--check")[0], 1)
        self.assertFalse((self.root / ".claude-plugin").exists())

    def test_check_fails_on_hand_edit(self):
        self.run_tool(build_manifests)
        self.write("plugins/ecu/.codex-plugin/plugin.json", "{}\n")
        code, output = self.run_tool(build_manifests, "--check")
        self.assertEqual(code, 1)
        self.assertIn("plugins/ecu/.codex-plugin/plugin.json: missing or out of date", output)

    def test_check_fails_after_catalog_change(self):
        self.run_tool(build_manifests)
        self.catalog(MARKET + PLUGIN.format(name="ecu").replace("1.2.3", "1.2.4"))
        self.assertEqual(self.run_tool(build_manifests, "--check")[0], 1)

    def test_manifest_in_plugin_without_skills_fails_and_is_removed(self):
        self.run_tool(build_manifests)
        extra = self.write("plugins/pdm/.claude-plugin/plugin.json", "{}\n")
        code, output = self.run_tool(build_manifests, "--check")
        self.assertEqual(code, 1)
        self.assertIn("plugin has no skills", output)
        self.run_tool(build_manifests)
        self.assertFalse(extra.exists())

    def test_plugin_with_skills_but_no_entry_fails(self):
        self.skill("acme-dash", plugin="dash")
        code, output = self.run_tool(build_manifests)
        self.assertEqual(code, 1)
        self.assertIn("no entry for plugin(s) dash", output)

    def test_duplicate_plugin_fails(self):
        self.catalog(MARKET + PLUGIN.format(name="ecu") * 2)
        self.assertEqual(self.run_tool(build_manifests)[0], 1)

    def test_missing_key_fails(self):
        self.catalog(MARKET + PLUGIN.format(name="ecu").replace('version = "1.2.3"', ""))
        code, output = self.run_tool(build_manifests)
        self.assertEqual(code, 1)
        self.assertIn("missing key 'version'", output)


if __name__ == "__main__":
    unittest.main()
