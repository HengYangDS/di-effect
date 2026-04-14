"""Map fusion helpers.

Responsibility: Fuse adjacent map operations to reduce overhead.
Usage: Use to optimize chained transforms.
Boundary: Does not change transform semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable

from di_effect_core.runtime.effect import Effect

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'fuse_maps_sync',
    'FusionOptimizer',
    'get_fusion_optimizer',
]

# ============================================================================
# Public API
# ============================================================================


def fuse_maps_sync(effect: Effect, *funcs: Callable[[Any], Any]) -> Effect:
    """Fuse multiple map operations into a single composed map.

    Args:
        effect (Effect): Effect whose map operations are being fused.
        *funcs (Callable[[Any], Any]): Mapping functions to compose.

    Returns:
        Effect: Effect with fused map operations.
    """
    if not funcs:
        return effect

    def composed(x):
        result = x
        for fn in funcs:
            result = fn(result)
        return result

    if len(funcs) > 1:
        get_fusion_optimizer().record_fusion(len(funcs))
    return effect.map(composed)


class FusionOptimizer:
    """Tracks map-fusion usage for optional instrumentation."""

    def __init__(self) -> None:
        """Initialize fusion stats tracking."""
        self._enabled = False
        self._fusion_count = 0

    def enable(self) -> None:
        """Enable fusion statistics tracking."""
        self._enabled = True

    def disable(self) -> None:
        """Disable fusion statistics tracking."""
        self._enabled = False

    def is_enabled(self) -> bool:
        """Return True when fusion tracking is enabled.

        Returns:
            bool: ``True`` when fusion tracking is enabled.
        """
        return self._enabled

    def get_fusion_count(self) -> int:
        """Return the number of fused operations recorded.

        Returns:
            int: Number of fused operations recorded.
        """
        return self._fusion_count

    def record_fusion(self, ops: int) -> None:
        """Record a fusion operation count.

        Args:
            ops (int): Number of fused map operations.
        """
        if not self._enabled:
            return
        if ops <= 0:
            return
        self._fusion_count += ops

    def reset_stats(self) -> None:
        """Reset fusion statistics to zero."""
        self._fusion_count = 0


def get_fusion_optimizer() -> FusionOptimizer:
    """Return the shared fusion optimizer instance.

    Returns:
        FusionOptimizer: Shared fusion optimizer instance.
    """
    return _fusion_optimizer


# ============================================================================
# Module State
# ============================================================================

_fusion_optimizer = FusionOptimizer()
