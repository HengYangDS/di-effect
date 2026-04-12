"""Tests for stdlib JSONL document helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_stdlib.config.loaders.files as module
from tests._json import write_jsonl_text_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_jsonl_documents_reads_multiple_document_types() -> None:
    assert module.parse_jsonl_documents('{"a": 1}\n[1, 2]\n"ok"\n') == [
        {'a': 1},
        [1, 2],
        'ok',
    ]


def test_load_jsonl_documents_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    path.write_text('\ufeff{"a": 1}\n{"b": 2}\n', encoding='utf-8')

    with pytest.raises(ValueError):
        module.load_jsonl_documents(path)


def test_load_jsonl_documents_can_skip_invalid_rows(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    write_jsonl_text_file(path, '{"a": 1}\n{bad json}\n{"b": 2}\n')

    assert module.load_jsonl_documents(path, skip_invalid=True) == [{'a': 1}, {'b': 2}]


def test_load_jsonl_documents_reports_invalid_line_number(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    write_jsonl_text_file(path, '{"a": 1}\n{bad json}\n')

    with pytest.raises(ValueError, match='line 2'):
        module.load_jsonl_documents(path)


def test_load_jsonl_documents_raises_os_error_for_missing_path(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        module.load_jsonl_documents(tmp_path / 'missing.jsonl')


def test_jsonl_mapping_line_is_compact_and_newline_terminated() -> None:
    assert module.jsonl_mapping_line({'b': 2, 'a': 1}) == '{"a":1,"b":2}\n'


def test_append_jsonl_mapping_appends_rows(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'

    module.append_jsonl_mapping(path, {'b': 2, 'a': 1}, ensure_parent=True)
    module.append_jsonl_mapping(path, {'c': 3}, ensure_parent=True)

    assert path.read_text(encoding='utf-8') == '{"a":1,"b":2}\n{"c":3}\n'


def test_jsonl_document_line_supports_default_encoder() -> None:
    assert module.jsonl_document_line({'path': Path('demo.txt')}, default=str) == (
        '{"path":"demo.txt"}\n'
    )
