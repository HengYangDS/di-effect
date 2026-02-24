"""Section parsing helpers for text files.

Responsibility: Locate INI-style [section] blocks in line lists.
Usage: Use to find or require text sections in tooling files.
Boundary: No file IO or parsing of nested structures.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'find_section',
    'require_section',
]

# ============================================================================
# Public API
# ============================================================================


def find_section(lines: Sequence[str], section: str) -> Tuple[int, int]:
    """Find a [section] block in text lines.

    Args:
        lines (Sequence[str]): Lines to scan.
        section (str): Section name without brackets.

    Returns:
        Tuple[int, int]: Start and end indices, or (-1, -1) when missing.
    """
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == f'[{section}]':
            start = idx
            break
    if start is None:
        return -1, -1
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith('['):
            end = idx
            break
    return start, end


def require_section(lines: Sequence[str], section: str) -> Tuple[int, int]:
    """Find a [section] block or raise when missing.

    Args:
        lines (Sequence[str]): Lines to scan.
        section (str): Section name without brackets.

    Returns:
        Tuple[int, int]: Start and end indices.

    Raises:
        ValueError: If the section is not found.
    """
    start, end = find_section(lines, section)
    if start == -1:
        raise ValueError(f'Section [{section}] not found')
    return start, end
