"""Read and write the .agents/ralph bundle. Scripts are the only writers."""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from ralph_loop.control import blank_runtime, merge_limits
from ralph_loop.errors import RalphError

UNSET_MARKER = "RALPH_VALIDATE_UNSET=1"
ACTIVE_STATUSES = {"draft", "running", "paused", "blocked"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def find_project(start: Path | None = None) -> Path:
    env = os.environ.get("RALPH_PROJECT")
    if env:
        return Path(env).resolve()
    current = Path(start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".agents" / "ralph").is_dir():
            return candidate
    return current


class Bundle:
    def __init__(self, project: Path):
        self.project = Path(project).resolve()
        self.root = self.project / ".agents" / "ralph"

    def exists(self) -> bool:
        return self.root.is_dir() and (self.root / "state.json").is_file()

    def load_state(self) -> dict:
        return self._read(self.root / "state.json")

    def save_state(self, state: dict) -> None:
        state["updated_at"] = utc_now()
        self._write(self.root / "state.json", state)

    def load_tasks(self) -> list[dict]:
        payload = self._read(self.root / "tasks.json")
        return list(payload["tasks"])

    def save_tasks(self, tasks: list[dict]) -> None:
        self._write(self.root / "tasks.json", {"tasks": tasks})

    def load_limits(self) -> dict:
        path = self.root / "limits.json"
        data = self._read(path) if path.is_file() else {}
        return merge_limits(data)

    def load_budget(self) -> dict:
        path = self.root / "budget.json"
        if path.is_file():
            return self._read(path)
        return fresh_budget()

    def save_budget(self, budget: dict) -> None:
        self._write(self.root / "budget.json", budget)

    def load_strategy(self) -> dict:
        return self._read(self.root / "test-strategy.json")

    def save_strategy(self, strategy: dict) -> None:
        self._write(self.root / "test-strategy.json", strategy)
        (self.root / "test-strategy.md").write_text(render_strategy(strategy))

    def append_memory(self, record: dict) -> None:
        record.setdefault("ts", utc_now())
        path = self.root / "memory.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.render_memory()

    def read_memory(self) -> list[dict]:
        path = self.root / "memory.jsonl"
        if not path.is_file():
            return []
        records = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                records.append(json.loads(line))
        return records

    def render_memory(self) -> None:
        lines = ["# Memory", ""]
        for record in self.read_memory():
            title = record.get("kind") or record.get("outcome") or "note"
            who = record.get("persona") or "loop"
            lines.append(f"## {record.get('ts', '')} {who} {title}")
            lines.append("")
            lines.append(record.get("summary") or "")
            lines.append("")
        (self.root / "MEMORY.md").write_text("\n".join(lines).rstrip() + "\n")

    def slice_memory(self, task_id: str) -> list[dict]:
        chosen = []
        for record in self.read_memory():
            if record.get("open") or record.get("kind") in {"seed", "constraint", "resolution", "problem"}:
                chosen.append(record)
            elif record.get("task_id") in {task_id, None}:
                chosen.append(record)
        open_ones = [item for item in chosen if item.get("open") or item.get("kind") == "constraint"]
        rest = [item for item in chosen if item not in open_ones]
        return open_ones + rest[-20:]

    def write_problem(self, problem: dict) -> None:
        problem.setdefault("resolution", "")
        self._write(self.root / "problem.json", problem)
        (self.root / "PROBLEM.md").write_text(render_problem(problem))

    def read_problem(self) -> dict | None:
        path = self.root / "problem.json"
        if not path.is_file():
            return None
        return self._read(path)

    def clear_problem(self) -> None:
        for name in ("problem.json", "PROBLEM.md"):
            path = self.root / name
            if path.exists():
                path.unlink()

    def pause_requested(self) -> bool:
        return (self.root / "PAUSE").is_file()

    def validate_text(self) -> str:
        path = self.root / "validate"
        if not path.is_file():
            return ""
        return path.read_text(encoding="utf-8")

    def validate_ready(self) -> bool:
        text = self.validate_text()
        return bool(text.strip()) and UNSET_MARKER not in text

    def ensure_dirs(self) -> None:
        for path in (
            self.root,
            self.root / "tasks",
            self.root / "prompts",
            self.root / "logs",
            self.root / "agents",
        ):
            path.mkdir(parents=True, exist_ok=True)

    def archive_if_done(self) -> None:
        if not self.exists():
            return
        status = self.load_state().get("status")
        if status in ACTIVE_STATUSES:
            raise RalphError(
                f"a bundle is {status}; resume it or run ralph --purge",
                2,
            )
        if status == "done":
            stamp = utc_now().replace(":", "").replace("-", "")
            dest_root = self.project / ".agents" / "ralph-previous"
            dest_root.mkdir(parents=True, exist_ok=True)
            shutil.move(str(self.root), str(dest_root / stamp))

    def _read(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def _write(self, path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def fresh_budget(tasks_total: int = 0) -> dict:
    return {
        "usedPercent": None,
        "plan": None,
        "resetsAt": None,
        "run_tokens": 0,
        "run_cost": 0,
        "tasks_done": 0,
        "tasks_total": tasks_total,
        "task_id": None,
        "persona": None,
        "usage_failures": 0,
        "sessions": [],
    }


def fresh_task(payload: dict) -> dict:
    task = blank_runtime()
    task.update(payload)
    task["attempts"] = {name: 0 for name in ("architect", "coder", "tester", "reviewer", "security")}
    return task


def render_strategy(strategy: dict) -> str:
    lines = [
        "# Test strategy",
        "",
        f"Project: {strategy.get('project_kind', 'unknown')}",
        f"Existing command: {strategy.get('existing_command') or '(none)'}",
        f"End-to-end harness: {bool(strategy.get('e2e_harness'))}",
        f"User-visible flow: {bool(strategy.get('user_visible_flow'))}",
        "",
        "## Levels",
        "",
    ]
    for name, value in (strategy.get("levels") or {}).items():
        lines.append(f"- {name}: {value}")
    notes = strategy.get("notes") or ""
    if notes:
        lines.extend(["", "## Notes", "", notes])
    return "\n".join(lines).rstrip() + "\n"


def render_problem(problem: dict) -> str:
    lines = [
        f"# Problem: {problem.get('reason', 'stopped')}",
        "",
        f"Task: {problem.get('task_id') or ''}",
        f"Persona: {problem.get('persona') or ''}",
        "",
        problem.get("decision_needed") or "",
        "",
        "## What was tried",
        "",
        problem.get("tried") or "",
        "",
        "## Test output",
        "",
        "```",
        problem.get("validate_tail") or "",
        "```",
        "",
        "## Resolution",
        "",
        problem.get("resolution") or "(empty)",
        "",
    ]
    return "\n".join(lines)


def memory_slice_text(records: list[dict]) -> str:
    if not records:
        return "(no memory yet)"
    return json.dumps(records, indent=2, ensure_ascii=False)
