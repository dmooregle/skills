"""Pure scheduling rules for one task. No I/O."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_LIMITS = {
    "coder_attempts": 3,
    "tester_attempts": 2,
    "reviewer_attempts": 2,
    "invocations_per_task": 12,
    "plan_stop_percent": 90,
    "turns": {
        "architect": 12,
        "coder": 25,
        "tester": 15,
        "reviewer": 12,
        "security": 12,
    },
    "models": {
        "architect": "",
        "coder": "",
        "tester": "",
        "reviewer": "",
        "security": "",
    },
}

ATTEMPT_PERSONAS = ("architect", "coder", "tester", "reviewer", "security")

SECURITY_PHRASES = (
    "authentication",
    "authorization",
    "session",
    "user input",
    "upload",
    "payment",
    "outbound",
    "login",
    "password",
    "csrf",
    "xss",
    "credential",
)


@dataclass(frozen=True)
class Step:
    kind: str
    persona: str | None = None
    mode: str | None = None
    reason: str | None = None


def merge_limits(data: dict | None) -> dict:
    raw = dict(data or {})
    merged = dict(DEFAULT_LIMITS)
    turns = dict(DEFAULT_LIMITS["turns"])
    turns.update(raw.get("turns") or {})
    models = dict(DEFAULT_LIMITS["models"])
    models.update(raw.get("models") or {})
    for key, value in raw.items():
        if key not in {"turns", "models"}:
            merged[key] = value
    merged["turns"] = turns
    merged["models"] = models
    return merged


def blank_runtime() -> dict:
    return {
        "status": "pending",
        "attempts": {name: 0 for name in ATTEMPT_PERSONAS},
        "invocations": 0,
        "last_persona": None,
        "last_mode": None,
        "last_outcome": None,
        "last_signature": None,
        "signature_streak": 0,
        "resolve_used": False,
        "crash_retries": {},
        "bonus_persona": None,
        "last_summary": "",
        "decision_needed": "",
        "last_files": [],
    }


def security_allowed(task: dict) -> bool:
    parts = [task.get("title") or "", " ".join(task.get("seams") or [])]
    guidance = task.get("guidance_text") or task.get("guidance") or {}
    if isinstance(guidance, dict):
        parts.extend(str(value) for value in guidance.values())
    else:
        parts.append(str(guidance))
    blob = " ".join(parts).lower()
    return any(phrase in blob for phrase in SECURITY_PHRASES)


def normalize_roster(task: dict) -> dict:
    if task.get("security") and not security_allowed(task):
        task["security"] = False
    roster = ["coder", "tester"]
    if task.get("security"):
        roster.append("security")
    roster.append("reviewer")
    task["roster"] = roster
    return task


def apply_result(task: dict, *, persona: str, mode: str, result: dict) -> dict:
    outcome = result.get("outcome") or "crash"
    task["last_persona"] = persona
    task["last_mode"] = mode
    task["last_outcome"] = outcome
    task["last_summary"] = result.get("summary") or ""
    task["last_files"] = list(result.get("files") or [])
    if outcome in {"paused", "crash"}:
        return task
    task["attempts"][persona] = task["attempts"].get(persona, 0) + 1
    if persona == "coder":
        task["tester_passed"] = False
    if outcome == "fail":
        signature = result.get("signature") or task["last_summary"] or "fail"
        if signature == task.get("last_signature"):
            task["signature_streak"] = int(task.get("signature_streak") or 0) + 1
        else:
            task["signature_streak"] = 1
        task["last_signature"] = signature
    elif outcome == "pass":
        task["signature_streak"] = 0
        task["last_signature"] = None
        if persona == "tester":
            task["tester_passed"] = True
    if result.get("credential_missing") or outcome == "blocked":
        task["last_outcome"] = "blocked"
        task["decision_needed"] = result.get("question") or task["last_summary"]
    if persona == "architect" and mode == "open" and outcome == "pass":
        if "security" in result:
            task["security"] = bool(result["security"])
        if result.get("guidance"):
            task["guidance_text"] = result["guidance"]
        normalize_roster(task)
    if persona == "architect" and mode in {"resolve", "apply-problem"}:
        task["resolution"] = result.get("resolution") or ""
        if outcome != "pass" or not task["resolution"]:
            task["last_outcome"] = "blocked"
            task["decision_needed"] = result.get("question") or task["last_summary"]
    return task


def next_step(task: dict, limits: dict) -> Step:
    if task.get("status") == "done":
        return Step("done")
    if task.get("bonus_persona"):
        return Step("persona", task["bonus_persona"], "bonus", "bonus")
    if int(task.get("invocations") or 0) >= int(limits["invocations_per_task"]):
        return Step("block", reason="invocation-cap")
    outcome = task.get("last_outcome")
    persona = task.get("last_persona")
    mode = task.get("last_mode")
    if outcome == "paused" and persona:
        return Step("persona", persona, mode or "work", "resume-pause")
    if outcome == "blocked":
        return Step("block", reason="blocked")
    if outcome == "crash" and persona:
        retries = int((task.get("crash_retries") or {}).get(persona) or 0)
        if retries >= 1:
            return Step("block", reason="crash")
        return Step("persona", persona, mode or "work", "crash-retry")
    if int(task["attempts"]["architect"]) == 0:
        return Step("persona", "architect", "open")
    if persona == "architect" and mode == "open" and outcome == "fail":
        return Step("block", reason="blocked")
    if (
        outcome == "fail"
        and int(task.get("signature_streak") or 0) >= 2
        and not task.get("resolve_used")
    ):
        if int(task["attempts"]["coder"]) >= int(limits["coder_attempts"]):
            return Step("block", reason="retries")
        return Step("persona", "architect", "resolve")
    if _needs_coder(task):
        if int(task["attempts"]["coder"]) >= int(limits["coder_attempts"]):
            return Step("block", reason="retries")
        return Step("persona", "coder", "work")
    if persona == "coder" and outcome == "pass":
        if int(task["attempts"]["tester"]) >= int(limits["tester_attempts"]):
            return Step("block", reason="retries")
        return Step("persona", "tester", "work")
    if persona == "tester" and outcome == "pass":
        if "security" in task.get("roster", []):
            return Step("persona", "security", "work")
        return _reviewer_step(task, limits)
    if persona == "security" and outcome == "pass":
        return _reviewer_step(task, limits)
    if persona == "reviewer" and outcome == "pass":
        return Step("done")
    return Step("block", reason="retries")


def _needs_coder(task: dict) -> bool:
    persona = task.get("last_persona")
    mode = task.get("last_mode")
    outcome = task.get("last_outcome")
    if persona == "architect" and mode in {"open", "resolve", "apply-problem"} and outcome == "pass":
        return True
    if outcome == "fail" and persona in {"coder", "tester", "reviewer", "security"}:
        return True
    return False


def _reviewer_step(task: dict, limits: dict) -> Step:
    if int(task["attempts"]["reviewer"]) >= int(limits["reviewer_attempts"]):
        return Step("block", reason="retries")
    return Step("persona", "reviewer", "work")
