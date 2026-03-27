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
from di_effect_core.computation.core import Computation
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.runtime.effect import Effect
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
    """Result container for IO-backed pipeline runs.

    Attributes:
        results (Mapping[str, object]): Stored results.
        datasets (Mapping[str, object]): Stored datasets.
    """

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
        """Initialize an IO manager.

        Args:
            sources (Optional[Mapping[str, SourceHandler]]): Optional mapping of source handlers.
            sinks (Optional[Mapping[str, SinkHandler]]): Optional mapping of sink handlers.
        """
        self._sources: Dict[str, SourceHandler] = dict(sources or {})
        self._sinks: Dict[str, SinkHandler] = dict(sinks or {})

    def register_source(self, source_type: str, handler: SourceHandler) -> None:
        """Register a source handler by type.

        Args:
            source_type (str): Source type identifier.
            handler (SourceHandler): Handler callable for source reads.
        """
        self._sources[normalize_non_empty_str(source_type, field='source.type')] = handler

    def register_sink(self, sink_type: str, handler: SinkHandler) -> None:
        """Register a sink handler by type.

        Args:
            sink_type (str): Sink type identifier.
            handler (SinkHandler): Handler callable for sink writes.
        """
        self._sinks[normalize_non_empty_str(sink_type, field='sink.type')] = handler

    def read(self, meta: Mapping[str, object]) -> object:
        """Read data using a registered source handler.

        Args:
            meta (Mapping[str, object]): Step metadata mapping.

        Returns:
            object: Data returned by the source handler.

        Raises:
            ValueError: When source.type is missing.
            KeyError: When no handler is registered for the source type.
        """
        value = meta.get('source.type')
        if value is None:
            raise ValueError('source.type is required')
        source_type = normalize_non_empty_str(value, field='source.type')
        handler = self._sources.get(source_type)
        if handler is None:
            raise KeyError(f'No source handler for {source_type!r}')
        return handler(meta)

    def write(self, meta: Mapping[str, object], data: object) -> object:
        """Write data using a registered sink handler.

        Args:
            meta (Mapping[str, object]): Step metadata mapping.
            data (object): Data payload to write.

        Returns:
            object: Result returned by the sink handler.

        Raises:
            ValueError: When sink.type is missing.
            KeyError: When no handler is registered for the sink type.
        """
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
        """Initialize a pipeline IO runner.

        Args:
            io_manager (IOManager): IO manager to use for source/sink steps.
        """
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
        """Execute a pipeline spec with IO-backed steps.

        Args:
            spec (PipelineSpec): Pipeline specification to execute.
            datasets (Optional[MutableMapping[str, object]]): Optional initial dataset store.
            registry (Optional[MetadataRegistry]): Optional metadata registry override.
            strict (bool): Whether to treat metadata warnings as errors.
            profile (Optional[str]): Metadata validation profile.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            PipelineIOResult: PipelineIOResult with step results and datasets.
        """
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
    """Execute a pipeline using IOManager for source/sink steps.

    Args:
        spec (PipelineSpec): Pipeline specification to execute.
        io_manager (IOManager): IO manager for source/sink handling.
        datasets (Optional[MutableMapping[str, object]]): Optional initial dataset store.
        registry (Optional[MetadataRegistry]): Optional metadata registry override.
        strict (bool): Whether to treat metadata warnings as errors.
        profile (Optional[str]): Metadata validation profile.
        policy_engine (Optional[PolicyEngine]): Optional policy engine override.

    Returns:
        PipelineIOResult: PipelineIOResult with step results and datasets.

    Raises:
        ValueError: If a sink step has no inputs.
    """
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
        meta = step.metadata.to_dict()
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
        result: object
        if isinstance(step.fn, Computation):
            ctx = _inputs_context(step, inputs)
            result = step.fn.effect.run(ctx)
        elif isinstance(step.fn, Effect):
            ctx = _inputs_context(step, inputs)
            result = step.fn.run(ctx)
        else:
            result = step.fn(*inputs)
        if step.outputs or step.inputs:
            store[_step_output_key(step)] = result
        results[step.name] = result

    return PipelineIOResult(results=results, datasets=store)


# ============================================================================
# Private Helpers
# ============================================================================


def _step_output_key(step: StepSpec) -> str:
    """Build step output key.

    Args:
        step (StepSpec): Input step.

    Returns:
        str: Computed result.
    """
    if step.outputs:
        return step.outputs[0]
    return step.name


def _inputs_context(step: StepSpec, inputs: list) -> Dict[str, object]:
    """Build input context mapping for effect/computation steps.

    Args:
        step (StepSpec): Step specification.
        inputs (list): Input values aligned with step.inputs.

    Returns:
        Dict[str, object]: Mapping of input names to values.

    Notes:
        Input order is preserved based on step.inputs.
    """
    return dict(zip(step.inputs, inputs))


def _ensure_inputs(step: StepSpec, datasets: Mapping[str, object]) -> list:
    """Ensure inputs.

    Args:
        step (StepSpec): Input step.
        datasets (Mapping[str, object]): Input datasets.

    Returns:
        list: Computed result.

    Raises:
        KeyError: Raised when the operation fails.
    """
    inputs = []
    for name in step.inputs:
        if name not in datasets:
            raise KeyError(f'Input dataset {name!r} not found')
        inputs.append(datasets[name])
    return inputs
