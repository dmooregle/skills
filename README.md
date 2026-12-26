# skills

Agent skills in this repository: `ralph-loop` and `ralph-design`.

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
