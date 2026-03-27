"""Error helpers for type casting.

Responsibility: Provide consistent error helpers for cast failures so call sites stay consistent.
Usage: Use when raising type/value errors during casting.
Boundary: No runtime casting logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_stdlib.typeguards._shared import _format_cast_message

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'make_cast_type_error',
    'make_cast_value_error',
    'make_ambiguous_int_error',
    'make_union_cast_error',
]

# ============================================================================
# Public API
# ============================================================================


def make_cast_type_error(value: Any, target_type: str) -> TypeError:
    """Create standardized type conversion error.

    Args:
        value (Any): Value that failed conversion.
        target_type (str): Target type label.

    Returns:
        TypeError: Type error describing the failure.
    """
    return TypeError(_format_cast_message(value, target_type, use_type_name=True))


def make_cast_value_error(value: Any, target_type: str, reason: str = '') -> ValueError:
    """Create standardized value conversion error.

    Args:
        value (Any): Value that failed conversion.
        target_type (str): Target type label.
        reason (str): Optional reason string.

    Returns:
        ValueError: Value error describing the failure.
    """
    return ValueError(
        _format_cast_message(
            value,
            target_type,
            use_type_name=False,
            reason=reason,
        )
    )


def make_ambiguous_int_error(value: int) -> TypeError:
    """Create error for ambiguous int-to-bytes conversion.

    Args:
        value (int): Integer value that is ambiguous for bytes conversion.

    Returns:
        TypeError: Type error describing the ambiguity.
    """
    return TypeError(f'Ambiguous: bytes({value}) creates {value} zero bytes. Use bytes([{value}])')


def make_union_cast_error(value: Any, errors: list) -> TypeError:
    """Create error for failed Union type casting.

    Args:
        value (Any): Value that failed casting.
        errors (list): List of error messages for each attempted cast.

    Returns:
        TypeError: Type error describing the union cast failure.
    """
    msg = _format_cast_message(value, 'Union', use_type_name=False)
    return TypeError(f'{msg}. Errors: {"; ".join(errors)}')
