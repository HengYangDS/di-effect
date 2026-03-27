"""Persistent set utilities for core usage.

Responsibility: Provide helpers for pset interoperability so call sites stay consistent.
Usage: Use when working with persistent sets.
Boundary: No DI or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Set as AbstractSet
from importlib import import_module
from typing import Any
from typing import Optional
from typing import TypeVar
from typing import cast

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
PSet = AbstractSet

# ============================================================================
# Public API
# ============================================================================


def pset(value: Optional[Iterable[TSet]] = None) -> PSet[TSet]:
    """Return a persistent set from an optional iterable.

    Args:
        value (Optional[Iterable[TSet]]): Optional iterable to convert.

    Returns:
        PSet[TSet]: Persistent set with the provided contents.
    """
    if value is None:
        return cast(PSet[TSet], _pset())
    return cast(PSet[TSet], _pset(value))


def to_pset(value: Optional[Iterable[TSet]]) -> PSet[TSet]:
    """Convert an optional iterable into a persistent set.

    Args:
        value (Optional[Iterable[TSet]]): Iterable to convert, or None for an empty set.

    Returns:
        PSet[TSet]: Persistent set with the provided contents.
    """
    return pset(value)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_pyrsistent() -> Any:
    """Import pyrsistent or raise an explicit ImportError.

    Returns:
        Any: Imported pyrsistent module.

    Raises:
        ImportError: If pyrsistent is not installed.
    """
    try:
        return cast(Any, import_module('pyrsistent'))
    except ImportError as exc:
        raise ImportError('pyrsistent is required for persistent set utilities') from exc


# ============================================================================
# Module State
# ============================================================================

_PYRSISTENT = _load_pyrsistent()
_pset = _PYRSISTENT.pset
