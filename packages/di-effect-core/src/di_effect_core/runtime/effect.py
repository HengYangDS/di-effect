"""Effect type and combinators for pure composition.

Responsibility: Define the core Effect semantics and operators so behavior stays consistent.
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
        """Lift a value into an Effect.

        Args:
            value: Value to wrap.

        Returns:
            Effect that returns Success of the value.
        """
        return Effect(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        """Map the success value of the Effect.

        Args:
            f: Mapping function for the success value.

        Returns:
            Effect with mapped success value.
        """
        return Effect(lambda ctx: self._fn(ctx).map(f))

    def bind(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        """Alias for flat_map to chain Effects.

        Args:
            f: Function returning the next Effect.

        Returns:
            Chained Effect.
        """
        return self.flat_map(f)

    def flat_map(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        """Chain Effects while threading the context.

        Args:
            f: Function returning the next Effect.

        Returns:
            Chained Effect.
        """

        def _chained(ctx: R) -> Result[E, U]:
            return self._fn(ctx).flat_map(lambda value: f(value)._fn(ctx))

        return Effect(_chained)

    def alt(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        """Use a fallback Effect when the current one fails.

        Args:
            other: Fallback Effect.

        Returns:
            Effect that falls back on failure.
        """

        def _fallback(ctx: R) -> Result[E, T]:
            return self._fn(ctx).or_else(lambda _err: other._fn(ctx))

        return Effect(_fallback)

    def zip(self, other: 'Effect[R, E, U]') -> 'Effect[R, E, Tuple[T, U]]':
        """Combine two Effects into an Effect of tuples.

        Args:
            other: Effect to combine with.

        Returns:
            Effect producing a tuple of both results.
        """
        return self.bind(lambda left: other.map(lambda right: (left, right)))

    def run(self, ctx: R) -> Result[E, T]:
        """Run the Effect with the provided context.

        Args:
            ctx: Context value for the Effect.

        Returns:
            Result of running the Effect.
        """
        return self._fn(ctx)

    def __lshift__(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        """Alias for map."""
        return self.map(f)

    def __rshift__(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        """Alias for bind."""
        return self.bind(f)

    def __or__(self, other: 'Effect[R, E, T]') -> 'Effect[R, E, T]':
        """Alias for alt."""
        return self.alt(other)

    def __matmul__(self, other: 'Effect[R, E, U]') -> 'Effect[R, E, Tuple[T, U]]':
        """Alias for zip."""
        return self.zip(other)
