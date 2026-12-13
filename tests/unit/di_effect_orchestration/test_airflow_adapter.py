"""Tests for the minimal Airflow adapter."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys

import pytest

import di_effect_orchestration.platforms.airflow as airflow_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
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
def transform() -> int:
    return 2


def _build_spec() -> object:
    return (
        pipeline("etl")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
            }
        )
        .steps(extract, transform)
        .build()
    )


def _compile_source(
    spec: object, *, context: object = None, strict: object = True, defaults: object = None
) -> object:
    """Compile one orchestration source for Airflow adapter tests."""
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


def test_airflow_adapter_export_parity() -> None:
    spec = _build_spec()
    adapter = AirflowAdapter()
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id="demo"),
            defaults={"resource.queue": "etl", "resource.concurrency": 8},
        )
    )
    results = run_pipeline_locally(spec)

    assert export["name"] == "etl"
    assert export["order"] == tuple(results.keys())
    assert export["edges"] == spec.edges

    tasks = export["tasks"]
    assert tasks[0]["task_id"] == "extract"
    assert tasks[1]["task_id"] == "transform"
    assert tasks[0]["policy"]["pool"] == "etl"
    assert tasks[0]["policy"]["pool_slots"] == 8
    assert tasks[1]["policy"]["pool_slots"] == 2
    assert tasks[1]["metadata"]["resource.concurrency"] == 2


def test_airflow_dict_export_routes_through_provider_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = AirflowAdapter()
    sentinel = {"name": "sentinel"}
    calls = {}

    def _provider_export(source: object, provider: object) -> object:
        calls["source"] = source
        calls["provider"] = provider
        return sentinel

    monkeypatch.setattr(airflow_module, "build_provider_export_payload", _provider_export)

    assert adapter.export(compiled) is sentinel
    assert calls == {
        "source": compiled,
        "provider": "airflow",
    }


def test_build_airflow_projection_bundle_builds_named_projections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    calls = []
    task_factory = object()

    class DummyAdapter:
        def __init__(
            self,
            *,
            export_format: object = "dict",
            task_factory: object = None,
            **_kwargs: object,
        ) -> None:
            self._export_format = export_format
            self._task_factory = task_factory

        def export(self, source: object, *, export_format: object = None) -> object:
            _ = export_format
            calls.append((self._export_format, source, self._task_factory))
            return self._export_format

    monkeypatch.setattr(airflow_module, "AirflowAdapter", DummyAdapter)

    bundle = airflow_module.build_airflow_projection_bundle(compiled, task_factory=task_factory)

    assert bundle.projection("payload") == "dict"
    assert bundle.projection("dag") == "dag"
    assert calls == [
        ("dict", compiled, None),
        ("dag", compiled, task_factory),
    ]


def test_airflow_adapter_order_matches_io_execution() -> None:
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
    adapter = AirflowAdapter()
    export = adapter.export(_compile_source(spec))
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export["order"] == plan.order


def test_airflow_adapter_derives_event_run_id() -> None:
    spec = (
        pipeline("events")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "trigger.type": "event",
                "trigger.source": "dataset",
                "trigger.event": "orders",
                "event.id": "evt-orders-ready",
                "event.partition": "2026-01-02",
            }
        )
        .steps(extract)
        .build()
    )
    adapter = AirflowAdapter()
    export = adapter.export(_compile_source(spec))
    assert export["context"]["run_id"] == "evt-orders-ready:2026-01-02"


def test_airflow_adapter_policy_mapping_and_strict_errors() -> None:
    spec = (
        pipeline("policy")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "sla.max_duration_s": 120,
            }
        )
        .steps(extract)
        .build()
    )
    adapter = AirflowAdapter()
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id="demo"),
            defaults={"resource.cpu": 2.0, "resource.memory_mb": 512},
        )
    )
    policy = export["tasks"][0]["policy"]
    assert policy["cpu"] == 2.0
    assert policy["memory_mb"] == 512
    assert policy["sla_s"] == 120

    bad_spec = (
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
    with pytest.raises(ValueError):
        adapter.export(_compile_source(bad_spec))


def test_airflow_adapter_conflict_bounds_adjusts_metadata() -> None:
    @step(
        outputs=("orders",),
        timeout_s=30,
        metadata={"resource.concurrency": 4},
    )
    def extract_conflict() -> int:
        return 1

    spec = (
        pipeline("conflicts")
        .metadata(
            {
                "audit.sink": "openlineage",
                "ownership.team": "data-platform",
                "trigger.type": "event",
                "trigger.source": "dataset",
                "trigger.event": "orders",
                "backfill.event_window": "PT6H",
                "backfill.max_runs": 10,
                "sla.max_duration_s": 120,
            }
        )
        .steps(extract_conflict)
        .build()
    )
    adapter = AirflowAdapter()
    export = adapter.export(_compile_source(spec, strict=False))
    metadata = export["tasks"][0]["metadata"]
    assert metadata["backfill.max_runs"] == 4
    assert metadata["sla.max_duration_s"] == 30

    warning_keys = [issue.key for issue in export["issues"] if issue.level == "warning"]
    assert "backfill.max_runs" in warning_keys
    assert "sla.max_duration_s" in warning_keys

    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec))


def test_airflow_adapter_dag_requires_dependency() -> None:
    spec = _build_spec()
    adapter = AirflowAdapter()
    compiled = _compile_source(spec)
    if importlib.util.find_spec("airflow") is None:
        with pytest.raises(DependencyError):
            adapter.export(compiled, export_format="dag")
        return
    dag = adapter.export(compiled, export_format="dag")
    assert dag is not None


def test_build_airflow_dag_with_stubbed_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDAG:
        def __init__(
            self, dag_id: object, schedule: object, start_date: object, catchup: object
        ) -> None:
            self.dag_id = dag_id
            self.schedule = schedule
            self.start_date = start_date
            self.catchup = catchup
            self.tasks = []
            self.edges = []

    class DummyOperator:
        def __init__(
            self,
            task_id: object,
            python_callable: object,
            retries: object,
            execution_timeout: object,
            dag: object,
            pool: object = None,
            pool_slots: object = None,
            inlets: object = None,
            outlets: object = None,
        ) -> None:
            self.task_id = task_id
            self.python_callable = python_callable
            self.retries = retries
            self.execution_timeout = execution_timeout
            self.dag = dag
            self.pool = pool
            self.pool_slots = pool_slots
            self.inlets = inlets
            self.outlets = outlets
            dag.tasks.append(self)

        def __rshift__(self, other: object) -> object:
            self.dag.edges.append((self.task_id, other.task_id))
            return other

    airflow_stub = module_double("airflow")
    airflow_sdk = module_double("airflow.sdk")
    airflow_providers = module_double("airflow.providers")
    airflow_standard = module_double("airflow.providers.standard")
    airflow_standard_ops = module_double("airflow.providers.standard.operators")
    airflow_standard_python = module_double("airflow.providers.standard.operators.python")
    airflow_sdk.DAG = DummyDAG
    airflow_standard_python.PythonOperator = DummyOperator
    airflow_stub.sdk = airflow_sdk
    airflow_stub.providers = airflow_providers
    airflow_providers.standard = airflow_standard
    airflow_standard.operators = airflow_standard_ops
    airflow_standard_ops.python = airflow_standard_python

    monkeypatch.setitem(sys.modules, "airflow", airflow_stub)
    monkeypatch.setitem(sys.modules, "airflow.sdk", airflow_sdk)
    monkeypatch.setitem(sys.modules, "airflow.providers", airflow_providers)
    monkeypatch.setitem(sys.modules, "airflow.providers.standard", airflow_standard)
    monkeypatch.setitem(sys.modules, "airflow.providers.standard.operators", airflow_standard_ops)
    monkeypatch.setitem(
        sys.modules,
        "airflow.providers.standard.operators.python",
        airflow_standard_python,
    )
    monkeypatch.setattr(airflow_module, "_ensure_airflow", lambda: None)

    task_factory_calls = []

    def _factory(source: object, task: object) -> object:
        task_factory_calls.append((source, task.name))
        if task.name == "extract":
            return {"python_callable": lambda: 42}
        return {}

    compiled = _compile_source(
        _build_spec(),
        defaults={"resource.queue": "etl", "resource.concurrency": 8},
    )
    dag = airflow_module._build_airflow_dag(compiled, task_factory=_factory)
    assert isinstance(dag, DummyDAG)
    assert [task.task_id for task in dag.tasks] == ["extract", "transform"]
    assert dag.tasks[0].pool == "etl"
    assert dag.tasks[0].pool_slots == 8
    assert dag.tasks[1].pool_slots == 2
    assert ("extract", "transform") in dag.edges
    assert task_factory_calls == [
        (compiled, "extract"),
        (compiled, "transform"),
    ]


def test_build_airflow_dag_without_task_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDAG:
        def __init__(
            self, dag_id: object, schedule: object, start_date: object, catchup: object
        ) -> None:
            self.dag_id = dag_id
            self.schedule = schedule
            self.start_date = start_date
            self.catchup = catchup
            self.tasks = []
            self.edges = []

    class DummyOperator:
        def __init__(
            self,
            task_id: object,
            python_callable: object,
            retries: object,
            execution_timeout: object,
            dag: object,
        ) -> None:
            self.task_id = task_id
            self.python_callable = python_callable
            self.retries = retries
            self.execution_timeout = execution_timeout
            self.dag = dag
            dag.tasks.append(self)

        def __rshift__(self, other: object) -> object:
            self.dag.edges.append((self.task_id, other.task_id))
            return other

    airflow_stub = module_double("airflow")
    airflow_sdk = module_double("airflow.sdk")
    airflow_providers = module_double("airflow.providers")
    airflow_standard = module_double("airflow.providers.standard")
    airflow_standard_ops = module_double("airflow.providers.standard.operators")
    airflow_standard_python = module_double("airflow.providers.standard.operators.python")
    airflow_sdk.DAG = DummyDAG
    airflow_standard_python.PythonOperator = DummyOperator
    airflow_stub.sdk = airflow_sdk
    airflow_stub.providers = airflow_providers
    airflow_providers.standard = airflow_standard
    airflow_standard.operators = airflow_standard_ops
    airflow_standard_ops.python = airflow_standard_python

    monkeypatch.setitem(sys.modules, "airflow", airflow_stub)
    monkeypatch.setitem(sys.modules, "airflow.sdk", airflow_sdk)
    monkeypatch.setitem(sys.modules, "airflow.providers", airflow_providers)
    monkeypatch.setitem(sys.modules, "airflow.providers.standard", airflow_standard)
    monkeypatch.setitem(sys.modules, "airflow.providers.standard.operators", airflow_standard_ops)
    monkeypatch.setitem(
        sys.modules,
        "airflow.providers.standard.operators.python",
        airflow_standard_python,
    )
    monkeypatch.setattr(airflow_module, "_ensure_airflow", lambda: None)

    compiled = _compile_source(_build_spec())
    dag = airflow_module._build_airflow_dag(compiled, task_factory=None)
    assert [task.task_id for task in dag.tasks] == ["extract", "transform"]
    assert dag.tasks[0].python_callable is extract
    assert ("extract", "transform") in dag.edges


def test_build_airflow_dag_import_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    airflow_stub = module_double("airflow")
    monkeypatch.setitem(sys.modules, "airflow", airflow_stub)
    monkeypatch.setattr(airflow_module, "_ensure_airflow", lambda: None)

    spec = _build_spec()
    compiled = _compile_source(spec)
    with pytest.raises(DependencyError) as excinfo:
        airflow_module._build_airflow_dag(compiled)
    assert "Airflow import failed" in str(excinfo.value)


def test_airflow_native_dag_export_does_not_route_through_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = AirflowAdapter(export_format="dag")
    sentinel = object()

    monkeypatch.setattr(
        airflow_module,
        "build_provider_export_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("unexpected payload build")),
    )
    monkeypatch.setattr(airflow_module, "_build_airflow_dag", lambda source, **_kwargs: sentinel)

    assert adapter.export(compiled) is sentinel


def test_airflow_adapter_projects_the_plan_schedule(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDAG:
        def __init__(
            self, dag_id: object, schedule: object, start_date: object, catchup: object
        ) -> None:
            self.dag_id = dag_id
            self.schedule = schedule
            self.tasks = []
            self.edges = []

    class DummyOperator:
        def __init__(
            self,
            task_id: object,
            python_callable: object,
            retries: object,
            execution_timeout: object,
            dag: object,
            pool: object = None,
            pool_slots: object = None,
            inlets: object = None,
            outlets: object = None,
        ) -> None:
            self.task_id = task_id
            self.python_callable = python_callable
            self.retries = retries
            self.execution_timeout = execution_timeout
            self.dag = dag
            self.pool = pool
            self.pool_slots = pool_slots
            self.inlets = inlets
            self.outlets = outlets
            dag.tasks.append(self)

        def __rshift__(self, other: object) -> object:
            self.dag.edges.append((self.task_id, other.task_id))
            return other

    airflow_stub = module_double("airflow")
    airflow_sdk = module_double("airflow.sdk")
    airflow_providers = module_double("airflow.providers")
    airflow_standard = module_double("airflow.providers.standard")
    airflow_standard_ops = module_double("airflow.providers.standard.operators")
    airflow_standard_python = module_double("airflow.providers.standard.operators.python")
    airflow_sdk.DAG = DummyDAG
    airflow_standard_python.PythonOperator = DummyOperator
    airflow_stub.sdk = airflow_sdk
    airflow_stub.providers = airflow_providers
    airflow_providers.standard = airflow_standard
    airflow_standard.operators = airflow_standard_ops
    airflow_standard_ops.python = airflow_standard_python
    for name, module in (
        ("airflow", airflow_stub),
        ("airflow.sdk", airflow_sdk),
        ("airflow.providers", airflow_providers),
        ("airflow.providers.standard", airflow_standard),
        ("airflow.providers.standard.operators", airflow_standard_ops),
        ("airflow.providers.standard.operators.python", airflow_standard_python),
    ):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(airflow_module, "_ensure_airflow", lambda: None)

    spec = pipeline("scheduled").schedule("0 3 * * *").steps(extract).build()
    dag = airflow_module._build_airflow_dag(_compile_source(spec))

    assert isinstance(dag, DummyDAG)
    assert dag.schedule == "0 3 * * *"
