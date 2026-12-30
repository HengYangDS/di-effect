"""Registration ops for injector composition.

Responsibility: Own registry and graph mutations so Injector stays thin.
Usage: Used by Injector to register, alias, and track dependencies.
Boundary: No resolution or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from typing import Any

from attrs import frozen

import di_effect_core.keys.core as keys
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.global_cache import is_missing
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.injector.resolve_ops.factory import build_ctor_factory
from di_effect_core.injector.resolve_ops.factory import build_provider_factory
from di_effect_core.injector.resolve_ops.factory import teardown_form
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.registration import ClassRegistration
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryOps:
    """Registration and graph mutation helpers bound to an injector context."""

    _ctx: InjectorContext

    def add_dependency(
        self,
        dependent: keys.DepKeyInput,
        dependency: keys.DepKeyInput,
        *,
        lazy: bool = False,
    ) -> None:
        """Record a dependency edge between two keys."""
        dependent_key = normalize_dep_key(dependent)
        dependency_key = normalize_dep_key(dependency)
        self._ctx._graph = self._ctx._graph.add_edge(
            dependent_key,
            dependency_key,
            lazy=lazy,
        )
        self._ctx._graph_version = self._ctx._graph.get_version()

    def register(
        self,
        dep_key: keys.DepKeyInput | None = None,
        factory: Callable[..., object] | None = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> keys.DepKeyInput | ClassRegistration:
        """Register a dependency or use as a class decorator."""
        if dep_key is None:

            def decorator[T](cls: type[T]) -> type[T]:
                self.register(cls, scope=scope, override=override)
                return cls

            return decorator

        with self._ctx._scope.version_transition():
            key = normalize_dep_key(dep_key)
            dep_map: Mapping[str, object] | None = None

            if factory is None:
                if isinstance(key, keys.TypeKey):
                    factory, dep_map = build_ctor_factory(self._ctx, key.dep_type)
                else:
                    raise TypeError("factory must be provided for name-based registration")
            elif isinstance(factory, type):
                factory, dep_map = build_ctor_factory(self._ctx, factory)
            else:
                factory, dep_map = build_provider_factory(self._ctx, factory, scope=scope)

            self._commit_registration(key, factory, scope, override, dep_map)
            return dep_key

    def _commit_registration(
        self,
        key: keys.DepKey,
        factory: Callable[..., object],
        scope: Scope,
        override: bool,
        dep_map: Mapping[str, object] | None,
    ) -> None:
        """Register the key and its graph edges, restoring the registry when that fails."""
        previous = self._ctx._registry.get(key, resolve_alias=False)
        self._ctx._registry.register(key, factory, scope=scope, override=override)
        try:
            reg = self._ctx._registry.get(key, resolve_alias=False)
            if reg is None:
                raise DependencyNotFoundError(
                    key,
                    [],
                    self._ctx._registry.all_keys(),
                    self._ctx._registry.get_global_version(),
                    current_scope_name(),
                )

            graph = self._ctx._graph.with_registration(key, reg)
            if dep_map:
                for dep_type in dep_map.values():
                    lazy_dep = lazy_target(dep_type)
                    dep_target = lazy_dep or dep_type
                    dependency_key = normalize_dep_key(dep_target)
                    graph = graph.add_edge(
                        key,
                        dependency_key,
                        lazy=lazy_dep is not None,
                    )

            version = self._ctx._registry.get_global_version()
            self._ctx._scope.update_version(version)
        except Exception:
            if previous is None:
                self._ctx._registry.unregister(key)
            else:
                self._ctx._registry.register(
                    key, previous.factory, scope=previous.scope, override=True
                )
            raise
        self._ctx._graph = graph
        self._ctx._graph_version = graph.get_version()
        self._ctx._version = version

    def register_cached(
        self,
        dep_key: keys.DepKeyInput,
        factory: Callable[[], object],
        *,
        cache_key: Callable[[], object] | None = None,
        override: bool = False,
    ) -> keys.DepKey:
        """Register a transient dependency with global cache reuse."""
        if self._ctx._global_cache is None:
            raise ContractError("Global cache is not enabled")

        key = normalize_dep_key(dep_key)
        teardown_form(factory, Scope.TRANSIENT)
        global_cache = self._ctx._global_cache

        def cached_factory() -> object:
            custom_key = cache_key() if cache_key is not None else None
            cache_id = (
                id(self._ctx._registry),
                self._ctx._registry.get_global_version(),
                self._ctx._graph.get_version(),
                key_id(key),
                custom_key,
            )
            cached = global_cache.get(cache_id)
            if not is_missing(cached):
                return cached
            instance = factory()
            global_cache.set(cache_id, instance)
            return instance

        self.register(key, cached_factory, scope=Scope.TRANSIENT, override=override)
        return key

    def alias(
        self,
        alias_key: keys.DepKeyInput,
        target_key: keys.DepKeyInput,
        *,
        override: bool = False,
    ) -> None:
        """Register an alias from one key to another."""
        with self._ctx._scope.version_transition():
            alias_dep = normalize_dep_key(alias_key)
            target_dep = normalize_dep_key(target_key)
            self._ctx._registry.alias(alias_dep, target_dep, override=override)
            version = self._ctx._registry.get_global_version()
            self._ctx._scope.update_version(version)
            self._ctx._version = version

    def build_ctor_factory(
        self,
        cls: type[Any],
    ) -> tuple[Callable[[], object], Mapping[str, object]]:
        """Build a constructor factory for a class."""
        return build_ctor_factory(self._ctx, cls)
