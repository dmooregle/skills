import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_loop.control import apply_result, blank_runtime, merge_limits, next_step, normalize_roster


def task(**extra):
    item = blank_runtime()
    item.update(
        {
            "id": "t01",
            "title": "Add checkout",
            "strategy": "tdd",
            "seams": ["Cart.checkout"],
            "levels": ["unit"],
            "security": False,
            "roster": ["coder", "tester", "reviewer"],
        }
    )
    item.update(extra)
    return item


class ControlTest(unittest.TestCase):
    def setUp(self):
        self.limits = merge_limits({})

    def test_happy_path_order(self):
        item = task()
        self.assertEqual(next_step(item, self.limits).persona, "architect")
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        self.assertEqual(next_step(item, self.limits).persona, "coder")
        apply_result(item, persona="coder", mode="work", result={"outcome": "pass", "summary": "coded"})
        self.assertEqual(next_step(item, self.limits).persona, "tester")
        apply_result(item, persona="tester", mode="work", result={"outcome": "pass", "summary": "reviewed"})
        self.assertEqual(next_step(item, self.limits).persona, "reviewer")
        apply_result(item, persona="reviewer", mode="work", result={"outcome": "pass", "summary": "ok"})
        self.assertEqual(next_step(item, self.limits).kind, "done")

    def test_repeated_signature_asks_architect_then_uses_last_coder_run(self):
        item = task()
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        apply_result(item, persona="coder", mode="work", result={"outcome": "fail", "signature": "red", "summary": "red"})
        self.assertEqual(next_step(item, self.limits).persona, "coder")
        apply_result(item, persona="coder", mode="work", result={"outcome": "fail", "signature": "red", "summary": "red"})
        step = next_step(item, self.limits)
        self.assertEqual((step.persona, step.mode), ("architect", "resolve"))
        apply_result(
            item,
            persona="architect",
            mode="resolve",
            result={"outcome": "pass", "summary": "fix the assertion", "resolution": "expected total is 10"},
        )
        self.assertEqual(next_step(item, self.limits).persona, "coder")
        apply_result(item, persona="coder", mode="work", result={"outcome": "fail", "signature": "red", "summary": "red"})
        self.assertEqual(next_step(item, self.limits).reason, "retries")

    def test_distinct_failures_use_three_coder_runs(self):
        item = task()
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        for signature in ("a", "b", "c"):
            self.assertEqual(next_step(item, self.limits).persona, "coder")
            apply_result(item, persona="coder", mode="work", result={"outcome": "fail", "signature": signature, "summary": signature})
        self.assertEqual(next_step(item, self.limits).reason, "retries")

    def test_missing_credential_blocks_immediately(self):
        item = task()
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        apply_result(
            item,
            persona="coder",
            mode="work",
            result={"outcome": "fail", "credential_missing": True, "summary": "need API token"},
        )
        self.assertEqual(next_step(item, self.limits).reason, "blocked")

    def test_pause_does_not_spend_an_attempt(self):
        item = task()
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        apply_result(item, persona="coder", mode="work", result={"outcome": "paused", "summary": "paused"})
        self.assertEqual(item["attempts"]["coder"], 0)
        step = next_step(item, self.limits)
        self.assertEqual(step.persona, "coder")
        self.assertEqual(step.reason, "resume-pause")

    def test_crash_retries_once(self):
        item = task()
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        apply_result(item, persona="coder", mode="work", result={"outcome": "crash", "summary": "died"})
        step = next_step(item, self.limits)
        self.assertEqual(step.reason, "crash-retry")
        item["crash_retries"] = {"coder": 1}
        apply_result(item, persona="coder", mode="work", result={"outcome": "crash", "summary": "died"})
        self.assertEqual(next_step(item, self.limits).reason, "crash")

    def test_security_requires_a_matching_task(self):
        allowed = task(title="Add login session", security=True)
        normalize_roster(allowed)
        self.assertIn("security", allowed["roster"])
        refused = task(title="Add checkout", security=True, guidance_text={})
        normalize_roster(refused)
        self.assertNotIn("security", refused["roster"])
        self.assertFalse(refused["security"])

    def test_invocation_cap(self):
        item = task(invocations=12)
        apply_result(item, persona="architect", mode="open", result={"outcome": "pass", "summary": "go"})
        self.assertEqual(next_step(item, self.limits).reason, "invocation-cap")

    def test_user_limits_override_defaults(self):
        limits = merge_limits({"plan_stop_percent": 50, "turns": {"coder": 5}, "models": {"coder": "default"}})
        self.assertEqual(limits["plan_stop_percent"], 50)
        self.assertEqual(limits["turns"]["coder"], 5)
        self.assertEqual(limits["turns"]["tester"], 15)
        self.assertEqual(limits["models"]["coder"], "default")
        self.assertEqual(limits["models"]["tester"], "")


if __name__ == "__main__":
    unittest.main()
