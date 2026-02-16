"""Tests for doctor config helpers."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest
import typer

from di_effect_cli.doctor import config as config_ops

# ============================================================================
# Tests
# ============================================================================


def test_parse_env_value_variants():
    assert config_ops._parse_env_value(None) is None
    assert config_ops._parse_env_value('   ') == ''
    assert config_ops._parse_env_value('true') is True
    assert config_ops._parse_env_value('false') is False
    assert config_ops._parse_env_value('123') == 123
    assert config_ops._parse_env_value('{"a": 1}') == {'a': 1}
    assert config_ops._parse_env_value('not-json') == 'not-json'


def test_env_prefix_from_script():
    assert config_ops._env_prefix_from_script(None) is None
    assert (
        config_ops._env_prefix_from_script('scripts/run/run_policy.py') == 'DI_EFFECT_RUN_POLICY_'
    )


def test_collect_env_keys_and_overrides(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_TEST_ALPHA', '1')
    monkeypatch.setenv('DI_EFFECT_TEST_BETA', 'false')
    monkeypatch.setenv('OTHER', 'x')
    keys = config_ops._collect_env_keys('DI_EFFECT_TEST_')
    assert {'alpha', 'beta'}.issubset(set(keys))
    values = config_ops._env_overrides('DI_EFFECT_TEST_', ['alpha', 'beta', 'missing'])
    assert values == {'alpha': True, 'beta': False}


def test_merge_keys_prefers_requested():
    requested = ['alpha']
    merged = config_ops._merge_keys(requested, ['beta'], {'gamma': 1}, {'delta': 2})
    assert merged == ['alpha']


def test_merge_keys_combines_sources():
    merged = config_ops._merge_keys([], ['beta'], {'gamma': 1}, {'delta': 2})
    assert merged == ['beta', 'delta', 'gamma']


def test_parse_overrides_success():
    overrides = config_ops._parse_overrides(['foo=1', 'bar=true'])
    assert overrides == {'foo': 1, 'bar': True}


def test_parse_overrides_errors():
    with pytest.raises(typer.BadParameter):
        config_ops._parse_overrides(['missing'])
    with pytest.raises(typer.BadParameter):
        config_ops._parse_overrides(['=value'])


def test_resolve_config_section_errors():
    with pytest.raises(TypeError):
        config_ops._resolve_config_section(['not-a-map'], None)
    with pytest.raises(ValueError):
        config_ops._resolve_config_section({'a': {}}, 'missing')
    with pytest.raises(TypeError):
        config_ops._resolve_config_section({'a': 1}, 'a')


def test_load_config_file_errors(tmp_path):
    text_path = tmp_path / 'config.txt'
    text_path.write_text('a=1', encoding='utf-8')
    with pytest.raises(ValueError):
        config_ops._load_config_file(str(text_path), section=None)

    json_path = tmp_path / 'config.json'
    json_path.write_text('{"bad":', encoding='utf-8')
    with pytest.raises(ValueError):
        config_ops._load_config_file(str(json_path), section=None)

    toml_path = tmp_path / 'config.toml'
    toml_path.write_text('bad = [', encoding='utf-8')
    with pytest.raises(ValueError):
        config_ops._load_config_file(str(toml_path), section=None)


def test_render_config_template_json_section():
    output = config_ops._render_config_template(
        {'foo': 'bar'},
        prefix='DI_EFFECT_TEST_',
        config_section='a.b',
        template_format='json',
    )
    payload = json.loads(output)
    assert payload['_meta']['env_prefix'] == 'DI_EFFECT_TEST_'
    assert payload['a']['b']['foo'] == 'bar'


def test_render_export_config_toml_section():
    output = config_ops._render_export_config(
        {'foo': 'bar'},
        config_section='a.b',
        export_format='toml',
    )
    assert '[a.b]' in output
    assert 'foo = "bar"' in output


def test_resolve_values_precedence():
    resolved = config_ops._resolve_values(
        ['a', 'b', 'c', 'd'],
        {'a': 1},
        {'b': 2},
        {'c': 3},
    )
    sources = {item.key: item.source for item in resolved}
    assert sources == {'a': 'cli', 'b': 'env', 'c': 'file', 'd': 'default'}
