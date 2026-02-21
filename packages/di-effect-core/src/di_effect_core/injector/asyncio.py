"""Async injector implementation for dependency resolution.

Responsibility: Provide async resolution and execution while reusing sync registry state.
Usage: Use when awaiting effect execution in async runtimes.
Boundary: Not a sync injector; sync resolution APIs are intentionally unavailable.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

import di_effect_core.keys.core as keys
from di_effect_compat.map_backend import MapBackend
from di_effect_core.computation.core import Computation
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.injector.services import async_resolver
from di_effect_core.injector.services.async_executor import AsyncExecutor
from di_effect_core.injector.services.async_scopes import AsyncScopes
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncInjector',
]

# ============================================================================
# Public API
# ============================================================================


class AsyncInjector:
    """Async injector with asyncio.gather resolution."""

    # Initialization
    def __init__(self, config: Optional[DIConfig] = None) -> None:
        self._sync = Injector(config=config)
        self._sync._scope = ScopeManager(
            self._sync._version,
            lock=asyncio.Lock(),
            max_singletons=self._sync._config.limits.max_singletons,
            map_backend_factory=self._sync._map_backend_factory,
        )
        self._async_resolver = async_resolver.AsyncResolver(self)
        self._async_executor = AsyncExecutor(self, self._async_resolver)
        self._async_scopes = AsyncScopes(self)

    # Accessors
    @property
    def registry(self) -> Registry:
        """Return the underlying Registry."""
        return self._sync.registry

    @property
    def dependency_graph(self) -> DependencyGraph:
        """Return the dependency graph snapshot."""
        return self._sync.dependency_graph

    @property
    def _map_backend_info(self) -> dict:
        """Return map backend metadata for hook contexts."""
        return self._sync._map_backend_info

    # Registration
    def add_dependency(
        self,
        dependent: keys.DepKey,
        dependency: keys.DepKey,
        *,
        lazy: bool = False,
    ) -> None:
        """Record a dependency edge between two keys.

        Args:
            dependent: Dependent key.
            dependency: Dependency key.
            lazy: Whether the dependency is lazy.
        """
        self._sync.add_dependency(dependent, dependency, lazy=lazy)

    def register(
        self,
        dep_key: Optional[keys.DepKey] = None,
        factory: Optional[Any] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency in the async injector.

        Args:
            dep_key: Dependency key or type.
            factory: Factory callable for name-based registration.
            scope: Scope for the registration.
            override: Whether to override existing registration.
        Returns:
            Registration instance.
        Raises:
            TypeError: If a name-based key is provided without a factory.
        """
        if dep_key is not None and factory is None:
            key = normalize_dep_key(dep_key)
            if not isinstance(key, keys.TypeKey):
                raise TypeError(
                    'AsyncInjector requires an explicit factory for name-based registration'
                )
        return self._sync.register(dep_key, factory, scope=scope, override=override)

    def register_cached(
        self,
        dep_key: keys.DepKey,
        factory: Callable[[], Any],
        *,
        cache_key: Optional[Callable[[], Any]] = None,
        override: bool = False,
    ) -> keys.DepKey:
        """Register a transient dependency with global cache reuse.

        Args:
            dep_key: Dependency key to register.
            factory: Factory callable for creating instances.
            cache_key: Optional callable to add to the cache key.
            override: Whether to override existing registration.
        Returns:
            Normalized dependency key.
        """
        return self._sync.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def alias(
        self,
        alias_key: keys.DepKey,
        target_key: keys.DepKey,
        *,
        override: bool = False,
    ) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key: Alias dependency key.
            target_key: Target dependency key.
            override: Whether to override existing alias.
        """
        self._sync.alias(alias_key, target_key, override=override)

    # Resolution
    async def resolve(self, dep_key: keys.DepKey) -> Any:
        """Resolve a dependency asynchronously.

        Args:
            dep_key: Dependency key or type to resolve.
        Returns:
            Resolved dependency instance.
        Raises:
            DependencyCycleError: If a dependency cycle is detected.
            DependencyNotFoundError: If the dependency is missing.
        """
        return await self._async_resolver.resolve(dep_key)

    async def resolve_all(
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping asynchronously.

        Args:
            dep: Mapping of dependency names to types.
            overrides: Optional pre-resolved values.
        Returns:
            Dictionary of resolved dependency values.
        """
        return await self._async_resolver.resolve_all(dep, overrides)

    # Execution
    async def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Result:
        """Run a computation asynchronously with dependency resolution.

        Args:
            computation: Computation or callable to execute.
            **overrides: Dependency overrides for the computation.
        Returns:
            Result produced by the computation.
        """
        return await self._async_executor.run(computation, overrides)

    # Scopes
    def scope(self, **bindings: Any):
        """Enter a request scope asynchronously.

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        return self._async_scopes.scope(**bindings)

    def session_scope(self, **bindings: Any):
        """Enter a session scope asynchronously.

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        return self._async_scopes.session_scope(**bindings)

    def tenant_scope(self, **bindings: Any):
        """Enter a tenant scope asynchronously (alias of session scope).

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        return self._async_scopes.tenant_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        self._sync.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances.

        Raises:
            ContractError: If a pre_destroy hook fails.
        """
        self._sync.shutdown()

    # Plan Cache
    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict: Optional override for strict pruning behavior.
        Returns:
            Dictionary describing removed and remaining entries.
        """
        return self._sync.plan_cache_prune(strict=strict)

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state."""
        return self._sync.plan_cache_snapshot()

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        return self._sync.diagnostics()

    # Internal Context
    @property
    def _registry(self) -> Registry:
        return self._sync._registry

    @property
    def _graph(self) -> DependencyGraph:
        return self._sync._graph

    @_graph.setter
    def _graph(self, value: DependencyGraph) -> None:
        self._sync._graph = value

    @property
    def _hooks(self) -> HookManager:
        return self._sync._hooks

    @_hooks.setter
    def _hooks(self, value: HookManager) -> None:
        self._sync._hooks = value

    @property
    def _config(self) -> DIConfig:
        return self._sync._config

    @property
    def _scope(self) -> ScopeManager:
        return self._sync._scope

    @property
    def _executor(self) -> Any:
        return self._sync._executor

    @property
    def _version(self) -> int:
        return self._sync._version

    @_version.setter
    def _version(self, value: int) -> None:
        self._sync._version = value

    @property
    def _graph_version(self) -> int:
        return self._sync._graph_version

    @_graph_version.setter
    def _graph_version(self, value: int) -> None:
        self._sync._graph_version = value

    # Internal Helpers
    async def _resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve dependency."""
        return await self._async_resolver.resolve_dependency(dep_type)


# ============================================================================
# Module State
# ============================================================================

_async_resolution_stack = async_resolver._async_resolution_stack
_async_resolution_set = async_resolver._async_resolution_set
_resolve_lazy_async = async_resolver._resolve_lazy_async
