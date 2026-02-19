"""Shared helpers for type guard modules.

Responsibility: Provide internal helper utilities for type guard helpers so call sites stay consistent.
Usage: Internal only; import from sibling modules.
Boundary: No public API.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Union

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _is_non_bool_instance(obj: Any, types: Union[type, tuple]) -> bool:
    """Return whether obj is an instance excluding bool."""
    return isinstance(obj, types) and not isinstance(obj, bool)


def _is_none_type(obj: type) -> bool:
    """Return whether obj is NoneType."""
    return obj is type(None)


def _is_any_type(obj: type) -> bool:
    """Return whether obj is typing.Any."""
    from typing import Any as TypingAny

    return obj is TypingAny


def _format_cast_message(
    value: Any,
    target_type: str,
    *,
    use_type_name: bool,
    reason: str = '',
) -> str:
    """Format cast message."""
    if use_type_name:
        msg = f'Cannot cast {type(value).__name__} to {target_type}'
    else:
        msg = f'Cannot cast {value!r} to {target_type}'
    if reason:
        msg += f': {reason}'
    return msg
