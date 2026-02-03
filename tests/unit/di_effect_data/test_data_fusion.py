"""Tests for fusion helpers."""

from di_effect_data.fusion import build_multi_source_cdc_payload
from di_effect_data.fusion import merge_latest_rows


def test_merge_latest_rows_selects_latest():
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


def test_build_multi_source_cdc_payload_metrics():
    rdbms_rows = [
        {'order_id': 1, 'updated_at': 10, 'source': 'rdbms'},
    ]
    csv_rows = [
        {'order_id': 1, 'updated_at': 20, 'source': 'csv'},
        {'order_id': 2, 'updated_at': 30, 'source': 'csv'},
    ]
    payload = build_multi_source_cdc_payload(rdbms_rows, csv_rows)
    metrics = payload['metrics']
    assert metrics['input_counts']['rdbms'] == 1
    assert metrics['input_counts']['csv'] == 2
    assert metrics['unique_keys'] == 2
    assert metrics['overlap_keys'] == 1
    assert metrics['events_total'] == 3
    assert metrics['latest_source']['csv'] == 2
