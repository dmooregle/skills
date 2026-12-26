"""Command line for ralph and the leaf scripts personas are allowed to call."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ralph_loop.bundle import Bundle, find_project, utc_now
from ralph_loop.discover import command_present
from ralph_loop.errors import RalphError
from ralph_loop.gitwork import commit_task
from ralph_loop.agents import publish_chat_agents
from ralph_loop.loop import (
    execute_resume,
    execute_run,
    generate_bundle,
    purge_bundle,
    request_pause,
    status_report,
)


def main(argv: list[str] | None = None, command: str | None = None) -> int:
    if command is None:
        command = Path(sys.argv[0]).name
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if command == "ralph-checkpoint":
            return checkpoint()
        if command == "ralph-memory":
            return memory(args)
        if command == "ralph-commit":
            return commit(args)
        if command == "ralph-strategy":
            return strategy(args)
        return ralph(args)
    except RalphError as error:
        print(error, file=sys.stderr)
        return error.code


def ralph(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="ralph", description="Run a Ralph loop from a spec.")
    parser.add_argument("--gen-prompt", metavar="SPEC", help="Write a draft bundle from a markdown spec")
    parser.add_argument("--run", nargs="?", const="", metavar="PROMPT", help="Run PROMPT.md, or an alternate prompt file")
    parser.add_argument("--pause", action="store_true", help="Ask the running loop to stop at the next checkpoint")
    parser.add_argument("--resume", action="store_true", help="Continue a paused or blocked bundle")
    parser.add_argument("--status", action="store_true", help="Print bundle status as JSON")
    parser.add_argument("--purge", action="store_true", help="Delete .agents/ralph for this workspace")
    parser.add_argument("--publish-agents", action="store_true", help="Copy Ralph persona agents into ~/.grok/agents and ~/.cursor/agents")
    parsed = parser.parse_args(argv)
    chosen = [
        name
        for name, value in (
            ("gen-prompt", parsed.gen_prompt),
            ("run", parsed.run),
            ("pause", parsed.pause),
            ("resume", parsed.resume),
            ("status", parsed.status),
            ("purge", parsed.purge),
            ("publish-agents", parsed.publish_agents),
        )
        if value not in (None, False)
    ]
    if len(chosen) != 1:
        parser.error("choose one of --gen-prompt, --run, --pause, --resume, --status, --purge, --publish-agents")
    project = find_project()
    if parsed.gen_prompt is not None:
        generate_bundle(project, Path(parsed.gen_prompt))
        print(f"draft written to {project / '.agents' / 'ralph' / 'PROMPT.md'}")
        return 0
    if parsed.run is not None:
        prompt = Path(parsed.run) if parsed.run else None
        return execute_run(project, prompt)
    if parsed.pause:
        request_pause(project)
        print("pause requested")
        return 0
    if parsed.resume:
        return execute_resume(project)
    if parsed.status:
        print(json.dumps(status_report(project), indent=2))
        return 0
    if parsed.publish_agents:
        written = publish_chat_agents()
        print(f"published {len(written)} agent files")
        return 0
    purge_bundle(project)
    print("purged .agents/ralph")
    return 0


def checkpoint() -> int:
    bundle = Bundle(find_project())
    paused = bundle.pause_requested()
    print(json.dumps({"pause": paused}))
    return 3 if paused else 0


def memory(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="ralph-memory")
    parser.add_argument("--json", dest="payload", help="Memory record as JSON")
    parser.add_argument("--summary", default="")
    parser.add_argument("--task")
    parser.add_argument("--persona")
    parser.add_argument("--outcome")
    parsed = parser.parse_args(argv)
    if parsed.payload:
        record = json.loads(parsed.payload)
    else:
        record = {
            "summary": parsed.summary,
            "task_id": parsed.task,
            "persona": parsed.persona,
            "outcome": parsed.outcome,
            "kind": "note",
        }
    bundle = Bundle(find_project())
    if not bundle.exists():
        raise RalphError("no Ralph bundle", 2)
    bundle.append_memory(record)
    return 0


def commit(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="ralph-commit")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--title", required=True)
    parsed = parser.parse_args(argv)
    project = find_project()
    bundle = Bundle(project)
    message = commit_task(project, bundle.root, parsed.task_id, parsed.title)
    print(message)
    return 0


def strategy(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="ralph-strategy")
    parser.add_argument("action", choices=("add-command", "set-level", "set-note"))
    parser.add_argument("--command")
    parser.add_argument("--level")
    parser.add_argument("--value")
    parser.add_argument("--note")
    parsed = parser.parse_args(argv)
    bundle = Bundle(find_project())
    if not bundle.exists():
        raise RalphError("no Ralph bundle", 2)
    data = bundle.load_strategy()
    if parsed.action == "set-note":
        data["notes"] = parsed.note or ""
    elif parsed.action == "set-level":
        if not parsed.level or not parsed.value:
            raise RalphError("set-level needs --level and --value", 2)
        levels = dict(data.get("levels") or {})
        levels[parsed.level] = parsed.value
        data["levels"] = levels
    elif parsed.action == "add-command":
        command = (parsed.command or "").strip()
        if not command:
            raise RalphError("add-command needs --command", 2)
        path = bundle.root / "validate"
        text = path.read_text(encoding="utf-8") if path.is_file() else "#!/bin/sh\nset -eu\n"
        if command not in text:
            quoted = command.replace("'", "'\\''")
            text += f"\n# ralph-added: {command}\nrun_cmd ralph-added sh -c '{quoted}'\n"
            path.write_text(text)
            path.chmod(0o755)
        existing = data.get("existing_command")
        if data.get("project_kind") == "existing" and existing and not command_present(path.read_text(encoding="utf-8"), existing):
            raise RalphError("refusing to drop the existing test command", 2)
    bundle.save_strategy(data)
    print(json.dumps({"ok": True, "at": utc_now()}))
    return 0
