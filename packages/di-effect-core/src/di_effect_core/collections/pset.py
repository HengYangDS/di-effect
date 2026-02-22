"""Persistent set utilities for core usage.

Responsibility: Provide helpers for pset interoperability so call sites stay consistent.
Usage: Use when working with persistent sets.
Boundary: No DI or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional
from typing import TypeVar

from pyrsistent import pset as _pset
from pyrsistent.typing import PSet

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PSet',
    'pset',
    'to_pset',
]

# ============================================================================
# Types and Constants
# ============================================================================

TSet = TypeVar('TSet')

# ============================================================================
# Public API
# ============================================================================


def pset(value: Optional[Iterable[TSet]] = None) -> PSet[TSet]:
    """Return a persistent set from an optional iterable.

    Args:
        value: Optional iterable to convert.

    Returns:
        Persistent set with the provided contents.
    """
    if value is None:
        return _pset()
    return _pset(value)


def to_pset(value: Optional[Iterable[TSet]]) -> PSet[TSet]:
    """Convert an optional iterable into a persistent set.

    Args:
        value: Iterable to convert, or None for an empty set.

    Returns:
        Persistent set with the provided contents.
    """
    return pset(value)
