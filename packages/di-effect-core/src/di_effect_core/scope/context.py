"""Scope context storage.

Responsibility: Provide scoped instance storage with parent fallback so call sites stay consistent.
Usage: Used internally by ScopeManager.
Boundary: No scope lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key

# ============================================================================
# Exports
# ============================================================================

__all__ = ['ScopeContext']

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ScopeContext:
    """Scope context with copy-on-write instances."""

    _instances: MapBackend = attrs.field(factory=map_backend, alias='_instances')
    _parent: Optional['ScopeContext'] = attrs.field(default=None, alias='_parent')

    def get(self, dep_key: DepKey) -> Optional[Any]:
        """Return a scoped instance or fall back to the parent.

        Args:
            dep_key (DepKey): Dependency key to look up.

        Returns:
            Optional[Any]: Scoped instance or `None` when not found.
        """
        result = self._get_raw(dep_key)
        return None if result is SCOPE_MISSING else result

    def set(self, dep_key: DepKey, instance: Any) -> 'ScopeContext':
        """Return a new ScopeContext with the instance set.

        Args:
            dep_key (DepKey): Dependency key to bind.
            instance (Any): Instance to store.

        Returns:
            ScopeContext: New scope context with updated instances.
        """
        key = ensure_dep_key(dep_key)
        return cast(
            'ScopeContext',
            attrs.evolve(self, _instances=self._instances.set(key, instance)),
        )

    def _get_raw(self, dep_key: DepKey) -> Any:
        """Return a scoped instance or SCOPE_MISSING (internal).

        Args:
            dep_key (DepKey): Dependency key to look up.

        Returns:
            Any: Stored scoped instance or the ``SCOPE_MISSING`` sentinel.
        """
        key = ensure_dep_key(dep_key)
        value = self._instances.get(key, SCOPE_MISSING)
        if value is not SCOPE_MISSING:
            return value
        if self._parent is not None:
            return self._parent._get_raw(key)
        return SCOPE_MISSING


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

SCOPE_MISSING: Any = _MissingSentinel()
