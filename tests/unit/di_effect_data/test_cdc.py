"""Tests for CDC helpers."""

from di_effect_data.cdc import build_checkpoint
from di_effect_data.cdc import build_watermark
from di_effect_data.cdc import compute_cdc_metrics
from di_effect_data.cdc import merge_cdc_events
from di_effect_data.cdc import normalize_cdc_event


def _sample_events():
    return [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T00:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-01T00:00:01',
            'after': {'order_id': 1, 'amount': 10.0},
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 10,
        },
        {
            'pk': '1',
            'op': 'u',
            'source_ts': '2026-01-01T00:01:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-01T00:01:01',
            'after': {'order_id': 1, 'amount': 15.0},
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 20,
        },
    ]


def test_normalize_cdc_event_populates_fields():
    event = _sample_events()[0]
    normalized = normalize_cdc_event(event)
    assert normalized['op_type'] == 'c'
    assert normalized['op_ts'] == event['source_ts']
    assert normalized['source_seq'] == 1
    assert normalized['hash'].startswith('sha256:')


def test_merge_cdc_events_idempotent():
    events = _sample_events()
    duplicate = dict(events[-1])
    events.append(duplicate)
    rows = merge_cdc_events(events)
    assert len(rows) == 2
    assert rows[-1]['is_current'] is True


def test_build_checkpoint_uses_last_event():
    events = _sample_events()
    checkpoint = build_checkpoint(events, table='orders')
    assert checkpoint['table'] == 'orders'
    assert checkpoint['last_source_seq'] == 2
    assert checkpoint['last_source_ts'] == '2026-01-01T00:01:00'
    assert checkpoint['last_binlog_file'] == 'mysql-bin.000001'


def test_build_watermark_uses_last_event():
    events = _sample_events()
    watermark = build_watermark(events, job='cdc', table_name='orders')
    assert watermark['job'] == 'cdc'
    assert watermark['table_name'] == 'orders'
    assert watermark['event_time'] == '2026-01-01T00:01:00'
    assert watermark['updated_at'] == '2026-01-01T00:01:01'


def test_compute_cdc_metrics_returns_lag_and_counts():
    metrics = compute_cdc_metrics(_sample_events())
    assert metrics['events_total'] == 2
    assert metrics['ops']['c'] == 1
    assert metrics['ops']['u'] == 1
    assert metrics['lag_seconds']['min'] == 1
    assert metrics['binlog']['files']['mysql-bin.000001'] == 2
