"""Base configuration runtime.

Responsibility: Define structured configuration models so behavior stays consistent.
Usage: Use as a base class for typed configs.
Boundary: No application-specific defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import typing
from typing import ClassVar

import di_effect_stdlib.config.sources.core as sources_module
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.typing.type_hints import get_type_hints_cached
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.config.sources.contracts.candidates import ConfigCandidate
from di_effect_stdlib.config.sources.contracts.protocols import ConfigSource

# ============================================================================
# Public API
# ============================================================================


class BaseConfig:
    """Base class for structured configuration objects.

    Fields defined with type hints will be automatically populated from:
    1. A dictionary passed to the constructor.
    2. Environment variables matching the field name (case-insensitive).
    3. Default values defined in the class.
    Invalid casts raise ConfigError. A populated object refuses assignment and deletion.


    """

    def __init__(
        self, _sources: StrategyRegistry[ConfigSource] | None = None, **overrides: object
    ) -> None:
        """Initialize configuration from sources and overrides."""
        self._populate(overrides, sources=_sources)

    def _populate(
        self,
        overrides: dict[str, object],
        *,
        sources: StrategyRegistry[ConfigSource] | None = None,
    ) -> None:
        """Populate instance fields using centralized environment logic."""
        hints = get_type_hints_cached(self.__class__)
        registry = sources_module.build_config_sources() if sources is None else sources

        for name, hint in hints.items():
            if name.startswith("_") or _is_classvar(hint):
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
                    f"Failed to cast configuration field '{name}' to {hint}",
                    field=name,
                    value=candidate.value,
                    expected=str(hint),
                    source=candidate.source,
                )
                raise error from result.error

            success = typing.cast("Success[Exception, object]", result)
            object.__setattr__(self, name, success.value)

    def __setattr__(self, name: str, value: object) -> None:
        """Refuse assignment: a populated configuration does not change."""
        raise AttributeError(f"{type(self).__name__} is immutable; cannot assign '{name}'")

    def __delattr__(self, name: str) -> None:
        """Refuse deletion: a populated configuration does not change."""
        raise AttributeError(f"{type(self).__name__} is immutable; cannot delete '{name}'")

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> typing.Self:
        """Factory to create config from a dictionary."""
        sources = sources_module.build_config_sources(
            include_env=False,
            include_defaults=True,
        )
        return cls(_sources=sources, **data)

    @classmethod
    def from_env(cls) -> typing.Self:
        """Factory to create config purely from environment variables."""
        sources = sources_module.build_config_sources(
            include_overrides=False,
            include_env=True,
            include_defaults=False,
        )
        return cls(_sources=sources)

    def to_dict(self) -> dict[str, object]:
        """Convert configuration to a dictionary."""
        hints = get_type_hints_cached(self.__class__)
        return {
            name: getattr(self, name)
            for name, hint in hints.items()
            if not name.startswith("_") and not _is_classvar(hint) and hasattr(self, name)
        }

    def __repr__(self) -> str:
        """Return a string representation."""
        fields = ", ".join(f"{k}={v!r}" for k, v in self.to_dict().items())
        return f"{self.__class__.__name__}({fields})"


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config_value(
    name: str,
    owner: type,
    overrides: dict[str, object],
    sources: StrategyRegistry[ConfigSource],
) -> ConfigCandidate | None:
    """Resolve a config value from sources."""
    for source in sources:
        candidate = source.get(name, owner, overrides)
        if candidate is not None:
            return candidate
    return None


def _is_classvar(hint: object) -> bool:
    """Return whether hint is a ClassVar."""
    origin = getattr(hint, "__origin__", None)
    if origin is ClassVar:
        return True
    if hint is ClassVar:
        return True
    if type(hint) is type(ClassVar):
        return True
    if getattr(hint, "__class__", None) is typing.ClassVar:
        return True
    return getattr(hint, "_name", None) == "ClassVar"
