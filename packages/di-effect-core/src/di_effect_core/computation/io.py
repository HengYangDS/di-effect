"""IO computation built on core Effect semantics.

Responsibility: Represent side-effecting computations that normalize into Result and Effect.
Usage: Use for explicit effect capture when `Effect` would otherwise be context-free boilerplate.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import Any

import attrs

from di_effect_core.effect.core import Effect
from di_effect_core.result.base import Result
from di_effect_core.result.safe import attempt

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class IO[E, T]:
    """IO wrapper that can compile to Effect."""

    _fn: Callable[[], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], T]) -> "IO[Exception, T]":
        """Wrap a callable into an IO that captures safe exceptions."""
        return IO(lambda: attempt(fn))

    def run(self) -> Result[E, T]:
        """Execute the underlying effectful function."""
        return self._fn()

    def map[U](self, f: Callable[[T], U]) -> "IO[E, U]":
        """Map over the successful result."""
        return IO(lambda: self._fn().map(f))

    def flat_map[U](self, f: Callable[[T], "IO[E, U]"]) -> "IO[E, U]":
        """Chain another IO-producing function."""

        def _chained() -> Result[E, U]:
            return self._fn().flat_map(lambda value: f(value).run())

        return IO(_chained)

    def to_effect(self) -> Effect[Any, E, T]:
        """Convert to a core Effect."""
        return Effect(lambda _ctx: self._fn())
