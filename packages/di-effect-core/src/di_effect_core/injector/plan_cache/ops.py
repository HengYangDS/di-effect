"""Plan cache operations for injector.

Responsibility: Provide operations to inspect and manage plan cache so cache state stays observable.
Usage: Use in cache maintenance or diagnostics.
Boundary: No plan compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import List
from typing import Optional

from di_effect_core.events.labels import comp_label
from di_effect_core.events.payloads import plan_cache_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.plan_cache.core import PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION
from di_effect_core.injector.plan_cache.core import PlanCacheStats
from di_effect_core.injector.plan_cache.core import _PlanCacheEntry
from di_effect_core.injector.resolution import _collect_unresolved_edges
from di_effect_core.keys.identity import key_display
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'diagnostics',
    'emit_plan_cache_event',
    'plan_cache_clear',
    'plan_cache_entries',
    'plan_cache_prune',
    'plan_cache_snapshot',
    'plan_cache_stats',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def plan_cache_stats(injector: 'InjectorContext') -> PlanCacheStats:
    """Return plan cache statistics.

    Args:
        injector (InjectorContext): Injector providing the plan cache.

    Returns:
        PlanCacheStats: PlanCacheStats snapshot of cache metrics.

    Examples:
        >>> stats = plan_cache_stats(injector)
    """
    return injector._plan_cache.stats()


def plan_cache_clear(injector: 'InjectorContext') -> None:
    """Clear all cached plans.

    Args:
        injector (InjectorContext): Injector providing the plan cache.

    Examples:
        >>> plan_cache_clear(injector)
    """
    injector._plan_cache.clear()


def plan_cache_prune(injector: 'InjectorContext', *, strict: Optional[bool] = None) -> dict:
    """Prune cached plans that fail the current policy.

    Args:
        injector (InjectorContext): Injector providing the plan cache.
        strict (Optional[bool]): Override strictness for compatibility checks.

    Returns:
        dict: Dict describing pruned entries and reasons.

    Examples:
        >>> report = plan_cache_prune(injector, strict=True)
    """
    return _plan_cache_prune(injector, strict=strict, reason='manual')


def plan_cache_entries(injector: 'InjectorContext') -> List[dict]:
    """Return detailed cache entry diagnostics.

    Args:
        injector (InjectorContext): Injector providing the plan cache.

    Returns:
        List[dict]: List of dicts describing cached plans.

    Examples:
        >>> entries = plan_cache_entries(injector)
    """
    entries = injector._plan_cache.entries()
    payload: List[dict] = []
    for entry in entries:
        plan = entry.plan
        report = plan.compatibility_report(
            injector._registry,
            injector._version,
            injector._graph_version,
        )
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


def plan_cache_snapshot(injector: 'InjectorContext') -> dict:
    """Return a snapshot of plan cache state.

    Args:
        injector (InjectorContext): Injector providing the plan cache.

    Returns:
        dict: Dict containing cache policy, stats, and entries.

    Examples:
        >>> snapshot = plan_cache_snapshot(injector)
    """
    pruned = None
    if injector._plan_cache_auto_prune:
        pruned = _plan_cache_prune(injector, strict=None, reason='auto')
    payload = {
        'schema_version': PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION,
        'policy': injector._plan_cache_policy,
        'auto_prune': injector._plan_cache_auto_prune,
        'plan_cache': plan_cache_stats(injector).to_dict(),
        'plans': plan_cache_entries(injector),
    }
    if pruned is not None:
        payload['pruned'] = pruned
    return payload


def diagnostics(injector: 'InjectorContext') -> dict:
    """Return a diagnostic snapshot for debugging.

    Args:
        injector (InjectorContext): Injector providing registry, graph, and cache state.

    Returns:
        dict: Dict payload suitable for diagnostics reporting.

    Examples:
        >>> payload = diagnostics(injector)
    """
    plan_stats = plan_cache_stats(injector).to_dict()
    graph_stats = injector._graph.get_statistics().to_dict()
    edge_stats = injector._graph.edge_counts()
    registered = sorted((key_display(key) for key in injector._registry.all_keys()))
    unresolved = _collect_unresolved_edges(injector._graph)
    payload = {
        'registry_version': injector._version,
        'graph_version': injector._graph_version,
        'config': injector._config.to_dict(),
        'plan_cache': plan_stats,
        'graph': graph_stats,
        'graph_edges': edge_stats,
        'registered': registered,
        'unresolved_edges': unresolved,
    }
    if injector._config.diagnostics_level == 'debug':
        payload['plan_cache_entries'] = plan_cache_entries(injector)
    return payload


def emit_plan_cache_event(
    injector: 'InjectorContext',
    name: str,
    *,
    removed: int,
    remaining: int,
    mode: str,
    plan_ids: List[str],
    reason: str,
) -> None:
    """Emit a plan cache event via hooks.

    Args:
        injector (InjectorContext): Injector providing hooks and versions.
        name (str): Event name to emit.
        removed (int): Number of removed entries.
        remaining (int): Number of remaining entries.
        mode (str): Prune mode used.
        plan_ids (List[str]): Identifiers of affected plans.
        reason (str): Reason for the event emission.

    Examples:
        >>> emit_plan_cache_event(
        ...     injector,
        ...     'di.plan.cache.prune',
        ...     removed=1,
        ...     remaining=3,
        ...     mode='valid',
        ...     plan_ids=[],
        ...     reason='manual',
        ... )
    """
    if not injector._hooks.has_listeners():
        return
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector._hooks.emit_event(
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


# ============================================================================
# Private Helpers
# ============================================================================


def _plan_cache_prune(
    injector: 'InjectorContext',
    *,
    strict: Optional[bool],
    reason: str,
) -> dict:
    """Return plan cache prune.

    Args:
        injector (InjectorContext): Input injector.
        strict (Optional[bool]): Input strict.
        reason (str): Input reason.

    Returns:
        dict: Computed result.
    """
    if strict is None:
        strict = injector._plan_cache_policy == 'compatible'

    def should_prune(entry: _PlanCacheEntry) -> bool:
        """Return True when entry violates the current cache policy.

        Args:
            entry (_PlanCacheEntry): Cache entry to evaluate.

        Returns:
            bool: True when the entry should be pruned.
        """
        if strict:
            return not entry.plan.is_compatible(
                injector._registry,
                injector._version,
                injector._graph_version,
            )
        return not entry.plan.is_valid(injector._registry)

    removed = injector._plan_cache.prune(should_prune)
    mode = 'compatible' if strict else 'valid'
    remaining = injector._plan_cache.stats().size
    plan_ids = [entry.plan.plan_id for entry in removed]
    payload = {
        'removed': len(removed),
        'remaining': remaining,
        'mode': mode,
        'plan_ids': plan_ids,
    }
    if removed:
        emit_plan_cache_event(
            injector,
            'di.plan.prune',
            removed=len(removed),
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )
    return payload
