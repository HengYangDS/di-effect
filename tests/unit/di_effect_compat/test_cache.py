"""Tests for compat cache helpers."""

import functools
import importlib
import sys
import types

import di_effect_compat.cache as cache_module


def _reload_module(name):
    sys.modules.pop(name, None)
    return importlib.import_module(name)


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
    monkeypatch.delattr(functools, 'cache', raising=False)
    module = _reload_module('di_effect_compat.cache')

    calls = {'count': 0}

    @module.cache
    def add_one(value):
        calls['count'] += 1
        return value + 1

    assert add_one(5) == 6
    assert add_one(5) == 6
    assert calls['count'] == 1

    monkeypatch.undo()
    _reload_module('di_effect_compat.cache')


def test_cached_property_fallback_when_missing(monkeypatch):
    def _fallback_cached_property(func):
        cache_key = f'_cached_{func.__name__}'

        def wrapper(self):
            if cache_key not in self.__dict__:
                self.__dict__[cache_key] = func(self)
            return self.__dict__[cache_key]

        return property(wrapper)

    backport = types.ModuleType('backports.cached_property')
    backport.cached_property = getattr(functools, 'cached_property', _fallback_cached_property)
    monkeypatch.setitem(sys.modules, 'backports.cached_property', backport)
    monkeypatch.delattr(functools, 'cached_property', raising=False)

    module = _reload_module('di_effect_compat.cache')
    assert module.cached_property is backport.cached_property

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

    monkeypatch.undo()
    _reload_module('di_effect_compat.cache')
