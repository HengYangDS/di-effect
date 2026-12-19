"""Additional tests for config utilities and edge paths."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
import types
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_stdlib.config._env_values as _env_values
import di_effect_stdlib.config.base as config_base
import di_effect_stdlib.config.loaders.core as loaders_core
import di_effect_stdlib.config.loaders.dispatch as config_loaders
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.config.loaders.dispatch import build_config_loaders
from di_effect_stdlib.config.loaders.dispatch import load_config_file
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.loaders.merge import merge_mappings
from di_effect_stdlib.config.sources.layers.mapping import MappingSource
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_normalize_extension_and_build_loaders() -> None:
    assert config_loaders._normalize_extension("YAML") == ".yaml"
    assert config_loaders._normalize_extension(".ini") == ".ini"
    with pytest.raises(ValueError):
        config_loaders._normalize_extension("")

    def loader(_path: object) -> object:
        return {"ok": True}

    loaders = config_loaders.build_config_loaders(
        extra_loaders={"yaml": loader}, include_defaults=False
    )
    assert loaders[".yaml"]("ignored")["ok"] is True

    names = sorted(vars(config_loaders))
    assert names == [
        "Callable",
        "ConfigError",
        "Mapping",
        "Path",
        "Sequence",
        "_DEFAULT_LOADERS",
        "__annotate__",
        "__builtins__",
        "__cached__",
        "__conditional_annotations__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "_load_toml",
        "_normalize_extension",
        "_wrap_loader",
        "build_config_loaders",
        "load_config_file",
        "load_env_file",
        "load_json_mapping",
        "normalize_non_empty_str",
        "tomllib",
    ]


def test_load_config_file_requires_extension(tmp_path: Path) -> None:
    path = tmp_path / "settings"
    path.write_text("value=1", encoding="utf-8")
    with pytest.raises(ConfigError, match="extension is required"):
        load_config_file(str(path), loaders=config_loaders.build_config_loaders())


def test_load_config_file_requires_loader_mapping(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"value": 1}', encoding="utf-8")
    with pytest.raises(TypeError, match="loaders must be a mapping"):
        load_config_file(str(path), loaders=["not-a-mapping"])


def test_load_config_file_unsupported_extension_reports_supported(tmp_path: Path) -> None:
    path = tmp_path / "settings.yaml"
    path.write_text("value: 1", encoding="utf-8")
    with pytest.raises(ConfigError, match="Unsupported config file extension") as exc:
        load_config_file(str(path), loaders=config_loaders.build_config_loaders())
    supported = exc.value.context.get("supported")
    assert isinstance(supported, tuple)
    assert ".json" in supported


def test_merge_mappings_rejects_non_mapping() -> None:
    with pytest.raises(TypeError, match="layers must be mappings"):
        merge_mappings({"a": 1}, ["bad"])


def test_toml_config_files_are_read_with_tomllib(tmp_path: Path) -> None:
    bad = tmp_path / "bad.toml"
    write_toml_text_file(bad, "x = [1,,2]")
    loaders = build_config_loaders()
    with pytest.raises(tomllib.TOMLDecodeError):
        load_config_file(str(bad), loaders=loaders)
    with pytest.raises(FileNotFoundError):
        load_config_file(str(tmp_path / "missing.toml"), loaders=loaders)


def test_load_env_file_error_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class DotenvError:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> NoReturn:
            raise OSError("boom")

    path = tmp_path / ".env"
    path.write_text("KEY=VALUE", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_env_file(str(path), dotenv_dependency=DotenvError())

    class DotenvParseError:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> NoReturn:
            raise RuntimeError("parse")

    with pytest.raises(ConfigError):
        load_env_file(str(path), dotenv_dependency=DotenvParseError())


def test_load_env_file_requires_dependency(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class MissingDotenv:
        available = False

    path = tmp_path / ".env"
    path.write_text("OK=1", encoding="utf-8")
    with pytest.raises(ConfigError) as exc:
        load_env_file(str(path), dotenv_dependency=MissingDotenv())
    assert exc.value.context.get("dependency") == "python-dotenv"


def test_load_env_file_uses_files_compat_dotenv_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class DotenvModule:
        @staticmethod
        def dotenv_values(_path: object) -> object:
            return {"OK": "1"}

    class DotenvDependency:
        available = True

        @staticmethod
        def require(_feature: object) -> object:
            return DotenvModule

    path = tmp_path / ".env"
    path.write_text("OK=1\n", encoding="utf-8")
    assert load_env_file(str(path), dotenv_dependency=DotenvDependency()) == {"OK": "1"}


def test_resolve_env_target_type_defaults() -> None:
    assert _env_values._resolve_env_target_type("float", None) == "float"
    assert _env_values._resolve_env_target_type(None, None) == "str"
    assert _env_values._resolve_env_target_type(None, 1) == "int"


def test_load_env_file_filters_empty_keys(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class DotenvValues:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def dotenv_values(_path: object) -> object:
            return {"": "skip", "OK": "1"}

    path = tmp_path / ".env"
    path.write_text("OK=1", encoding="utf-8")
    assert load_env_file(str(path), dotenv_dependency=DotenvValues()) == {"OK": "1"}


def test_dynaconf_returns_non_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDynaconf:
        def __init__(self, settings_files: object, **_kwargs: object) -> None:
            self._settings_files = settings_files

        def as_dict(self) -> object:
            return ["oops"]

    stub = TestNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: TestNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, "_DYNACONF", stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(["settings.toml"])


def test_dynaconf_raises_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDynaconf:
        def __init__(self, settings_files: object, **_kwargs: object) -> None:
            raise RuntimeError("boom")

    stub = TestNamespace(
        available=True,
        Dynaconf=DummyDynaconf,
        require=lambda _feature: TestNamespace(Dynaconf=DummyDynaconf),
    )
    monkeypatch.setattr(loaders_core, "_DYNACONF", stub)
    with pytest.raises(ConfigError):
        loaders_core.load_dynaconf_settings(["settings.toml"])


def test_is_classvar_branches(monkeypatch: pytest.MonkeyPatch) -> None:
    assert config_base._is_classvar(config_base.ClassVar) is True
    assert config_base._is_classvar(config_base.ClassVar[int]) is True

    class Dummy:
        pass

    sentinel = Dummy()
    monkeypatch.setattr(config_base, "ClassVar", sentinel)
    other = Dummy()
    assert config_base._is_classvar(other) is True

    class ClassVarProbe:
        def __getattribute__(self, name: object) -> object:
            if name == "__class__":
                return config_base.typing.ClassVar
            return object.__getattribute__(self, name)

    monkeypatch.setattr(config_base.typing, "ClassVar", object())
    assert config_base._is_classvar(ClassVarProbe()) is True


def test_resolve_config_value_returns_none() -> None:
    sources = StrategyRegistry()
    assert config_base._resolve_config_value("missing", object, {}, sources) is None


def test_merge_mappings_skips_empty() -> None:
    merged = merge_mappings({}, {"a": 1})
    assert merged == {"a": 1}


def test_mapping_source_returns_none_for_missing_key() -> None:
    source = MappingSource(mapping={"present": 1})
    assert source.get("missing", object, {}) is None


def test_merge_mappings_deep_merges_mapping_values() -> None:
    base = {"nested": types.MappingProxyType({"a": 1})}
    overlay = {"nested": {"b": 2}}
    merged = merge_mappings(base, overlay)
    assert merged["nested"] == {"a": 1, "b": 2}


def test_load_dynaconf_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loaders_core, "optional_available", lambda _opt: False)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_dynaconf_settings(["settings.toml"])
    assert exc.value.context.get("dependency") == "dynaconf"


@pytest.mark.parametrize(
    "loader_func",
    [
        loaders_core.load_pydantic_model,
    ],
)
def test_load_pydantic_missing_dependency(
    monkeypatch: pytest.MonkeyPatch, loader_func: object
) -> None:
    monkeypatch.setattr(loaders_core, "optional_available", lambda _opt: False)
    with pytest.raises(ConfigError) as exc:
        loader_func(object, {})
    assert exc.value.context.get("dependency") == "pydantic"


def test_load_pydantic_model_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return object()

    monkeypatch.setattr(loaders_core, "_PYDANTIC", DummyOptional())
    monkeypatch.setattr(loaders_core, "optional_available", lambda _opt: True)

    def _raise(_model: object) -> NoReturn:
        raise AttributeError("missing")

    monkeypatch.setattr(loaders_core, "resolve_model_validator", _raise)
    with pytest.raises(TypeError, match="Unsupported pydantic model 'object'"):
        loaders_core.load_pydantic_model(object, {})


def test_load_pydantic_model_validation_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return object()

    class DummyModel:
        __name__ = "DummyModel"

        @staticmethod
        def model_validate(_payload: object) -> NoReturn:
            raise ValueError("boom")

    monkeypatch.setattr(loaders_core, "_PYDANTIC", DummyOptional())
    monkeypatch.setattr(loaders_core, "optional_available", lambda _opt: True)
    monkeypatch.setattr(loaders_core, "resolve_pydantic_error", lambda _p: ValueError)
    with pytest.raises(ConfigError) as exc:
        loaders_core.load_pydantic_model(DummyModel, {"x": 1})
    assert exc.value.context.get("model") == "DummyModel"
