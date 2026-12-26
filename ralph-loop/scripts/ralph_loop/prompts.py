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


def script_block(validate: str | None = None) -> str:
    lines = [
        "Scripts:",
        f"- ralph-checkpoint: {leaf('ralph-checkpoint')}",
        f"- ralph-memory: {leaf('ralph-memory')}",
        f"- ralph-commit: {leaf('ralph-commit')}",
        f"- ralph-strategy: {leaf('ralph-strategy')}",
    ]
    if validate:
        lines.append(f"- validate: {validate}")
    return "\n".join(lines)


def draft_prompt(spec: str, discovery: dict) -> str:
    return f"""Mode: draft

Do not edit product code.

{script_block()}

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
    problem_text = ""
    if problem is not None:
        problem_text = "\nProblem file:\n" + json.dumps(problem, indent=2) + "\n"
    return f"""Mode: {mode}
Persona: {persona}

{script_block(validate)}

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
{problem_text}"""


def _task_view(task: dict) -> dict:
    keep = ("id", "title", "strategy", "seams", "levels", "security", "roster", "attempts", "decision_needed")
    return {key: task.get(key) for key in keep}
