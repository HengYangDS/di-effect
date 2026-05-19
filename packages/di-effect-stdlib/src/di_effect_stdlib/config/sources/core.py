"""Configuration source registry helpers.

Responsibility: Register and build configuration source registries so extensions stay centralized.
Usage: Use to compose config source precedence order.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import NoReturn

from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.config.sources.contracts.layers import LayerSpec
from di_effect_stdlib.config.sources.contracts.protocols import ConfigSource
from di_effect_stdlib.config.sources.layers.defaults import DefaultSource
from di_effect_stdlib.config.sources.layers.environment import EnvironmentSource
from di_effect_stdlib.config.sources.layers.mapping import MappingSource
from di_effect_stdlib.config.sources.layers.overrides import OverrideSource

# ============================================================================
# Public API
# ============================================================================


def register_config_source(source: ConfigSource, *, priority: int = 0) -> None:
    """Register a global config source."""
    del source, priority
    raise RuntimeError(
        'Global config source registry was removed. '
        'Use build_config_sources() to create an explicit registry.'
    )


def list_config_sources() -> NoReturn:
    """Return global config sources in execution order."""
    raise RuntimeError(
        'Global config source registry was removed. '
        'Use build_config_sources() to create an explicit registry.'
    )


def reset_config_sources() -> None:
    """Reset global config sources to defaults.

    Notes:
        Restores the built-in source registry and marks it ready.
    """
    raise RuntimeError('Global config source registry was removed; nothing to reset.')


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
