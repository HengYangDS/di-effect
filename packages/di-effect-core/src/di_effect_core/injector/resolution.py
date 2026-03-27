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
from typing import cast

from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import current_scope_name
from di_effect_core.typing.type_hints import get_type_hints_cached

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
    from di_effect_core.injector.protocols import InjectorContext

_EMPTY_RESOLUTION_STACK = cast(Tuple[DepKey, ...], ())

# ============================================================================
# Public API
# ============================================================================


def typing_get_type_hints(target: Callable[..., Any]) -> Dict[str, Any]:
    """Return cached type hints for a callable to avoid repeated resolution.

    Args:
        target (Callable[..., Any]): Callable whose annotations should be resolved.

    Returns:
        Dict[str, Any]: Dict of resolved type hints.

    Examples:
        >>> hints = typing_get_type_hints(func)
    """
    return cast(Dict[str, Any], get_type_hints_cached(target))


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_lazy(injector: 'InjectorContext', target_key: DepKey) -> Any:
    """Resolve lazy with O(1) cycle detection.

    Args:
        injector (InjectorContext): Input injector.
        target_key (DepKey): Input target key.

    Returns:
        Any: Computed result.

    Raises:
        DependencyCycleError: Raised when the operation fails.
    """
    # Use set for O(1) membership test
    resolution_set = _resolution_set.get()
    if target_key in resolution_set:
        # Get stack for error reporting
        stack = _resolution_stack.get()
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
    """Return collect unresolved edges.

    Args:
        graph (DependencyGraph): Input graph.

    Returns:
        list: Computed result.
    """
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
    """Build comp key.

    Args:
        computation (Computation): Input computation.
        registry_token (int): Input registry token.
        graph_token (int): Input graph token.
        registry_version (int): Input registry version.
        graph_version (int): Input graph version.

    Returns:
        object: Computed result.
    """
    return (
        getattr(computation, '_fn', computation),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )


def _cache_stats(
    injector: 'InjectorContext',
    dep_items: Tuple[Tuple[str, Any], ...],
    overrides: Mapping[str, Any],
) -> Tuple[int, int, int]:
    """Build cache stats.

    Args:
        injector (InjectorContext): Input injector.
        dep_items (Tuple[Tuple[str, Any], ...]): Input dep items.
        overrides (Mapping[str, Any]): Override values.

    Returns:
        Tuple[int, int, int]: Computed result.
    """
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

# Resolution stack tracks dependency resolution order (tuple for order preservation)
_resolution_stack: contextvars.ContextVar[Tuple[DepKey, ...]] = contextvars.ContextVar(
    '_resolution_stack',
    default=_EMPTY_RESOLUTION_STACK,
)

# Resolution set provides O(1) cycle detection (frozenset for fast membership testing)
_resolution_set: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    '_resolution_set', default=frozenset()
)

# Resolution max depth tracking for metrics (0 means unset)
_resolution_max_depth: contextvars.ContextVar[int] = contextvars.ContextVar(
    '_resolution_max_depth', default=0
)
