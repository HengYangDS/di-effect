"""Tests for StrategyRegistry behavior."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.policy.strategies import StrategyRegistry

# ============================================================================
# Tests
# ============================================================================


def test_registry_init_registers_strategies() -> None:
    registry = StrategyRegistry(['a', 'b'])
    assert list(registry) == ['b', 'a']
    assert len(registry) == 2


def test_registry_reset_preserves_order() -> None:
    registry = StrategyRegistry()
    registry.reset(['first', 'second'])
    assert registry.snapshot() == ['first', 'second']


def test_registry_unregister_and_clear() -> None:
    registry = StrategyRegistry()
    registry.register('a', priority=1)
    registry.register('b', priority=1)
    registry.unregister('a')
    assert registry.snapshot() == ['b']
    registry.clear()
    assert registry.snapshot() == []
