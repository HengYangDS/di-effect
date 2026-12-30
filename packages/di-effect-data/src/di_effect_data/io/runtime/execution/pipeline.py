"""IO-backed pipeline execution helpers.

Responsibility: Execute pipeline specs against registered IO handlers for source and sink steps.
Usage: Import from orchestration adapters, tests, and the IO runner module.
Boundary: Coordinates compilation and local execution only; handler registration lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import MutableMapping
from typing import cast

from di_effect_core.computation.core import Computation
from di_effect_core.effect.core import Effect
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.result import PipelineIOResult
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Public API
# ============================================================================


def run_pipeline_with_io(
    spec: PipelineSpec,
    io_manager: IOManager,
    *,
    datasets: MutableMapping[str, object] | None = None,
    registry: MetadataRegistry | None = None,
    strict: bool | None = None,
    profile: str | None = "base",
    policy_engine: PolicyEngine | None = None,
) -> PipelineIOResult:
    """Execute a pipeline using IOManager for source and sink steps."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    store: dict[str, object] = dict(datasets or {})
    results: dict[str, object] = {}

    step_map = spec.step_map()
    for step_name in plan.order:
        step = step_map[step_name]
        meta = step.metadata.to_dict()
        if SOURCE_TYPE_KEY in meta:
            data = io_manager.read(meta)
            _store_outputs(store, step, data)
            results[step.name] = data
            continue
        if SINK_TYPE_KEY in meta:
            if not step.inputs:
                raise ValueError("sink step requires inputs")
            data = _ensure_inputs(step, store)[0]
            results[step.name] = io_manager.write(meta, data)
            continue

        inputs = _ensure_inputs(step, store)
        result: object
        if isinstance(step.fn, Computation):
            ctx = _inputs_context(step, inputs)
            effect = cast("Effect[Mapping[str, object], object, object]", step.fn.effect)
            result = effect.run(ctx)
        elif isinstance(step.fn, Effect):
            ctx = _inputs_context(step, inputs)
            effect = cast("Effect[Mapping[str, object], object, object]", step.fn)
            result = effect.run(ctx)
        else:
            result = step.fn(*inputs)
        if step.outputs or step.inputs:
            _store_outputs(store, step, result)
        results[step.name] = result

    return PipelineIOResult(results=results, datasets=store)


# ============================================================================
# Private Helpers
# ============================================================================


def _store_outputs(store: dict[str, object], step: StepSpec, value: object) -> None:
    """Store a step result under every declared output name, or its step name."""
    if step.outputs:
        for output in step.outputs:
            store[output] = value
    else:
        store[step.name] = value


def _ensure_inputs(
    step: StepSpec,
    store: Mapping[str, object],
) -> list:
    return [store[name] for name in step.inputs]


def _inputs_context(step: StepSpec, inputs: list) -> Mapping[str, object]:
    return dict(zip(step.inputs, inputs, strict=False))
