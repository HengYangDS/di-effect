"""Dependency registry core.

Responsibility: Store and manage dependency registrations so lifecycles stay predictable.
Usage: Register, alias, and resolve dependency keys.
Boundary: No injector execution or dependency resolution.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
import time
import weakref
from collections.abc import Callable

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.registry.versions import RegistryVersion
from di_effect_core.registry.versions import RetentionPolicy
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import MapBackendFactory
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Public API
# ============================================================================


class Registry:
    """Dependency registry with version tracking."""

    def __init__(
        self,
        *,
        map_backend_factory: MapBackendFactory | None = None,
        retention_policy: RetentionPolicy | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Initialize the registry."""
        backend_factory = map_backend_factory or map_backend
        self._retention_policy = retention_policy or RetentionPolicy()
        self._clock = clock
        self._snapshot = RegistryVersion(0, backend_factory(None), backend_factory(None), clock())
        self._retained = {0: self._snapshot}
        self._versions: weakref.WeakValueDictionary[int, RegistryVersion] = (
            weakref.WeakValueDictionary(self._retained)
        )
        self._lock = threading.RLock()
        self._frozen = False

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> None:
        """Register a dependency factory."""
        key = ensure_dep_key(dep_key)
        with self._lock:
            self._ensure_mutable()
            current = self._snapshot
            if key in current.entries and not override:
                raise ValueError(f"{key} already registered. Use override=True to replace.")

            registration = Registration(factory=factory, scope=scope, version=current.version)
            self._publish(current.entries.set(key, registration), current.aliases)

    def alias(self, alias_key: DepKey, target_key: DepKey, override: bool = False) -> None:
        """Register an alias from one key to another."""
        alias_dep = ensure_dep_key(alias_key)
        target_dep = ensure_dep_key(target_key)
        if alias_dep == target_dep:
            raise ValueError("Alias key must differ from target key")
        with self._lock:
            self._ensure_mutable()
            current = self._snapshot
            if alias_dep in current.aliases and not override:
                raise ValueError(f"{alias_dep} already aliased. Use override=True to replace.")
            self._publish(current.entries, current.aliases.set(alias_dep, target_dep))

    def resolve_alias(self, dep_key: DepKey) -> DepKey:
        """Resolve aliases until a concrete key is reached."""
        return self._snapshot.resolve_alias(dep_key)

    def get(self, dep_key: DepKey, *, resolve_alias: bool = True) -> Registration | None:
        """Return a registration for the given dependency key."""
        return self._snapshot.get(dep_key, resolve_alias=resolve_alias)

    def has(self, dep_key: DepKey, *, resolve_alias: bool = True) -> bool:
        """Return True if a registration exists for the key."""
        return self._snapshot.has(dep_key, resolve_alias=resolve_alias)

    def unregister(self, dep_key: DepKey) -> None:
        """Remove a registration if present."""
        key = ensure_dep_key(dep_key)
        with self._lock:
            self._ensure_mutable()
            current = self._snapshot
            if key in current.entries:
                self._publish(current.entries.delete(key), current.aliases)

    def get_global_version(self) -> int:
        """Return the global registry version."""
        return self._snapshot.version

    def snapshot_versions(self) -> dict:
        """Return a mapping of dependency keys to registration versions."""
        return self._snapshot.snapshot_versions()

    def all_keys(self) -> list:
        """Return all registered keys and aliases."""
        return self._snapshot.all_keys()

    def snapshot(self, version: int | None = None) -> RegistryVersion:
        """Bind a current or still-retained immutable version to a reader."""
        with self._lock:
            self._prune_retained()
            if version is None:
                return self._snapshot
            snapshot = self._versions.get(version)
            if snapshot is None:
                raise ContractError(f"Registry version {version} is no longer retained")
            return snapshot

    @property
    def retained_versions(self) -> tuple[int, ...]:
        """Report live window and consumer-owned versions without creating new custody."""
        with self._lock:
            self._prune_retained()
            return tuple(sorted(self._versions))

    def release_version(self, version: int | None = None) -> None:
        """Release retired window entries; existing readers keep their own references."""
        with self._lock:
            for retained in tuple(self._retained):
                if retained != self._snapshot.version and (version is None or retained == version):
                    self._retained.pop(retained)

    def freeze(self) -> "Registry":
        """Freeze the registry to prevent further mutations."""
        with self._lock:
            self._frozen = True
        return self

    def is_frozen(self) -> bool:
        """Return True when the registry is frozen."""
        return self._frozen

    def _ensure_mutable(self) -> None:
        """Ensure mutable."""
        if self._frozen:
            raise ContractError("Registry is frozen")

    def _publish(self, entries: MapBackend, aliases: MapBackend) -> None:
        """Atomically publish both maps before pruning the bounded strong window."""
        snapshot = RegistryVersion(self._snapshot.version + 1, entries, aliases, self._clock())
        self._versions[snapshot.version] = snapshot
        self._retained[snapshot.version] = snapshot
        self._snapshot = snapshot
        self._prune_retained()

    def _prune_retained(self) -> None:
        """Drop only window custody; active scopes remain independently valid."""
        newest = set(sorted(self._retained)[-self._retention_policy.max_generations :])
        now, ttl = self._clock(), self._retention_policy.ttl_seconds
        for version, snapshot in tuple(self._retained.items()):
            expired = ttl is not None and now - snapshot.created_at >= ttl
            if version != self._snapshot.version and (version not in newest or expired):
                self._retained.pop(version)
