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
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.frameworks.pydantic import resolve_model_validator
from di_effect_core.optional.frameworks.pydantic import resolve_pydantic_error
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.dispatch import load_config_file
from di_effect_stdlib.config.sources.contracts.layers import LayerSpec
from di_effect_stdlib.config.sources.core import build_config_sources
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_DYNACONF
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC_ANY
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC_V2

# ============================================================================
# Types and Constants
# ============================================================================

_DYNACONF = stdlib_optional_dependency(DEPENDENCY_DYNACONF)
_PYDANTIC = stdlib_optional_dependency(DEPENDENCY_PYDANTIC)
_PYDANTIC_V2 = stdlib_optional_dependency(DEPENDENCY_PYDANTIC_V2)
_PYDANTIC_ANY = stdlib_optional_dependency(DEPENDENCY_PYDANTIC_ANY)
_C = TypeVar('_C', bound='BaseConfig')
_CONFIG_PARSE_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_CONFIG_OPTIONAL_EXCEPTIONS = (DependencyError, *_CONFIG_PARSE_EXCEPTIONS)
_CONFIG_PYDANTIC_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: object) -> Dict[str, object]:
    """Load configuration using dynaconf (optional dependency)."""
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


def load_pydantic_model(model_cls: type, data: Mapping[str, object]) -> object:
    """Validate a config mapping with pydantic v1."""
    if not optional_available(_PYDANTIC):
        raise ConfigError('pydantic<2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC.require('load_pydantic_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)

    try:
        model = cast(Any, model_cls)
        return model.parse_obj(dict(data))
    except pydantic_exceptions as exc:
        raise ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


def load_pydantic2_model(model_cls: type, data: Mapping[str, object]) -> object:
    """Validate a config mapping with pydantic v2."""
    if not optional_available(_PYDANTIC_V2):
        raise ConfigError('pydantic>=2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC_V2.require('load_pydantic2_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)

    try:
        model = cast(Any, model_cls)
        return model.model_validate(dict(data))
    except pydantic_exceptions as exc:
        raise ConfigError(
            'Failed to validate config with pydantic',
            model=getattr(model_cls, '__name__', 'model'),
        ) from exc


def load_pydantic_any_model(model_cls: type, data: Mapping[str, object]) -> object:
    """Validate a config mapping with pydantic v1 or v2.

    Uses model capabilities to select the validation method.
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
    config_cls: Type[_C],
    *,
    files: Optional[Sequence[str]] = None,
    file_loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]] = None,
    mappings: Optional[Sequence[Mapping[str, object]]] = None,
    overrides: Optional[Mapping[str, object]] = None,
    env: bool = True,
    env_case_insensitive: bool = True,
) -> _C:
    """Load a BaseConfig from layered sources plus overrides.

    Notes:
        Precedence: overrides > env > file/mapping layers > defaults.
    """
    layers: List[LayerSpec] = []
    if files:
        if file_loaders is None:
            raise ConfigError('Config file loaders are required when files are provided')
        for path in files:
            layers.append((f'file:{path}', load_config_file(path, loaders=file_loaders)))
    for idx, mapping in enumerate(mappings or ()):
        if mapping:
            layers.append((f'mapping:{idx}', dict(mapping)))

    sources = build_config_sources(
        layers=layers,
        include_env=env,
        env_case_insensitive=env_case_insensitive,
    )

    return config_cls(_sources=sources, **dict(overrides or {}))
