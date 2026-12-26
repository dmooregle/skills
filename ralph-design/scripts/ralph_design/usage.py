"""Read plan usedPercent from the same source ralph-loop uses."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass


@dataclass
class PlanUsage:
    ok: bool
    used_percent: float | None
    plan: str | None
    resets_at: str | None
    detail: str = ""


def read_plan_usage() -> PlanUsage:
    override = os.environ.get("RALPH_DESIGN_USAGE_JSON")
    if override:
        return parse_plan(override)
    binary = os.environ.get("RALPH_DESIGN_AGENT") or os.environ.get("RALPH_AGENT") or "agent"
    try:
        completed = subprocess.run(
            [binary, "usage", "--json"],
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        return PlanUsage(False, None, None, None, str(error))
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "usage command failed"
        return PlanUsage(False, None, None, None, detail)
    return parse_plan(completed.stdout)


def parse_plan(stdout: str) -> PlanUsage:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return PlanUsage(False, None, None, None, stdout.strip()[:500] or "usage was not JSON")
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        return PlanUsage(False, None, None, None, stdout.strip()[:500] or "usage status was not ok")
    percent = payload.get("usedPercent")
    if not isinstance(percent, (int, float)):
        return PlanUsage(False, None, None, None, "plan usage had no usedPercent")
    return PlanUsage(True, float(percent), payload.get("plan"), payload.get("resetsAt"))
