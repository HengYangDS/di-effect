"""Persistent set utilities for core usage.

Responsibility: Provide helpers for pset interoperability so call sites stay consistent.
Usage: Use when working with persistent sets.
Boundary: No DI or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from importlib import import_module
from typing import Iterator
from typing import Optional
from typing import TypeVar
from typing import cast

from typing_extensions import Protocol

from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

TSet = TypeVar('TSet')

# ============================================================================
# Public API
# ============================================================================


class PSet(Protocol[TSet]):
    """Persistent set protocol used by core graph structures."""

    def add(self, value: TSet) -> 'PSet[TSet]':
        """Return a new persistent set with value added."""
        ...

    def __contains__(self, value: object) -> bool:
        """Return whether value exists in the set."""
        ...

    def __iter__(self) -> Iterator[TSet]:
        """Iterate values."""
        ...

    def __len__(self) -> int:
        """Return set size."""
        ...


def pset(value: Optional[Iterable[TSet]] = None) -> PSet[TSet]:
    """Return a persistent set from an optional iterable."""
    if value is None:
        return cast(PSet[TSet], _pset())
    return cast(PSet[TSet], _pset(value))


def to_pset(value: Optional[Iterable[TSet]]) -> PSet[TSet]:
    """Convert an optional iterable into a persistent set."""
    if value is None:
        return cast(PSet[TSet], _pset())
    return cast(PSet[TSet], _pset(value))


# ============================================================================
# Private Helpers
# ============================================================================


def _load_pyrsistent() -> DynamicValue:
    """Import pyrsistent or raise an explicit ImportError."""
    try:
        return cast(DynamicValue, import_module('pyrsistent'))
    except ImportError as exc:
        raise ImportError('pyrsistent is required for persistent set utilities') from exc


# ============================================================================
# Module State
# ============================================================================

_PYRSISTENT = _load_pyrsistent()
_pset = _PYRSISTENT.pset
