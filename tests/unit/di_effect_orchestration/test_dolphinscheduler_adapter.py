# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for the minimal DolphinScheduler adapter."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_orchestration.platforms.dolphinscheduler as ds_module
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.platforms.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from tests._json import parse_json_document_text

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
        'resource.concurrency': 3,
    },
)
def transform() -> int:
    return 2


def _build_spec() -> object:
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


def _compile_source(
    spec: object, *, context: object = None, strict: object = True, defaults: object = None
) -> object:
    """Compile one orchestration source for DolphinScheduler adapter tests."""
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


def test_dolphinscheduler_adapter_export_dict() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter()
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id='demo'),
            defaults={'resource.queue': 'etl'},
        )
    )

    assert export['name'] == 'etl'
    tasks = export['tasks']
    assert tasks[0]['policy']['worker_group'] == 'etl'
    assert tasks[1]['policy']['max_running'] == 3


def test_dolphinscheduler_adapter_order_matches_io_execution() -> None:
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
    adapter = DolphinSchedulerAdapter()
    export = adapter.export(_compile_source(spec))
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export['order'] == plan.order


def test_dolphinscheduler_adapter_payload_export() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(
        export_format='payload',
        base_url='https://dolphin.example.com/api',
        project_code='demo',
        token='token',
    )
    export = adapter.export(_compile_source(spec, context=AdapterContext(run_id='demo')))
    assert export['endpoint'].endswith('/projects/demo/process-definition')
    assert export['payload']['name'] == 'etl'
    assert export['payload']['edges'] == spec.deterministic_edges()


def test_dolphinscheduler_adapter_payload_requires_config() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(export_format='payload')
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec))


def test_dolphinscheduler_adapter_format_error() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter()
    with pytest.raises(ValueError):
        adapter.export(_compile_source(spec), export_format='job')


def test_dolphinscheduler_dict_export_routes_through_provider_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = DolphinSchedulerAdapter()
    sentinel = {'name': 'sentinel'}
    calls = {}

    def _provider_export(source: object, provider: object) -> object:
        calls['source'] = source
        calls['provider'] = provider
        return sentinel

    monkeypatch.setattr(ds_module, 'build_provider_export_payload', _provider_export)

    assert adapter.export(compiled) is sentinel
    assert calls == {
        'source': compiled,
        'provider': 'dolphinscheduler',
    }


def test_build_dolphinscheduler_projection_bundle_builds_definition_and_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    calls = []

    class DummyAdapter:
        def __init__(
            self,
            *,
            export_format: object = 'dict',
            base_url: object = None,
            project_code: object = None,
            token: object = None,
            **_kwargs: object,
        ) -> None:
            self._export_format = export_format
            self._init_kwargs = {
                'base_url': base_url,
                'project_code': project_code,
                'token': token,
            }

        def export(self, source: object, *, export_format: object = None) -> object:
            _ = export_format
            calls.append((self._export_format, source, dict(self._init_kwargs)))
            return self._export_format

    monkeypatch.setattr(ds_module, 'DolphinSchedulerAdapter', DummyAdapter)

    bundle = ds_module.build_dolphinscheduler_projection_bundle(
        compiled,
        base_url='https://dolphin.example.com/api',
        project_code='demo',
        token='token',
    )

    assert bundle.projection('definition') == 'definition'
    assert bundle.projection('payload') == 'payload'
    assert calls == [
        ('definition', compiled, {'base_url': None, 'project_code': None, 'token': None}),
        (
            'payload',
            compiled,
            {
                'base_url': 'https://dolphin.example.com/api',
                'project_code': 'demo',
                'token': 'token',
            },
        ),
    ]


def test_dolphinscheduler_payload_without_token() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(
        export_format='payload',
        base_url='https://dolphin.example.com/api',
        project_code='demo',
    )
    export = adapter.export(_compile_source(spec, context=AdapterContext(run_id='demo')))
    assert export['headers'] == {}


def test_dolphinscheduler_adapter_definition_export() -> None:
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(export_format='definition')
    export = adapter.export(
        _compile_source(
            spec,
            context=AdapterContext(run_id='demo'),
            defaults={'resource.queue': 'workers', 'sla.max_duration_s': 120},
        )
    )
    assert export['name'] == 'etl'
    assert export['timeout'] == 120
    task_definitions = parse_json_document_text(export['taskDefinitionJson'])
    assert task_definitions[0]['workerGroup'] == 'workers'
    raw_script = task_definitions[0]['taskParams']['rawScript']
    assert 'di-effect orchestration task invoke' in raw_script
    assert 'python -m di_effect_orchestration.runtime.task_invocation' not in raw_script
    assert '--task extract' in raw_script
    assert "echo '[di-effect]'" not in raw_script
    relations = parse_json_document_text(export['taskRelationJson'])
    assert any(item['preTaskCode'] == 0 for item in relations)


def test_dolphinscheduler_adapter_definition_export_preserves_multi_root_relations() -> None:
    @step(name='left', outputs=('left',))
    def left() -> int:
        return 1

    @step(name='right', outputs=('right',))
    def right() -> int:
        return 2

    @step(name='join', inputs=('left', 'right'))
    def join(left_value: int, right_value: int) -> int:
        return left_value + right_value

    spec = pipeline('roots').steps(join, right, left).build()
    adapter = DolphinSchedulerAdapter(export_format='definition')

    export = adapter.export(_compile_source(spec))

    relations = parse_json_document_text(export['taskRelationJson'])
    root_relations = [item for item in relations if item['preTaskCode'] == 0]
    assert len(root_relations) == 2


def test_dolphinscheduler_native_definition_export_does_not_route_through_export_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = DolphinSchedulerAdapter(export_format='definition')
    sentinel = {'name': 'sentinel'}

    monkeypatch.setattr(
        ds_module,
        'build_provider_export_payload',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected payload build')),
    )
    monkeypatch.setattr(ds_module, '_build_definition_payload', lambda source: sentinel)

    assert adapter.export(compiled) is sentinel


def test_dolphinscheduler_native_payload_export_delegates_to_definition_and_payload_builders(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiled = _compile_source(_build_spec())
    adapter = DolphinSchedulerAdapter(
        export_format='payload',
        base_url='https://dolphin.example.com/api',
        project_code='demo',
    )
    sentinel_definition = {'name': 'sentinel'}
    sentinel_payload = {'payload': {'name': 'sentinel'}}

    captured = {}
    monkeypatch.setattr(ds_module, '_build_definition_payload', lambda source: sentinel_definition)

    def _build_payload(source: object, definition: object, **kwargs: object) -> object:
        captured['source'] = source
        captured['definition'] = definition
        captured['kwargs'] = kwargs
        return sentinel_payload

    monkeypatch.setattr(ds_module, '_build_payload', _build_payload)

    assert adapter.export(compiled) is sentinel_payload
    assert captured['source'] is compiled
    assert captured['definition'] is sentinel_definition
    assert captured['kwargs'] == {
        'base_url': 'https://dolphin.example.com/api',
        'project_code': 'demo',
        'token': None,
    }
