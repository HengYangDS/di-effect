"""Structured, type-safe configuration management.

Provides:
- BaseConfig for env/dict overrides with type-safe casting.
- Config file loaders for TOML/JSON/.env.
- Layered merge helpers for config composition.
"""

# ============================================================================
# Imports
# ============================================================================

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

from di_effect_compat.toml import tomllib
from di_effect_core.exceptions import ConfigError as _ConfigError
from di_effect_core.result.core import Failure
from di_effect_core.strategies import StrategyRegistry
from di_effect_core.typing_utils import get_type_hints_cached
from di_effect_stdlib import config_loaders as _loaders
from di_effect_stdlib import config_sources as _sources
from di_effect_stdlib.casting import cast_result
from di_effect_stdlib.config_env import _resolve_env_target_type  # noqa: F401
from di_effect_stdlib.config_env import get_env  # noqa: F401
from di_effect_stdlib.config_env import get_env_bool  # noqa: F401
from di_effect_stdlib.config_env import get_env_dict  # noqa: F401
from di_effect_stdlib.config_env import get_env_float  # noqa: F401
from di_effect_stdlib.config_env import get_env_int  # noqa: F401
from di_effect_stdlib.config_env import get_env_list  # noqa: F401
from di_effect_stdlib.config_env import require_env  # noqa: F401
from di_effect_stdlib.config_sources import ConfigCandidate
from di_effect_stdlib.config_sources import ConfigSource
from di_effect_stdlib.config_sources import MappingSource  # noqa: F401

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
# Types and constants
# ============================================================================

C = TypeVar('C', bound='BaseConfig')
LayerSpec = Tuple[str, Mapping[str, Any]]

# ============================================================================
# Public API
# ============================================================================

def register_config_source(source: ConfigSource, *, priority: int = 0) -> None:
    """Register a global config source (applies to BaseConfig defaults)."""
    _sources.register_config_source(source, priority=priority)


def list_config_sources() -> List[ConfigSource]:
    """Return global config sources in execution order."""
    return _sources.list_config_sources()


def reset_config_sources() -> None:
    """Reset global config sources to defaults."""
    _sources.reset_config_sources()


def build_config_sources(
    *,
    layers: Sequence[LayerSpec] = (),
    include_overrides: bool = True,
    include_env: bool = True,
    env_case_insensitive: bool = True,
    include_defaults: bool = True,
) -> StrategyRegistry[ConfigSource]:
    """Create a StrategyRegistry with explicit layer ordering."""
    return _sources.build_config_sources(
        layers=layers,
        include_overrides=include_overrides,
        include_env=include_env,
        env_case_insensitive=env_case_insensitive,
        include_defaults=include_defaults,
    )


def register_config_loader(
    extension: str,
    loader: Callable[[str], Mapping[str, Any]],
) -> None:
    """Register a file loader for a config extension."""
    _loaders.register_config_loader(extension, loader)


def list_config_loaders() -> Dict[str, Callable[[str], Mapping[str, Any]]]:
    """Return registered config loaders by file extension."""
    return _loaders.list_config_loaders()


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults."""
    _loaders.reset_config_loaders()


def load_json_file(path: str) -> Dict[str, Any]:
    """Load a JSON config file into a mapping."""
    return _loaders.load_json_file(path)


def load_toml_file(path: str) -> Dict[str, Any]:
    """Load a TOML config file into a mapping."""
    _sync_loader_state()
    return _loaders.load_toml_file(path)


def load_env_file(path: str) -> Dict[str, str]:
    """Load a .env file into a mapping (requires python-dotenv)."""
    _sync_loader_state()
    return _loaders.load_env_file(path)


def load_dynaconf_settings(settings_files: Sequence[str], **kwargs: Any) -> Dict[str, Any]:
    """Load configuration using dynaconf (optional dependency)."""
    _sync_loader_state()
    return _loaders.load_dynaconf_settings(settings_files, **kwargs)


def load_pydantic_model(model_cls: Type[Any], data: Mapping[str, Any]) -> Any:
    """Validate config mapping with pydantic v1 (optional dependency)."""
    _sync_loader_state()
    return _loaders.load_pydantic_model(model_cls, data)


def load_config_file(path: str) -> Dict[str, Any]:
    """Load a config file by extension (.toml, .json, .env)."""
    _sync_loader_state()
    _, ext = os.path.splitext(path)
    if not ext:
        raise _ConfigError('Config file extension is required', path=path)
    loader = _loaders._CONFIG_LOADERS.get(ext.lower())
    if loader is None:
        raise _ConfigError('Unsupported config file extension', path=path, extension=ext)
    if ext.lower() == '.env' and loader is _loaders.load_env_file:
        return load_env_file(path)
    if ext.lower() == '.toml' and loader is _loaders.load_toml_file:
        return load_toml_file(path)
    if ext.lower() == '.json' and loader is _loaders.load_json_file:
        return load_json_file(path)
    return dict(loader(path))


def merge_mappings(*mappings: Mapping[str, Any]) -> Dict[str, Any]:
    """Merge mappings with recursive dict merging (later layers override)."""
    return _loaders.merge_mappings(*mappings)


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

    sources: ClassVar[StrategyRegistry[ConfigSource]] = _sources._DEFAULT_SOURCES

    def _populate(
        self,
        overrides: Dict[str, Any],
        *,
        sources: Optional[StrategyRegistry[ConfigSource]] = None,
    ) -> None:
        """Populate instance fields using centralized environment logic."""
        hints = get_type_hints_cached(self.__class__)
        if sources is None:
            _sources._ensure_default_sources()
            registry = self.sources
        else:
            registry = sources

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
                    "Failed to cast configuration field '{0}' to {1}".format(name, hint),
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
        fields = ', '.join('{0}={1!r}'.format(k, v) for k, v in self.to_dict().items())
        return '{0}({1})'.format(self.__class__.__name__, fields)


# ============================================================================
# Private helpers
# ============================================================================

def _sync_loader_state() -> None:
    _loaders.DOTENV = DOTENV
    _loaders.DYNACONF = DYNACONF
    _loaders.PYDANTIC = PYDANTIC
    _loaders.tomllib = tomllib
    _loaders._ensure_default_config_loaders()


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


def _normalize_extension(extension: str) -> str:
    return _loaders._normalize_extension(extension)


# ============================================================================
# Module state
# ============================================================================

DOTENV = _loaders.DOTENV
DYNACONF = _loaders.DYNACONF
PYDANTIC = _loaders.PYDANTIC
