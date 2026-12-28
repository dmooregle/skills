# Ralph loop contract

The scripts in `scripts/` enforce this contract.

## Layout

- Skill: this skill directory (the directory that contains `SKILL.md`). After a plugin or `npx skills add` install, that is the installed skill directory.
- Persona definitions: `agents/` in this skill directory
- Entrypoints: `scripts/ralph`, `scripts/ralph-checkpoint`, `scripts/ralph-memory`, `scripts/ralph-commit`, `scripts/ralph-strategy`
- Bundle: `<workspace>/.agents/ralph/`
- One active bundle. A `done` bundle is moved to `.agents/ralph-previous/<timestamp>` on the next `--gen-prompt`.
- `--gen-prompt` refuses while the bundle is `draft`, `running`, `paused`, or `blocked`.

## Files

| File | Writer | Role |
| --- | --- | --- |
| `PROMPT.md` | gen-prompt | Standing prose included in every persona prompt |
| `spec.md` | gen-prompt | Copy of the spec |
| `tasks.json` | supervisor | Queue. The supervisor does not parse `PROMPT.md` for the next task |
| `tasks/<id>/<persona>.md` | supervisor, from Architect output | Guidance |
| `agents/ralph-<persona>.md` | gen-prompt, then you | Custom agent definition for that persona |
| `prompts/<id>-<persona>.md` | supervisor | One-shot task prompt. Role rules live in the agent definition |
| `test-strategy.json` | gen-prompt, `ralph-strategy` | Levels and project kind |
| `validate` | gen-prompt, `ralph-strategy` | Shell test runner |
| `memory.jsonl` | `ralph-memory` and the supervisor | Checkpoint log |
| `MEMORY.md` | supervisor | Rendered view |
| `state.json` | supervisor | Cursor: status, pid, branch, task, persona |
| `budget.json` | supervisor | Plan percent, run tokens, task progress |
| `limits.json` | gen-prompt, then you | Attempt caps, turn caps, per-persona models, `plan_stop_percent` |
| `problem.json` | supervisor | Input for the next recovery |
| `PAUSE` | `--pause` | Checked before each persona |

## Run shape

`--run` on a draft accepts it. Each persona is a fresh `agent -p --agent <definition> --prompt-file --tools <persona tools> --always-approve --no-subagents` process. The definition path is `.agents/ralph/agents/ralph-<persona>.md` when that file exists, otherwise the skill default. A missing definition stops the spawn. The prompt file carries mode, task context, and script paths. Architect, Reviewer, and Security get read and shell tools. Coder and Tester also get edit tools. A model from `limits.json` `models.<persona>` wins, then a `model:` line in the definition, otherwise the session inherits the default model. The chat is discarded. Order for a task: Architect, then the roster. Default roster: Coder, Tester, Reviewer. Security is added only when the task text touches authentication, authorization, sessions, user input, uploads, payments, or outbound requests, and it runs after the Tester. `--gen-prompt` also starts the Architect definition, in draft mode.

`scripts/ralph --publish-agents` copies the skill persona definitions to `~/.grok/agents/` and `~/.cursor/agents/` for chat use. The loop still starts personas by explicit definition path.

On macOS the supervisor wraps itself with `caffeinate -ims -w <pid>`.

If `HEAD` is `main` or `master`, the supervisor creates or checks out `ralph/<spec-slug>` before any persona. Any other branch is kept. A detached `HEAD` stops the run. Commits use `ralph: <task-id> <task title>` and refuse `main` and `master`. The loop does not push, amend, or open a pull request.

## Tests

`validate` lists commands. Test code stays in project files. An existing project keeps its current test command in `validate`. A skipped test, or a run that collected no tests, fails `validate`. `--run` refuses while `validate` still contains `RALPH_VALIDATE_UNSET=1`.

`tdd` means the Coder does red-green inside that one process. The Tester reviews the Coder's tests and runs the suite only after changing them. The Reviewer runs `validate` again through `ralph-commit`.

End-to-end is required only when the spec's done condition is a user-visible flow and a harness already exists, or the project is new. An existing project with no harness records a gap.

## Stops

`--pause` writes `PAUSE` and does not write `problem.json`. The supervisor checks the flag before each persona. Personas call `ralph-checkpoint` before validation, after validation, and before a commit. Exit code 3 means pause.

These stops write `problem.json` and `PROBLEM.md`, and they stop the run before later tasks:

- a block, including a missing credential
- retry exhaustion
- a crashed persona after its one retry
- 12 persona invocations on one task
- plan `usedPercent` at or above `plan_stop_percent` (default 90)
- two failed plan-usage reads in a row

A task may start the Coder 3 times, the Tester 2 times, and the Reviewer 2 times. The Architect opens the task once and may resolve one stuck question. A second failure with the same signature goes to the Architect when a Coder run remains.

`--resume` sends `problem.json` to the Architect. A pass with a resolution retries the blocked persona once, then deletes the problem file. A pause you asked for does not spend an attempt.

Turn caps: Architect 12, Coder 25, Tester 15, Reviewer 12, Security 12. Edit them in `limits.json` before `--run`. Per-persona models live in `limits.json` `models`. An empty value inherits the default model.

## One supervisor

`--run`, `--gen-prompt`, `--purge`, and `--resume` refuse while the recorded pid is alive. `--status` and `--pause` still work.
