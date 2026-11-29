"""Async injector implementation for dependency resolution.

Responsibility: Provide async resolution and execution while reusing sync registry state.
Usage: Use when awaiting effect execution in async runtimes.
Boundary: Not a sync injector; sync resolution APIs are intentionally unavailable.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from typing import overload

import di_effect_core.injector.services.asyncio.resolver as async_resolver
import di_effect_core.keys.core as keys
from di_effect_core.injector.services.asyncio.executor import AsyncExecutor
from di_effect_core.injector.services.asyncio.registration import AsyncRegistryOps
from di_effect_core.injector.services.asyncio.scopes import AsyncScopes
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.manager import ScopeManager

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Mapping
    from contextlib import AbstractAsyncContextManager
    from typing import Any

    from di_effect_core.computation.core import Computation
    from di_effect_core.graph.core import DependencyGraph
    from di_effect_core.hooks.core import HookManager
    from di_effect_core.injector.config import DIConfig
    from di_effect_core.injector.protocols import AsyncInjectorContext
    from di_effect_core.injector.services.sync.executor import Executor
    from di_effect_core.registry.core import Registry
    from di_effect_core.registry.registration import ClassRegistration
    from di_effect_core.result.base import Result
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


class AsyncInjector:
    """Async injector with asyncio.gather resolution."""

    # Initialization
    def __init__(self, config: DIConfig | None = None, *, hooks: HookManager | None = None) -> None:
        """Initialize an async injector wrapper that emits to ``hooks`` like `Injector`."""
        self._sync = Injector(config=config, hooks=hooks)
        self._sync._scope = ScopeManager(
            self._sync._version,
            registry=self._sync._registry,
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
        dependent: keys.DepKeyInput,
        dependency: keys.DepKeyInput,
        *,
        lazy: bool = False,
    ) -> None:
        """Record a dependency edge between two keys."""
        self._registry_ops.add_dependency(dependent, dependency, lazy=lazy)

    @overload
    def register(
        self,
        dep_key: None = ...,
        factory: None = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> ClassRegistration:
        """Return a class-preserving registration decorator."""

    @overload
    def register[K: keys.DepKeyInput](
        self,
        dep_key: K,
        factory: Callable[..., object] | None = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> K:
        """Register a dependency directly and preserve its input identity."""

    def register(
        self,
        dep_key: keys.DepKeyInput | None = None,
        factory: Callable[..., object] | None = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> keys.DepKeyInput | ClassRegistration:
        """Register a dependency in the async injector."""
        return self._registry_ops.register(dep_key, factory, scope=scope, override=override)

    def register_cached(
        self,
        dep_key: keys.DepKeyInput,
        factory: Callable[[], object],
        *,
        cache_key: Callable[[], object] | None = None,
        override: bool = False,
    ) -> keys.DepKey:
        """Register a transient dependency with global cache reuse."""
        return self._sync.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def alias(
        self,
        alias_key: keys.DepKeyInput,
        target_key: keys.DepKeyInput,
        *,
        override: bool = False,
    ) -> None:
        """Register an alias from one key to another."""
        self._registry_ops.alias(alias_key, target_key, override=override)

    # Resolution
    async def resolve(self, dep_key: keys.DepKeyInput) -> object:
        """Resolve a dependency asynchronously."""
        return await self._async_resolver.resolve(dep_key)

    async def resolve_all(
        self,
        dep: Mapping[str, object] | MapBackend,
        overrides: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Resolve a dependency mapping asynchronously."""
        return await self._async_resolver.resolve_all(dep, overrides)

    # Execution
    async def run[E, T](
        self,
        computation: Computation[Any, E, T] | Callable[..., Result[E, T]],
        **overrides: object,
    ) -> Result[E, T]:
        """Run a computation asynchronously with dependency resolution."""
        return await self._async_executor.run(computation, overrides)

    # Scopes
    def scope(self, **bindings: object) -> AbstractAsyncContextManager[AsyncInjectorContext]:
        """Enter a request scope asynchronously."""
        return self._async_scopes.scope(**bindings)

    def session_scope(
        self, **bindings: object
    ) -> AbstractAsyncContextManager[AsyncInjectorContext]:
        """Enter a session scope asynchronously."""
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
    def plan_cache_prune(self, *, strict: bool | None = None) -> dict:
        """Prune the plan cache based on policy."""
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
    def hooks(self) -> HookManager:
        """Return the hook manager this injector emits its events to."""
        return self._sync.hooks

    @property
    def _config(self) -> DIConfig:
        return self._sync._config

    @property
    def _scope(self) -> ScopeManager:
        return self._sync._scope

    @property
    def _executor(self) -> Executor:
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
    async def _resolve_dependency(self, dep_type: object) -> object:
        """Resolve a dependency value."""
        return await self._async_resolver.resolve_dependency(dep_type)
