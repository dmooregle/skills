import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.agent import AgentClient
from ralph_loop.agents import tools_for


class AgentClientTest(unittest.TestCase):
    def test_command_selects_the_persona_definition_and_disables_subagents(self):
        client = AgentClient(binary="agent")
        command = client.build_command(
            prompt=Path("/tmp/prompt.md"),
            schema={"type": "object"},
            max_turns=12,
            project=Path("/tmp/project"),
            session_id="sess-1",
            agent=Path("/tmp/ralph-coder.md"),
            tools=tools_for("coder"),
            model="default",
        )
        self.assertIn("--agent", command)
        self.assertEqual(command[command.index("--agent") + 1], "/tmp/ralph-coder.md")
        self.assertIn("--no-subagents", command)
        self.assertIn("--prompt-file", command)
        self.assertEqual(command[command.index("--prompt-file") + 1], "/tmp/prompt.md")
        self.assertIn("--tools", command)
        self.assertEqual(command[command.index("--tools") + 1], ",".join(tools_for("coder")))
        self.assertIn("--model", command)
        self.assertEqual(command[command.index("--model") + 1], "default")

    def test_command_omits_model_when_inheriting(self):
        client = AgentClient(binary="agent")
        command = client.build_command(
            prompt=Path("/tmp/prompt.md"),
            schema={"type": "object"},
            max_turns=12,
            project=Path("/tmp/project"),
            session_id="sess-1",
            agent=Path("/tmp/ralph-architect.md"),
            tools=tools_for("architect"),
        )
        self.assertNotIn("--model", command)
        self.assertNotIn("write", command[command.index("--tools") + 1].split(","))
        self.assertNotIn("search_replace", command[command.index("--tools") + 1].split(","))


if __name__ == "__main__":
    unittest.main()
