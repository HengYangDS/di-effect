"""PipelineSpec builder.

Responsibility: Build pipeline specs via a fluent builder.
Usage: Use to assemble PipelineSpec programmatically.
Boundary: Does not execute or schedule pipelines.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.pipeline.spec import PipelineSpec
from di_effect_data.pipeline.spec import StepSpec
from di_effect_data.pipeline.spec.normalization import _EDGE_PAIR_LEN
from di_effect_data.pipeline.spec.normalization import Edge
from di_effect_data.pipeline.spec.normalization import EdgeRef
from di_effect_data.pipeline.spec.normalization import StepLike
from di_effect_data.pipeline.spec.normalization import StepRef
from di_effect_data.pipeline.spec.normalization import _to_edges
from di_effect_data.pipeline.spec.normalization import _to_metadata
from di_effect_data.pipeline.spec.normalization import _to_tuple
from di_effect_data.pipeline.spec.normalization import _unique_edges
from di_effect_data.pipeline.steps import _apply_defaults
from di_effect_data.pipeline.steps import _fanout_edges_from_steps
from di_effect_data.pipeline.steps import _resolve_step
from di_effect_data.runtime import RunContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PipelineBuilder',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class PipelineBuilder:
    """Fluent builder for PipelineSpec."""

    name: str
    _steps: Tuple[StepSpec, ...] = attrs.field(factory=tuple)
    _edges: Tuple[Edge, ...] = attrs.field(factory=tuple)
    _run_context: Optional[RunContext] = None
    _schedule: Optional[str] = None
    _mode: str = 'batch'
    _owner: Optional[str] = None
    _tags: Tuple[str, ...] = attrs.field(factory=tuple)
    _metadata: PMap[str, object] = attrs.field(
        factory=pmap,
        converter=_to_metadata,
    )
    _default_retries: Optional[int] = None
    _default_timeout_s: Optional[int] = None

    def steps(self, *steps: StepLike) -> 'PipelineBuilder':
        """Set the pipeline steps.

        Args:
            *steps: Step specs or step-like inputs.

        Returns:
            PipelineBuilder instance.
        """
        self._steps = tuple(_resolve_step(step) for step in steps)
        return self

    def edges(self, *edges: EdgeRef) -> 'PipelineBuilder':
        """Set pipeline edges and merge any referenced steps.

        Args:
            *edges: Edge references as (upstream, downstream) pairs.

        Returns:
            PipelineBuilder instance.
        """
        normalized, steps = _normalize_edge_refs(edges)
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges(normalized)
        return self

    def run_context(self, value: RunContext) -> 'PipelineBuilder':
        """Attach a RunContext to the pipeline.

        Args:
            value: RunContext instance.

        Returns:
            PipelineBuilder instance.

        Raises:
            TypeError: When value is not a RunContext.
        """
        if not isinstance(value, RunContext):
            raise TypeError('run_context must be a RunContext')
        self._run_context = value
        return self

    def require_run_context(self) -> 'PipelineBuilder':
        """Mark the pipeline as requiring a run context.

        Returns:
            PipelineBuilder instance.
        """
        self.metadata({'run.context.required': True})
        return self

    def connect(self, upstream: StepRef, downstream: StepRef) -> 'PipelineBuilder':
        """Add a single edge between two steps.

        Args:
            upstream: Upstream step reference.
            downstream: Downstream step reference.

        Returns:
            PipelineBuilder instance.
        """
        normalized, steps = _normalize_edge_refs(((upstream, downstream),))
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges((*self._edges, *normalized))
        return self

    def fanout(self, upstream: StepRef, *downstreams: StepRef) -> 'PipelineBuilder':
        """Connect one upstream step to many downstream steps.

        Args:
            upstream: Upstream step reference.
            *downstreams: Downstream step references.

        Returns:
            PipelineBuilder instance.

        Raises:
            ValueError: When no downstream steps are provided.
        """
        if not downstreams:
            raise ValueError('fanout requires at least one downstream')
        upstream_name, upstream_step = _resolve_step_ref(upstream, field='fanout upstream')
        extra_steps = []
        if upstream_step is not None:
            extra_steps.append(upstream_step)
        downstream_names = []
        for value in downstreams:
            name, step = _resolve_step_ref(value, field='fanout downstream')
            downstream_names.append(name)
            if step is not None:
                extra_steps.append(step)
        if extra_steps:
            self._steps = _merge_steps(self._steps, extra_steps)
        edges = _fanout_edges_from_steps(self._steps, upstream_name, downstream_names)
        self._edges = _to_edges((*self._edges, *edges))
        return self

    def schedule(self, value: str) -> 'PipelineBuilder':
        """Set the pipeline schedule string.

        Args:
            value: Schedule expression.

        Returns:
            PipelineBuilder instance.
        """
        self._schedule = value
        return self

    def mode(self, value: str) -> 'PipelineBuilder':
        """Set the pipeline execution mode.

        Args:
            value: Mode label (e.g., batch/stream).

        Returns:
            PipelineBuilder instance.
        """
        self._mode = value
        return self

    def owner(self, value: str) -> 'PipelineBuilder':
        """Set the pipeline owner.

        Args:
            value: Owner identifier.

        Returns:
            PipelineBuilder instance.
        """
        self._owner = value
        return self

    def tags(self, *values: str) -> 'PipelineBuilder':
        """Set pipeline tags.

        Args:
            *values: Tag values.

        Returns:
            PipelineBuilder instance.
        """
        self._tags = _to_tuple(values)
        return self

    def metadata(self, values: Mapping[str, object]) -> 'PipelineBuilder':
        """Merge metadata into the pipeline builder.

        Args:
            values: Metadata mapping to merge.

        Returns:
            PipelineBuilder instance.
        """
        current = self._metadata.to_dict()
        current.update(values)
        self._metadata = pmap(current)
        return self

    def retries(self, value: int) -> 'PipelineBuilder':
        """Set the default retry count for steps.

        Args:
            value: Non-negative retry count.

        Returns:
            PipelineBuilder instance.

        Raises:
            ValueError: When value is negative.
        """
        if value < 0:
            raise ValueError('retries must be non-negative')
        self._default_retries = value
        return self

    def timeout_s(self, value: int) -> 'PipelineBuilder':
        """Set the default timeout (seconds) for steps.

        Args:
            value: Positive timeout in seconds.

        Returns:
            PipelineBuilder instance.

        Raises:
            ValueError: When value is not positive.
        """
        if value <= 0:
            raise ValueError('timeout_s must be positive')
        self._default_timeout_s = value
        return self

    def build(self) -> PipelineSpec:
        """Build a PipelineSpec from the builder state.

        Returns:
            PipelineSpec instance.
        """
        steps = [
            _apply_defaults(step, self._default_retries, self._default_timeout_s)
            for step in self._steps
        ]
        return PipelineSpec(
            name=self.name,
            steps=tuple(steps),
            edges=_unique_edges(self._edges),
            run_context=self._run_context,
            schedule=self._schedule,
            mode=self._mode,
            owner=self._owner,
            tags=self._tags,
            metadata=self._metadata,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_steps(
    existing: Tuple[StepSpec, ...],
    additions: Iterable[StepSpec],
) -> Tuple[StepSpec, ...]:
    """Merge steps."""
    if not additions:
        return existing
    step_map = {step.name: step for step in existing}
    ordered = list(existing)
    for step in additions:
        prior = step_map.get(step.name)
        if prior is None:
            step_map[step.name] = step
            ordered.append(step)
        elif prior != step:
            raise ValueError(f"duplicate step name with different spec: '{step.name}'")
    return tuple(ordered)


def _resolve_step_ref(value: StepRef, *, field: str) -> Tuple[str, Optional[StepSpec]]:
    """Resolve step ref."""
    if isinstance(value, str):
        return normalize_non_empty_str(value, field=field), None
    spec = _resolve_step(value)
    return spec.name, spec


def _normalize_edge_refs(edges: Sequence[EdgeRef]) -> Tuple[Tuple[Edge, ...], Tuple[StepSpec, ...]]:
    """Normalize edge refs."""
    if not edges:
        return (), ()
    normalized = []
    steps = []
    for edge in edges:
        pair = tuple(edge)
        if len(pair) != _EDGE_PAIR_LEN:
            raise ValueError('edges must be pairs of step names')
        upstream, upstream_spec = _resolve_step_ref(pair[0], field='edge source')
        downstream, downstream_spec = _resolve_step_ref(pair[1], field='edge target')
        normalized.append((upstream, downstream))
        if upstream_spec is not None:
            steps.append(upstream_spec)
        if downstream_spec is not None:
            steps.append(downstream_spec)
    return tuple(normalized), tuple(steps)
