"""One-shot headless agent processes."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AgentOutput:
    result: dict | None
    returncode: int
    session_id: str
    stdout: str
    stderr: str


class AgentClient:
    def __init__(self, binary: str | None = None):
        self.binary = binary or os.environ.get("RALPH_AGENT", "agent")

    def build_command(
        self,
        *,
        prompt: Path,
        schema: dict,
        max_turns: int,
        project: Path,
        session_id: str,
        agent: Path,
        tools: list[str] | None = None,
        model: str | None = None,
    ) -> list[str]:
        command = [
            self.binary,
            "-p",
            "--agent",
            str(agent),
            "--prompt-file",
            str(prompt),
            "--always-approve",
            "--no-subagents",
            "--no-plan",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(schema),
            "--max-turns",
            str(max_turns),
            "--cwd",
            str(project),
            "--session-id",
            session_id,
        ]
        if tools:
            command.extend(["--tools", ",".join(tools)])
        if model:
            command.extend(["--model", model])
        return command

    def run(
        self,
        *,
        prompt: Path,
        schema: dict,
        max_turns: int,
        project: Path,
        agent: Path,
        tools: list[str] | None = None,
        model: str | None = None,
        session_id: str | None = None,
    ) -> AgentOutput:
        session = session_id or str(uuid.uuid4())
        env = os.environ.copy()
        env["RALPH_PROJECT"] = str(project)
        env["RALPH_BUNDLE"] = str(project / ".agents" / "ralph")
        command = self.build_command(
            prompt=prompt,
            schema=schema,
            max_turns=max_turns,
            project=project,
            session_id=session,
            agent=agent,
            tools=tools,
            model=model,
        )
        completed = subprocess.run(
            command,
            cwd=project,
            text=True,
            capture_output=True,
            env=env,
            check=False,
        )
        return AgentOutput(
            result=extract_result(completed.stdout),
            returncode=completed.returncode,
            session_id=session,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )


def extract_result(stdout: str) -> dict | None:
    text = stdout.strip()
    if not text:
        return None
    candidates = []
    try:
        candidates.append(json.loads(text))
    except json.JSONDecodeError:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                candidates.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    for candidate in candidates:
        found = _find_outcome(candidate)
        if found:
            return found
    return None


def _find_outcome(node):
    if isinstance(node, dict):
        if "outcome" in node and "summary" in node:
            return node
        if "prompt_markdown" in node and "tasks" in node:
            return node
        for value in node.values():
            found = _find_outcome(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_outcome(item)
            if found:
                return found
    return None
