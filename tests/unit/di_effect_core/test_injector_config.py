"""Tests for injector config models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.config import DIConfig

# ============================================================================
# Tests
# ============================================================================


def test_di_config_to_dict() -> None:
    config = DIConfig(
        auto_compile=False,
        compile_threshold=5,
        compile_cache_size=10,
        plan_cache_policy='valid',
        plan_cache_auto_prune=True,
        share_plan_cache=True,
        use_global_cache=True,
        cache_maxsize=64,
        cache_ttl=10,
        strict_markers='warn',
        diagnostics_level='debug',
    )
    data = config.to_dict()
    assert data['auto_compile'] is False
    assert data['compile_threshold'] == 5
    assert data['compile_cache_size'] == 10
    assert data['plan_cache_policy'] == 'valid'
    assert data['plan_cache_auto_prune'] is True
    assert data['share_plan_cache'] is True
    assert data['use_global_cache'] is True
    assert data['cache_maxsize'] == 64
    assert data['cache_ttl'] == 10
    assert data['strict_markers'] == 'warn'
    assert data['diagnostics_level'] == 'debug'
