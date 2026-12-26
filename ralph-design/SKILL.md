---
name: ralph-design
description: >-
  Write a local markdown spec that ralph --gen-prompt can read. Use when the
  user asks for ralph-design, a Ralph spec, a design for the Ralph loop, or
  software requirements and architecture before gen-prompt.
---

# Ralph design

Write a local spec the Ralph loop can draft from. Do not write product code or prototypes. Do not call `ralph`. Do not run gen-prompt. Do not install anything.

The architect is the design lead. Read [agents/architect.md](agents/architect.md), then [reference.md](reference.md). Use [spec-template.md](spec-template.md) when you write the spec.

This skill owns the interview. Do not invoke grill-me, grill-with-docs, or to-spec. Do not publish to an issue tracker.

If the design needs a UI, read [agents/designer.md](agents/designer.md). The designer reports to the architect.

If the design needs security in code or architecture, read [agents/security-architect.md](agents/security-architect.md). The security architect reports to the architect. Security design names risks and required controls.

Do not write the spec until the user confirms shared understanding. Supporting markdown may exist. The file handed to gen-prompt is one markdown spec, and that spec must contain what the draft Architect needs.

When the spec is written, tell the user the spec path so they can pass it to ralph-loop. Stop there.
