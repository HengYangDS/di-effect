"""CLI presentation helpers.

Responsibility: Render human-facing terminal reports with stable hierarchy and alignment.
Usage: Use for screen/report output while keeping JSON/JSONL for agent and machine flows.
Boundary: Pure formatting only; no stream writes, logging config, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.serde.core import safe_encode

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_INDENT = 2
_REPORT_RULE_CHAR = '='
_EMPTY_VALUE = '-'
_ROW_ITEM_SIZE = 2

# ============================================================================
# Public API
# ============================================================================


def humanize_value(value: object) -> str:
    """Render a value for human-facing terminal output."""
    encoded = safe_encode(value)
    if encoded is None:
        return _EMPTY_VALUE
    if isinstance(encoded, bool):
        return 'yes' if encoded else 'no'
    if isinstance(encoded, (float, int)):
        return str(encoded)
    if isinstance(encoded, str):
        return encoded if encoded else _EMPTY_VALUE
    return json.dumps(encoded, ensure_ascii=True, sort_keys=True)


def render_rows(rows: Sequence[Tuple[str, object]], *, indent: int = _DEFAULT_INDENT) -> str:
    """Render aligned key/value rows."""
    active = [(str(label), humanize_value(value)) for label, value in rows]
    if not active:
        return ''
    width = max(len(label) for label, _value in active)
    prefix = ' ' * indent
    continuation = ' ' * (indent + width + 3)
    lines: List[str] = []
    for label, value in active:
        parts = _split_lines(value)
        lines.append(f'{prefix}{label.ljust(width)} : {parts[0]}')
        for part in parts[1:]:
            lines.append(f'{continuation}{part}')
    return '\n'.join(lines)


def render_bullets(items: Sequence[str], *, indent: int = _DEFAULT_INDENT) -> str:
    """Render bullet items with continuation alignment."""
    prefix = ' ' * indent
    continuation = ' ' * (indent + 2)
    lines: List[str] = []
    for item in items:
        parts = _split_lines(str(item).strip())
        if not parts or (len(parts) == 1 and not parts[0]):
            continue
        lines.append(f'{prefix}- {parts[0]}')
        for part in parts[1:]:
            lines.append(f'{continuation}{part}')
    return '\n'.join(lines)


def section_payload(
    title: str,
    *,
    rows: Sequence[Tuple[str, object]] = (),
    bullets: Sequence[str] = (),
    body: Sequence[str] = (),
) -> Dict[str, object]:
    """Build one JSON-friendly report section payload."""
    payload: Dict[str, object] = {'title': str(title)}
    encoded_rows = _encode_payload_rows(rows)
    encoded_body = _encode_payload_lines(body)
    encoded_bullets = _encode_payload_lines(bullets)
    if encoded_rows:
        payload['rows'] = encoded_rows
    if encoded_body:
        payload['body'] = encoded_body
    if encoded_bullets:
        payload['bullets'] = encoded_bullets
    return payload


def render_section(
    title: str,
    *,
    rows: Sequence[Tuple[str, object]] = (),
    bullets: Sequence[str] = (),
    body: Sequence[str] = (),
) -> str:
    """Render a titled report section."""
    chunks = [title]
    row_block = render_rows(rows)
    body_block = _render_body(body)
    bullet_block = render_bullets(bullets)
    for block in (row_block, body_block, bullet_block):
        if block:
            chunks.append(block)
    return '\n'.join(chunks)


def render_section_payload(section: Dict[str, object]) -> str:
    """Render one structured section payload as human-facing text."""
    return render_section(
        str(section.get('title') or ''),
        rows=_decode_payload_rows(section.get('rows')),
        bullets=_decode_payload_lines(section.get('bullets')),
        body=_decode_payload_lines(section.get('body')),
    )


def render_report(title: str, sections: Sequence[str], *, summary: str = '') -> str:
    """Render a full report with a heading and titled sections."""
    lines = [title, _REPORT_RULE_CHAR * len(title)]
    summary_text = summary.strip()
    if summary_text:
        lines.append('')
        lines.extend(summary_text.splitlines())
    for section in sections:
        if not section:
            continue
        lines.append('')
        lines.append(section)
    return '\n'.join(lines)


def render_report_payload(
    title: str,
    sections: Sequence[Dict[str, object]],
    *,
    summary: str = '',
) -> str:
    """Render one structured report payload as human-facing text."""
    return render_report(
        title,
        [render_section_payload(section) for section in sections],
        summary=summary,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _encode_payload_rows(rows: Sequence[Tuple[str, object]]) -> List[Dict[str, object]]:
    encoded: List[Dict[str, object]] = []
    for label, value in rows:
        encoded.append(
            {
                'label': str(label),
                'value': safe_encode(value),
            }
        )
    return encoded


def _encode_payload_lines(values: Sequence[str]) -> List[str]:
    return [str(value) for value in values]


def _decode_payload_rows(value: object) -> List[Tuple[str, object]]:
    if value is None:
        return []
    if isinstance(value, str):
        return []
    if not isinstance(value, Iterable):
        return []
    decoded: List[Tuple[str, object]] = []
    for item in value:
        if isinstance(item, dict):
            row = cast(Dict[str, object], item)
            decoded.append((str(row.get('label') or ''), row.get('value')))
            continue
        if isinstance(item, (list, tuple)) and len(item) == _ROW_ITEM_SIZE:
            decoded.append((str(item[0]), item[1]))
    return decoded


def _decode_payload_lines(value: object) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if not isinstance(value, Iterable):
        return []
    return [str(item) for item in value]


def _render_body(lines: Sequence[str], *, indent: int = _DEFAULT_INDENT) -> str:
    rendered: List[str] = []
    prefix = ' ' * indent
    for value in lines:
        parts = _split_lines(str(value).strip())
        if not parts or (len(parts) == 1 and not parts[0]):
            continue
        for part in parts:
            rendered.append(f'{prefix}{part}')
    return '\n'.join(rendered)


def _split_lines(value: str) -> List[str]:
    parts = list(_iter_lines(value))
    if parts:
        return parts
    return ['']


def _iter_lines(value: str) -> Iterable[str]:
    yield from str(value).splitlines()
