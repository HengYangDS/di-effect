"""IO computation built on core Effect semantics.

Responsibility: Represent side-effecting computations that normalize into Result and Effect.
Usage: Use for explicit effect capture when `Effect` would otherwise be context-free boilerplate.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Generic
from typing import TypeVar

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class IO(Generic[E, T]):
    """IO wrapper that can compile to Effect."""

    _fn: Callable[[], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], T]) -> 'IO[Exception, T]':
        """Wrap a callable into an IO that captures safe exceptions."""

        def run() -> Result[Exception, T]:
            try:
                return Success(fn())
            except DEFAULT_SAFE_EXCEPTIONS as exc:
                return Failure(exc)

        return IO(run)

    def run(self) -> Result[E, T]:
        """Execute the underlying effectful function."""
        return self._fn()

    def map(self, f: Callable[[T], _U]) -> 'IO[E, _U]':
        """Map over the successful result."""
        return IO(lambda: self._fn().map(f))

    def flat_map(self, f: Callable[[T], 'IO[E, _U]']) -> 'IO[E, _U]':
        """Chain another IO-producing function."""

        def _chained() -> Result[E, _U]:
            return self._fn().flat_map(lambda value: f(value).run())

        return IO(_chained)

    def to_effect(self) -> Effect[Any, E, T]:
        """Convert to a core Effect."""
        return Effect(lambda _ctx: self._fn())
