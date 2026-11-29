"""Plan cache operations for injector.

Responsibility: Provide operations to inspect and manage plan cache so cache state stays observable.
Usage: Use in cache maintenance or diagnostics.
Boundary: No plan compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_core.events.labels import comp_label
from di_effect_core.events.names import PLAN_PRUNE
from di_effect_core.events.payloads import plan_cache_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.plan_cache.core import PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION
from di_effect_core.injector.plan_cache.core import PlanCacheEntry
from di_effect_core.injector.plan_cache.core import PlanCacheStats
from di_effect_core.injector.resolution import collect_unresolved_edges
from di_effect_core.injector.resolution import resolution_registry
from di_effect_core.keys.identity import key_display
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def plan_cache_stats(injector: "InjectorContext") -> PlanCacheStats:
    """Return plan cache statistics."""
    return injector._plan_cache.stats()


def plan_cache_clear(injector: "InjectorContext") -> None:
    """Clear all cached plans."""
    injector._plan_cache.clear()


def plan_cache_prune(injector: "InjectorContext", *, strict: bool | None = None) -> dict:
    """Prune cached plans that fail the current policy."""
    return plan_cache_prune_with_reason(injector, strict=strict, reason="manual")


def plan_cache_entries(injector: "InjectorContext") -> list[dict]:
    """Return detailed cache entry diagnostics."""
    entries = injector._plan_cache.entries()
    payload: list[dict] = []
    for entry in entries:
        plan = entry.plan
        report = plan.compatibility_report(
            resolution_registry(injector),
            injector._version,
            injector._graph_version,
        )
        alias_count = report.get("alias_mismatch_count", 0)
        reg_count = report.get("registration_mismatch_count", 0)
        valid = alias_count == 0 and reg_count == 0
        compatible = (
            valid
            and report.get("plan_registry_version") == report.get("current_registry_version")
            and report.get("plan_graph_version") == report.get("current_graph_version")
        )
        payload.append(
            {
                "plan_id": plan.plan_id,
                "computation": comp_label(plan.computation),
                "registry_version": plan.registry_version,
                "graph_version": plan.graph_version,
                "dependency_count": len(plan.dependencies),
                "precompiled_count": len(plan.precompiled),
                "lazy_count": len(plan.lazy),
                "dynamic_count": len(plan.dynamic),
                "compile_ms": entry.compile_ms,
                "compiled_at": entry.compiled_at,
                "last_used_at": entry.last_used_at,
                "uses": entry.uses,
                "valid": valid,
                "compatible": compatible,
                "compatibility_report": report,
            }
        )
    payload.sort(
        key=lambda item: (
            item.get("last_used_at") or item.get("compiled_at") or 0,
            item.get("compiled_at") or 0,
        ),
        reverse=True,
    )
    return payload


def plan_cache_snapshot(injector: "InjectorContext") -> dict:
    """Return a snapshot of plan cache state."""
    pruned = None
    if injector._plan_cache_auto_prune:
        pruned = plan_cache_prune_with_reason(injector, strict=None, reason="auto")
    payload = {
        "schema_version": PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION,
        "policy": injector._plan_cache_policy,
        "auto_prune": injector._plan_cache_auto_prune,
        "plan_cache": plan_cache_stats(injector).to_dict(),
        "plans": plan_cache_entries(injector),
    }
    if pruned is not None:
        payload["pruned"] = pruned
    return payload


def diagnostics(injector: "InjectorContext") -> dict:
    """Return a diagnostic snapshot for debugging."""
    plan_stats = plan_cache_stats(injector).to_dict()
    graph_stats = injector._graph.get_statistics().to_dict()
    edge_stats = injector._graph.edge_counts()
    registry = resolution_registry(injector)
    registered = sorted(key_display(key) for key in registry.all_keys())
    unresolved = collect_unresolved_edges(injector._graph)
    payload = {
        "registry_version": injector._version,
        "graph_version": injector._graph_version,
        "config": injector._config.to_dict(),
        "plan_cache": plan_stats,
        "graph": graph_stats,
        "graph_edges": edge_stats,
        "registered": registered,
        "unresolved_edges": unresolved,
    }
    if injector._config.diagnostics_level == "debug":
        payload["plan_cache_entries"] = plan_cache_entries(injector)
    return payload


def emit_plan_cache_event(
    injector: "InjectorContext",
    name: str,
    *,
    removed: int,
    remaining: int,
    mode: str,
    plan_ids: list[str],
    reason: str,
) -> None:
    """Emit a plan cache event via hooks."""
    if not injector.hooks.has_listeners():
        return
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector.hooks.emit_event(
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


def plan_cache_prune_with_reason(
    injector: "InjectorContext",
    *,
    strict: bool | None,
    reason: str,
) -> dict:
    """Return plan cache prune."""
    if strict is None:
        strict = injector._plan_cache_policy == "compatible"

    def should_prune(entry: PlanCacheEntry) -> bool:
        """Return True when entry violates the current cache policy."""
        if strict:
            return not entry.plan.is_compatible(
                resolution_registry(injector),
                injector._version,
                injector._graph_version,
            )
        return not entry.plan.is_valid(resolution_registry(injector))

    removed = injector._plan_cache.prune(should_prune)
    mode = "compatible" if strict else "valid"
    remaining = injector._plan_cache.stats().size
    plan_ids = [entry.plan.plan_id for entry in removed]
    payload = {
        "removed": len(removed),
        "remaining": remaining,
        "mode": mode,
        "plan_ids": plan_ids,
    }
    if removed:
        emit_plan_cache_event(
            injector,
            PLAN_PRUNE,
            removed=len(removed),
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )
    return payload
