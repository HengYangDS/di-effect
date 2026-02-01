"""Reader adapter compiled to core Effect."""

from typing import Callable
from typing import Generic
from typing import TypeVar

import di_effect_compat.patches as attrs
from di_effect_core.effect import Effect
from di_effect_core.result.core import Result

R = TypeVar('R')
E = TypeVar('E', bound=Exception)
T = TypeVar('T')
U = TypeVar('U')


@attrs.frozen
class Reader(Generic[R, E, T]):
    """Reader wrapper around core Effect."""

    _effect: Effect[R, E, T] = attrs.field(repr=False)

    @staticmethod
    def from_callable(fn: Callable[[R], T]) -> 'Reader[R, Exception, T]':
        def run(ctx: R) -> Result[Exception, T]:
            return Result.success(fn(ctx))
        return Reader(Effect(run))

    def run(self, ctx: R) -> Result[E, T]:
        return self._effect.run(ctx)

    def map(self, f: Callable[[T], U]) -> 'Reader[R, E, U]':
        return Reader(self._effect.map(f))

    def flat_map(self, f: Callable[[T], 'Reader[R, E, U]']) -> 'Reader[R, E, U]':
        def _lift(value: T) -> Effect[R, E, U]:
            return f(value).to_effect()
        return Reader(self._effect.flat_map(_lift))

    def to_effect(self) -> Effect[R, E, T]:
        return self._effect


__all__ = [
    'Reader',
]
