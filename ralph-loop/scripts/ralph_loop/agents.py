"""Locate and install Ralph persona agent definitions."""

from __future__ import annotations

import shutil
from pathlib import Path

from ralph_loop.errors import RalphError

PERSONAS = ("architect", "coder", "tester", "reviewer", "security")
SKILL_ROOT = Path(__file__).resolve().parents[2]

READ_TOOLS = ("read_file", "grep", "list_dir", "Read", "Grep", "Glob")
SHELL_TOOLS = ("run_terminal_cmd", "Shell")
EDIT_TOOLS = ("write", "search_replace", "StrReplace", "Delete")

PERSONA_TOOLS = {
    "architect": READ_TOOLS + SHELL_TOOLS,
    "coder": READ_TOOLS + SHELL_TOOLS + EDIT_TOOLS,
    "tester": READ_TOOLS + SHELL_TOOLS + EDIT_TOOLS,
    "reviewer": READ_TOOLS + SHELL_TOOLS,
    "security": READ_TOOLS + SHELL_TOOLS,
}


def skill_agents_dir() -> Path:
    return SKILL_ROOT / "agents"


def definition_name(persona: str) -> str:
    return f"ralph-{persona}.md"


def tools_for(persona: str) -> list[str]:
    try:
        return list(PERSONA_TOOLS[persona])
    except KeyError as error:
        raise RalphError(f"persona agent definition is missing: {definition_name(persona)}", 2) from error


def resolve_definition(project: Path, persona: str) -> Path:
    name = definition_name(persona)
    override = Path(project).resolve() / ".agents" / "ralph" / "agents" / name
    if override.is_file():
        return override
    bundled = skill_agents_dir() / name
    if bundled.is_file():
        return bundled
    raise RalphError(f"persona agent definition is missing: {name}", 2)


def install_definitions(bundle_root: Path) -> None:
    dest = Path(bundle_root) / "agents"
    dest.mkdir(parents=True, exist_ok=True)
    source = skill_agents_dir()
    for persona in PERSONAS:
        name = definition_name(persona)
        target = dest / name
        if target.exists():
            continue
        bundled = source / name
        if not bundled.is_file():
            raise RalphError(f"persona agent definition is missing: {name}", 2)
        shutil.copy2(bundled, target)


def chat_agent_dirs() -> list[Path]:
    home = Path.home()
    return [home / ".grok" / "agents", home / ".cursor" / "agents"]


def publish_chat_agents(destinations: list[Path] | None = None) -> list[Path]:
    written: list[Path] = []
    source = skill_agents_dir()
    for dest in destinations or chat_agent_dirs():
        dest.mkdir(parents=True, exist_ok=True)
        for persona in PERSONAS:
            name = definition_name(persona)
            bundled = source / name
            if not bundled.is_file():
                raise RalphError(f"persona agent definition is missing: {name}", 2)
            target = dest / name
            shutil.copy2(bundled, target)
            written.append(target)
    return written


def definition_model(path: Path) -> str | None:
    text = Path(path).read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    for line in text[3:end].splitlines():
        stripped = line.strip()
        if stripped.startswith("model:"):
            value = stripped.split(":", 1)[1].strip().strip("\"'")
            return value or None
    return None


def resolve_model(limits: dict, persona: str, definition: Path) -> str | None:
    configured = str((limits.get("models") or {}).get(persona) or "").strip()
    if configured:
        return configured
    return definition_model(definition)
