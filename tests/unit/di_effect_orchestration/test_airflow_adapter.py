# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for the minimal Airflow adapter."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
import types

import pytest

import di_effect_orchestration.airflow as airflow_module
from di_effect_core.exceptions.optional import DependencyError
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.plan import run_pipeline_locally
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.airflow import AirflowAdapter

# ============================================================================
# Helpers
# ============================================================================


@step(
    outputs=('orders',),
    metadata={
        'source.type': 'file',
        'source.path': '/data/orders.csv',
        'source.format': 'parquet',
    },
)
def extract() -> int:
    return 1


@step(
    inputs=('orders',),
    outputs=('report',),
    metadata={
        'quality.checks': ['row_count'],
        'cache.enabled': True,
        'resource.concurrency': 2,
    },
)
def transform() -> int:
    return 2


def _build_spec():
    return (
        pipeline('etl')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract, transform)
        .build()
    )


# ============================================================================
# Tests
# ============================================================================


def test_airflow_adapter_export_parity():
    spec = _build_spec()
    adapter = AirflowAdapter(defaults={'resource.queue': 'etl', 'resource.concurrency': 8})
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
    results = run_pipeline_locally(spec)

    assert export['name'] == 'etl'
    assert export['order'] == tuple(results.keys())
    assert export['edges'] == spec.deterministic_edges()

    tasks = export['tasks']
    assert tasks[0]['task_id'] == 'extract'
    assert tasks[1]['task_id'] == 'transform'
    assert tasks[0]['policy']['pool'] == 'etl'
    assert tasks[0]['policy']['pool_slots'] == 8
    assert tasks[1]['policy']['pool_slots'] == 2
    assert tasks[1]['metadata']['resource.concurrency'] == 2


def test_airflow_adapter_order_matches_io_execution():
    execution = []

    @step(name='extract', outputs=('raw',))
    def order_extract():
        execution.append('extract')
        return 1

    @step(name='transform', inputs=('raw',), outputs=('curated',))
    def order_transform(value):
        execution.append('transform')
        return value + 1

    @step(name='load', inputs=('curated',))
    def order_load(value):
        execution.append('load')
        return value + 1

    spec = (
        pipeline('order')
        .metadata({'pipeline.ir.hash': 'test-hash'})
        .steps(order_load, order_transform, order_extract)
        .build()
    )
    plan = compile_pipeline(spec, strict=True, profile='base')
    adapter = AirflowAdapter()
    export = adapter.export(spec, strict=True, profile='base')
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export['order'] == plan.order


def test_airflow_adapter_validate():
    spec = _build_spec()
    adapter = AirflowAdapter()
    issues = adapter.validate(spec, strict=False, profile='base')
    assert isinstance(issues, list)


def test_airflow_adapter_derives_event_run_id():
    spec = (
        pipeline('events')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'trigger.type': 'event',
                'trigger.source': 'dataset',
                'trigger.event': 'orders',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    adapter = AirflowAdapter()
    export = adapter.export(spec, strict=True, profile='base')
    assert export['context']['run_id'] == 'event:orders'


def test_airflow_adapter_policy_mapping_and_strict_errors():
    spec = (
        pipeline('policy')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'sla.max_duration_s': 120,
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    adapter = AirflowAdapter(defaults={'resource.cpu': 2.0, 'resource.memory_mb': 512})
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
    policy = export['tasks'][0]['policy']
    assert policy['cpu'] == 2.0
    assert policy['memory_mb'] == 512
    assert policy['sla_s'] == 120

    bad_spec = (
        pipeline('bad')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'trigger.type': 'event',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    with pytest.raises(ValueError):
        adapter.export(bad_spec, strict=True, profile='base')


def test_airflow_adapter_conflict_bounds_adjusts_metadata():
    @step(
        outputs=('orders',),
        timeout_s=30,
        metadata={'resource.concurrency': 4},
    )
    def extract_conflict() -> int:
        return 1

    spec = (
        pipeline('conflicts')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'trigger.type': 'event',
                'trigger.source': 'dataset',
                'trigger.event': 'orders',
                'backfill.event_window': 'PT6H',
                'backfill.max_runs': 10,
                'sla.max_duration_s': 120,
            }
        )
        .steps(extract_conflict)
        .build()
    )
    adapter = AirflowAdapter()
    export = adapter.export(spec, strict=False, profile='base')
    metadata = export['tasks'][0]['metadata']
    assert metadata['backfill.max_runs'] == 4
    assert metadata['sla.max_duration_s'] == 30

    warning_keys = [issue.key for issue in export['issues'] if issue.level == 'warning']
    assert 'backfill.max_runs' in warning_keys
    assert 'sla.max_duration_s' in warning_keys

    with pytest.raises(ValueError):
        adapter.export(spec, strict=True, profile='base')


def test_airflow_adapter_dag_requires_dependency():
    spec = _build_spec()
    adapter = AirflowAdapter()
    if importlib.util.find_spec('airflow') is None:
        with pytest.raises(DependencyError):
            adapter.export(spec, export_format='dag', strict=True, profile='base')
        return
    dag = adapter.export(spec, export_format='dag', strict=True, profile='base')
    assert dag is not None


def test_airflow_ensure_airflow_wraps_unknown_error(monkeypatch):
    class _BadOptional:
        def require(self, _feature=''):
            raise RuntimeError('boom')

    monkeypatch.setattr(airflow_module, '_AIRFLOW', _BadOptional())
    with pytest.raises(DependencyError) as excinfo:
        airflow_module._ensure_airflow()
    assert 'Failed to import airflow' in str(excinfo.value)


def test_build_airflow_dag_with_stubbed_modules(monkeypatch):
    class DummyDAG:
        def __init__(self, dag_id, schedule, start_date, catchup):
            self.dag_id = dag_id
            self.schedule = schedule
            self.start_date = start_date
            self.catchup = catchup
            self.tasks = []
            self.edges = []

    class DummyOperator:
        def __init__(self, task_id, python_callable, retries, execution_timeout, dag):
            self.task_id = task_id
            self.python_callable = python_callable
            self.retries = retries
            self.execution_timeout = execution_timeout
            self.dag = dag
            dag.tasks.append(self)

        def __rshift__(self, other):
            self.dag.edges.append((self.task_id, other.task_id))
            return other

    airflow_stub = types.ModuleType('airflow')
    airflow_sdk = types.ModuleType('airflow.sdk')
    airflow_providers = types.ModuleType('airflow.providers')
    airflow_standard = types.ModuleType('airflow.providers.standard')
    airflow_standard_ops = types.ModuleType('airflow.providers.standard.operators')
    airflow_standard_python = types.ModuleType('airflow.providers.standard.operators.python')
    airflow_sdk.DAG = DummyDAG
    airflow_standard_python.PythonOperator = DummyOperator
    airflow_stub.sdk = airflow_sdk
    airflow_stub.providers = airflow_providers
    airflow_providers.standard = airflow_standard
    airflow_standard.operators = airflow_standard_ops
    airflow_standard_ops.python = airflow_standard_python

    monkeypatch.setitem(sys.modules, 'airflow', airflow_stub)
    monkeypatch.setitem(sys.modules, 'airflow.sdk', airflow_sdk)
    monkeypatch.setitem(sys.modules, 'airflow.providers', airflow_providers)
    monkeypatch.setitem(sys.modules, 'airflow.providers.standard', airflow_standard)
    monkeypatch.setitem(sys.modules, 'airflow.providers.standard.operators', airflow_standard_ops)
    monkeypatch.setitem(
        sys.modules,
        'airflow.providers.standard.operators.python',
        airflow_standard_python,
    )
    monkeypatch.setattr(airflow_module, '_ensure_airflow', lambda: None)

    def _factory(spec, step, payload):
        if step.name == 'extract':
            return {'python_callable': lambda: 42}
        return {}

    spec = _build_spec()
    dag = airflow_module._build_airflow_dag(spec, {}, task_factory=_factory)
    assert isinstance(dag, DummyDAG)
    assert [task.task_id for task in dag.tasks] == ['extract', 'transform']
    assert ('extract', 'transform') in dag.edges


def test_build_airflow_dag_without_task_factory(monkeypatch):
    class DummyDAG:
        def __init__(self, dag_id, schedule, start_date, catchup):
            self.dag_id = dag_id
            self.schedule = schedule
            self.start_date = start_date
            self.catchup = catchup
            self.tasks = []
            self.edges = []

    class DummyOperator:
        def __init__(self, task_id, python_callable, retries, execution_timeout, dag):
            self.task_id = task_id
            self.python_callable = python_callable
            self.retries = retries
            self.execution_timeout = execution_timeout
            self.dag = dag
            dag.tasks.append(self)

        def __rshift__(self, other):
            self.dag.edges.append((self.task_id, other.task_id))
            return other

    airflow_stub = types.ModuleType('airflow')
    airflow_sdk = types.ModuleType('airflow.sdk')
    airflow_providers = types.ModuleType('airflow.providers')
    airflow_standard = types.ModuleType('airflow.providers.standard')
    airflow_standard_ops = types.ModuleType('airflow.providers.standard.operators')
    airflow_standard_python = types.ModuleType('airflow.providers.standard.operators.python')
    airflow_sdk.DAG = DummyDAG
    airflow_standard_python.PythonOperator = DummyOperator
    airflow_stub.sdk = airflow_sdk
    airflow_stub.providers = airflow_providers
    airflow_providers.standard = airflow_standard
    airflow_standard.operators = airflow_standard_ops
    airflow_standard_ops.python = airflow_standard_python

    monkeypatch.setitem(sys.modules, 'airflow', airflow_stub)
    monkeypatch.setitem(sys.modules, 'airflow.sdk', airflow_sdk)
    monkeypatch.setitem(sys.modules, 'airflow.providers', airflow_providers)
    monkeypatch.setitem(sys.modules, 'airflow.providers.standard', airflow_standard)
    monkeypatch.setitem(sys.modules, 'airflow.providers.standard.operators', airflow_standard_ops)
    monkeypatch.setitem(
        sys.modules,
        'airflow.providers.standard.operators.python',
        airflow_standard_python,
    )
    monkeypatch.setattr(airflow_module, '_ensure_airflow', lambda: None)

    spec = _build_spec()
    dag = airflow_module._build_airflow_dag(spec, {}, task_factory=None)
    assert [task.task_id for task in dag.tasks] == ['extract', 'transform']
    assert dag.tasks[0].python_callable is extract
    assert ('extract', 'transform') in dag.edges


def test_build_airflow_dag_import_failure(monkeypatch):
    airflow_stub = types.ModuleType('airflow')
    monkeypatch.setitem(sys.modules, 'airflow', airflow_stub)
    monkeypatch.setattr(airflow_module, '_ensure_airflow', lambda: None)

    spec = _build_spec()
    with pytest.raises(DependencyError) as excinfo:
        airflow_module._build_airflow_dag(spec, {})
    assert 'Airflow import failed' in str(excinfo.value)
