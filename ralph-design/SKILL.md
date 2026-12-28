---
name: ralph-design
description: >-
  Write a local markdown spec that ralph --gen-prompt can read. Use when the
  user asks for ralph-design, a Ralph spec, a design for the Ralph loop, or
  software requirements and architecture before gen-prompt.
---

# Ralph design

Write a local spec the Ralph loop can draft from. Do not write product code or prototypes. Do not call `ralph`. Do not run gen-prompt. Do not install anything.

The architect is the design lead. Read [agents/architect.md](agents/architect.md), then [reference.md](reference.md). Use [spec-template.md](spec-template.md) for the spec shape.

This skill owns the interview. Do not invoke grill-me, grill-with-docs, or to-spec. Do not publish to an issue tracker.

Script directory: this skill's `scripts/` folder (the `scripts/` directory next to this `SKILL.md`). After a plugin or `npx skills add` install, that folder is inside the installed skill directory. Run each command with the matching script in that folder. Python 3 is required.

| Moment | Command |
| --- | --- |
| When the design starts | `<scripts>/ralph-design-budget start` |
| Optional run limit | `<scripts>/ralph-design-budget start --run-limit <percent>` |
| Before the grill | `<scripts>/ralph-design-budget check --moment grill` then `<scripts>/ralph-design-facts` |
| Before each specialist run | `<scripts>/ralph-design-budget check --moment specialist` |
| Before writing the spec | `<scripts>/ralph-design-budget check --moment write` |
| After explicit spend approval | `<scripts>/ralph-design-budget approve --confirmed` |
| After the user confirms | `<scripts>/ralph-design-write --confirmed --from <draft.md>` |
| After the write | `<scripts>/ralph-design-check <spec.md>` |
| After the write | `<scripts>/ralph-design-security <spec.md>` |

Plan usage comes from `agent usage --json` `usedPercent`. Default stop is 90%. At or above 90%, refuse to continue until the user explicitly approves more spend. Tool approval is not budget approval. If usage cannot be read, say so and stop. Do not guess a monthly token quota. A step already running can finish past the line.

The grill, the questions, the recommended answers, and the architecture and security choices stay in the conversation. The scripts do not decide those.

If the design needs a UI, start a separate designer persona run from [agents/designer.md](agents/designer.md). If it needs security, start a separate security architect run from [agents/security-architect.md](agents/security-architect.md). Give each specialist only that persona file, the facts JSON, and the current design context. Do not give them this reference. Each specialist returns a structured report to the architect. The architect asks the user. A specialist does not write the spec or interview the user.

After `ralph-design-facts`, do not re-derive language, test command, UI presence, auth libraries, or e2e harness.

Do not write the spec until the user confirms shared understanding. Write the spec draft to a file. Do not also paste the full spec into the conversation. After the write and both checks pass, tell the user the spec path so they can pass it to ralph-loop. Stop there.
