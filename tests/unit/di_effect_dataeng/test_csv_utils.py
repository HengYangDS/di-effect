"""Tests for di_effect_dataeng.csv_utils."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_dataeng.csv_utils as csv_utils

# ============================================================================
# Tests
# ============================================================================


def test_resolve_csv_options_defaults_escape():
    options, fieldnames = csv_utils.resolve_csv_writer_options()
    assert fieldnames is None
    assert options['quoting'] == csv_utils.csv.QUOTE_NONE
    assert options['escapechar'] == '\\'


def test_resolve_csv_options_invalid_values():
    with pytest.raises(ValueError):
        csv_utils.resolve_csv_reader_options({'csv.quoting': 'invalid'})
    with pytest.raises(TypeError):
        csv_utils.resolve_csv_reader_options({'csv.strict': 'maybe'})
    with pytest.raises(TypeError):
        csv_utils.resolve_csv_reader_options({'csv.fieldnames': 'bad'})
    with pytest.raises(ValueError):
        csv_utils.resolve_csv_writer_options({'csv.extrasaction': 'bad'})


def test_write_and_read_csv_rows_roundtrip(tmp_path: Path):
    path = tmp_path / 'data.csv'
    rows = [{'id': 1, 'value': '2.5'}, {'id': 2, 'value': '3'}]
    csv_utils.write_csv_rows(path, rows, params={'csv.quoting': 'minimal'})
    loaded = csv_utils.read_csv_rows(path, infer_types=True, encoding='utf-8')
    assert loaded == [{'id': 1, 'value': 2.5}, {'id': 2, 'value': 3}]


def test_write_csv_rows_empty_file(tmp_path: Path):
    path = tmp_path / 'empty.csv'
    csv_utils.write_csv_rows(path, [], params=None)
    assert path.read_text(encoding='utf-8') == ''


def test_write_and_read_csv_payload_roundtrip():
    rows = [{'name': 'alpha,beta', 'value': '1'}]
    payload = csv_utils.write_csv_payload(
        rows,
        encoding='utf-8',
        params={'csv.quoting': 'none', 'csv.escapechar': '\\'},
    )
    restored = csv_utils.read_csv_payload(payload, infer_types=False, encoding='utf-8')
    assert restored == [{'name': 'alpha,beta', 'value': '1'}]
