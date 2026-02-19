"""Resource limits configuration for production tuning.

Responsibility: Define configurable resource limits so production systems can tune thresholds.
Usage: Override default limits via environment variables or configuration.
Boundary: No enforcement logic; consumers apply limits.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Optional

from di_effect_compat import attrs
from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.constants import MAX_FACTORY_EXECUTION_TIME_MS
from di_effect_core.constants import MAX_RESOLUTION_DEPTH
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ResourceLimits',
    'get_resource_limits',
    'set_resource_limits',
]

# ============================================================================
# Types and Constants
# ============================================================================

_GLOBAL_LIMITS: Optional['ResourceLimits'] = None

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceLimits:
    """Configurable resource limits for injector runtime.

    Attributes:
        max_resolution_depth: Maximum dependency resolution depth (default: 100).
        max_graph_size: Maximum number of dependencies (default: 10,000).
        max_cache_size: Maximum singleton cache size (default: 10,000).
        max_factory_time_ms: Maximum factory execution time (default: 5,000).

    Examples:
        >>> # Use environment variables
        >>> os.environ['DI_MAX_RESOLUTION_DEPTH'] = '200'
        >>> limits = ResourceLimits.from_env()

        >>> # Override programmatically
        >>> limits = ResourceLimits(max_resolution_depth=150)
        >>> set_resource_limits(limits)
    """

    max_resolution_depth: int = MAX_RESOLUTION_DEPTH
    max_graph_size: int = MAX_DEPENDENCY_GRAPH_SIZE
    max_cache_size: int = MAX_SINGLETON_CACHE_SIZE
    max_factory_time_ms: int = MAX_FACTORY_EXECUTION_TIME_MS

    @classmethod
    def from_env(cls) -> 'ResourceLimits':
        """Create resource limits from environment variables.

        Environment variables:
            DI_MAX_RESOLUTION_DEPTH: Maximum resolution depth.
            DI_MAX_GRAPH_SIZE: Maximum dependency graph size.
            DI_MAX_CACHE_SIZE: Maximum singleton cache size.
            DI_MAX_FACTORY_TIME_MS: Maximum factory execution time.

        Returns:
            ResourceLimits with environment overrides applied.

        Examples:
            >>> os.environ['DI_MAX_RESOLUTION_DEPTH'] = '200'
            >>> limits = ResourceLimits.from_env()
            >>> limits.max_resolution_depth
            200
        """
        return cls(
            max_resolution_depth=int(os.getenv('DI_MAX_RESOLUTION_DEPTH', MAX_RESOLUTION_DEPTH)),
            max_graph_size=int(os.getenv('DI_MAX_GRAPH_SIZE', MAX_DEPENDENCY_GRAPH_SIZE)),
            max_cache_size=int(os.getenv('DI_MAX_CACHE_SIZE', MAX_SINGLETON_CACHE_SIZE)),
            max_factory_time_ms=int(
                os.getenv('DI_MAX_FACTORY_TIME_MS', MAX_FACTORY_EXECUTION_TIME_MS)
            ),
        )

    def to_dict(self) -> dict:
        """Serialize limits to dictionary.

        Returns:
            Dictionary with all limit values.
        """
        return {
            'max_resolution_depth': self.max_resolution_depth,
            'max_graph_size': self.max_graph_size,
            'max_cache_size': self.max_cache_size,
            'max_factory_time_ms': self.max_factory_time_ms,
        }


def get_resource_limits() -> ResourceLimits:
    """Get current global resource limits.

    Returns:
        Active ResourceLimits configuration.

    Examples:
        >>> limits = get_resource_limits()
        >>> limits.max_resolution_depth
        100
    """
    global _GLOBAL_LIMITS
    if _GLOBAL_LIMITS is None:
        _GLOBAL_LIMITS = ResourceLimits.from_env()
    return _GLOBAL_LIMITS


def set_resource_limits(limits: ResourceLimits) -> None:
    """Set global resource limits.

    Args:
        limits: ResourceLimits configuration to apply globally.

    Examples:
        >>> limits = ResourceLimits(max_resolution_depth=200)
        >>> set_resource_limits(limits)
    """
    global _GLOBAL_LIMITS
    _GLOBAL_LIMITS = limits
