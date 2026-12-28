# skills

Agent skills and Cursor marketplace plugins for Ralph design and the Ralph loop.

This repository is a multi-plugin marketplace. [`.cursor-plugin/marketplace.json`](.cursor-plugin/marketplace.json) lists:

- **Ralph Design** (`ralph-design/`): write a local spec the loop can draft from
- **Ralph Loop** (`ralph-loop/`): run the autonomous loop from that spec

## Install as plugins

After the repository is listed, install **Ralph Design** and **Ralph Loop** from the Cursor Marketplace.

To test local copies before publishing:

1. Copy `ralph-design` into `~/.cursor/plugins/local/ralph-design`.
2. Copy `ralph-loop` into `~/.cursor/plugins/local/ralph-loop`.
3. Restart Cursor, or run **Developer: Reload Window**.
4. Open Customize and confirm both skills and their agents.

The scripts need Python 3. Each skill runs commands from its own `scripts/` directory.

## Install with npx skills

The [`skills` CLI](https://github.com/vercel-labs/skills) discovers both skills from the repository root. Each skill is a top-level folder with a `SKILL.md` that has `name` and `description` in YAML frontmatter. No extra manifest is required.

List the skills without installing:

```bash
npx skills add dmooregle/skills --list
```

Install one skill (the CLI asks which agent and whether to use project or global scope):

```bash
npx skills add dmooregle/skills --skill ralph-loop
npx skills add dmooregle/skills --skill ralph-design
```

Install every skill in the repository:

```bash
npx skills add dmooregle/skills --skill '*'
```

Install every skill to every detected agent without prompts:

```bash
npx skills add dmooregle/skills --all
```

Project scope is the default. Pass `-g` for a user-wide install. After install, run each skill's scripts from that installed skill directory's `scripts/` folder.

## Submit to the marketplace

1. Keep this repository public.
2. Confirm `.cursor-plugin/marketplace.json`, each plugin's `.cursor-plugin/plugin.json`, `SKILL.md`, `README.md`, `LICENSE`, and logo are present.
3. Submit the repository link on the [Marketplace publish page](https://cursor.com/marketplace/publish).

## Develop in this repository

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s ralph-design/tests -v
python3 -m unittest discover -s ralph-loop/tests -v
```

Plugin code is MIT-licensed; see [LICENSE](LICENSE).
