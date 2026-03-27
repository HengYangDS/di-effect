"""CLI presentation helpers.

Responsibility: Render human-facing terminal reports with stable hierarchy and alignment.
Usage: Use for screen/report output while keeping JSON/JSONL for agent and machine flows.
Boundary: Pure formatting only; no stream writes, logging config, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_core.serde.core import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'humanize_value',
    'render_bullets',
    'render_report',
    'render_rows',
    'render_section',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_INDENT = 2
_REPORT_RULE_CHAR = '='
_EMPTY_VALUE = '-'

# ============================================================================
# Public API
# ============================================================================


def humanize_value(value: Any) -> str:
    """Render a value for human-facing terminal output.

    Args:
        value (Any): Value to render.

    Returns:
        str: Readable string representation with stable formatting.
    """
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


def render_rows(rows: Sequence[Tuple[str, Any]], *, indent: int = _DEFAULT_INDENT) -> str:
    """Render aligned key/value rows.

    Args:
        rows (Sequence[Tuple[str, Any]]): Label/value pairs to render.
        indent (int): Left indentation in spaces.

    Returns:
        str: Multi-line aligned row block.
    """
    active = [(str(label), humanize_value(value)) for label, value in rows]
    if not active:
        return ''
    width = max(len(label) for label, _value in active)
    prefix = ' ' * indent
    continuation = ' ' * (indent + width + 3)
    lines: List[str] = []
    for label, value in active:
        parts = _split_lines(value)
        lines.append('{0}{1} : {2}'.format(prefix, label.ljust(width), parts[0]))
        for part in parts[1:]:
            lines.append('{0}{1}'.format(continuation, part))
    return '\n'.join(lines)


def render_bullets(items: Sequence[str], *, indent: int = _DEFAULT_INDENT) -> str:
    """Render bullet items with continuation alignment.

    Args:
        items (Sequence[str]): Bullet items to render.
        indent (int): Left indentation in spaces.

    Returns:
        str: Multi-line bullet block.
    """
    prefix = ' ' * indent
    continuation = ' ' * (indent + 2)
    lines: List[str] = []
    for item in items:
        parts = _split_lines(str(item).strip())
        if not parts or (len(parts) == 1 and not parts[0]):
            continue
        lines.append('{0}- {1}'.format(prefix, parts[0]))
        for part in parts[1:]:
            lines.append('{0}{1}'.format(continuation, part))
    return '\n'.join(lines)


def render_section(
    title: str,
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    bullets: Sequence[str] = (),
    body: Sequence[str] = (),
) -> str:
    """Render a titled report section.

    Args:
        title (str): Section title.
        rows (Sequence[Tuple[str, Any]]): Optional aligned rows.
        bullets (Sequence[str]): Optional bullet items.
        body (Sequence[str]): Optional indented body lines.

    Returns:
        str: Section text block.
    """
    chunks = [title]
    row_block = render_rows(rows)
    body_block = _render_body(body)
    bullet_block = render_bullets(bullets)
    for block in (row_block, body_block, bullet_block):
        if block:
            chunks.append(block)
    return '\n'.join(chunks)


def render_report(title: str, sections: Sequence[str], *, summary: str = '') -> str:
    """Render a full report with a heading and titled sections.

    Args:
        title (str): Report title.
        sections (Sequence[str]): Pre-rendered section blocks.
        summary (str): Optional summary line or paragraph.

    Returns:
        str: Full report text block.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _render_body(lines: Sequence[str], *, indent: int = _DEFAULT_INDENT) -> str:
    rendered: List[str] = []
    prefix = ' ' * indent
    for value in lines:
        parts = _split_lines(str(value).strip())
        if not parts or (len(parts) == 1 and not parts[0]):
            continue
        for part in parts:
            rendered.append('{0}{1}'.format(prefix, part))
    return '\n'.join(rendered)


def _split_lines(value: str) -> List[str]:
    parts = list(_iter_lines(value))
    if parts:
        return parts
    return ['']


def _iter_lines(value: str) -> Iterable[str]:
    for part in str(value).splitlines():
        yield part
