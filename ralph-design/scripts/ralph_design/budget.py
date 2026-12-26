"""Plan-usage gates for one ralph-design execution."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ralph_design.errors import DesignError
from ralph_design.usage import PlanUsage, read_plan_usage

PLAN_STOP_PERCENT = 90.0
STATE_DIR = Path(".agents") / "ralph-design"
STATE_NAME = "budget.json"


def state_path(project: Path) -> Path:
    return Path(project) / STATE_DIR / STATE_NAME


def start_budget(project: Path, run_limit: float | None = None) -> dict:
    usage = _require_usage()
    if run_limit is not None and run_limit <= 0:
        raise DesignError("run limit must be a positive percent", 2)
    state = {
        "started_used_percent": usage.used_percent,
        "used_percent": usage.used_percent,
        "plan": usage.plan,
        "resets_at": usage.resets_at,
        "plan_stop_percent": PLAN_STOP_PERCENT,
        "run_limit_percent": run_limit,
        "approved": False,
        "approval": None,
        "last_moment": "start",
        "updated_at": _now(),
    }
    _save(project, state)
    return state


def check_budget(project: Path, moment: str) -> dict:
    state = _load(project)
    usage = _require_usage()
    state["used_percent"] = usage.used_percent
    state["plan"] = usage.plan
    state["resets_at"] = usage.resets_at
    state["last_moment"] = moment
    state["updated_at"] = _now()
    _save(project, state)

    consumed = _consumed(state)
    run_limit = state.get("run_limit_percent")
    if run_limit is not None and consumed >= float(run_limit):
        raise DesignError(
            f"this design has consumed {consumed:g} percentage points, "
            f"which meets the run limit of {float(run_limit):g}",
            1,
        )
    if usage.used_percent >= PLAN_STOP_PERCENT and not state.get("approved"):
        raise DesignError(
            f"plan usedPercent is {usage.used_percent:g}, at or above {PLAN_STOP_PERCENT:g}. "
            "Refusing to continue until the user explicitly approves more spend. "
            "Tool approval is not budget approval.",
            1,
        )
    return state


def approve_budget(project: Path, confirmed: bool) -> dict:
    if not confirmed:
        raise DesignError(
            "refusing to record approval: the user did not explicitly approve more spend. "
            "Tool approval is not budget approval.",
            2,
        )
    state = _load(project)
    usage = _require_usage()
    state["used_percent"] = usage.used_percent
    state["plan"] = usage.plan
    state["resets_at"] = usage.resets_at
    state["approved"] = True
    state["approval"] = {
        "explicit": True,
        "used_percent": usage.used_percent,
        "recorded_at": _now(),
    }
    state["updated_at"] = _now()
    _save(project, state)
    return state


def _require_usage() -> PlanUsage:
    usage = read_plan_usage()
    if not usage.ok or usage.used_percent is None:
        detail = usage.detail or "usedPercent was missing"
        raise DesignError(f"usage cannot be read: {detail}. Stopping rather than guessing.", 1)
    return usage


def _consumed(state: dict) -> float:
    started = float(state["started_used_percent"])
    current = float(state["used_percent"])
    if current < started:
        return 0.0
    return current - started


def _load(project: Path) -> dict:
    path = state_path(project)
    if not path.is_file():
        raise DesignError("budget has not been started", 2)
    return json.loads(path.read_text(encoding="utf-8"))


def _save(project: Path, state: dict) -> None:
    path = state_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
