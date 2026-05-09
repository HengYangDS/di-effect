"""Typing-related guard helpers.

Responsibility: Provide typing-focused guards for type metadata so call sites stay consistent.
Usage: Use when inspecting typing arguments.
Boundary: No casting or validation engine.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.typeguards.predicates import is_any_type

# ============================================================================
# Public API
# ============================================================================


def is_none_value(obj: object) -> bool:
    """Return True when value is None."""
    return obj is None


def has_type_args(args: tuple) -> bool:
    """Check if type args tuple is non-empty and first arg is not object."""
    return bool(args) and not is_any_type(args[0])
