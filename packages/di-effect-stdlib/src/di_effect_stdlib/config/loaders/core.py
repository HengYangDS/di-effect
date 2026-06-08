"""Config composition helpers.

Responsibility: Load and compose config sources from files and mappings.
Usage: Use to build BaseConfig instances and optional loaders.
Boundary: No file parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import TYPE_CHECKING

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.frameworks.pydantic import resolve_model_validator
from di_effect_core.optional.frameworks.pydantic import resolve_pydantic_error
from di_effect_stdlib.config.loaders.dispatch import load_config_file
from di_effect_stdlib.config.sources.core import build_config_sources
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_DYNACONF
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC

if TYPE_CHECKING:
    from di_effect_stdlib.config.base import BaseConfig
    from di_effect_stdlib.config.sources.contracts.layers import LayerSpec

# ============================================================================
# Types and Constants
# ============================================================================

_DYNACONF = stdlib_optional_dependency(DEPENDENCY_DYNACONF)
_PYDANTIC = stdlib_optional_dependency(DEPENDENCY_PYDANTIC)
_CONFIG_PARSE_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_CONFIG_OPTIONAL_EXCEPTIONS = (DependencyError, *_CONFIG_PARSE_EXCEPTIONS)
_CONFIG_PYDANTIC_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: object) -> dict[str, object]:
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
    """Validate a config mapping with pydantic."""
    if not optional_available(_PYDANTIC):
        raise ConfigError('pydantic>=2 is required for validation', dependency='pydantic')
    pydantic = _PYDANTIC.require('load_pydantic_model')
    pydantic_error = resolve_pydantic_error(pydantic)
    pydantic_exceptions = (pydantic_error, *_CONFIG_PYDANTIC_EXCEPTIONS)
    model_name = getattr(model_cls, '__name__', 'model')

    try:
        _unused, validator = resolve_model_validator(model_cls)
    except AttributeError as exc:
        raise ConfigError(
            'Unsupported pydantic model; expected model_validate',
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


def load_config[C: 'BaseConfig'](
    config_cls: type[C],
    *,
    files: Sequence[str] | None = None,
    file_loaders: Mapping[str, Callable[[str], Mapping[str, object]]] | None = None,
    mappings: Sequence[Mapping[str, object]] | None = None,
    overrides: Mapping[str, object] | None = None,
    env: bool = True,
    env_case_insensitive: bool = True,
) -> C:
    """Load a BaseConfig from layered sources plus overrides.

    Notes:
        Precedence: overrides > env > file/mapping layers > defaults.
    """
    layers: list[LayerSpec] = []
    if files:
        if file_loaders is None:
            raise ConfigError('Config file loaders are required when files are provided')
        layers.extend(
            (f'file:{path}', load_config_file(path, loaders=file_loaders)) for path in files
        )
    for idx, mapping in enumerate(mappings or ()):
        if mapping:
            layers.append((f'mapping:{idx}', dict(mapping)))

    sources = build_config_sources(
        layers=layers,
        include_env=env,
        env_case_insensitive=env_case_insensitive,
    )

    return config_cls(_sources=sources, **dict(overrides or {}))
