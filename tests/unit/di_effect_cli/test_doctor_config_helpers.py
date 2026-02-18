"""Tests for doctor config helper functions."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_cli.cli import require_typer
from di_effect_cli.doctor import config

# ============================================================================
# Tests
# ============================================================================


def test_parse_env_value_variants():
    assert config._parse_env_value(None) is None
    assert config._parse_env_value('') == ''
    assert config._parse_env_value('true') is True
    assert config._parse_env_value('0') is False
    assert config._parse_env_value('[1, 2]') == [1, 2]
    assert config._parse_env_value('not-json') == 'not-json'


def test_parse_overrides_rejects_invalid():
    typer = require_typer('doctor')
    with pytest.raises(typer.BadParameter):
        config._parse_overrides(['foo'])
    with pytest.raises(typer.BadParameter):
        config._parse_overrides(['=bar'])


def test_load_config_file_rejects_bad_files(tmp_path):
    invalid_ext = tmp_path / 'config.txt'
    invalid_ext.write_text('oops', encoding='utf-8')
    with pytest.raises(ValueError, match='must be .toml or .json'):
        config._load_config_file(str(invalid_ext), section=None)

    invalid_json = tmp_path / 'config.json'
    invalid_json.write_text('{', encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid JSON'):
        config._load_config_file(str(invalid_json), section=None)


def test_resolve_config_section_errors():
    with pytest.raises(ValueError, match='Config section not found'):
        config._resolve_config_section({'a': {}}, 'a.b')
    with pytest.raises(TypeError, match='must be a mapping'):
        config._resolve_config_section({'a': 'x'}, 'a')


def test_render_config_no_keys(monkeypatch):
    messages = []
    monkeypatch.setattr(config, 'rich_print', lambda msg: messages.append(msg))
    config._render_config(
        [],
        prefix='DI_EFFECT_',
        config_path=None,
        config_section=None,
        json_output=False,
    )
    assert messages[-1] == 'No keys discovered.'


def test_format_toml_value_list():
    value = config._format_toml_value([1, 'a'])
    assert value == json.dumps([1, 'a'], ensure_ascii=True)
