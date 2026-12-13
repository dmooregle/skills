import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.bundle import UNSET_MARKER
from ralph_loop.discover import discover, render_validate


class DiscoverTest(unittest.TestCase):
    def test_existing_node_project_uses_npm_test(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "package.json").write_text(json.dumps({"scripts": {"test": "node --test"}}))
            (root / "cart.test.js").write_text("test('ok', () => {})\n")
            found = discover(root)
            self.assertEqual(found.project_kind, "existing")
            self.assertEqual(found.command, "npm test")
            text = render_validate(found)
            self.assertIn("npm test", text)
            self.assertNotIn(UNSET_MARKER, text)

    def test_new_project_without_a_language_is_a_placeholder(self):
        with tempfile.TemporaryDirectory() as raw:
            found = discover(Path(raw))
            self.assertEqual(found.project_kind, "new")
            self.assertIn(UNSET_MARKER, render_validate(found))

    def test_python_tests_infer_pytest(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "test_cart.py").write_text("def test_ok():\n    assert True\n")
            found = discover(root)
            self.assertEqual(found.command, "python -m pytest")
            self.assertTrue(found.project_kind == "existing")


if __name__ == "__main__":
    unittest.main()
