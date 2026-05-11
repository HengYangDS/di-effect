"""Additional tests for config utilities and edge paths."""

# ============================================================================
# Imports
# ============================================================================

import types
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_stdlib.config._env_support as _env_support
import di_effect_stdlib.config.base as config_base
import di_effect_stdlib.config.loaders.core as loaders_core
import di_effect_stdlib.config.loaders.dispatch as config_loaders
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.config.loaders.dispatch import load_config_file
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file_fallback
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.config.loaders.merge import merge_mappings
from di_effect_stdlib.config.sources.layers.mapping import MappingSource
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_normalize_extension_and_build_loaders() -> None:
    assert config_loaders._normalize_extension('YAML') == '.yaml'
    assert config_loaders._normalize_extension('.ini') == '.ini'
    with pytest.raises(ValueError):
        config_loaders._normalize_extension('')

    def loader(_path: object) -> object:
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


def test_load_config_file_requires_extension(tmp_path: Path) -> None:
    path = tmp_path / 'settings'
    path.write_text('value=1', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_config_file(str(path), loaders=config_loaders.build_config_loaders())


def test_load_config_file_requires_loader_mapping(tmp_path: Path) -> None:
    path = tmp_path / 'settings.json'
    path.write_text('{"value": 1}', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_config_file(str(path), loaders=['not-a-mapping'])


def test_load_config_file_unsupported_extension_reports_supported(tmp_path: Path) -> None:
    path = tmp_path / 'settings.yaml'
    path.write_text('value: 1', encoding='utf-8')
    with pytest.raises(ConfigError) as exc:
        load_config_file(str(path), loaders=config_loaders.build_config_loaders())
    supported = exc.value.context.get('supported')
    assert isinstance(supported, tuple)
    assert '.json' in supported


def test_merge_mappings_rejects_non_mapping() -> None:
    with pytest.raises(ConfigError):
        merge_mappings({'a': 1}, ['bad'])


def test_load_toml_mapping_rejects_non_mapping_payload(tmp_path: Path) -> None:
    path = tmp_path / 'bad.toml'
    write_toml_text_file(path, 'x=1')
    with pytest.raises(TypeError, match='top-level table'):
        load_toml_mapping(
            path,
            parse_toml_mapping_fn=lambda *_args, **_kwargs: ['not', 'a', 'mapping'],
        )


def test_load_toml_mapping_raises_value_error_on_invalid_syntax(tmp_path: Path) -> None:
    path = tmp_path / 'bad.toml'
    write_toml_text_file(path, 'x = [1,,2]')
    with pytest.raises(ValueError):
        load_toml_mapping(path)


def test_load_toml_mapping_raises_file_not_found_for_missing_path(tmp_path: Path) -> None:
    missing = tmp_path / 'missing.toml'
    with pytest.raises(FileNotFoundError):
        load_toml_mapping(missing)


def test_load_env_file_error_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class DotenvError:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> NoReturn:
            raise OSError('boom')

    path = tmp_path / '.env'
    path.write_text('KEY=VALUE', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_env_file(str(path), dotenv_dependency=DotenvError())

    class DotenvParseError:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> NoReturn:
            raise RuntimeError('parse')

    with pytest.raises(ConfigError):
        load_env_file(str(path), dotenv_dependency=DotenvParseError())


def test_load_env_file_requires_dependency(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class MissingDotenv:
        available = False

    path = tmp_path / '.env'
    path.write_text('OK=1', encoding='utf-8')
    with pytest.raises(ConfigError) as exc:
        load_env_file(str(path), dotenv_dependency=MissingDotenv())
    assert exc.value.context.get('dependency') == 'python-dotenv'


def test_load_env_file_uses_files_compat_dotenv_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class DotenvModule:
        @staticmethod
        def dotenv_values(_path: object) -> object:
            return {'OK': '1'}

    class DotenvDependency:
        available = True

        @staticmethod
        def require(_feature: object) -> object:
            return DotenvModule

    path = tmp_path / '.env'
    path.write_text('OK=1\n', encoding='utf-8')
    assert load_env_file(str(path), dotenv_dependency=DotenvDependency()) == {'OK': '1'}


def test_load_env_file_fallback_reraises_non_dependency(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _raise(_path: object) -> NoReturn:
        raise ConfigError('boom', path=_path, dependency='other')

    path = tmp_path / '.env'
    with pytest.raises(ConfigError):
        load_env_file_fallback(str(path), load_env_file_fn=_raise)


def test_load_env_file_fallback_read_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise OSError('boom')

    path = tmp_path / '.env'
    with pytest.raises(ConfigError):
        load_env_file_fallback(
            str(path),
            load_env_file_fn=lambda _path: load_env_file(
                _path,
                dotenv_dependency=type('MissingDotenv', (), {'available': False})(),
            ),
            open_file_fn=_raise,
        )


def test_resolve_env_target_type_defaults() -> None:
    assert _env_support._resolve_env_target_type('float', None) == 'float'
    assert _env_support._resolve_env_target_type(None, None) == 'str'
    assert _env_support._resolve_env_target_type(None, 1) == 'int'


def test_load_env_file_filters_empty_keys(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class DotenvValues:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> object:
            return {'': 'skip', 'OK': '1'}

    path = tmp_path / '.env'
    path.write_text('OK=1', encoding='utf-8')
    assert load_env_file(str(path), dotenv_dependency=DotenvValues()) == {'OK': '1'}


def test_load_env_file_fallback_parses_when_dotenv_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class MissingDotenv:
        available = False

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
    assert load_env_file_fallback(
        str(path),
        load_env_file_fn=lambda _path: load_env_file(
            _path,
            dotenv_dependency=MissingDotenv(),
        ),
    ) == {
        'A': '1',
        'EMPTY': '',
        'QUOTED': 'hello',
        'SINGLE': 'world',
    }


def test_load_env_file_fallback_missing_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class MissingDotenv:
        available = False

    path = tmp_path / '.env'
    assert (
        load_env_file_fallback(
            str(path),
            load_env_file_fn=lambda _path: load_env_file(
                _path,
                dotenv_dependency=MissingDotenv(),
            ),
        )
        == {}
    )


def test_load_env_file_fallback_skips_blank_keys(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class MissingDotenv:
        available = False

    path = tmp_path / '.env'
    path.write_text('=skip\nOK=1\nOK=2\n', encoding='utf-8')
    assert load_env_file_fallback(
        str(path),
        load_env_file_fn=lambda _path: load_env_file(
            _path,
            dotenv_dependency=MissingDotenv(),
        ),
    ) == {'OK': '2'}


def test_dynaconf_returns_non_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDynaconf:
        def __init__(self, settings_files: object, **_kwargs: object) -> None:
            self._settings_files = settings_files

        def as_dict(self) -> object:
            return ['oops']

    stub = TestNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: TestNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, '_DYNACONF', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(['settings.toml'])


def test_dynaconf_raises_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDynaconf:
        def __init__(self, settings_files: object, **_kwargs: object) -> None:
            raise RuntimeError('boom')

    stub = TestNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: TestNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, '_DYNACONF', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(['settings.toml'])


def test_is_classvar_branches(monkeypatch: pytest.MonkeyPatch) -> None:
    assert config_base._is_classvar(config_base.ClassVar) is True
    assert config_base._is_classvar(config_base.ClassVar[int]) is True

    class Dummy:
        pass

    sentinel = Dummy()
    monkeypatch.setattr(config_base, 'ClassVar', sentinel)
    other = Dummy()
    assert config_base._is_classvar(other) is True

    class ClassVarProbe:
        def __getattribute__(self, name: object) -> object:
            if name == '__class__':
                return config_base.typing.ClassVar
            return object.__getattribute__(self, name)

    monkeypatch.setattr(config_base.typing, 'ClassVar', object())
    assert config_base._is_classvar(ClassVarProbe()) is True


def test_resolve_config_value_returns_none() -> None:
    sources = StrategyRegistry()
    assert config_base._resolve_config_value('missing', object, {}, sources) is None


def test_merge_mappings_skips_empty() -> None:
    merged = merge_mappings({}, {'a': 1})
    assert merged == {'a': 1}


def test_mapping_source_returns_none_for_missing_key() -> None:
    source = MappingSource(mapping={'present': 1})
    assert source.get('missing', object, {}) is None


def test_merge_mappings_deep_merges_mapping_values() -> None:
    base = {'nested': types.MappingProxyType({'a': 1})}
    overlay = {'nested': {'b': 2}}
    merged = merge_mappings(base, overlay)
    assert merged['nested'] == {'a': 1, 'b': 2}


def test_load_dynaconf_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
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
def test_load_pydantic_missing_dependency(
    monkeypatch: pytest.MonkeyPatch, loader_func: object
) -> None:
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: False)
    with pytest.raises(ConfigError) as exc:
        loader_func(object, {})
    assert exc.value.context.get('dependency') == 'pydantic'


def test_load_pydantic_any_model_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return object()

    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)

    def _raise(_model: object) -> NoReturn:
        raise AttributeError('missing')

    monkeypatch.setattr(loaders_core, 'resolve_model_validator', _raise)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic_any_model(object, {})
    assert exc.value.context.get('dependency') == 'pydantic'


def test_load_pydantic_model_validation_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return object()

    class DummyModel:
        __name__ = 'DummyModel'

        @staticmethod
        def parse_obj(_payload: object) -> NoReturn:
            raise ValueError('boom')

    monkeypatch.setattr(loaders_core, '_PYDANTIC', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)
    monkeypatch.setattr(loaders_core, 'resolve_pydantic_error', lambda _p: ValueError)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic_model(DummyModel, {'x': 1})
    assert exc.value.context.get('model') == 'DummyModel'


def test_load_pydantic2_model_validation_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return object()

    class DummyModel:
        __name__ = 'DummyModel'

        @staticmethod
        def model_validate(_payload: object) -> NoReturn:
            raise TypeError('boom')

    monkeypatch.setattr(loaders_core, '_PYDANTIC_V2', DummyOptional())
    monkeypatch.setattr(loaders_core, 'optional_available', lambda _opt: True)
    monkeypatch.setattr(loaders_core, 'resolve_pydantic_error', lambda _p: ValueError)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic2_model(DummyModel, {'x': 1})
    assert exc.value.context.get('model') == 'DummyModel'
