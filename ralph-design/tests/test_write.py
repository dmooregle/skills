import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_design.errors import DesignError
from ralph_design.spec import slugify, write_spec

SPEC = "# Checkout Cart!\n\nUsers can check out a cart.\n"


class WriteTest(unittest.TestCase):
    def test_slug_matches_ralph_loop_rules(self):
        self.assertEqual(slugify("Checkout Cart!"), "checkout-cart")
        self.assertEqual(slugify("A" * 50), "a" * 40)
        self.assertEqual(slugify("!!!"), "work")

    def test_refuses_without_confirmation(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / "draft.md"
            source.write_text(SPEC)
            with self.assertRaises(DesignError) as raised:
                write_spec(project=root, source=source, confirmed=False)
            self.assertEqual(raised.exception.code, 2)
            self.assertFalse((root / "specs").exists())

    def test_writes_default_slug_path(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / "draft.md"
            source.write_text(SPEC)
            destination = write_spec(project=root, source=source, confirmed=True)
            self.assertEqual(destination, (root / "specs" / "checkout-cart.md").resolve())
            self.assertEqual(destination.read_text(encoding="utf-8"), SPEC)

    def test_writes_named_path_without_changing_text(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / "draft.md"
            source.write_text(SPEC)
            named = Path("docs/custom.md")
            destination = write_spec(
                project=root, source=source, confirmed=True, path=named
            )
            self.assertEqual(destination, (root / named).resolve())
            self.assertEqual(destination.read_text(encoding="utf-8"), SPEC)


if __name__ == "__main__":
    unittest.main()
