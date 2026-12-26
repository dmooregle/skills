import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ralph_design.budget import approve_budget, check_budget, start_budget
from ralph_design.errors import DesignError

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def usage_payload(percent, status="ok"):
    return json.dumps(
        {
            "status": status,
            "usedPercent": percent,
            "plan": "test",
            "resetsAt": "2027-01-01T00:00:00Z",
        }
    )


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("RALPH_DESIGN_USAGE_JSON")

    def tearDown(self):
        if self._old is None:
            os.environ.pop("RALPH_DESIGN_USAGE_JSON", None)
        else:
            os.environ["RALPH_DESIGN_USAGE_JSON"] = self._old

    def test_start_records_used_percent(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(12)
        with tempfile.TemporaryDirectory() as raw:
            state = start_budget(Path(raw))
            self.assertEqual(state["started_used_percent"], 12)
            self.assertIsNone(state["run_limit_percent"])
            self.assertFalse(state["approved"])

    def test_check_passes_below_ninety(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(40)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root)
            state = check_budget(root, "grill")
            self.assertEqual(state["used_percent"], 40)
            self.assertEqual(state["last_moment"], "grill")

    def test_stops_at_ninety_until_approval(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(90)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root)
            with self.assertRaises(DesignError) as raised:
                check_budget(root, "specialist")
            self.assertIn("at or above 90", str(raised.exception))
            self.assertIn("Tool approval is not budget approval", str(raised.exception))

    def test_approval_requires_explicit_confirmation(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(91)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root)
            with self.assertRaises(DesignError) as raised:
                approve_budget(root, confirmed=False)
            self.assertEqual(raised.exception.code, 2)
            with self.assertRaises(DesignError):
                check_budget(root, "write")

    def test_explicit_approval_allows_continue_past_ninety(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(93)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root)
            approved = approve_budget(root, confirmed=True)
            self.assertTrue(approved["approved"])
            self.assertTrue(approved["approval"]["explicit"])
            state = check_budget(root, "write")
            self.assertEqual(state["used_percent"], 93)

    def test_run_limit_is_off_unless_set(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(20)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root)
            os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(50)
            state = check_budget(root, "grill")
            self.assertEqual(state["used_percent"], 50)

    def test_run_limit_stops_after_consumed_percent(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(10)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            start_budget(root, run_limit=5)
            os.environ["RALPH_DESIGN_USAGE_JSON"] = usage_payload(15)
            with self.assertRaises(DesignError) as raised:
                check_budget(root, "specialist")
            self.assertIn("run limit of 5", str(raised.exception))

    def test_unreadable_usage_stops(self):
        os.environ["RALPH_DESIGN_USAGE_JSON"] = "not-json"
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(DesignError) as raised:
                start_budget(Path(raw))
            self.assertIn("usage cannot be read", str(raised.exception))
            self.assertIn("Stopping rather than guessing", str(raised.exception))

    def test_cli_stops_at_ninety(self):
        with tempfile.TemporaryDirectory() as raw:
            env = os.environ.copy()
            env["RALPH_DESIGN_USAGE_JSON"] = usage_payload(90)
            start = subprocess.run(
                [sys.executable, str(SCRIPTS / "ralph-design-budget"), "--project", raw, "start"],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(start.returncode, 0)
            check = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "ralph-design-budget"),
                    "--project",
                    raw,
                    "check",
                    "--moment",
                    "grill",
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(check.returncode, 1)
            self.assertIn("at or above 90", check.stderr)


if __name__ == "__main__":
    unittest.main()
