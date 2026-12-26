import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_design.security import check_security

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "valid-spec.md"


def spec_with_slice(title: str, seams: str, observable: str) -> str:
    text = FIXTURE.read_text(encoding="utf-8")
    text = text.replace("### Slice 1: Record checkout", f"### Slice 1: {title}")
    text = text.replace("- Seams: Cart.checkout", f"- Seams: {seams}")
    text = text.replace(
        "- Observable behavior: checkout stores the order",
        f"- Observable behavior: {observable}",
    )
    return text


class SecurityTest(unittest.TestCase):
    def test_non_security_spec_passes(self):
        errors, flags = check_security(FIXTURE)
        self.assertEqual(errors, [])
        self.assertEqual(flags, [])

    def test_fails_security_slice_without_loop_phrase(self):
        text = spec_with_slice("Add oauth", "Auth.oauth", "oauth succeeds")
        errors, flags = self._run(text)
        self.assertTrue(errors)
        self.assertTrue(any("oauth" in item for item in flags))

    def test_passes_when_slice_uses_a_loop_phrase(self):
        text = spec_with_slice(
            "Add login",
            "Session.login",
            "login creates a session",
        )
        errors, flags = self._run(text)
        self.assertEqual(errors, [])
        self.assertEqual(flags, [])

    def test_flags_unmatched_phrase_even_when_a_loop_phrase_is_present(self):
        text = spec_with_slice(
            "Add login with oauth",
            "Session.login",
            "login creates a session",
        )
        errors, flags = self._run(text)
        self.assertEqual(errors, [])
        self.assertTrue(any("oauth" in item for item in flags))

    def _run(self, text: str):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "spec.md"
            path.write_text(text)
            return check_security(path)


if __name__ == "__main__":
    unittest.main()
