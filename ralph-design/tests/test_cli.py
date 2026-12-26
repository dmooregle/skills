import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "valid-spec.md"


class CliTest(unittest.TestCase):
    def test_facts_prints_json(self):
        with tempfile.TemporaryDirectory() as raw:
            result = self._run("ralph-design-facts", "--project", raw)
            self.assertEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertIn("test_command", payload)
            self.assertIn("ui_exists", payload)
            self.assertIn("auth_libraries", payload)
            self.assertIn("e2e_harness", payload)

    def test_write_refuses_without_confirmed(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / "draft.md"
            source.write_text(FIXTURE.read_text(encoding="utf-8"))
            result = self._run(
                "ralph-design-write",
                "--project",
                str(root),
                "--from",
                str(source),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("confirmation was not given", result.stderr)

    def test_write_check_and_security_on_valid_spec(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / "draft.md"
            source.write_text(FIXTURE.read_text(encoding="utf-8"))
            written = self._run(
                "ralph-design-write",
                "--project",
                str(root),
                "--from",
                str(source),
                "--confirmed",
            )
            self.assertEqual(written.returncode, 0)
            spec = written.stdout.strip()
            checked = self._run("ralph-design-check", spec)
            secured = self._run("ralph-design-security", spec)
            self.assertEqual(checked.returncode, 0)
            self.assertEqual(secured.returncode, 0)

    def _run(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            check=False,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()
