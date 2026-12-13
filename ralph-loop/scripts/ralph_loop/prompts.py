"""Prompt files for one-shot persona processes."""

from __future__ import annotations

import json
from pathlib import Path

from ralph_loop.bundle import memory_slice_text

SCRIPTS_DIR = Path(__file__).resolve().parent.parent

PERSONA_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "outcome": {"type": "string", "enum": ["pass", "fail", "blocked", "paused"]},
        "signature": {"type": "string"},
        "summary": {"type": "string"},
        "question": {"type": "string"},
        "files": {"type": "array", "items": {"type": "string"}},
        "validate_exit": {"type": "integer"},
        "tests_changed": {"type": "boolean"},
        "credential_missing": {"type": "boolean"},
        "security": {"type": "boolean"},
        "resolution": {"type": "string"},
        "guidance": {"type": "object", "additionalProperties": {"type": "string"}},
        "roster": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["outcome", "summary"],
}

DRAFT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "prompt_markdown": {"type": "string"},
        "summary": {"type": "string"},
        "constraints": {"type": "array", "items": {"type": "string"}},
        "user_visible_flow": {"type": "boolean"},
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "title": {"type": "string"},
                    "strategy": {"type": "string", "enum": ["tdd", "test-after"]},
                    "seams": {"type": "array", "items": {"type": "string"}},
                    "levels": {"type": "array", "items": {"type": "string"}},
                    "security": {"type": "boolean"},
                    "guidance": {"type": "object", "additionalProperties": {"type": "string"}},
                },
                "required": ["title", "strategy", "seams", "guidance"],
            },
        },
    },
    "required": ["prompt_markdown", "summary", "tasks"],
}


def leaf(name: str) -> str:
    return str(SCRIPTS_DIR / name)


def draft_prompt(spec: str, discovery: dict) -> str:
    return f"""You are the Ralph Architect preparing a draft. Do not edit product code.

The supervisor will write the control files from your structured result. Choose a cheap verification strategy per task:
- tdd when the task has concrete observable behavior and the suite is cheap to run. Red-green stays inside the Coder's one process, one seam at a time.
- test-after otherwise.

Set security true only when that task touches authentication, authorization, sessions, user input, uploads, payments, or outbound requests.

Name the seams to test. Set user_visible_flow true only when the spec's done condition is a user-visible flow.

Discovery:
{json.dumps(discovery, indent=2)}

Spec:
{spec}
"""


def persona_prompt(
    *,
    persona: str,
    mode: str,
    prompt_md: str,
    task: dict,
    guidance: str,
    memory: list[dict],
    validate: str,
    strategy: dict,
    problem: dict | None = None,
) -> str:
    rules = _rules(persona, mode, validate)
    problem_text = ""
    if problem is not None:
        problem_text = "\nProblem file:\n" + json.dumps(problem, indent=2) + "\n"
    return f"""You are the Ralph {persona}. One task. One process. Stop when the task step is done.

{rules}

Standing prompt:
{prompt_md}

Task:
{json.dumps(_task_view(task), indent=2)}

Guidance:
{guidance or "(none)"}

Test strategy:
{json.dumps(strategy, indent=2)}

Memory slice:
{memory_slice_text(memory)}
{problem_text}
Call `{leaf("ralph-checkpoint")}` before validation, after validation, and before any commit.
If it exits 3, call `{leaf("ralph-memory")}` with a short pause note and stop. Your outcome is paused.
Do not call `ralph`. Do not start another persona.
"""


def _task_view(task: dict) -> dict:
    keep = ("id", "title", "strategy", "seams", "levels", "security", "roster", "attempts", "decision_needed")
    return {key: task.get(key) for key in keep}


def _rules(persona: str, mode: str, validate: str) -> str:
    common = (
        f"Run tests only through `{validate}`. "
        "A skipped test or an empty suite is a failure. "
        "A missing credential or external service is outcome blocked with credential_missing true. "
        "Do not invent a commit message."
    )
    if persona == "architect" and mode == "open":
        return (
            "Read the task and write guidance for the coder, tester, and reviewer. "
            "Put that guidance in the guidance object. "
            "Set security true only for authentication, authorization, sessions, user input, "
            "uploads, payments, or outbound requests on this task. "
            "Answer from the spec. If the spec cannot answer a product decision, outcome blocked "
            "and put the question in question. Otherwise outcome pass."
        )
    if persona == "architect" and mode in {"resolve", "apply-problem"}:
        return (
            "A persona is stuck. Apply a resolution the user already wrote, when one is present. "
            "Otherwise decide from the spec and the problem file. "
            "On a pass, put the decision in resolution. "
            "If the spec cannot answer it, outcome blocked and put one question in question."
        )
    if persona == "coder":
        return (
            "Implement the task in module code and tests. "
            "When strategy is tdd, write one failing test, then the code that makes it pass, and repeat, "
            "calling validate each cycle. "
            "When strategy is test-after, implement the behavior and the tests that the new code requires. "
            "Tests must be real. No empty, skipped, or commented-out tests. "
            + common
        )
    if persona == "tester":
        return (
            "Review the tests the coder wrote against the seams, the spec, and the required levels. "
            "Consider integration and end-to-end gaps that the strategy marks as required. "
            "When the coder's tests are sufficient and validate already passed, outcome pass, "
            "tests_changed false, and do not run the suite again. "
            "When a required level is missing, add or change project tests, append the command with "
            f"`{leaf('ralph-strategy')}`, then run `{validate}`. "
            "On an existing project, leave the original suite command in validate. "
            "When a level is outside the strategy, record the gap with ralph-strategy and do not build a harness. "
            "An existing project with no end-to-end harness gets a recorded gap, not a new framework. "
            + common
        )
    if persona == "security":
        return (
            "Review this task for an exploitable issue or a spec miss on the security surface. "
            "Do not commit. "
            "An exploitable issue or a spec miss is outcome fail with a stable signature. "
            "A hardening note is outcome pass and a one-line summary. "
            + common
        )
    if persona == "reviewer":
        return (
            "Check the diff against the task and the standing prompt. "
            f"Run `{validate}`. On a green result, commit with `{leaf('ralph-commit')} --task-id <id> --title <title>`. "
            "A spec miss is outcome fail with a stable signature. "
            + common
        )
    return common
