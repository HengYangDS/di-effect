"""List helpers for type guard utilities.

Responsibility: Provide list filtering helpers for typing utilities so call sites stay consistent.
Usage: Use when normalizing typing argument lists.
Boundary: No casting or validation engine.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.typeguards._shared import _is_none_type

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'filter_none_types',
]

# ============================================================================
# Public API
# ============================================================================


def filter_none_types(types: tuple) -> list:
    """Filter out NoneType from a tuple of types.

    Args:
        types (tuple): Tuple of types to filter.

    Returns:
        list: List of types excluding NoneType.
    """
    return [t for t in types if not _is_none_type(t)]
