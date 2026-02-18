"""Persistent map utilities for core usage.

Responsibility: Provide helpers for pmap interoperability so call sites stay consistent.
Usage: Use when working with persistent maps.
Boundary: No DI or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from pyrsistent import pmap
from pyrsistent.typing import PMap

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'to_pmap',
]

# ============================================================================
# Public API
# ============================================================================


def to_pmap(value: Optional[Mapping[str, object]]) -> PMap[str, object]:
    """Convert an optional mapping into a pyrsistent map.

    Args:
        value: Mapping to convert, or None for an empty map.
    Returns:
        Persistent map with the provided contents.
    """
    if not value:
        return pmap()
    return pmap(value)
