"""Tests for data map snapshot helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.data_map import filter_data_map_snapshot
from di_effect_data.data_map import index_data_map_snapshot
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step

# ============================================================================
# Helpers
# ============================================================================


@step(
    name='transform',
    inputs=('ds://raw/orders',),
    outputs=('ds://curated/orders',),
    metadata={'schema.name': 'orders', 'schema.version': '1'},
)
def transform_orders(data):
    return data


@step(
    name='enrich',
    inputs=('ds://curated/orders',),
    outputs=('ds://feature/orders',),
    metadata={'schema.name': 'features', 'schema.version': '2'},
)
def enrich_orders(data):
    return data


@step(
    name='source_only',
    inputs=(),
    outputs=('ds://raw/only',),
)
def source_only():
    return None


@step(
    name='sink_only',
    inputs=('ds://raw/only',),
    outputs=(),
)
def sink_only(data):
    return data


# ============================================================================
# Tests
# ============================================================================


def test_build_data_map_snapshot():
    spec = (
        pipeline(
            'orders_pipeline',
            metadata={
                'catalog.owner': 'team-data',
                'catalog.tier': 'gold',
                'governance.classification': 'pii',
                'governance.region': 'cn-hk',
                'release.version': '1.0.0',
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-01T00:00:00')
    assert snapshot['release_version'] == '1.0.0'
    assert len(snapshot['lineage']) == 1
    datasets = {item['id']: item for item in snapshot['datasets']}
    assert 'ds://raw/orders' in datasets
    assert 'ds://curated/orders' in datasets
    assert datasets['ds://curated/orders']['schema']['name'] == 'orders'
    assert datasets['ds://curated/orders']['schema']['version'] == '1'
    assert datasets['ds://raw/orders']['outputs'] == ['ds://curated/orders']
    assert datasets['ds://raw/orders']['region'] == 'cn-hk'


def test_build_data_map_snapshot_defaults_and_skips_missing_io():
    spec = pipeline('noop_pipeline').steps(source_only, sink_only).build()
    snapshot = build_data_map_snapshot(spec)
    assert snapshot['snapshot_time']
    assert snapshot['lineage'] == []


def test_build_data_map_snapshot_explicit_release_version():
    spec = pipeline('orders_pipeline').steps(transform_orders).build()
    snapshot = build_data_map_snapshot(
        spec, snapshot_time='2026-01-01T00:00:00', release_version='2.0.0'
    )
    assert snapshot['release_version'] == '2.0.0'


def test_build_data_map_snapshot_release_version_none():
    spec = (
        pipeline('orders_pipeline', metadata={'release.version': None})
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-01T00:00:00')
    assert 'release_version' not in snapshot


def test_build_data_map_snapshot_overrides_and_multi_specs():
    spec_a = (
        pipeline('pipeline_a', metadata={'release.version': '1.0.0'})
        .steps(transform_orders)
        .build()
    )
    spec_b = (
        pipeline('pipeline_b', metadata={'release.version': '2.0.0'}).steps(enrich_orders).build()
    )
    snapshot = build_data_map_snapshot(
        (spec_a, spec_b),
        dataset_overrides={
            'ds://raw/orders': {
                'owner': 'override-team',
                'tier': 'silver',
                'classification': 'internal',
                'schema': {'name': 'raw-orders', 'version': 'v1'},
            }
        },
        snapshot_time='2026-01-01T00:00:00',
    )
    assert 'release_version' not in snapshot
    datasets = {item['id']: item for item in snapshot['datasets']}
    overridden = datasets['ds://raw/orders']
    assert overridden['owner'] == 'override-team'
    assert overridden['tier'] == 'silver'
    assert overridden['classification'] == 'internal'
    assert overridden['schema']['name'] == 'raw-orders'
    assert datasets['ds://raw/orders']['outputs'] == ['ds://curated/orders']
    assert datasets['ds://curated/orders']['inputs'] == ['ds://raw/orders']
    assert datasets['ds://curated/orders']['outputs'] == ['ds://feature/orders']
    assert datasets['ds://feature/orders']['inputs'] == ['ds://curated/orders']


def test_filter_data_map_snapshot():
    spec = (
        pipeline(
            'orders_pipeline',
            metadata={
                'catalog.owner': 'team-data',
                'catalog.tier': 'gold',
                'governance.classification': 'pii',
                'governance.region': 'cn-hk',
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-01T00:00:00')
    filtered = filter_data_map_snapshot(snapshot, owner='team-data', tier='gold')
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, classification='pii')
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, region='cn-hk')
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, owner='other')
    assert filtered == ()

    filtered = filter_data_map_snapshot(snapshot, tier='silver')
    assert filtered == ()
    filtered = filter_data_map_snapshot(snapshot, region='us')
    assert filtered == ()
    filtered = filter_data_map_snapshot(snapshot, classification='confidential')
    assert filtered == ()


def test_filter_data_map_snapshot_text_query():
    spec = pipeline('orders_pipeline').steps(transform_orders).build()
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-01T00:00:00')
    filtered = filter_data_map_snapshot(snapshot, text='raw')
    assert any(item['id'] == 'ds://raw/orders' for item in filtered)


def test_filter_data_map_snapshot_skips_invalid_items():
    snapshot = {
        'datasets': [
            'bad',
            {'id': 'ds://ok', 'owner': 'team', 'tier': 'gold', 'classification': 'pii'},
        ],
    }
    filtered = filter_data_map_snapshot(snapshot, owner='team')
    assert len(filtered) == 1
    assert filtered[0]['id'] == 'ds://ok'


def test_index_data_map_snapshot():
    spec = (
        pipeline(
            'orders_pipeline',
            metadata={
                'catalog.owner': 'team-data',
                'catalog.tier': 'gold',
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-01T00:00:00')
    index = index_data_map_snapshot(snapshot)
    assert 'ds://raw/orders' in index
    assert 'ds://curated/orders' in index


def test_index_data_map_snapshot_invalid_payload():
    assert index_data_map_snapshot({'datasets': 'bad'}) == {}
    assert index_data_map_snapshot({'datasets': [1, {'id': None}]}) == {}
    assert index_data_map_snapshot({'datasets': None}) == {}


def test_build_data_map_snapshot_requires_specs():
    with pytest.raises(ValueError):
        build_data_map_snapshot((), snapshot_time='2026-01-01T00:00:00')


def test_filter_data_map_snapshot_invalid_payload():
    assert filter_data_map_snapshot({'datasets': None}) == ()
