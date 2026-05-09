"""Error helpers for type casting.

Responsibility: Provide consistent error helpers for cast failures so call sites stay consistent.
Usage: Use when raising type/value errors during casting.
Boundary: No runtime casting logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.typeguards.messages import format_cast_message

# ============================================================================
# Public API
# ============================================================================


def make_cast_type_error(value: object, target_type: str) -> TypeError:
    """Create standardized type conversion error."""
    return TypeError(format_cast_message(value, target_type, use_type_name=True))


def make_cast_value_error(value: object, target_type: str, reason: str = '') -> ValueError:
    """Create standardized value conversion error."""
    return ValueError(
        format_cast_message(
            value,
            target_type,
            use_type_name=False,
            reason=reason,
        )
    )


def make_ambiguous_int_error(value: int) -> TypeError:
    """Create error for ambiguous int-to-bytes conversion."""
    return TypeError(f'Ambiguous: bytes({value}) creates {value} zero bytes. Use bytes([{value}])')


def make_union_cast_error(value: object, errors: list) -> TypeError:
    """Create error for failed Union type casting."""
    msg = format_cast_message(value, 'Union', use_type_name=False)
    return TypeError(f'{msg}. Errors: {"; ".join(errors)}')
