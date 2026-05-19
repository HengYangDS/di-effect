"""State computation built on core Effect semantics.

Responsibility: Thread explicit state through pure computations with Result-aware composition.
Usage: Use when state transitions should stay explicit and testable.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import TypeVar

import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class State[S, E, T]:
    """State wrapper that carries state through computations."""

    _fn: Callable[[S], Result[E, tuple[T, S]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[S], tuple[T, S]]) -> 'State[S, Exception, T]':
        """Wrap a stateful callable into a State."""

        def run(state: S) -> Result[Exception, tuple[T, S]]:
            return Result.success(fn(state))

        return State(run)

    def run(self, state: S) -> Result[E, tuple[T, S]]:
        """Run the stateful computation."""
        return self._fn(state)

    def map(self, f: Callable[[T], _U]) -> 'State[S, E, _U]':
        """Map over the success value while preserving state."""

        def _mapped(state: S) -> Result[E, tuple[_U, S]]:
            return self._fn(state).map(lambda pair: (f(pair[0]), pair[1]))

        return State(_mapped)

    def flat_map(self, f: Callable[[T], 'State[S, E, _U]']) -> 'State[S, E, _U]':
        """Chain another State-producing function."""

        def _chained(state: S) -> Result[E, tuple[_U, S]]:
            def _next(pair: tuple[T, S]) -> Result[E, tuple[_U, S]]:
                value, new_state = pair
                return f(value).run(new_state)

            return self._fn(state).flat_map(_next)

        return State(_chained)

    def to_effect(self) -> Effect[S, E, tuple[T, S]]:
        """Convert to a core Effect."""
        return Effect(self._fn)
