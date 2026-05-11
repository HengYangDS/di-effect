"""Tests for cache compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools
import sys

import pytest

import di_effect_compat.runtime.cache as cache_module
from tests._factories import reload_module
from tests._namespace import module_double


def _install_cached_property_backport(patch: object, cached_property_cls: object) -> None:
    """Return install cached property backport."""
    backports = module_double('backports')
    backports.__path__ = []
    backports_cached = module_double('backports.cached_property')
    backports_cached.cached_property = cached_property_cls
    patch.setitem(sys.modules, 'backports', backports)
    patch.setitem(sys.modules, 'backports.cached_property', backports_cached)


# ============================================================================
# Tests
# ============================================================================


def test_cache_caches_values() -> None:
    calls = {'count': 0}

    @cache_module.cache
    def add_one(value: object) -> object:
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
        def value(self) -> object:
            self.calls += 1
            return self.calls

    sample = _Sample()
    assert sample.value == 1
    assert sample.value == 1
    assert sample.calls == 1


def test_cache_fallback_when_cache_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as patch:
        patch.delattr(functools, 'cache', raising=False)
        module = reload_module('di_effect_compat.runtime.cache')

        calls = {'count': 0}

        @module.cache
        def add_one(value: object) -> object:
            calls['count'] += 1
            return value + 1

        assert add_one(5) == 6
        assert add_one(5) == 6
        assert calls['count'] == 1

    reload_module('di_effect_compat.runtime.cache')


def test_cached_property_fallback_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeCachedProperty:
        def __init__(self, func: object) -> None:
            self.func = func
            self.attrname = func.__name__
            self.__doc__ = func.__doc__

        def __get__(self, instance: object, owner: object = None) -> object:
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

        module = reload_module('di_effect_compat.runtime.cache')
        assert issubclass(module.cached_property, FakeCachedProperty)

        class _Sample:
            def __init__(self) -> None:
                self.calls = 0

            @module.cached_property
            def value(self) -> object:
                self.calls += 1
                return self.calls

        sample = _Sample()
        assert sample.value == 1
        assert sample.value == 1
        assert sample.calls == 1

    reload_module('di_effect_compat.runtime.cache')
