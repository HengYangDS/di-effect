"""Tests for strategy registry helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.policy.strategies import StrategyRegistry

# ============================================================================
# Tests
# ============================================================================


def test_strategy_registry_ordering_and_unregister() -> None:
    registry = StrategyRegistry()
    registry.register("low", priority=0)
    registry.register("high", priority=10)

    assert list(registry) == ["high", "low"]
    registry.unregister("high")
    assert list(registry) == ["low"]


def test_strategy_registry_reset_and_snapshot() -> None:
    registry = StrategyRegistry(["first", "second"])
    assert registry.snapshot() == ["second", "first"]

    registry.reset(["a", "b"])
    assert list(registry) == ["a", "b"]

    registry.clear()
    assert list(registry) == []
