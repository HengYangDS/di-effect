"""Tests for CDC helpers."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.events import normalize_cdc_event
from di_effect_data.cdc.events import payload_hash
from di_effect_data.cdc.events import payload_text
from di_effect_data.cdc.metrics import compute_cdc_metrics
from di_effect_data.cdc.zipper import FAR_FUTURE_TS
from di_effect_data.cdc.zipper import apply_cdc_events
from di_effect_data.cdc.zipper import build_zipper_row
from di_effect_data.cdc.zipper import merge_cdc_events

# ============================================================================
# Helpers
# ============================================================================


def _sample_events():
    """Sample events."""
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


def test_normalize_cdc_event_populates_fields():
    event = _sample_events()[0]
    normalized = normalize_cdc_event(event)
    assert normalized['op'] == 'c'
    assert normalized['source_ts'] == event['source_ts']
    assert normalized['source_seq'] == 1
    assert normalized['payload'] == event['payload']
    assert normalized['hash'].startswith('sha256:')
    assert 'op_type' not in normalized
    assert 'op_ts' not in normalized


def test_normalize_cdc_event_errors():
    with pytest.raises(ValueError):
        normalize_cdc_event({'op': 'c', 'source_ts': '2026-01-01T00:00:00', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event(
            {'pk': '1', 'op': 'x', 'source_ts': '2026-01-01T00:00:00', 'payload': {}}
        )
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'op': 'c', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'source_ts': '2026-01-01T00:00:00', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00'})
    base = {'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00', 'payload': {}}
    deprecated_cases = [
        ('op_type', 'c'),
        ('op_ts', '2026-01-01T00:00:00'),
        ('payload_hash', 'sha256:deadbeef'),
        ('after', {'order_id': 1}),
        ('before', {'order_id': 1}),
        ('data', {'order_id': 1}),
        ('ts', '2026-01-01T00:00:00'),
    ]
    for key, value in deprecated_cases:
        with pytest.raises(ValueError, match='deprecated'):
            normalize_cdc_event(dict(base, **{key: value}))


def test_payload_text_and_hash():
    payload = {'b': 1, 'a': 2}
    assert payload_text(payload) == json.dumps(payload, sort_keys=True)
    assert payload_text('payload') == 'payload'
    digest = payload_hash(payload)
    assert digest.startswith('sha256:')


def test_merge_cdc_events_idempotent():
    events = _sample_events()
    duplicate = dict(events[-1])
    events.append(duplicate)
    rows = merge_cdc_events(events)
    assert len(rows) == 2
    assert rows[-1]['is_current'] is True


def test_merge_cdc_events_delete_and_payload_sources():
    events = [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T00:00:00',
            'payload': {'order_id': 1, 'amount': 10.0},
        },
        {
            'pk': '1',
            'op': 'u',
            'source_ts': '2026-01-01T00:01:00',
            'payload': {'order_id': 1, 'amount': 10.0},
        },
        {
            'pk': '1',
            'op': 'd',
            'source_ts': '2026-01-01T00:02:00',
            'payload': None,
        },
    ]
    rows = merge_cdc_events(events)
    assert rows[-1]['op'] == 'd'
    assert rows[-1]['is_current'] is True


def test_apply_cdc_events_bootstrap_and_update():
    events = _sample_events()
    rows = apply_cdc_events([], events[:1])
    assert len(rows) == 1
    assert rows[0]['version'] == 1
    assert rows[0]['valid_to_ts'] == FAR_FUTURE_TS
    updated = apply_cdc_events(rows, events[1:])
    assert len(updated) == 2
    assert updated[0]['is_current'] is False
    assert updated[0]['valid_to_ts'] == events[1]['source_ts']
    assert updated[-1]['version'] == 2
    assert updated[-1]['is_current'] is True


def test_apply_cdc_events_deletes_current_row():
    events = [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T00:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-01T00:00:01',
            'payload': {'order_id': 1, 'amount': 10.0},
        },
        {
            'pk': '1',
            'op': 'd',
            'source_ts': '2026-01-01T00:02:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-01T00:02:01',
        },
    ]
    rows = apply_cdc_events([], events)
    assert len(rows) == 2
    assert rows[-1]['op'] == 'd'
    assert rows[-1]['is_current'] is True


def test_build_zipper_row_without_hash():
    row = build_zipper_row(
        '1',
        '{}',
        source_ts='2026-01-01T00:00:00',
        source_seq=1,
        ingest_ts='2026-01-01T00:00:01',
        op='c',
        version=1,
        valid_to_ts='2099-12-31T23:59:59',
        is_current=True,
    )
    assert 'hash' not in row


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


def test_build_checkpoint_and_watermark_empty():
    assert build_checkpoint([], table='orders') == {}
    assert build_watermark([], job='cdc', table_name='orders') == {}


def test_build_watermark_uses_explicit_updated_at():
    events = _sample_events()
    watermark = build_watermark(
        events, job='cdc', table_name='orders', updated_at='2026-01-01T00:02:00'
    )
    assert watermark['updated_at'] == '2026-01-01T00:02:00'


def test_compute_cdc_metrics_returns_lag_and_counts():
    metrics = compute_cdc_metrics(_sample_events())
    assert metrics['events_total'] == 2
    assert metrics['ops']['c'] == 1
    assert metrics['ops']['u'] == 1
    assert metrics['lag_seconds']['min'] == 1
    assert metrics['binlog']['files']['mysql-bin.000001'] == 2


def test_compute_cdc_metrics_empty_and_no_binlog():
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
