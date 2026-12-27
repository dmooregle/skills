# Ralph Design

Cursor marketplace plugin that writes a local markdown spec `ralph --gen-prompt` can read.

## What is included

- `SKILL.md`: Agent Skill for the design interview, budget checks, and spec write
- `agents/`: Architect, designer, and security architect persona definitions
- `scripts/`: Mechanical helpers for facts, budget, spec write, and checks
- `spec-template.md` and `reference.md`: Spec shape and design contract

## Install as a plugin

This folder is one plugin in the [dmooregle/skills](https://github.com/dmooregle/skills) marketplace repository. After it is listed, install **Ralph Design** from the Cursor Marketplace.

To test a local copy before publishing:

1. Copy this folder into `~/.cursor/plugins/local/ralph-design`.
2. Restart Cursor, or run **Developer: Reload Window**.
3. Open Customize and confirm the `ralph-design` skill and its agents.

The scripts need Python 3. Run them from this plugin's `scripts/` directory when they are not on PATH.

## Use

Ask for ralph-design, a Ralph spec, or a design for the Ralph loop. The skill interviews you, writes `specs/<slug>.md`, and stops so you can pass that file to Ralph Loop.

## Submit to the marketplace

1. Keep [dmooregle/skills](https://github.com/dmooregle/skills) public.
2. Confirm `.cursor-plugin/marketplace.json` and this plugin's `.cursor-plugin/plugin.json`, `SKILL.md`, `README.md`, `LICENSE`, and `assets/logo.svg` are present.
3. Submit the repository link on the [Marketplace publish page](https://cursor.com/marketplace/publish).
