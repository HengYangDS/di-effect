"""Tests for local file IO connectors."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_data.io.connectors.files.local import read_file_source
from di_effect_data.io.connectors.files.local import write_file_sink
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_read_file_source_requires_path() -> None:
    with pytest.raises(ValueError):
        read_file_source({'source.format': 'json'})


def test_read_file_source_json_jsonl_and_binlog(tmp_path: Path) -> None:
    json_path = tmp_path / 'orders.json'
    write_json_document_file(json_path, [{'order_id': 1}, {'order_id': 2}], indent=None)
    json_rows = read_file_source({'source.path': str(json_path), 'source.format': 'json'})
    assert json_rows[0]['order_id'] == 1

    jsonl_path = tmp_path / 'orders.jsonl'
    write_jsonl_documents_file(jsonl_path, [{'order_id': 1}, {'order_id': 2}])
    jsonl_rows = read_file_source({'source.path': str(jsonl_path), 'source.format': 'jsonl'})
    assert len(jsonl_rows) == 2
    assert jsonl_rows[1]['order_id'] == 2

    binlog_rows = read_file_source(
        {'source.path': str(jsonl_path), 'source.format': 'binlog-jsonl'}
    )
    assert len(binlog_rows) == 2

    with pytest.raises(ValueError):
        read_file_source({'source.path': str(json_path), 'source.format': 'yaml'})


def test_write_file_sink_bytes_and_jsonl(tmp_path: Path) -> None:
    raw_path = tmp_path / 'payload.bin'
    written = write_file_sink(
        {
            'sink.path': str(raw_path),
            'sink.format': 'json',
        },
        b'bytes',
    )
    assert written == 5
    assert raw_path.read_bytes() == b'bytes'

    jsonl_path = tmp_path / 'orders.jsonl'
    rows = [{'order_id': 1}, {'order_id': 2}]
    written = write_file_sink(
        {
            'sink.path': str(jsonl_path),
            'sink.format': 'jsonl',
        },
        rows,
    )
    assert written == 2
    assert len(jsonl_path.read_text(encoding='utf-8').splitlines()) == 2

    with pytest.raises(ValueError):
        write_file_sink(
            {
                'sink.path': str(jsonl_path),
                'sink.format': 'jsonl',
            },
            [1, 2],
        )


def test_public_file_sinks_preserve_jsonl_encoding_and_row_counts(tmp_path: Path) -> None:
    payload = coerce_object_payload_bytes(memoryview(b'data'))
    assert payload == b'data'

    rows = [{'b': 2, 'a': 1}, {'b': 2}]
    jsonl_path = tmp_path / 'rows.jsonl'
    json_path = tmp_path / 'rows.json'
    empty_csv_path = tmp_path / 'empty.csv'
    empty_jsonl_path = tmp_path / 'empty.jsonl'

    jsonl_written = write_file_sink(
        {'sink.path': str(jsonl_path), 'sink.format': 'jsonl'},
        rows,
    )
    json_written = write_file_sink(
        {'sink.path': str(json_path), 'sink.format': 'json'},
        rows,
    )

    assert jsonl_written == 2
    assert json_written == 2
    assert jsonl_path.read_text(encoding='utf-8') == '{"a":1,"b":2}\n{"b":2}'
    assert (
        write_file_sink(
            {'sink.path': str(empty_csv_path), 'sink.format': 'csv'},
            [],
        )
        == 0
    )
    assert (
        write_file_sink(
            {'sink.path': str(empty_jsonl_path), 'sink.format': 'jsonl'},
            [],
        )
        == 0
    )
    assert empty_csv_path.read_text(encoding='utf-8') == ''
    assert empty_jsonl_path.read_text(encoding='utf-8') == ''
