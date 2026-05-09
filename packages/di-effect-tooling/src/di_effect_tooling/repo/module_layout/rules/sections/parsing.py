"""Section parsing helpers for module-layout governance.

Responsibility: parse divider-marked section spans and adjacent blank-line spacing in source text.
Usage: import from section and execution rule modules that need section extraction or spacing queries.
Boundary: text-section inspection only; no schema loading, AST policy checks, or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE

# ============================================================================
# Public API
# ============================================================================


def divider_status(lines: List[str]) -> bool:
    """Return whether one file uses section dividers."""
    return any(line.rstrip() == DIVIDER_LINE for line in lines)


def skip_blank_lines(lines: List[str], idx: int) -> int:
    """Return the next non-blank line index."""
    while idx < len(lines) and lines[idx].strip() == '':
        idx += 1
    return idx


def count_blank_before(lines: List[str], idx: int) -> Tuple[int, int]:
    """Return adjacent blank count before one line index."""
    return _count_blank_in_direction(lines, idx, step=-1)


def count_blank_after(lines: List[str], idx: int) -> Tuple[int, int]:
    """Return adjacent blank count after one line index."""
    return _count_blank_in_direction(lines, idx, step=1)


def extract_sections(lines: List[str]) -> List[Tuple[str, int, int]]:
    """Return canonical section spans extracted from divider-marked text."""
    sections: List[Tuple[str, int, int]] = []
    idx = 0
    while idx < len(lines) - 2:
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        if not lines[header_idx].startswith('# '):
            idx += 1
            continue
        trailer_idx = header_idx + 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue
        name = lines[header_idx].lstrip('#').strip()
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        sections.append((name, idx, content_end))
        idx = content_end
    return sections


def normalize_section_name(
    name: str,
    *,
    context: str,
    order: List[str],
    aliases: dict,
) -> str:
    """Return one canonical section name for schema checks."""
    normalized = str(aliases.get(name, name))
    if normalized in {'Helpers', 'Private Helpers'}:
        return normalized
    if context == 'test' and normalized not in order:
        return 'Tests'
    return normalized


def section_bounds(lines: List[str], section_name: str) -> Tuple[Optional[int], Optional[int]]:
    """Return content bounds for one named section."""
    for name, start, end in extract_sections(lines):
        if name == section_name:
            return start + 3, end
    return None, None


# ============================================================================
# Private Helpers
# ============================================================================


def _count_blank_in_direction(lines: List[str], idx: int, *, step: int) -> Tuple[int, int]:
    count = 0
    cursor = idx + step
    while 0 <= cursor < len(lines) and lines[cursor].strip() == '':
        count += 1
        cursor += step
    return count, cursor
