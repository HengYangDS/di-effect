"""Configuration source registry helpers.

Responsibility: Register and build configuration source registries so extensions stay centralized.
Usage: Use to compose config source precedence order.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.config.sources.defaults import DefaultSource
from di_effect_stdlib.config.sources.environment import EnvironmentSource
from di_effect_stdlib.config.sources.mapping import MappingSource
from di_effect_stdlib.config.sources.overrides import OverrideSource
from di_effect_stdlib.config.sources.protocols import ConfigSource
from di_effect_stdlib.config.sources.types import LayerSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_config_sources',
    'list_config_sources',
    'register_config_source',
    'reset_config_sources',
]

# ============================================================================
# Public API
# ============================================================================


def register_config_source(source: ConfigSource, *, priority: int = 0) -> None:
    """Register a global config source.

    Args:
        source: ConfigSource instance to register.
        priority: Priority for ordering (higher runs first).
    Returns:
        None.
    """
    _ensure_default_sources()
    _DEFAULT_SOURCES.register(source, priority=priority)


def list_config_sources() -> List[ConfigSource]:
    """Return global config sources in execution order."""
    _ensure_default_sources()
    return _DEFAULT_SOURCES.snapshot()


def reset_config_sources() -> None:
    """Reset global config sources to defaults.

    Notes:
        Restores the built-in source registry and marks it ready.
    """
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
    """Create a StrategyRegistry with explicit layer ordering.

    Args:
        layers: Explicit labeled mapping layers.
        include_overrides: Whether to include override sources.
        include_env: Whether to include environment sources.
        env_case_insensitive: Whether env keys are case-insensitive.
        include_defaults: Whether to include default sources.
    Returns:
        StrategyRegistry of config sources ordered by priority.
    """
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
    """Ensure default sources."""
    global _DEFAULT_SOURCES_READY  # noqa: PLW0603
    if _DEFAULT_SOURCES_READY:
        return
    _install_default_sources()
    _DEFAULT_SOURCES_READY = True


def _install_default_sources() -> None:
    """Internal helper for install default sources."""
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
