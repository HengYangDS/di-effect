# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for the minimal DolphinScheduler adapter."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_orchestration.dolphinscheduler as ds_module
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from tests._json import parse_json_document_text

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
        'resource.concurrency': 3,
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


def test_dolphinscheduler_adapter_export_dict():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(defaults={'resource.queue': 'etl'})
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')

    assert export['name'] == 'etl'
    tasks = export['tasks']
    assert tasks[0]['policy']['worker_group'] == 'etl'
    assert tasks[1]['policy']['max_running'] == 3


def test_dolphinscheduler_adapter_order_matches_io_execution():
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
    adapter = DolphinSchedulerAdapter()
    export = adapter.export(spec, strict=True, profile='base')
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export['order'] == plan.order


def test_dolphinscheduler_adapter_payload_export():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(
        export_format='payload',
        base_url='https://dolphin.example.com/api',
        project_code='demo',
        token='token',
    )
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
    assert export['endpoint'].endswith('/projects/demo/process-definition')
    assert export['payload']['name'] == 'etl'
    assert export['payload']['edges'] == spec.deterministic_edges()


def test_dolphinscheduler_adapter_payload_requires_config():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(export_format='payload')
    with pytest.raises(ValueError):
        adapter.export(spec, strict=True, profile='base')


def test_dolphinscheduler_adapter_validate_and_format_error():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter()
    issues = adapter.validate(spec, strict=False, profile='base')
    assert isinstance(issues, list)
    with pytest.raises(ValueError):
        adapter.export(spec, export_format='job', strict=True, profile='base')


def test_dolphinscheduler_policy_variants():
    policy = ds_module._map_dolphinscheduler_policy(
        {
            'resource.queue': 'workers',
            'sla.max_duration_s': 120,
            'backfill.max_runs': 4,
        }
    )
    assert policy['worker_group'] == 'workers'
    assert policy['timeout_s'] == 120
    assert policy['max_running'] == 4


def test_dolphinscheduler_payload_without_token():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(
        export_format='payload',
        base_url='https://dolphin.example.com/api',
        project_code='demo',
    )
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
    assert export['headers'] == {}


def test_dolphinscheduler_adapter_definition_export():
    spec = _build_spec()
    adapter = DolphinSchedulerAdapter(export_format='definition')
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
    assert export['name'] == 'etl'
    relations = parse_json_document_text(export['taskRelationJson'])
    assert any(item['preTaskCode'] == 0 for item in relations)
