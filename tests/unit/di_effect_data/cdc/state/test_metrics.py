"""Tests for CDC metric helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_data.cdc.state.metrics import compute_cdc_metrics

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_events() -> List[Dict[str, object]]:
    return [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T00:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-01T00:00:01',
            'payload': {'order_id': 1, 'amount': 10.0},
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 10,
        },
        {
            'pk': '1',
            'op': 'u',
            'source_ts': '2026-01-01T00:01:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-01T00:01:01',
            'payload': {'order_id': 1, 'amount': 15.0},
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 20,
        },
    ]


# ============================================================================
# Tests
# ============================================================================


def test_compute_cdc_metrics_returns_lag_and_counts() -> None:
    metrics = compute_cdc_metrics(_sample_events())
    assert metrics['events_total'] == 2
    assert metrics['ops']['c'] == 1
    assert metrics['ops']['u'] == 1
    assert metrics['lag_seconds']['min'] == 1
    assert metrics['binlog']['files']['mysql-bin.000001'] == 2


def test_compute_cdc_metrics_empty_and_no_binlog() -> None:
    assert compute_cdc_metrics([]) == {}
    events = [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T00:00:00',
            'ingest_ts': '2026-01-01T00:00:05',
            'source_seq': 2,
            'payload': {'order_id': 1},
        },
        {
            'pk': '1',
            'op': 'u',
            'source_ts': '2026-01-01T00:00:10',
            'ingest_ts': '2026-01-01T00:00:11',
            'source_seq': 1,
            'payload': {'order_id': 1, 'amount': 2},
            'log_pos': 'not-int',
        },
    ]
    metrics = compute_cdc_metrics(events)
    assert 'binlog' not in metrics
    assert metrics['source_seq']['monotonic'] is False
