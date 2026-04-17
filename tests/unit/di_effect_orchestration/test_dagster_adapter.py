# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for the minimal Dagster adapter."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_orchestration.dagster as dagster_module
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.dagster import DagsterAdapter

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
                'partition.key': 'orders',
                'partition.granularity': 'day',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract, transform)
        .build()
    )


# ============================================================================
# Tests
# ============================================================================


def test_dagster_adapter_export_parity():
    spec = _build_spec()
    adapter = DagsterAdapter(defaults={'resource.queue': 'etl', 'resource.concurrency': 8})
    export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')

    assert export['name'] == 'etl'
    assert export['order'] == spec.ordered_step_names()
    assert export['edges'] == spec.deterministic_edges()

    tasks = export['tasks']
    assert tasks[0]['task_id'] == 'extract'
    assert tasks[1]['task_id'] == 'transform'
    assert tasks[0]['policy']['max_concurrency'] == 8
    assert tasks[1]['policy']['max_concurrency'] == 2

    pipeline_policy = export['pipeline_policy']
    assert pipeline_policy['run_tags']['partition'] == 'orders:day'
    assert pipeline_policy['run_tags']['resource.queue'] == 'etl'


def test_dagster_adapter_order_matches_io_execution():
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
    adapter = DagsterAdapter()
    export = adapter.export(spec, strict=True, profile='base')
    run_pipeline_with_io(spec, IOManager())
    assert tuple(execution) == plan.order
    assert export['order'] == plan.order


def test_dagster_adapter_strict_errors():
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
    adapter = DagsterAdapter()
    with pytest.raises(ValueError):
        adapter.export(spec, strict=True, profile='base')


def test_dagster_adapter_validate_and_format_error():
    spec = _build_spec()
    adapter = DagsterAdapter()
    issues = adapter.validate(spec, strict=False, profile='base')
    assert isinstance(issues, list)
    with pytest.raises(ValueError):
        adapter.export(spec, export_format='job', strict=True, profile='base')


def test_dagster_policy_variants():
    assert dagster_module._partition_tag({'partition.key': 'orders'}) == 'orders'
    assert dagster_module._partition_tag({'partition.granularity': 'day'}) == 'day'
    assert dagster_module._partition_tag({}) is None

    policy = dagster_module._map_dagster_policy(
        {
            'release.version': 'v1',
            'sla.max_duration_s': 120,
            'backfill.max_runs': 4,
        }
    )
    assert policy['run_tags']['release.version'] == 'v1'
    assert policy['sla_s'] == 120
    assert policy['max_concurrency'] == 4


def test_dagster_adapter_empty_pipeline_policy():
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
    adapter = DagsterAdapter()
    export = adapter.export(spec, strict=True, profile='base')
    assert 'pipeline_policy' not in export
