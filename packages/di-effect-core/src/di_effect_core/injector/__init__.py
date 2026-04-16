"""Core injector for dependency resolution.

Responsibility: Resolve dependencies and execute computations so orchestration stays centralized.
Usage: Use to build and run DI graphs.
Boundary: Not async or thread-safe; use variants as needed.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union
from typing import cast
from typing import overload

import di_effect_core

# Bind the subpackage on the parent package early so Python 3.6 absolute imports
# inside injector descendants can resolve during package initialization.
cast(Any, di_effect_core).injector = sys.modules[__name__]

from di_effect_compat.map_backend import MapBackendSelection
from di_effect_compat.map_backend import map_backend_info_for
from di_effect_compat.map_backend import select_map_backend
from di_effect_core.compiler import ExecutionPlan
from di_effect_core.computation import Computation
from di_effect_core.graph import DependencyGraph
from di_effect_core.hooks import HookManager
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.plan_cache.facade import PlanCacheFacade
from di_effect_core.injector.services.executor import Executor
from di_effect_core.injector.services.registry import RegistryOps
from di_effect_core.injector.services.resolver import Resolver
from di_effect_core.injector.services.scopes import Scopes
from di_effect_core.keys import DepKey
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager

from . import config as injector_config
from . import plan_cache as plan_cache_core

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Injector',
]

# ============================================================================
# Public API
# ============================================================================


class Injector:
    """Resolve and execute dependency graphs (single-thread).

    Examples:
        >>> injector = Injector()




    Notes:
        Centralizes orchestration so call sites stay thin and consistent.

        **Service delegation model** — Injector is a thin facade that delegates
        to four focused service objects (RegistryOps, Resolver, Executor,
        Scopes).  Each service holds a back-reference to the Injector context
        so it can read shared state (registry, graph, versions).  This keeps
        each service under ~200 LOC while the Injector public surface stays
        unified.  If the number of services grows beyond four, consider
        collapsing Resolver+Executor into a single Resolution service.
    """

    # Initialization
    def __init__(
        self,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
        config: Optional[injector_config.DIConfig] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> None:
        """Initialize the injector and its collaborators.

        Args:
            registry (Optional[Registry]): Optional registry instance.
            graph (Optional[DependencyGraph]): Optional dependency graph instance.
            hooks (Optional[HookManager]): Optional hook manager instance.
            config (Optional[injector_config.DIConfig]): Optional DI configuration.
            map_backend_selection (Optional[MapBackendSelection]): Optional map backend selection override.

        Raises:
            ValueError: If configuration limits are invalid.
        """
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
        """Return the underlying Registry.

        Returns:
            Registry: Computed result.
        """
        return self._registry

    @property
    def dependency_graph(self) -> DependencyGraph:
        """Return the dependency graph snapshot.

        Returns:
            DependencyGraph: Computed result.
        """
        return self._graph

    # Registry and Graph
    def add_dependency(self, dependent: DepKey, dependency: DepKey, *, lazy: bool = False) -> None:
        """Record a dependency edge between two keys.

        Args:
            dependent (DepKey): Dependent key.
            dependency (DepKey): Dependency key.
            lazy (bool): Whether the dependency is lazy.
        """
        self._registry_ops.add_dependency(dependent, dependency, lazy=lazy)

    @overload
    def register(
        self,
        dep_key: None = ...,
        factory: None = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> Callable[[Type[Any]], DepKey]:
        """Return a decorator that registers the decorated class.

        Args:
            dep_key (None): Placeholder for decorator usage.
            factory (None): Placeholder for decorator usage.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            Callable[[Type[Any]], DepKey]: Decorator that registers the class.
        """

    @overload
    def register(
        self,
        dep_key: DepKey,
        factory: Optional[Callable[..., Any]] = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> DepKey:
        """Register a dependency directly and return its key.

        Args:
            dep_key (DepKey): Dependency key or type.
            factory (Optional[Callable[..., Any]]): Optional factory for name-based registration.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            DepKey: Registered dependency key.
        """

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[..., Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> Any:
        """Register a dependency or use as a class decorator.

        When called without ``dep_key`` returns a decorator that registers the
        decorated class.  When called with a ``dep_key`` performs a direct
        registration and returns the key.

        Args:
            dep_key (Optional[DepKey]): Dependency key or type.
            factory (Optional[Callable[..., Any]]): Optional factory for name-based registration.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            Any: Computed result.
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
        factory: Callable[[], Any],
        *,
        cache_key: Optional[Callable[[], Any]] = None,
        override: bool = False,
    ) -> DepKey:
        """Register a transient dependency with global cache reuse.

        Args:
            dep_key (DepKey): Dependency key to register.
            factory (Callable[[], Any]): Factory callable for creating instances.
            cache_key (Optional[Callable[[], Any]]): Optional callable to add to the cache key.
            override (bool): Whether to override existing registration.

        Returns:
            DepKey: Normalized dependency key.
        """
        return self._registry_ops.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def alias(self, alias_key: DepKey, target_key: DepKey, *, override: bool = False) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key (DepKey): Alias dependency key.
            target_key (DepKey): Target dependency key.
            override (bool): Whether to override existing alias.
        """
        self._registry_ops.alias(alias_key, target_key, override=override)

    # Resolution
    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a dependency by key.

        Args:
            dep_key (DepKey): Dependency key to resolve.

        Returns:
            Any: Resolved dependency instance.
        """
        return self._resolver.resolve(dep_key)

    def resolve_with_metrics(
        self,
        dep_key: DepKey,
    ) -> Tuple[Any, injector_config.ResolutionMetrics]:
        """Resolve a dependency and return resolution metrics.

        Args:
            dep_key (DepKey): Dependency key to resolve.

        Returns:
            Tuple[Any, injector_config.ResolutionMetrics]: Tuple of (instance, ResolutionMetrics).
        """
        return self._resolver.resolve_with_metrics(dep_key)

    def resolve_all(
        self,
        dep: Mapping[str, Any],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping with optional overrides.

        Args:
            dep (Mapping[str, Any]): Mapping of dependency names to types.
            overrides (Optional[Mapping[str, Any]]): Optional pre-resolved values.

        Returns:
            Dict[str, Any]: Dictionary of resolved dependency values.
        """
        return self._resolver.resolve_all(dep, overrides)

    # Execution
    def run(self, computation: Union[Computation, Callable[..., Any]], **overrides: Any) -> Result:
        """Run a computation with dependency resolution.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to execute.
            **overrides (Any): Dependency overrides.

        Returns:
            Result: Result produced by the computation.
        """
        return self._executor.run(computation, overrides)

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Tuple[Result, injector_config.ResolutionMetrics]:
        """Run a computation and capture resolution metrics.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to execute.
            **overrides (Any): Dependency overrides.

        Returns:
            Tuple[Result, injector_config.ResolutionMetrics]: Tuple of (Result, ResolutionMetrics).
        """
        return self._executor.run_with_metrics(computation, overrides)

    # Scopes
    def scope(self, **bindings: Any) -> Any:
        """Enter a request scope context.

        Args:
            **bindings (Any): Dependency bindings for the scope.

        Returns:
            Any: Computed result.
        """
        return self._scopes.scope(**bindings)

    def session_scope(self, **bindings: Any) -> Any:
        """Enter a session scope context.

        Args:
            **bindings (Any): Dependency bindings for the scope.

        Returns:
            Any: Computed result.
        """
        return self._scopes.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        self._scopes.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances."""
        self._scopes.shutdown()

    # Plans
    def compile_spec(self, computation: Union[Computation, Callable[..., Any]]) -> ExecutionPlan:
        """Compile a computation into an execution plan.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to compile.

        Returns:
            ExecutionPlan: ExecutionPlan instance.
        """
        return self._executor.compile_spec(computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, Any]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan.

        Args:
            plan (ExecutionPlan): Execution plan to run.
            overrides (Optional[Mapping[str, Any]]): Optional dependency overrides.
            strict (bool): Whether to enforce dependency snapshot checks.

        Returns:
            Result: Result from plan execution.
        """
        return self._executor.run_plan(plan, overrides, strict=strict)

    # Plan Cache
    def plan_cache_stats(self) -> plan_cache_core.PlanCacheStats:
        """Return plan cache statistics.

        Returns:
            plan_cache_core.PlanCacheStats: Computed result.
        """
        return self._plan_cache_facade.stats()

    def plan_cache_clear(self) -> None:
        """Clear the plan cache."""
        self._plan_cache_facade.clear()

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict (Optional[bool]): Optional override for strict pruning behavior.

        Returns:
            dict: Dictionary describing removed and remaining entries.
        """
        return self._plan_cache_facade.prune(strict=strict)

    def plan_cache_entries(self) -> List[dict]:
        """Return a list of plan cache entries.

        Returns:
            List[dict]: Computed result.
        """
        return self._plan_cache_facade.entries()

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state.

        Returns:
            dict: Computed result.
        """
        return self._plan_cache_facade.snapshot()

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging.

        Returns:
            dict: Computed result.
        """
        return self._plan_cache_facade.diagnostics()
