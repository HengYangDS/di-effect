"""Module-layout section-partition helpers.

Responsibility: extract divider-marked sections and own shared section-body
cleanup helpers.
Usage: import from normalization control, main-section, ordering, rendering, and
section-normalization tests.
Boundary: partitioning and section-body cleanup only; ordering and rendering
live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Tuple

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE

# ============================================================================
# Public API
# ============================================================================


def extract_section_partition(
    lines: List[str],
) -> Tuple[List[str], List[Tuple[str, List[str]]], List[str]]:
    """Return prefix, canonical sections, and trailing suffix from divider-marked text."""
    sections: List[Tuple[str, List[str]]] = []
    suffix: List[str] = []
    idx = 0

    while idx < len(lines) and lines[idx].rstrip() != DIVIDER_LINE:
        idx += 1
    prefix = lines[:idx]

    while idx < len(lines) - 2:
        if lines[idx].rstrip() != DIVIDER_LINE:
            suffix = lines[idx:]
            break
        header_idx = idx + 1
        if not lines[header_idx].startswith('# '):
            suffix = lines[idx:]
            break
        trailer_idx = header_idx + 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            suffix = lines[idx:]
            break
        name = lines[header_idx].lstrip('#').strip()
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        sections.append((name, lines[content_start:content_end]))
        idx = content_end
        if idx >= len(lines):
            break

    return prefix, sections, suffix


def strip_divider_artifacts(lines: List[str], *, strip_edges: bool = True) -> List[str]:
    """Return section content with embedded divider and section-header artifacts removed."""
    cleaned: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() == DIVIDER_LINE:
            header_idx = idx + 1
            trailer_idx = header_idx + 1
            if (
                trailer_idx < len(lines)
                and lines[header_idx].startswith('# ')
                and lines[trailer_idx].rstrip() == DIVIDER_LINE
            ):
                idx = trailer_idx + 1
                while idx < len(lines) and lines[idx].strip() == '':
                    idx += 1
                continue
            idx += 1
            continue
        cleaned.append(lines[idx])
        idx += 1
    return strip_blank_edges(cleaned) if strip_edges else cleaned


def strip_blank_edges(lines: List[str]) -> List[str]:
    """Return one line list without leading or trailing blank lines."""
    start = 0
    end = len(lines)
    while start < end and lines[start].strip() == '':
        start += 1
    while end > start and lines[end - 1].strip() == '':
        end -= 1
    return lines[start:end]


def has_real_content(lines: List[str]) -> bool:
    """Return whether one section body contains non-comment content."""
    for line in lines:
        stripped = line.strip()
        if not stripped or _is_comment(line):
            continue
        return True
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _is_comment(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and stripped.startswith('#')
