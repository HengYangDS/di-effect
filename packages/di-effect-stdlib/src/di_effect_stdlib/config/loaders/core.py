"""Config composition helpers.

Responsibility: Load and compose config sources from files and mappings.
Usage: Use to build BaseConfig instances and optional loaders.
Boundary: No file parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Type
from typing import TypeVar

from di_effect_compat.pydantic import resolve_model_validator
from di_effect_compat.pydantic import resolve_pydantic_error
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.registry import load_config_file
from di_effect_stdlib.config.sources.core import build_config_sources
from di_effect_stdlib.config.sources.types import LayerSpec

# ============================================================================
# Dependency Guard
# ============================================================================

_DYNACONF = optional('dynaconf')
_PYDANTIC = optional('pydantic', '<2')
_PYDANTIC_V2 = optional('pydantic', '>=2')
_PYDANTIC_ANY = optional('pydantic')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_config',
    'load_dynaconf_settings',
    'load_pydantic_model',
    'load_pydantic2_model',
    'load_pydantic_any_model',
]

# ============================================================================
# Types and Constants
# ============================================================================

C = TypeVar('C', bound='BaseConfig')
_CONFIG_PARSE_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_CONFIG_OPTIONAL_EXCEPTIONS = (DependencyError, *_CONFIG_PARSE_EXCEPTIONS)
_CONFIG_PYDANTIC_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: Any) -> Dict[str, Any]:
    """Load configuration using dynaconf (optional dependency).

    Args:
        settings_files (Sequence[str]): Sequence of settings file paths.
        **kwargs (Any): Additional Dynaconf keyword arguments.

    Returns:
        Dict[str, Any]: Dictionary of settings.

    Raises:
        ConfigError: If dynaconf is unavailable or loading fails.
    """
    if not optional_available(_DYNACONF):
        raise ConfigError('dynaconf is required to load settings', dependency='dynaconf')
    try:
        dynaconf = _DYNACONF.require('load_dynaconf_settings')
        settings = dynaconf.Dynaconf(settings_files=list(settings_files), **kwargs)
        data = settings.as_dict()
    except _CONFIG_OPTIONAL_EXCEPTIONS as exc:
        raise ConfigError('Failed to load dynaconf settings', dependency='dynaconf') from exc
    if not isinstance(data, Mapping):
        raise ConfigError('Dynaconf settings must be a mapping')
    return dict(data)


def load_pydantic_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate a config mapping with pydantic v1.

    Args:
        model_cls (Type[Any]): Pydantic model class.
        data (Mapping[str, Any]): Mapping of config values.

    Returns:
        Any: Validated model instance.

    Raises:
        ConfigError: If validation fails or pydantic is unavailable.
    """
    if not optional_available(_PYDANTIC):
        raise ConfigError('pydantic<2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC.require('load_pydantic_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)

    try:
        return model_cls.parse_obj(dict(data))
    except pydantic_exceptions as exc:
        raise ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


def load_pydantic2_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate a config mapping with pydantic v2.

    Args:
        model_cls (Type[Any]): Pydantic model class.
        data (Mapping[str, Any]): Mapping of config values.

    Returns:
        Any: Validated model instance.

    Raises:
        ConfigError: If validation fails or pydantic is unavailable.
    """
    if not optional_available(_PYDANTIC_V2):
        raise ConfigError('pydantic>=2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC_V2.require('load_pydantic2_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)

    try:
        return model_cls.model_validate(dict(data))
    except pydantic_exceptions as exc:
        raise ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


def load_pydantic_any_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate a config mapping with pydantic v1 or v2.

    Uses model capabilities to select the validation method.

    Args:
        model_cls (Type[Any]): Pydantic model class.
        data (Mapping[str, Any]): Mapping of config values.

    Returns:
        Any: Validated model instance.

    Raises:
        ConfigError: If validation fails, pydantic is unavailable, or the model is unsupported.
    """
    if not optional_available(_PYDANTIC_ANY):
        raise ConfigError('pydantic is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC_ANY.require('load_pydantic_any_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)
    model_name = getattr(model_cls, '__name__', 'model')

    try:
        _unused, validator = resolve_model_validator(model_cls)
    except AttributeError as exc:
        raise ConfigError(
            'Unsupported pydantic model; expected model_validate or parse_obj',
            model=model_name,
            dependency='pydantic',
        ) from exc

    try:
        return validator(dict(data))
    except pydantic_exceptions as exc:
        raise ConfigError(
            'Failed to validate config with pydantic',
            model=model_name,
        ) from exc


def load_config(
    config_cls: Type[C],
    *,
    files: Optional[Sequence[str]] = None,
    file_loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]] = None,
    mappings: Optional[Sequence[Mapping[str, Any]]] = None,
    overrides: Optional[Mapping[str, Any]] = None,
    env: bool = True,
    env_case_insensitive: bool = True,
) -> C:
    """Load a BaseConfig from layered sources plus overrides.

    Args:
        config_cls (Type[C]): BaseConfig subclass to instantiate.
        files (Optional[Sequence[str]]): Optional sequence of config file paths.
        file_loaders (Optional[Mapping[str, Callable[[str], Mapping[str, object]]]]): Loader registry for config file extensions.
        mappings (Optional[Sequence[Mapping[str, Any]]]): Optional sequence of mapping layers.
        overrides (Optional[Mapping[str, Any]]): Optional override mapping applied last.
        env (bool): Whether to include environment variables.
        env_case_insensitive (bool): Whether to match env keys case-insensitively.

    Returns:
        C: Config instance populated from layered sources.

    Raises:
        ConfigError: If configuration files or mappings cannot be loaded or validated.

    Notes:
        Precedence: overrides > env > file/mapping layers > defaults.
    """
    layers: List[LayerSpec] = []
    if files:
        if file_loaders is None:
            raise ConfigError('Config file loaders are required when files are provided')
        for path in files:
            layers.append(('file:{0}'.format(path), load_config_file(path, loaders=file_loaders)))
    for idx, mapping in enumerate(mappings or ()):
        if mapping:
            layers.append(('mapping:{0}'.format(idx), dict(mapping)))

    sources = build_config_sources(
        layers=layers,
        include_env=env,
        env_case_insensitive=env_case_insensitive,
    )

    return config_cls(_sources=sources, **dict(overrides or {}))
