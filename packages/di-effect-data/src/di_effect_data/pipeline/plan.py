"""Pipeline plan runtime.

Responsibility: Implement pipeline plan runtime.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: Delegates execution to planners or runners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat import attrs
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.compiler.spec_plan import compile_spec as core_compile_spec
from di_effect_core.compiler.spec_plan import run_plan as core_run_plan
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.result.base import Result
from di_effect_data.ir.runtime import emit_pipeline_ir
from di_effect_data.ir.runtime import get_ir_mode
from di_effect_data.ir.runtime import should_emit_ir
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.spec.helpers import Edge

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_PIPELINE_COMPILER',
    'DEFAULT_PIPELINE_RUNNER',
    'PipelineCompiler',
    'PipelinePlan',
    'PipelineRunner',
    'compile_pipeline',
    'export_mermaid',
    'run_pipeline_locally',
    'validate_spec',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PipelinePlan:
    """Compiled pipeline with deterministic ordering.

    Attributes:
        spec (PipelineSpec): Pipeline specification.
        computations (PMap[str, Computation]): Computation map keyed by step name.
        order (Tuple[str, ...]): Deterministic step order.
        edges (Tuple[Edge, ...]): Deterministic edge list.
        ir (Optional[Mapping[str, object]]): Optional IR artifacts payload.
    """

    spec: PipelineSpec
    computations: PMap[str, Computation]
    order: Tuple[str, ...]
    edges: Tuple[Edge, ...]
    ir: Optional[Mapping[str, object]] = None

    def ordered_steps(self) -> Tuple[StepSpec, ...]:
        """Return ordered step specs."""
        step_map = self.spec.step_map()
        return tuple(step_map[name] for name in self.order)


@attrs.frozen
class PipelineCompiler:
    """Compile PipelineSpec into PipelinePlan."""

    def compile_spec(
        self,
        spec: PipelineSpec,
        *,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
        **_kwargs: object,
    ) -> PipelinePlan:
        """Compile a pipeline spec into a plan.

        Args:
            spec: Pipeline specification.
            registry: Optional metadata registry for validation.
            strict: Whether to treat warnings as errors.
            profile: Optional metadata profile name.
            policy_engine: Optional policy engine for validation.
            **_kwargs: Ignored extra compiler arguments.

        Returns:
            Compiled pipeline plan.

        Raises:
            RuntimeError: Raised when IR emission fails in ir_first mode.
        """
        spec.assert_valid(
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
        ir_mode = get_ir_mode()
        ir_artifacts = None
        if should_emit_ir(ir_mode):
            try:
                ir_artifacts = emit_pipeline_ir(
                    spec,
                    registry=registry,
                    profile=profile,
                    ir_mode=ir_mode,
                )
            except Exception as exc:
                if ir_mode == 'ir_first':
                    raise RuntimeError('IR emission failed in ir_first mode') from exc
        computations = pmap({step.name: step.to_computation() for step in spec.steps})
        order = spec.ordered_step_names()
        edges = spec.deterministic_edges()
        return PipelinePlan(
            spec=spec,
            computations=computations,
            order=order,
            edges=edges,
            ir=ir_artifacts,
        )


@attrs.frozen
class PipelineRunner:
    """Execute PipelinePlan locally using Injector."""

    def run_plan(
        self,
        plan: PipelinePlan,
        overrides: Optional[Mapping[str, object]] = None,
        *,
        injector: Optional[Injector] = None,
        **_kwargs: object,
    ) -> Mapping[str, Result]:
        """Execute a pipeline plan locally.

        Args:
            plan: Pipeline plan to execute.
            overrides: Optional dependency overrides.
            injector: Optional injector instance.
            **_kwargs: Ignored extra runner arguments.

        Returns:
            Mapping of step name to Result.
        """
        overrides = dict(overrides or {})
        injector = injector or Injector()
        results = {}
        for step_name in plan.order:
            computation = plan.computations[step_name]
            results[step_name] = injector.run(computation, **overrides)
        return results


def compile_pipeline(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> PipelinePlan:
    """Compile a pipeline spec using the default compiler.

    Args:
        spec: Pipeline specification.
        registry: Optional metadata registry for validation.
        strict: Whether to treat warnings as errors.
        profile: Optional metadata profile name.
        policy_engine: Optional policy engine for validation.

    Returns:
        Compiled pipeline plan.
    """
    return core_compile_spec(
        spec,
        DEFAULT_PIPELINE_COMPILER,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )


def validate_spec(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> Tuple[str, ...]:
    """Validate a pipeline spec and return deterministic order."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return plan.order


def run_pipeline_locally(
    spec: PipelineSpec,
    overrides: Optional[Mapping[str, object]] = None,
    *,
    injector: Optional[Injector] = None,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> Mapping[str, Result]:
    """Execute a pipeline locally with Injector."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return core_run_plan(
        plan,
        DEFAULT_PIPELINE_RUNNER,
        overrides=overrides,
        injector=injector,
    )


def export_mermaid(spec: PipelineSpec) -> str:
    """Export a PipelineSpec as a Mermaid flowchart."""
    lines = ['flowchart TD']
    for name in spec.ordered_step_names():
        lines.append(f'    {name}')
    for upstream, downstream in spec.deterministic_edges():
        lines.append(f'    {upstream} --> {downstream}')
    return '\n'.join(lines)


# ============================================================================
# Module State
# ============================================================================

DEFAULT_PIPELINE_COMPILER = PipelineCompiler()
DEFAULT_PIPELINE_RUNNER = PipelineRunner()
