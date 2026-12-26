import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_design.spec import check_spec

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "valid-spec.md"


class CheckTest(unittest.TestCase):
    def test_valid_spec_passes(self):
        self.assertEqual(check_spec(FIXTURE), [])

    def test_fails_when_first_line_is_not_a_title(self):
        text = FIXTURE.read_text(encoding="utf-8").replace("# Checkout cart", "Checkout cart", 1)
        self.assertIn("first line must be a single # title", self._errors(text))

    def test_fails_when_a_heading_is_missing(self):
        text = FIXTURE.read_text(encoding="utf-8").replace("## Test seams\n", "")
        errors = self._errors(text)
        self.assertTrue(any("missing heading: ## Test seams" in item for item in errors))

    def test_fails_when_user_visible_flow_is_not_yes_or_no(self):
        text = FIXTURE.read_text(encoding="utf-8").replace(
            "User-visible flow: yes", "User-visible flow: maybe"
        )
        self.assertIn("user-visible flow must be yes or no", self._errors(text))

    def test_fails_when_a_slice_lacks_strategy(self):
        text = FIXTURE.read_text(encoding="utf-8").replace("- Strategy: tdd\n", "")
        errors = self._errors(text)
        self.assertTrue(any("strategy must be tdd or test-after" in item for item in errors))

    def _errors(self, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "spec.md"
            path.write_text(text)
            return check_spec(path)


if __name__ == "__main__":
    unittest.main()
