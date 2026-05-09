"""Tests for stdlib JSONL mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_mappings
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_optional_jsonl_mappings
from di_effect_stdlib.config.loaders.formats.jsonl.parse import parse_jsonl_mappings
from tests._json import write_jsonl_text_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_jsonl_mappings_reads_top_level_objects() -> None:
    assert parse_jsonl_mappings('{"a": 1}\n{"b": 2}\n') == [{'a': 1}, {'b': 2}]


def test_load_jsonl_mappings_reads_top_level_objects(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    path.write_text('{"a": 1}\n{"b": 2}\n', encoding='utf-8')

    assert load_jsonl_mappings(path) == [{'a': 1}, {'b': 2}]


def test_load_jsonl_mappings_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    path.write_text('\ufeff{"a": 1}\n{"b": 2}\n', encoding='utf-8')

    with pytest.raises(ValueError):
        load_jsonl_mappings(path)


def test_load_optional_jsonl_mappings_returns_empty_when_missing(tmp_path: Path) -> None:
    assert load_optional_jsonl_mappings(tmp_path / 'missing.jsonl') == []


def test_load_optional_jsonl_mappings_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    path.write_text('\ufeff{"a": 1}\n{"b": 2}\n', encoding='utf-8')

    with pytest.raises(ValueError):
        load_optional_jsonl_mappings(path)


def test_load_jsonl_mappings_can_skip_invalid_and_non_mapping_rows(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    write_jsonl_text_file(path, '{"a": 1}\n[1, 2]\n{bad json}\n{"b": 2}\n')

    assert load_jsonl_mappings(path, skip_invalid=True) == [{'a': 1}, {'b': 2}]


def test_load_jsonl_mappings_rejects_non_mapping_rows(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'
    path.write_text('{"a": 1}\n[1, 2]\n', encoding='utf-8')

    with pytest.raises(TypeError, match='line 2'):
        load_jsonl_mappings(path)


def test_append_jsonl_mapping_supports_default_encoder(tmp_path: Path) -> None:
    path = tmp_path / 'events.jsonl'

    append_jsonl_mapping(path, {'path': Path('demo.txt')}, default=str)

    assert path.read_text(encoding='utf-8') == '{"path":"demo.txt"}\n'
