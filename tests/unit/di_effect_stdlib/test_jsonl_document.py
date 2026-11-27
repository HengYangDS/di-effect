"""Tests for stdlib JSONL document helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_document_line
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_mapping_line
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_documents
from di_effect_stdlib.config.loaders.formats.jsonl.parse import parse_jsonl_documents
from di_effect_stdlib.io.text import read_lines
from tests._json import write_jsonl_text_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_jsonl_documents_reads_multiple_document_types() -> None:
    assert parse_jsonl_documents('{"a": 1}\n[1, 2]\n"ok"\n') == [
        {"a": 1},
        [1, 2],
        "ok",
    ]


def test_load_jsonl_documents_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    path.write_text('\ufeff{"a": 1}\n{"b": 2}\n', encoding="utf-8")

    with pytest.raises(ValueError):
        load_jsonl_documents(path)


@pytest.mark.parametrize("reader", [None, read_lines])
def test_load_jsonl_documents_can_skip_invalid_rows(
    tmp_path: Path, reader: Callable[..., object] | None
) -> None:
    path = tmp_path / "events.jsonl"
    write_jsonl_text_file(path, '{"a": 1}\n{bad json}\n{"b": 2}\n')

    assert load_jsonl_documents(path, skip_invalid=True, read_lines_fn=reader) == [
        {"a": 1},
        {"b": 2},
    ]


@pytest.mark.parametrize("reader", [None, read_lines])
def test_load_jsonl_documents_preserves_selected_encoding(
    tmp_path: Path, reader: Callable[..., object] | None
) -> None:
    path = tmp_path / "events.jsonl"
    path.write_bytes(b'"caf\xe9"\n[1, 2]\n')

    assert load_jsonl_documents(path, encoding="cp1252", read_lines_fn=reader) == [
        "café",
        [1, 2],
    ]


def test_load_jsonl_documents_reports_invalid_line_number(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    write_jsonl_text_file(path, '{"a": 1}\n{bad json}\n')

    with pytest.raises(ValueError, match="line 2"):
        load_jsonl_documents(path)


def test_load_jsonl_documents_raises_os_error_for_missing_path(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        load_jsonl_documents(tmp_path / "missing.jsonl")


def test_jsonl_mapping_line_is_compact_and_newline_terminated() -> None:
    assert jsonl_mapping_line({"b": 2, "a": 1}) == '{"a":1,"b":2}\n'


def test_append_jsonl_mapping_appends_rows(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"

    append_jsonl_mapping(path, {"b": 2, "a": 1}, ensure_parent=True)
    append_jsonl_mapping(path, {"c": 3}, ensure_parent=True)

    assert path.read_text(encoding="utf-8") == '{"a":1,"b":2}\n{"c":3}\n'


def test_jsonl_document_line_supports_default_encoder() -> None:
    assert jsonl_document_line({"path": Path("demo.txt")}, default=str) == ('{"path":"demo.txt"}\n')
