"""Pipeline plan execution helpers.

Responsibility: Execute compiled pipeline plans and provide the default local pipeline runner.
Usage: Import from local runtime call sites and focused tests.
Boundary: Execution only; compilation lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.compiler.spec_plan import PlanRunner
from di_effect_core.compiler.spec_plan import run_plan as core_run_plan
from di_effect_core.injector.variants.core import Injector
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.result.base import Result
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.plan.compiled import PipelinePlan
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PIPELINE_RUNNER = cast('PipelineRunner', None)

# ============================================================================
# Public API
# ============================================================================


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
        """Execute a pipeline plan locally."""
        overrides = dict(overrides or {})
        injector = injector or Injector()
        results = {}
        for step_name in plan.order:
            computation = plan.computations[step_name]
            results[step_name] = injector.run(computation, **overrides)
        return results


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
        cast(
            PlanRunner[PipelinePlan, Mapping[str, Result]],
            DEFAULT_PIPELINE_RUNNER,
        ),
        overrides=overrides,
        injector=injector,
    )


# ============================================================================
# Module State
# ============================================================================

globals()['DEFAULT_PIPELINE_RUNNER'] = PipelineRunner()
