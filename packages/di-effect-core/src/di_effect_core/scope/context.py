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

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.scope.runtime.teardown import ScopeTeardown

if TYPE_CHECKING:
    from di_effect_core.keys.core import DepKey
    from di_effect_core.registry.versions import RegistryVersion

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ScopeContext:
    """Scope context with copy-on-write instances."""

    _instances: MapBackend = attrs.field(factory=map_backend, alias="_instances")
    _parent: ScopeContext | None = attrs.field(default=None, alias="_parent")
    registry_version: RegistryVersion | None = None
    _versioned_keys: frozenset[DepKey] = attrs.field(factory=frozenset, alias="_versioned_keys")
    teardown: ScopeTeardown = attrs.field(factory=ScopeTeardown, eq=False, repr=False)

    def get(self, dep_key: DepKey) -> object | None:
        """Return a scoped instance or fall back to the parent."""
        result = self._get_raw(dep_key)
        return None if result is _SCOPE_MISSING else result

    def set(
        self, dep_key: DepKey, instance: object, *, version_owned: bool = False
    ) -> ScopeContext:
        """Return a new ScopeContext with the instance set."""
        key = ensure_dep_key(dep_key)
        keys = self._versioned_keys | {key} if version_owned else self._versioned_keys - {key}
        return attrs.evolve(
            self, _instances=self._instances.set(key, instance), _versioned_keys=keys
        )

    def bind_version(self, version: RegistryVersion) -> ScopeContext:
        """Bind dependency custody before cache effects, preserving explicit user bindings."""
        if self.registry_version is not None and self.registry_version is not version:
            raise ContractError("Scope context registry version mismatch")
        if self.registry_version is version:
            return self
        return attrs.evolve(self, registry_version=version)

    def _get_raw(self, dep_key: DepKey) -> object:
        """Return a scoped instance or SCOPE_MISSING (internal)."""
        key = ensure_dep_key(dep_key)
        context: ScopeContext | None = self
        while context is not None:
            value = context._instances.get(key, _SCOPE_MISSING)
            if value is not _SCOPE_MISSING:
                if (
                    key in context._versioned_keys
                    and self.registry_version is not context.registry_version
                ):
                    return _SCOPE_MISSING
                return value
            context = context._parent
        return _SCOPE_MISSING


# ============================================================================
# Private Helpers
# ============================================================================


class _MissingSentinel:
    """Sentinel indicating a missing scope instance (distinct from None)."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "<SCOPE_MISSING>"

    def __bool__(self) -> bool:
        return False


# ============================================================================
# Module State
# ============================================================================

_SCOPE_MISSING: object = _MissingSentinel()
