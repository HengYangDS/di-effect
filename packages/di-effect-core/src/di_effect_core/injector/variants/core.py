"""Core injector for dependency resolution.

Responsibility: Resolve dependencies and execute computations so orchestration stays centralized.
Usage: Use to build and run DI graphs.
Boundary: Not async or thread-safe; use variants as needed.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from contextlib import AbstractContextManager
from typing import Any
from typing import overload

import di_effect_core.injector.config as injector_config
import di_effect_core.injector.plan_cache.core as plan_cache_core
import di_effect_core.injector.plan_cache.ops as plan_cache_ops
from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.resolution_metrics import ResolutionMetrics
from di_effect_core.injector.services.sync.executor import Executor
from di_effect_core.injector.services.sync.registration import RegistryOps
from di_effect_core.injector.services.sync.resolver import Resolver
from di_effect_core.injector.services.sync.scopes import Scopes
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import DepKeyInput
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import ClassRegistration
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.maps.backend import MapBackendSelection
from di_effect_core.runtime.maps.backend import map_backend_info_for
from di_effect_core.runtime.maps.backend import select_map_backend
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Public API
# ============================================================================


class Injector:
    """Resolve and execute dependency graphs (single-thread)."""

    # Initialization
    def __init__(
        self,
        registry: Registry | None = None,
        graph: DependencyGraph | None = None,
        hooks: HookManager | None = None,
        config: injector_config.DIConfig | None = None,
        map_backend_selection: MapBackendSelection | None = None,
    ) -> None:
        """Initialize the injector and its collaborators."""
        self._config = config or injector_config.DIConfig()
        if map_backend_selection is None:
            mode = self._config.map_backend_mode or "auto"
            map_backend_selection = select_map_backend(mode)
        self._map_backend_selection = map_backend_selection
        self._map_backend_factory = map_backend_selection.factory
        self._map_backend_info = map_backend_info_for(map_backend_selection)
        self._registry = registry or Registry(map_backend_factory=self._map_backend_factory)
        self._graph = graph or DependencyGraph(_max_size=self._config.limits.max_graph_size)
        self._hooks = hooks or HookManager()
        self._version = self._registry.get_global_version()
        self._graph_version = self._graph.get_version()
        self._scope = ScopeManager(
            self._version,
            registry=self._registry,
            max_singletons=self._config.limits.max_singletons,
            map_backend_factory=self._map_backend_factory,
        )
        self._global_cache = None
        if self._config.use_global_cache:
            self._global_cache = get_global_cache(
                maxsize=self._config.cache_maxsize,
                ttl_s=self._config.cache_ttl,
            )
        if self._config.compile_cache_size <= 0:
            raise ValueError("compile_cache_size must be positive")
        if (
            self._config.limits.max_resolution_depth is not None
            and self._config.limits.max_resolution_depth <= 0
        ):
            raise ValueError("max_resolution_depth must be positive or None")
        if (
            self._config.limits.max_graph_size is not None
            and self._config.limits.max_graph_size <= 0
        ):
            raise ValueError("max_graph_size must be positive or None")
        if (
            self._config.limits.max_singletons is not None
            and self._config.limits.max_singletons <= 0
        ):
            raise ValueError("max_singletons must be positive or None")
        if (
            self._config.limits.resolution_timeout_ms is not None
            and self._config.limits.resolution_timeout_ms <= 0
        ):
            raise ValueError("resolution_timeout_ms must be positive or None")
        if (
            self._config.limits.factory_timeout_ms is not None
            and self._config.limits.factory_timeout_ms <= 0
        ):
            raise ValueError("factory_timeout_ms must be positive or None")
        self._plan_cache_policy = plan_cache_core.normalize_plan_cache_policy(
            self._config.plan_cache_policy,
        )
        self._plan_cache_auto_prune = bool(self._config.plan_cache_auto_prune)
        self._plan_cache = plan_cache_core.get_plan_cache(
            maxsize=self._config.compile_cache_size,
            share=self._config.share_plan_cache,
        )
        self._call_counts: dict[object, int] = {}
        self._registry_ops = RegistryOps(self)
        self._resolver = Resolver(self)
        self._executor = Executor(self)
        self._scopes = Scopes(self)

    # Accessors
    @property
    def registry(self) -> Registry:
        """Return the underlying Registry."""
        return self._registry

    @property
    def dependency_graph(self) -> DependencyGraph:
        """Return the dependency graph snapshot."""
        return self._graph

    # Registry and Graph
    def add_dependency(
        self, dependent: DepKeyInput, dependency: DepKeyInput, *, lazy: bool = False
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
        """Return a decorator that registers the decorated class."""

    @overload
    def register[K: DepKeyInput](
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
        dep_key: DepKeyInput | None = None,
        factory: Callable[..., object] | None = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> DepKeyInput | ClassRegistration:
        """Register a dependency or use as a class decorator.

        When called without ``dep_key`` returns a decorator that registers the
        decorated class.  When called with a ``dep_key`` performs a direct
        registration and returns the original input, not its normalized key.

        """
        return self._registry_ops.register(
            dep_key,
            factory,
            scope=scope,
            override=override,
        )

    def register_cached(
        self,
        dep_key: DepKeyInput,
        factory: Callable[[], object],
        *,
        cache_key: Callable[[], object] | None = None,
        override: bool = False,
    ) -> DepKey:
        """Register a transient dependency with global cache reuse."""
        return self._registry_ops.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def alias(
        self, alias_key: DepKeyInput, target_key: DepKeyInput, *, override: bool = False
    ) -> None:
        """Register an alias from one key to another."""
        self._registry_ops.alias(alias_key, target_key, override=override)

    # Resolution
    def resolve(self, dep_key: DepKeyInput) -> object:
        """Resolve a dependency by key."""
        return self._resolver.resolve(dep_key)

    def resolve_with_metrics(
        self,
        dep_key: DepKeyInput,
    ) -> tuple[object, ResolutionMetrics]:
        """Resolve a dependency and return resolution metrics."""
        return self._resolver.resolve_with_metrics(dep_key)

    def resolve_all(
        self,
        dep: Mapping[str, object],
        overrides: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Resolve a dependency mapping with optional overrides."""
        return self._resolver.resolve_all(dep, overrides)

    # Execution
    def run[E, T](
        self,
        computation: Computation[Any, E, T] | Callable[..., Result[E, T]],
        **overrides: object,
    ) -> Result[E, T]:
        """Run a computation with dependency resolution."""
        return self._executor.run(computation, overrides)

    def run_with_metrics[E, T](
        self,
        computation: Computation[Any, E, T] | Callable[..., Result[E, T]],
        **overrides: object,
    ) -> tuple[Result[E, T], ResolutionMetrics]:
        """Run a computation and capture resolution metrics."""
        return self._executor.run_with_metrics(computation, overrides)

    # Scopes
    def scope(self, **bindings: object) -> AbstractContextManager[object]:
        """Enter a request scope context."""
        return self._scopes.scope(**bindings)

    def session_scope(self, **bindings: object) -> AbstractContextManager[object]:
        """Enter a session scope context."""
        return self._scopes.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        self._scopes.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances."""
        self._scopes.shutdown()

    # Plans
    def compile_spec(self, computation: Computation | Callable[..., object]) -> ExecutionPlan:
        """Compile a computation into an execution plan."""
        return self._executor.compile_spec(computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Mapping[str, object] | None = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan."""
        return self._executor.run_plan(plan, overrides, strict=strict)

    # Plan Cache
    def plan_cache_stats(self) -> plan_cache_core.PlanCacheStats:
        """Return plan cache statistics."""
        return plan_cache_ops.plan_cache_stats(self)

    def plan_cache_clear(self) -> None:
        """Clear the plan cache."""
        plan_cache_ops.plan_cache_clear(self)

    def plan_cache_prune(self, *, strict: bool | None = None) -> dict:
        """Prune the plan cache based on policy."""
        return plan_cache_ops.plan_cache_prune(self, strict=strict)

    def plan_cache_entries(self) -> list[dict]:
        """Return a list of plan cache entries."""
        return plan_cache_ops.plan_cache_entries(self)

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state."""
        return plan_cache_ops.plan_cache_snapshot(self)

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        return plan_cache_ops.diagnostics(self)
