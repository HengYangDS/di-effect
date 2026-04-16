"""Persistent set backend selection for compat.

Responsibility: Select and adapt a persistent set backend so set semantics stay stable.
Usage: Use when creating persistent sets for shared state.
Boundary: No business logic or persistence policy.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from importlib import import_module
from typing import AbstractSet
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


def to_pset(value: Optional[Iterable[TSet]] = None) -> PSet[TSet]:
    """Return ``value`` as a persistent set.

    Args:
        value (Optional[Iterable[TSet]]): Optional iterable to convert.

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
        raise ImportError(
            'pyrsistent is required by di_effect_compat.set_backend; '
            'install a supported pyrsistent version.'
        ) from exc


# ============================================================================
# Module State
# ============================================================================

_PYRSISTENT = _load_pyrsistent()
_pset = _PYRSISTENT.pset
