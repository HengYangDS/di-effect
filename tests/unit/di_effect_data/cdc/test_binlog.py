"""Tests for di_effect_data.cdc.binlog."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.cdc.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_data.cdc.binlog import binlog_events_to_cdc

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_binlog_events() -> object:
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


def test_binlog_events_to_cdc_normalizes_rows() -> None:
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
