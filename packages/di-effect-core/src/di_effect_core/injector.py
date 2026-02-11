"""Injector - core dependency resolver (Layer 4)."""

import contextvars
import inspect
import threading
import time
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union

from cachetools import LRUCache

import di_effect_compat.patches as attrs
from di_effect_core.compiler import ExecutionPlan
from di_effect_core.compiler import compile_execution_plan
from di_effect_core.computation import Computation
from di_effect_core.computation import _normalize_marker_mode
from di_effect_core.events import computation_event
from di_effect_core.events import dependency_event
from di_effect_core.events import event_context
from di_effect_core.events import new_scope_id
from di_effect_core.events import plan_event
from di_effect_core.events import scope_event
from di_effect_core.exceptions import ContractError
from di_effect_core.exceptions import DependencyCycleError
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.global_cache import get_global_cache
from di_effect_core.global_cache import is_missing
from di_effect_core.graph import DependencyGraph
from di_effect_core.hooks import HookManager
from di_effect_core.hooks import build_hook_context
from di_effect_core.keys import DepKey
from di_effect_core.keys import NameKey
from di_effect_core.keys import TypeKey
from di_effect_core.keys import key_display
from di_effect_core.keys import key_id
from di_effect_core.keys import normalize_dep_key
from di_effect_core.lazy import Lazy
from di_effect_core.lazy import lazy_target
from di_effect_core.lazy import make_lazy
from di_effect_core.registry import Registration
from di_effect_core.registry import Registry
from di_effect_core.registry import Scope
from di_effect_core.result.core import Result
from di_effect_core.scope import ScopeManager
from di_effect_core.scope import _build_scope_stats
from di_effect_core.scope import current_scope_name
from di_effect_core.typing_utils import get_type_hints_cached
from di_effect_core.labels import comp_label
import di_effect_core.markers as markers

_resolution_stack: contextvars.ContextVar[Tuple[DepKey, ...]] = contextvars.ContextVar(
    '_resolution_stack', default=()
)


@attrs.frozen
class DIConfig:
    """Injector configuration."""

    auto_compile: bool = True
    compile_threshold: int = 2
    compile_cache_size: int = 1000
    share_plan_cache: bool = False
    use_global_cache: bool = False
    cache_maxsize: int = 128
    cache_ttl: int = 3600
    strict_markers: Union[bool, str] = True
    diagnostics_level: str = 'summary'

    def to_dict(self) -> dict:
        return {
            'auto_compile': self.auto_compile,
            'compile_threshold': self.compile_threshold,
            'compile_cache_size': self.compile_cache_size,
            'share_plan_cache': self.share_plan_cache,
            'use_global_cache': self.use_global_cache,
            'cache_maxsize': self.cache_maxsize,
            'cache_ttl': self.cache_ttl,
            'strict_markers': self.strict_markers,
            'diagnostics_level': self.diagnostics_level,
        }


@attrs.frozen
class ResolutionMetrics:
    """Dependency resolution performance metrics."""

    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float

    def to_dict(self) -> dict:
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total) if total else 0.0
        return {
            'resolution_time_ms': self.resolution_time_ms,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'dependencies_resolved': self.dependencies_resolved,
            'compilation_time_ms': self.compilation_time_ms,
            'cache_hit_rate': hit_rate,
        }


class Injector:
    """Core injector (single-thread)."""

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
        self._plan_cache = _get_plan_cache(self._config)
        self._call_counts: Dict[object, int] = {}

    @property
    def registry(self) -> Registry:
        return self._registry

    @property
    def dependency_graph(self) -> DependencyGraph:
        return self._graph

    def add_dependency(self, dependent: DepKey, dependency: DepKey, *, lazy: bool = False) -> None:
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
        """Register a dependency or use as class decorator."""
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
        if self._global_cache is None:
            raise ContractError('Global cache is not enabled')

        key = normalize_dep_key(dep_key)

        def cached_factory() -> Any:
            custom_key = cache_key() if cache_key is not None else None
            cache_id = (
                self._registry.get_global_version(),
                self._graph.get_version(),
                Scope.TRANSIENT.value,
                key_id(key),
                custom_key,
            )
            cached = self._global_cache.get(cache_id)
            if not is_missing(cached):
                return cached
            instance = factory()
            self._global_cache.set(cache_id, instance)
            return instance

        self.register(key, cached_factory, scope=Scope.TRANSIENT, override=override)
        return key

    def alias(self, alias_key: DepKey, target_key: DepKey, *, override: bool = False) -> None:
        alias_dep = normalize_dep_key(alias_key)
        target_dep = normalize_dep_key(target_key)
        self._registry.alias(alias_dep, target_dep, override=override)
        self._version = self._registry.get_global_version()
        self._scope.update_version(self._version)

    def resolve(self, dep_key: DepKey) -> Any:
        key = normalize_dep_key(dep_key)
        key = self._registry.resolve_alias(key)
        stack = _resolution_stack.get()

        if key in stack:
            raise DependencyCycleError(
                [*list(stack), key],
                entrypoint=key,
                registry_version=self._version,
                scope=current_scope_name(),
                path=[*list(stack), key],
            )

        reg = self._registry.get(key, resolve_alias=False)
        if reg is None:
            raise DependencyNotFoundError(
                key,
                list(stack),
                self._registry.all_keys(),
                self._registry.get_global_version(),
                current_scope_name(),
            )
        return self._resolve_registered(key, reg, stack=stack)

    def resolve_with_metrics(self, dep_key: DepKey) -> Tuple[Any, ResolutionMetrics]:
        key = normalize_dep_key(dep_key)
        key = self._registry.resolve_alias(key)
        start = time.perf_counter()

        cached_before = _is_cached(self._scope, key, self._registry.get(key, resolve_alias=False))
        instance = self.resolve(key)
        cached_after = _is_cached(self._scope, key, self._registry.get(key, resolve_alias=False))

        duration_ms = (time.perf_counter() - start) * 1000
        hits = 1 if cached_before or cached_after else 0
        misses = 0 if hits else 1

        metrics = ResolutionMetrics(
            resolution_time_ms=duration_ms,
            cache_hits=hits,
            cache_misses=misses,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
        return instance, metrics

    def resolve_all(self, dep: Mapping[str, Any], overrides: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        overrides = dict(overrides or {})
        resolved = {}
        for name, dep_type in dep.items():
            if name in overrides:
                resolved[name] = overrides[name]
                continue
            resolved[name] = self._resolve_dependency(dep_type)
        resolved.update(overrides)
        return resolved

    def run(self, computation: Union[Computation, Callable[..., Any]], **overrides: Any) -> Result:
        computation = self._prepare_computation(computation)
        comp_key = self._comp_cache_key(computation)
        self._call_counts[comp_key] = self._call_counts.get(comp_key, 0) + 1
        result, _ = self._run_computation(computation, overrides, comp_key=comp_key)
        return result

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Tuple[Result, ResolutionMetrics]:
        computation = self._prepare_computation(computation)
        comp_key = self._comp_cache_key(computation)
        self._call_counts[comp_key] = self._call_counts.get(comp_key, 0) + 1

        dep_items = tuple(computation.dep.items())
        cache_hits, cache_misses, deps_resolved = _cache_stats(
            self,
            dep_items,
            overrides,
        )

        entry = self._plan_cache.get(comp_key)
        start = time.perf_counter()
        result, compilation_time_ms = self._run_computation(
            computation,
            overrides,
            comp_key=comp_key,
            entry=entry,
        )

        duration_ms = (time.perf_counter() - start) * 1000
        metrics = ResolutionMetrics(
            resolution_time_ms=duration_ms,
            cache_hits=cache_hits,
            cache_misses=cache_misses,
            dependencies_resolved=deps_resolved,
            compilation_time_ms=compilation_time_ms,
        )
        return result, metrics

    def scope(self, **bindings: Any):
        return _scope_context(self._hooks, self._version, self._graph_version, **bindings)

    def session_scope(self, **bindings: Any):
        return _session_context(self._hooks, self._version, self._graph_version, **bindings)

    def tenant_scope(self, **bindings: Any):
        return self.session_scope(**bindings)

    def clear_session(self) -> None:
        ScopeManager.clear_session()

    def shutdown(self) -> None:
        for _, instance in self._scope.iter_singletons():
            if hasattr(instance, '__pre_destroy__'):
                try:
                    instance.__pre_destroy__()  # type: ignore[attr-defined]
                except Exception as exc:
                    raise ContractError(f'pre_destroy failed: {exc}') from exc

    def _create_instance(self, _key: DepKey, reg: Registration) -> Any:
        instance = reg.factory()
        if hasattr(instance, '__post_init__'):
            try:
                instance.__post_init__()  # type: ignore[attr-defined]
            except Exception as exc:
                raise ContractError(f'post_init failed: {exc}') from exc
        return instance

    def _resolve_dependency(self, dep_type: Any) -> Any:
        lazy_dep = lazy_target(dep_type)
        if lazy_dep is not None:
            target_key = normalize_dep_key(lazy_dep)
            target_key = self._registry.resolve_alias(target_key)
            return self._make_lazy(target_key)

        if isinstance(dep_type, (TypeKey, NameKey)):
            return self.resolve(dep_type)

        if isinstance(dep_type, type):
            return self.resolve(TypeKey(dep_type))

        raise TypeError(f'Unsupported dependency type: {dep_type}')

    def _make_lazy(self, dep_key: DepKey) -> Any:
        return make_lazy(
            dep_key,
            lambda: _resolve_lazy(self, dep_key),
        )

    def _resolve_precompiled(self, key: DepKey, reg: Registration) -> Any:
        stack = _resolution_stack.get()
        if key in stack:
            raise DependencyCycleError(
                [*list(stack), key],
                entrypoint=key,
                registry_version=self._version,
                scope=current_scope_name(),
                path=[*list(stack), key],
            )
        return self._resolve_registered(key, reg, stack=stack)

    def _resolve_registered(self, key: DepKey, reg: Registration, *, stack: Tuple[DepKey, ...]) -> Any:
        token = _resolution_stack.set((*stack, key))
        try:
            if not self._hooks.has_listeners():
                return self._scope.get_instance(key, reg, lambda: self._create_instance(key, reg))

            path = [key_display(item) for item in [*list(stack), key]]
            context = build_hook_context(
                self._version,
                self._graph_version,
                path,
                reg.scope.value,
            )
            self._hooks.emit_event(
                dependency_event(
                    'di.resolve.start',
                    key,
                    reg.scope.value,
                    context,
                )
            )
            start = time.perf_counter()
            try:
                instance = self._scope.get_instance(key, reg, lambda: self._create_instance(key, reg))
            except Exception as exc:
                self._hooks.emit_event(
                    dependency_event(
                        'di.resolve.error',
                        key,
                        reg.scope.value,
                        context,
                        error=exc,
                    )
                )
                raise
            duration_ms = (time.perf_counter() - start) * 1000
            self._hooks.emit_event(
                dependency_event(
                    'di.resolve.end',
                    key,
                    reg.scope.value,
                    context,
                    duration_ms=duration_ms,
                )
            )
            return instance
        finally:
            _resolution_stack.reset(token)

    def _interpret(self, computation: Computation, **overrides: Any) -> Result:
        resolved_dependencies = self.resolve_all(computation.dep, overrides)
        ctx = dict(resolved_dependencies)
        ctx.update(overrides)

        return self._run_with_hooks(
            computation,
            lambda: computation.effect.run(ctx),
        )

    def compile_spec(self, computation: Union[Computation, Callable[..., Any]]) -> ExecutionPlan:
        """Compile a computation into an execution plan."""
        computation = self._prepare_computation(computation)
        plan, _compile_ms = self._compile_plan(computation)
        return plan

    def _compile_plan(self, computation: Computation) -> Tuple[ExecutionPlan, float]:
        start = time.perf_counter()
        plan = compile_execution_plan(
            computation,
            registry=self._registry,
            registry_version=self._version,
            graph_version=self._graph_version,
        )
        compile_ms = (time.perf_counter() - start) * 1000
        self._emit_plan_event('di.plan.compile', plan, duration_ms=compile_ms)
        return plan, compile_ms

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, Any]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan."""
        if strict and not plan.is_compatible(self._registry, self._version, self._graph_version):
            report = plan.compatibility_report(self._registry, self._version, self._graph_version)
            raise ContractError('Execution plan is not compatible with this injector', **report)
        return self._execute_plan(plan, overrides or {})

    def _execute_plan(self, plan: ExecutionPlan, overrides: Mapping[str, Any]) -> Result:
        if not self._hooks.has_listeners():
            return self._run_with_hooks(
                plan.computation,
                lambda: plan.run(self, overrides),
            )
        context = build_hook_context(
            self._version,
            self._graph_version,
            [],
            current_scope_name(),
        )
        start = time.perf_counter()
        try:
            result = self._run_with_hooks(
                plan.computation,
                lambda: plan.run(self, overrides),
            )
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            self._hooks.emit_event(
                plan_event(
                    'di.plan.run',
                    plan,
                    context,
                    duration_ms=duration_ms,
                    error=exc,
                )
            )
            raise
        duration_ms = (time.perf_counter() - start) * 1000
        self._hooks.emit_event(
            plan_event(
                'di.plan.run',
                plan,
                context,
                duration_ms=duration_ms,
            )
        )
        return result

    def _run_computation(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
        *,
        comp_key: object,
        entry: Optional['_PlanCacheEntry'] = None,
    ) -> Tuple[Result, float]:
        cache_entry = entry or self._plan_cache.get(comp_key)
        if cache_entry and cache_entry.plan.is_valid(self._registry):
            return self._execute_plan(cache_entry.plan, overrides), cache_entry.compile_ms

        result = self._interpret(computation, **overrides)
        compilation_time_ms = 0.0

        if self._config.auto_compile and self._call_counts[comp_key] >= self._config.compile_threshold:
            plan, compilation_time_ms = self._compile_plan(computation)
            self._plan_cache.put(
                comp_key,
                _PlanCacheEntry(
                    plan=plan,
                    compile_ms=compilation_time_ms,
                    compiled_at=time.time(),
                    last_used_at=None,
                ),
            )

        return result, compilation_time_ms

    def _run_with_hooks(self, computation: Computation, runner: Callable[[], Result]) -> Result:
        if not self._hooks.has_listeners():
            return runner()
        hook_context = build_hook_context(
            self._version,
            self._graph_version,
            [],
            current_scope_name(),
        )
        self._hooks.emit_event(
            computation_event(
                'di.computation.start',
                computation,
                hook_context,
            )
        )
        start = time.perf_counter()
        result = runner()
        duration_ms = (time.perf_counter() - start) * 1000
        self._hooks.emit_event(
            computation_event(
                'di.computation.end',
                computation,
                hook_context,
                duration_ms=duration_ms,
            )
        )
        return result

    def _comp_cache_key(self, computation: Computation) -> object:
        return _comp_key(
            computation,
            registry_token=id(self._registry),
            graph_token=id(self._graph),
            registry_version=self._version,
            graph_version=self._graph_version,
        )

    def plan_cache_stats(self) -> 'PlanCacheStats':
        return self._plan_cache.stats()

    def plan_cache_clear(self) -> None:
        self._plan_cache.clear()

    def plan_cache_prune(self, *, strict: bool = False) -> dict:
        def should_prune(entry: _PlanCacheEntry) -> bool:
            if strict:
                return not entry.plan.is_compatible(self._registry, self._version, self._graph_version)
            return not entry.plan.is_valid(self._registry)

        removed = self._plan_cache.prune(should_prune)
        return {
            'removed': len(removed),
            'remaining': self._plan_cache.stats().size,
            'mode': 'compatible' if strict else 'valid',
            'plan_ids': [entry.plan.plan_id for entry in removed],
        }

    def plan_cache_entries(self) -> List[dict]:
        entries = self._plan_cache.entries()
        payload: List[dict] = []
        for entry in entries:
            plan = entry.plan
            report = plan.compatibility_report(self._registry, self._version, self._graph_version)
            alias_count = report.get('alias_mismatch_count', 0)
            reg_count = report.get('registration_mismatch_count', 0)
            valid = alias_count == 0 and reg_count == 0
            compatible = (
                valid
                and report.get('plan_registry_version') == report.get('current_registry_version')
                and report.get('plan_graph_version') == report.get('current_graph_version')
            )
            payload.append(
                {
                    'plan_id': plan.plan_id,
                    'computation': comp_label(plan.computation),
                    'registry_version': plan.registry_version,
                    'graph_version': plan.graph_version,
                    'dependency_count': len(plan.dependencies),
                    'precompiled_count': len(plan.precompiled),
                    'lazy_count': len(plan.lazy),
                    'dynamic_count': len(plan.dynamic),
                    'compile_ms': entry.compile_ms,
                    'compiled_at': entry.compiled_at,
                    'last_used_at': entry.last_used_at,
                    'uses': entry.uses,
                    'valid': valid,
                    'compatible': compatible,
                    'compatibility_report': report,
                }
            )
        payload.sort(
            key=lambda item: (
                item.get('last_used_at') or item.get('compiled_at') or 0,
                item.get('compiled_at') or 0,
            ),
            reverse=True,
        )
        return payload

    def plan_cache_snapshot(self) -> dict:
        return {
            'plan_cache': self.plan_cache_stats().to_dict(),
            'plans': self.plan_cache_entries(),
        }

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        plan_stats = self.plan_cache_stats().to_dict()
        graph_stats = self._graph.get_statistics().to_dict()
        edge_stats = self._graph.edge_counts()
        registered = sorted((key_display(key) for key in self._registry.all_keys()))
        unresolved = _collect_unresolved_edges(self._graph)
        payload = {
            'registry_version': self._version,
            'graph_version': self._graph_version,
            'config': self._config.to_dict(),
            'plan_cache': plan_stats,
            'graph': graph_stats,
            'graph_edges': edge_stats,
            'registered': registered,
            'unresolved_edges': unresolved,
        }
        if self._config.diagnostics_level == 'debug':
            payload['plan_cache_entries'] = self.plan_cache_entries()
        return payload

    def _emit_plan_event(
        self,
        name: str,
        plan: ExecutionPlan,
        *,
        duration_ms: Optional[float] = None,
    ) -> None:
        if not self._hooks.has_listeners():
            return
        context = build_hook_context(
            self._version,
            self._graph_version,
            [],
            current_scope_name(),
        )
        self._hooks.emit_event(
            plan_event(
                name,
                plan,
                context,
                duration_ms=duration_ms,
            )
        )

    def _build_ctor_factory(self, cls: Type[Any]) -> Tuple[Callable[[], Any], Mapping[str, Any]]:
        init_sig = inspect.signature(cls.__init__)
        hints = get_type_hints_cached(cls.__init__)

        dep: Dict[str, Any] = {}
        for name, param in init_sig.parameters.items():
            if name in ('self', 'cls'):
                continue
            if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue
            if name not in hints:
                continue
            param_type = hints[name]
            spec = markers.parse_param_annotation(name, param_type)
            if spec.kind not in (markers.KIND_INJECT, markers.KIND_VALUE, markers.KIND_CONFIG):
                continue
            target = spec.target
            if spec.kind == markers.KIND_INJECT and spec.lazy and isinstance(target, type):
                target = Lazy[target]
            if target is None:
                continue
            dep[name] = target

        def factory() -> Any:
            resolved = {name: self._resolve_dependency(dep_type) for name, dep_type in dep.items()}
            return cls(**resolved)

        return factory, dep

    def _prepare_computation(
        self,
        computation: Union[Computation, Callable[..., Any]],
    ) -> Computation:
        if not isinstance(computation, Computation):
            computation = Computation.from_function(computation, strict=False)
        self._require_markers(computation)
        return computation

    def _require_markers(self, computation: Computation) -> None:
        mode = _normalize_marker_mode(self._config.strict_markers)
        if mode == 'off':
            return
        diagnostics = None
        if self._config.diagnostics_level == 'debug':
            diagnostics = {'graph': self._graph.get_statistics().to_dict()}
        if mode == 'warn':
            computation.warn_markers(
                diagnostics_level=self._config.diagnostics_level,
                diagnostics=diagnostics,
            )
            return
        computation.require_markers(
            diagnostics_level=self._config.diagnostics_level,
            diagnostics=diagnostics,
        )


def _resolve_lazy(injector: Injector, target_key: DepKey) -> Any:
    stack = _resolution_stack.get()
    if target_key in stack:
        raise DependencyCycleError(
            [*list(stack), target_key],
            entrypoint=target_key,
            registry_version=injector.registry.get_global_version(),
            scope=current_scope_name(),
            path=[*list(stack), target_key],
            lazy=True,
        )
    return injector.resolve(target_key)


def _collect_unresolved_edges(graph: DependencyGraph) -> list:
    missing = []
    registry = graph._registry
    for dependent in sorted(graph._edges.keys(), key=key_id):
        edges = sorted(graph._edges[dependent], key=lambda edge: key_id(edge.dependency))
        for edge in edges:
            if edge.dependency in registry:
                continue
            missing.append({
                'dependent': key_display(dependent),
                'dependency': key_display(edge.dependency),
                'lazy': edge.lazy,
            })
    return missing


def typing_get_type_hints(target: Callable[..., Any]) -> Dict[str, Any]:
    return get_type_hints_cached(target)


def _comp_key(
    computation: Computation,
    *,
    registry_token: int,
    graph_token: int,
    registry_version: int,
    graph_version: int,
) -> object:
    return (
        getattr(computation, '_fn', computation),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )


@contextmanager
def _scope_context(hooks: HookManager, registry_version: int, graph_version: int, **bindings: Any):
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='request',
        enter_scope=ScopeManager.enter_scope,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _session_context(hooks: HookManager, registry_version: int, graph_version: int, **bindings: Any):
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='session',
        enter_scope=ScopeManager.enter_session,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _scope_context_base(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    scope_name: str,
    enter_scope: Callable[..., Any],
    bindings: Mapping[str, Any],
):
    scope_id = new_scope_id()
    with event_context(scope_id=scope_id):
        context = build_hook_context(
            registry_version,
            graph_version,
            [],
            scope_name,
        )
        hooks.emit_event(
            scope_event(
                'di.scope.enter',
                scope_name,
                context,
                bindings=bindings,
            )
        )
        start = time.perf_counter()
        with enter_scope(**bindings) as scope_context:
            try:
                yield scope_context
            finally:
                stats = _build_scope_stats(scope_context, start_time=start, bindings=bindings)
                hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )


def _is_cached(scope: ScopeManager, key: DepKey, reg: Optional[Registration]) -> bool:
    if reg is None:
        return False
    if reg.scope == Scope.SINGLETON:
        return key in scope._singletons  # pylint: disable=protected-access
    if reg.scope == Scope.REQUEST:
        return scope.get_request_instance(key) is not None
    if reg.scope == Scope.SESSION:
        return scope.get_session_instance(key) is not None
    return False


@attrs.frozen
class PlanCacheStats:
    """Compiled plan cache metrics."""

    hits: int
    misses: int
    evictions: int
    size: int
    maxsize: int

    def to_dict(self) -> dict:
        return {
            'hits': self.hits,
            'misses': self.misses,
            'evictions': self.evictions,
            'size': self.size,
            'maxsize': self.maxsize,
        }


@attrs.define(slots=True)
class _PlanCacheEntry:
    plan: ExecutionPlan
    compile_ms: float
    compiled_at: float
    last_used_at: Optional[float]
    uses: int = 0


@attrs.define(slots=True)
class _PlanCache:
    maxsize: int
    _cache: LRUCache = attrs.field(init=False, repr=False)
    _lock: threading.Lock = attrs.field(factory=threading.Lock, repr=False)
    _hits: int = 0
    _misses: int = 0
    _evictions: int = 0

    def __attrs_post_init__(self) -> None:
        self._cache = LRUCache(maxsize=self.maxsize)

    def get(self, key: object) -> Optional[_PlanCacheEntry]:
        with self._lock:
            if key in self._cache:
                self._hits += 1
                entry = self._cache[key]
                entry.last_used_at = time.time()
                entry.uses += 1
                return entry
            self._misses += 1
            return None

    def put(self, key: object, entry: _PlanCacheEntry) -> None:
        with self._lock:
            if key not in self._cache and len(self._cache) >= self.maxsize:
                self._evictions += 1
            self._cache[key] = entry

    def stats(self) -> PlanCacheStats:
        with self._lock:
            return PlanCacheStats(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                size=len(self._cache),
                maxsize=self.maxsize,
            )

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
            self._evictions = 0

    def entries(self) -> List[_PlanCacheEntry]:
        with self._lock:
            return list(self._cache.values())

    def prune(self, predicate: Callable[[_PlanCacheEntry], bool]) -> List[_PlanCacheEntry]:
        with self._lock:
            removed: List[_PlanCacheEntry] = []
            for key, entry in list(self._cache.items()):
                if predicate(entry):
                    removed.append(entry)
                    del self._cache[key]
            return removed


class _PlanCacheState:
    __slots__ = ('cache', 'maxsize')

    def __init__(self) -> None:
        self.cache: Optional[_PlanCache] = None
        self.maxsize: Optional[int] = None


_PLAN_CACHE_STATE = _PlanCacheState()


def _get_plan_cache(config: DIConfig) -> _PlanCache:
    if not config.share_plan_cache:
        return _PlanCache(maxsize=config.compile_cache_size)
    if _PLAN_CACHE_STATE.cache is None:
        _PLAN_CACHE_STATE.cache = _PlanCache(maxsize=config.compile_cache_size)
        _PLAN_CACHE_STATE.maxsize = config.compile_cache_size
        return _PLAN_CACHE_STATE.cache
    if config.compile_cache_size != _PLAN_CACHE_STATE.maxsize:
        raise ContractError('Plan cache already initialized with different maxsize')
    return _PLAN_CACHE_STATE.cache


def _cache_stats(
    injector: Injector,
    dep_items: Tuple[Tuple[str, Any], ...],
    overrides: Mapping[str, Any],
) -> Tuple[int, int, int]:
    cache_hits = 0
    cache_misses = 0
    deps_resolved = 0
    for name, dep_type in dep_items:
        if name in overrides:
            continue
        deps_resolved += 1
        lazy_dep = lazy_target(dep_type)
        dep_target = lazy_dep or dep_type
        dep_key = normalize_dep_key(dep_target)
        dep_key = injector.registry.resolve_alias(dep_key)
        reg = injector.registry.get(dep_key, resolve_alias=False)
        if _is_cached(injector._scope, dep_key, reg):
            cache_hits += 1
        else:
            cache_misses += 1
    return cache_hits, cache_misses, deps_resolved


__all__ = [
    'DIConfig',
    'ResolutionMetrics',
    'Injector',
]
