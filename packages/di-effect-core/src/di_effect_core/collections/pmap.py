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
from typing import TypeVar

from pyrsistent import pmap as _pmap
from pyrsistent.typing import PMap

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PMap',
    'pmap',
    'to_pmap',
]

# ============================================================================
# Types and Constants
# ============================================================================

KMap = TypeVar('KMap')
VMap = TypeVar('VMap')

# ============================================================================
# Public API
# ============================================================================


def pmap(value: Optional[Mapping[KMap, VMap]] = None) -> PMap[KMap, VMap]:
    """Return a persistent map from an optional mapping.

    Args:
        value: Optional mapping to convert.
    Returns:
        Persistent map with the provided contents.
    """
    if value is None:
        return _pmap()
    return _pmap(value)


def to_pmap(value: Optional[Mapping[KMap, VMap]]) -> PMap[KMap, VMap]:
    """Convert an optional mapping into a persistent map.

    Args:
        value: Mapping to convert, or None for an empty map.
    Returns:
        Persistent map with the provided contents.
    """
    return pmap(value)
