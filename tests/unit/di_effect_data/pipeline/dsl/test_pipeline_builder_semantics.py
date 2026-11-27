"""Tests for pipeline DSL builder semantics."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_data.pipeline.dsl.builder import PipelineBuilder
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Private Helpers
# ============================================================================


class _Svc:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_step_decorator_attaches_spec() -> None:
    @step(retries=2, timeout_s=10, tags=("etl",))
    def extract(svc: Inject[_Svc]) -> Result[Exception, int]:
        _ = svc
        return Result.success(1)

    spec = extract.__di_effect_step_spec__
    assert isinstance(spec, StepSpec)
    assert spec.retries == 2
    assert spec.timeout_s == 10
    assert spec.tags == ("etl",)


def test_pipeline_require_run_context_helper(
    run_context_factory: Callable[[], object],
) -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline("pipe", require_run_context=True).steps(extract).build()
    issues = spec.validate(strict=True)
    assert any(issue.key == "run_context" and issue.level == "error" for issue in issues)

    spec = (
        pipeline("pipe")
        .require_run_context()
        .run_context(run_context_factory())
        .steps(extract)
        .build()
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == "run_context" for issue in issues)


def test_pipeline_builder_defaults_and_edges() -> None:
    @step
    def extract(svc: Inject[_Svc]) -> Result[Exception, int]:
        _ = svc
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    builder = pipeline("etl").steps(extract, load).retries(1).timeout_s(5).tags("daily")
    assert isinstance(builder, PipelineBuilder)
    spec = builder.build()
    assert spec.tags == ("daily",)
    assert spec.schedule is None
    assert spec.edges == (("extract", "load"),)
    assert spec.steps[0].retries == 1
    assert spec.steps[0].timeout_s == 5


def test_pipeline_builder_builds_spec() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    metadata = {"catalog.name": "orders"}
    builder = pipeline("simple").steps(extract, load).metadata(metadata)
    spec = builder.build()
    metadata["catalog.name"] = "external-change"
    builder.metadata({"catalog.name": "updated", "owner": "data"})
    updated = builder.build()
    assert spec.name == "simple"
    assert spec.edges == (("extract", "load"),)
    assert spec.metadata["catalog.name"] == "orders"
    assert updated.metadata.to_dict() == {"catalog.name": "updated", "owner": "data"}


def test_pipeline_builder_applies_options() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = (
        pipeline("options")
        .steps(extract, load)
        .schedule("@daily")
        .tags("etl", "daily")
        .retries(1)
        .timeout_s(30)
        .mode("batch")
        .owner("data")
        .build()
    )
    assert spec.schedule == "@daily"
    assert spec.tags == ("etl", "daily")
    assert spec.mode == "batch"
    assert spec.owner == "data"
    assert spec.steps[0].retries == 1
    assert spec.steps[0].timeout_s == 30


def test_pipeline_builder_edges_and_metadata() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    builder = (
        pipeline("etl")
        .steps(StepSpec(name="extract", fn=extract), load)
        .edges(("extract", "load"))
        .connect("extract", "load")
        .schedule("daily")
        .mode("batch")
        .owner("data")
        .tags("daily", "etl")
        .metadata({"catalog.name": "orders"})
    )
    spec = builder.build()
    assert spec.schedule == "daily"
    assert spec.owner == "data"
    assert ("extract", "load") in spec.edges
    assert spec.metadata["catalog.name"] == "orders"


def test_pipeline_builder_fanout_edges() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    @step
    def load_a(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step
    def load_b(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    builder = (
        pipeline("etl")
        .steps(extract, transform, load_a, load_b)
        .connect("extract", "transform")
        .fanout("transform", "load_a", "load_b")
    )
    spec = builder.build()
    assert ("extract", "transform") in spec.edges
    assert ("transform", "load_a") in spec.edges
    assert ("transform", "load_b") in spec.edges


def test_pipeline_builder_fanout_requires_downstreams() -> None:
    builder = pipeline("etl")
    with pytest.raises(ValueError):
        builder.fanout("upstream")


def test_pipeline_builder_edges_accept_step_refs() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline("edges").edges((extract, load)).build()
    assert spec.edges == (("extract", "load"),)
    assert {step_obj.name for step_obj in spec.steps} == {"extract", "load"}


def test_pipeline_builder_connect_accepts_step_refs() -> None:
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline("connect").connect(extract, load).build()
    assert spec.edges == (("extract", "load"),)
    assert {step_obj.name for step_obj in spec.steps} == {"extract", "load"}


def test_pipeline_builder_infers_edges_from_io() -> None:
    @step(outputs=("raw",))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=("raw",))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    spec = pipeline("infer").steps(extract, transform).build()
    assert spec.edges == (("extract", "transform"),)


def test_pipeline_builder_merges_explicit_edges_with_inferred() -> None:
    @step(outputs=("raw",))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=("raw",), outputs=("clean",))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step(inputs=("clean",))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline("merge").steps(extract, transform, load).connect(extract, load).build()
    assert ("extract", "transform") in spec.edges
    assert ("transform", "load") in spec.edges
    assert ("extract", "load") in spec.edges


def test_pipeline_builder_resolves_plain_callable() -> None:
    def plain() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline("plain").steps(plain).build()
    assert spec.steps[0].name == "plain"


def test_pipeline_builder_accepts_computation() -> None:
    def compute() -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute, strict=False)
    spec = pipeline("comp").steps(comp).build()
    assert spec.steps[0].name == "compute"
    assert spec.steps[0].fn is comp


def test_pipeline_builder_accepts_effect() -> None:
    def effect_run(_ctx: object) -> Result[Exception, int]:
        return Result.success(1)

    effect = Effect(effect_run)
    spec = pipeline("effect").steps(effect).build()
    assert spec.steps[0].name == "effect_run"
    assert spec.steps[0].fn is effect


def test_pipeline_builder_retries_and_timeout_validation() -> None:
    builder = pipeline("etl")
    with pytest.raises(ValueError):
        builder.retries(-1)
    with pytest.raises(ValueError):
        builder.timeout_s(0)


def test_step_resolver_rejects_invalid_step() -> None:
    builder = pipeline("etl")
    with pytest.raises(TypeError):
        builder.steps(123)  # type: ignore[arg-type]
