import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReadmeInstallTest(unittest.TestCase):
    def test_readme_records_npx_skills_commands(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("npx skills add dmooregle/skills --list", text)
        self.assertIn("npx skills add dmooregle/skills --skill ralph-loop", text)
        self.assertIn("npx skills add dmooregle/skills --skill ralph-design", text)
        self.assertIn("npx skills add dmooregle/skills --skill '*'", text)


if __name__ == "__main__":
    unittest.main()
