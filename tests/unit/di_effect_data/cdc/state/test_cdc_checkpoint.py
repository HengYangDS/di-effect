"""Tests for CDC checkpoint and watermark helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.checkpoint import build_watermark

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


def test_build_checkpoint_uses_last_event() -> None:
    events = _sample_events()
    checkpoint = build_checkpoint(events, table='orders')
    assert checkpoint['table'] == 'orders'
    assert checkpoint['last_source_seq'] == 2
    assert checkpoint['last_source_ts'] == '2026-01-01T00:01:00'
    assert checkpoint['last_binlog_file'] == 'mysql-bin.000001'


def test_build_watermark_uses_last_event() -> None:
    events = _sample_events()
    watermark = build_watermark(events, job='cdc', table_name='orders')
    assert watermark['job'] == 'cdc'
    assert watermark['table_name'] == 'orders'
    assert watermark['event_time'] == '2026-01-01T00:01:00'
    assert watermark['updated_at'] == '2026-01-01T00:01:01'


def test_build_checkpoint_and_watermark_empty() -> None:
    assert build_checkpoint([], table='orders') == {}
    assert build_watermark([], job='cdc', table_name='orders') == {}


def test_build_watermark_uses_explicit_updated_at() -> None:
    events = _sample_events()
    watermark = build_watermark(
        events,
        job='cdc',
        table_name='orders',
        updated_at='2026-01-01T00:02:00',
    )
    assert watermark['updated_at'] == '2026-01-01T00:02:00'
