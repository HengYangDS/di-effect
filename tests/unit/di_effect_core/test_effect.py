"""Tests for Effect."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Tests
# ============================================================================


def test_effect_map_and_flat_map():
    effect = Effect.pure(2).map(lambda v: v + 1)
    chained = effect.flat_map(lambda v: Effect.pure(v * 2))
    result = chained.run({})
    assert isinstance(result, Result)
    assert result.unwrap() == 6


def test_effect_left_identity():
    def f(value):
        return Effect.pure(value * 2)

    left = Effect.pure(3).flat_map(f).run({})
    right = f(3).run({})
    assert left.unwrap() == right.unwrap()


def test_effect_operators():
    effect = Effect.pure(1)
    mapped = effect << (lambda v: v + 1)
    bound = mapped >> (lambda v: Effect.pure(v * 2))
    zipped = bound @ Effect.pure(5)
    assert zipped.run({}).unwrap() == (4, 5)

    failure = Effect(lambda _ctx: Result.failure(ValueError('boom')))
    alted = failure | Effect.pure(10)
    assert alted.run({}).unwrap() == 10
