import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"


class InstallPathTest(unittest.TestCase):
    def test_skill_docs_use_the_installed_skill_directory(self):
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        reference = (SKILL / "reference.md").read_text(encoding="utf-8")
        self.assertIn("this skill's `scripts/` folder", skill_text)
        self.assertIn("<scripts>/ralph --gen-prompt", skill_text)
        self.assertNotIn("~/.agents/skills/ralph-loop", skill_text)
        self.assertNotIn("~/.agents/skills/ralph-loop", reference)
        self.assertIn("this skill directory", reference)

    def test_entrypoints_resolve_packages_from_their_own_directory(self):
        for name in ("ralph", "ralph-checkpoint", "ralph-memory", "ralph-commit", "ralph-strategy"):
            text = (SCRIPTS / name).read_text(encoding="utf-8")
            self.assertIn("Path(__file__).resolve().parent", text)
            self.assertTrue((SCRIPTS / name).is_file())

    def test_skill_frontmatter_has_cli_required_fields(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("\nname: ralph-loop\n", text)
        self.assertIn("\ndescription:", text)


if __name__ == "__main__":
    unittest.main()
