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

Script directory: this skill's `scripts/` folder.

| Moment | Command |
| --- | --- |
| Before the grill | `ralph-design-facts` |
| After the user confirms | `ralph-design-write --confirmed --from <draft.md>` |
| After the write | `ralph-design-check <spec.md>` |
| After the write | `ralph-design-security <spec.md>` |

The grill, the questions, the recommended answers, and the architecture and security choices stay in the conversation. The scripts do not decide those.

If the design needs a UI, start a separate designer persona run from [agents/designer.md](agents/designer.md). If it needs security, start a separate security architect run from [agents/security-architect.md](agents/security-architect.md). Each specialist returns a structured report to the architect. The architect asks the user. A specialist does not write the spec or interview the user.

Do not write the spec until the user confirms shared understanding. After the write and both checks pass, tell the user the spec path so they can pass it to ralph-loop. Stop there.
