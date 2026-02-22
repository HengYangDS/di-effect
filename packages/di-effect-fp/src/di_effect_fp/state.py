"""State adapter compiled to core Effect.

Responsibility: Adapt state adapter compiled to core Effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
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
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'State',
]

# ============================================================================
# Types and Constants
# ============================================================================

S = TypeVar('S')
U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class State(Generic[S, E, T]):
    """State wrapper that carries state through computations."""

    _fn: Callable[[S], Result[E, Tuple[T, S]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[S], Tuple[T, S]]) -> 'State[S, Exception, T]':
        """Wrap a stateful callable into a State.

        Args:
            fn: Callable that transforms state into (value, state).

        Returns:
            State that yields Success results.
        """

        def run(state: S) -> Result[Exception, Tuple[T, S]]:
            return Result.success(fn(state))

        return State(run)

    def run(self, state: S) -> Result[E, Tuple[T, S]]:
        """Run the stateful computation.

        Args:
            state: Input state.

        Returns:
            Result with (value, state).
        """
        return self._fn(state)

    def map(self, f: Callable[[T], U]) -> 'State[S, E, U]':
        """Map over the success value while preserving state.

        Args:
            f: Mapping function for the value.

        Returns:
            New State with mapped value.
        """

        def _mapped(state: S) -> Result[E, Tuple[U, S]]:
            return self._fn(state).map(lambda pair: (f(pair[0]), pair[1]))

        return State(_mapped)

    def flat_map(self, f: Callable[[T], 'State[S, E, U]']) -> 'State[S, E, U]':
        """Chain another State-producing function.

        Args:
            f: Function that returns another State.

        Returns:
            New State that sequences the two computations.
        """

        def _chained(state: S) -> Result[E, Tuple[U, S]]:
            def _next(pair: Tuple[T, S]) -> Result[E, Tuple[U, S]]:
                value, new_state = pair
                return f(value).run(new_state)

            return self._fn(state).flat_map(_next)

        return State(_chained)

    def to_effect(self) -> Effect[S, E, Tuple[T, S]]:
        """Convert to a core Effect."""
        return Effect(self._fn)
