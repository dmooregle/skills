import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.agents import (
    PERSONAS,
    install_definitions,
    publish_chat_agents,
    resolve_definition,
    resolve_model,
    skill_agents_dir,
    tools_for,
)
from ralph_loop.errors import RalphError


class AgentDefinitionTest(unittest.TestCase):
    def test_skill_ships_a_definition_for_every_persona(self):
        root = skill_agents_dir()
        for persona in PERSONAS:
            path = root / f"ralph-{persona}.md"
            self.assertTrue(path.is_file(), path)
            text = path.read_text(encoding="utf-8")
            self.assertIn(f"name: ralph-{persona}", text)
            self.assertIn("description:", text)
            self.assertIn("tools:", text)
            self.assertIn("run_terminal_cmd", text)

    def test_resolve_prefers_the_bundle_override(self):
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            override = project / ".agents" / "ralph" / "agents" / "ralph-coder.md"
            override.parent.mkdir(parents=True)
            override.write_text("---\nname: ralph-coder\ndescription: override\n---\n\noverride\n")
            self.assertEqual(resolve_definition(project, "coder"), override.resolve())

    def test_resolve_falls_back_to_the_skill_definition(self):
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            found = resolve_definition(project, "tester")
            self.assertEqual(found, skill_agents_dir() / "ralph-tester.md")

    def test_missing_definition_fails_closed(self):
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            with self.assertRaises(RalphError):
                resolve_definition(project, "missing-persona")

    def test_install_copies_skill_definitions_into_the_bundle(self):
        with tempfile.TemporaryDirectory() as raw:
            bundle = Path(raw) / ".agents" / "ralph"
            bundle.mkdir(parents=True)
            install_definitions(bundle)
            copied = bundle / "agents" / "ralph-reviewer.md"
            self.assertTrue(copied.is_file())
            self.assertEqual(
                copied.read_text(encoding="utf-8"),
                (skill_agents_dir() / "ralph-reviewer.md").read_text(encoding="utf-8"),
            )

    def test_install_keeps_an_existing_override(self):
        with tempfile.TemporaryDirectory() as raw:
            bundle = Path(raw) / ".agents" / "ralph"
            override = bundle / "agents" / "ralph-coder.md"
            override.parent.mkdir(parents=True)
            override.write_text("keep me\n")
            install_definitions(bundle)
            self.assertEqual(override.read_text(encoding="utf-8"), "keep me\n")

    def test_architect_and_security_cannot_edit_files(self):
        for persona in ("architect", "security", "reviewer"):
            tools = tools_for(persona)
            self.assertNotIn("write", tools)
            self.assertNotIn("search_replace", tools)
            self.assertIn("run_terminal_cmd", tools)
            self.assertIn("read_file", tools)

    def test_coder_and_tester_can_edit_files(self):
        for persona in ("coder", "tester"):
            tools = tools_for(persona)
            self.assertIn("write", tools)
            self.assertIn("search_replace", tools)

    def test_publish_chat_agents_writes_discoverable_copies(self):
        with tempfile.TemporaryDirectory() as raw:
            dest = Path(raw) / "agents"
            written = publish_chat_agents([dest])
            self.assertEqual(len(written), len(PERSONAS))
            published = dest / "ralph-coder.md"
            self.assertTrue(published.is_file())
            text = published.read_text(encoding="utf-8")
            self.assertIn("Use when the user asks for the Ralph Coder", text)
            self.assertEqual(
                text,
                (skill_agents_dir() / "ralph-coder.md").read_text(encoding="utf-8"),
            )

    def test_resolve_model_prefers_limits_then_definition(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "ralph-coder.md"
            path.write_text("---\nname: ralph-coder\nmodel: from-file\n---\n\nbody\n")
            self.assertEqual(resolve_model({"models": {"coder": "from-limits"}}, "coder", path), "from-limits")
            self.assertEqual(resolve_model({"models": {"coder": ""}}, "coder", path), "from-file")
            path.write_text("---\nname: ralph-coder\n---\n\nbody\n")
            self.assertIsNone(resolve_model({"models": {"coder": ""}}, "coder", path))


if __name__ == "__main__":
    unittest.main()
