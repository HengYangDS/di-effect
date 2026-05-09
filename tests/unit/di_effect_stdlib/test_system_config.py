"""Tests for stdlib env/config helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_core.config.env as env_module
import di_effect_stdlib.config.base as config_base
import di_effect_stdlib.config.loaders.core as loaders_core
import di_effect_stdlib.config.loaders.dispatch as config_loaders
import di_effect_stdlib.config.sources.core as config_sources
from di_effect_core.config.env import expand_env_var
from di_effect_core.config.env import get_env_raw
from di_effect_core.config.env import with_env
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.env import EnvReader
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import get_env_dict
from di_effect_stdlib.config.env import get_env_float
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.config.env import get_env_list
from di_effect_stdlib.config.env import require_env
from di_effect_stdlib.config.loaders.core import load_config
from di_effect_stdlib.config.loaders.dispatch import load_config_file
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.config.loaders.merge import merge_mappings
from di_effect_stdlib.config.sources.layers.mapping import MappingSource
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


class DemoConfig(BaseConfig):
    PORT: int = 8080
    DEBUG: bool = False
    NAME: str = 'demo'


# ============================================================================
# Tests
# ============================================================================


def test_env_helpers_cast_and_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DEMO_PORT', '9000')
    monkeypatch.setenv('DEMO_DEBUG', 'true')
    monkeypatch.setenv('DEMO_LIST', '1,2,3')
    monkeypatch.setenv('DEMO_DICT', '{"a": 1}')
    monkeypatch.setenv('DEMO_PIPE', '4|5')

    assert get_env_raw('demo_port') == '9000'
    if os.name != 'nt':
        assert get_env_raw('demo_port', case_insensitive=False) is None
    assert get_env_int('demo_port') == 9000
    assert get_env_bool('demo_debug') is True
    assert get_env_list('demo_list') == ['1', '2', '3']
    assert get_env_list('demo_pipe', delimiter='|', element_type=int) == [4, 5]
    assert get_env_dict('demo_dict') == {'a': 1}

    monkeypatch.setenv('DEMO_FLOAT', '1.5')
    assert get_env_float('demo_float') == 1.5


def test_env_reader_with_mapping() -> None:
    environ = {
        'DEMO_PORT': '1234',
        'DEMO_DEBUG': 'true',
        'DEMO_LIST': '1,2',
        'DEMO_DICT': '{"a": 1}',
    }
    reader = EnvReader(environ)
    assert reader.get_int('demo_port') == 1234
    assert reader.get_bool('demo_debug') is True
    assert reader.get_list('demo_list') == ['1', '2']
    assert reader.get_dict('demo_dict') == {'a': 1}
    assert reader.get('missing', default='x') == 'x'
    assert get_env('demo_port', environ=environ) == '1234'
    assert get_env('demo_port', environ=environ, case_insensitive=False) is None


def test_get_env_invalid_cast_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('BAD_INT', 'oops')
    with pytest.raises(ConfigError):
        get_env('bad_int', default=1)


def test_require_env_and_with_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('REQUIRED_KEY', raising=False)
    with pytest.raises(RuntimeError):
        require_env('REQUIRED_KEY')

    with with_env(REQUIRED_KEY='ok'):
        assert require_env('required_key') == 'ok'

    assert os.environ.get('REQUIRED_KEY') is None


def test_expand_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('TEST_HOME', 'root')
    expr = '%TEST_HOME%/data' if os.name == 'nt' else '$TEST_HOME/data'
    expanded = expand_env_var(expr)
    assert expanded.replace('\\', '/').endswith('root/data')

    with pytest.raises(RuntimeError):
        expand_env_var(expr, max_depth=0)

    assert expand_env_var('plain', max_depth=0) == 'plain'
    assert expand_env_var('') == ''


def test_base_config_populates_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('PORT', '7070')
    monkeypatch.setenv('DEBUG', 'false')
    monkeypatch.setenv('NAME', 'api')
    config = DemoConfig()
    assert config.PORT == 7070
    assert config.DEBUG is False
    assert config.NAME == 'api'

    config_override = DemoConfig(PORT=6060)
    assert config_override.PORT == 6060
    assert DemoConfig.from_dict({'PORT': 5050}).PORT == 5050
    assert DemoConfig.from_env().PORT == 7070
    assert config.to_dict()['NAME'] == 'api'
    assert 'DemoConfig' in repr(config)


def test_base_config_invalid_cast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('PORT', 'nope')
    with pytest.raises(ConfigError):
        _ = DemoConfig()


def test_get_env_additional_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('EMPTY_VAL', '')
    monkeypatch.setenv('CAST_ME', 'hi')
    monkeypatch.setenv('LIST_EMPTY', '')
    monkeypatch.setenv('LIST_BAD', 'a,b')
    monkeypatch.setenv('DICT_EMPTY', '')
    monkeypatch.setenv('MIXEDKEY', 'value')

    assert get_env('EMPTY_VAL') == ''
    assert get_env('EMPTY_VAL', default=5) == 5
    assert get_env('CAST_ME', caster=lambda v: v.upper()) == 'HI'
    assert get_env_list('LIST_EMPTY', default=[1, 2]) == [1, 2]
    assert get_env_dict('DICT_EMPTY') == {}
    with pytest.raises(ConfigError):
        get_env_list('LIST_BAD', element_type=int)

    assert get_env_raw('mixedkey') == 'value'
    if os.name != 'nt':
        assert get_env_raw('mixedkey', case_insensitive=False) is None

    assert env_module.resolve_env_key('missing', case_insensitive=False) is None
    monkeypatch.setattr(env_module.os, 'environ', {'MiXeD': '1'})
    assert env_module.resolve_env_key('mixed', case_insensitive=True) == 'MiXeD'


def test_base_config_skips_private_and_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('REQUIRED', raising=False)

    class ExtraConfig(BaseConfig):
        _PRIVATE: str = 'skip'
        REQUIRED: int
        OPTIONAL: int = 1

    cfg = ExtraConfig()
    assert '_PRIVATE' not in cfg.__dict__
    assert 'REQUIRED' not in cfg.__dict__
    assert cfg.OPTIONAL == 1


def test_config_source_registry_removed() -> None:
    with pytest.raises(RuntimeError, match='Global config source registry was removed'):
        config_sources.list_config_sources()

    class AlwaysNone:
        def get(self, name: object, owner: object, overrides: object) -> None:
            return None

    with pytest.raises(RuntimeError, match='Global config source registry was removed'):
        config_sources.register_config_source(AlwaysNone(), priority=100)

    with pytest.raises(RuntimeError, match='Global config source registry was removed'):
        config_sources.reset_config_sources()


def test_config_file_loaders_and_merge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    json_path = tmp_path / 'settings.json'
    json_path.write_text('{"service": {"host": "localhost"}}', encoding='utf-8')
    toml_path = tmp_path / 'settings.toml'
    write_toml_mapping_text_file(toml_path, '[service]\nport = 8080\n')

    assert load_json_mapping(json_path) == {'service': {'host': 'localhost'}}
    assert load_toml_mapping(toml_path) == {'service': {'port': 8080}}

    merged = merge_mappings(
        load_json_mapping(json_path),
        load_toml_mapping(toml_path),
        {'service': {'host': 'override'}, 'debug': True},
    )
    assert merged == {'service': {'host': 'override', 'port': 8080}, 'debug': True}

    loaders = config_loaders.build_config_loaders()
    assert load_config_file(str(json_path), loaders=loaders)['service']['host'] == 'localhost'
    assert load_config_file(str(toml_path), loaders=loaders)['service']['port'] == 8080

    bad_path = tmp_path / 'settings.unknown'
    bad_path.write_text('x=1', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_config_file(str(bad_path), loaders=loaders)

    class MissingDotenv:
        available = False

    env_path = tmp_path / '.env'
    env_path.write_text('KEY=VALUE\n', encoding='utf-8')
    with pytest.raises(ConfigError):
        load_env_file(str(env_path), dotenv_dependency=MissingDotenv())


def test_load_config_layers_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class LayeredConfig(BaseConfig):
        PORT: int = 100
        NAME: str = 'default'
        DEBUG: bool = False

    config_path = tmp_path / 'settings.json'
    config_path.write_text('{"PORT": 1111, "NAME": "file", "DEBUG": true}', encoding='utf-8')

    monkeypatch.setenv('PORT', '2222')
    monkeypatch.setenv('NAME', 'env')

    cfg = load_config(
        LayeredConfig,
        files=[str(config_path)],
        file_loaders=config_loaders.build_config_loaders(),
        overrides={'PORT': 3333},
    )

    assert cfg.PORT == 3333
    assert cfg.NAME == 'env'
    assert cfg.DEBUG is True


def test_load_config_env_disabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class EnvDisabledConfig(BaseConfig):
        NAME: str = 'default'

    config_path = tmp_path / 'settings.json'
    config_path.write_text('{"NAME": "file"}', encoding='utf-8')
    monkeypatch.setenv('NAME', 'env')

    cfg = load_config(
        EnvDisabledConfig,
        files=[str(config_path)],
        file_loaders=config_loaders.build_config_loaders(),
        env=False,
    )

    assert cfg.NAME == 'file'


def test_load_config_requires_file_loaders(tmp_path: Path) -> None:
    class LoaderRequiredConfig(BaseConfig):
        NAME: str = 'default'

    config_path = tmp_path / 'settings.json'
    config_path.write_text('{"NAME": "file"}', encoding='utf-8')

    with pytest.raises(ConfigError, match='Config file loaders are required'):
        load_config(
            LoaderRequiredConfig,
            files=[str(config_path)],
        )


def test_load_config_mapping_layers() -> None:
    class MappingConfig(BaseConfig):
        PORT: int = 80
        NAME: str = 'default'

    cfg = load_config(
        MappingConfig,
        mappings=[{'PORT': 8080}, {}],
        env=False,
    )

    assert cfg.PORT == 8080
    assert cfg.NAME == 'default'


def test_build_config_sources_respects_flags() -> None:
    sources = config_sources.build_config_sources(
        layers=[('layer:0', {'A': 1}), ('layer:1', {})],
        include_overrides=False,
        include_env=False,
        include_defaults=False,
    )
    items = list(sources)
    assert len(items) == 1
    assert isinstance(items[0], MappingSource)
    assert items[0].source == 'layer:0'


def test_is_classvar_origin() -> None:
    from typing import ClassVar

    class DummyHint:
        __origin__ = ClassVar

    assert config_base._is_classvar(DummyHint) is True


def test_dynaconf_loader_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingDynaconf:
        available = False

    monkeypatch.setattr(loaders_core, '_DYNACONF', MissingDynaconf())
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(['settings.toml'])


def test_dynaconf_loader_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDynaconf:
        def __init__(self, settings_files: object, **_kwargs: object) -> None:
            self._settings_files = settings_files

        def as_dict(self) -> object:
            return {'app': {'name': 'demo'}, 'files': tuple(self._settings_files)}

    stub = TestNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: TestNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, '_DYNACONF', stub)

    data = loaders_core.load_dynaconf_settings(['settings.toml'])
    assert data['app']['name'] == 'demo'


def test_pydantic_loader_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingPydantic:
        available = False

    class DummyModel:
        @classmethod
        def parse_obj(cls, _data: object) -> object:
            return cls()

    monkeypatch.setattr(loaders_core, '_PYDANTIC', MissingPydantic())
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic_model(DummyModel, {'value': 1})


def test_pydantic_loader_validation_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def parse_obj(cls, _data: object) -> NoReturn:
            raise ValueError('bad')

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic_model(DummyModel, {'value': 1})


def test_pydantic_loader_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        def __init__(self, value: object) -> None:
            self.value = value

        @classmethod
        def parse_obj(cls, data: object) -> object:
            return cls(data['value'])

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC', stub)
    model = loaders_core.load_pydantic_model(DummyModel, {'value': 2})
    assert model.value == 2


def test_pydantic2_loader_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingPydantic:
        available = False

    class DummyModel:
        @classmethod
        def model_validate(cls, _data: object) -> object:
            return cls()

    monkeypatch.setattr(loaders_core, '_PYDANTIC_V2', MissingPydantic())
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic2_model(DummyModel, {'value': 1})


def test_pydantic2_loader_validation_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def model_validate(cls, _data: object) -> NoReturn:
            raise ValueError('bad')

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC_V2', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic2_model(DummyModel, {'value': 1})


def test_pydantic2_loader_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        def __init__(self, value: object) -> None:
            self.value = value

        @classmethod
        def model_validate(cls, data: object) -> object:
            return cls(data['value'])

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC_V2', stub)
    model = loaders_core.load_pydantic2_model(DummyModel, {'value': 3})
    assert model.value == 3


def test_pydantic_any_loader_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingPydantic:
        available = False

    class DummyModel:
        @classmethod
        def parse_obj(cls, _data: object) -> object:
            return cls()

    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', MissingPydantic())
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic_any_model(DummyModel, {'value': 1})


def test_pydantic_any_loader_prefers_model_validate(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        def __init__(self, value: object) -> None:
            self.value = value

        @classmethod
        def model_validate(cls, data: object) -> object:
            return cls(data['value'])

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', stub)
    model = loaders_core.load_pydantic_any_model(DummyModel, {'value': 4})
    assert model.value == 4


def test_pydantic_any_loader_falls_back_to_parse_obj(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        def __init__(self, value: object) -> None:
            self.value = value

        @classmethod
        def parse_obj(cls, data: object) -> object:
            return cls(data['value'])

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', stub)
    model = loaders_core.load_pydantic_any_model(DummyModel, {'value': 5})
    assert model.value == 5


def test_pydantic_any_loader_rejects_unknown_model(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        pass

    stub = TestNamespace(available=True, require=lambda _feature: stub)
    monkeypatch.setattr(loaders_core, '_PYDANTIC_ANY', stub)
    with pytest.raises(ConfigError):
        loaders_core.load_pydantic_any_model(DummyModel, {'value': 6})
