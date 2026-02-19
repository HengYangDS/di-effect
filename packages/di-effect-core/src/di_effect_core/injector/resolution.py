"""Resolution helpers for injector internals.

Responsibility: Provide utilities for resolving dependencies so core resolution stays consistent.
Usage: Use inside injector resolution flow.
Boundary: No public API surface.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Tuple

from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name
from di_effect_core.typing.utils import get_type_hints_cached

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'typing_get_type_hints',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.computation.core import Computation
    from di_effect_core.injector.core import Injector

# ============================================================================
# Public API
# ============================================================================


def typing_get_type_hints(target: Callable[..., Any]) -> Dict[str, Any]:
    """Return cached type hints for a callable to avoid repeated resolution.

    Args:
        target: Callable whose annotations should be resolved.
    Returns:
        Dict of resolved type hints.
    Examples:
        >>> hints = typing_get_type_hints(func)
    """
    return get_type_hints_cached(target)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_lazy(injector: 'Injector', target_key: DepKey) -> Any:
    """Resolve lazy."""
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
    """Internal helper for collect unresolved edges."""
    missing = []
    registry = graph._registry
    for dependent in sorted(graph._edges.keys(), key=key_id):
        edges = sorted(graph._edges[dependent], key=lambda edge: key_id(edge.dependency))
        for edge in edges:
            if edge.dependency in registry:
                continue
            missing.append(
                {
                    'dependent': key_display(dependent),
                    'dependency': key_display(edge.dependency),
                    'lazy': edge.lazy,
                }
            )
    return missing


def _comp_key(
    computation: 'Computation',
    *,
    registry_token: int,
    graph_token: int,
    registry_version: int,
    graph_version: int,
) -> object:
    """Internal helper for comp key."""
    return (
        getattr(computation, '_fn', computation),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )


def _cache_stats(
    injector: 'Injector',
    dep_items: Tuple[Tuple[str, Any], ...],
    overrides: Mapping[str, Any],
) -> Tuple[int, int, int]:
    """Internal helper for cache stats."""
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


# ============================================================================
# Module State
# ============================================================================

_resolution_stack: contextvars.ContextVar[Tuple[DepKey, ...]] = contextvars.ContextVar(
    '_resolution_stack', default=()
)
