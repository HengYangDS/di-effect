"""Tests for di_effect_core.runtime.caching.config."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.runtime.caching.config import resolve_redis_settings

# ============================================================================
# Tests
# ============================================================================


def test_resolve_redis_settings_defaults_to_localhost(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_REDIS_HOST', raising=False)
    monkeypatch.delenv('DI_EFFECT_REDIS_PORT', raising=False)
    monkeypatch.delenv('DI_EFFECT_REDIS_DB', raising=False)
    monkeypatch.delenv('DI_EFFECT_DEFAULT_HOST', raising=False)

    settings = resolve_redis_settings()

    assert settings.host == 'localhost'
    assert settings.port == 6379
    assert settings.db == 0


def test_resolve_redis_settings_prefers_env_override(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_REDIS_HOST', 'cache.internal')
    monkeypatch.setenv('DI_EFFECT_REDIS_PORT', '6380')
    monkeypatch.setenv('DI_EFFECT_REDIS_DB', '2')
    monkeypatch.setenv('DI_EFFECT_DEFAULT_HOST', 'localhost')

    settings = resolve_redis_settings()

    assert settings.host == 'cache.internal'
    assert settings.port == 6380
    assert settings.db == 2
