"""Registry - dependency registrations with versioning (ADR-013)."""

import threading
from enum import Enum
from typing import Callable
from typing import Optional

import di_effect_compat.patches as attrs
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions import ContractError
from di_effect_core.keys import DepKey
from di_effect_core.keys import ensure_dep_key


class Scope(Enum):
    """Dependency scope."""

    SINGLETON = 'singleton'
    TRANSIENT = 'transient'
    REQUEST = 'request'
    SESSION = 'session'
    TENANT = SESSION


@attrs.frozen
class Registration:
    """Immutable registration record."""

    factory: Callable
    scope: Scope
    version: int


class Registry:
    """Dependency registry with version tracking."""

    def __init__(self) -> None:
        self._entries: MapBackend = map_backend()
        self._aliases: MapBackend = map_backend()
        self._global_version = 0
        self._lock = threading.RLock()

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> None:
        key = ensure_dep_key(dep_key)
        with self._lock:
            if key in self._entries and not override:
                raise ValueError(
                    f'{key} already registered. Use override=True to replace.'
                )

            registration = Registration(factory=factory, scope=scope, version=self._global_version)
            self._entries = self._entries.set(key, registration)
            self._global_version += 1

    def alias(self, alias_key: DepKey, target_key: DepKey, override: bool = False) -> None:
        alias_dep = ensure_dep_key(alias_key)
        target_dep = ensure_dep_key(target_key)
        if alias_dep == target_dep:
            raise ValueError('Alias key must differ from target key')
        with self._lock:
            if alias_dep in self._aliases and not override:
                raise ValueError(
                    f'{alias_dep} already aliased. Use override=True to replace.'
                )
            self._aliases = self._aliases.set(alias_dep, target_dep)
            self._global_version += 1

    def resolve_alias(self, dep_key: DepKey) -> DepKey:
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
        key = ensure_dep_key(dep_key)
        if resolve_alias:
            key = self.resolve_alias(key)
        return self._entries.get(key)

    def has(self, dep_key: DepKey, *, resolve_alias: bool = True) -> bool:
        key = ensure_dep_key(dep_key)
        if resolve_alias:
            key = self.resolve_alias(key)
        return key in self._entries

    def unregister(self, dep_key: DepKey) -> None:
        key = ensure_dep_key(dep_key)
        with self._lock:
            if key in self._entries:
                self._entries = self._entries.delete(key)
                self._global_version += 1

    def get_global_version(self) -> int:
        with self._lock:
            return self._global_version

    def snapshot_versions(self) -> dict:
        with self._lock:
            return {dep_key: reg.version for dep_key, reg in self._entries.items()}

    def all_keys(self) -> list:
        return [dep_key for dep_key, _ in self._entries.items()] + [
            dep_key for dep_key, _ in self._aliases.items()
        ]


__all__ = [
    'Scope',
    'Registration',
    'Registry',
]
