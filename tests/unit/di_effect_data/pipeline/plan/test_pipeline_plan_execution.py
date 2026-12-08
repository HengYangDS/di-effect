"""Tests for pipeline plan compilation, execution, and rendering."""

# ============================================================================
# Imports
# ============================================================================

import typing
from types import SimpleNamespace

import di_effect_data.pipeline.plan.runner as runner_module
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.plan.compiler import validate_spec
from di_effect_data.pipeline.plan.render import export_mermaid
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Private Helpers
# ============================================================================


class _Svc:
    pass


def _step_a() -> Result[Exception, int]:
    return Result.success(1)


def _step_b(svc: Inject[_Svc], value: Param[int]) -> Result[Exception, int]:
    _ = svc
    return Result.success(value + 1)


# ============================================================================
# Tests
# ============================================================================


def test_compile_pipeline_builds_computations() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "b")])
    plan = compile_pipeline(spec)
    assert isinstance(plan.computations["a"], Computation)
    assert plan.order == ("a", "b")


def test_pipeline_plan_orders_steps() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "b")])
    plan = compile_pipeline(spec)
    assert plan.ordered_steps() == (step_a, step_b)


def test_run_pipeline_locally_returns_results() -> None:
    from di_effect_data.pipeline.dsl.steps import pipeline
    from di_effect_data.pipeline.dsl.steps import step

    @step
    def first() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline("simple").steps(first).build()
    order = validate_spec(spec)
    assert order == ("first",)
    results = run_pipeline_locally(spec)
    assert isinstance(results["first"], Success)
    assert results["first"].unwrap() == 1


def test_run_pipeline_locally_filters_param_overrides_per_step() -> None:
    from di_effect_data.pipeline.dsl.steps import pipeline
    from di_effect_data.pipeline.dsl.steps import step

    @step
    def left(value: Param[int]) -> int:
        return value + 1

    @step
    def right(label: Param[str]) -> str:
        return label.upper()

    spec = pipeline("override_filtering").steps(left, right).build()

    results = run_pipeline_locally(spec, overrides={"value": 1, "label": "ok"})

    assert results["left"].unwrap() == 2
    assert results["right"].unwrap() == "OK"


def test_export_mermaid_is_deterministic() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_b, step_a], edges=[("a", "b")])
    diagram = export_mermaid(spec)
    assert diagram.splitlines()[0] == "flowchart TD"
    assert "a --> b" in diagram


def test_step_overrides_need_no_resolvable_annotations() -> None:
    if typing.TYPE_CHECKING:
        from decimal import Decimal

    def step(price: Decimal, *, limit: int = 1) -> int:
        return limit

    computation = SimpleNamespace(_fn=step)

    selected = runner_module._select_step_overrides(computation, {"price": 1, "limit": 2, "x": 3})

    assert selected == {"price": 1, "limit": 2}
