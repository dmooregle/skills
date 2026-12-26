import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.prompts import draft_prompt, persona_prompt


class PromptSplitTest(unittest.TestCase):
    def test_persona_prompt_carries_task_context_without_the_role_body(self):
        text = persona_prompt(
            persona="coder",
            mode="work",
            prompt_md="Ship checkout.",
            task={"id": "t01", "title": "Add checkout", "strategy": "tdd", "seams": ["Cart.checkout"]},
            guidance="Implement checkout",
            memory=[],
            validate="/tmp/project/.agents/ralph/validate",
            strategy={"levels": {"unit": "required"}},
        )
        self.assertIn("Mode: work", text)
        self.assertIn("Ship checkout.", text)
        self.assertIn("/tmp/project/.agents/ralph/validate", text)
        self.assertNotIn("Implement the task in module code and tests.", text)
        self.assertNotIn("You are the Ralph coder.", text)

    def test_draft_prompt_names_draft_mode(self):
        text = draft_prompt("# Cart\n", {"project_kind": "new"})
        self.assertIn("Mode: draft", text)
        self.assertIn("# Cart", text)


if __name__ == "__main__":
    unittest.main()
