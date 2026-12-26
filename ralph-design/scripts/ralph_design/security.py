"""Check security phrases against the Ralph loop matcher."""

from __future__ import annotations

from pathlib import Path

from ralph_design.errors import DesignError
from ralph_design.phrases import LOOP_PHRASES, UNMATCHED_SECURITY_PHRASES
from ralph_design.spec import parse_slices


def loop_matches(text: str) -> bool:
    blob = text.lower()
    return any(phrase in blob for phrase in LOOP_PHRASES)


def unmatched_phrases(text: str) -> list[str]:
    blob = text.lower()
    found = []
    for phrase in UNMATCHED_SECURITY_PHRASES:
        if phrase in blob and not any(loop in phrase for loop in LOOP_PHRASES):
            found.append(phrase)
    return found


def slice_blob(item: dict) -> str:
    return " ".join(
        [
            item.get("title") or "",
            item.get("seams") or "",
            item.get("observable") or "",
            " ".join(item.get("body") or []),
        ]
    )


def check_security(path: Path) -> tuple[list[str], list[str]]:
    path = Path(path)
    if not path.is_file():
        raise DesignError(f"spec not found: {path}", 2)
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    flags: list[str] = []
    for item in parse_slices(text):
        blob = slice_blob(item)
        title = item.get("title") or "untitled slice"
        touches = loop_matches(blob) or bool(unmatched_phrases(blob))
        if touches and not loop_matches(
            " ".join([item.get("title") or "", item.get("seams") or "", item.get("observable") or ""])
        ):
            errors.append(
                f"{title}: security slice uses none of the loop phrases in title, seams, or observable behavior"
            )
        for phrase in unmatched_phrases(blob):
            flags.append(f"{title}: loop does not match {phrase}")
    for phrase in unmatched_phrases(text):
        label = f"spec: loop does not match {phrase}"
        if label not in flags:
            flags.append(label)
    return errors, flags
