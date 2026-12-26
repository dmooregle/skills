"""Generate a bundle and walk its task queue."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from ralph_loop.agent import AgentClient, AgentOutput
from ralph_loop.agents import install_definitions, resolve_definition, resolve_model, tools_for
from ralph_loop.bundle import Bundle, fresh_budget, fresh_task, utc_now
from ralph_loop.control import DEFAULT_LIMITS, apply_result, next_step, normalize_roster
from ralph_loop.discover import discover, render_validate
from ralph_loop.errors import RalphError
from ralph_loop.gitwork import commit_task, ensure_feature_branch
from ralph_loop.prompts import DRAFT_SCHEMA, PERSONA_SCHEMA, draft_prompt, persona_prompt
from ralph_loop.usage import UsageClient


def generate_bundle(project: Path, spec_path: Path, agent: AgentClient | None = None) -> dict:
    project = Path(project).resolve()
    spec_path = Path(spec_path).resolve()
    if not spec_path.is_file():
        raise RalphError(f"spec not found: {spec_path}", 2)
    bundle = Bundle(project)
    bundle.archive_if_done()
    spec = spec_path.read_text(encoding="utf-8")
    found = discover(project)
    client = agent or AgentClient()
    prompt_file = project / ".agents" / "ralph-draft-prompt.md"
    prompt_file.parent.mkdir(parents=True, exist_ok=True)
    prompt_file.write_text(
        draft_prompt(
            spec,
            {
                "project_kind": found.project_kind,
                "command": found.command,
                "language": found.language,
                "e2e_harness": found.e2e_harness,
                "test_files": found.test_files,
            },
        )
    )
    try:
        definition = resolve_definition(project, "architect")
        output = client.run(
            prompt=prompt_file,
            schema=DRAFT_SCHEMA,
            max_turns=DEFAULT_LIMITS["turns"]["architect"],
            project=project,
            agent=definition,
            tools=tools_for("architect"),
            model=resolve_model(DEFAULT_LIMITS, "architect", definition),
        )
    finally:
        if prompt_file.exists():
            prompt_file.unlink()
    result = _require_result(output, "gen-prompt")
    tasks = _tasks_from_draft(result)
    if not tasks:
        raise RalphError("gen-prompt returned no tasks", 1)
    strategy = _strategy(found, result, tasks)
    for task in tasks:
        if strategy["levels"].get("e2e") != "required":
            task["levels"] = [level for level in task.get("levels") or [] if level != "e2e"]
        normalize_roster(task)
    bundle.ensure_dirs()
    install_definitions(bundle.root)
    (bundle.root / "spec.md").write_text(spec)
    (bundle.root / "PROMPT.md").write_text(result["prompt_markdown"].strip() + "\n")
    validate = render_validate(found)
    validate_path = bundle.root / "validate"
    validate_path.write_text(validate)
    validate_path.chmod(0o755)
    for task in tasks:
        _write_guidance(bundle, task)
    bundle.save_tasks(tasks)
    bundle.save_strategy(strategy)
    bundle.save_state(
        {
            "status": "draft",
            "pid": None,
            "slug": _slug(spec, spec_path),
            "spec": "spec.md",
            "prompt": "PROMPT.md",
            "prompt_override": None,
            "branch": None,
            "task_id": None,
            "persona": None,
            "mode": None,
            "awaiting_result": False,
            "created_at": utc_now(),
        }
    )
    bundle.save_budget(fresh_budget(len(tasks)))
    (bundle.root / "limits.json").write_text(json.dumps(DEFAULT_LIMITS, indent=2) + "\n")
    bundle.append_memory(
        {
            "kind": "seed",
            "persona": "architect",
            "task_id": None,
            "summary": result.get("summary") or "Draft created",
            "outcome": "pass",
            "open": False,
        }
    )
    for constraint in result.get("constraints") or []:
        bundle.append_memory(
            {
                "kind": "constraint",
                "persona": "architect",
                "task_id": None,
                "summary": constraint,
                "open": True,
            }
        )
    return bundle.load_state()


def execute_run(project: Path, prompt: Path | None = None, agent=None, usage=None) -> int:
    bundle = Bundle(project)
    _require_bundle(bundle)
    state = bundle.load_state()
    if state.get("status") == "done":
        raise RalphError("this bundle is done; run ralph --gen-prompt or ralph --purge", 2)
    if state.get("status") in {"paused", "blocked"}:
        raise RalphError("this bundle is paused or blocked; run ralph --resume", 2)
    if state.get("status") == "running" and _supervisor_alive(state):
        raise RalphError("a supervisor is already running", 2)
    if state.get("status") == "running":
        raise RalphError("the last supervisor died; run ralph --resume", 2)
    if not bundle.validate_ready():
        raise RalphError("edit .agents/ralph/validate and replace the placeholder test command", 2)
    if prompt is not None:
        prompt = Path(prompt).resolve()
        if not prompt.is_file():
            raise RalphError(f"prompt not found: {prompt}", 2)
        state["prompt_override"] = str(prompt)
    elif not (bundle.root / "PROMPT.md").is_file():
        raise RalphError("PROMPT.md is missing; run ralph --gen-prompt", 2)
    branch = ensure_feature_branch(Path(project), state["slug"])
    state["branch"] = branch
    return _supervise(bundle, state, agent or AgentClient(), usage or UsageClient())


def execute_resume(project: Path, agent=None, usage=None) -> int:
    bundle = Bundle(project)
    _require_bundle(bundle)
    state = bundle.load_state()
    if _supervisor_alive(state):
        raise RalphError("a supervisor is already running", 2)
    if state.get("status") == "draft":
        raise RalphError("the bundle is still a draft; run ralph --run", 2)
    if state.get("status") == "done":
        raise RalphError("this bundle is already done", 2)
    pause = bundle.root / "PAUSE"
    if pause.exists():
        pause.unlink()
    client = agent or AgentClient()
    meter = usage or UsageClient()
    if state.get("awaiting_result") and state.get("persona") and state.get("task_id"):
        _apply_crash(bundle, state)
    if state.get("status") == "blocked" or bundle.read_problem():
        if not _apply_problem(bundle, state, client, meter):
            return 4
    state["status"] = "running"
    return _supervise(bundle, state, client, meter)


def request_pause(project: Path) -> None:
    bundle = Bundle(project)
    _require_bundle(bundle)
    (bundle.root / "PAUSE").write_text(utc_now() + "\n")


def status_report(project: Path) -> dict:
    bundle = Bundle(project)
    if not bundle.exists():
        return {"status": "absent"}
    if (bundle.root / "memory.jsonl").is_file():
        bundle.render_memory()
    memory = bundle.read_memory()
    return {
        "status": bundle.load_state().get("status"),
        "state": bundle.load_state(),
        "budget": bundle.load_budget(),
        "last_memory": memory[-1] if memory else None,
        "problem": bundle.read_problem(),
    }


def purge_bundle(project: Path) -> None:
    bundle = Bundle(project)
    if bundle.exists():
        state = bundle.load_state()
        if state.get("status") == "running" and _supervisor_alive(state):
            raise RalphError("the loop is running; run ralph --pause before ralph --purge", 2)
    if bundle.root.exists():
        shutil.rmtree(bundle.root)


def _supervise(bundle: Bundle, state: dict, agent, usage) -> int:
    _start_caffeinate()
    state["pid"] = os.getpid()
    state["status"] = "running"
    bundle.save_state(state)
    try:
        code = _drive(bundle, state, agent, usage)
    except RalphError:
        _release_pid(bundle)
        raise
    except Exception as error:
        _stop_with_problem(
            bundle,
            state,
            _current_task(bundle, state),
            "crash",
            str(error),
        )
        _release_pid(bundle)
        raise RalphError(str(error), 1) from error
    _release_pid(bundle)
    return code


def _drive(bundle: Bundle, state: dict, agent, usage) -> int:
    while True:
        tasks = bundle.load_tasks()
        pending = [task for task in tasks if task.get("status") != "done"]
        if not pending:
            state["status"] = "done"
            state["task_id"] = None
            state["persona"] = None
            bundle.save_state(state)
            _refresh_budget_counts(bundle)
            return 0
        task = pending[0]
        task["status"] = "active"
        _replace_task(bundle, task)
        while task.get("status") != "done":
            if bundle.pause_requested():
                state["status"] = "paused"
                state["task_id"] = task["id"]
                bundle.save_state(state)
                _replace_task(bundle, task)
                return 0
            limits = bundle.load_limits()
            step = next_step(task, limits)
            if step.kind == "block":
                _stop_with_problem(bundle, state, task, step.reason or "blocked", task.get("decision_needed") or "")
                return 4
            if step.kind == "done":
                try:
                    commit_task(bundle.project, bundle.root, task["id"], task["title"])
                except RalphError as error:
                    apply_result(
                        task,
                        persona="reviewer",
                        mode="work",
                        result={
                            "outcome": "fail",
                            "signature": "validate-or-commit",
                            "summary": str(error),
                        },
                    )
                    _replace_task(bundle, task)
                    continue
                task["status"] = "done"
                _replace_task(bundle, task)
                _refresh_budget_counts(bundle)
                break
            reason = _check_budget(bundle, usage, limits, task["id"], step.persona)
            if reason:
                _stop_with_problem(bundle, state, task, reason, f"stopped for {reason}")
                return 4
            _spawn(bundle, state, agent, usage, task, step, limits)
            if task.get("last_outcome") == "paused" or bundle.pause_requested():
                state["status"] = "paused"
                bundle.save_state(state)
                _replace_task(bundle, task)
                return 0
            _replace_task(bundle, task)


def _spawn(bundle, state, agent, usage, task, step, limits) -> None:
    if step.reason == "crash-retry":
        retries = dict(task.get("crash_retries") or {})
        retries[step.persona] = int(retries.get(step.persona) or 0) + 1
        task["crash_retries"] = retries
    if step.mode == "resolve":
        task["resolve_used"] = True
    if step.reason == "bonus":
        task["bonus_persona"] = None
    task["invocations"] = int(task.get("invocations") or 0) + 1
    state["task_id"] = task["id"]
    state["persona"] = step.persona
    state["mode"] = step.mode
    state["awaiting_result"] = True
    bundle.save_state(state)
    _replace_task(bundle, task)
    prompt_path = bundle.root / "prompts" / f"{task['id']}-{step.persona}.md"
    guidance = _read_guidance(bundle, task, step.persona)
    problem = bundle.read_problem() if step.mode == "apply-problem" else None
    prompt_path.write_text(
        persona_prompt(
            persona=step.persona,
            mode=step.mode or "work",
            prompt_md=_standing_prompt(bundle, state),
            task=task,
            guidance=guidance,
            memory=bundle.slice_memory(task["id"]),
            validate=str(bundle.root / "validate"),
            strategy=bundle.load_strategy(),
            problem=problem,
        )
    )
    turns = int(limits["turns"].get(step.persona, 12))
    definition = resolve_definition(bundle.project, step.persona)
    output = agent.run(
        prompt=prompt_path,
        schema=PERSONA_SCHEMA,
        max_turns=turns,
        project=bundle.project,
        agent=definition,
        tools=tools_for(step.persona),
        model=resolve_model(limits, step.persona, definition),
    )
    log = bundle.root / "logs" / f"{output.session_id}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(output.stdout + "\n" + output.stderr)
    result = output.result if output.returncode == 0 and output.result and output.result.get("outcome") else None
    if result is None:
        result = {
            "outcome": "crash",
            "summary": (output.stderr or output.stdout or "agent returned no structured result")[-1000:],
        }
    _add_session_usage(bundle, usage, output.session_id, task["id"], step.persona)
    apply_result(task, persona=step.persona, mode=step.mode or "work", result=result)
    if step.persona == "architect" and step.mode == "open" and result.get("outcome") == "pass":
        _write_guidance(bundle, task)
    state["awaiting_result"] = False
    bundle.save_state(state)
    bundle.append_memory(
        {
            "kind": "checkpoint",
            "task_id": task["id"],
            "persona": step.persona,
            "outcome": task.get("last_outcome"),
            "summary": task.get("last_summary") or "",
            "files": task.get("last_files") or [],
            "signature": task.get("last_signature"),
            "open": task.get("last_outcome") == "blocked",
        }
    )
    _replace_task(bundle, task)


def _apply_problem(bundle: Bundle, state: dict, agent, usage) -> bool:
    problem = bundle.read_problem()
    if not problem:
        return True
    task = _task_by_id(bundle, problem.get("task_id") or state.get("task_id"))
    if task is None:
        return True
    limits = bundle.load_limits()
    step_mode = "apply-problem"
    from ralph_loop.control import Step

    _spawn(
        bundle,
        state,
        agent,
        usage,
        task,
        Step("persona", "architect", step_mode),
        limits,
    )
    _replace_task(bundle, task)
    if task.get("last_outcome") == "pass" and task.get("resolution"):
        bundle.append_memory(
            {
                "kind": "resolution",
                "task_id": task["id"],
                "persona": "architect",
                "summary": task["resolution"],
                "open": False,
            }
        )
        persona = problem.get("persona") or "coder"
        if persona == "architect":
            persona = "coder"
        task["bonus_persona"] = persona
        task["last_outcome"] = "pass"
        task["status"] = "active"
        state["status"] = "running"
        bundle.clear_problem()
        _replace_task(bundle, task)
        bundle.save_state(state)
        return True
    problem["decision_needed"] = task.get("decision_needed") or problem.get("decision_needed")
    problem["resolution"] = ""
    bundle.write_problem(problem)
    state["status"] = "blocked"
    bundle.save_state(state)
    return False


def _apply_crash(bundle: Bundle, state: dict) -> None:
    task = _task_by_id(bundle, state.get("task_id"))
    if task is None:
        state["awaiting_result"] = False
        return
    apply_result(
        task,
        persona=state.get("persona") or "coder",
        mode=state.get("mode") or "work",
        result={"outcome": "crash", "summary": "supervisor exited before the persona finished"},
    )
    state["awaiting_result"] = False
    _replace_task(bundle, task)
    bundle.save_state(state)


def _check_budget(bundle, usage, limits, task_id, persona) -> str | None:
    budget = bundle.load_budget()
    plan = usage.plan()
    budget["task_id"] = task_id
    budget["persona"] = persona
    if not plan.ok or plan.used_percent is None:
        budget["usage_failures"] = int(budget.get("usage_failures") or 0) + 1
        bundle.save_budget(budget)
        if budget["usage_failures"] >= 2:
            return "budget-unknown"
        return None
    budget["usage_failures"] = 0
    budget["usedPercent"] = plan.used_percent
    budget["plan"] = plan.plan
    budget["resetsAt"] = plan.resets_at
    _fill_progress(bundle, budget)
    bundle.save_budget(budget)
    if float(plan.used_percent) >= float(limits["plan_stop_percent"]):
        return "plan-budget"
    return None


def _add_session_usage(bundle, usage, session_id, task_id, persona) -> None:
    budget = bundle.load_budget()
    session = usage.session(session_id)
    if session.tokens:
        budget["run_tokens"] = int(budget.get("run_tokens") or 0) + int(session.tokens)
    if session.cost:
        budget["run_cost"] = float(budget.get("run_cost") or 0) + float(session.cost)
    sessions = list(budget.get("sessions") or [])
    sessions.append(
        {
            "session_id": session_id,
            "task_id": task_id,
            "persona": persona,
            "tokens": session.tokens,
            "cost": session.cost,
        }
    )
    budget["sessions"] = sessions
    budget["task_id"] = task_id
    budget["persona"] = persona
    _fill_progress(bundle, budget)
    bundle.save_budget(budget)


def _fill_progress(bundle, budget) -> None:
    tasks = bundle.load_tasks() if (bundle.root / "tasks.json").is_file() else []
    budget["tasks_total"] = len(tasks)
    budget["tasks_done"] = sum(1 for task in tasks if task.get("status") == "done")


def _refresh_budget_counts(bundle) -> None:
    budget = bundle.load_budget()
    _fill_progress(bundle, budget)
    bundle.save_budget(budget)


def _stop_with_problem(bundle, state, task, reason, detail) -> None:
    if task is not None:
        task["status"] = "blocked"
        task["decision_needed"] = detail or task.get("decision_needed") or reason
        _replace_task(bundle, task)
    problem = {
        "reason": reason,
        "task_id": None if task is None else task.get("id"),
        "persona": None if task is None else task.get("last_persona"),
        "attempts": {} if task is None else task.get("attempts"),
        "signature": None if task is None else task.get("last_signature"),
        "tried": "" if task is None else (task.get("last_summary") or ""),
        "validate_tail": detail if reason == "validate-or-commit" else "",
        "files": [] if task is None else task.get("last_files") or [],
        "decision_needed": detail or reason,
        "resolution": "",
    }
    bundle.write_problem(problem)
    bundle.append_memory(
        {
            "kind": "problem",
            "task_id": problem["task_id"],
            "persona": problem["persona"],
            "summary": problem["decision_needed"],
            "outcome": reason,
            "open": True,
        }
    )
    state["status"] = "blocked"
    bundle.save_state(state)


def _tasks_from_draft(result: dict) -> list[dict]:
    tasks = []
    for index, raw in enumerate(result.get("tasks") or [], start=1):
        title = str(raw.get("title") or "").strip()
        if not title:
            continue
        strategy = raw.get("strategy") if raw.get("strategy") in {"tdd", "test-after"} else "test-after"
        task = fresh_task(
            {
                "id": f"t{index:02d}",
                "title": title,
                "strategy": strategy,
                "seams": [str(item) for item in raw.get("seams") or []],
                "levels": [str(item) for item in raw.get("levels") or ["unit"]],
                "security": bool(raw.get("security")),
                "guidance_text": raw.get("guidance") or {},
            }
        )
        normalize_roster(task)
        tasks.append(task)
    return tasks


def _strategy(found, result: dict, tasks: list[dict]) -> dict:
    user_flow = bool(result.get("user_visible_flow"))
    e2e = "gap"
    notes = ""
    if user_flow and (found.e2e_harness or found.project_kind == "new"):
        e2e = "required"
    elif user_flow:
        notes = (
            "The spec's done condition is a user-visible flow and this project has no "
            "end-to-end harness. Record the gap. Do not add a framework."
        )
    integration = "required" if any("integration" in task.get("levels", []) for task in tasks) else "gap"
    return {
        "project_kind": found.project_kind,
        "existing_command": found.command,
        "language": found.language,
        "e2e_harness": found.e2e_harness,
        "user_visible_flow": user_flow,
        "levels": {"unit": "required", "integration": integration, "e2e": e2e},
        "notes": notes,
    }


def _write_guidance(bundle: Bundle, task: dict) -> None:
    text = task.pop("guidance_text", None) or {}
    paths = dict(task.get("guidance") or {})
    if isinstance(text, dict):
        for persona, body in text.items():
            relative = f"tasks/{task['id']}/{persona}.md"
            path = bundle.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(body).rstrip() + "\n")
            paths[persona] = relative
    task["guidance"] = paths


def _read_guidance(bundle: Bundle, task: dict, persona: str) -> str:
    relative = (task.get("guidance") or {}).get(persona)
    if not relative:
        return ""
    path = bundle.root / relative
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def _standing_prompt(bundle: Bundle, state: dict) -> str:
    override = state.get("prompt_override")
    path = Path(override) if override else bundle.root / "PROMPT.md"
    if not path.is_file():
        raise RalphError(f"prompt file is missing: {path}", 2)
    return path.read_text(encoding="utf-8")


def _replace_task(bundle: Bundle, task: dict) -> None:
    tasks = bundle.load_tasks()
    for index, item in enumerate(tasks):
        if item.get("id") == task.get("id"):
            tasks[index] = task
            break
    else:
        tasks.append(task)
    bundle.save_tasks(tasks)


def _task_by_id(bundle: Bundle, task_id: str | None) -> dict | None:
    if not task_id:
        return None
    for task in bundle.load_tasks():
        if task.get("id") == task_id:
            return task
    return None


def _current_task(bundle: Bundle, state: dict) -> dict | None:
    return _task_by_id(bundle, state.get("task_id"))


def _require_bundle(bundle: Bundle) -> None:
    if not bundle.exists():
        raise RalphError("no Ralph bundle in this workspace; run ralph --gen-prompt <spec.md>", 2)


def _require_result(output: AgentOutput, label: str) -> dict:
    if output.returncode != 0 or not output.result:
        detail = (output.stderr or output.stdout or "no structured result").strip()
        raise RalphError(f"{label} failed: {detail[-1000:]}", 1)
    return output.result


def _supervisor_alive(state: dict) -> bool:
    from ralph_loop.bundle import pid_alive

    return state.get("status") == "running" and pid_alive(state.get("pid"))


def _release_pid(bundle: Bundle) -> None:
    if not bundle.exists():
        return
    state = bundle.load_state()
    if state.get("pid") == os.getpid():
        state["pid"] = None
        bundle.save_state(state)


def _slug(spec: str, spec_path: Path) -> str:
    for line in spec.splitlines():
        match = re.match(r"\s*#\s+(.+)", line)
        if match:
            return _slugify(match.group(1))
    return _slugify(spec_path.stem)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:40] or "work").strip("-")


def _start_caffeinate() -> None:
    if sys.platform != "darwin" or shutil.which("caffeinate") is None:
        return
    subprocess.Popen(
        ["caffeinate", "-ims", "-w", str(os.getpid())],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
