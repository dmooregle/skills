"""Slug, write, and structurally check a spec. Does not invent the design."""

from __future__ import annotations

import re
from pathlib import Path

from ralph_design.errors import DesignError

REQUIRED_HEADINGS = (
    "## Product outcome",
    "## Done condition",
    "## Requirements",
    "## Architecture",
    "## UI decisions",
    "## Security",
    "## Constraints",
    "## Out of scope",
    "## Acceptance criteria",
    "## Test seams",
    "## Implementation slices",
)

TITLE_LINE = re.compile(r"^# [^#].*$")
SLICE_HEADING = re.compile(r"^###\s+Slice\s+\d+\s*:\s*(.+)$", re.I)
FLOW_LINE = re.compile(r"^User-visible flow:\s*(yes|no)\s*$", re.I)
FIELD_LINE = re.compile(r"^-\s*(Observable behavior|Seams|Strategy)\s*:\s*(.*)$", re.I)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:40] or "work").strip("-")


def spec_title(spec: str) -> str | None:
    for line in spec.splitlines():
        match = re.match(r"\s*#\s+(.+)", line)
        if match:
            return match.group(1).strip()
    return None


def default_spec_path(project: Path, spec: str) -> Path:
    title = spec_title(spec)
    slug = slugify(title) if title else "work"
    return Path(project) / "specs" / f"{slug}.md"


def write_spec(
    *,
    project: Path,
    source: Path,
    confirmed: bool,
    path: Path | None = None,
) -> Path:
    if not confirmed:
        raise DesignError("refusing to write: confirmation was not given", 2)
    source = Path(source)
    if not source.is_file():
        raise DesignError(f"spec source not found: {source}", 2)
    text = source.read_text(encoding="utf-8")
    if not text.strip():
        raise DesignError("refusing to write: spec source is empty", 2)
    destination = Path(path) if path is not None else default_spec_path(project, text)
    if not destination.is_absolute():
        destination = Path(project) / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    destination.write_text(text, encoding="utf-8")
    return destination.resolve()


def check_spec(path: Path) -> list[str]:
    path = Path(path)
    if not path.is_file():
        raise DesignError(f"spec not found: {path}", 2)
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or not TITLE_LINE.match(lines[0]):
        errors.append("first line must be a single # title")
    for heading in REQUIRED_HEADINGS:
        if heading not in lines:
            errors.append(f"missing heading: {heading}")
    flow_values = [FLOW_LINE.match(line).group(1).lower() for line in lines if FLOW_LINE.match(line)]
    if not flow_values:
        errors.append("user-visible flow must be yes or no")
    elif any(value not in {"yes", "no"} for value in flow_values):
        errors.append("user-visible flow must be yes or no")
    slices = parse_slices(text)
    if not slices:
        errors.append("implementation slices are missing")
    for item in slices:
        label = item["title"] or "untitled slice"
        if not item["observable"]:
            errors.append(f"{label}: missing observable behavior")
        if not item["seams"]:
            errors.append(f"{label}: missing seams")
        if item["strategy"] not in {"tdd", "test-after"}:
            errors.append(f"{label}: strategy must be tdd or test-after")
    return errors


def parse_slices(text: str) -> list[dict]:
    lines = text.splitlines()
    slices: list[dict] = []
    current: dict | None = None
    in_slices = False
    for line in lines:
        if line.strip() == "## Implementation slices":
            in_slices = True
            continue
        if in_slices and line.startswith("## ") and not line.startswith("### "):
            break
        if not in_slices:
            continue
        match = SLICE_HEADING.match(line)
        if match:
            if current is not None:
                slices.append(current)
            current = {
                "title": match.group(1).strip(),
                "observable": "",
                "seams": "",
                "strategy": "",
                "body": [line],
            }
            continue
        if current is None:
            continue
        current["body"].append(line)
        field = FIELD_LINE.match(line)
        if not field:
            continue
        name = field.group(1).lower()
        value = field.group(2).strip()
        if name == "observable behavior":
            current["observable"] = value
        elif name == "seams":
            current["seams"] = value
        elif name == "strategy":
            current["strategy"] = value.lower()
    if current is not None:
        slices.append(current)
    return slices
