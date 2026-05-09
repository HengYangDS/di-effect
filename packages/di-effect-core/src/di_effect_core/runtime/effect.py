"""Effect type and combinators for pure composition.

Responsibility: Define the core Effect semantics, operators, and local optimization helpers.
Usage: Use to compose context-dependent computations.
Boundary: No execution environment or DI resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import Tuple
from typing import TypeVar

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')
_V = TypeVar('_V')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Effect(Generic[R, E, T]):
    """Pure composition: Reader + Result."""

    _fn: Callable[[R], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def pure(value: T) -> 'Effect[R, E, T]':
        """Lift a value into an Effect."""
        return Effect(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], _U]) -> 'Effect[R, E, _U]':
        """Map the success value of the Effect."""
        return Effect(lambda ctx: self._fn(ctx).map(f))

    def flat_map(self, f: Callable[[T], 'Effect[R, E, _U]']) -> 'Effect[R, E, _U]':
        """Chain Effects while threading the context."""

        def _chained(ctx: R) -> Result[E, _U]:
            return self._fn(ctx).flat_map(lambda value: f(value)._fn(ctx))

        return Effect(_chained)

    def alt(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        """Use a fallback Effect when the current one fails."""

        def _fallback(ctx: R) -> Result[E, T]:
            return self._fn(ctx).or_else(lambda _err: other._fn(ctx))

        return Effect(_fallback)

    def zip(self, other: 'Effect[R, E, _U]') -> 'Effect[R, E, Tuple[T, _U]]':
        """Combine two Effects into an Effect of tuples."""
        return self.flat_map(lambda left: other.map(lambda right: (left, right)))

    def run(self, ctx: R) -> Result[E, T]:
        """Run the Effect with the provided context."""
        return self._fn(ctx)

    def __lshift__(self, f: Callable[[T], _U]) -> 'Effect[R, E, _U]':
        """Alias for map."""
        return self.map(f)

    def __rshift__(self, f: Callable[[T], 'Effect[R, E, _U]']) -> 'Effect[R, E, _U]':
        """Alias for flat_map."""
        return self.flat_map(f)

    def __or__(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        """Alias for alt."""
        return self.alt(other)

    def __matmul__(self, other: 'Effect[R, E, _U]') -> 'Effect[R, E, Tuple[T, _U]]':
        """Alias for zip."""
        return self.zip(other)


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
        """Return True when fusion tracking is enabled."""
        return self._enabled

    def get_fusion_count(self) -> int:
        """Return the number of fused operations recorded."""
        return self._fusion_count

    def record_fusion(self, ops: int) -> None:
        """Record a fusion operation count."""
        if not self._enabled:
            return
        if ops <= 0:
            return
        self._fusion_count += ops

    def reset_stats(self) -> None:
        """Reset fusion statistics to zero."""
        self._fusion_count = 0


def fuse_maps_sync(effect: Effect, *funcs: Callable[[object], object]) -> Effect:
    """Fuse multiple map operations into a single composed map."""
    if not funcs:
        return effect

    def composed(value: object) -> object:
        result = value
        for func in funcs:
            result = func(result)
        return result

    if len(funcs) > 1:
        get_fusion_optimizer().record_fusion(len(funcs))
    return effect.map(composed)


def get_fusion_optimizer() -> FusionOptimizer:
    """Return the shared fusion optimizer instance."""
    return _fusion_optimizer


# ============================================================================
# Module State
# ============================================================================

_fusion_optimizer = FusionOptimizer()
