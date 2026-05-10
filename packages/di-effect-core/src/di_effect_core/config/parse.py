"""Config parsing helpers shared across core.

Responsibility: Provide lightweight parsing utilities so call sites stay consistent.
Usage: Use when parsing signatures or config fragments.
Boundary: No heavy parsing or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from contextlib import suppress
from typing import List
from typing import Optional
from typing import cast

from di_effect_core.constants import JSON_MAX_SIZE
from di_effect_core.normalize.delimiter import normalize_delimiter
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Types and Constants
# ============================================================================

_JSON_PARSE_EXCEPTIONS = (ValueError, TypeError)

# ============================================================================
# Public API
# ============================================================================


def is_empty_or_whitespace(value: str) -> bool:
    """Return True when the string is empty or only whitespace."""
    return isinstance(value, str) and not value.strip()


def strip_or_raise(value: str, target_type: str) -> str:
    """Strip a string and raise if it becomes empty."""
    stripped = normalize_optional_str(value, field=target_type)
    if stripped is None:
        raise ValueError(f'Empty string cannot be cast to {target_type}')
    return stripped


def strip_or_none(value: str) -> Optional[str]:
    """Strip a string and return None if empty or whitespace."""
    return normalize_optional_str(value, field='string')


def parse_json_safe(s: str, expected_type: type, max_size: int = JSON_MAX_SIZE) -> object:
    """Parse a JSON string with size and type guards."""
    if len(s) > max_size:
        raise ValueError(f'JSON string too large: {len(s)} > {max_size}')
    try:
        result = json.loads(s)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Invalid JSON: {exc}') from exc
    if not isinstance(result, expected_type):
        raise TypeError(f'JSON is {type(result).__name__}, expected {expected_type.__name__}')
    return result


def parse_list_from_str(s: str, delim: str, max_size: int = JSON_MAX_SIZE) -> List[object]:
    """Parse a list from JSON arrays or delimited strings."""
    normalize_delimiter(delim)
    value = strip_or_none(s)
    if value is None:
        return []

    if value.startswith('['):
        with suppress(*_JSON_PARSE_EXCEPTIONS):
            return cast(List[object], parse_json_safe(value, list, max_size))

    return [item.strip() for item in value.split(delim) if item.strip()]
