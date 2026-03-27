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

import di_effect_core.injector.services.async_resolver as async_resolver  # noqa: PLR0402
import di_effect_core.keys.core as keys
from di_effect_compat.map_backend import MapBackend
from di_effect_core.computation.core import Computation
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.injector.services.async_executor import AsyncExecutor
from di_effect_core.injector.services.async_registry import AsyncRegistryOps
from di_effect_core.injector.services.async_scopes import AsyncScopes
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
        """Initialize an async injector wrapper.

        Args:
            config (Optional[DIConfig]): Optional DI configuration override.
        """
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
        self._registry_ops = AsyncRegistryOps(self)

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
            dependent (keys.DepKey): Dependent key.
            dependency (keys.DepKey): Dependency key.
            lazy (bool): Whether the dependency is lazy.
        """
        self._registry_ops.add_dependency(dependent, dependency, lazy=lazy)

    def register(
        self,
        dep_key: Optional[keys.DepKey] = None,
        factory: Optional[Any] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> Any:
        """Register a dependency in the async injector.

        Args:
            dep_key (Optional[keys.DepKey]): Dependency key or type.
            factory (Optional[Any]): Factory callable for name-based registration.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            Any: Registration instance.
        """
        return self._registry_ops.register(dep_key, factory, scope=scope, override=override)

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
            dep_key (keys.DepKey): Dependency key to register.
            factory (Callable[[], Any]): Factory callable for creating instances.
            cache_key (Optional[Callable[[], Any]]): Optional callable to add to the cache key.
            override (bool): Whether to override existing registration.

        Returns:
            keys.DepKey: Normalized dependency key.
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
            alias_key (keys.DepKey): Alias dependency key.
            target_key (keys.DepKey): Target dependency key.
            override (bool): Whether to override existing alias.
        """
        self._registry_ops.alias(alias_key, target_key, override=override)

    # Resolution
    async def resolve(self, dep_key: keys.DepKey) -> Any:
        """Resolve a dependency asynchronously.

        Args:
            dep_key (keys.DepKey): Dependency key or type to resolve.

        Returns:
            Any: Resolved dependency instance.
        """
        return await self._async_resolver.resolve(dep_key)

    async def resolve_all(
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping asynchronously.

        Args:
            dep (Union[Mapping[str, Any], MapBackend[str, Any]]): Mapping of dependency names
                to types.
            overrides (Optional[Mapping[str, Any]]): Optional pre-resolved values.

        Returns:
            Dict[str, Any]: Dictionary of resolved dependency values.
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
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to
                execute.
            **overrides (Any): Dependency overrides for the computation.

        Returns:
            Result: Result produced by the computation.
        """
        return await self._async_executor.run(computation, overrides)

    # Scopes
    def scope(self, **bindings: Any) -> Any:
        """Enter a request scope asynchronously.

        Args:
            **bindings (Any): Dependency bindings for the scope.

        Returns:
            Any: Async scope context manager bound to the scope.
        """
        return self._async_scopes.scope(**bindings)

    def session_scope(self, **bindings: Any) -> Any:
        """Enter a session scope asynchronously.

        Args:
            **bindings (Any): Dependency bindings for the scope.

        Returns:
            Any: Async scope context manager bound to the scope.
        """
        return self._async_scopes.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        self._sync.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances.

        This delegates to the synchronous injector shutdown.
        """
        self._sync.shutdown()

    # Plan Cache
    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict (Optional[bool]): Optional override for strict pruning behavior.

        Returns:
            dict: Dictionary describing removed and remaining entries.
        """
        return self._sync.plan_cache_prune(strict=strict)

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state.

        Returns:
            dict: Snapshot of plan cache state.
        """
        return self._sync.plan_cache_snapshot()

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging.

        Returns:
            dict: Diagnostic snapshot for debugging.
        """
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
        """Resolve a dependency value.

        Args:
            dep_type (Any): Dependency type or key to resolve.

        Returns:
            Any: Resolved dependency value.
        """
        return await self._async_resolver.resolve_dependency(dep_type)


# ============================================================================
# Module State
# ============================================================================

_async_resolution_stack = async_resolver._async_resolution_stack
_async_resolution_set = async_resolver._async_resolution_set
_resolve_lazy_async = async_resolver._resolve_lazy_async
