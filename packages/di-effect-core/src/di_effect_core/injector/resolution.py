"""Resolution helpers for injector internals.

Responsibility: Provide utilities for resolving dependencies so core resolution stays consistent.
Usage: Use inside injector resolution flow.
Boundary: No public API surface.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import contextvars
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.events.names import RESOLVE_ERROR
from di_effect_core.events.names import RESOLVE_START
from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.scopes import is_cached
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Mapping

    from di_effect_core.computation.core import Computation
    from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
    from di_effect_core.graph.core import DependencyGraph
    from di_effect_core.injector.protocols import AsyncInjectorContext
    from di_effect_core.injector.protocols import InjectorContext
    from di_effect_core.keys.core import DepKey
    from di_effect_core.registry.core import Registry
    from di_effect_core.registry.versions import RegistryVersion

# ============================================================================
# Types and Constants
# ============================================================================

_EMPTY_RESOLUTION_STACK = cast("tuple[DepKey, ...]", ())
# Resolution stack tracks dependency resolution order (tuple for order preservation)
RESOLUTION_STACK_VAR: contextvars.ContextVar[tuple[DepKey, ...]] = contextvars.ContextVar(
    "_resolution_stack",
    default=_EMPTY_RESOLUTION_STACK,
)
# Resolution set provides O(1) cycle detection (frozenset for fast membership testing)
RESOLUTION_SET_VAR: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    "_resolution_set", default=frozenset()
)
# Resolution max depth tracking for metrics (0 means unset)
RESOLUTION_MAX_DEPTH_VAR: contextvars.ContextVar[int] = contextvars.ContextVar(
    "_resolution_max_depth", default=0
)

# ============================================================================
# Public API
# ============================================================================


def resolution_registry(
    injector: InjectorContext | AsyncInjectorContext,
) -> Registry | RegistryVersion:
    """Select the scope-owned version without weakening explicit release refusal."""
    snapshot = injector._scope.registry_version
    return injector._registry if snapshot is None else snapshot


def check_resolution_depth(stack: tuple[DepKey, ...], key: DepKey, limit: int | None) -> None:
    """Refuse a resolve whose stack would pass the depth limit, for both resolvers."""
    depth = len(stack) + 1
    if limit is not None and depth > limit:
        raise ResolutionDepthExceededError(
            depth=depth,
            limit=limit,
            resolution_path=[key_display(item) for item in (*stack, key)],
        )


def report_unregistered(
    injector: InjectorContext | AsyncInjectorContext,
    key: DepKey,
    stack: tuple[DepKey, ...],
    error: DependencyNotFoundError,
) -> None:
    """Emit the start and the error event of a resolve whose key has no registration."""
    if not injector.hooks.has_listeners():
        return
    scope_name = current_scope_name()
    path = [key_display(item) for item in (*stack, key)]
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        cast("list[object]", path),
        scope_name,
        backend_info=injector._map_backend_info,
    )
    injector.hooks.emit_event(dependency_event(RESOLVE_START, key, scope_name, context))
    injector.hooks.emit_event(
        dependency_event(RESOLVE_ERROR, key, scope_name, context, error=error)
    )


def resolve_lazy(injector: InjectorContext, target_key: DepKey) -> object:
    """Resolve lazy with O(1) cycle detection."""
    # Use set for O(1) membership test
    resolution_set = RESOLUTION_SET_VAR.get()
    if target_key in resolution_set:
        # Get stack for error reporting
        stack = RESOLUTION_STACK_VAR.get()
        raise DependencyCycleError(
            [*list(stack), target_key],
            entrypoint=target_key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), target_key],
            lazy=True,
        )
    return injector.resolve(target_key)


def collect_unresolved_edges(graph: DependencyGraph) -> list:
    """Return unresolved dependency edges."""
    missing = []
    registry = graph._registry
    for dependent in sorted(graph._edges.keys(), key=key_id):
        edges = sorted(graph._edges[dependent], key=lambda edge: key_id(edge.dependency))
        for edge in edges:
            if edge.dependency in registry:
                continue
            missing.append(
                {
                    "dependent": key_display(dependent),
                    "dependency": key_display(edge.dependency),
                    "lazy": edge.lazy,
                }
            )
    return missing


def comp_key(
    computation: Computation,
    *,
    registry_token: int,
    graph_token: int,
    registry_version: int,
    graph_version: int,
) -> object:
    """Build comp key."""
    return (
        getattr(computation, "_fn", computation),
        getattr(computation, "effect", None),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )


def cache_stats(
    injector: InjectorContext,
    dep_items: tuple[tuple[str, object], ...],
    overrides: Mapping[str, object],
) -> tuple[int, int, int]:
    """Build cache stats."""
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
        registry = resolution_registry(injector)
        dep_key = registry.resolve_alias(dep_key)
        reg = registry.get(dep_key, resolve_alias=False)
        if is_cached(injector._scope, dep_key, reg):
            cache_hits += 1
        else:
            cache_misses += 1
    return cache_hits, cache_misses, deps_resolved
