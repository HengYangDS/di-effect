"""Injector - core dependency resolver (Layer 4)."""

import inspect
import time
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union

from di_effect_core.compiler import ExecutionPlan
from di_effect_core.compiler import compile_execution_plan
from di_effect_core.computation import Computation
from di_effect_core.computation import _normalize_marker_mode
from di_effect_core.events import computation_event
from di_effect_core.events import dependency_event
from di_effect_core.events import plan_cache_event
from di_effect_core.events import plan_event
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
from di_effect_core.scope import current_scope_name
from di_effect_core.typing_utils import get_type_hints_cached
from di_effect_core.labels import comp_label
import di_effect_core.markers as markers

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.plan_cache import PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION
from di_effect_core.injector.plan_cache import PlanCacheStats
from di_effect_core.injector.plan_cache import get_plan_cache
from di_effect_core.injector.plan_cache import normalize_plan_cache_policy
from di_effect_core.injector.plan_cache import _PlanCacheEntry
from di_effect_core.injector.resolution import _cache_stats
from di_effect_core.injector.resolution import _collect_unresolved_edges
from di_effect_core.injector.resolution import _comp_key
from di_effect_core.injector.resolution import _resolve_lazy
from di_effect_core.injector.resolution import _resolution_stack
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.injector.scopes import _scope_context
from di_effect_core.injector.scopes import _session_context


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
        self._plan_cache_policy = normalize_plan_cache_policy(self._config.plan_cache_policy)
        self._plan_cache_auto_prune = bool(self._config.plan_cache_auto_prune)
        self._plan_cache = get_plan_cache(
            maxsize=self._config.compile_cache_size,
            share=self._config.share_plan_cache,
        )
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

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        return self._plan_cache_prune(strict=strict, reason='manual')

    def _plan_cache_prune(self, *, strict: Optional[bool], reason: str) -> dict:
        if strict is None:
            strict = self._plan_cache_policy == 'compatible'

        def should_prune(entry: _PlanCacheEntry) -> bool:
            if strict:
                return not entry.plan.is_compatible(self._registry, self._version, self._graph_version)
            return not entry.plan.is_valid(self._registry)

        removed = self._plan_cache.prune(should_prune)
        mode = 'compatible' if strict else 'valid'
        payload = {
            'removed': len(removed),
            'remaining': self._plan_cache.stats().size,
            'mode': mode,
            'plan_ids': [entry.plan.plan_id for entry in removed],
        }
        if removed:
            self._emit_plan_cache_event(
                'di.plan.prune',
                removed=len(removed),
                remaining=payload['remaining'],
                mode=mode,
                plan_ids=payload['plan_ids'],
                reason=reason,
            )
        return payload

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
        pruned = None
        if self._plan_cache_auto_prune:
            pruned = self._plan_cache_prune(strict=None, reason='auto')
        payload = {
            'schema_version': PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION,
            'policy': self._plan_cache_policy,
            'auto_prune': self._plan_cache_auto_prune,
            'plan_cache': self.plan_cache_stats().to_dict(),
            'plans': self.plan_cache_entries(),
        }
        if pruned is not None:
            payload['pruned'] = pruned
        return payload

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
        if not self._hooks.has_listeners():
            return
        context = build_hook_context(
            self._version,
            self._graph_version,
            [],
            current_scope_name(),
        )
        self._hooks.emit_event(
            plan_cache_event(
                name,
                context,
                removed=removed,
                remaining=remaining,
                mode=mode,
                plan_ids=plan_ids,
                reason=reason,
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

__all__ = [
    'Injector',
]
