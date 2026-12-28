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

    def test_scripts_run_from_a_copied_install_directory(self):
        with tempfile.TemporaryDirectory() as raw:
            installed = Path(raw) / "ralph-design"
            scripts = installed / "scripts"
            scripts.mkdir(parents=True)
            for item in SCRIPTS.iterdir():
                if item.is_file():
                    target = scripts / item.name
                    target.write_bytes(item.read_bytes())
                    target.chmod(item.stat().st_mode)
                elif item.is_dir() and item.name != "__pycache__":
                    dest = scripts / item.name
                    dest.mkdir()
                    for child in item.iterdir():
                        if child.is_file():
                            (dest / child.name).write_bytes(child.read_bytes())
            project = Path(raw) / "project"
            project.mkdir()
            result = subprocess.run(
                [sys.executable, str(scripts / "ralph-design-facts"), "--project", str(project)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertIn("test_command", payload)

    def _run(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            check=False,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()
