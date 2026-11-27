"""Text helpers for stdlib.

Responsibility: Normalize and inspect text lines without introducing extra package layers.
Usage: Import text helpers directly from this module.
Boundary: No template engines, i18n, file IO, or nested document parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from typing import cast

from di_effect_core.optional.core import optional_available
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_HUMANIZE
from di_effect_stdlib.registry import DEPENDENCY_INFLECTION

# ============================================================================
# Types and Constants
# ============================================================================

_INFLECTION = stdlib_optional_dependency(DEPENDENCY_INFLECTION)
_HUMANIZE = stdlib_optional_dependency(DEPENDENCY_HUMANIZE)

# ============================================================================
# Public API
# ============================================================================


def find_section(lines: Sequence[str], section: str) -> tuple[int, int]:
    """Find a [section] block in text lines."""
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == f"[{section}]":
            start = idx
            break
    if start is None:
        return -1, -1
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith("["):
            end = idx
            break
    return start, end


def require_section(lines: Sequence[str], section: str) -> tuple[int, int]:
    """Find a [section] block or raise when missing."""
    start, end = find_section(lines, section)
    if start == -1:
        raise ValueError(f"Section [{section}] not found")
    return start, end


def replace_marked_lines(
    lines: Sequence[str],
    start_marker: str,
    end_marker: str,
    replacement: Sequence[str],
    *,
    preserve_padding: bool = False,
) -> list[str]:
    """Replace one unique ordered marker pair's interior, preserving outside lines."""
    starts = [index for index, line in enumerate(lines) if line.strip() == start_marker]
    ends = [index for index, line in enumerate(lines) if line.strip() == end_marker]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        message = f"Expected one ordered marker pair: {start_marker!r}, {end_marker!r}"
        raise ValueError(message)
    start, end = starts[0], ends[0]
    block = list(replacement)
    if preserve_padding:
        if start + 1 < end and not lines[start + 1].strip():
            block.insert(0, lines[start + 1])
        if end - 1 > start and not lines[end - 1].strip():
            block.append(lines[end - 1])
    return [*lines[: start + 1], *block, *lines[end:]]


def to_snake(value: str) -> str:
    """Convert a string to snake_case."""
    if optional_available(_INFLECTION):
        inflection = _INFLECTION.require("to_snake")
        return cast("str", inflection.underscore(value))
    step1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", value)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", step1).lower()


def to_camel(value: str, upper_first: bool = True) -> str:
    """Convert a string to camelCase or PascalCase."""
    if optional_available(_INFLECTION):
        inflection = _INFLECTION.require("to_camel")
        return cast("str", inflection.camelize(value, uppercase_first_letter=upper_first))
    parts = [part for part in re.split(r"[\s_]+", value) if part]
    if not parts:
        return value
    first = parts[0].capitalize() if upper_first else parts[0].lower()
    rest = [part.capitalize() for part in parts[1:]]
    return "".join([first, *rest])


def humanize_number(value: object) -> str:
    """Format a number using humanize when available."""
    if optional_available(_HUMANIZE):
        humanize = _HUMANIZE.require("humanize_number")
        return cast("str", humanize.intword(value))
    return str(value)
