"""Configuration source registry helpers.

Responsibility: Register and build configuration source registries so extensions stay centralized.
Usage: Use to compose config source precedence order.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn
from typing import Sequence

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
        source (ConfigSource): ConfigSource instance to register.
        priority (int): Priority for ordering (higher runs first).

    Raises:
        RuntimeError: Global config source registry is not supported.
    """
    del source, priority
    raise RuntimeError(
        'Global config source registry was removed. '
        'Use build_config_sources() to create an explicit registry.'
    )


def list_config_sources() -> NoReturn:
    """Return global config sources in execution order.

    Raises:
        RuntimeError: Global config source registry is not supported.
    """
    raise RuntimeError(
        'Global config source registry was removed. '
        'Use build_config_sources() to create an explicit registry.'
    )


def reset_config_sources() -> None:
    """Reset global config sources to defaults.

    Notes:
        Restores the built-in source registry and marks it ready.

    Raises:
        RuntimeError: Global config source registry is not supported.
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
    """Create a StrategyRegistry with explicit layer ordering.

    Args:
        layers (Sequence[LayerSpec]): Explicit labeled mapping layers.
        include_overrides (bool): Whether to include override sources.
        include_env (bool): Whether to include environment sources.
        env_case_insensitive (bool): Whether env keys are case-insensitive.
        include_defaults (bool): Whether to include default sources.

    Returns:
        StrategyRegistry[ConfigSource]: Config sources ordered by priority.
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
