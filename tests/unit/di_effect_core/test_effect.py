"""Tests for Effect."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.runtime.effect import fuse_maps_sync
from di_effect_core.runtime.effect import get_fusion_optimizer

# ============================================================================
# Tests
# ============================================================================


def test_effect_map_and_flat_map() -> None:
    effect = Effect.pure(2).map(lambda v: v + 1)
    chained = effect.flat_map(lambda v: Effect.pure(v * 2))
    result = chained.run({})
    assert isinstance(result, Result)
    assert result.unwrap() == 6


def test_effect_left_identity() -> None:
    def f(value: object) -> object:
        return Effect.pure(value * 2)

    left = Effect.pure(3).flat_map(f).run({})
    right = f(3).run({})
    assert left.unwrap() == right.unwrap()


def test_effect_operators() -> None:
    effect = Effect.pure(1)
    mapped = effect << (lambda v: v + 1)
    bound = mapped >> (lambda v: Effect.pure(v * 2))
    zipped = bound @ Effect.pure(5)
    assert zipped.run({}).unwrap() == (4, 5)

    failure = Effect(lambda _ctx: Result.failure(ValueError("boom")))
    alted = failure | Effect.pure(10)
    assert alted.run({}).unwrap() == 10


def test_fuse_maps_sync() -> None:
    effect = Effect.pure(1)
    fused = fuse_maps_sync(effect, lambda x: x + 1, lambda x: x * 2)
    assert fused.run({}).unwrap() == 4


def test_fusion_optimizer_tracks_enabled_state() -> None:
    optimizer = get_fusion_optimizer()
    optimizer.reset_stats()
    optimizer.disable()

    effect = Effect.pure(1)
    fuse_maps_sync(effect, lambda x: x + 1, lambda x: x + 2)
    assert optimizer.get_fusion_count() == 0

    optimizer.enable()
    fuse_maps_sync(effect, lambda x: x + 1, lambda x: x + 2)
    assert optimizer.get_fusion_count() == 2

    optimizer.disable()
    optimizer.reset_stats()


def test_fusion_noop_and_disabled_record() -> None:
    optimizer = get_fusion_optimizer()
    optimizer.reset_stats()
    optimizer.disable()

    effect = Effect.pure(1)
    assert fuse_maps_sync(effect) is effect
    assert optimizer.is_enabled() is False

    optimizer.enable()
    optimizer.record_fusion(0)
    assert optimizer.get_fusion_count() == 0
    optimizer.disable()
