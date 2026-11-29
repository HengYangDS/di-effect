"""Writer computation built on core Effect semantics.

Responsibility: Accumulate logs alongside pure computations with Result-aware composition.
Usage: Use when log aggregation should remain explicit and side-effect free.
Boundary: Pure computation algebra only; no orchestration or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import Any
from typing import cast

import attrs

from di_effect_core.effect.core import Effect
from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Writer[E, T, W]:
    """Writer wrapper that accumulates log output."""

    _fn: Callable[[], Result[E, tuple[T, W]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], tuple[T, W]]) -> "Writer[Exception, T, W]":
        """Wrap a callable into a Writer."""

        def run() -> Result[Exception, tuple[T, W]]:
            return Result.success(fn())

        return Writer(run)

    def run(self) -> Result[E, tuple[T, W]]:
        """Execute the writer computation."""
        return self._fn()

    def map[U](self, f: Callable[[T], U]) -> "Writer[E, U, W]":
        """Map over the success value while preserving the log."""

        def _mapped() -> Result[E, tuple[U, W]]:
            return self._fn().map(lambda pair: (f(pair[0]), pair[1]))

        return Writer(_mapped)

    def flat_map[U](self, f: Callable[[T], "Writer[E, U, W]"]) -> "Writer[E, U, W]":
        """Chain another Writer-producing function."""

        def _chained() -> Result[E, tuple[U, W]]:
            def _next(pair: tuple[T, W]) -> Result[E, tuple[U, W]]:
                value, log = pair
                return f(value).run().map(lambda nxt: (nxt[0], _merge_logs(log, nxt[1])))

            return self._fn().flat_map(_next)

        return Writer(_chained)

    def to_effect(self) -> Effect[None, E, tuple[T, W]]:
        """Convert to a core Effect."""
        return Effect(lambda _ctx: self._fn())


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_logs[W](left: W, right: W) -> W:
    """Merge optional log values while preserving writer log type."""
    left_opt = cast("W | None", left)
    right_opt = cast("W | None", right)
    if left_opt is None:
        return right
    if right_opt is None:
        return left
    if isinstance(left, dict) and isinstance(right, dict):
        merged = dict(left)
        merged.update(right)
        return cast("W", merged)
    try:
        return cast("W", cast("Any", left) + cast("Any", right))
    except TypeError:
        return cast("W", (left, right))
