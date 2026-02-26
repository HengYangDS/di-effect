"""Additional tests for config utilities and edge paths."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import types

import pytest

import di_effect_stdlib.config.base as config_base
import di_effect_stdlib.config.env as config_env
import di_effect_stdlib.config.loaders.core as loaders_core
import di_effect_stdlib.config.loaders.files as loaders_files
import di_effect_stdlib.config.loaders.registry as config_loaders
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.config.loaders.files import load_env_file
from di_effect_stdlib.config.loaders.files import load_env_file_fallback
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.config.loaders.merge import merge_mappings
from di_effect_stdlib.config.loaders.registry import load_config_file
from di_effect_stdlib.config.sources.mapping import MappingSource

# ============================================================================
# Helpers
# ============================================================================


def _default_loaders():
    return config_loaders.build_config_loaders()


# ============================================================================
# Tests
# ============================================================================


def test_normalize_extension_and_build_loaders():
    assert config_loaders._normalize_extension('YAML') == '.yaml'
    assert config_loaders._normalize_extension('.ini') == '.ini'
    with pytest.raises(ValueError):
        config_loaders._normalize_extension('')

    def loader(_path):
        return {'ok': True}

    loaders = config_loaders.build_config_loaders(
        extra_loaders={'yaml': loader}, include_defaults=False
    )
    assert loaders['.yaml']('ignored')['ok'] is True

    with pytest.raises(RuntimeError, match='Global config loader registry was removed'):
        config_loaders.register_config_loader('yaml', loader)
    with pytest.raises(RuntimeError, match='Global config loader registry was removed'):
        config_loaders.list_config_loaders()
    with pytest.raises(RuntimeError, match='Global config loader registry was removed'):
        config_loaders.reset_config_loaders()


def test_load_config_file_requires_extension(tmp_path):
    path = tmp_path / 'settings'
    path.write_text('value=1', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_config_file(str(path), loaders=_default_loaders())


def test_load_config_file_requires_loader_mapping(tmp_path):
    path = tmp_path / 'settings.json'
    path.write_text('{"value": 1}', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_config_file(str(path), loaders=['not-a-mapping'])


def test_load_config_file_unsupported_extension_reports_supported(tmp_path):
    path = tmp_path / 'settings.yaml'
    path.write_text('value: 1', encoding='utf-8')
    with pytest.raises(ConfigError) as exc:
        load_config_file(str(path), loaders=_default_loaders())
    supported = exc.value.context.get('supported')
    assert isinstance(supported, tuple)
    assert '.json' in supported


def test_merge_mappings_rejects_non_mapping():
    with pytest.raises(ConfigError):
        merge_mappings({'a': 1}, ['bad'])


def test_load_json_invalid_mapping(tmp_path):
    path = tmp_path / 'list.json'
    path.write_text('[1, 2, 3]', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_json_file(str(path))


def test_load_json_parse_error(tmp_path):
    path = tmp_path / 'bad.json'
    path.write_text('{bad json', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_json_file(str(path))


def test_load_json_with_bom(tmp_path):
    path = tmp_path / 'bom.json'
    path.write_text('\ufeff{"ok": true}', encoding='utf-8')
    assert load_json_file(str(path)) == {'ok': True}


def test_load_json_missing_path(tmp_path):
    missing = tmp_path / 'missing.json'
    with pytest.raises(ConfigError):
        load_json_file(str(missing))


def test_load_toml_invalid_mapping(monkeypatch, tmp_path):
    class FakeTomllib:
        @staticmethod
        def load(_handle):
            return ['not', 'a', 'mapping']

    monkeypatch.setattr(loaders_files, 'tomllib', FakeTomllib)
    path = tmp_path / 'bad.toml'
    path.write_text('x=1', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_toml_file(str(path))


def test_load_toml_parse_error(tmp_path):
    path = tmp_path / 'bad.toml'
    path.write_text('x = [1,,2]', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_toml_file(str(path))


def test_load_toml_missing_path(tmp_path):
    missing = tmp_path / 'missing.toml'
    with pytest.raises(ConfigError):
        load_toml_file(str(missing))


def test_load_env_file_error_paths(monkeypatch, tmp_path):
    class DotenvError:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def dotenv_values(_path):
            raise OSError('boom')

    monkeypatch.setattr(loaders_files, '_DOTENV', DotenvError())
    path = tmp_path / '.env'
    path.write_text('KEY=VALUE', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_env_file(str(path))

    class DotenvParseError:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def dotenv_values(_path):
            raise RuntimeError('parse')

    monkeypatch.setattr(loaders_files, '_DOTENV', DotenvParseError())
    with pytest.raises(ConfigError):
        load_env_file(str(path))


def test_load_env_file_requires_dependency(monkeypatch, tmp_path):
    class MissingDotenv:
        available = False

    monkeypatch.setattr(loaders_files, '_DOTENV', MissingDotenv())
    path = tmp_path / '.env'
    path.write_text('OK=1', encoding='utf-8')
    with pytest.raises(ConfigError) as exc:
        load_env_file(str(path))
    assert exc.value.context.get('dependency') == 'python-dotenv'


def test_load_env_file_fallback_reraises_non_dependency(monkeypatch, tmp_path):
    def _raise(_path):
        raise ConfigError('boom', path=_path, dependency='other')

    monkeypatch.setattr(loaders_files, 'load_env_file', _raise)
    path = tmp_path / '.env'
    with pytest.raises(ConfigError):
        load_env_file_fallback(str(path))


def test_load_env_file_fallback_read_error(monkeypatch, tmp_path):
    class MissingDotenv:
        available = False

    def _raise(*_args, **_kwargs):
        raise OSError('boom')

    monkeypatch.setattr(loaders_files, '_DOTENV', MissingDotenv())
    monkeypatch.setattr(builtins, 'open', _raise)
    path = tmp_path / '.env'
    with pytest.raises(ConfigError):
        load_env_file_fallback(str(path))


def test_resolve_env_target_type_defaults():
    assert config_env._resolve_env_target_type('float', None) == 'float'
    assert config_env._resolve_env_target_type(None, None) == 'str'
    assert config_env._resolve_env_target_type(None, 1) == 'int'


def test_load_env_file_filters_empty_keys(monkeypatch, tmp_path):
    class DotenvValues:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def dotenv_values(_path):
            return {'': 'skip', 'OK': '1'}

    monkeypatch.setattr(loaders_files, '_DOTENV', DotenvValues())
    path = tmp_path / '.env'
    path.write_text('OK=1', encoding='utf-8')
    assert load_env_file(str(path)) == {'OK': '1'}


def test_load_env_file_fallback_parses_when_dotenv_missing(monkeypatch, tmp_path):
    class MissingDotenv:
        available = False

    monkeypatch.setattr(loaders_files, '_DOTENV', MissingDotenv())
    path = tmp_path / '.env'
    path.write_text(
        '\n'.join(
            [
                '# comment',
                'A=1',
                'EMPTY=',
                'QUOTED="hello"',
                "SINGLE='world'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    assert load_env_file_fallback(str(path)) == {
        'A': '1',
        'EMPTY': '',
        'QUOTED': 'hello',
        'SINGLE': 'world',
    }


def test_load_env_file_fallback_missing_file(monkeypatch, tmp_path):
    class MissingDotenv:
        available = False

    monkeypatch.setattr(loaders_files, '_DOTENV', MissingDotenv())
    path = tmp_path / '.env'
    assert load_env_file_fallback(str(path)) == {}


def test_load_env_file_fallback_skips_blank_keys(monkeypatch, tmp_path):
    class MissingDotenv:
        available = False

    monkeypatch.setattr(loaders_files, '_DOTENV', MissingDotenv())
    path = tmp_path / '.env'
    path.write_text('=skip\nOK=1\nOK=2\n', encoding='utf-8')
    assert load_env_file_fallback(str(path)) == {'OK': '2'}


def test_dynaconf_returns_non_mapping(monkeypatch):
    class DummyDynaconf:
        def __init__(self, settings_files, **_kwargs):
            self._settings_files = settings_files

        def as_dict(self):
            return ['oops']

    stub = types.SimpleNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: types.SimpleNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, '_DYNACONF', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(['settings.toml'])


def test_dynaconf_raises_exception(monkeypatch):
    class DummyDynaconf:
        def __init__(self, settings_files, **_kwargs):
            raise RuntimeError('boom')

    stub = types.SimpleNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: types.SimpleNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, '_DYNACONF', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(['settings.toml'])


def test_is_classvar_branches(monkeypatch):
    assert config_base._is_classvar(config_base.ClassVar) is True
    assert config_base._is_classvar(config_base.ClassVar[int]) is True

    class Dummy:
        pass

    sentinel = Dummy()
    monkeypatch.setattr(config_base, 'ClassVar', sentinel)
    other = Dummy()
    assert config_base._is_classvar(other) is True

    class ClassVarProbe:
        def __getattribute__(self, name):
            if name == '__class__':
                return config_base.typing.ClassVar
            return object.__getattribute__(self, name)

    monkeypatch.setattr(config_base.typing, 'ClassVar', object())
    assert config_base._is_classvar(ClassVarProbe()) is True


def test_resolve_config_value_returns_none():
    sources = StrategyRegistry()
    assert config_base._resolve_config_value('missing', object, {}, sources) is None


def test_merge_mappings_skips_empty():
    merged = merge_mappings({}, {'a': 1})
    assert merged == {'a': 1}


def test_mapping_source_returns_none_for_missing_key():
    source = MappingSource(mapping={'present': 1})
    assert source.get('missing', object, {}) is None


def test_merge_mappings_deep_merges_mapping_values():
    base = {'nested': types.MappingProxyType({'a': 1})}
    overlay = {'nested': {'b': 2}}
    merged = merge_mappings(base, overlay)
    assert merged['nested'] == {'a': 1, 'b': 2}


def test_load_dynaconf_missing_dependency(monkeypatch):
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: False)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_dynaconf_settings(['settings.toml'])
    assert exc.value.context.get('dependency') == 'dynaconf'


@pytest.mark.parametrize(
    'loader_func',
    [
        loaders_core.load_pydantic_model,
        loaders_core.load_pydantic2_model,
        loaders_core.load_pydantic_any_model,
    ],
)
def test_load_pydantic_missing_dependency(monkeypatch, loader_func):
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: False)
    with pytest.raises(ConfigError) as exc:
        loader_func(object, {})
    assert exc.value.context.get('dependency') == 'pydantic'


def test_load_pydantic_any_model_unsupported(monkeypatch):
    class DummyOptional:
        available = True

        def require(self, _feature):
            return object()

    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)

    def _raise(_model):
        raise AttributeError('missing')

    monkeypatch.setattr(loaders_core, 'resolve_model_validator', _raise)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic_any_model(object, {})
    assert exc.value.context.get('dependency') == 'pydantic'


def test_load_pydantic_model_validation_error(monkeypatch):
    class DummyOptional:
        available = True

        def require(self, _feature):
            return object()

    class DummyModel:
        __name__ = 'DummyModel'

        @staticmethod
        def parse_obj(_payload):
            raise ValueError('boom')

    monkeypatch.setattr(loaders_core, '_PYDANTIC', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)
    monkeypatch.setattr(loaders_core, 'resolve_pydantic_error', lambda _p: ValueError)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic_model(DummyModel, {'x': 1})
    assert exc.value.context.get('model') == 'DummyModel'


def test_load_pydantic2_model_validation_error(monkeypatch):
    class DummyOptional:
        available = True

        def require(self, _feature):
            return object()

    class DummyModel:
        __name__ = 'DummyModel'

        @staticmethod
        def model_validate(_payload):
            raise TypeError('boom')

    monkeypatch.setattr(loaders_core, '_PYDANTIC_V2', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)
    monkeypatch.setattr(loaders_core, 'resolve_pydantic_error', lambda _p: ValueError)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic2_model(DummyModel, {'x': 1})
    assert exc.value.context.get('model') == 'DummyModel'
