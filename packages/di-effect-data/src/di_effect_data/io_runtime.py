"""Lightweight IO runtime for pipeline DSL PoCs.

Responsibility: Implement lightweight IO runtime for pipeline DSL PoCs.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: Delegates execution to planners or runners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Mapping
from typing import MutableMapping
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IOManager',
    'PipelineIORunner',
    'PipelineIOResult',
    'run_pipeline_with_io',
]

# ============================================================================
# Types and Constants
# ============================================================================

SourceHandler = Callable[[Mapping[str, object]], object]
SinkHandler = Callable[[Mapping[str, object], object], object]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PipelineIOResult:
    """Result container for IO-backed pipeline runs."""

    results: Mapping[str, object]
    datasets: Mapping[str, object]


class IOManager:
    """Simple IO registry keyed by source/sink type."""

    def __init__(
        self,
        *,
        sources: Optional[Mapping[str, SourceHandler]] = None,
        sinks: Optional[Mapping[str, SinkHandler]] = None,
    ) -> None:
        self._sources: Dict[str, SourceHandler] = dict(sources or {})
        self._sinks: Dict[str, SinkHandler] = dict(sinks or {})

    def register_source(self, source_type: str, handler: SourceHandler) -> None:
        self._sources[normalize_non_empty_str(source_type, field='source.type')] = handler

    def register_sink(self, sink_type: str, handler: SinkHandler) -> None:
        self._sinks[normalize_non_empty_str(sink_type, field='sink.type')] = handler

    def read(self, meta: Mapping[str, object]) -> object:
        value = meta.get('source.type')
        if value is None:
            raise ValueError('source.type is required')
        source_type = normalize_non_empty_str(value, field='source.type')
        handler = self._sources.get(source_type)
        if handler is None:
            raise KeyError(f'No source handler for {source_type!r}')
        return handler(meta)

    def write(self, meta: Mapping[str, object], data: object) -> object:
        value = meta.get('sink.type')
        if value is None:
            raise ValueError('sink.type is required')
        sink_type = normalize_non_empty_str(value, field='sink.type')
        handler = self._sinks.get(sink_type)
        if handler is None:
            raise KeyError(f'No sink handler for {sink_type!r}')
        return handler(meta, data)


class PipelineIORunner:
    """Low-code IO runner for pipeline specs."""

    def __init__(self, io_manager: IOManager) -> None:
        self._io_manager = io_manager

    def run(
        self,
        spec: PipelineSpec,
        *,
        datasets: Optional[MutableMapping[str, object]] = None,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> PipelineIOResult:
        return run_pipeline_with_io(
            spec,
            self._io_manager,
            datasets=datasets,
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )


def run_pipeline_with_io(
    spec: PipelineSpec,
    io_manager: IOManager,
    *,
    datasets: Optional[MutableMapping[str, object]] = None,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> PipelineIOResult:
    """Execute a pipeline using IOManager for source/sink steps."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    store: Dict[str, object] = dict(datasets or {})
    results: Dict[str, object] = {}

    step_map = spec.step_map()
    for step_name in plan.order:
        step = step_map[step_name]
        meta = step.metadata or {}
        if 'source.type' in meta:
            data = io_manager.read(meta)
            store[_step_output_key(step)] = data
            results[step.name] = data
            continue
        if 'sink.type' in meta:
            if not step.inputs:
                raise ValueError('sink step requires inputs')
            data = _ensure_inputs(step, store)[0]
            results[step.name] = io_manager.write(meta, data)
            continue

        inputs = _ensure_inputs(step, store)
        result = step.fn(*inputs)
        if step.outputs or step.inputs:
            store[_step_output_key(step)] = result
        results[step.name] = result

    return PipelineIOResult(results=results, datasets=store)


# ============================================================================
# Private Helpers
# ============================================================================


def _step_output_key(step: StepSpec) -> str:
    """Internal helper for step output key."""
    if step.outputs:
        return step.outputs[0]
    return step.name


def _ensure_inputs(step: StepSpec, datasets: Mapping[str, object]) -> list:
    """Ensure inputs."""
    inputs = []
    for name in step.inputs:
        if name not in datasets:
            raise KeyError(f'Input dataset {name!r} not found')
        inputs.append(datasets[name])
    return inputs
