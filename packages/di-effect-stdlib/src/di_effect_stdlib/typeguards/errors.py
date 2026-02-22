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
        value: Value that failed conversion.
        target_type: Target type label.

    Returns:
        TypeError describing the failure.
    """
    return TypeError(_format_cast_message(value, target_type, use_type_name=True))


def make_cast_value_error(value: Any, target_type: str, reason: str = '') -> ValueError:
    """Create standardized value conversion error.

    Args:
        value: Value that failed conversion.
        target_type: Target type label.
        reason: Optional reason string.

    Returns:
        ValueError describing the failure.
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
        value: Integer value that is ambiguous for bytes conversion.

    Returns:
        TypeError describing the ambiguity.
    """
    return TypeError(f'Ambiguous: bytes({value}) creates {value} zero bytes. Use bytes([{value}])')


def make_union_cast_error(value: Any, errors: list) -> TypeError:
    """Create error for failed Union type casting.

    Args:
        value: Value that failed casting.
        errors: List of error messages for each attempted cast.

    Returns:
        TypeError describing the union cast failure.
    """
    msg = _format_cast_message(value, 'Union', use_type_name=False)
    return TypeError(f'{msg}. Errors: {"; ".join(errors)}')
