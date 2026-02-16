"""Injector plan operations."""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_core.compiler import ExecutionPlan
from di_effect_core.compiler import compile_execution_plan
from di_effect_core.computation import Computation
from di_effect_core.computation import _normalize_marker_mode
from di_effect_core.events import computation_event
from di_effect_core.events import plan_event
from di_effect_core.exceptions import ContractError
from di_effect_core.hooks import build_hook_context
from di_effect_core.injector import resolve_ops
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.plan_cache import _PlanCacheEntry
from di_effect_core.injector.plan_cache_ops import diagnostics
from di_effect_core.injector.plan_cache_ops import emit_plan_cache_event
from di_effect_core.injector.plan_cache_ops import plan_cache_clear
from di_effect_core.injector.plan_cache_ops import plan_cache_entries
from di_effect_core.injector.plan_cache_ops import plan_cache_prune
from di_effect_core.injector.plan_cache_ops import plan_cache_snapshot
from di_effect_core.injector.plan_cache_ops import plan_cache_stats
from di_effect_core.injector.resolution import _cache_stats
from di_effect_core.injector.resolution import _comp_key
from di_effect_core.result.core import Result
from di_effect_core.scope import current_scope_name

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_plan',
    'compile_spec',
    'comp_cache_key',
    'diagnostics',
    'emit_plan_cache_event',
    'emit_plan_event',
    'execute_plan',
    'interpret',
    'plan_cache_clear',
    'plan_cache_entries',
    'plan_cache_prune',
    'plan_cache_snapshot',
    'plan_cache_stats',
    'prepare_computation',
    'require_markers',
    'run',
    'run_computation',
    'run_plan',
    'run_with_hooks',
    'run_with_metrics',
]

# ============================================================================
# Public API
# ============================================================================


def run(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
    overrides: Mapping[str, Any],
) -> Result:
    computation = prepare_computation(injector, computation)
    comp_key = comp_cache_key(injector, computation)
    injector._call_counts[comp_key] = injector._call_counts.get(comp_key, 0) + 1
    result, _ = run_computation(injector, computation, overrides, comp_key=comp_key)
    return result


def run_with_metrics(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
    overrides: Mapping[str, Any],
) -> Tuple[Result, ResolutionMetrics]:
    computation = prepare_computation(injector, computation)
    comp_key = comp_cache_key(injector, computation)
    injector._call_counts[comp_key] = injector._call_counts.get(comp_key, 0) + 1

    dep_items = tuple(computation.dep.items())
    cache_hits, cache_misses, deps_resolved = _cache_stats(
        injector,
        dep_items,
        overrides,
    )

    entry = injector._plan_cache.get(comp_key)
    start = time.perf_counter()
    result, compilation_time_ms = run_computation(
        injector,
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


def compile_spec(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
) -> ExecutionPlan:
    computation = prepare_computation(injector, computation)
    plan, _compile_ms = compile_plan(injector, computation)
    return plan


def run_plan(
    injector: 'Injector',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
    *,
    strict: bool = True,
) -> Result:
    if strict and not plan.is_compatible(
        injector._registry,
        injector._version,
        injector._graph_version,
    ):
        report = plan.compatibility_report(
            injector._registry,
            injector._version,
            injector._graph_version,
        )
        raise ContractError('Execution plan is not compatible with this injector', **report)
    return execute_plan(injector, plan, overrides)


def interpret(
    injector: 'Injector',
    computation: Computation,
    overrides: Mapping[str, Any],
) -> Result:
    resolved_dependencies = resolve_ops.resolve_all(injector, computation.dep, overrides)
    ctx = dict(resolved_dependencies)
    ctx.update(overrides)

    return run_with_hooks(
        injector,
        computation,
        lambda: computation.effect.run(ctx),
    )


def prepare_computation(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
) -> Computation:
    if not isinstance(computation, Computation):
        computation = Computation.from_function(computation, strict=False)
    require_markers(injector, computation)
    return computation


def require_markers(injector: 'Injector', computation: Computation) -> None:
    mode = _normalize_marker_mode(injector._config.strict_markers)
    if mode == 'off':
        return
    diagnostics = None
    if injector._config.diagnostics_level == 'debug':
        diagnostics = {'graph': injector._graph.get_statistics().to_dict()}
    if mode == 'warn':
        computation.warn_markers(
            diagnostics_level=injector._config.diagnostics_level,
            diagnostics=diagnostics,
        )
        return
    computation.require_markers(
        diagnostics_level=injector._config.diagnostics_level,
        diagnostics=diagnostics,
    )


def comp_cache_key(injector: 'Injector', computation: Computation) -> object:
    return _comp_key(
        computation,
        registry_token=id(injector._registry),
        graph_token=id(injector._graph),
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )


def compile_plan(injector: 'Injector', computation: Computation) -> Tuple[ExecutionPlan, float]:
    start = time.perf_counter()
    plan = compile_execution_plan(
        computation,
        registry=injector._registry,
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )
    compile_ms = (time.perf_counter() - start) * 1000
    emit_plan_event(injector, 'di.plan.compile', plan, duration_ms=compile_ms)
    return plan, compile_ms


def execute_plan(injector: 'Injector', plan: ExecutionPlan, overrides: Mapping[str, Any]) -> Result:
    if not injector._hooks.has_listeners():
        return run_with_hooks(
            injector,
            plan.computation,
            lambda: plan.run(injector, dict(overrides)),
        )
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
    )
    start = time.perf_counter()
    try:
        result = run_with_hooks(
            injector,
            plan.computation,
            lambda: plan.run(injector, dict(overrides)),
        )
    except (
        AttributeError,
        ContractError,
        KeyError,
        LookupError,
        RuntimeError,
        TypeError,
        ValueError,
    ) as exc:
        duration_ms = (time.perf_counter() - start) * 1000
        injector._hooks.emit_event(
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
    injector._hooks.emit_event(
        plan_event(
            'di.plan.run',
            plan,
            context,
            duration_ms=duration_ms,
        )
    )
    return result


def run_computation(
    injector: 'Injector',
    computation: Computation,
    overrides: Mapping[str, Any],
    *,
    comp_key: object,
    entry: Optional['_PlanCacheEntry'] = None,
) -> Tuple[Result, float]:
    cache_entry = entry or injector._plan_cache.get(comp_key)
    if cache_entry and cache_entry.plan.is_valid(injector._registry):
        return execute_plan(injector, cache_entry.plan, overrides), cache_entry.compile_ms

    result = interpret(injector, computation, overrides)
    compilation_time_ms = 0.0

    if (
        injector._config.auto_compile
        and injector._call_counts[comp_key] >= injector._config.compile_threshold
    ):
        plan, compilation_time_ms = compile_plan(injector, computation)
        injector._plan_cache.put(
            comp_key,
            _PlanCacheEntry(
                plan=plan,
                compile_ms=compilation_time_ms,
                compiled_at=time.time(),
                last_used_at=None,
            ),
        )

    return result, compilation_time_ms


def run_with_hooks(
    injector: 'Injector',
    computation: Computation,
    runner: Callable[[], Result],
) -> Result:
    if not injector._hooks.has_listeners():
        return runner()
    hook_context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
    )
    injector._hooks.emit_event(
        computation_event(
            'di.computation.start',
            computation,
            hook_context,
        )
    )
    start = time.perf_counter()
    result = runner()
    duration_ms = (time.perf_counter() - start) * 1000
    injector._hooks.emit_event(
        computation_event(
            'di.computation.end',
            computation,
            hook_context,
            duration_ms=duration_ms,
        )
    )
    return result


def emit_plan_event(
    injector: 'Injector',
    name: str,
    plan: ExecutionPlan,
    *,
    duration_ms: Optional[float] = None,
) -> None:
    if not injector._hooks.has_listeners():
        return
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
    )
    injector._hooks.emit_event(
        plan_event(
            name,
            plan,
            context,
            duration_ms=duration_ms,
        )
    )
