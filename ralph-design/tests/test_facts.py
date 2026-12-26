import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_design.facts import collect_facts


class FactsTest(unittest.TestCase):
    def test_reports_node_command_ui_auth_and_e2e(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {"test": "node --test"},
                        "dependencies": {"react": "18.0.0", "passport": "0.7.0"},
                    }
                )
            )
            (root / "playwright.config.ts").write_text("export default {}\n")
            facts = collect_facts(root)
            self.assertEqual(facts["language"], "node")
            self.assertEqual(facts["test_command"], "npm test")
            self.assertTrue(facts["ui_exists"])
            self.assertIn("passport", facts["auth_libraries"])
            self.assertTrue(facts["e2e_harness"])

    def test_python_project_without_ui(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "pyproject.toml").write_text("[project]\nname = 'cart'\n")
            (root / "test_cart.py").write_text("def test_ok():\n    assert True\n")
            facts = collect_facts(root)
            self.assertEqual(facts["language"], "python")
            self.assertEqual(facts["test_command"], "python -m pytest")
            self.assertFalse(facts["ui_exists"])
            self.assertEqual(facts["auth_libraries"], [])
            self.assertFalse(facts["e2e_harness"])

    def test_empty_workspace_has_no_command(self):
        with tempfile.TemporaryDirectory() as raw:
            facts = collect_facts(Path(raw))
            self.assertIsNone(facts["language"])
            self.assertIsNone(facts["test_command"])
            self.assertFalse(facts["ui_exists"])
            self.assertFalse(facts["e2e_harness"])


if __name__ == "__main__":
    unittest.main()
