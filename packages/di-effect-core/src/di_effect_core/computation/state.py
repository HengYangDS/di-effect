"""State computation built on core Effect semantics.

Responsibility: Thread explicit state through pure computations with Result-aware composition.
Usage: Use when state transitions should stay explicit and testable.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import attrs

from di_effect_core.effect.core import Effect
from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class State[S, E, T]:
    """State wrapper that carries state through computations."""

    _fn: Callable[[S], Result[E, tuple[T, S]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[S], tuple[T, S]]) -> "State[S, Exception, T]":
        """Wrap a stateful callable into a State."""

        def run(state: S) -> Result[Exception, tuple[T, S]]:
            return Result.success(fn(state))

        return State(run)

    def run(self, state: S) -> Result[E, tuple[T, S]]:
        """Run the stateful computation."""
        return self._fn(state)

    def map[U](self, f: Callable[[T], U]) -> "State[S, E, U]":
        """Map over the success value while preserving state."""

        def _mapped(state: S) -> Result[E, tuple[U, S]]:
            return self._fn(state).map(lambda pair: (f(pair[0]), pair[1]))

        return State(_mapped)

    def flat_map[U](self, f: Callable[[T], "State[S, E, U]"]) -> "State[S, E, U]":
        """Chain another State-producing function."""

        def _chained(state: S) -> Result[E, tuple[U, S]]:
            def _next(pair: tuple[T, S]) -> Result[E, tuple[U, S]]:
                value, new_state = pair
                return f(value).run(new_state)

            return self._fn(state).flat_map(_next)

        return State(_chained)

    def to_effect(self) -> Effect[S, E, tuple[T, S]]:
        """Convert to a core Effect."""
        return Effect(self._fn)
