"""CLI report rendering.

Responsibility: Render human-facing terminal reports with stable hierarchy and alignment.
Usage: Build sections with section_payload and render them with render_report_payload.
Boundary: Pure formatting only; no stream writes, logging config, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Iterable
from collections.abc import Sequence
from typing import cast

from di_effect_core.serde.core import safe_encode

# ============================================================================
# Types and Constants
# ============================================================================

_REPORT_RULE_CHAR = "="
_EMPTY_VALUE = "-"
_ROW_ITEM_SIZE = 2
_INDENT = 2

# ============================================================================
# Public API
# ============================================================================


def section_payload(
    title: str,
    *,
    rows: Sequence[tuple[str, object]] = (),
    bullets: Sequence[str] = (),
    body: Sequence[str] = (),
) -> dict[str, object]:
    """Build one JSON-friendly report section payload."""
    payload: dict[str, object] = {"title": str(title)}
    encoded_rows = [{"label": str(label), "value": safe_encode(value)} for label, value in rows]
    encoded_body = [str(value) for value in body]
    encoded_bullets = [str(value) for value in bullets]
    if encoded_rows:
        payload["rows"] = encoded_rows
    if encoded_body:
        payload["body"] = encoded_body
    if encoded_bullets:
        payload["bullets"] = encoded_bullets
    return payload


def render_section(
    title: str,
    *,
    rows: Sequence[tuple[str, object]] = (),
    bullets: Sequence[str] = (),
    body: Sequence[str] = (),
) -> str:
    """Render a titled report section."""
    chunks = [title]
    blocks = (
        _render_rows(rows),
        _render_lines(body, marker=""),
        _render_lines(bullets, marker="- "),
    )
    chunks.extend(block for block in blocks if block)
    return "\n".join(chunks)


def render_report_payload(
    title: str,
    sections: Sequence[dict[str, object]],
    *,
    summary: str = "",
) -> str:
    """Render one structured report payload as human-facing text."""
    lines = [title, _REPORT_RULE_CHAR * len(title)]
    summary_text = summary.strip()
    if summary_text:
        lines.append("")
        lines.extend(summary_text.splitlines())
    for section in sections:
        rendered = _render_section_payload(section)
        if not rendered:
            continue
        lines.append("")
        lines.append(rendered)
    return "\n".join(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_section_payload(section: dict[str, object]) -> str:
    """Render one structured section payload as human-facing text."""
    return render_section(
        str(section.get("title") or ""),
        rows=_decode_payload_rows(section.get("rows")),
        bullets=_decode_payload_lines(section.get("bullets")),
        body=_decode_payload_lines(section.get("body")),
    )


def _humanize_value(value: object) -> str:
    """Render a value for human-facing terminal output."""
    encoded = safe_encode(value)
    if encoded is None:
        return _EMPTY_VALUE
    if isinstance(encoded, bool):
        return "yes" if encoded else "no"
    if isinstance(encoded, (float, int)):
        return str(encoded)
    if isinstance(encoded, str):
        return encoded or _EMPTY_VALUE
    return json.dumps(encoded, ensure_ascii=True, sort_keys=True)


def _render_rows(rows: Sequence[tuple[str, object]]) -> str:
    """Render aligned key/value rows."""
    active = [(str(label), _humanize_value(value)) for label, value in rows]
    if not active:
        return ""
    width = max(len(label) for label, _value in active)
    prefix = " " * _INDENT
    continuation = " " * (_INDENT + width + 3)
    lines: list[str] = []
    for label, value in active:
        parts = value.splitlines() or [""]
        lines.append(f"{prefix}{label.ljust(width)} : {parts[0]}")
        lines.extend(f"{continuation}{part}" for part in parts[1:])
    return "\n".join(lines)


def _render_lines(items: Sequence[str], *, marker: str) -> str:
    """Render body lines or bullet items, aligning continuation lines under the text."""
    prefix = " " * _INDENT
    continuation = " " * (_INDENT + len(marker))
    lines: list[str] = []
    for item in items:
        parts = str(item).strip().splitlines()
        if not parts:
            continue
        lines.append(f"{prefix}{marker}{parts[0]}")
        lines.extend(f"{continuation}{part}" for part in parts[1:])
    return "\n".join(lines)


def _decode_payload_rows(value: object) -> list[tuple[str, object]]:
    """Return label/value rows from one section payload field."""
    if value is None or isinstance(value, str) or not isinstance(value, Iterable):
        return []
    decoded: list[tuple[str, object]] = []
    for item in value:
        if isinstance(item, dict):
            row = cast("dict[str, object]", item)
            decoded.append((str(row.get("label") or ""), row.get("value")))
            continue
        if isinstance(item, (list, tuple)) and len(item) == _ROW_ITEM_SIZE:
            decoded.append((str(item[0]), item[1]))
    return decoded


def _decode_payload_lines(value: object) -> list[str]:
    """Return text lines from one section payload field."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if not isinstance(value, Iterable):
        return []
    return [str(item) for item in value]
