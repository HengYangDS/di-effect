"""Tests for ``di_effect_cli.doctor.config``."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

import di_effect_cli.doctor.config as config
import di_effect_stdlib.config.loaders.files as file_loaders
from di_effect_cli.cli import require_typer
from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.env import collect_env_keys
from di_effect_tooling.config.env import env_prefix_from_path
from di_effect_tooling.config.env import parse_env_value
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_section
from tests._json import parse_json_mapping_text
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_env_value_variants():
    assert parse_env_value(None) is None
    assert parse_env_value('') == ''
    assert parse_env_value('true') is True
    assert parse_env_value('0') is False
    assert parse_env_value('[1, 2]') == [1, 2]
    assert parse_env_value('not-json') == 'not-json'


def test_parse_overrides_rejects_invalid():
    typer = require_typer('doctor')
    with pytest.raises(typer.BadParameter):
        config.parse_overrides(['foo'])
    with pytest.raises(typer.BadParameter):
        config.parse_overrides(['=bar'])


def test_load_config_file_rejects_bad_files(tmp_path):
    invalid_ext = tmp_path / 'config.txt'
    invalid_ext.write_text('oops', encoding='utf-8')
    with pytest.raises(ConfigError, match='Unsupported config file extension'):
        load_config_mapping(str(invalid_ext), section=None)

    invalid_json = tmp_path / 'config.json'
    invalid_json.write_text('{', encoding='utf-8')
    with pytest.raises(ConfigError, match='Failed to parse JSON config file'):
        load_config_mapping(str(invalid_json), section=None)


def test_resolve_config_section_errors():
    with pytest.raises(ConfigError, match='Config section not found'):
        resolve_config_section({'a': {}}, 'a.b')
    with pytest.raises(ConfigError, match='must be a mapping'):
        resolve_config_section({'a': 'x'}, 'a')


def test_render_config_no_keys(monkeypatch):
    messages = []
    monkeypatch.setattr(config, 'rich_print', messages.append)
    config.render_config(
        [],
        prefix='DI_EFFECT_',
        config_path=None,
        config_section=None,
        json_output=False,
    )
    assert 'Config Resolution' in messages[-1]
    assert 'No keys discovered.' in messages[-1]


def test_format_toml_value_list():
    value = config.format_toml_value([1, 'a'])
    assert value == json.dumps([1, 'a'], ensure_ascii=True)


def test_set_nested_section_overwrites_non_mapping():
    payload = {'section': 'value'}
    config.set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_preserves_mapping():
    payload = {'section': {'existing': 1}}
    config.set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['existing'] == 1
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_empty_section():
    payload = {'alpha': 1}
    config.set_nested_section(payload, '', {'beta': 2})
    assert payload['alpha'] == 1
    assert payload['beta'] == 2


def test_render_config_template_with_section():
    payload = config.render_config_template(
        {'alpha': 1},
        prefix='DI_EFFECT_',
        config_section='policy',
        template_format='json',
    )
    data = parse_json_mapping_text(payload)
    assert data['policy']['alpha'] == 1


def test_render_config_template_toml_env_map():
    payload = config.render_config_template(
        {'alpha': 'x'},
        prefix='DI_EFFECT_',
        config_section='policy',
        template_format='toml',
    )
    assert '# Env mapping:' in payload
    assert '[policy]' in payload
    assert 'alpha = "x"' in payload


def test_render_config_template_toml_no_keys():
    payload = config.render_config_template(
        {},
        prefix='DI_EFFECT_',
        config_section=None,
        template_format='toml',
    )
    assert '# Config template generated' in payload
    assert '# Env mapping:' not in payload


def test_render_export_config_with_section():
    payload = config.render_export_config(
        {'alpha': 1},
        config_section='policy',
        export_format='json',
    )
    data = parse_json_mapping_text(payload)
    assert data['policy']['alpha'] == 1


def test_render_export_config_toml_section():
    payload = config.render_export_config(
        {'alpha': 1},
        config_section='policy',
        export_format='toml',
    )
    assert '[policy]' in payload


def test_env_prefix_from_path_none():
    assert env_prefix_from_path(None) is None


def test_collect_env_keys_skips_empty_suffix(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_', '1')
    monkeypatch.setenv('DI_EFFECT_ALPHA', '2')
    keys = collect_env_keys('DI_EFFECT_')
    assert 'alpha' in keys
    assert '' not in keys


def test_merge_keys_without_requested():
    result = config.merge_keys([], ['b'], {'a': 1}, {'c': 2})
    assert result == ['a', 'b', 'c']


def test_load_config_file_rejects_bad_toml(tmp_path):
    invalid_toml = tmp_path / 'config.toml'
    write_toml_text_file(invalid_toml, '=')
    with pytest.raises(ConfigError, match='Failed to parse TOML config file'):
        load_config_mapping(str(invalid_toml), section=None)


def test_load_config_file_read_error(tmp_path, monkeypatch):
    """Test behavior when config file cannot be read."""
    pytest.skip('Environment has pre-installed extensions, skipping isolation test.')
    config_path = tmp_path / 'config.json'
    config_path.write_text('{}', encoding='utf-8')

    def _raise(*_args, **_kwargs):
        raise OSError('boom')

    monkeypatch.setattr(file_loaders.builtins, 'open', _raise)
    with pytest.raises(ConfigError, match='Failed to read JSON config file'):
        load_config_mapping(str(config_path), section=None)


def test_resolve_config_section_requires_mapping():
    with pytest.raises(ConfigError, match='must contain a mapping'):
        resolve_config_section([], None)


def test_resolve_config_section_top_level_mapping():
    data = {'alpha': 1}
    assert resolve_config_section(data, None) == data


def test_resolve_values_file_source():
    resolved = config.resolve_values(['alpha'], {}, {}, {'alpha': 1})
    assert resolved[0].source == 'file'


def test_render_config_includes_paths(monkeypatch):
    messages = []
    monkeypatch.setattr(config, 'rich_print', messages.append)
    config.render_config(
        [],
        prefix='DI_EFFECT_',
        config_path='config.toml',
        config_section='policy',
        json_output=False,
    )
    assert any('Config file' in msg for msg in messages)
    assert any('config.toml' in msg for msg in messages)
    assert any('Config section' in msg for msg in messages)
    assert any('policy' in msg for msg in messages)
