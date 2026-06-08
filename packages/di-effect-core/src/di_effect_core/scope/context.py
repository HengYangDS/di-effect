"""Scope context storage.

Responsibility: Provide scoped instance storage with parent fallback so call sites stay consistent.
Usage: Used internally by ScopeManager.
Boundary: No scope lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

import attrs

from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

if TYPE_CHECKING:
    from di_effect_core.keys.core import DepKey

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ScopeContext:
    """Scope context with copy-on-write instances."""

    _instances: MapBackend = attrs.field(factory=map_backend, alias='_instances')
    _parent: ScopeContext | None = attrs.field(default=None, alias='_parent')

    def get(self, dep_key: DepKey) -> object | None:
        """Return a scoped instance or fall back to the parent."""
        result = self._get_raw(dep_key)
        return None if result is _SCOPE_MISSING else result

    def set(self, dep_key: DepKey, instance: object) -> ScopeContext:
        """Return a new ScopeContext with the instance set."""
        key = ensure_dep_key(dep_key)
        return attrs.evolve(self, _instances=self._instances.set(key, instance))

    def _get_raw(self, dep_key: DepKey) -> object:
        """Return a scoped instance or SCOPE_MISSING (internal)."""
        key = ensure_dep_key(dep_key)
        value = self._instances.get(key, _SCOPE_MISSING)
        if value is not _SCOPE_MISSING:
            return value
        if self._parent is not None:
            return self._parent._get_raw(key)
        return _SCOPE_MISSING


# ============================================================================
# Private Helpers
# ============================================================================


class _MissingSentinel:
    """Sentinel indicating a missing scope instance (distinct from None)."""

    __slots__ = ()

    def __repr__(self) -> str:
        return '<SCOPE_MISSING>'

    def __bool__(self) -> bool:
        return False


# ============================================================================
# Module State
# ============================================================================

_SCOPE_MISSING: object = _MissingSentinel()
