"""Tests for cache foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools

import di_effect_foundation.runtime.cache as cache_module

# ============================================================================
# Tests
# ============================================================================


def test_cache_exports_stdlib_primitives() -> None:
    assert cache_module.cache is functools.cache
    assert cache_module.cached_property is functools.cached_property


def test_cache_caches_values() -> None:
    calls = {'count': 0}

    @cache_module.cache
    def add_one(value: int) -> int:
        calls['count'] += 1
        return value + 1

    assert add_one(3) == 4
    assert add_one(3) == 4
    assert calls['count'] == 1


def test_cached_property_caches_values() -> None:
    class _Sample:
        def __init__(self) -> None:
            self.calls = 0

        @cache_module.cached_property
        def value(self) -> int:
            self.calls += 1
            return self.calls

    sample = _Sample()
    assert sample.value == 1
    assert sample.value == 1
    assert sample.calls == 1
