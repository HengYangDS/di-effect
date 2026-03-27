"""IO adapter compiled to core Effect.

Responsibility: Adapt IO adapter compiled to core Effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Generic
from typing import TypeVar

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IO',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class IO(Generic[E, T]):
    """IO wrapper that can compile to Effect."""

    _fn: Callable[[], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], T]) -> 'IO[Exception, T]':
        """Wrap a callable into an IO that captures safe exceptions.

        Args:
            fn (Callable[[], T]): Callable to execute.

        Returns:
            IO[Exception, T]: IO that yields `Success` or `Failure` results.
        """

        def run() -> Result[Exception, T]:
            try:
                return Success(fn())
            except DEFAULT_SAFE_EXCEPTIONS as exc:
                return Failure(exc)

        return IO(run)

    def run(self) -> Result[E, T]:
        """Execute the underlying effectful function.

        Returns:
            Result[E, T]: Result produced by the wrapped callable.
        """
        return self._fn()

    def map(self, f: Callable[[T], U]) -> 'IO[E, U]':
        """Map over the successful result.

        Args:
            f (Callable[[T], U]): Mapping function for the success value.

        Returns:
            IO[E, U]: New IO with the mapped result.
        """
        return IO(lambda: self._fn().map(f))

    def flat_map(self, f: Callable[[T], 'IO[E, U]']) -> 'IO[E, U]':
        """Chain another IO-producing function.

        Args:
            f (Callable[[T], IO[E, U]]): Function that returns another IO.

        Returns:
            IO[E, U]: New IO that sequences the two computations.
        """

        def _chained() -> Result[E, U]:
            return self._fn().flat_map(lambda value: f(value).run())

        return IO(_chained)

    def to_effect(self) -> Effect[Any, E, T]:
        """Convert to a core Effect.

        Returns:
            Effect[Any, E, T]: Core Effect wrapper around the IO computation.
        """
        return Effect(lambda _ctx: self._fn())
