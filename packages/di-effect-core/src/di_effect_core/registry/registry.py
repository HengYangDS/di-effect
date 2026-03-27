"""Dependency registry implementation.

Responsibility: Store and manage dependency registrations so lifecycles stay predictable.
Usage: Register, alias, and resolve dependency keys.
Boundary: No execution or resolution.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
from typing import Callable
from typing import Optional

from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackendFactory
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Registry']

# ============================================================================
# Public API
# ============================================================================


class Registry:
    """Dependency registry with version tracking."""

    def __init__(
        self,
        *,
        map_backend_factory: Optional[MapBackendFactory] = None,
    ) -> None:
        """Initialize the registry.

        Args:
            map_backend_factory (Optional[MapBackendFactory]): Optional map backend factory override.
        """
        backend_factory = map_backend_factory or map_backend
        self._entries: MapBackend = backend_factory()
        self._aliases: MapBackend = backend_factory()
        self._global_version = 0
        self._lock = threading.RLock()
        self._frozen = False

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> None:
        """Register a dependency factory.

        Args:
            dep_key (DepKey): Dependency key to register.
            factory (Callable): Factory callable.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Raises:
            ValueError: If already registered and override is False.
        """
        self._ensure_mutable()
        key = ensure_dep_key(dep_key)
        with self._lock:
            if key in self._entries and not override:
                raise ValueError(f'{key} already registered. Use override=True to replace.')

            registration = Registration(factory=factory, scope=scope, version=self._global_version)
            self._entries = self._entries.set(key, registration)
            self._global_version += 1

    def alias(self, alias_key: DepKey, target_key: DepKey, override: bool = False) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key (DepKey): Alias dependency key.
            target_key (DepKey): Target dependency key.
            override (bool): Whether to override existing alias.

        Raises:
            ValueError: If alias equals target or already exists without override.
        """
        self._ensure_mutable()
        alias_dep = ensure_dep_key(alias_key)
        target_dep = ensure_dep_key(target_key)
        if alias_dep == target_dep:
            raise ValueError('Alias key must differ from target key')
        with self._lock:
            if alias_dep in self._aliases and not override:
                raise ValueError(f'{alias_dep} already aliased. Use override=True to replace.')
            self._aliases = self._aliases.set(alias_dep, target_dep)
            self._global_version += 1

    def resolve_alias(self, dep_key: DepKey) -> DepKey:
        """Resolve aliases until a concrete key is reached.

        Args:
            dep_key (DepKey): Dependency key to resolve.

        Returns:
            DepKey: Resolved dependency key.

        Raises:
            ContractError: If an alias cycle is detected.
        """
        key = ensure_dep_key(dep_key)
        seen = set()
        path = []
        while key in self._aliases:
            if key in seen:
                cycle = ' -> '.join(str(item) for item in [*path, key])
                raise ContractError(f'Alias cycle detected: {cycle}')
            seen.add(key)
            path.append(key)
            key = self._aliases[key]
        return key

    def get(self, dep_key: DepKey, *, resolve_alias: bool = True) -> Optional[Registration]:
        """Return a registration for the given dependency key.

        Args:
            dep_key (DepKey): Dependency key to look up.
            resolve_alias (bool): Whether to resolve aliases before lookup.

        Returns:
            Optional[Registration]: Registration or None if missing.
        """
        key = ensure_dep_key(dep_key)
        if resolve_alias:
            key = self.resolve_alias(key)
        return self._entries.get(key)

    def has(self, dep_key: DepKey, *, resolve_alias: bool = True) -> bool:
        """Return True if a registration exists for the key.

        Args:
            dep_key (DepKey): Dependency key to look up.
            resolve_alias (bool): Whether to resolve aliases before lookup.

        Returns:
            bool: True when a registration exists.
        """
        key = ensure_dep_key(dep_key)
        if resolve_alias:
            key = self.resolve_alias(key)
        return key in self._entries

    def unregister(self, dep_key: DepKey) -> None:
        """Remove a registration if present.

        Args:
            dep_key (DepKey): Dependency key to unregister.
        """
        self._ensure_mutable()
        key = ensure_dep_key(dep_key)
        with self._lock:
            if key in self._entries:
                self._entries = self._entries.delete(key)
                self._global_version += 1

    def get_global_version(self) -> int:
        """Return the global registry version.

        Returns:
            int: Current registry version integer.
        """
        with self._lock:
            return self._global_version

    def snapshot_versions(self) -> dict:
        """Return a mapping of dependency keys to registration versions.

        Returns:
            dict: Mapping of DepKey to version numbers.
        """
        with self._lock:
            return {dep_key: reg.version for dep_key, reg in self._entries.items()}

    def all_keys(self) -> list:
        """Return all registered keys and aliases.

        Returns:
            list: Computed result.
        """
        return [dep_key for dep_key, _ in self._entries.items()] + [
            dep_key for dep_key, _ in self._aliases.items()
        ]

    def freeze(self) -> 'Registry':
        """Freeze the registry to prevent further mutations.

        Returns:
            Registry: Self, marked as frozen.
        """
        with self._lock:
            self._frozen = True
        return self

    def is_frozen(self) -> bool:
        """Return True when the registry is frozen.

        Returns:
            bool: Computed result.
        """
        return self._frozen

    def _ensure_mutable(self) -> None:
        """Ensure mutable.

        Raises:
            ContractError: Raised when the operation fails.
        """
        if self._frozen:
            raise ContractError('Registry is frozen')
