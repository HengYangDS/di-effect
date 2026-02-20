"""Tests for map fusion utilities."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.runtime.effect import Effect
from di_effect_perf.optimization.fusion import fuse_maps_async
from di_effect_perf.optimization.fusion import fuse_maps_sync
from di_effect_perf.optimization.fusion import get_fusion_optimizer

# ============================================================================
# Tests
# ============================================================================


def test_fuse_maps_sync_and_async():
    effect = Effect.pure(1)
    fused = fuse_maps_sync(effect, lambda x: x + 1, lambda x: x * 2)
    assert fused.run({}).unwrap() == 4

    single = fuse_maps_async(effect, lambda x: x + 3)
    assert single.run({}).unwrap() == 4


def test_fusion_optimizer_tracks_enabled_state():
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


def test_fusion_noop_and_disabled_record():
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
