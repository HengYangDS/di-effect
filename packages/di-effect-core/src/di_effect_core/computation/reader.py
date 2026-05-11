"""Reader computation built on core Effect semantics.

Responsibility: Represent context-dependent computations as a focused algebra over Effect.
Usage: Use when a lightweight context reader is clearer than a raw `Effect`.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import TypeVar

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Reader(Generic[R, E, T]):
    """Reader wrapper around core Effect."""

    _effect: Effect[R, E, T] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[R], T]) -> 'Reader[R, Exception, T]':
        """Wrap a context-dependent callable into a Reader."""

        def run(ctx: R) -> Result[Exception, T]:
            return Result.success(fn(ctx))

        return Reader(Effect(run))

    def run(self, ctx: R) -> Result[E, T]:
        """Run the reader with a context value."""
        return self._effect.run(ctx)

    def map(self, f: Callable[[T], _U]) -> 'Reader[R, E, _U]':
        """Map over the successful result."""
        return Reader(self._effect.map(f))

    def flat_map(self, f: Callable[[T], 'Reader[R, E, _U]']) -> 'Reader[R, E, _U]':
        """Chain another Reader-producing function."""

        def _lift(value: T) -> Effect[R, E, _U]:
            return f(value).to_effect()

        return Reader(self._effect.flat_map(_lift))

    def to_effect(self) -> Effect[R, E, T]:
        """Return the underlying Effect."""
        return self._effect
