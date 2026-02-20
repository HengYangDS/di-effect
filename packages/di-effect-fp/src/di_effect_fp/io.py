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

from di_effect_compat import attrs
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
        def run() -> Result[Exception, T]:
            try:
                return Success(fn())
            except DEFAULT_SAFE_EXCEPTIONS as exc:
                return Failure(exc)

        return IO(run)

    def run(self) -> Result[E, T]:
        return self._fn()

    def map(self, f: Callable[[T], U]) -> 'IO[E, U]':
        return IO(lambda: self._fn().map(f))

    def flat_map(self, f: Callable[[T], 'IO[E, U]']) -> 'IO[E, U]':
        def _chained() -> Result[E, U]:
            return self._fn().flat_map(lambda value: f(value).run())

        return IO(_chained)

    def to_effect(self) -> Effect[Any, E, T]:
        return Effect(lambda _ctx: self._fn())
