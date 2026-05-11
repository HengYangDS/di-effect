"""List helpers for type guard utilities.

Responsibility: Provide list filtering helpers for typing utilities so call sites stay consistent.
Usage: Use when normalizing typing argument lists.
Boundary: No casting or validation engine.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.typeguards.predicates import is_none_type

# ============================================================================
# Public API
# ============================================================================


def filter_none_types(types: tuple) -> list:
    """Filter out NoneType from a tuple of types."""
    return [t for t in types if not is_none_type(t)]
