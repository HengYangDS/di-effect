"""Tests for data map snapshot helpers."""

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step


@step(
    name='transform',
    inputs=('ds://raw/orders',),
    outputs=('ds://curated/orders',),
    metadata={'schema.name': 'orders', 'schema.version': '1'},
)
def transform_orders(data):
    return data


def test_build_data_map_snapshot():
    spec = (
        pipeline(
            'orders_pipeline',
            metadata={
                'catalog.owner': 'team-data',
                'catalog.tier': 'gold',
                'governance.classification': 'pii',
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
