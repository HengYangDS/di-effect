"""Tests for the minimal Dagster adapter."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys

import pytest
from attrs import mutable

import di_effect_orchestration.platforms.dagster as dagster_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


@step(
    outputs=("orders",),
    metadata={
        "source.type": "file",
        "source.path": "/data/orders.csv",
        "source.format": "parquet",
    },
)
def extract() -> int:
    return 1


@step(
    inputs=("orders",),
    outputs=("report",),
    metadata={
        "quality.checks": ["row_count"],
        "cache.enabled": True,
        "resource.concurrency": 2,
    },
)
def transform(orders: object) -> int:
    return 2


def _build_spec(schedule: object = None) -> object:
    builder = (
        pipeline("etl")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "partition.key": "orders",
                "partition.granularity": "day",
            }
        )
        .steps(extract, transform)
    )
    if schedule:
        builder = builder.schedule(schedule)
    return builder.build()


def _compile_source(
    spec: object, *, context: object = None, strict: object = True, defaults: object = None
) -> object:
    """Compile one orchestration source for Dagster adapter tests."""
    return compile_orchestration_source(
        spec,
        context,
        defaults=defaults,
        strict=strict,
        profile="base",
    )


# ============================================================================
# Tests
# ============================================================================


def test_dagster_adapter_export_parity() -> None:
    spec = _build_spec()
    adapter = DagsterAdapter()
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id="demo"),
            defaults={"resource.queue": "etl", "resource.concurrency": 8},
        )
    )

    assert export["name"] == "etl"
    assert export["order"] == spec.ordered_step_names()
    assert export["edges"] == spec.edges

    tasks = export["tasks"]
    assert tasks[0]["task_id"] == "extract"
    assert tasks[1]["task_id"] == "transform"
    assert tasks[0]["policy"]["max_concurrency"] == 8
    assert tasks[1]["policy"]["max_concurrency"] == 2

    pipeline_policy = export["pipeline_policy"]
    assert pipeline_policy["run_tags"]["partition"] == "orders:day"
    assert pipeline_policy["run_tags"]["resource.queue"] == "etl"


def test_dagster_adapter_order_matches_io_execution() -> None:
    execution = []

    @step(name="extract", outputs=("raw",))
    def order_extract() -> int:
        execution.append("extract")
        return 1

    @step(name="transform", inputs=("raw",), outputs=("curated",))
    def order_transform(value: object) -> object:
        execution.append("transform")
        return value + 1

    @step(name="load", inputs=("curated",))
    def order_load(value: object) -> object:
        execution.append("load")
        return value + 1

    spec = pipeline("order").steps(order_load, order_transform, order_extract).build()
    plan = compile_pipeline(spec, strict=True, profile="base")
    adapter = DagsterAdapter()
    export = adapter.export(_compile_source(spec))
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export["order"] == plan.order


def test_dagster_adapter_strict_errors() -> None:
    spec = (
        pipeline("bad")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "trigger.type": "event",
            }
        )
        .steps(extract)
        .build()
    )
    adapter = DagsterAdapter()
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec))


def test_dagster_adapter_format_error() -> None:
    spec = _build_spec()
    adapter = DagsterAdapter()
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec), export_format="graph")


def test_dagster_dict_export_routes_through_provider_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = DagsterAdapter()
    sentinel = {"name": "sentinel"}
    calls = {}

    def _provider_export(source: object, provider: object) -> object:
        calls["source"] = source
        calls["provider"] = provider
        return sentinel

    monkeypatch.setattr(dagster_module, "build_provider_export_payload", _provider_export)

    assert adapter.export(compiled) is sentinel
    assert calls == {
        "source": compiled,
        "provider": "dagster",
    }


def test_build_dagster_projection_bundle_builds_definitions_and_optional_job(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    calls = []

    class DummyAdapter:
        def __init__(self, *, export_format: object = "dict", **_kwargs: object) -> None:
            self._export_format = export_format

        def export(self, source: object, *, export_format: object = None) -> object:
            _ = export_format
            calls.append((self._export_format, source))
            return self._export_format

    monkeypatch.setattr(dagster_module, "DagsterAdapter", DummyAdapter)

    bundle = dagster_module.build_dagster_projection_bundle(compiled, include_job=True)

    assert bundle.projection("definitions") == "definitions"
    assert bundle.projection("job") == "job"
    assert calls == [
        ("definitions", compiled),
        ("job", compiled),
    ]


def test_dagster_adapter_empty_pipeline_policy() -> None:
    spec = (
        pipeline("empty")
        .metadata({"audit.sink": "openlineage", "ownership.team": "data-platform"})
        .steps(extract)
        .build()
    )
    adapter = DagsterAdapter()
    export = adapter.export(_compile_source(spec))
    assert "pipeline_policy" not in export


def test_dagster_adapter_job_requires_dependency() -> None:
    spec = _build_spec()
    adapter = DagsterAdapter()
    compiled = _compile_source(spec)
    if importlib.util.find_spec("dagster") is None:
        with pytest.raises(DependencyError):
            adapter.export(compiled, export_format="job")
        return
    job = adapter.export(compiled, export_format="job")
    assert job is not None


@pytest.mark.parametrize("failing_factory", [None, "In", "Out"])
def test_build_dagster_job_with_stubbed_module(
    monkeypatch: pytest.MonkeyPatch, failing_factory: str | None
) -> None:
    class DummyDependencyDefinition:
        def __init__(self, node: object) -> None:
            self.node = node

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
    dagster_stub.GraphDefinition = DummyGraphDefinition
    dagster_stub.In = lambda: "in"
    dagster_stub.Out = lambda: "out"
    dagster_stub.op = _dummy_op

    monkeypatch.setitem(sys.modules, "dagster", dagster_stub)
    monkeypatch.setattr(dagster_module, "_ensure_dagster", lambda: None)

    compiled = _compile_source(_build_spec(), defaults={"resource.queue": "etl"})
    assert isinstance(compiled, CompiledOrchestrationSource)
    if failing_factory is not None:
        failure = TypeError(f"{failing_factory} construction failed")

        def fail_constructor() -> object:
            raise failure

        monkeypatch.setattr(dagster_stub, failing_factory, fail_constructor)
        with pytest.raises(TypeError) as caught:
            DagsterAdapter(export_format="job").export(compiled)
        assert caught.value is failure
        return
    job = DagsterAdapter(export_format="job").export(compiled)

    assert isinstance(job, DummyJob)
    assert isinstance(job.node_defs, list)
    assert job.name == "etl"
    assert job.run_tags == {
        "resource.queue": "etl",
        "partition": "orders:day",
    }
    assert [node.name for node in job.node_defs] == ["extract", "transform"]
    assert job.node_defs[0].out == "out"
    assert job.node_defs[1].ins == {"extract": "in"}
    assert job.node_defs[0].tags == {
        "resource.queue": "etl",
        "partition": "orders:day",
    }
    assert "extract" in job.dependencies["transform"]
    assert job.dependencies["transform"]["extract"].node == "extract"


def test_build_dagster_definitions_with_stubbed_module(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDependencyDefinition:
        def __init__(self, node: object) -> None:
            self.node = node

    @mutable
    class DummyOp:
        name: object
        ins: object
        out: object
        fn: object

    @mutable
    class DummyJob:
        name: object
        node_defs: object
        dependencies: object

    @mutable
    class DummyGraphDefinition:
        name: object
        node_defs: object
        dependencies: object

        def to_job(self, name: object) -> object:
            return DummyJob(name, self.node_defs, self.dependencies)

    @mutable
    class DummyScheduleDefinition:
        cron_schedule: object
        name: object
        job: object = None
        job_name: object = None

    @mutable
    class DummyDefinitions:
        jobs: object
        schedules: object

    def _dummy_op(name: object, ins: object = None, out: object = None) -> object:
        def _decorator(fn: object) -> object:
            return DummyOp(name, ins, out, fn)

        return _decorator

    dagster_stub = module_double("dagster")
    dagster_stub.DependencyDefinition = DummyDependencyDefinition
    dagster_stub.Definitions = DummyDefinitions
    dagster_stub.GraphDefinition = DummyGraphDefinition
    dagster_stub.In = lambda: "in"
    dagster_stub.Out = lambda: "out"
    dagster_stub.ScheduleDefinition = DummyScheduleDefinition
    dagster_stub.op = _dummy_op

    monkeypatch.setitem(sys.modules, "dagster", dagster_stub)
    monkeypatch.setattr(dagster_module, "_ensure_dagster", lambda: None)

    compiled = _compile_source(_build_spec("@daily"))
    definitions = DagsterAdapter(export_format="definitions").export(compiled)

    assert isinstance(definitions, DummyDefinitions)
    assert definitions.jobs[0].name == "etl"
    assert definitions.schedules[0].cron_schedule == "@daily"
    assert definitions.schedules[0].job.name == "etl"


@pytest.mark.parametrize(
    ("event_metadata", "run_key"),
    [
        (
            {"event.id": "evt-orders-ready", "event.partition": "2026-01-02"},
            "evt-orders-ready:2026-01-02",
        ),
        ({}, None),
    ],
)
def test_build_dagster_definitions_projects_event_sensor(
    monkeypatch: pytest.MonkeyPatch, event_metadata: dict[str, object], run_key: str | None
) -> None:
    class DummyDependencyDefinition:
        def __init__(self, node: object) -> None:
            self.node = node

    @mutable
    class DummyJob:
        name: object
        node_defs: object
        dependencies: object

    @mutable
    class DummyGraphDefinition:
        name: object
        node_defs: object
        dependencies: object

        def to_job(self, name: object) -> object:
            return DummyJob(name, self.node_defs, self.dependencies)

    class DummyRunRequest:
        def __init__(
            self, run_key: object = None, partition_key: object = None, tags: object = None
        ) -> None:
            self.run_key = run_key
            self.partition_key = partition_key
            self.tags = tags or {}

    @mutable
    class DummySensorDefinition:
        name: object
        evaluation_fn: object
        job: object = None
        job_name: object = None

    @mutable
    class DummyDefinitions:
        jobs: object
        schedules: object = ()
        sensors: object = ()

    def _dummy_op(
        name: object, ins: object = None, out: object = None, tags: object = None
    ) -> object:
        def _decorator(fn: object) -> object:
            _ = ins, out, tags
            return TestNamespace(name=name, fn=fn)

        return _decorator

    dagster_stub = module_double("dagster")
    dagster_stub.DependencyDefinition = DummyDependencyDefinition
    dagster_stub.Definitions = DummyDefinitions
    dagster_stub.GraphDefinition = DummyGraphDefinition
    dagster_stub.In = lambda: "in"
    dagster_stub.Out = lambda: "out"
    dagster_stub.RunRequest = DummyRunRequest
    dagster_stub.SensorDefinition = DummySensorDefinition
    dagster_stub.op = _dummy_op

    monkeypatch.setitem(sys.modules, "dagster", dagster_stub)
    monkeypatch.setattr(dagster_module, "_ensure_dagster", lambda: None)

    spec = (
        pipeline("events")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "trigger.type": "event",
                "trigger.source": "dataset",
                "trigger.event": "orders.ready",
                **event_metadata,
            }
        )
        .steps(extract)
        .build()
    )
    definitions = DagsterAdapter(export_format="definitions").export(_compile_source(spec))

    assert definitions.sensors[0].name == "events_event_sensor"
    assert definitions.sensors[0].job.name == "events"
    # Dagster refuses a sensor given its job twice, as `job` and as `job_name`.
    assert definitions.sensors[0].job_name is None
    request = definitions.sensors[0].evaluation_fn({})
    assert request.run_key == run_key
    assert request.partition_key is None
    assert request.tags["di-effect.trigger.event"] == "orders.ready"


def test_dagster_native_job_export_does_not_route_through_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = DagsterAdapter(export_format="job")
    sentinel = object()

    monkeypatch.setattr(
        dagster_module,
        "build_provider_export_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("unexpected payload build")),
    )
    monkeypatch.setattr(dagster_module, "_build_dagster_job", lambda source: sentinel)

    assert adapter.export(compiled) is sentinel


def test_merge_dagster_definitions_falls_back_without_sdk_merge() -> None:
    class DummyDefinitions:
        def __init__(
            self, jobs: object = (), schedules: object = (), resources: object = None
        ) -> None:
            self.jobs = list(jobs)
            self.schedules = list(schedules)
            self.resources = dict(resources or {})

    first = DummyDefinitions(jobs=["quant"], schedules=["quant_schedule"], resources={"a": 1})
    second = DummyDefinitions(
        jobs=["hot_path"], schedules=["hot_path_schedule"], resources={"b": 2}
    )

    merged = dagster_module.merge_dagster_definitions((first, second))

    assert isinstance(merged, DummyDefinitions)
    assert merged.jobs == ["quant", "hot_path"]
    assert merged.schedules == ["quant_schedule", "hot_path_schedule"]
    assert merged.resources == {"a": 1, "b": 2}
