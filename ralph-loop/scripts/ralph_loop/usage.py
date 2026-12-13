"""Plan usage and per-session token totals."""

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


@dataclass
class SessionUsage:
    tokens: int | None
    cost: float | None


class UsageClient:
    def __init__(self, binary: str | None = None):
        self.binary = binary or os.environ.get("RALPH_AGENT", "agent")

    def plan(self) -> PlanUsage:
        completed = subprocess.run(
            [self.binary, "usage", "--json"],
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            return PlanUsage(False, None, None, None, completed.stderr.strip() or completed.stdout.strip())
        return parse_plan(completed.stdout)

    def session(self, session_id: str) -> SessionUsage:
        completed = subprocess.run(
            [self.binary, "usage", session_id],
            text=True,
            capture_output=True,
            check=False,
        )
        text = completed.stdout.strip()
        if not text:
            return SessionUsage(None, None)
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return SessionUsage(None, None)
        return SessionUsage(_number(payload, ("tokens", "totalTokens", "total_tokens")), _number(payload, ("cost", "totalCost", "total_cost")))


def parse_plan(stdout: str) -> PlanUsage:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return PlanUsage(False, None, None, None, stdout.strip()[:500])
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        return PlanUsage(False, None, None, None, stdout.strip()[:500])
    percent = payload.get("usedPercent")
    if not isinstance(percent, (int, float)):
        return PlanUsage(False, None, None, None, "plan usage had no usedPercent")
    return PlanUsage(True, float(percent), payload.get("plan"), payload.get("resetsAt"))


def _number(payload: dict, keys: tuple[str, ...]):
    for key in keys:
        value = payload.get(key)
        if isinstance(value, (int, float)):
            return value
    for value in payload.values():
        if isinstance(value, dict):
            found = _number(value, keys)
            if found is not None:
                return found
    return None
