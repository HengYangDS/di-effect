"""Tests for data map diff and impact helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_governance.data_map import compute_data_map_impact
from di_effect_governance.data_map import compute_data_map_upstream
from di_effect_governance.data_map import diff_data_map_snapshots

# ============================================================================
# Helpers
# ============================================================================


def _snapshot_a():
    """Return snapshot a."""
    return {
        'datasets': [
            {
                'id': 'ds://raw',
                'owner': 'team-a',
                'tier': 'silver',
                'schema': {'name': 'raw', 'version': '1'},
                'classification': 'internal',
            },
            {
                'id': 'ds://curated',
                'owner': 'team-a',
                'tier': 'gold',
                'schema': {'name': 'curated', 'version': '1'},
                'classification': 'internal',
            },
        ],
        'lineage': [{'from': 'ds://raw', 'to': 'ds://curated'}],
    }


def _snapshot_b():
    """Return snapshot b."""
    return {
        'datasets': [
            {
                'id': 'ds://raw',
                'owner': 'team-b',
                'tier': 'gold',
                'schema': {'name': 'raw', 'version': '2'},
                'classification': 'pii',
            },
            {
                'id': 'ds://feature',
                'owner': 'team-b',
                'tier': 'gold',
                'schema': {'name': 'feature', 'version': '1'},
                'classification': 'pii',
            },
        ],
        'lineage': [{'from': 'ds://raw', 'to': 'ds://feature'}],
    }


# ============================================================================
# Tests
# ============================================================================


def test_diff_data_map_snapshots_detects_changes():
    diff = diff_data_map_snapshots(_snapshot_a(), _snapshot_b())
    assert diff['datasets.added'] == ['ds://feature']
    assert diff['datasets.removed'] == ['ds://curated']
    assert diff['schema.changed'][0]['id'] == 'ds://raw'
    assert diff['owner.changed'][0]['before'] == 'team-a'
    assert diff['tier.changed'][0]['after'] == 'gold'
    assert diff['classification.changed'][0]['after'] == 'pii'
    assert diff['lineage.added'][0]['to'] == 'ds://feature'
    assert diff['lineage.removed'][0]['to'] == 'ds://curated'


def test_compute_data_map_impact_and_upstream():
    snapshot = {
        'datasets': [
            {'id': 'a'},
            {'id': 'b'},
            {'id': 'c'},
            {'id': 'd'},
        ],
        'lineage': [
            {'from': 'a', 'to': 'b'},
            {'from': 'b', 'to': 'c'},
            {'from': 'a', 'to': 'd'},
        ],
    }
    downstream = compute_data_map_impact(snapshot, 'a')
    assert downstream == ('b', 'c', 'd')
    upstream = compute_data_map_upstream(snapshot, 'c')
    assert upstream == ('a', 'b')


def test_compute_data_map_impact_with_overlap():
    snapshot = {
        'datasets': [{'id': 'a'}, {'id': 'b'}, {'id': 'c'}],
        'lineage': [
            {'from': 'a', 'to': 'b'},
            {'from': 'a', 'to': 'c'},
            {'from': 'c', 'to': 'b'},
        ],
    }
    downstream = compute_data_map_impact(snapshot, 'a')
    assert downstream == ('b', 'c')


def test_compute_data_map_lineage_without_dataset_registry():
    snapshot = {
        'datasets': [],
        'lineage': [
            {'from': 'raw', 'to': 'stage'},
            {'from': 'stage', 'to': 'mart'},
        ],
    }

    assert compute_data_map_impact(snapshot, 'raw') == ('mart', 'stage')
    assert compute_data_map_upstream(snapshot, 'mart') == ('raw', 'stage')


def test_diff_data_map_snapshots_ignores_invalid_entries():
    previous = {
        'datasets': [{'id': 'a'}, {'id': None}, 'bad'],
        'lineage': [{'from': 'a', 'to': 'b'}, {'from': None, 'to': 'c'}, 'bad'],
    }
    current = {
        'datasets': [{'id': 'a'}, {'id': 'b'}],
        'lineage': [{'from': 'a', 'to': 'b'}],
    }
    diff = diff_data_map_snapshots(previous, current)
    assert diff['datasets.added'] == ['b']
    assert diff['datasets.removed'] == []
