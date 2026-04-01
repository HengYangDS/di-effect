"""Base configuration runtime.

Responsibility: Define structured configuration models so behavior stays consistent.
Usage: Use as a base class for typed configs.
Boundary: No application-specific defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import typing
from typing import Any
from typing import ClassVar
from typing import Dict
from typing import Optional
from typing import Type
from typing import TypeVar

import di_effect_stdlib.config.sources.core as sources_module
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.typing.type_hints import get_type_hints_cached
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.config.sources.candidates import ConfigCandidate
from di_effect_stdlib.config.sources.protocols import ConfigSource

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BaseConfig',
]

# ============================================================================
# Types and Constants
# ============================================================================

C = TypeVar('C', bound='BaseConfig')

# ============================================================================
# Public API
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
        >>> config = AppConfig(DEBUG=True)
        >>> config.PORT
        8080
    """

    def __init__(
        self, _sources: Optional[StrategyRegistry[ConfigSource]] = None, **overrides: Any
    ) -> None:
        """Initialize configuration from sources and overrides.

        Args:
            _sources (Optional[StrategyRegistry[ConfigSource]]): Optional config source registry override.
            **overrides (Any): Explicit field overrides.
        """
        self._populate(overrides, sources=_sources)

    def _populate(
        self,
        overrides: Dict[str, Any],
        *,
        sources: Optional[StrategyRegistry[ConfigSource]] = None,
    ) -> None:
        """Populate instance fields using centralized environment logic.

        Args:
            overrides (Dict[str, Any]): Override values.
            sources (Optional[StrategyRegistry[ConfigSource]]): Input sources.

        Raises:
            error: Raised when the operation fails.
        """
        hints = get_type_hints_cached(self.__class__)
        registry = sources_module.build_config_sources() if sources is None else sources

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
                error = ConfigError(
                    "Failed to cast configuration field '{0}' to {1}".format(name, hint),
                    field=name,
                    value=candidate.value,
                    expected=str(hint),
                    source=candidate.source,
                )
                raise error from typing.cast(Exception, result.error)

            success = typing.cast(Success[Exception, Any], result)
            setattr(self, name, success.value)

    @classmethod
    def from_dict(cls: Type[C], data: Dict[str, Any]) -> C:
        """Factory to create config from a dictionary.

        Args:
            data (Dict[str, Any]): Mapping of field names to values.

        Returns:
            C: Config instance built from the data (defaults applied, env excluded).
        """
        sources = sources_module.build_config_sources(
            include_env=False,
            include_defaults=True,
        )
        return cls(_sources=sources, **data)

    @classmethod
    def from_env(cls: Type[C]) -> C:
        """Factory to create config purely from environment variables.

        Returns:
            C: Config instance resolved from environment sources.
        """
        sources = sources_module.build_config_sources(
            include_overrides=False,
            include_env=True,
            include_defaults=False,
        )
        return cls(_sources=sources)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to a dictionary.

        Returns:
            Dict[str, Any]: Computed result.
        """
        hints = get_type_hints_cached(self.__class__)
        return {
            name: getattr(self, name)
            for name, hint in hints.items()
            if not name.startswith('_') and not _is_classvar(hint) and hasattr(self, name)
        }

    def __repr__(self) -> str:
        """Return a string representation.

        Returns:
            str: Computed result.
        """
        fields = ', '.join('{0}={1!r}'.format(k, v) for k, v in self.to_dict().items())
        return '{0}({1})'.format(self.__class__.__name__, fields)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config_value(
    name: str,
    owner: Type[Any],
    overrides: Dict[str, Any],
    sources: StrategyRegistry[ConfigSource],
) -> Optional[ConfigCandidate]:
    """Resolve a config value from sources.

    Args:
        name (str): Item name.
        owner (Type[Any]): Input owner.
        overrides (Dict[str, Any]): Override values.
        sources (StrategyRegistry[ConfigSource]): Input sources.

    Returns:
        Optional[ConfigCandidate]: Computed result.
    """
    for source in sources:
        candidate = source.get(name, owner, overrides)
        if candidate is not None:
            return candidate
    return None


def _is_classvar(hint: Any) -> bool:
    """Return whether hint is a ClassVar.

    Args:
        hint (Any): Input hint.

    Returns:
        bool: Computed result.
    """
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
