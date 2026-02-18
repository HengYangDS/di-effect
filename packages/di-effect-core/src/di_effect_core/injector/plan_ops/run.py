"""Computation execution orchestration.

Responsibility: Run computations with metrics and caching support.
Usage: Use within injector execution flows.
Boundary: No registry mutation.
"""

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

from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.plan_cache.core import _PlanCacheEntry
from di_effect_core.injector.plan_ops.cache import comp_cache_key
from di_effect_core.injector.plan_ops.compile import compile_plan
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.plan_ops.execute import interpret
from di_effect_core.injector.plan_ops.markers import prepare_computation
from di_effect_core.injector.resolution import _cache_stats
from di_effect_core.result.base import Result

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run',
    'run_computation',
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


def run_computation(
    injector: 'Injector',
    computation: Computation,
    overrides: Mapping[str, Any],
    *,
    comp_key: object,
    entry: Optional[_PlanCacheEntry] = None,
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
