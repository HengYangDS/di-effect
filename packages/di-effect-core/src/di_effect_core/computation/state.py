"""State computation built on core Effect semantics.

Responsibility: Thread explicit state through pure computations with Result-aware composition.
Usage: Use when state transitions should stay explicit and testable.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import Tuple
from typing import TypeVar

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_S = TypeVar('_S')
_U = TypeVar('_U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class State(Generic[_S, E, T]):
    """State wrapper that carries state through computations."""

    _fn: Callable[[_S], Result[E, Tuple[T, _S]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[_S], Tuple[T, _S]]) -> 'State[_S, Exception, T]':
        """Wrap a stateful callable into a State."""

        def run(state: _S) -> Result[Exception, Tuple[T, _S]]:
            return Result.success(fn(state))

        return State(run)

    def run(self, state: _S) -> Result[E, Tuple[T, _S]]:
        """Run the stateful computation."""
        return self._fn(state)

    def map(self, f: Callable[[T], _U]) -> 'State[_S, E, _U]':
        """Map over the success value while preserving state."""

        def _mapped(state: _S) -> Result[E, Tuple[_U, _S]]:
            return self._fn(state).map(lambda pair: (f(pair[0]), pair[1]))

        return State(_mapped)

    def flat_map(self, f: Callable[[T], 'State[_S, E, _U]']) -> 'State[_S, E, _U]':
        """Chain another State-producing function."""

        def _chained(state: _S) -> Result[E, Tuple[_U, _S]]:
            def _next(pair: Tuple[T, _S]) -> Result[E, Tuple[_U, _S]]:
                value, new_state = pair
                return f(value).run(new_state)

            return self._fn(state).flat_map(_next)

        return State(_chained)

    def to_effect(self) -> Effect[_S, E, Tuple[T, _S]]:
        """Convert to a core Effect."""
        return Effect(self._fn)
