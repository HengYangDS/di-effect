"""Tests for stdlib JSON mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_stdlib.config.loaders.files as module
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_json_mapping_reads_top_level_object(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    path.write_text('{"meta": {"version": 1}}', encoding='utf-8')

    assert module.load_json_mapping(path) == {'meta': {'version': 1}}


def test_parse_json_mapping_reads_top_level_object() -> None:
    assert module.parse_json_mapping('{"meta": {"version": 1}}') == {'meta': {'version': 1}}


def test_load_optional_json_mapping_returns_empty_when_missing(tmp_path: Path) -> None:
    assert module.load_optional_json_mapping(tmp_path / 'missing.json') == {}


def test_load_json_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    path.write_text('\ufeff{"meta": {"version": 1}}', encoding='utf-8')

    with pytest.raises(ValueError):
        module.load_json_mapping(path)


def test_load_optional_json_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    path.write_text('\ufeff{"meta": {"version": 1}}', encoding='utf-8')

    with pytest.raises(ValueError):
        module.load_optional_json_mapping(path)


def test_load_json_mapping_supports_decode_error_strategy(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    path.write_bytes(b'{"meta": {"label": "' + b'\xff' + b'"}}')

    result = module.load_json_mapping(path, errors='replace')

    assert result == {'meta': {'label': '\ufffd'}}


def test_load_json_mapping_rejects_non_mapping_payload(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    path.write_text('[1, 2, 3]', encoding='utf-8')

    with pytest.raises(TypeError, match='top-level object'):
        module.load_json_mapping(path)


def test_load_json_mapping_raises_value_error_for_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'
    write_json_text_file(path, '{bad json')

    with pytest.raises(ValueError):
        module.load_json_mapping(path)


def test_load_json_mapping_raises_os_error_for_missing_path(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        module.load_json_mapping(tmp_path / 'missing.json')


def test_dump_json_mapping_sorts_keys_by_default() -> None:
    assert module.dump_json_mapping({'b': 2, 'a': 1}) == '{\n  "a": 1,\n  "b": 2\n}'


def test_write_json_mapping_writes_trailing_newline(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'

    module.write_json_mapping(path, {'meta': {'version': 1}})

    assert path.read_text(encoding='utf-8') == '{\n  "meta": {\n    "version": 1\n  }\n}\n'


def test_write_json_mapping_supports_exclusive_create_mode(tmp_path: Path) -> None:
    path = tmp_path / 'config.json'

    module.write_json_mapping(path, {'meta': 1}, mode='x')

    with pytest.raises(FileExistsError):
        module.write_json_mapping(path, {'meta': 2}, mode='x')


def test_dump_json_mapping_supports_default_encoder() -> None:
    assert module.dump_json_mapping({'path': Path('demo.txt')}, default=str) == (
        '{\n  "path": "demo.txt"\n}'
    )
