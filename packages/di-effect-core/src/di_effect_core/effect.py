"""Effect type and combinators for pure composition.

Responsibility: Define the core Effect semantics and operators.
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

from di_effect_compat import attrs
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Effect',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')
V = TypeVar('V')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Effect(Generic[R, E, T]):
    """Pure composition: Reader + Result."""

    _fn: Callable[[R], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def pure(value: T) -> 'Effect[R, E, T]':
        return Effect(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return Effect(lambda ctx: self._fn(ctx).map(f))

    def bind(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        return self.flat_map(f)

    def flat_map(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        def _chained(ctx: R) -> Result[E, U]:
            return self._fn(ctx).flat_map(lambda value: f(value)._fn(ctx))

        return Effect(_chained)

    def alt(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        def _fallback(ctx: R) -> Result[E, T]:
            return self._fn(ctx).or_else(lambda _err: other._fn(ctx))

        return Effect(_fallback)

    def zip(self, other: 'Effect[R, E, U]') -> 'Effect[R, E, Tuple[T, U]]':
        return self.bind(lambda left: other.map(lambda right: (left, right)))

    def run(self, ctx: R) -> Result[E, T]:
        return self._fn(ctx)

    def __lshift__(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return self.map(f)

    def __rshift__(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        return self.bind(f)

    def __or__(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        return self.alt(other)

    def __matmul__(self, other: 'Effect[R, E, U]') -> 'Effect[R, E, Tuple[T, U]]':
        return self.zip(other)
