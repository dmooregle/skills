# skills

Cursor marketplace plugins for Ralph design and the Ralph loop.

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
