# Ralph Loop

Cursor marketplace plugin that runs an autonomous Ralph loop for the current workspace.

## What is included

- `SKILL.md`: Agent Skill for starting, pausing, resuming, checking, and purging a loop
- `agents/`: Architect, coder, tester, reviewer, and security persona definitions
- `scripts/`: The `ralph` supervisor and the leaf scripts personas may call
- `reference.md`: Bundle layout and stop rules

## Install as a plugin

This folder is one plugin in the [dmooregle/skills](https://github.com/dmooregle/skills) marketplace repository. After it is listed, install **Ralph Loop** from the Cursor Marketplace.

To test a local copy before publishing:

1. Copy this folder into `~/.cursor/plugins/local/ralph-loop`.
2. Restart Cursor, or run **Developer: Reload Window**.
3. Open Customize and confirm the `ralph-loop` skill and its agents.

The scripts need Python 3. Run them from this plugin's `scripts/` directory when they are not on PATH.

## Use

Ask to start, generate, pause, resume, check, or purge a Ralph loop, or mention `ralph`, `gen-prompt`, `PROMPT.md`, or `.agents/ralph`. Pass a spec from Ralph Design to `ralph --gen-prompt`.

## Submit to the marketplace

1. Keep [dmooregle/skills](https://github.com/dmooregle/skills) public.
2. Confirm `.cursor-plugin/marketplace.json` and this plugin's `.cursor-plugin/plugin.json`, `SKILL.md`, `README.md`, `LICENSE`, and `assets/logo.svg` are present.
3. Submit the repository link on the [Marketplace publish page](https://cursor.com/marketplace/publish).
