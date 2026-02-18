"""Scope context storage.

Responsibility: Provide scoped instance storage with parent fallback.
Usage: Used internally by ScopeManager.
Boundary: No scope lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_compat import attrs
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
        key = ensure_dep_key(dep_key)
        if key in self._instances:
            return self._instances[key]
        if self._parent is not None:
            return self._parent.get(key)
        return None

    def set(self, dep_key: DepKey, instance: Any) -> 'ScopeContext':
        key = ensure_dep_key(dep_key)
        return attrs.evolve(self, _instances=self._instances.set(key, instance))
