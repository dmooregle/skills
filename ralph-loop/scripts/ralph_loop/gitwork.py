"""Branch and commit rules. Commits stay off main and master."""

from __future__ import annotations

import subprocess
from pathlib import Path

from ralph_loop.errors import RalphError


def _git(project: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=project,
        text=True,
        capture_output=True,
        check=check,
    )


def current_branch(project: Path) -> str | None:
    result = _git(project, "rev-parse", "--abbrev-ref", "HEAD", check=False)
    if result.returncode != 0:
        raise RalphError("this workspace is not a git repository", 2)
    name = result.stdout.strip()
    if name == "HEAD":
        return None
    return name


def ensure_feature_branch(project: Path, slug: str) -> str:
    branch = current_branch(project)
    if branch is None:
        raise RalphError("detached HEAD; check out a branch before ralph --run", 2)
    if branch not in {"main", "master"}:
        return branch
    target = f"ralph/{slug}"
    exists = _git(project, "rev-parse", "--verify", "--quiet", target, check=False)
    if exists.returncode == 0:
        _git(project, "checkout", target)
    else:
        _git(project, "checkout", "-b", target)
    return target


def commit_task(project: Path, bundle_root: Path, task_id: str, title: str) -> str:
    branch = current_branch(project)
    if branch is None or branch in {"main", "master"}:
        raise RalphError("ralph-commit refuses to commit on main, master, or a detached HEAD", 2)
    validate = bundle_root / "validate"
    if not validate.is_file():
        raise RalphError("validate is missing", 2)
    from ralph_loop.bundle import UNSET_MARKER

    if UNSET_MARKER in validate.read_text(encoding="utf-8"):
        raise RalphError("validate still has the placeholder command", 2)
    strategy_path = bundle_root / "test-strategy.json"
    if strategy_path.is_file():
        import json

        strategy = json.loads(strategy_path.read_text(encoding="utf-8"))
        command = strategy.get("existing_command")
        if strategy.get("project_kind") == "existing" and command:
            if command not in validate.read_text(encoding="utf-8"):
                raise RalphError("validate no longer runs the existing test command", 2)
    result = subprocess.run(
        ["sh", str(validate)],
        cwd=project,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        tail = (result.stdout + result.stderr)[-4000:]
        raise RalphError(f"validate failed\n{tail}", 1)
    message = f"ralph: {task_id} {title}".strip()
    dirty = _git(project, "status", "--porcelain", check=False).stdout.strip()
    if dirty:
        _git(
            project,
            "add",
            "-A",
            "--",
            ".",
            ":(exclude).agents",
            ":(exclude).env",
            ":(exclude).env.*",
        )
        committed = _git(project, "commit", "-m", message, check=False)
        if committed.returncode != 0:
            raise RalphError(committed.stderr.strip() or "git commit failed", 1)
        return message
    last = _git(project, "log", "-1", "--format=%s", check=False)
    if last.returncode == 0 and last.stdout.strip().startswith(f"ralph: {task_id} "):
        return last.stdout.strip()
    raise RalphError("nothing to commit for this task", 1)
