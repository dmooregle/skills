import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.agent import AgentOutput
from ralph_loop.agents import tools_for
from ralph_loop.bundle import UNSET_MARKER
from ralph_loop.errors import RalphError
from ralph_loop.gitwork import commit_task
from ralph_loop.loop import execute_resume, execute_run, generate_bundle, purge_bundle, request_pause, status_report
from ralph_loop.usage import PlanUsage, SessionUsage


def pass_result(summary="ok"):
    return {"outcome": "pass", "summary": summary}


class ScriptedAgent:
    def __init__(self, results):
        self.results = list(results)
        self.calls = 0
        self.kwargs = []

    def run(self, **kwargs):
        self.calls += 1
        self.kwargs.append(kwargs)
        result = self.results.pop(0)
        return AgentOutput(result=result, returncode=0, session_id=f"sess-{self.calls}", stdout="{}", stderr="")


class ScriptedUsage:
    def __init__(self, percent=1, failures=0):
        self.percent = percent
        self.failures = failures
        self.calls = 0

    def plan(self):
        self.calls += 1
        if self.calls <= self.failures:
            return PlanUsage(False, None, None, None, "usage down")
        return PlanUsage(True, float(self.percent), "Pro", "2026-12-20T00:00:00Z")

    def session(self, session_id):
        return SessionUsage(5, 0.01)


DRAFT = {
    "prompt_markdown": "# Do the cart\n\nShip checkout.\n",
    "summary": "Cart checkout",
    "constraints": ["Keep the public cart API"],
    "user_visible_flow": False,
    "tasks": [
        {
            "title": "Add checkout",
            "strategy": "tdd",
            "seams": ["Cart.checkout"],
            "levels": ["unit"],
            "security": True,
            "guidance": {
                "coder": "Implement checkout",
                "tester": "Review the checkout tests",
                "reviewer": "Commit when validate is green",
            },
        }
    ],
}


def git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "ralph@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Ralph Test"], cwd=path, check=True)
    (path / "README.md").write_text("hi\n")
    subprocess.run(["git", "add", "README.md"], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, check=True, capture_output=True)


def ready_project(root: Path) -> None:
    spec = root / "SPEC.md"
    spec.write_text("# Checkout cart\n\nUsers can check out a cart.\n")
    git_init(root)
    generate_bundle(root, spec, ScriptedAgent([DRAFT]))
    validate = root / ".agents" / "ralph" / "validate"
    validate.write_text("#!/bin/sh\nexit 0\n")
    validate.chmod(0o755)
    (root / "feature.txt").write_text("checkout\n")


class LoopTest(unittest.TestCase):
    def test_gen_prompt_writes_the_bundle_and_drops_unrelated_security(self):
        self._run_generate_case()

    def _run_generate_case(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            spec = root / "SPEC.md"
            spec.write_text("# Checkout cart\n\nUsers can check out a cart.\n")
            agent = ScriptedAgent([DRAFT])
            state = generate_bundle(root, spec, agent)
            bundle = root / ".agents" / "ralph"
            self.assertEqual(Path(agent.kwargs[0]["agent"]).name, "ralph-architect.md")
            self.assertEqual(agent.kwargs[0]["tools"], tools_for("architect"))
            self.assertFalse(agent.kwargs[0].get("model"))
            self.assertEqual(state["status"], "draft")
            self.assertTrue((bundle / "PROMPT.md").is_file())
            self.assertIn("Ship checkout", (bundle / "PROMPT.md").read_text())
            tasks = json.loads((bundle / "tasks.json").read_text())["tasks"]
            self.assertEqual(tasks[0]["id"], "t01")
            self.assertEqual(tasks[0]["strategy"], "tdd")
            self.assertNotIn("security", tasks[0]["roster"])
            self.assertIn("Keep the public cart API", (bundle / "memory.jsonl").read_text())
            self.assertIn(UNSET_MARKER, (bundle / "validate").read_text())
            self.assertTrue((bundle / "agents" / "ralph-architect.md").is_file())
            self.assertTrue((bundle / "agents" / "ralph-coder.md").is_file())
            with self.assertRaises(RalphError):
                generate_bundle(root, spec, ScriptedAgent([DRAFT]))

    def test_run_commits_on_a_feature_branch(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            agent = ScriptedAgent([pass_result(name) for name in ("architect", "coder", "tester", "reviewer")])
            code = execute_run(root, agent=agent, usage=ScriptedUsage())
            self.assertEqual(code, 0)
            self.assertEqual(agent.calls, 4)
            self.assertEqual(
                [Path(call["agent"]).name for call in agent.kwargs],
                ["ralph-architect.md", "ralph-coder.md", "ralph-tester.md", "ralph-reviewer.md"],
            )
            self.assertEqual(agent.kwargs[1]["tools"], tools_for("coder"))
            self.assertNotIn("write", agent.kwargs[0]["tools"])
            prompt = (root / ".agents" / "ralph" / "prompts" / "t01-coder.md").read_text()
            self.assertIn("Mode: work", prompt)
            self.assertNotIn("Implement the task in module code and tests.", prompt)
            branch = subprocess.run(
                ["git", "branch", "--show-current"], cwd=root, text=True, capture_output=True, check=True
            ).stdout.strip()
            self.assertEqual(branch, "ralph/checkout-cart")
            message = subprocess.run(
                ["git", "log", "-1", "--format=%s"], cwd=root, text=True, capture_output=True, check=True
            ).stdout.strip()
            self.assertEqual(message, "ralph: t01 Add checkout")
            files = subprocess.run(
                ["git", "show", "--name-only", "--format=", "HEAD"],
                cwd=root,
                text=True,
                capture_output=True,
                check=True,
            ).stdout
            self.assertIn("feature.txt", files)
            self.assertNotIn(".agents", files)
            report = status_report(root)
            self.assertEqual(report["status"], "done")
            self.assertEqual(report["budget"]["tasks_done"], 1)
            self.assertEqual(report["budget"]["run_tokens"], 20)

    def test_run_stops_at_plan_budget_and_writes_a_problem(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            agent = ScriptedAgent([pass_result()])
            code = execute_run(root, agent=agent, usage=ScriptedUsage(percent=90))
            self.assertEqual(code, 4)
            self.assertEqual(agent.calls, 0)
            problem = json.loads((root / ".agents" / "ralph" / "problem.json").read_text())
            self.assertEqual(problem["reason"], "plan-budget")
            self.assertTrue((root / ".agents" / "ralph" / "PROBLEM.md").is_file())

    def test_two_usage_failures_stop_the_run(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            agent = ScriptedAgent([pass_result("architect"), pass_result("coder")])
            code = execute_run(root, agent=agent, usage=ScriptedUsage(failures=2))
            self.assertEqual(code, 4)
            self.assertEqual(agent.calls, 1)
            problem = json.loads((root / ".agents" / "ralph" / "problem.json").read_text())
            self.assertEqual(problem["reason"], "budget-unknown")

    def test_pause_and_resume(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            request_pause(root)
            agent = ScriptedAgent([pass_result(name) for name in ("architect", "coder", "tester", "reviewer")])
            self.assertEqual(execute_run(root, agent=agent, usage=ScriptedUsage()), 0)
            self.assertEqual(agent.calls, 0)
            self.assertFalse((root / ".agents" / "ralph" / "problem.json").exists())
            self.assertEqual(status_report(root)["status"], "paused")
            self.assertEqual(execute_resume(root, agent=agent, usage=ScriptedUsage()), 0)
            self.assertEqual(agent.calls, 4)
            self.assertEqual(status_report(root)["status"], "done")

    def test_resume_applies_a_resolution_and_retries_the_persona(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            bundle = root / ".agents" / "ralph"
            state = json.loads((bundle / "state.json").read_text())
            state.update({"status": "blocked", "task_id": "t01", "persona": "coder", "branch": "ralph/checkout-cart"})
            (bundle / "state.json").write_text(json.dumps(state))
            tasks = json.loads((bundle / "tasks.json").read_text())
            tasks["tasks"][0]["status"] = "blocked"
            tasks["tasks"][0]["attempts"]["coder"] = 3
            tasks["tasks"][0]["attempts"]["architect"] = 1
            tasks["tasks"][0]["last_outcome"] = "blocked"
            (bundle / "tasks.json").write_text(json.dumps(tasks))
            problem = {
                "reason": "blocked",
                "task_id": "t01",
                "persona": "coder",
                "attempts": tasks["tasks"][0]["attempts"],
                "signature": "red",
                "tried": "tests failed",
                "validate_tail": "",
                "files": [],
                "decision_needed": "What is the total?",
                "resolution": "",
            }
            (bundle / "problem.json").write_text(json.dumps(problem))
            subprocess.run(["git", "checkout", "-b", "ralph/checkout-cart"], cwd=root, check=True, capture_output=True)
            agent = ScriptedAgent(
                [
                    {"outcome": "pass", "summary": "use 10", "resolution": "The total is 10"},
                    pass_result("coder"),
                    pass_result("tester"),
                    pass_result("reviewer"),
                ]
            )
            code = execute_resume(root, agent=agent, usage=ScriptedUsage())
            self.assertEqual(code, 0)
            self.assertEqual(Path(agent.kwargs[0]["agent"]).name, "ralph-architect.md")
            self.assertFalse((bundle / "problem.json").exists())
            message = subprocess.run(
                ["git", "log", "-1", "--format=%s"], cwd=root, text=True, capture_output=True, check=True
            ).stdout.strip()
            self.assertEqual(message, "ralph: t01 Add checkout")

    def test_commit_refuses_main(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            git_init(root)
            bundle = root / ".agents" / "ralph"
            bundle.mkdir(parents=True)
            (bundle / "validate").write_text("#!/bin/sh\nexit 0\n")
            with self.assertRaises(RalphError):
                commit_task(root, bundle, "t01", "Add checkout")

    def test_purge_refuses_a_live_pid_and_removes_a_finished_bundle(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ready_project(root)
            state_path = root / ".agents" / "ralph" / "state.json"
            state = json.loads(state_path.read_text())
            state["status"] = "running"
            state["pid"] = os.getpid()
            state_path.write_text(json.dumps(state))
            with self.assertRaises(RalphError):
                purge_bundle(root)
            state["status"] = "draft"
            state["pid"] = None
            state_path.write_text(json.dumps(state))
            purge_bundle(root)
            self.assertFalse((root / ".agents" / "ralph").exists())
            self.assertEqual(status_report(root)["status"], "absent")


if __name__ == "__main__":
    unittest.main()
