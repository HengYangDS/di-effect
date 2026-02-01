"""Tests for cache compatibility helpers."""

import functools
import importlib
import sys

import pytest

import di_effect_compat.patches as cache_module


def _reload_cache_module(monkeypatch, drop_cached_property, drop_cache=False):
    if drop_cache:
        monkeypatch.delattr(functools, 'cache', raising=False)
    if drop_cached_property:
        monkeypatch.delattr(functools, 'cached_property', raising=False)
    sys.modules.pop('di_effect_compat.patches', None)
    import di_effect_compat.patches as cache_module
    return importlib.reload(cache_module)


def test_cached_property_basic():
    class WithDict:
        def __init__(self, value):
            self.value = value

        @cache_module.cached_property
        def double(self):
            return self.value * 2

    obj = WithDict(5)
    assert obj.double == 10
    assert obj.double == 10


def test_cached_property_slots_requires_dict():
    class NoDict:
        __slots__ = ('value',)

        def __init__(self, value):
            self.value = value

        @cache_module.cached_property
        def double(self):
            return self.value * 2

    obj = NoDict(4)
    with pytest.raises((TypeError, AttributeError)):
        _ = obj.double


def test_cache_fallback_uses_lru_cache(monkeypatch):
    cache_module = _reload_cache_module(monkeypatch, drop_cached_property=False, drop_cache=True)

    calls = {'count': 0}

    @cache_module.cache
    def add_one(value):
        calls['count'] += 1
        return value + 1

    assert add_one(1) == 2
    assert add_one(1) == 2
    assert calls['count'] == 1
