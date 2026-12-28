---
name: ralph-loop
description: >-
  Run an autonomous Ralph loop for the current workspace. Use when the user
  asks to start, generate, pause, resume, check, or purge a Ralph loop, or
  mentions ralph, gen-prompt, PROMPT.md, or .agents/ralph.
---

# Ralph loop

The loop is the `ralph` script. Do not reimplement it in the conversation, and do not edit product code yourself when the user is asking you to run the loop.

Script directory: this skill's `scripts/` folder (the `scripts/` directory next to this `SKILL.md`). After a plugin or `npx skills add` install, that folder is inside the installed skill directory. Python 3 is required.

## When the user is driving

Run one command from the workspace root. Replace `<scripts>` with this skill's installed `scripts/` path:

| Intent | Command |
| --- | --- |
| Draft from a spec | `<scripts>/ralph --gen-prompt <spec.md>` |
| Accept the draft and execute | `<scripts>/ralph --run` |
| Execute an alternate prompt | `<scripts>/ralph --run <prompt.md>` |
| Stop at the next checkpoint | `<scripts>/ralph --pause` |
| Continue | `<scripts>/ralph --resume` |
| Status | `<scripts>/ralph --status` |
| Delete the bundle | `<scripts>/ralph --purge` |
| Publish personas for chat | `<scripts>/ralph --publish-agents` |

`--gen-prompt` reads the spec and writes `.agents/ralph/PROMPT.md`. `--run` with no path executes that file. Read [reference.md](reference.md) only when you need the file layout or the stop rules. If this file and the scripts disagree, the scripts win.

Each persona runs as a custom agent definition. Skill defaults live in `agents/`. `--gen-prompt` copies them to `.agents/ralph/agents/`. Edit a bundle copy before `--run` to override that persona for the run. `--publish-agents` copies the skill defaults to `~/.grok/agents/` and `~/.cursor/agents/` so chat can invoke the same personas.

## When you were spawned as a persona

Your agent definition is the `--agent` file for this process. Your prompt is under `.agents/ralph/prompts/`. Follow that prompt.

You may call the `ralph-checkpoint`, `ralph-memory`, `ralph-commit`, and `ralph-strategy` scripts named in the prompt, and `.agents/ralph/validate`.

Do not call `ralph`. Do not start another persona.
