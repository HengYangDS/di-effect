"""Structured, type-safe configuration management.

Provides:
- BaseConfig for env/dict overrides with type-safe casting.
- Config file loaders for TOML/JSON/.env.
- Layered merge helpers for config composition.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import typing
from typing import Any
from typing import Callable
from typing import ClassVar
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type
from typing import TypeVar

from typing_extensions import Protocol

from di_effect_compat.attrs import frozen
from di_effect_compat.constants import DEFAULT_ENCODING
from di_effect_compat.toml import tomllib
from di_effect_core.exceptions import ConfigError as _ConfigError
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_core.result.core import Failure
from di_effect_core.strategies import StrategyRegistry
from di_effect_core.typing_utils import get_type_hints_cached
import di_effect_core.env as env_module
from di_effect_stdlib.casting import cast_result
from di_effect_stdlib.config_env import _resolve_env_target_type
from di_effect_stdlib.config_env import get_env
from di_effect_stdlib.config_env import get_env_bool
from di_effect_stdlib.config_env import get_env_dict
from di_effect_stdlib.config_env import get_env_float
from di_effect_stdlib.config_env import get_env_int
from di_effect_stdlib.config_env import get_env_list
from di_effect_stdlib.config_env import require_env

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    'BaseConfig',
    'ConfigCandidate',
    'ConfigSource',
    'MappingSource',
    'register_config_source',
    'list_config_sources',
    'reset_config_sources',
    'build_config_sources',
    'get_env',
    'get_env_bool',
    'get_env_int',
    'get_env_float',
    'get_env_list',
    'get_env_dict',
    'require_env',
    'load_env_file',
    'load_json_file',
    'load_toml_file',
    'load_config_file',
    'load_config',
    'load_dynaconf_settings',
    'load_pydantic_model',
    'register_config_loader',
    'list_config_loaders',
    'reset_config_loaders',
    'merge_mappings',
]

# ============================================================================
# Optional Dependencies
# ============================================================================

DOTENV = optional('python-dotenv', import_path='dotenv')
DYNACONF = optional('dynaconf')
PYDANTIC = optional('pydantic', '<2')

# ============================================================================
# Type Variables
# ============================================================================

C = TypeVar('C', bound='BaseConfig')
LayerSpec = Tuple[str, Mapping[str, Any]]

# ============================================================================
# Config File Loaders
# ============================================================================


def _normalize_extension(extension: str) -> str:
    ext = normalize_non_empty_str(extension, field='extension', lower=True)
    if not ext.startswith('.'):
        ext = f'.{ext}'
    return ext


def _load_mapping_file(
    path: str,
    loader: Callable[[Any], Any],
    *,
    mode: str,
    encoding: Optional[str],
    read_error: str,
    parse_error: str,
    mapping_error: str,
) -> Dict[str, Any]:
    try:
        open_kwargs = {'encoding': encoding} if encoding else {}
        with open(path, mode, **open_kwargs) as handle:
            data = loader(handle)
    except OSError as exc:
        raise _ConfigError(read_error, path=path) from exc
    except ValueError as exc:
        raise _ConfigError(parse_error, path=path) from exc
    if not isinstance(data, Mapping):
        raise _ConfigError(mapping_error, path=path)
    return dict(data)


def load_json_file(path: str) -> Dict[str, Any]:
    """Load a JSON config file into a mapping."""
    return _load_mapping_file(
        path,
        json.load,
        mode='r',
        encoding=DEFAULT_ENCODING,
        read_error='Failed to read JSON config file',
        parse_error='Failed to parse JSON config file',
        mapping_error='JSON config must be a mapping',
    )


def load_toml_file(path: str) -> Dict[str, Any]:
    """Load a TOML config file into a mapping."""
    return _load_mapping_file(
        path,
        tomllib.load,
        mode='rb',
        encoding=None,
        read_error='Failed to read TOML config file',
        parse_error='Failed to parse TOML config file',
        mapping_error='TOML config must be a mapping',
    )


def load_env_file(path: str) -> Dict[str, str]:
    """Load a .env file into a mapping (requires python-dotenv)."""
    if not optional_available(DOTENV):
        raise _ConfigError(
            'python-dotenv is required to load .env files',
            path=path,
            dependency='python-dotenv',
        )
    try:
        dotenv = DOTENV.require('load_env_file')
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise _ConfigError('Failed to read .env file', path=path) from exc
    except Exception as exc:
        raise _ConfigError('Failed to parse .env file', path=path) from exc
    return {k: v for k, v in values.items() if k}


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: Any) -> Dict[str, Any]:
    """Load configuration using dynaconf (optional dependency)."""
    if not optional_available(DYNACONF):
        raise _ConfigError('dynaconf is required to load settings', dependency='dynaconf')
    try:
        dynaconf = DYNACONF.require('load_dynaconf_settings')
        settings = dynaconf.Dynaconf(settings_files=list(settings_files), **kwargs)
        data = settings.as_dict()
    except Exception as exc:
        raise _ConfigError('Failed to load dynaconf settings', dependency='dynaconf') from exc
    if not isinstance(data, Mapping):
        raise _ConfigError('Dynaconf settings must be a mapping')
    return dict(data)


def load_pydantic_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate config mapping with pydantic v1 (optional dependency)."""
    if not optional_available(PYDANTIC):
        raise _ConfigError('pydantic<2 is required for validation', dependency='pydantic')
    PYDANTIC.require('load_pydantic_model')
    try:
        return model_cls.parse_obj(dict(data))
    except Exception as exc:
        raise _ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


_DEFAULT_LOADERS: Sequence[tuple] = (
    ('.json', load_json_file),
    ('.toml', load_toml_file),
    ('.env', load_env_file),
)

_CONFIG_LOADERS: Dict[str, Callable[[str], Dict[str, Any]]] = {}


def _install_default_config_loaders() -> None:
    _CONFIG_LOADERS.clear()
    for ext, loader in _DEFAULT_LOADERS:
        _CONFIG_LOADERS[ext] = loader


_install_default_config_loaders()


def register_config_loader(extension: str, loader: Callable[[str], Mapping[str, Any]]) -> None:
    """Register a file loader for a config extension."""
    ext = _normalize_extension(extension)
    _CONFIG_LOADERS[ext] = lambda path: dict(loader(path))


def list_config_loaders() -> Dict[str, Callable[[str], Mapping[str, Any]]]:
    """Return registered config loaders by file extension."""
    return dict(_CONFIG_LOADERS)


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults."""
    _install_default_config_loaders()


def load_config_file(path: str) -> Dict[str, Any]:
    """Load a config file by extension (.toml, .json, .env)."""
    _, ext = os.path.splitext(path)
    if not ext:
        raise _ConfigError('Config file extension is required', path=path)
    loader = _CONFIG_LOADERS.get(ext.lower())
    if loader is None:
        raise _ConfigError('Unsupported config file extension', path=path, extension=ext)
    return dict(loader(path))


def merge_mappings(*mappings: Mapping[str, Any]) -> Dict[str, Any]:
    """Merge mappings with recursive dict merging (later layers override)."""
    merged: Dict[str, Any] = {}
    for mapping in mappings:
        if not mapping:
            continue
        if not isinstance(mapping, Mapping):
            raise _ConfigError('Config layers must be mappings')
        merged = _deep_merge_dicts(merged, mapping)
    return merged


def _deep_merge_dicts(base: Dict[str, Any], overlay: Mapping[str, Any]) -> Dict[str, Any]:
    updated = dict(base)
    for key, value in overlay.items():
        if key in updated and isinstance(updated[key], dict) and isinstance(value, Mapping):
            updated[key] = _deep_merge_dicts(updated[key], value)
        else:
            updated[key] = value
    return updated


def load_config(
    config_cls: Type[C],
    *,
    files: Optional[Sequence[str]] = None,
    mappings: Optional[Sequence[Mapping[str, Any]]] = None,
    overrides: Optional[Mapping[str, Any]] = None,
    env: bool = True,
    env_case_insensitive: bool = True,
) -> C:
    """Load a BaseConfig from layered file/mapping/env sources plus overrides.

    Precedence: overrides > env > file/mapping layers > defaults.
    """
    layers: List[LayerSpec] = []
    for path in files or ():
        layers.append((f'file:{path}', load_config_file(path)))
    for idx, mapping in enumerate(mappings or ()):
        if mapping:
            layers.append((f'mapping:{idx}', dict(mapping)))

    sources = build_config_sources(
        layers=layers,
        include_env=env,
        env_case_insensitive=env_case_insensitive,
    )

    return config_cls(_sources=sources, **dict(overrides or {}))

# ============================================================================
# Configuration Sources (Strategy Pattern)
# ============================================================================


@frozen
class ConfigCandidate:
    """Resolved configuration value with source metadata."""

    value: Any
    source: str


class ConfigSource(Protocol):
    """Strategy interface for configuration resolution."""

    def get(
        self,
        name: str,
        owner: Type[Any],
        overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Return a candidate value or None if not available."""


class OverrideSource:
    """Resolve from explicit overrides (highest priority)."""

    def get(
        self,
        name: str,
        _owner: Type[Any],
        overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        if name in overrides:
            return ConfigCandidate(overrides[name], 'overrides')
        return None


@frozen
class EnvironmentSource:
    """Resolve from environment variables."""

    case_insensitive: bool = True

    def get(
        self,
        name: str,
        _owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        raw_env = env_module.get_env_raw(name, case_insensitive=self.case_insensitive)
        if raw_env is None:
            return None
        return ConfigCandidate(raw_env, 'environment')


class DefaultSource:
    """Resolve from class-level defaults."""

    def get(
        self,
        name: str,
        owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        if hasattr(owner, name):
            return ConfigCandidate(getattr(owner, name), 'default')
        return None


@frozen
class MappingSource:
    """Resolve from a provided mapping (used for config file layers)."""

    mapping: Mapping[str, Any]
    source: str = 'mapping'

    def get(
        self,
        name: str,
        _owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        if name in self.mapping:
            return ConfigCandidate(self.mapping[name], self.source)
        return None


_DEFAULT_SOURCE_SPECS = [
    (30, OverrideSource()),
    (20, EnvironmentSource()),
    (10, DefaultSource()),
]

_DEFAULT_SOURCES: StrategyRegistry[ConfigSource] = StrategyRegistry()


def _install_default_sources() -> None:
    _DEFAULT_SOURCES.clear()
    for priority, source in _DEFAULT_SOURCE_SPECS:
        _DEFAULT_SOURCES.register(source, priority=priority)


_install_default_sources()


def register_config_source(source: ConfigSource, *, priority: int = 0) -> None:
    """Register a global config source (applies to BaseConfig defaults)."""
    _DEFAULT_SOURCES.register(source, priority=priority)


def list_config_sources() -> List[ConfigSource]:
    """Return global config sources in execution order."""
    return _DEFAULT_SOURCES.snapshot()


def reset_config_sources() -> None:
    """Reset global config sources to defaults."""
    _install_default_sources()


def build_config_sources(
    *,
    layers: Sequence[LayerSpec] = (),
    include_overrides: bool = True,
    include_env: bool = True,
    env_case_insensitive: bool = True,
    include_defaults: bool = True,
) -> StrategyRegistry[ConfigSource]:
    """Create a StrategyRegistry with explicit layer ordering."""
    sources = StrategyRegistry()
    if include_overrides:
        sources.register(OverrideSource(), priority=30)
    if include_env:
        sources.register(EnvironmentSource(case_insensitive=env_case_insensitive), priority=20)
    for label, mapping in layers:
        if mapping:
            sources.register(MappingSource(mapping=dict(mapping), source=label), priority=15)
    if include_defaults:
        sources.register(DefaultSource(), priority=10)
    return sources


def _resolve_config_value(
    name: str,
    owner: Type[Any],
    overrides: Dict[str, Any],
    sources: StrategyRegistry[ConfigSource],
) -> Optional[ConfigCandidate]:
    for source in sources:
        candidate = source.get(name, owner, overrides)
        if candidate is not None:
            return candidate
    return None


def _is_classvar(hint: Any) -> bool:
    origin = getattr(hint, '__origin__', None)
    if origin is ClassVar:
        return True
    if hint is ClassVar:
        return True
    if type(hint) is type(ClassVar):
        return True
    if getattr(hint, '__class__', None) is typing.ClassVar:
        return True
    return getattr(hint, '_name', None) == 'ClassVar'

# ============================================================================
# Base Configuration
# ============================================================================

class BaseConfig:
    """Base class for structured configuration objects.

    Fields defined with type hints will be automatically populated from:
    1. A dictionary passed to the constructor.
    2. Environment variables matching the field name (case-insensitive).
    3. Default values defined in the class.
    Invalid casts raise ConfigError.

    Examples:
        >>> from typing import Optional
        >>> class AppConfig(BaseConfig):
        ...     PORT: int = 8080
        ...     DEBUG: bool = False
        ...     API_KEY: Optional[str] = None
        ...
        >>> config = AppConfig(DEBUG=True)
        >>> config.PORT
        8080

    """

    def __init__(
        self,
        _sources: Optional[StrategyRegistry[ConfigSource]] = None,
        **overrides: Any
    ) -> None:
        self._populate(overrides, sources=_sources)

    sources: ClassVar[StrategyRegistry[ConfigSource]] = _DEFAULT_SOURCES

    def _populate(
        self,
        overrides: Dict[str, Any],
        *,
        sources: Optional[StrategyRegistry[ConfigSource]] = None,
    ) -> None:
        """Populate instance fields using centralized environment logic."""
        hints = get_type_hints_cached(self.__class__)
        registry = sources or self.sources

        for name, hint in hints.items():
            if name.startswith('_') or _is_classvar(hint):
                continue

            candidate = _resolve_config_value(
                name,
                self.__class__,
                overrides,
                registry,
            )
            if candidate is None:
                continue

            result = cast_result(candidate.value, hint)
            if isinstance(result, Failure):
                error = _ConfigError(
                    f"Failed to cast configuration field '{name}' to {hint}",
                    field=name,
                    value=candidate.value,
                    expected=str(hint),
                    source=candidate.source,
                )
                raise error from result.error

            setattr(self, name, result.value)

    @classmethod
    def from_dict(cls: Type[C], data: Dict[str, Any]) -> C:
        """Factory to create config from a dictionary."""
        return cls(**data)

    @classmethod
    def from_env(cls: Type[C]) -> C:
        """Factory to create config purely from environment variables."""
        return cls()

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to a dictionary."""
        hints = get_type_hints_cached(self.__class__)
        return {
            name: getattr(self, name)
            for name, hint in hints.items()
            if not name.startswith('_')
            and not _is_classvar(hint)
            and hasattr(self, name)
        }

    def __repr__(self) -> str:
        """Return a string representation."""
        fields = ', '.join(f'{k}={v!r}' for k, v in self.to_dict().items())
        return f'{self.__class__.__name__}({fields})'

