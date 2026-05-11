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

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.pipeline.dsl.steps import _apply_defaults
from di_effect_data.pipeline.dsl.steps import _fanout_edges_from_steps
from di_effect_data.pipeline.dsl.steps import _resolve_step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.spec.normalization import EDGE_PAIR_LEN
from di_effect_data.pipeline.spec.normalization import Edge
from di_effect_data.pipeline.spec.normalization import EdgeRef
from di_effect_data.pipeline.spec.normalization import StepLike
from di_effect_data.pipeline.spec.normalization import StepRef
from di_effect_data.pipeline.spec.normalization import _to_edges
from di_effect_data.pipeline.spec.normalization import _to_tuple
from di_effect_data.pipeline.spec.normalization import _unique_edges
from di_effect_data.runtime.context import RunContext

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
    _metadata: MapBackend[str, object] = attrs.field(
        factory=map_backend,
        converter=map_backend,
    )
    _default_retries: Optional[int] = None
    _default_timeout_s: Optional[int] = None

    def steps(self, *steps: StepLike) -> 'PipelineBuilder':
        """Set the pipeline steps and return the builder."""
        self._steps = tuple(_resolve_step(step) for step in steps)
        return self

    def edges(self, *edges: EdgeRef) -> 'PipelineBuilder':
        """Set pipeline edges, merge referenced steps, and return the builder."""
        normalized, steps = _normalize_edge_refs(edges)
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges(normalized)
        return self

    def run_context(self, value: RunContext) -> 'PipelineBuilder':
        """Attach a run context and return the builder."""
        if not isinstance(value, RunContext):
            raise TypeError('run_context must be a RunContext')
        self._run_context = value
        return self

    def require_run_context(self) -> 'PipelineBuilder':
        """Mark the pipeline as requiring a run context and return the builder."""
        self.metadata({'run.context.required': True})
        return self

    def connect(self, upstream: StepRef, downstream: StepRef) -> 'PipelineBuilder':
        """Add one edge between two steps and return the builder."""
        normalized, steps = _normalize_edge_refs(((upstream, downstream),))
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges((*self._edges, *normalized))
        return self

    def fanout(self, upstream: StepRef, *downstreams: StepRef) -> 'PipelineBuilder':
        """Connect one upstream step to many downstream steps and return the builder."""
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
        """Set the pipeline schedule string and return the builder."""
        self._schedule = value
        return self

    def mode(self, value: str) -> 'PipelineBuilder':
        """Set the pipeline execution mode and return the builder."""
        self._mode = value
        return self

    def owner(self, value: str) -> 'PipelineBuilder':
        """Set the pipeline owner and return the builder."""
        self._owner = value
        return self

    def tags(self, *values: str) -> 'PipelineBuilder':
        """Set pipeline tags and return the builder."""
        self._tags = _to_tuple(values)
        return self

    def metadata(self, values: Mapping[str, object]) -> 'PipelineBuilder':
        """Merge metadata into the pipeline builder and return the builder."""
        current = self._metadata.to_dict()
        current.update(values)
        self._metadata = map_backend(current)
        return self

    def retries(self, value: int) -> 'PipelineBuilder':
        """Set the default retry count for steps and return the builder."""
        if value < 0:
            raise ValueError('retries must be non-negative')
        self._default_retries = value
        return self

    def timeout_s(self, value: int) -> 'PipelineBuilder':
        """Set the default timeout in seconds for steps and return the builder."""
        if value <= 0:
            raise ValueError('timeout_s must be positive')
        self._default_timeout_s = value
        return self

    def build(self) -> PipelineSpec:
        """Build and return a PipelineSpec from the current builder state."""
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
            metadata=dict(self._metadata.items()),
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
        if len(pair) != EDGE_PAIR_LEN:
            raise ValueError('edges must be pairs of step names')
        upstream, upstream_spec = _resolve_step_ref(pair[0], field='edge source')
        downstream, downstream_spec = _resolve_step_ref(pair[1], field='edge target')
        normalized.append((upstream, downstream))
        if upstream_spec is not None:
            steps.append(upstream_spec)
        if downstream_spec is not None:
            steps.append(downstream_spec)
    return tuple(normalized), tuple(steps)
