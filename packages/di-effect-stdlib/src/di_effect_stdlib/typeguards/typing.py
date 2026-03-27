"""Typing-related guard helpers.

Responsibility: Provide typing-focused guards for type metadata so call sites stay consistent.
Usage: Use when inspecting typing arguments.
Boundary: No casting or validation engine.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_stdlib.typeguards._shared import _is_any_type

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_none_value',
    'has_type_args',
]

# ============================================================================
# Public API
# ============================================================================


def is_none_value(obj: Any) -> bool:
    """Return True when value is None.

    Args:
        obj (Any): Value to inspect.

    Returns:
        bool: True when obj is None.
    """
    return obj is None


def has_type_args(args: tuple) -> bool:
    """Check if type args tuple is non-empty and first arg is not Any.

    Args:
        args (tuple): Tuple of type arguments from get_args().

    Returns:
        bool: True if args exist and first arg is not typing.Any.

    Examples:
        >>> has_type_args((int,))
        True
        >>> has_type_args((Any,))
        False
        >>> has_type_args(())
        False
    """
    return bool(args) and not _is_any_type(args[0])
