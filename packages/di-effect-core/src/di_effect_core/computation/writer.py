"""Writer computation built on core Effect semantics.

Responsibility: Accumulate logs alongside pure computations with Result-aware composition.
Usage: Use when log aggregation should remain explicit and side-effect free.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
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

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')
_W = TypeVar('_W')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Writer(Generic[E, T, _W]):
    """Writer wrapper that accumulates log output."""

    _fn: Callable[[], Result[E, Tuple[T, _W]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], Tuple[T, _W]]) -> 'Writer[Exception, T, _W]':
        """Wrap a callable into a Writer."""

        def run() -> Result[Exception, Tuple[T, _W]]:
            return Result.success(fn())

        return Writer(run)

    def run(self) -> Result[E, Tuple[T, _W]]:
        """Execute the writer computation."""
        return self._fn()

    def map(self, f: Callable[[T], _U]) -> 'Writer[E, _U, _W]':
        """Map over the success value while preserving the log."""

        def _mapped() -> Result[E, Tuple[_U, _W]]:
            return self._fn().map(lambda pair: (f(pair[0]), pair[1]))

        return Writer(_mapped)

    def flat_map(self, f: Callable[[T], 'Writer[E, _U, _W]']) -> 'Writer[E, _U, _W]':
        """Chain another Writer-producing function."""

        def _chained() -> Result[E, Tuple[_U, _W]]:
            def _next(pair: Tuple[T, _W]) -> Result[E, Tuple[_U, _W]]:
                value, log = pair
                return f(value).run().map(lambda nxt: (nxt[0], _merge_logs(log, nxt[1])))

            return self._fn().flat_map(_next)

        return Writer(_chained)

    def to_effect(self) -> Effect[None, E, Tuple[T, _W]]:
        """Convert to a core Effect."""
        return Effect(lambda _ctx: self._fn())


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_logs(left: _W, right: _W) -> _W:
    """Merge optional log values while preserving writer log type."""
    left_opt = cast(Optional[_W], left)
    right_opt = cast(Optional[_W], right)
    if left_opt is None:
        return right
    if right_opt is None:
        return left
    if isinstance(left, dict) and isinstance(right, dict):
        merged = dict(left)
        merged.update(right)
        return cast(_W, merged)
    try:
        return cast(_W, cast(Any, left) + cast(Any, right))
    except TypeError:
        return cast(_W, (left, right))
