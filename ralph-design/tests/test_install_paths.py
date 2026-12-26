import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


class InstallPathTest(unittest.TestCase):
    def test_skill_docs_use_the_installed_skill_directory(self):
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        reference = (SKILL / "reference.md").read_text(encoding="utf-8")
        self.assertIn("this skill's `scripts/` folder", skill_text)
        self.assertIn("<scripts>/ralph-design-budget start", skill_text)
        self.assertIn("this skill directory", reference)
        self.assertNotIn("~/.agents/skills/ralph-design", skill_text)

    def test_entrypoints_resolve_packages_from_their_own_directory(self):
        scripts = SKILL / "scripts"
        for name in (
            "ralph-design-budget",
            "ralph-design-check",
            "ralph-design-facts",
            "ralph-design-security",
            "ralph-design-write",
        ):
            text = (scripts / name).read_text(encoding="utf-8")
            self.assertIn("Path(__file__).resolve().parent", text)

    def test_skill_frontmatter_has_cli_required_fields(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("\nname: ralph-design\n", text)
        self.assertIn("\ndescription:", text)


if __name__ == "__main__":
    unittest.main()
