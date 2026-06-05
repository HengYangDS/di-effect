"""Tests for ``di_effect_cli.doctor.runtime.config``."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_cli.doctor.runtime.config as config
from di_effect_cli.console import require_typer
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.cli.runtime_support.config import resolve_env_prefix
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


def test_parse_env_value_variants() -> None:
    assert parse_env_value(None) is None
    assert parse_env_value('') == ''
    assert parse_env_value('true') is True
    assert parse_env_value('0') is False
    assert parse_env_value('[1, 2]') == [1, 2]
    assert parse_env_value('not-json') == 'not-json'


def test_parse_overrides_rejects_invalid() -> None:
    typer = require_typer('doctor')
    with pytest.raises(typer.BadParameter):
        config.parse_overrides(['foo'])
    with pytest.raises(typer.BadParameter):
        config.parse_overrides(['=bar'])


def test_load_config_file_rejects_bad_files(tmp_path: Path) -> None:
    invalid_ext = tmp_path / 'config.txt'
    invalid_ext.write_text('oops', encoding='utf-8')
    with pytest.raises(ConfigError, match='Unsupported config file extension'):
        load_config_mapping(str(invalid_ext), section=None)

    invalid_json = tmp_path / 'config.json'
    invalid_json.write_text('{', encoding='utf-8')
    with pytest.raises(ConfigError, match='Failed to parse JSON config file'):
        load_config_mapping(str(invalid_json), section=None)


def test_load_config_file_rejects_tml_alias(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.tml'
    write_toml_text_file(config_path, 'alpha = 1\n')

    with pytest.raises(ConfigError, match='Unsupported config file extension'):
        load_config_mapping(str(config_path), section=None)


def test_load_json_config_rejects_config_section(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.json'
    config_path.write_text('{"policy": {"alpha": 1}}\n', encoding='utf-8')

    with pytest.raises(ConfigError, match='Config sections are supported only for TOML'):
        load_config_mapping(str(config_path), section='policy')


def test_load_toml_config_accepts_config_section(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.toml'
    write_toml_text_file(config_path, '[policy]\nalpha = 1\n')

    assert load_config_mapping(str(config_path), section='policy') == {'alpha': 1}


def test_load_config_file_normalizes_custom_loader_extensions(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.cfg'
    config_path.write_text('ignored', encoding='utf-8')

    assert load_config_mapping(
        str(config_path),
        section=None,
        loaders={'cfg': lambda _path: {'alpha': 1}},
    ) == {'alpha': 1}


def test_resolve_config_section_errors() -> None:
    with pytest.raises(ConfigError, match='Config section not found'):
        resolve_config_section({'a': {}}, 'a.b')
    with pytest.raises(ConfigError, match='must be a mapping'):
        resolve_config_section({'a': 'x'}, 'a')


def test_render_config_no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_format_toml_value_list() -> None:
    value = config.format_toml_value([1, 'a'])
    assert value == json.dumps([1, 'a'], ensure_ascii=True)


def test_set_nested_section_overwrites_non_mapping() -> None:
    payload = {'section': 'value'}
    config.set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_preserves_mapping() -> None:
    payload = {'section': {'existing': 1}}
    config.set_nested_section(payload, 'section.child', {'alpha': 1})
    assert payload['section']['existing'] == 1
    assert payload['section']['child']['alpha'] == 1


def test_set_nested_section_empty_section() -> None:
    payload = {'alpha': 1}
    config.set_nested_section(payload, '', {'beta': 2})
    assert payload['alpha'] == 1
    assert payload['beta'] == 2


def test_render_config_template_rejects_json_section() -> None:
    with pytest.raises(ValueError, match='JSON config template does not support config sections'):
        config.render_config_template(
            {'alpha': 1},
            prefix='DI_EFFECT_',
            config_section='policy',
            template_format='json',
        )


def test_render_config_template_json_top_level() -> None:
    payload = config.render_config_template(
        {'alpha': 1},
        prefix='DI_EFFECT_',
        config_section=None,
        template_format='json',
    )
    data = parse_json_mapping_text(payload)
    assert data['alpha'] == 1


def test_render_config_template_toml_env_map() -> None:
    payload = config.render_config_template(
        {'alpha': 'x'},
        prefix='DI_EFFECT_',
        config_section='policy',
        template_format='toml',
        surface='policy.run',
    )
    assert '# Surface: policy.run' in payload
    assert '# Env mapping:' in payload
    assert '[policy]' in payload
    assert 'alpha = "x"' in payload


def test_render_config_template_toml_no_keys() -> None:
    payload = config.render_config_template(
        {},
        prefix='DI_EFFECT_',
        config_section=None,
        template_format='toml',
    )
    assert '# Config template generated' in payload
    assert '# Env mapping:' not in payload


def test_render_export_config_rejects_json_section() -> None:
    with pytest.raises(ValueError, match='JSON config export does not support config sections'):
        config.render_export_config(
            {'alpha': 1},
            config_section='policy',
            export_format='json',
        )


def test_render_export_config_json_top_level() -> None:
    payload = config.render_export_config(
        {'alpha': 1},
        config_section=None,
        export_format='json',
    )
    data = parse_json_mapping_text(payload)
    assert data['alpha'] == 1


def test_render_export_config_toml_section() -> None:
    payload = config.render_export_config(
        {'alpha': 1},
        config_section='policy',
        export_format='toml',
    )
    assert '[policy]' in payload


def test_env_prefix_from_path_none() -> None:
    assert env_prefix_from_path(None) is None


def test_env_prefix_from_path_slugifies_path_stem() -> None:
    assert (
        env_prefix_from_path(
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/model/constants.py')
        )
        == 'DI_EFFECT_CONSTANTS_'
    )


def test_resolve_env_prefix_uses_module_profile_env() -> None:
    assert (
        resolve_env_prefix(
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py')
        )
        == 'DI_EFFECT_RUN_POLICY_'
    )


def test_collect_env_keys_skips_empty_suffix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_', '1')
    monkeypatch.setenv('DI_EFFECT_ALPHA', '2')
    keys = collect_env_keys('DI_EFFECT_')
    assert 'alpha' in keys
    assert '' not in keys


def test_merge_keys_without_requested() -> None:
    result = config.merge_keys([], ['b'], {'a': 1}, {'c': 2})
    assert result == ['a', 'b', 'c']


def test_load_config_file_rejects_bad_toml(tmp_path: Path) -> None:
    invalid_toml = tmp_path / 'config.toml'
    write_toml_text_file(invalid_toml, '=')
    with pytest.raises(ConfigError, match='Failed to parse TOML config file'):
        load_config_mapping(str(invalid_toml), section=None)


def test_load_config_file_rejects_missing_toml(tmp_path: Path) -> None:
    missing_toml = tmp_path / 'config.toml'
    with pytest.raises(ConfigError, match='Failed to read TOML config file'):
        load_config_mapping(str(missing_toml), section=None)


def test_load_config_file_read_error(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.json'
    config_path.write_text('{}', encoding='utf-8')

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise OSError('boom')

    with pytest.raises(ConfigError, match='Failed to read JSON config file'):
        load_config_mapping(str(config_path), section=None, loaders={'.json': _raise})


def test_resolve_config_section_requires_mapping() -> None:
    with pytest.raises(ConfigError, match='must contain a mapping'):
        resolve_config_section([], None)


def test_resolve_config_section_top_level_mapping() -> None:
    data = {'alpha': 1}
    assert resolve_config_section(data, None) == data


def test_resolve_values_file_source() -> None:
    resolved = config.resolve_values(['alpha'], {}, {}, {'alpha': 1})
    assert resolved[0].source == 'file'


def test_render_config_includes_paths(monkeypatch: pytest.MonkeyPatch) -> None:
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
