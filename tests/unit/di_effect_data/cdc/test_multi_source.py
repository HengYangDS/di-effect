"""Tests for fusion helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.cdc.multi_source import build_multi_source_cdc_payload
from di_effect_data.cdc.multi_source import merge_latest_rows

# ============================================================================
# Tests
# ============================================================================


def test_merge_latest_rows_selects_latest() -> None:
    rdbms_rows = [
        {'order_id': 1, 'updated_at': 10, 'source': 'rdbms'},
        {'order_id': 2, 'updated_at': 10, 'source': 'rdbms'},
    ]
    csv_rows = [
        {'order_id': 2, 'updated_at': 20, 'source': 'csv'},
        {'order_id': 3, 'updated_at': 5, 'source': 'csv'},
    ]
    merged = merge_latest_rows(rdbms_rows, csv_rows, key_field='order_id', ts_field='updated_at')
    merged_ids = sorted(int(item['order_id']) for item in merged)
    assert merged_ids == [1, 2, 3]


def test_merge_latest_rows_skips_older_rows() -> None:
    rdbms_rows = [
        {'order_id': 1, 'updated_at': 20, 'source': 'rdbms'},
    ]
    csv_rows = [
        {'order_id': 1, 'updated_at': 10, 'source': 'csv'},
    ]
    merged = merge_latest_rows(rdbms_rows, csv_rows, key_field='order_id', ts_field='updated_at')
    assert merged[0]['source'] == 'rdbms'


def test_build_multi_source_cdc_payload_metrics() -> None:
    rdbms_rows = [
        {'order_id': 1, 'updated_at': 10, 'source': 'rdbms'},
    ]
    csv_rows = [
        {'order_id': 1, 'updated_at': 20, 'source': 'csv'},
        {'order_id': 2, 'updated_at': 30, 'source': 'csv'},
        {'order_id': 3, 'updated_at': 40, 'source': 'api'},
    ]
    payload = build_multi_source_cdc_payload(rdbms_rows, csv_rows)
    metrics = payload['metrics']
    assert metrics['input_counts']['rdbms'] == 1
    assert metrics['input_counts']['csv'] == 3
    assert metrics['unique_keys'] == 3
    assert metrics['overlap_keys'] == 1
    assert metrics['events_total'] == 4
    assert metrics['latest_source']['csv'] == 2
