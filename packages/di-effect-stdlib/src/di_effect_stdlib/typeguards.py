"""Type guards used by stdlib casting and validation.

This module intentionally keeps a minimal API surface to avoid overlap and
provide a single source of truth for runtime checks used across stdlib.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Iterable
from collections.abc import Mapping
from typing import Any
from typing import Iterable as TypingIterable
from typing import Mapping as TypingMapping
from typing import Union

from typing_extensions import TypeGuard

from di_effect_compat.constants import JSON_MAX_SIZE
from di_effect_compat.constants import VALID_BOOL_FLOATS
from di_effect_compat.constants import VALID_BOOL_INTS
from di_effect_core.normalize import normalize_optional_str

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    # Type Checking
    'is_true_int',
    'is_true_float',
    'is_numeric',
    'is_mapping',
    'is_iterable_not_string',
    'is_empty_or_whitespace',
    'has_fractional_part',
    'is_valid_bool_int',
    'is_valid_bool_float',
    'is_none_value',
    'has_type_args',
    # String Processing
    'strip_or_raise',
    'strip_or_none',
    # Error Generation
    'make_cast_type_error',
    'make_cast_value_error',
    'make_ambiguous_int_error',
    'make_union_cast_error',
    # JSON Utilities
    'parse_json_safe',
    # List Processing
    'filter_none_types',
    'parse_list_from_str',
]

# ============================================================================
# Type Checking
# ============================================================================

def _is_non_bool_instance(obj: Any, types: Union[type, tuple]) -> bool:
    return isinstance(obj, types) and not isinstance(obj, bool)

def _is_none_type(obj: type) -> bool:
    return obj is type(None)

def _is_any_type(obj: type) -> bool:
    from typing import Any as TypingAny
    return obj is TypingAny

def is_true_int(obj: Any) -> TypeGuard[int]:
    """Check if object is an int (excluding bool)."""
    return _is_non_bool_instance(obj, int)

def is_true_float(obj: Any) -> TypeGuard[float]:
    """Check if object is a float (excluding bool)."""
    return _is_non_bool_instance(obj, float)

def is_numeric(obj: Any) -> TypeGuard[Union[int, float]]:
    """Check if object is numeric (int or float, excluding bool)."""
    return _is_non_bool_instance(obj, (int, float))

def is_mapping(obj: Any) -> TypeGuard[TypingMapping[Any, Any]]:
    """Check if object is a Mapping."""
    return isinstance(obj, Mapping)

def is_iterable_not_string(obj: Any) -> TypeGuard[TypingIterable[Any]]:
    return isinstance(obj, Iterable) and not isinstance(obj, (str, bytes))

def is_empty_or_whitespace(s: str) -> bool:
    """Check if string is empty or only whitespace."""
    return isinstance(s, str) and not s.strip()

def has_fractional_part(num: Union[int, float]) -> bool:
    """Check if number has fractional part."""
    if is_true_int(num):
        return False
    return num != int(num)

def is_valid_bool_int(value: int) -> bool:
    """Check if int value is valid for bool conversion (0 or 1)."""
    return value in VALID_BOOL_INTS

def is_valid_bool_float(value: float) -> bool:
    """Check if float value is valid for bool conversion (0.0 or 1.0)."""
    return value in VALID_BOOL_FLOATS

def is_none_value(obj: Any) -> bool:
    """Check if value is None."""
    return obj is None

def has_type_args(args: tuple) -> bool:
    """Check if type args tuple is non-empty and first arg is not Any.

    Args:
        args: Tuple of type arguments from get_args()

    Returns:
        True if args exist and first arg is not typing.Any

    Examples:
        >>> has_type_args((int,))
        True
        >>> has_type_args((Any,))
        False
        >>> has_type_args(())
        False

    """
    return bool(args) and not _is_any_type(args[0])

# ============================================================================
# String Processing Utilities
# ============================================================================

def strip_or_raise(value: str, target_type: str) -> str:
    """Strip string and raise ValueError if empty or whitespace."""
    stripped = normalize_optional_str(value, field=target_type)
    if stripped is None:
        raise ValueError(f'Empty string cannot be cast to {target_type}')
    return stripped

def strip_or_none(value: str) -> Union[str, None]:
    """Strip string and return None if empty or whitespace."""
    return normalize_optional_str(value, field='string')

# ============================================================================
# Error Generation Utilities
# ============================================================================

def _format_cast_message(
    value: Any,
    target_type: str,
    *,
    use_type_name: bool,
    reason: str = '',
) -> str:
    if use_type_name:
        msg = f'Cannot cast {type(value).__name__} to {target_type}'
    else:
        msg = f'Cannot cast {value!r} to {target_type}'
    if reason:
        msg += f': {reason}'
    return msg

def make_cast_type_error(value: Any, target_type: str) -> TypeError:
    """Create standardized type conversion error."""
    return TypeError(
        _format_cast_message(value, target_type, use_type_name=True)
    )

def make_cast_value_error(value: Any, target_type: str, reason: str = '') -> ValueError:
    """Create standardized value conversion error."""
    return ValueError(
        _format_cast_message(
            value,
            target_type,
            use_type_name=False,
            reason=reason,
        )
    )

def make_ambiguous_int_error(value: int) -> TypeError:
    """Create error for ambiguous int-to-bytes conversion."""
    return TypeError(
        f'Ambiguous: bytes({value}) creates {value} zero bytes. Use bytes([{value}])'
    )

def make_union_cast_error(value: Any, errors: list) -> TypeError:
    """Create error for failed Union type casting."""
    msg = _format_cast_message(value, 'Union', use_type_name=False)
    return TypeError(f'{msg}. Errors: {"; ".join(errors)}')

# ============================================================================
# JSON Utilities
# ============================================================================

def parse_json_safe(s: str, expected_type: type, max_size: int = JSON_MAX_SIZE) -> Any:
    """Parse JSON string with safety checks."""
    if len(s) > max_size:
        raise ValueError(f'JSON string too large: {len(s)} > {max_size}')
    try:
        result = json.loads(s)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Invalid JSON: {exc}') from exc
    if not isinstance(result, expected_type):
        raise TypeError(
            f'JSON is {type(result).__name__}, expected {expected_type.__name__}'
        )
    return result

# ============================================================================
# List Processing Utilities
# ============================================================================

def filter_none_types(types: tuple) -> list:
    """Filter out NoneType from a tuple of types."""
    return [t for t in types if not _is_none_type(t)]

def parse_list_from_str(s: str, delim: str, max_size: int = JSON_MAX_SIZE) -> list:
    """Parse string to list, supporting JSON arrays or delimited strings."""
    v = strip_or_none(s)
    if v is None:
        return []

    if v.startswith('['):
        try:
            return parse_json_safe(v, list, max_size)
        except (ValueError, TypeError):
            pass

    return [x.strip() for x in v.split(delim) if x.strip()]
