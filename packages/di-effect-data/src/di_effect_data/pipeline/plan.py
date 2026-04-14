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
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.compiler.spec_plan import PlanRunner
from di_effect_core.compiler.spec_plan import SpecCompiler
from di_effect_core.compiler.spec_plan import compile_spec as core_compile_spec
from di_effect_core.compiler.spec_plan import run_plan as core_run_plan
from di_effect_core.computation import Computation
from di_effect_core.injector import Injector
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.result.base import Result
from di_effect_data.ir.runtime import emit_pipeline_ir
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec import PipelineSpec
from di_effect_data.pipeline.spec import StepSpec
from di_effect_data.pipeline.spec.normalization import Edge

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
        """Return ordered step specs.

        Returns:
            Tuple[StepSpec, ...]: Computed result.
        """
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
            spec (PipelineSpec): Pipeline specification.
            registry (Optional[MetadataRegistry]): Optional metadata registry for validation.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Optional metadata profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine for validation.
            **_kwargs (object): Ignored extra compiler arguments.

        Returns:
            PipelinePlan: Compiled pipeline plan.

        Raises:
            RuntimeError: Raised when IR emission fails.
        """
        spec.assert_valid(
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
        try:
            ir_artifacts = emit_pipeline_ir(
                spec,
                registry=registry,
                profile=profile,
            )
        except Exception as exc:
            raise RuntimeError('IR emission failed') from exc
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
            plan (PipelinePlan): Pipeline plan to execute.
            overrides (Optional[Mapping[str, object]]): Optional dependency overrides.
            injector (Optional[Injector]): Optional injector instance.
            **_kwargs (object): Ignored extra runner arguments.

        Returns:
            Mapping[str, Result]: Mapping of step name to Result.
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
        spec (PipelineSpec): Pipeline specification.
        registry (Optional[MetadataRegistry]): Optional metadata registry for validation.
        strict (bool): Whether to treat warnings as errors.
        profile (Optional[str]): Optional metadata profile name.
        policy_engine (Optional[PolicyEngine]): Optional policy engine for validation.

    Returns:
        PipelinePlan: Compiled pipeline plan.
    """
    return core_compile_spec(
        spec,
        cast(SpecCompiler[PipelineSpec, PipelinePlan], DEFAULT_PIPELINE_COMPILER),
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
    """Validate a pipeline spec and return deterministic order.

    Args:
        spec (PipelineSpec): Input spec.
        registry (Optional[MetadataRegistry]): Input registry.
        strict (bool): Input strict.
        profile (Optional[str]): Input profile.
        policy_engine (Optional[PolicyEngine]): Input policy engine.

    Returns:
        Tuple[str, ...]: Computed result.
    """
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
    """Execute a pipeline locally with Injector.

    Args:
        spec (PipelineSpec): Input spec.
        overrides (Optional[Mapping[str, object]]): Override values.
        injector (Optional[Injector]): Input injector.
        registry (Optional[MetadataRegistry]): Input registry.
        strict (bool): Input strict.
        profile (Optional[str]): Input profile.
        policy_engine (Optional[PolicyEngine]): Input policy engine.

    Returns:
        Mapping[str, Result]: Computed result.
    """
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return core_run_plan(
        plan,
        cast(
            PlanRunner[PipelinePlan, Mapping[str, Result]],
            DEFAULT_PIPELINE_RUNNER,
        ),
        overrides=overrides,
        injector=injector,
    )


def export_mermaid(spec: PipelineSpec) -> str:
    """Export a PipelineSpec as a Mermaid flowchart.

    Args:
        spec (PipelineSpec): Input spec.

    Returns:
        str: Computed result.
    """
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
