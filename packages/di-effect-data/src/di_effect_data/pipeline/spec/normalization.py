"""Pipeline spec normalization and derivation.

Responsibility: Normalize steps, edges, schedules, and metadata for pipeline specs.
Usage: Use internally by pipeline builders and validators.
Boundary: Does not execute pipelines.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union
from typing import cast

import di_effect_data.pipeline.schedule as pipeline_schedule
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.computation import Computation
from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_core.result.base import Result
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import T

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec import StepSpec

# ============================================================================
# Dependency Guard
# ============================================================================

_CRONITER = optional('croniter')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Edge',
    'EdgeRef',
    'StepCallable',
    'StepLike',
    'StepRef',
]

# ============================================================================
# Types and Constants
# ============================================================================

_EDGE_PAIR_LEN = 2

Edge = Tuple[str, str]
StepCallable = Union[Callable[..., object], Computation, Effect]
StepLike = Union['StepSpec', StepCallable]
StepRef = Union[str, StepLike]
EdgeRef = Tuple[StepRef, StepRef]

# ============================================================================
# Private Helpers
# ============================================================================


def _to_tuple(value: Optional[Sequence[T]]) -> Tuple[T, ...]:
    """Convert to tuple.

    Args:
        value (Optional[Sequence[T]]): Input value.

    Returns:
        Tuple[T, ...]: Computed result.
    """
    if not value:
        return ()
    return tuple(value)


def _to_metadata(value: Optional[Mapping[str, object]]) -> PMap[str, object]:
    """Convert metadata to a persistent mapping.

    Args:
        value (Optional[Mapping[str, object]]): Metadata mapping.

    Returns:
        PMap[str, object]: Persistent metadata mapping.

    Raises:
        TypeError: Raised when metadata is not a mapping.
    """
    if value is None:
        return pmap()
    if not isinstance(value, Mapping):
        raise TypeError('metadata must be a mapping')
    return pmap(dict(value.items()))


def _to_edges(value: Sequence[Edge]) -> Tuple[Edge, ...]:
    """Convert to edges.

    Args:
        value (Sequence[Edge]): Input value.

    Returns:
        Tuple[Edge, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if not value:
        return ()
    edges = []
    for edge in value:
        pair = tuple(edge)
        if len(pair) != _EDGE_PAIR_LEN:
            raise ValueError('edges must be pairs of step names')
        edges.append(
            (
                normalize_non_empty_str(pair[0], field='edge source'),
                normalize_non_empty_str(pair[1], field='edge target'),
            )
        )
    return tuple(edges)


def _to_deps(value: Optional[Mapping[str, object]]) -> Optional[PMap[str, object]]:
    """Convert to deps.

    Args:
        value (Optional[Mapping[str, object]]): Input value.

    Returns:
        Optional[PMap[str, object]]: Computed result.
    """
    if value is None:
        return None
    return pmap(value)


def _unique_edges(edges: Tuple[Edge, ...]) -> Tuple[Edge, ...]:
    """Return unique edges.

    Args:
        edges (Tuple[Edge, ...]): Input edges.

    Returns:
        Tuple[Edge, ...]: Computed result.
    """
    seen = set()
    ordered = []
    for edge in edges:
        if edge in seen:
            continue
        seen.add(edge)
        ordered.append(edge)
    return tuple(sorted(ordered))


def _infer_edges_from_io(steps: Sequence['StepSpec']) -> Tuple[Edge, ...]:
    """Infer edges from io.

    Args:
        steps (Sequence['StepSpec']): Input steps.

    Returns:
        Tuple[Edge, ...]: Computed result.
    """
    producers = {}
    for step in steps:
        for output in step.outputs:
            producers.setdefault(output, []).append(step.name)

    edges = []
    for step in steps:
        for input_id in step.inputs:
            for upstream in producers.get(input_id, ()):
                if upstream == step.name:
                    continue
                edges.append((upstream, step.name))

    return _unique_edges(tuple(edges))


def _topological_order(step_names: Iterable[str], edges: Iterable[Edge]) -> Tuple[str, ...]:
    """Return topological order.

    Args:
        step_names (Iterable[str]): Input step names.
        edges (Iterable[Edge]): Input edges.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    node_names = set(step_names)
    edge_rows = []
    for upstream, downstream in sorted(edges):
        node_names.add(upstream)
        node_names.add(downstream)
        edge_rows.append(GraphEdge(source=upstream, relation_type='precedes', target=downstream))
    kernel = (
        GraphKernel()
        .with_nodes(GraphNode(node_id=name, kind='pipeline_step') for name in sorted(node_names))
        .with_edges(edge_rows)
    )
    return kernel.topological_sort()


def _infer_schedule_granularity(schedule: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity(
        schedule,
        croniter_optional=_CRONITER,
    )


def _infer_schedule_granularity_with_croniter(schedule: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity_with_croniter(
        schedule,
        croniter_optional=_CRONITER,
    )


def _granularity_from_seconds(seconds: float) -> Optional[str]:
    return pipeline_schedule._granularity_from_seconds(seconds)


def _infer_schedule_granularity_from_fields(value: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity_from_fields(value)


def _infer_deps(fn: StepCallable) -> PMap[str, object]:
    """Infer deps.

    Args:
        fn (StepCallable): Input fn.

    Returns:
        PMap[str, object]: Computed result.
    """
    comp = _step_computation(fn)
    return pmap(dict(comp.dep.items()))


def _normalize_deps(fn: StepCallable, deps: Optional[PMap[str, object]]) -> PMap[str, object]:
    """Normalize deps.

    Args:
        fn (StepCallable): Input fn.
        deps (Optional[PMap[str, object]]): Input deps.

    Returns:
        PMap[str, object]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if deps is None:
        return _infer_deps(fn)
    for key in deps:
        normalized = normalize_non_empty_str(key, field='deps key')
        if normalized != key:
            raise ValueError('deps keys must be normalized')
    return deps


def _step_computation(fn: StepCallable) -> Computation:
    """Return step computation.

    Args:
        fn (StepCallable): Input fn.

    Returns:
        Computation: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if isinstance(fn, Computation):
        return fn
    if isinstance(fn, Effect):
        effect_value = fn

        def _effect_run(
            ctx: Mapping[str, object],
            _effect: Effect = effect_value,
        ) -> Result:
            return _effect.run(ctx)

        return Computation(_effect_run, effect_value)
    if not callable(fn):
        raise TypeError('Step fn must be callable, Effect, or Computation')
    callable_fn: Callable[..., object] = fn
    result_fn = cast(Callable[..., Result], callable_fn)

    def _run(ctx: Mapping[str, object]) -> Result:
        value = callable_fn(**ctx)
        if is_result_instance(value):
            return cast(Result, value)
        return Result.success(value)

    return Computation(result_fn, Effect(_run))
