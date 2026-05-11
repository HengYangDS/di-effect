"""Core injector for dependency resolution.

Responsibility: Resolve dependencies and execute computations so orchestration stays centralized.
Usage: Use to build and run DI graphs.
Boundary: Not async or thread-safe; use variants as needed.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import overload

import di_effect_core.injector.config as injector_config
import di_effect_core.injector.plan_cache.core as plan_cache_core
from di_effect_compat.runtime.map_backend import MapBackendSelection
from di_effect_compat.runtime.map_backend import map_backend_info_for
from di_effect_compat.runtime.map_backend import select_map_backend
from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.plan_cache.facade import PlanCacheFacade
from di_effect_core.injector.resolution_metrics import ResolutionMetrics
from di_effect_core.injector.services.sync.executor import Executor
from di_effect_core.injector.services.sync.registration import RegistryOps
from di_effect_core.injector.services.sync.resolver import Resolver
from di_effect_core.injector.services.sync.scopes import Scopes
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Public API
# ============================================================================


class Injector:
    """Resolve and execute dependency graphs (single-thread)."""

    # Initialization
    def __init__(
        self,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
        config: Optional[injector_config.DIConfig] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> None:
        """Initialize the injector and its collaborators."""
        self._config = config or injector_config.DIConfig()
        if map_backend_selection is None:
            mode = self._config.map_backend_mode or 'auto'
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
            raise ValueError('compile_cache_size must be positive')
        if (
            self._config.limits.max_resolution_depth is not None
            and self._config.limits.max_resolution_depth <= 0
        ):
            raise ValueError('max_resolution_depth must be positive or None')
        if (
            self._config.limits.max_graph_size is not None
            and self._config.limits.max_graph_size <= 0
        ):
            raise ValueError('max_graph_size must be positive or None')
        if (
            self._config.limits.max_singletons is not None
            and self._config.limits.max_singletons <= 0
        ):
            raise ValueError('max_singletons must be positive or None')
        if (
            self._config.limits.resolution_timeout_ms is not None
            and self._config.limits.resolution_timeout_ms <= 0
        ):
            raise ValueError('resolution_timeout_ms must be positive or None')
        if (
            self._config.limits.factory_timeout_ms is not None
            and self._config.limits.factory_timeout_ms <= 0
        ):
            raise ValueError('factory_timeout_ms must be positive or None')
        self._plan_cache_policy = plan_cache_core.normalize_plan_cache_policy(
            self._config.plan_cache_policy,
        )
        self._plan_cache_auto_prune = bool(self._config.plan_cache_auto_prune)
        self._plan_cache = plan_cache_core.get_plan_cache(
            maxsize=self._config.compile_cache_size,
            share=self._config.share_plan_cache,
        )
        self._plan_cache_facade = PlanCacheFacade(self)
        self._call_counts: Dict[object, int] = {}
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
    def add_dependency(self, dependent: DepKey, dependency: DepKey, *, lazy: bool = False) -> None:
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
    ) -> Callable[[type], DepKey]:
        """Return a decorator that registers the decorated class."""

    @overload
    def register(
        self,
        dep_key: DepKey,
        factory: Optional[Callable[..., object]] = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> DepKey:
        """Register a dependency directly and return its key."""

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[..., object]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> object:
        """Register a dependency or use as a class decorator.

        When called without ``dep_key`` returns a decorator that registers the
        decorated class.  When called with a ``dep_key`` performs a direct
        registration and returns the key.

        """
        return self._registry_ops.register(
            dep_key,
            factory,
            scope=scope,
            override=override,
        )

    def register_cached(
        self,
        dep_key: DepKey,
        factory: Callable[[], object],
        *,
        cache_key: Optional[Callable[[], object]] = None,
        override: bool = False,
    ) -> DepKey:
        """Register a transient dependency with global cache reuse."""
        return self._registry_ops.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def alias(self, alias_key: DepKey, target_key: DepKey, *, override: bool = False) -> None:
        """Register an alias from one key to another."""
        self._registry_ops.alias(alias_key, target_key, override=override)

    # Resolution
    def resolve(self, dep_key: DepKey) -> object:
        """Resolve a dependency by key."""
        return self._resolver.resolve(dep_key)

    def resolve_with_metrics(
        self,
        dep_key: DepKey,
    ) -> Tuple[object, ResolutionMetrics]:
        """Resolve a dependency and return resolution metrics."""
        return self._resolver.resolve_with_metrics(dep_key)

    def resolve_all(
        self,
        dep: Mapping[str, object],
        overrides: Optional[Mapping[str, object]] = None,
    ) -> Dict[str, object]:
        """Resolve a dependency mapping with optional overrides."""
        return self._resolver.resolve_all(dep, overrides)

    # Execution
    def run(
        self, computation: Union[Computation, Callable[..., object]], **overrides: object
    ) -> Result:
        """Run a computation with dependency resolution."""
        return self._executor.run(computation, overrides)

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., object]],
        **overrides: object,
    ) -> Tuple[Result, ResolutionMetrics]:
        """Run a computation and capture resolution metrics."""
        return self._executor.run_with_metrics(computation, overrides)

    # Scopes
    def scope(self, **bindings: object) -> object:
        """Enter a request scope context."""
        return self._scopes.scope(**bindings)

    def session_scope(self, **bindings: object) -> object:
        """Enter a session scope context."""
        return self._scopes.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        self._scopes.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances."""
        self._scopes.shutdown()

    # Plans
    def compile_spec(self, computation: Union[Computation, Callable[..., object]]) -> ExecutionPlan:
        """Compile a computation into an execution plan."""
        return self._executor.compile_spec(computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, object]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan."""
        return self._executor.run_plan(plan, overrides, strict=strict)

    # Plan Cache
    def plan_cache_stats(self) -> plan_cache_core.PlanCacheStats:
        """Return plan cache statistics."""
        return self._plan_cache_facade.stats()

    def plan_cache_clear(self) -> None:
        """Clear the plan cache."""
        self._plan_cache_facade.clear()

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy."""
        return self._plan_cache_facade.prune(strict=strict)

    def plan_cache_entries(self) -> List[dict]:
        """Return a list of plan cache entries."""
        return self._plan_cache_facade.entries()

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state."""
        return self._plan_cache_facade.snapshot()

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        return self._plan_cache_facade.diagnostics()
