"""Reader adapter compiled to core Effect.

Responsibility: Adapt reader adapter compiled to core Effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import TypeVar

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Reader',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Reader(Generic[R, E, T]):
    """Reader wrapper around core Effect."""

    _effect: Effect[R, E, T] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[R], T]) -> 'Reader[R, Exception, T]':
        """Wrap a context-dependent callable into a Reader.

        Args:
            fn (Callable[[R], T]): Callable that consumes a context value.

        Returns:
            Reader[R, Exception, T]: Reader that yields `Success` results.
        """

        def run(ctx: R) -> Result[Exception, T]:
            return Result.success(fn(ctx))

        return Reader(Effect(run))

    def run(self, ctx: R) -> Result[E, T]:
        """Run the reader with a context value.

        Args:
            ctx (R): Context to supply to the reader.

        Returns:
            Result[E, T]: Result of the computation.
        """
        return self._effect.run(ctx)

    def map(self, f: Callable[[T], U]) -> 'Reader[R, E, U]':
        """Map over the successful result.

        Args:
            f (Callable[[T], U]): Mapping function for the success value.

        Returns:
            Reader[R, E, U]: New Reader with the mapped result.
        """
        return Reader(self._effect.map(f))

    def flat_map(self, f: Callable[[T], 'Reader[R, E, U]']) -> 'Reader[R, E, U]':
        """Chain another Reader-producing function.

        Args:
            f (Callable[[T], Reader[R, E, U]]): Function that returns another Reader.

        Returns:
            Reader[R, E, U]: New Reader that sequences the two computations.
        """

        def _lift(value: T) -> Effect[R, E, U]:
            return f(value).to_effect()

        return Reader(self._effect.flat_map(_lift))

    def to_effect(self) -> Effect[R, E, T]:
        """Return the underlying Effect.

        Returns:
            Effect[R, E, T]: Underlying core Effect.
        """
        return self._effect
