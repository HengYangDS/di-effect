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
    'fuse_maps_async',
    'FusionOptimizer',
    'get_fusion_optimizer',
]

# ============================================================================
# Public API
# ============================================================================


def fuse_maps_sync(effect: Effect, *funcs: Callable[[Any], Any]) -> Effect:
    """Fuse multiple map operations into a single composed map."""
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


def fuse_maps_async(effect: Effect, *funcs: Callable[[Any], Any]) -> Effect:
    """Alias for fuse_maps_sync (Effect is sync-only)."""
    return fuse_maps_sync(effect, *funcs)


class FusionOptimizer:
    """Tracks map-fusion usage for optional instrumentation."""

    def __init__(self) -> None:
        self._enabled = False
        self._fusion_count = 0

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False

    def is_enabled(self) -> bool:
        return self._enabled

    def get_fusion_count(self) -> int:
        return self._fusion_count

    def record_fusion(self, ops: int) -> None:
        if not self._enabled:
            return
        if ops <= 0:
            return
        self._fusion_count += ops

    def reset_stats(self) -> None:
        self._fusion_count = 0


def get_fusion_optimizer() -> FusionOptimizer:
    return _fusion_optimizer


# ============================================================================
# Module State
# ============================================================================

_fusion_optimizer = FusionOptimizer()
