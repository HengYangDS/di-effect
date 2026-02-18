"""Configuration source composition helpers.

Responsibility: Compose layered configuration sources.
Usage: Use to define source precedence.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type

from typing_extensions import Protocol

import di_effect_core.config.env as env_module
from di_effect_compat.attrs import frozen
from di_effect_core.policy.strategies import StrategyRegistry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConfigCandidate',
    'ConfigSource',
    'OverrideSource',
    'EnvironmentSource',
    'DefaultSource',
    'MappingSource',
    'build_config_sources',
    'list_config_sources',
    'register_config_source',
    'reset_config_sources',
]

# ============================================================================
# Types and Constants
# ============================================================================

LayerSpec = Tuple[str, Mapping[str, Any]]

# ============================================================================
# Protocols
# ============================================================================


class ConfigSource(Protocol):
    """Strategy interface for configuration resolution."""

    def get(
        self,
        name: str,
        owner: Type[Any],
        overrides: Dict[str, Any],
    ) -> Optional['ConfigCandidate']:
        """Return a candidate value or None if not available."""


# ============================================================================
# Public API
# ============================================================================


@frozen
class ConfigCandidate:
    """Resolved configuration value with source metadata."""

    value: Any
    source: str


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


def register_config_source(source: ConfigSource, *, priority: int = 0) -> None:
    """Register a global config source (applies to BaseConfig defaults)."""
    _ensure_default_sources()
    _DEFAULT_SOURCES.register(source, priority=priority)


def list_config_sources() -> List[ConfigSource]:
    """Return global config sources in execution order."""
    _ensure_default_sources()
    return _DEFAULT_SOURCES.snapshot()


def reset_config_sources() -> None:
    """Reset global config sources to defaults."""
    global _DEFAULT_SOURCES_READY  # noqa: PLW0603
    _install_default_sources()
    _DEFAULT_SOURCES_READY = True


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
        sources.register(
            EnvironmentSource(case_insensitive=env_case_insensitive),
            priority=20,
        )
    for label, mapping in layers:
        if mapping:
            sources.register(
                MappingSource(mapping=dict(mapping), source=label),
                priority=15,
            )
    if include_defaults:
        sources.register(DefaultSource(), priority=10)
    return sources


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_default_sources() -> None:
    global _DEFAULT_SOURCES_READY  # noqa: PLW0603
    if _DEFAULT_SOURCES_READY:
        return
    _install_default_sources()
    _DEFAULT_SOURCES_READY = True


def _install_default_sources() -> None:
    _DEFAULT_SOURCES.clear()
    for priority, source in _DEFAULT_SOURCE_SPECS:
        _DEFAULT_SOURCES.register(source, priority=priority)


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_SOURCE_SPECS: List[Tuple[int, ConfigSource]] = [
    (30, OverrideSource()),
    (20, EnvironmentSource()),
    (10, DefaultSource()),
]

_DEFAULT_SOURCES: StrategyRegistry[ConfigSource] = StrategyRegistry()
_DEFAULT_SOURCES_READY = False
