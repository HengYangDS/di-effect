"""Tests for the Dagster step input-parameter check at job and definitions build."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest
from attrs import mutable

import di_effect_orchestration.platforms.dagster as dagster_module
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


def _compile_source(spec: object) -> object:
    """Compile one orchestration source for the parameter-check tests."""
    return compile_orchestration_source(spec, None, strict=True, profile="base")


def _install_job_double(monkeypatch: pytest.MonkeyPatch) -> None:
    """Install a minimal Dagster module double for building jobs and definitions."""

    @mutable
    class DummyDependencyDefinition:
        node: object

    @mutable
    class DummyOp:
        name: object
        ins: object
        out: object
        fn: object
        tags: object = None

    @mutable
    class DummyJob:
        name: object
        node_defs: object
        dependencies: object
        run_tags: object = None

    @mutable
    class DummyGraphDefinition:
        name: object
        node_defs: object
        dependencies: object

        def to_job(self, name: object, run_tags: object = None) -> object:
            return DummyJob(name, self.node_defs, self.dependencies, run_tags=run_tags)

    def _dummy_op(
        name: object, ins: object = None, out: object = None, tags: object = None
    ) -> object:
        def _decorator(fn: object) -> object:
            return DummyOp(name, ins, out, fn, tags=tags)

        return _decorator

    dagster_stub = module_double("dagster")
    dagster_stub.DependencyDefinition = DummyDependencyDefinition
    dagster_stub.Definitions = lambda **kwargs: kwargs
    dagster_stub.GraphDefinition = DummyGraphDefinition
    dagster_stub.In = lambda: "in"
    dagster_stub.Out = lambda: "out"
    dagster_stub.op = _dummy_op
    monkeypatch.setitem(sys.modules, "dagster", dagster_stub)
    monkeypatch.setattr(dagster_module, "_ensure_dagster", lambda: None)


# ============================================================================
# Tests
# ============================================================================


def test_build_dagster_job_refuses_a_step_whose_callable_cannot_take_its_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_job_double(monkeypatch)

    @step(name="extract", outputs=("raw",))
    def _extract() -> int:
        return 1

    @step(name="no_parameter", inputs=("raw",), outputs=("a",))
    def _no_parameter() -> None:
        return None

    @step(name="too_many", inputs=("raw",), outputs=("b",))
    def _too_many(first: object, second: object) -> None:
        return None

    @step(name="keyword_only", inputs=("raw",), outputs=("c",))
    def _keyword_only(*, raw: object = None) -> None:
        return None

    for name, bad_step in (
        ("no_parameter", _no_parameter),
        ("too_many", _too_many),
        ("keyword_only", _keyword_only),
    ):
        compiled = _compile_source(pipeline("mismatch").steps(_extract, bad_step).build())
        with pytest.raises(ValueError, match=name):
            DagsterAdapter(export_format="job").export(compiled)
        with pytest.raises(ValueError, match=name):
            DagsterAdapter(export_format="definitions").export(compiled)


def test_build_dagster_job_accepts_steps_that_can_take_their_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_job_double(monkeypatch)

    @step(name="extract", outputs=("raw",))
    def _extract() -> int:
        return 1

    @step(name="takes", inputs=("raw",), outputs=("a",))
    def _takes(raw: object) -> object:
        return raw

    @step(name="defaulted", inputs=("a",), outputs=("b",))
    def _defaulted(a: object, extra: int = 1) -> object:
        return a

    @step(name="variadic", inputs=("b",), outputs=("c",))
    def _variadic(*args: object) -> object:
        return args

    sink = load_step(
        name="sink",
        inputs=("c",),
        sink=file_sink(path="build/runtime/work/examples/data/orders_out.csv", fmt="csv"),
    )
    spec = pipeline("matching").steps(_extract, _takes, _defaulted, _variadic, sink).build()
    job = DagsterAdapter(export_format="job").export(_compile_source(spec))
    assert job is not None
