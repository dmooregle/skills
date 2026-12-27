"""Tests for Cursor marketplace plugin packaging."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE_JSON = REPO_ROOT / ".cursor-plugin" / "marketplace.json"
PLUGIN_NAME = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")
EXPECTED_PLUGINS = ("ralph-design", "ralph-loop")


class PluginPackagingTest(unittest.TestCase):
    def test_marketplace_lists_both_plugins(self) -> None:
        marketplace = json.loads(MARKETPLACE_JSON.read_text(encoding="utf-8"))
        self.assertEqual(marketplace["name"], "dmooregle-skills")
        self.assertTrue(marketplace["owner"]["name"])
        names = [entry["name"] for entry in marketplace["plugins"]]
        self.assertEqual(names, list(EXPECTED_PLUGINS))
        sources = [entry["source"] for entry in marketplace["plugins"]]
        self.assertEqual(sources, list(EXPECTED_PLUGINS))

    def test_each_plugin_manifest_and_components(self) -> None:
        marketplace = json.loads(MARKETPLACE_JSON.read_text(encoding="utf-8"))
        for entry in marketplace["plugins"]:
            with self.subTest(plugin=entry["name"]):
                plugin_root = REPO_ROOT / entry["source"]
                plugin = json.loads(
                    (plugin_root / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8")
                )
                self.assertEqual(plugin["name"], entry["name"])
                self.assertRegex(plugin["name"], PLUGIN_NAME)
                self.assertTrue(plugin["description"])
                self.assertTrue((plugin_root / plugin["logo"]).is_file())
                skill = (plugin_root / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"name: {plugin['name']}", skill)
                self.assertNotIn("~/.agents/skills/", skill)
                self.assertTrue((plugin_root / "README.md").is_file())
                self.assertTrue((plugin_root / "LICENSE").is_file())
                self.assertTrue((plugin_root / "scripts").is_dir())
                agents = list((plugin_root / "agents").glob("*.md"))
                self.assertTrue(agents)
                for agent in agents:
                    text = agent.read_text(encoding="utf-8")
                    self.assertTrue(text.startswith("---"), msg=agent.name)
                    self.assertIn("\nname:", text)
                    self.assertIn("\ndescription:", text)

        self.assertTrue((REPO_ROOT / "README.md").is_file())
        self.assertTrue((REPO_ROOT / "LICENSE").is_file())


if __name__ == "__main__":
    unittest.main()
