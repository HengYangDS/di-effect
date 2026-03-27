"""Persistent map utilities for core usage.

Responsibility: Provide helpers for persistent map interoperability so call sites stay consistent.
Usage: Use when working with persistent maps in core structures.
Boundary: No DI or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import TypeVar

from typing_extensions import TypeAlias

from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend

# ============================================================================
# Exports
# ============================================================================

__all__ = ['PMap', 'pmap', 'to_pmap']

# ============================================================================
# Types and Constants
# ============================================================================

KMap = TypeVar('KMap')
VMap = TypeVar('VMap')
PMap: TypeAlias = MapBackend

# ============================================================================
# Public API
# ============================================================================


def pmap(value: Optional[Mapping[KMap, VMap]] = None) -> PMap[KMap, VMap]:
    """Return a persistent map from an optional mapping.

    Args:
        value (Optional[Mapping[KMap, VMap]]): Optional mapping to convert.

    Returns:
        PMap[KMap, VMap]: Persistent map with the provided contents.
    """
    return map_backend(value)


def to_pmap(value: Optional[Mapping[KMap, VMap]]) -> PMap[KMap, VMap]:
    """Convert an optional mapping into a persistent map.

    Args:
        value (Optional[Mapping[KMap, VMap]]): Mapping to convert, or None for an empty map.

    Returns:
        PMap[KMap, VMap]: Persistent map with the provided contents.
    """
    return pmap(value)
