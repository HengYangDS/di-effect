"""Async registry ops for injector composition.

Responsibility: Own registry and graph mutations for async injector registration.
Usage: Used by AsyncInjector to register, alias, and track dependencies.
Boundary: No resolution or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional

import di_effect_core.keys.core as keys
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.injector.resolve_ops.factory import build_ctor_factory_async
from di_effect_core.injector.resolve_ops.factory import build_provider_factory_async
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncRegistryOps',
]

# ============================================================================
# Public API
# ============================================================================


class AsyncRegistryOps:
    """Registry and graph mutation helpers bound to an async injector context."""

    def __init__(self, ctx: AsyncInjectorContext) -> None:
        """Initialize registry operations.

        Args:
            ctx (AsyncInjectorContext): Async injector context.
        """
        self._ctx = ctx

    def add_dependency(
        self,
        dependent: keys.DepKey,
        dependency: keys.DepKey,
        *,
        lazy: bool = False,
    ) -> None:
        """Record a dependency edge between two keys.

        Args:
            dependent (keys.DepKey): Dependent key.
            dependency (keys.DepKey): Dependency key.
            lazy (bool): Whether the dependency is lazy.
        """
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
        dep_key: Optional[keys.DepKey] = None,
        factory: Optional[Callable[..., Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> Any:
        """Register a dependency or use as a class decorator.

        Args:
            dep_key (Optional[keys.DepKey]): Dependency key or type.
            factory (Optional[Callable[..., Any]]): Optional factory for name-based registration.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            Any: Registered dependency key or decorator result.

        Raises:
            TypeError: If a name-based key is provided without a factory.
            DependencyNotFoundError: If registration cannot be retrieved after insert.
        """
        if dep_key is None:

            def decorator(cls):
                return self.register(cls, scope=scope, override=override)

            return decorator

        key = normalize_dep_key(dep_key)
        dep_map: Optional[Mapping[str, Any]] = None

        if factory is None:
            if isinstance(key, keys.TypeKey):
                factory, dep_map = build_ctor_factory_async(self._ctx, key.dep_type)
            else:
                raise TypeError('factory must be provided for name-based registration')
        elif isinstance(factory, type):
            factory, dep_map = build_ctor_factory_async(self._ctx, factory)
        else:
            factory, dep_map = build_provider_factory_async(self._ctx, factory)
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

    def alias(
        self,
        alias_key: keys.DepKey,
        target_key: keys.DepKey,
        *,
        override: bool = False,
    ) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key (keys.DepKey): Alias dependency key.
            target_key (keys.DepKey): Target dependency key.
            override (bool): Whether to override existing alias.
        """
        alias_dep = normalize_dep_key(alias_key)
        target_dep = normalize_dep_key(target_key)
        self._ctx._registry.alias(alias_dep, target_dep, override=override)
        self._ctx._version = self._ctx._registry.get_global_version()
        self._ctx._scope.update_version(self._ctx._version)
