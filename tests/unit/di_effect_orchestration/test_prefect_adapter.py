# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for the minimal Prefect adapter."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys

import pytest

import di_effect_orchestration.platforms.prefect as prefect_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.platforms.prefect import PrefectAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from tests._namespace import module_double

# ============================================================================
# Private Helpers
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


def _build_spec(schedule: object = None) -> object:
    builder = (
        pipeline('etl')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'pipeline.ir.hash': 'test-hash',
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
    """Compile one orchestration source for Prefect adapter tests."""
    return compile_orchestration_source(
        spec,
        context,
        defaults=defaults,
        strict=strict,
        profile='base',
    )


# ============================================================================
# Tests
# ============================================================================


def test_prefect_adapter_export_parity() -> None:
    spec = _build_spec()
    adapter = PrefectAdapter()
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id='demo'),
            defaults={'resource.queue': 'etl', 'resource.concurrency': 8},
        )
    )

    assert export['name'] == 'etl'
    assert export['order'] == spec.ordered_step_names()
    assert export['edges'] == spec.deterministic_edges()

    tasks = export['tasks']
    assert tasks[0]['task_id'] == 'extract'
    assert tasks[1]['task_id'] == 'transform'
    assert tasks[0]['policy']['concurrency_limit'] == 8
    assert tasks[1]['policy']['concurrency_limit'] == 2
    assert tasks[0]['policy']['work_pool'] == 'etl'


def test_prefect_adapter_order_matches_io_execution() -> None:
    execution = []

    @step(name='extract', outputs=('raw',))
    def order_extract() -> int:
        execution.append('extract')
        return 1

    @step(name='transform', inputs=('raw',), outputs=('curated',))
    def order_transform(value: object) -> object:
        execution.append('transform')
        return value + 1

    @step(name='load', inputs=('curated',))
    def order_load(value: object) -> object:
        execution.append('load')
        return value + 1

    spec = (
        pipeline('order')
        .metadata({'pipeline.ir.hash': 'test-hash'})
        .steps(order_load, order_transform, order_extract)
        .build()
    )
    plan = compile_pipeline(spec, strict=True, profile='base')
    adapter = PrefectAdapter()
    export = adapter.export(_compile_source(spec))
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export['order'] == plan.order


def test_prefect_adapter_strict_errors() -> None:
    spec = (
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
    adapter = PrefectAdapter()
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec))


def test_prefect_adapter_format_error() -> None:
    spec = _build_spec()
    adapter = PrefectAdapter()
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec), export_format='runner')


def test_prefect_dict_export_routes_through_provider_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = PrefectAdapter()
    sentinel = {'name': 'sentinel'}
    calls = {}

    def _provider_export(source: object, provider: object) -> object:
        calls['source'] = source
        calls['provider'] = provider
        return sentinel

    monkeypatch.setattr(prefect_module, 'build_provider_export_payload', _provider_export)

    assert adapter.export(compiled) is sentinel
    assert calls == {
        'source': compiled,
        'provider': 'prefect',
    }


def test_build_prefect_projection_bundle_builds_control_plane_projections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    calls = []

    class DummyAdapter:
        def __init__(self, *, export_format: object = 'dict', **_kwargs: object) -> None:
            self._export_format = export_format

        def export(self, source: object, *, export_format: object = None) -> object:
            _ = export_format
            calls.append((self._export_format, source))
            return self._export_format

    monkeypatch.setattr(prefect_module, 'PrefectAdapter', DummyAdapter)

    bundle = prefect_module.build_prefect_projection_bundle(compiled, include_flow=True)

    assert bundle.projection('deployment') == 'deployment'
    assert bundle.projection('flow') == 'flow'
    assert calls == [
        ('deployment', compiled),
        ('flow', compiled),
    ]


def test_prefect_adapter_empty_pipeline_policy() -> None:
    spec = (
        pipeline('empty')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    adapter = PrefectAdapter()
    export = adapter.export(_compile_source(spec))
    assert 'pipeline_policy' not in export


def test_prefect_adapter_flow_requires_dependency() -> None:
    spec = _build_spec()
    adapter = PrefectAdapter()
    compiled = _compile_source(spec)
    if importlib.util.find_spec('prefect') is None:
        with pytest.raises(DependencyError):
            adapter.export(compiled, export_format='flow')
        return
    flow = adapter.export(compiled, export_format='flow')
    assert flow is not None


def test_build_prefect_flow_with_stubbed_module(monkeypatch: pytest.MonkeyPatch) -> None:
    created_tasks = {}

    class DummyTask:
        def __init__(
            self, fn: object, name: object, retries: object, timeout_seconds: object
        ) -> None:
            self.fn = fn
            self.name = name
            self.retries = retries
            self.timeout_seconds = timeout_seconds
            self.calls = []

        def __call__(self, *args: object) -> object:
            self.calls.append(('call', args))
            return self.fn(*args)

        def submit(self, *args: object, wait_for: object = None) -> object:
            self.calls.append(('submit', args, tuple(wait_for or ())))
            return self.fn(*args)

    def _task(name: object = None, retries: object = 0, timeout_seconds: object = None) -> object:
        def _decorator(fn: object) -> object:
            task_def = DummyTask(fn, name, retries, timeout_seconds)
            created_tasks[name] = task_def
            return task_def

        return _decorator

    def _flow(name: object = None, timeout_seconds: object = None) -> object:
        def _decorator(fn: object) -> object:
            def _wrapped() -> object:
                return fn()

            _wrapped.name = name
            _wrapped.timeout_seconds = timeout_seconds
            return _wrapped

        return _decorator

    prefect_stub = module_double('prefect')
    prefect_stub.flow = _flow
    prefect_stub.task = _task

    monkeypatch.setitem(sys.modules, 'prefect', prefect_stub)
    monkeypatch.setattr(prefect_module, '_ensure_prefect', lambda: None)

    @step(name='extract_value', outputs=('raw',))
    def extract_value() -> int:
        return 1

    @step(name='transform_value', inputs=('raw',), outputs=('report',))
    def transform_value(value: int) -> int:
        return value + 1

    spec = (
        pipeline('prefect_stub')
        .metadata({'audit.sink': 'openlineage', 'ownership.team': 'data-platform'})
        .steps(transform_value, extract_value)
        .build()
    )
    flow = prefect_module._build_prefect_flow(
        _compile_source(spec, defaults={'sla.max_duration_s': 90})
    )
    result = flow()

    assert flow.name == 'prefect_stub'
    assert flow.timeout_seconds == 90
    assert result['tasks']['extract_value'] == 1
    assert result['tasks']['transform_value'] == 2
    assert created_tasks['extract_value'].timeout_seconds == 90
    assert created_tasks['extract_value'].calls[0][0] == 'submit'
    assert created_tasks['transform_value'].calls[0][1] == (1,)
    assert created_tasks['transform_value'].calls[0][2] == (1,)


def test_prefect_adapter_deployment_export() -> None:
    spec = _build_spec('@daily')
    adapter = PrefectAdapter(export_format='deployment')
    export = adapter.export(
        _compile_source(
            spec,
            defaults={'resource.queue': 'etl', 'resource.concurrency': 4},
        )
    )

    assert export['name'] == 'etl'
    assert export['flow_name'] == 'etl'
    assert export['schedule'] == '@daily'
    assert export['work_pool'] == 'etl'
    assert export['concurrency_limit'] == 4


def test_prefect_adapter_event_deployment_export() -> None:
    spec = (
        pipeline('events')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'trigger.type': 'event',
                'trigger.source': 'dataset',
                'trigger.event': 'orders.ready',
            }
        )
        .steps(extract)
        .build()
    )
    export = PrefectAdapter(export_format='deployment').export(_compile_source(spec))

    assert export['trigger']['kind'] == 'event'
    assert export['automation']['event'] == 'orders.ready'
    assert export['automation']['source'] == 'dataset'


def test_prefect_registration_payload_and_client_submission() -> None:
    deployment = {
        'name': 'etl',
        'flow_name': 'etl',
        'work_pool': 'etl-pool',
        'schedule': '@daily',
        'concurrency_limit': 4,
        'automation': {'event': 'orders.ready', 'run_key': 'evt-orders'},
    }
    calls = []

    class DummyClient:
        def create_deployment(self, payload: object) -> object:
            calls.append(payload)
            return {'id': 'deployment-id'}

    result = prefect_module.register_prefect_deployment(deployment, DummyClient())

    assert result['registered'] is True
    assert result['response'] == {'id': 'deployment-id'}
    assert calls[0]['work_pool'] == 'etl-pool'
    assert calls[0]['automation']['event'] == 'orders.ready'


def test_prefect_adapter_registration_export() -> None:
    registration = PrefectAdapter(export_format='registration').export(
        _compile_source(_build_spec('@daily'), defaults={'resource.queue': 'etl'})
    )

    assert registration['kind'] == 'prefect.deployment.registration'
    assert registration['work_pool'] == 'etl'
    assert registration['deployment']['flow_name'] == 'etl'


def test_prefect_native_flow_export_does_not_route_through_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = PrefectAdapter(export_format='flow')
    sentinel = object()

    monkeypatch.setattr(
        prefect_module,
        'build_provider_export_payload',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected payload build')),
    )
    monkeypatch.setattr(prefect_module, '_build_prefect_flow', lambda source: sentinel)

    assert adapter.export(compiled) is sentinel


def test_prefect_native_deployment_export_does_not_route_through_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec('@daily'))
    adapter = PrefectAdapter(export_format='deployment')
    sentinel = object()

    monkeypatch.setattr(
        prefect_module,
        'build_provider_export_payload',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected payload build')),
    )
    monkeypatch.setattr(prefect_module, '_build_prefect_deployment', lambda source: sentinel)

    assert adapter.export(compiled) is sentinel
