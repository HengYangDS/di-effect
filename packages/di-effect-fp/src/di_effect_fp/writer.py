"""Writer adapter compiled to core Effect.

Responsibility: Adapt writer adapter compiled to core Effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Generic
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Writer',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')
W = TypeVar('W')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Writer(Generic[E, T, W]):
    """Writer wrapper that accumulates log output."""

    _fn: Callable[[], Result[E, Tuple[T, W]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], Tuple[T, W]]) -> 'Writer[Exception, T, W]':
        """Wrap a callable into a Writer.

        Args:
            fn (Callable[[], Tuple[T, W]]): Callable that returns (value, log).

        Returns:
            Writer[Exception, T, W]: Writer that yields Success results.
        """

        def run() -> Result[Exception, Tuple[T, W]]:
            return Result.success(fn())

        return Writer(run)

    def run(self) -> Result[E, Tuple[T, W]]:
        """Execute the writer computation.

        Returns:
            Result[E, Tuple[T, W]]: Computed result.
        """
        return self._fn()

    def map(self, f: Callable[[T], U]) -> 'Writer[E, U, W]':
        """Map over the success value while preserving the log.

        Args:
            f (Callable[[T], U]): Mapping function for the value.

        Returns:
            Writer[E, U, W]: New Writer with mapped value.
        """

        def _mapped() -> Result[E, Tuple[U, W]]:
            return self._fn().map(lambda pair: (f(pair[0]), pair[1]))

        return Writer(_mapped)

    def flat_map(self, f: Callable[[T], 'Writer[E, U, W]']) -> 'Writer[E, U, W]':
        """Chain another Writer-producing function.

        Args:
            f (Callable[[T], 'Writer[E, U, W]']): Function that returns another Writer.

        Returns:
            Writer[E, U, W]: New Writer that sequences the two computations.
        """

        def _chained() -> Result[E, Tuple[U, W]]:
            def _next(pair: Tuple[T, W]) -> Result[E, Tuple[U, W]]:
                value, log = pair
                return f(value).run().map(lambda nxt: (nxt[0], _merge_logs(log, nxt[1])))

            return self._fn().flat_map(_next)

        return Writer(_chained)

    def to_effect(self) -> Effect[None, E, Tuple[T, W]]:
        """Convert to a core Effect.

        Returns:
            Effect[None, E, Tuple[T, W]]: Computed result.
        """
        return Effect(lambda _ctx: self._fn())


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_logs(left: W, right: W) -> W:
    """Merge optional log values while preserving writer log type.

    Args:
        left (W): Input left.
        right (W): Input right.

    Returns:
        W: Computed result.
    """
    left_opt = cast(Optional[W], left)
    right_opt = cast(Optional[W], right)
    if left_opt is None:
        return right
    if right_opt is None:
        return left
    if isinstance(left, dict) and isinstance(right, dict):
        merged = dict(left)
        merged.update(right)
        return cast(W, merged)
    try:
        return cast(W, cast(Any, left) + cast(Any, right))
    except TypeError:
        return cast(W, (left, right))
