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


def test_set_nested_section_overwrites_non_mapping():
    payload = {'section': 'value'}
    config._set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_preserves_mapping():
    payload = {'section': {'existing': 1}}
    config._set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['existing'] == 1
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_empty_section():
    payload = {'alpha': 1}
    config._set_nested_section(payload, '', {'beta': 2})
    assert payload['alpha'] == 1
    assert payload['beta'] == 2


def test_render_config_template_with_section():
    payload = config._render_config_template(
        {'alpha': 1},
        prefix='DI_EFFECT_',
        config_section='policy',
        template_format='json',
    )
    data = json.loads(payload)
    assert data['policy']['alpha'] == 1


def test_render_config_template_toml_env_map():
    payload = config._render_config_template(
        {'alpha': 'x'},
        prefix='DI_EFFECT_',
        config_section='policy',
        template_format='toml',
    )
    assert '# Env mapping:' in payload
    assert '[policy]' in payload
    assert 'alpha = "x"' in payload


def test_render_config_template_toml_no_keys():
    payload = config._render_config_template(
        {},
        prefix='DI_EFFECT_',
        config_section=None,
        template_format='toml',
    )
    assert '# Config template generated' in payload
    assert '# Env mapping:' not in payload


def test_render_export_config_with_section():
    payload = config._render_export_config(
        {'alpha': 1},
        config_section='policy',
        export_format='json',
    )
    data = json.loads(payload)
    assert data['policy']['alpha'] == 1


def test_render_export_config_toml_section():
    payload = config._render_export_config(
        {'alpha': 1},
        config_section='policy',
        export_format='toml',
    )
    assert '[policy]' in payload


def test_env_prefix_from_script_none():
    assert config._env_prefix_from_script(None) is None


def test_collect_env_keys_skips_empty_suffix(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_', '1')
    monkeypatch.setenv('DI_EFFECT_ALPHA', '2')
    keys = config._collect_env_keys('DI_EFFECT_')
    assert 'alpha' in keys
    assert '' not in keys


def test_merge_keys_without_requested():
    result = config._merge_keys([], ['b'], {'a': 1}, {'c': 2})
    assert result == ['a', 'b', 'c']


def test_load_config_file_rejects_bad_toml(tmp_path):
    invalid_toml = tmp_path / 'config.toml'
    invalid_toml.write_text('=', encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid TOML'):
        config._load_config_file(str(invalid_toml), section=None)


def test_load_config_file_read_error(tmp_path, monkeypatch):
    config_path = tmp_path / 'config.json'
    config_path.write_text('{}', encoding='utf-8')

    def _raise(*_args, **_kwargs):
        raise OSError('boom')

    monkeypatch.setattr(config.Path, 'read_text', _raise)
    with pytest.raises(ValueError, match='Failed to read config file'):
        config._load_config_file(str(config_path), section=None)


def test_resolve_config_section_requires_mapping():
    with pytest.raises(TypeError, match='must contain a mapping'):
        config._resolve_config_section([], None)


def test_resolve_config_section_top_level_mapping():
    data = {'alpha': 1}
    assert config._resolve_config_section(data, None) == data


def test_resolve_values_file_source():
    resolved = config._resolve_values(['alpha'], {}, {}, {'alpha': 1})
    assert resolved[0].source == 'file'


def test_render_config_includes_paths(monkeypatch):
    messages = []
    monkeypatch.setattr(config, 'rich_print', lambda msg: messages.append(msg))
    config._render_config(
        [],
        prefix='DI_EFFECT_',
        config_path='config.toml',
        config_section='policy',
        json_output=False,
    )
    assert any('Config file:' in msg for msg in messages)
    assert any('Config section:' in msg for msg in messages)
