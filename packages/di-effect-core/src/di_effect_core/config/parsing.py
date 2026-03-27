"""Parsing helpers shared across core.

Responsibility: Provide lightweight parsing utilities so call sites stay consistent.
Usage: Use when parsing signatures or config fragments.
Boundary: No heavy parsing or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import List
from typing import Optional
from typing import cast

from di_effect_core.constants import JSON_MAX_SIZE
from di_effect_core.normalize.delimiter import normalize_delimiter
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_empty_or_whitespace',
    'strip_or_raise',
    'strip_or_none',
    'parse_json_safe',
    'parse_list_from_str',
]

# ============================================================================
# Types and Constants
# ============================================================================

_JSON_PARSE_EXCEPTIONS = (ValueError, TypeError)

# ============================================================================
# Public API
# ============================================================================


def is_empty_or_whitespace(value: str) -> bool:
    """Return True when the string is empty or only whitespace.

    Args:
        value (str): String to inspect.

    Returns:
        bool: True if empty or whitespace-only; False otherwise.
    """
    return isinstance(value, str) and not value.strip()


def strip_or_raise(value: str, target_type: str) -> str:
    """Strip a string and raise if it becomes empty.

    Args:
        value (str): Input string to strip.
        target_type (str): Target type name used in error messages.

    Returns:
        str: Stripped string value.

    Raises:
        ValueError: If the stripped string is empty.
    """
    stripped = normalize_optional_str(value, field=target_type)
    if stripped is None:
        raise ValueError(f'Empty string cannot be cast to {target_type}')
    return stripped


def strip_or_none(value: str) -> Optional[str]:
    """Strip a string and return None if empty or whitespace.

    Args:
        value (str): Input string to strip.

    Returns:
        Optional[str]: Stripped value or None when empty.
    """
    return normalize_optional_str(value, field='string')


def parse_json_safe(s: str, expected_type: type, max_size: int = JSON_MAX_SIZE) -> Any:
    """Parse a JSON string with size and type guards.

    Args:
        s (str): JSON string to parse.
        expected_type (type): Expected top-level type.
        max_size (int): Maximum allowed string size.

    Returns:
        Any: Parsed JSON value.

    Raises:
        ValueError: If the string is too large or JSON is invalid.
        TypeError: If the parsed value is not the expected type.
    """
    if len(s) > max_size:
        raise ValueError(f'JSON string too large: {len(s)} > {max_size}')
    try:
        result = json.loads(s)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Invalid JSON: {exc}') from exc
    if not isinstance(result, expected_type):
        raise TypeError(f'JSON is {type(result).__name__}, expected {expected_type.__name__}')
    return result


def parse_list_from_str(s: str, delim: str, max_size: int = JSON_MAX_SIZE) -> List[Any]:
    """Parse a list from JSON arrays or delimited strings.

    Args:
        s (str): Source string to parse.
        delim (str): Delimiter to split non-JSON values.
        max_size (int): Maximum allowed JSON string size.

    Returns:
        List[Any]: Parsed items.

    Notes:
        Delimiters are validated via normalize_delimiter.
    """
    normalize_delimiter(delim)
    value = strip_or_none(s)
    if value is None:
        return []

    if value.startswith('['):
        try:
            return cast(List[Any], parse_json_safe(value, list, max_size))
        except _JSON_PARSE_EXCEPTIONS:
            pass

    return [item.strip() for item in value.split(delim) if item.strip()]
