"""Pipeline plan compilation helpers.

Responsibility: Compile validated pipeline specs into deterministic execution plans.
Usage: Import from pipeline runtimes and focused tests.
Boundary: Compilation and validation only; execution behavior lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.compiler.spec_plan import SpecCompiler
from di_effect_core.compiler.spec_plan import compile_spec as core_compile_spec
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.plan.compiled import PipelinePlan
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PIPELINE_COMPILER = cast('PipelineCompiler', None)

# ============================================================================
# Public API
# ============================================================================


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
        """Compile a pipeline spec into a plan."""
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
        computations = map_backend({step.name: step.to_computation() for step in spec.steps})
        graph_projection = spec.graph_projection()
        order = cast(Tuple[str, ...], graph_projection['order'])
        edges = cast(Tuple[Tuple[str, str], ...], graph_projection['edges'])
        return PipelinePlan(
            spec=spec,
            computations=computations,
            order=order,
            edges=edges,
            ir=ir_artifacts,
        )


def compile_pipeline(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> PipelinePlan:
    """Compile a pipeline spec using the default compiler."""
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
    """Validate a pipeline spec and return deterministic order."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return plan.order


# ============================================================================
# Module State
# ============================================================================

globals()['DEFAULT_PIPELINE_COMPILER'] = PipelineCompiler()
