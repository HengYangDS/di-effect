"""Tests for CSV row IO helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_data.io.tabular.formats.csv.rows as csv_rows

# ============================================================================
# Tests
# ============================================================================


def test_write_and_read_csv_rows_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / 'data.csv'
    rows = [{'id': 1, 'value': '2.5'}, {'id': 2, 'value': '3'}]
    csv_rows.write_csv_rows(path, rows, params={'csv.quoting': 'minimal'})
    loaded = csv_rows.read_csv_rows(path, infer_types=True, encoding='utf-8')
    assert loaded == [{'id': 1, 'value': 2.5}, {'id': 2, 'value': 3}]


def test_write_csv_rows_empty_file(tmp_path: Path) -> None:
    path = tmp_path / 'empty.csv'
    csv_rows.write_csv_rows(path, [], params=None)
    assert path.read_text(encoding='utf-8') == ''


def test_write_and_read_csv_payload_roundtrip() -> None:
    rows = [{'name': 'alpha,beta', 'value': '1'}]
    payload = csv_rows.write_csv_payload(
        rows,
        encoding='utf-8',
        params={'csv.quoting': 'none', 'csv.escapechar': '\\'},
    )
    restored = csv_rows.read_csv_payload(payload, infer_types=False, encoding='utf-8')
    assert restored == [{'name': 'alpha,beta', 'value': '1'}]
