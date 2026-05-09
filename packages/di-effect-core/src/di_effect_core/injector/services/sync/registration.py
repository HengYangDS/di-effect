"""Registration ops for injector composition.

Responsibility: Own registry and graph mutations so Injector stays thin.
Usage: Used by Injector to register, alias, and track dependencies.
Boundary: No resolution or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type

import di_effect_core.keys.core as keys
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.global_cache import is_missing
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.injector.resolve_ops.factory import build_ctor_factory
from di_effect_core.injector.resolve_ops.factory import build_provider_factory
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Public API
# ============================================================================


class RegistryOps:
    """Registration and graph mutation helpers bound to an injector context."""

    def __init__(self, ctx: InjectorContext) -> None:
        """Initialize registry operations."""
        self._ctx = ctx

    def add_dependency(
        self,
        dependent: keys.DepKey,
        dependency: keys.DepKey,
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
        dep_key: Optional[object] = None,
        factory: Optional[Callable[..., object]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> object:
        """Register a dependency or use as a class decorator."""
        if dep_key is None:

            def decorator(cls: Type[Any]) -> object:
                return self.register(cls, scope=scope, override=override)

            return decorator

        key = normalize_dep_key(dep_key)
        dep_map: Optional[Mapping[str, object]] = None

        if factory is None:
            if isinstance(key, keys.TypeKey):
                factory, dep_map = build_ctor_factory(self._ctx, key.dep_type)
            else:
                raise TypeError('factory must be provided for name-based registration')
        elif isinstance(factory, type):
            factory, dep_map = build_ctor_factory(self._ctx, factory)
        else:
            factory, dep_map = build_provider_factory(self._ctx, factory)

        self._ctx._registry.register(key, factory, scope=scope, override=override)
        reg = self._ctx._registry.get(key, resolve_alias=False)
        if reg is None:
            raise DependencyNotFoundError(
                key,
                [],
                self._ctx._registry.all_keys(),
                self._ctx._registry.get_global_version(),
                current_scope_name(),
            )

        self._ctx._graph = self._ctx._graph.with_registration(key, reg)
        if dep_map:
            for _, dep_type in dep_map.items():
                lazy_dep = lazy_target(dep_type)
                dep_target = lazy_dep or dep_type
                dependency_key = normalize_dep_key(dep_target)
                self._ctx._graph = self._ctx._graph.add_edge(
                    key,
                    dependency_key,
                    lazy=lazy_dep is not None,
                )

        self._ctx._version = self._ctx._registry.get_global_version()
        self._ctx._graph_version = self._ctx._graph.get_version()
        self._ctx._scope.update_version(self._ctx._version)
        return dep_key

    def register_cached(
        self,
        dep_key: keys.DepKey,
        factory: Callable[[], object],
        *,
        cache_key: Optional[Callable[[], object]] = None,
        override: bool = False,
    ) -> keys.DepKey:
        """Register a transient dependency with global cache reuse."""
        if self._ctx._global_cache is None:
            raise ContractError('Global cache is not enabled')

        key = normalize_dep_key(dep_key)
        global_cache = self._ctx._global_cache

        def cached_factory() -> object:
            custom_key = cache_key() if cache_key is not None else None
            cache_id = (
                self._ctx._registry.get_global_version(),
                self._ctx._graph.get_version(),
                Scope.TRANSIENT.value,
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
        alias_key: keys.DepKey,
        target_key: keys.DepKey,
        *,
        override: bool = False,
    ) -> None:
        """Register an alias from one key to another."""
        alias_dep = normalize_dep_key(alias_key)
        target_dep = normalize_dep_key(target_key)
        self._ctx._registry.alias(alias_dep, target_dep, override=override)
        self._ctx._version = self._ctx._registry.get_global_version()
        self._ctx._scope.update_version(self._ctx._version)

    def build_ctor_factory(
        self,
        cls: Type[Any],
    ) -> Tuple[Callable[[], object], Mapping[str, object]]:
        """Build a constructor factory for a class."""
        return build_ctor_factory(self._ctx, cls)
