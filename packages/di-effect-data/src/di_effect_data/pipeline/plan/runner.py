"""Pipeline plan execution helpers.

Responsibility: Execute compiled pipeline plans and provide the default local pipeline runner.
Usage:
    Import from local runtime call sites and focused tests.
Boundary:
    Execution only; compilation lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from annotationlib import Format
from collections.abc import Mapping
from typing import cast

import attrs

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

DEFAULT_PIPELINE_RUNNER = cast("PipelineRunner", None)

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PipelineRunner:
    """Execute PipelinePlan locally using Injector."""

    def run_plan(
        self,
        plan: PipelinePlan,
        overrides: Mapping[str, object] | None = None,
        *,
        injector: Injector | None = None,
        **_kwargs: object,
    ) -> Mapping[str, Result]:
        """Execute a pipeline plan locally."""
        overrides = dict(overrides or {})
        injector = injector or Injector()
        results = {}
        for step_name in plan.order:
            computation = plan.computations[step_name]
            step_overrides = _select_step_overrides(computation, overrides)
            results[step_name] = injector.run(computation, **step_overrides)
        return results


def run_pipeline_locally(
    spec: PipelineSpec,
    overrides: Mapping[str, object] | None = None,
    *,
    injector: Injector | None = None,
    registry: MetadataRegistry | None = None,
    strict: bool | None = None,
    profile: str | None = "base",
    policy_engine: PolicyEngine | None = None,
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
            "PlanRunner",
            DEFAULT_PIPELINE_RUNNER,
        ),
        overrides=overrides,
        injector=injector,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _select_step_overrides(
    computation: object,
    overrides: Mapping[str, object],
) -> dict[str, object]:
    """Return only overrides accepted by one step computation."""
    fn = getattr(computation, "_fn", None)
    if fn is None:
        return dict(overrides)
    try:
        signature = inspect.signature(fn, annotation_format=Format.FORWARDREF)
    except TypeError, ValueError:
        return dict(overrides)
    if any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in signature.parameters.values()
    ):
        return dict(overrides)
    accepted = {
        name
        for name, parameter in signature.parameters.items()
        if parameter.kind
        in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
    }
    return {name: value for name, value in overrides.items() if name in accepted}


# ============================================================================
# Module State
# ============================================================================

globals()["DEFAULT_PIPELINE_RUNNER"] = PipelineRunner()
