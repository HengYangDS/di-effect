"""Tests for binlog CDC helpers."""

# ============================================================================
# Imports
# ============================================================================

import json

from di_effect_data.io_runtime import IOManager
from di_effect_dataeng.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_dataeng.binlog import binlog_events_to_cdc
from di_effect_dataeng.io_connectors.registry import register_binlog_io

# ============================================================================
# Helpers
# ============================================================================


def _sample_binlog_events():
    """Sample binlog events."""
    return [
        {
            'event': 'write_rows',
            'table': 'orders',
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 100,
            'source_ts': '2026-01-02T09:00:00',
            'rows': [
                {
                    'before': None,
                    'after': {'order_id': 1, 'amount': 10.0},
                }
            ],
        },
        {
            'event': 'update_rows',
            'table': 'orders',
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 120,
            'source_ts': '2026-01-02T09:05:00',
            'rows': [
                {
                    'before': {'order_id': 1, 'amount': 10.0},
                    'after': {'order_id': 1, 'amount': 12.5},
                }
            ],
        },
    ]


# ============================================================================
# Tests
# ============================================================================


def test_binlog_events_to_cdc_normalizes_rows():
    events = _sample_binlog_events()
    cdc = binlog_events_to_cdc(events, pk_spec={'orders': 'order_id'})
    assert len(cdc) == 2
    assert cdc[0]['pk'] == '1'
    assert cdc[0]['op'] == 'c'
    assert cdc[1]['op'] == 'u'
    assert cdc[0]['source_seq'] == BINLOG_SEQ_MULTIPLIER + 100
    assert cdc[1]['source_seq'] == BINLOG_SEQ_MULTIPLIER + 120
    assert cdc[0]['ingest_ts'] == '2026-01-02T09:00:01'
    assert cdc[0]['binlog_file'] == 'mysql-bin.000001'
    assert cdc[0]['payload']['order_id'] == 1
    assert 'after' not in cdc[0]
    assert 'before' not in cdc[0]


def test_register_binlog_io_reads_jsonl(tmp_path):
    events = _sample_binlog_events()
    path = tmp_path / 'binlog.jsonl'
    path.write_text('\n'.join(json.dumps(event) for event in events), encoding='utf-8')

    manager = IOManager()
    register_binlog_io(manager)
    result = manager.read(
        {
            'source.type': 'binlog',
            'source.path': str(path),
            'source.format': 'binlog-jsonl',
            'source.pk': {'orders': 'order_id'},
        }
    )
    assert len(result) == 2
    assert result[0]['table'] == 'orders'
