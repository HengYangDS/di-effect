"""Markdown structure inspection primitives.

Responsibility: inspect headings, sections, tables, and visible lines without rewriting content.
Usage: imported by documentation and governance checks that need markdown structure facts.
Boundary: markdown structure only; no filesystem IO, policy loading, or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state

# ============================================================================
# Types and Constants
# ============================================================================

MARKDOWN_ESCAPED_LITERAL_RE = re.compile(r'\\([\\`*_{}\[\]()#+\-.!<>|])')
_MIN_MARKDOWN_TABLE_LINES = 2

# ============================================================================
# Public API
# ============================================================================


def iter_visible_markdown_lines(text: str) -> Tuple[Tuple[int, str], ...]:
    """Return markdown lines outside fenced code blocks with original line numbers."""
    fence = None
    fence_len = 0
    visible: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue
        visible.append((line_no, line))
    return tuple(visible)


def markdown_section_titles(text: str, section_re: Pattern[str]) -> Tuple[str, ...]:
    """Return section titles matched outside fenced code blocks."""
    titles: List[str] = []
    for _, line in iter_visible_markdown_lines(text):
        match = section_re.match(line)
        if match is not None:
            titles.append(str(match.group('title')).strip())
    return tuple(titles)


def markdown_section_lines(
    text: str,
    heading: str,
    section_re: Pattern[str],
) -> Tuple[str, ...]:
    """Return lines in one heading section, preserving fenced content inside the section."""
    active = False
    fence = None
    fence_len = 0
    lines: List[str] = []
    for line in text.splitlines():
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence:
            if active:
                lines.append(line)
            continue
        match = None if fence is not None else section_re.match(line)
        if match is not None:
            current = str(match.group('title')).strip()
            if current == heading:
                active = True
                continue
            if active:
                break
        if active:
            lines.append(line)
    return tuple(lines)


def markdown_section_tables(
    text: str,
    heading: str,
    section_re: Pattern[str],
) -> Tuple[Tuple[Tuple[str, ...], Tuple[Tuple[str, ...], ...]], ...]:
    """Return normalized markdown tables from one section."""
    tables: List[Tuple[Tuple[str, ...], Tuple[Tuple[str, ...], ...]]] = []
    lines = markdown_section_lines(text, heading, section_re)
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip().startswith('|'):
            index += 1
            continue
        table_lines = []
        while index < len(lines) and lines[index].strip().startswith('|'):
            table_lines.append(lines[index])
            index += 1
        if len(table_lines) < _MIN_MARKDOWN_TABLE_LINES:
            continue
        header = _split_markdown_table_row(table_lines[0])
        separator = _split_markdown_table_row(table_lines[1])
        if not header or not _is_markdown_separator_row(separator):
            continue
        rows = tuple(
            row
            for row in (_split_markdown_table_row(table_line) for table_line in table_lines[2:])
            if row
        )
        tables.append((header, rows))
    return tuple(tables)


def normalize_markdown_literal(value: object) -> str:
    """Normalize escaped markdown literals for contract comparison."""
    collapsed = ' '.join(str(value).strip().split())
    return MARKDOWN_ESCAPED_LITERAL_RE.sub(r'\1', collapsed)


def render_markdown_table_row(cells: Sequence[object]) -> str:
    """Render one escaped markdown table row."""
    return '| {} |'.format(' | '.join(_markdown_table_cell(cell) for cell in cells))


# ============================================================================
# Private Helpers
# ============================================================================


def _split_markdown_table_row(line: str) -> Tuple[str, ...]:
    stripped = line.strip()
    if not stripped.startswith('|') or not stripped.endswith('|'):
        return ()
    return tuple(normalize_markdown_literal(cell) for cell in stripped.strip('|').split('|'))


def _is_markdown_separator_row(cells: Sequence[str]) -> bool:
    return bool(cells) and all(
        not str(cell).replace(':', '').replace('-', '').strip() for cell in cells
    )


def _markdown_table_cell(value: object) -> str:
    return str(value).replace('|', '\\|').replace('*', '\\*')
