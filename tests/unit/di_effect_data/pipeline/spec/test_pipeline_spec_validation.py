"""Tests for pipeline spec validation and graph semantics."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from graphlib import CycleError

import pytest

from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.pipeline.dsl.steps import step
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


def _step_c(value: Param[int]) -> Result[Exception, int]:
    return Result.success(value + 1)


# ============================================================================
# Tests
# ============================================================================


def test_step_spec_requires_callable() -> None:
    with pytest.raises(TypeError):
        StepSpec(name="bad", fn=123)  # type: ignore[arg-type]


def test_pipeline_validation_duplicates_and_unknown_edges() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="a", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "missing")])
    issues = spec.validate()
    messages = [issue.message for issue in issues]
    assert any("duplicate step name" in msg for msg in messages)
    assert any("edge references unknown step" in msg for msg in messages)


def test_pipeline_validation_redundant_edges() -> None:
    @step(outputs=("raw",))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=("raw",))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name="pipe",
        steps=[extract.__di_effect_step_spec__, load.__di_effect_step_spec__],
        edges=[("extract", "load")],
    )
    issues = spec.validate(strict=False)
    assert any(issue.key == "edges.redundant" and issue.level == LEVEL_WARNING for issue in issues)

    issues = spec.validate(strict=True)
    assert any(issue.key == "edges.redundant" and issue.level == LEVEL_ERROR for issue in issues)


def test_pipeline_validation_schedule_and_partition_conflicts() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    spec = PipelineSpec(
        name="pipe",
        steps=[step_a],
        schedule="@daily",
        metadata={
            "trigger.type": "event",
            "trigger.source": "dataset",
            "trigger.event": "orders",
        },
    )
    issues = spec.validate(strict=False)
    assert any("schedule conflicts" in issue.message for issue in issues)
    assert any(issue.level == "warning" for issue in issues)

    issues = spec.validate(strict=True)
    assert any("schedule conflicts" in issue.message for issue in issues)
    assert any(issue.level == "error" for issue in issues)

    spec = PipelineSpec(
        name="pipe",
        steps=[step_a],
        schedule="@daily",
        metadata={"partition.granularity": "hour"},
    )
    issues = spec.validate(strict=True)
    assert any("partition.granularity" in issue.message for issue in issues)

    spec = PipelineSpec(
        name="pipe",
        steps=[step_a],
        schedule="@daily",
        metadata={"partition.granularity": "day"},
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == "partition.granularity" for issue in issues)


def test_pipeline_requires_run_context_when_flagged(
    run_context_factory: Callable[[], object],
) -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    spec = PipelineSpec(
        name="pipe",
        steps=[step_a],
        metadata={"run.context.required": True},
    )
    issues = spec.validate(strict=True)
    assert any(issue.key == "run_context" and issue.level == LEVEL_ERROR for issue in issues)

    spec = PipelineSpec(
        name="pipe",
        steps=[step_a],
        metadata={"run.context.required": True},
        run_context=run_context_factory(),
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == "run_context" for issue in issues)


def test_pipeline_cycle_detection() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "b"), ("b", "a")])
    with pytest.raises(CycleError):
        spec.ordered_step_names()
    issues = spec.validate()
    assert any("cycle" in issue.message for issue in issues)


def test_pipeline_ordering_is_deterministic() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    step_c = StepSpec(name="c", fn=_step_c)
    spec = PipelineSpec(
        name="pipe",
        steps=[step_c, step_b, step_a],
        edges=[("a", "c"), ("b", "c")],
    )
    assert spec.ordered_step_names() == ("a", "b", "c")


def test_step_infers_deps() -> None:
    spec = StepSpec(name="b", fn=_step_b)
    assert "svc" in spec.deps
    assert "value" not in spec.deps


def test_step_spec_validation_errors() -> None:
    with pytest.raises(ValueError):
        StepSpec(name="", fn=_step_a)
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, retries=-1)
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, timeout_s=0)
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, inputs=[""])
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, outputs=[1])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, tags=[""])
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, deps={"": _Svc})
    with pytest.raises(ValueError):
        StepSpec(name="a", fn=_step_a, deps={" bad ": _Svc})


def test_pipeline_spec_validation_errors() -> None:
    with pytest.raises(ValueError):
        PipelineSpec(name="", steps=[])
    with pytest.raises(ValueError):
        PipelineSpec(name="pipe", steps=[], mode="")
    with pytest.raises(ValueError):
        PipelineSpec(name="pipe", steps=[], tags=[""])
    with pytest.raises(ValueError):
        PipelineSpec(name="pipe", steps=[], edges=[("a",)])  # type: ignore[list-item]


def test_pipeline_spec_helpers_and_metadata_for_step() -> None:
    step_a = StepSpec(name="a", fn=_step_a, metadata={"cache.ttl_s": 30})
    step_b = StepSpec(name="b", fn=_step_b, metadata={"quality.checks": ["row_count"]})
    spec = PipelineSpec(
        name="pipe",
        steps=[step_a, step_b],
        edges=[("a", "b")],
        metadata={"catalog.name": "orders"},
    )
    assert spec.step("a") is step_a
    assert spec.ordered_steps() == (step_a, step_b)
    merged = spec.metadata_for_step(
        step_b,
        defaults={"quality.checks": ["schema"], "catalog.name": "default"},
    )
    assert merged["quality.checks"] == ["row_count"]
    assert merged["catalog.name"] == "orders"


def test_pipeline_edges_dedupe() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "b"), ("a", "b")])
    assert spec.edges == (("a", "b"),)


def test_pipeline_specs_of_one_graph_are_equal() -> None:
    steps = [
        StepSpec(name="a", fn=_step_a),
        StepSpec(name="b", fn=_step_b),
        StepSpec(name="c", fn=_step_c),
    ]

    first = PipelineSpec(name="pipe", steps=steps, edges=[("b", "c"), ("a", "b")])
    second = PipelineSpec(name="pipe", steps=steps, edges=[("a", "b"), ("b", "c"), ("a", "b")])

    assert first.edges == (("a", "b"), ("b", "c"))
    assert first == second


def test_pipeline_root_helpers_are_deterministic() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    step_c = StepSpec(name="c", fn=_step_c)
    spec = PipelineSpec(name="pipe", steps=[step_c, step_b, step_a], edges=[("a", "c")])

    assert spec.root_step_names() == ("a", "b")
    assert spec.root_steps() == (step_a, step_b)


def test_pipeline_graph_projection_is_canonical() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    step_c = StepSpec(name="c", fn=_step_c)
    spec = PipelineSpec(name="pipe", steps=[step_c, step_b, step_a], edges=[("a", "c")])

    assert spec.graph_projection() == {
        "order": ("a", "b", "c"),
        "edges": (("a", "c"),),
        "roots": ("a", "b"),
    }


def test_pipeline_step_metadata_issues_are_wrapped() -> None:
    step_a = StepSpec(name="a", fn=_step_a, metadata={"BadKey": True})
    spec = PipelineSpec(name="pipe", steps=[step_a], edges=[])
    issues = spec.validate()
    messages = [issue.message for issue in issues]
    assert any("step 'a'" in msg for msg in messages)


def test_pipeline_assert_valid_raises_on_errors() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="a", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_a, step_b], edges=[("a", "missing")])
    with pytest.raises(ValueError):
        spec.assert_valid()


def test_pipeline_spec_infers_edges_from_io() -> None:
    @step(outputs=("raw",))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=("raw",))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    spec = PipelineSpec(
        name="infer",
        steps=[extract.__di_effect_step_spec__, transform.__di_effect_step_spec__],
    )
    assert spec.edges == (("extract", "transform"),)


def test_pipeline_spec_auto_chains_without_edges_or_io() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name="auto",
        steps=[extract.__di_effect_step_spec__, load.__di_effect_step_spec__],
    )
    assert spec.edges == (("extract", "load"),)


def test_pipeline_spec_merges_explicit_edges_with_inferred() -> None:
    @step(outputs=("raw",))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=("raw",), outputs=("clean",))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step(inputs=("clean",))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name="merge",
        steps=[
            extract.__di_effect_step_spec__,
            transform.__di_effect_step_spec__,
            load.__di_effect_step_spec__,
        ],
        edges=[("extract", "load")],
    )
    assert ("extract", "transform") in spec.edges
    assert ("transform", "load") in spec.edges
    assert ("extract", "load") in spec.edges
