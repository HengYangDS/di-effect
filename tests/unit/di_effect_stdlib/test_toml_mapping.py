"""Tests for stdlib TOML mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_stdlib.config.loaders.files as module

# ============================================================================
# Tests
# ============================================================================


def test_load_toml_mapping_reads_top_level_table(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    module.write_toml_mapping(path, {'meta': {'version': 1}})

    assert module.load_toml_mapping(path) == {'meta': {'version': 1}}


def test_parse_toml_mapping_reads_top_level_table() -> None:
    assert module.parse_toml_mapping('[meta]\nversion = 1\n') == {'meta': {'version': 1}}


def test_load_optional_toml_mapping_returns_empty_when_missing(tmp_path: Path) -> None:
    assert module.load_optional_toml_mapping(tmp_path / 'missing.toml') == {}


def test_load_toml_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    module.write_toml_text(path, '\ufeff[meta]\nversion = 1\n')

    with pytest.raises(ValueError):
        module.load_toml_mapping(path)


def test_load_optional_toml_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    module.write_toml_text(path, '\ufeff[meta]\nversion = 1\n')

    with pytest.raises(ValueError):
        module.load_optional_toml_mapping(path)


def test_load_toml_mapping_supports_decode_error_strategy(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    path.write_bytes(b'[meta]\nlabel = "' + b'\xff' + b'"\n')

    result = module.load_toml_mapping(path, errors='replace')

    assert result == {'meta': {'label': '\ufffd'}}


def test_load_toml_mapping_supports_text_resource_objects() -> None:
    class _Resource:
        @staticmethod
        def read_text(*, encoding: str) -> str:
            assert encoding == 'utf-8'
            return '[meta]\nversion = 1\n'

    assert module.load_toml_mapping(_Resource(), encoding='utf-8') == {'meta': {'version': 1}}


def test_load_toml_mapping_rejects_non_mapping_payload(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    module.write_toml_mapping(path, {'meta': {'version': 1}})
    monkeypatch.setattr(module.tomllib, 'loads', lambda _content: ['bad'])

    with pytest.raises(TypeError, match='top-level table'):
        module.load_toml_mapping(path)


def test_dump_toml_mapping_serializes_array_of_tables() -> None:
    payload = {
        'metadata': {'version': 1},
        'collection': [
            {
                'id': 'start',
                'label': 'Start',
                'entries': ['docs/guide.md'],
            }
        ],
    }

    rendered = module.dump_toml_mapping(payload)

    assert '[[collection]]' in rendered
    assert 'id = "start"' in rendered
    assert module.parse_toml_mapping(rendered) == payload


def test_write_toml_mapping_creates_parents_and_uses_lf(tmp_path: Path) -> None:
    path = tmp_path / 'nested' / 'config.toml'

    module.write_toml_mapping(path, {'meta': {'version': 1}}, ensure_parent=True)

    assert path.read_bytes() == b'[meta]\nversion = 1\n'


def test_write_toml_text_preserves_curated_content(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    content = '# curated comment\n[meta]\nversion = 1\n'

    module.write_toml_text(path, content)

    assert path.read_text(encoding='utf-8') == content
