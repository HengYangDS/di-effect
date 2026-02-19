"""Core injector for dependency resolution.

Responsibility: Resolve dependencies and execute computations so orchestration stays centralized.
Usage: Use to build and run DI graphs.
Boundary: Not async or thread-safe; use variants as needed.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.global_cache import is_missing
from di_effect_core.injector.plan_cache.core import PlanCacheStats
from di_effect_core.injector.plan_cache.core import get_plan_cache
from di_effect_core.injector.plan_cache.core import normalize_plan_cache_policy
from di_effect_core.injector.plan_cache.ops import _plan_cache_prune
from di_effect_core.injector.plan_cache.ops import diagnostics
from di_effect_core.injector.plan_cache.ops import emit_plan_cache_event
from di_effect_core.injector.plan_cache.ops import plan_cache_clear
from di_effect_core.injector.plan_cache.ops import plan_cache_entries
from di_effect_core.injector.plan_cache.ops import plan_cache_prune
from di_effect_core.injector.plan_cache.ops import plan_cache_snapshot
from di_effect_core.injector.plan_cache.ops import plan_cache_stats
from di_effect_core.injector.plan_ops.cache import comp_cache_key
from di_effect_core.injector.plan_ops.compile import compile_plan
from di_effect_core.injector.plan_ops.compile import compile_spec
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.plan_ops.execute import interpret
from di_effect_core.injector.plan_ops.execute import run_plan
from di_effect_core.injector.plan_ops.hooks import emit_plan_event
from di_effect_core.injector.plan_ops.hooks import run_with_hooks
from di_effect_core.injector.plan_ops.markers import prepare_computation
from di_effect_core.injector.plan_ops.markers import require_markers
from di_effect_core.injector.plan_ops.run import run
from di_effect_core.injector.plan_ops.run import run_computation
from di_effect_core.injector.plan_ops.run import run_with_metrics
from di_effect_core.injector.resolve_ops.factory import build_ctor_factory
from di_effect_core.injector.resolve_ops.factory import create_instance
from di_effect_core.injector.resolve_ops.resolve import make_lazy_instance
from di_effect_core.injector.resolve_ops.resolve import resolve
from di_effect_core.injector.resolve_ops.resolve import resolve_all
from di_effect_core.injector.resolve_ops.resolve import resolve_dependency
from di_effect_core.injector.resolve_ops.resolve import resolve_precompiled
from di_effect_core.injector.resolve_ops.resolve import resolve_registered
from di_effect_core.injector.resolve_ops.resolve import resolve_with_metrics
from di_effect_core.injector.scopes import _scope_context
from di_effect_core.injector.scopes import _session_context
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Injector',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.plan_cache import _PlanCacheEntry

_PRE_DESTROY_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


class Injector:
    """Resolve and execute dependency graphs (single-thread).

    Args:
        registry: Optional registry instance (defaults to a new Registry).
        graph: Optional dependency graph (defaults to a new DependencyGraph).
        hooks: Optional hook manager (defaults to a new HookManager).
        config: Optional DIConfig instance (defaults to DIConfig()).
    Examples:
        >>> injector = Injector()
    Notes:
        Centralizes orchestration so call sites stay thin and consistent.
    """

    # Initialization
    def __init__(
        self,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
        config: Optional[DIConfig] = None,
    ) -> None:
        self._registry = registry or Registry()
        self._graph = graph or DependencyGraph()
        self._hooks = hooks or HookManager()
        self._config = config or DIConfig()
        self._version = self._registry.get_global_version()
        self._graph_version = self._graph.get_version()
        self._scope = ScopeManager(self._version)
        self._global_cache = None
        if self._config.use_global_cache:
            self._global_cache = get_global_cache(
                maxsize=self._config.cache_maxsize,
                ttl_s=self._config.cache_ttl,
            )
        if self._config.compile_cache_size <= 0:
            raise ValueError('compile_cache_size must be positive')
        self._plan_cache_policy = normalize_plan_cache_policy(self._config.plan_cache_policy)
        self._plan_cache_auto_prune = bool(self._config.plan_cache_auto_prune)
        self._plan_cache = get_plan_cache(
            maxsize=self._config.compile_cache_size,
            share=self._config.share_plan_cache,
        )
        self._call_counts: Dict[object, int] = {}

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
        """Record a dependency edge between two keys.

        Args:
            dependent: Dependent key.
            dependency: Dependency key.
            lazy: Whether the dependency is lazy.
        """
        dependent_key = normalize_dep_key(dependent)
        dependency_key = normalize_dep_key(dependency)
        self._graph = self._graph.add_edge(dependent_key, dependency_key, lazy=lazy)
        self._graph_version = self._graph.get_version()

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[[], Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency or use as a class decorator.

        Args:
            dep_key: Dependency key or type.
            factory: Optional factory for name-based registration.
            scope: Scope for the registration.
            override: Whether to override existing registration.
        Returns:
            Registered dependency key or decorator result.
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
            if isinstance(key, TypeKey):
                factory, dep_map = self._build_ctor_factory(key.dep_type)
            else:
                raise TypeError('factory must be provided for name-based registration')

        self._registry.register(key, factory, scope=scope, override=override)
        reg = self._registry.get(key, resolve_alias=False)
        if reg is None:
            raise DependencyNotFoundError(
                key,
                [],
                self._registry.all_keys(),
                self._registry.get_global_version(),
                current_scope_name(),
            )

        self._graph = self._graph.with_registration(key, reg)
        if dep_map:
            for _, dep_type in dep_map.items():
                lazy_dep = lazy_target(dep_type)
                dep_target = lazy_dep or dep_type
                dependency_key = normalize_dep_key(dep_target)
                self._graph = self._graph.add_edge(key, dependency_key, lazy=lazy_dep is not None)

        self._version = self._registry.get_global_version()
        self._graph_version = self._graph.get_version()
        self._scope.update_version(self._version)
        return dep_key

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
            dep_key: Dependency key to register.
            factory: Factory callable for creating instances.
            cache_key: Optional callable to add to the cache key.
            override: Whether to override existing registration.
        Returns:
            Normalized dependency key.
        Raises:
            ContractError: If global cache is not enabled.
        """
        if self._global_cache is None:
            raise ContractError('Global cache is not enabled')

        key = normalize_dep_key(dep_key)
        global_cache = self._global_cache

        def cached_factory() -> Any:
            custom_key = cache_key() if cache_key is not None else None
            cache_id = (
                self._registry.get_global_version(),
                self._graph.get_version(),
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

    def alias(self, alias_key: DepKey, target_key: DepKey, *, override: bool = False) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key: Alias dependency key.
            target_key: Target dependency key.
            override: Whether to override existing alias.
        """
        alias_dep = normalize_dep_key(alias_key)
        target_dep = normalize_dep_key(target_key)
        self._registry.alias(alias_dep, target_dep, override=override)
        self._version = self._registry.get_global_version()
        self._scope.update_version(self._version)

    # Resolution
    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a dependency by key.

        Args:
            dep_key: Dependency key to resolve.
        Returns:
            Resolved dependency instance.
        """
        return resolve(self, dep_key)

    def resolve_with_metrics(self, dep_key: DepKey) -> Tuple[Any, ResolutionMetrics]:
        """Resolve a dependency and return resolution metrics.

        Args:
            dep_key: Dependency key to resolve.
        Returns:
            Tuple of (instance, ResolutionMetrics).
        """
        return resolve_with_metrics(self, dep_key)

    def resolve_all(
        self,
        dep: Mapping[str, Any],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping with optional overrides.

        Args:
            dep: Mapping of dependency names to types.
            overrides: Optional pre-resolved values.
        Returns:
            Dictionary of resolved dependency values.
        """
        return resolve_all(self, dep, overrides)

    # Execution
    def run(self, computation: Union[Computation, Callable[..., Any]], **overrides: Any) -> Result:
        """Run a computation with dependency resolution.

        Args:
            computation: Computation or callable to execute.
            **overrides: Dependency overrides.
        Returns:
            Result produced by the computation.
        """
        return run(self, computation, overrides)

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Tuple[Result, ResolutionMetrics]:
        """Run a computation and capture resolution metrics.

        Args:
            computation: Computation or callable to execute.
            **overrides: Dependency overrides.
        Returns:
            Tuple of (Result, ResolutionMetrics).
        """
        return run_with_metrics(self, computation, overrides)

    # Scopes
    def scope(self, **bindings: Any):
        """Enter a request scope context.

        Args:
            **bindings: Dependency bindings for the scope.
        Returns:
            Context manager yielding an Injector bound to the scope.
        """
        return _scope_context(self._hooks, self._version, self._graph_version, **bindings)

    def session_scope(self, **bindings: Any):
        """Enter a session scope context.

        Args:
            **bindings: Dependency bindings for the scope.
        Returns:
            Context manager yielding an Injector bound to the session scope.
        """
        return _session_context(self._hooks, self._version, self._graph_version, **bindings)

    def tenant_scope(self, **bindings: Any):
        """Enter a tenant scope context (alias of session scope).

        Args:
            **bindings: Dependency bindings for the scope.
        Returns:
            Context manager yielding an Injector bound to the tenant scope.
        """
        return self.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        ScopeManager.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances.

        Raises:
            ContractError: If a pre_destroy hook fails.
        """
        for _, instance in self._scope.iter_singletons():
            if hasattr(instance, '__pre_destroy__'):
                try:
                    instance.__pre_destroy__()  # type: ignore[attr-defined]
                except _PRE_DESTROY_EXCEPTIONS as exc:
                    raise ContractError(f'pre_destroy failed: {exc}') from exc

    # Plans
    def compile_spec(self, computation: Union[Computation, Callable[..., Any]]) -> ExecutionPlan:
        """Compile a computation into an execution plan.

        Args:
            computation: Computation or callable to compile.
        Returns:
            ExecutionPlan instance.
        """
        return compile_spec(self, computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, Any]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan.

        Args:
            plan: Execution plan to run.
            overrides: Optional dependency overrides.
            strict: Whether to enforce dependency snapshot checks.
        Returns:
            Result from plan execution.
        """
        return run_plan(self, plan, overrides or {}, strict=strict)

    # Plan Cache
    def plan_cache_stats(self) -> 'PlanCacheStats':
        """Return plan cache statistics."""
        return plan_cache_stats(self)

    def plan_cache_clear(self) -> None:
        """Clear the plan cache."""
        return plan_cache_clear(self)

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict: Optional override for strict pruning behavior.
        Returns:
            Dictionary describing removed and remaining entries.
        """
        return plan_cache_prune(self, strict=strict)

    def plan_cache_entries(self) -> List[dict]:
        """Return a list of plan cache entries."""
        return plan_cache_entries(self)

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state."""
        return plan_cache_snapshot(self)

    # Diagnostics
    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        return diagnostics(self)

    # Internal Helpers
    def _create_instance(self, _key: DepKey, reg: Registration) -> Any:
        """Create instance from a registration."""
        return create_instance(self, _key, reg)

    def _resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve a dependency value."""
        return resolve_dependency(self, dep_type)

    def _make_lazy(self, dep_key: DepKey) -> Any:
        """Build a lazy dependency wrapper."""
        return make_lazy_instance(self, dep_key)

    def _resolve_precompiled(self, key: DepKey, reg: Registration) -> Any:
        """Resolve a precompiled plan."""
        return resolve_precompiled(self, key, reg)

    def _resolve_registered(
        self,
        key: DepKey,
        reg: Registration,
        *,
        stack: Tuple[DepKey, ...],
    ) -> Any:
        """Resolve a registered dependency."""
        return resolve_registered(self, key, reg, stack=stack)

    def _interpret(self, computation: Computation, **overrides: Any) -> Result:
        """Interpret a computation into a plan."""
        return interpret(self, computation, overrides)

    def _compile_plan(self, computation: Computation) -> Tuple[ExecutionPlan, float]:
        """Compile a resolution plan."""
        return compile_plan(self, computation)

    def _execute_plan(self, plan: ExecutionPlan, overrides: Mapping[str, Any]) -> Result:
        """Execute a compiled plan."""
        return execute_plan(self, plan, overrides)

    def _run_computation(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
        *,
        comp_key: object,
        entry: Optional['_PlanCacheEntry'] = None,
    ) -> Tuple[Result, float]:
        """Run a computation with resolved deps."""
        return run_computation(
            self,
            computation,
            overrides,
            comp_key=comp_key,
            entry=entry,
        )

    def _run_with_hooks(self, computation: Computation, runner: Callable[[], Result]) -> Result:
        """Run computation and emit hooks."""
        return run_with_hooks(self, computation, runner)

    def _comp_cache_key(self, computation: Computation) -> object:
        """Build computation cache key."""
        return comp_cache_key(self, computation)

    def _plan_cache_prune(self, *, strict: Optional[bool], reason: str) -> dict:
        """Prune the plan cache."""
        return _plan_cache_prune(self, strict=strict, reason=reason)

    def _emit_plan_event(
        self,
        name: str,
        plan: ExecutionPlan,
        *,
        duration_ms: Optional[float] = None,
    ) -> None:
        """Emit a plan event."""
        return emit_plan_event(self, name, plan, duration_ms=duration_ms)

    def _emit_plan_cache_event(
        self,
        name: str,
        *,
        removed: int,
        remaining: int,
        mode: str,
        plan_ids: List[str],
        reason: str,
    ) -> None:
        """Emit a plan cache event."""
        return emit_plan_cache_event(
            self,
            name,
            removed=removed,
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )

    def _build_ctor_factory(self, cls: Type[Any]) -> Tuple[Callable[[], Any], Mapping[str, Any]]:
        """Build a constructor factory."""
        return build_ctor_factory(self, cls)

    def _prepare_computation(
        self,
        computation: Union[Computation, Callable[..., Any]],
    ) -> Computation:
        """Prepare computation inputs."""
        return prepare_computation(self, computation)

    def _require_markers(self, computation: Computation) -> None:
        """Require dependency markers."""
        return require_markers(self, computation)
