"""Tests for cache compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools
import importlib
import sys
import types

import di_effect_compat.cache as cache_module

# ============================================================================
# Helpers
# ============================================================================


def _reload_module(name):
    """Internal helper for reload module."""
    sys.modules.pop(name, None)
    return importlib.import_module(name)


def _install_cached_property_backport(patch, cached_property_cls):
    """Internal helper for install cached property backport."""
    backports = types.ModuleType('backports')
    backports.__path__ = []
    backports_cached = types.ModuleType('backports.cached_property')
    backports_cached.cached_property = cached_property_cls
    patch.setitem(sys.modules, 'backports', backports)
    patch.setitem(sys.modules, 'backports.cached_property', backports_cached)


# ============================================================================
# Tests
# ============================================================================


def test_cache_caches_values():
    calls = {'count': 0}

    @cache_module.cache
    def add_one(value):
        calls['count'] += 1
        return value + 1

    assert add_one(3) == 4
    assert add_one(3) == 4
    assert calls['count'] == 1


def test_cached_property_caches_values():
    class _Sample:
        def __init__(self):
            self.calls = 0

        @cache_module.cached_property
        def value(self):
            self.calls += 1
            return self.calls

    sample = _Sample()
    assert sample.value == 1
    assert sample.value == 1
    assert sample.calls == 1


def test_cache_fallback_when_cache_missing(monkeypatch):
    with monkeypatch.context() as patch:
        patch.delattr(functools, 'cache', raising=False)
        module = _reload_module('di_effect_compat.cache')

        calls = {'count': 0}

        @module.cache
        def add_one(value):
            calls['count'] += 1
            return value + 1

        assert add_one(5) == 6
        assert add_one(5) == 6
        assert calls['count'] == 1

    _reload_module('di_effect_compat.cache')


def test_cached_property_fallback_when_missing(monkeypatch):
    class FakeCachedProperty:
        def __init__(self, func):
            self.func = func
            self.attrname = func.__name__
            self.__doc__ = func.__doc__

        def __get__(self, instance, owner=None):
            if instance is None:
                return self
            cache = instance.__dict__
            if self.attrname in cache:
                return cache[self.attrname]
            value = self.func(instance)
            cache[self.attrname] = value
            return value

    with monkeypatch.context() as patch:
        _install_cached_property_backport(patch, FakeCachedProperty)
        patch.delattr(functools, 'cached_property', raising=False)

        module = _reload_module('di_effect_compat.cache')
        assert module.cached_property is FakeCachedProperty

        class _Sample:
            def __init__(self):
                self.calls = 0

            @module.cached_property
            def value(self):
                self.calls += 1
                return self.calls

        sample = _Sample()
        assert sample.value == 1
        assert sample.value == 1
        assert sample.calls == 1

    _reload_module('di_effect_compat.cache')
