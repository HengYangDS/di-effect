"""Writer adapter compiled to core Effect."""

from typing import Callable
from typing import Generic
from typing import Tuple
from typing import TypeVar

import di_effect_compat.patches as attrs
from di_effect_core.effect import Effect
from di_effect_core.result.core import Result

E = TypeVar('E', bound=Exception)
T = TypeVar('T')
U = TypeVar('U')
W = TypeVar('W')


def _merge_logs(left: W, right: W) -> W:
    if left is None:
        return right
    if right is None:
        return left
    try:
        return left + right  # type: ignore[operator]
    except Exception:
        return (left, right)  # type: ignore[return-value]


@attrs.frozen
class Writer(Generic[E, T, W]):
    """Writer wrapper that accumulates log output."""

    _fn: Callable[[], Result[E, Tuple[T, W]]] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[], Tuple[T, W]]) -> 'Writer[Exception, T, W]':
        def run() -> Result[Exception, Tuple[T, W]]:
            return Result.success(fn())
        return Writer(run)

    def run(self) -> Result[E, Tuple[T, W]]:
        return self._fn()

    def map(self, f: Callable[[T], U]) -> 'Writer[E, U, W]':
        def _mapped() -> Result[E, Tuple[U, W]]:
            return self._fn().map(lambda pair: (f(pair[0]), pair[1]))
        return Writer(_mapped)

    def flat_map(self, f: Callable[[T], 'Writer[E, U, W]']) -> 'Writer[E, U, W]':
        def _chained() -> Result[E, Tuple[U, W]]:
            def _next(pair: Tuple[T, W]) -> Result[E, Tuple[U, W]]:
                value, log = pair
                return f(value).run().map(lambda nxt: (nxt[0], _merge_logs(log, nxt[1])))
            return self._fn().flat_map(_next)
        return Writer(_chained)

    def to_effect(self) -> Effect[None, E, Tuple[T, W]]:
        return Effect(lambda _ctx: self._fn())


__all__ = [
    'Writer',
]
