"""Configuration loader implementations.

Responsibility: Load configuration from supported formats.
Usage: Use when parsing TOML/JSON/.env sources.
Boundary: No merge policy or precedence rules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Type
from typing import TypeVar
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.exceptions.config import ConfigError as _ConfigError
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_stdlib.config.sources import LayerSpec
from di_effect_stdlib.config.sources import build_config_sources

if TYPE_CHECKING:
    from di_effect_stdlib.config.base import BaseConfig

# ============================================================================
# Dependency Guard
# ============================================================================

_DOTENV = optional('python-dotenv', import_path='dotenv')
_DYNACONF = optional('dynaconf')
_PYDANTIC = optional('pydantic', '<2')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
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
# Types and Constants
# ============================================================================

C = TypeVar('C', bound='BaseConfig')

# ============================================================================
# Public API
# ============================================================================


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
    if not optional_available(_DOTENV):
        raise _ConfigError(
            'python-dotenv is required to load .env files',
            path=path,
            dependency='python-dotenv',
        )
    try:
        dotenv = _DOTENV.require('load_env_file')
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise _ConfigError('Failed to read .env file', path=path) from exc
    except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise _ConfigError('Failed to parse .env file', path=path) from exc
    return {k: v for k, v in values.items() if k}


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: Any) -> Dict[str, Any]:
    """Load configuration using dynaconf (optional dependency)."""
    if not optional_available(_DYNACONF):
        raise _ConfigError('dynaconf is required to load settings', dependency='dynaconf')
    try:
        dynaconf = _DYNACONF.require('load_dynaconf_settings')
        settings = dynaconf.Dynaconf(settings_files=list(settings_files), **kwargs)
        data = settings.as_dict()
    except (DependencyError, AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise _ConfigError('Failed to load dynaconf settings', dependency='dynaconf') from exc
    if not isinstance(data, Mapping):
        raise _ConfigError('Dynaconf settings must be a mapping')
    return dict(data)


def load_pydantic_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate config mapping with pydantic v1 (optional dependency)."""
    if not optional_available(_PYDANTIC):
        raise _ConfigError('pydantic<2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC.require('load_pydantic_model')
    pydantic_error = cast(Type[Exception], getattr(pydantic, 'ValidationError', ValueError))

    try:
        return model_cls.parse_obj(dict(data))
    except (pydantic_error, TypeError, ValueError) as exc:
        raise _ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


def register_config_loader(extension: str, loader: Callable[[str], Mapping[str, Any]]) -> None:
    """Register a file loader for a config extension."""
    _ensure_default_config_loaders()
    ext = _normalize_extension(extension)
    _CONFIG_LOADERS[ext] = lambda path: dict(loader(path))


def list_config_loaders() -> Dict[str, Callable[[str], Mapping[str, Any]]]:
    """Return registered config loaders by file extension."""
    _ensure_default_config_loaders()
    return dict(_CONFIG_LOADERS)


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults."""
    global _DEFAULT_LOADERS_READY  # noqa: PLW0603
    _install_default_config_loaders()
    _DEFAULT_LOADERS_READY = True


def load_config_file(path: str) -> Dict[str, Any]:
    """Load a config file by extension (.toml, .json, .env)."""
    _ensure_default_config_loaders()
    _, ext = os.path.splitext(path)
    if not ext:
        raise _ConfigError('Config file extension is required', path=path)
    loader = _CONFIG_LOADERS.get(ext.lower())
    if loader is None:
        raise _ConfigError(
            'Unsupported config file extension',
            path=path,
            extension=ext,
        )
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
        layers.append(('file:{0}'.format(path), load_config_file(path)))
    for idx, mapping in enumerate(mappings or ()):
        if mapping:
            layers.append(('mapping:{0}'.format(idx), dict(mapping)))

    sources = build_config_sources(
        layers=layers,
        include_env=env,
        env_case_insensitive=env_case_insensitive,
    )

    return config_cls(_sources=sources, **dict(overrides or {}))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_extension(extension: str) -> str:
    ext = normalize_non_empty_str(extension, field='extension', lower=True)
    if not ext.startswith('.'):
        ext = '.{0}'.format(ext)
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
        if encoding is None:
            with open(path, mode) as handle:
                data = loader(handle)
        else:
            with open(path, mode, encoding=encoding) as handle:
                data = loader(handle)
    except OSError as exc:
        raise _ConfigError(read_error, path=path) from exc
    except ValueError as exc:
        raise _ConfigError(parse_error, path=path) from exc
    if not isinstance(data, Mapping):
        raise _ConfigError(mapping_error, path=path)
    return dict(data)


def _deep_merge_dicts(base: Dict[str, Any], overlay: Mapping[str, Any]) -> Dict[str, Any]:
    updated = dict(base)
    for key, value in overlay.items():
        if key in updated and isinstance(updated[key], dict) and isinstance(value, Mapping):
            updated[key] = _deep_merge_dicts(updated[key], value)
        else:
            updated[key] = value
    return updated


def _ensure_default_config_loaders() -> None:
    global _DEFAULT_LOADERS_READY  # noqa: PLW0603
    if _DEFAULT_LOADERS_READY:
        return
    _install_default_config_loaders()
    _DEFAULT_LOADERS_READY = True


def _install_default_config_loaders() -> None:
    _CONFIG_LOADERS.clear()
    for ext, loader in _DEFAULT_LOADERS:
        _CONFIG_LOADERS[ext] = loader


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_LOADERS: Sequence[tuple] = (
    ('.json', load_json_file),
    ('.toml', load_toml_file),
    ('.env', load_env_file),
)

_CONFIG_LOADERS: Dict[str, Callable[[str], Dict[str, Any]]] = {}
_DEFAULT_LOADERS_READY = False
