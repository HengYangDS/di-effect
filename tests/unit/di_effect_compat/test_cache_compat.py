"""Tests for cache compatibility helpers."""

import importlib
import sys
import types


def _load_fallback_module(monkeypatch):
    module_name = 'di_effect_compat.patches'
    original = sys.modules.get(module_name)
    fake_functools = types.ModuleType('functools')

    def _lru_cache(maxsize=None):
        def decorator(func):
            return func
        return decorator

    fake_functools.lru_cache = _lru_cache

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

    fake_backports = types.ModuleType('backports')
    fake_backports.__path__ = []
    fake_backports_cached = types.ModuleType('backports.cached_property')
    fake_backports_cached.cached_property = FakeCachedProperty
    fake_dispatch = types.ModuleType('singledispatchmethod')
    fake_dispatch.singledispatchmethod = lambda fn: fn

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'functools', fake_functools)
        patch.setitem(sys.modules, 'backports', fake_backports)
        patch.setitem(sys.modules, 'backports.cached_property', fake_backports_cached)
        patch.setitem(sys.modules, 'singledispatchmethod', fake_dispatch)
        sys.modules.pop(module_name, None)
        module = importlib.import_module(module_name)

    if original is not None:
        sys.modules[module_name] = original
        importlib.reload(original)
    return module, FakeCachedProperty


def test_cached_property_fallback_uses_backports(monkeypatch):
    module, fake_cached_property = _load_fallback_module(monkeypatch)
    assert module.cached_property is fake_cached_property

    class Demo:
        def __init__(self):
            self.calls = 0

        @module.cached_property
        def value(self):
            self.calls += 1
            return 10

    demo = Demo()
    assert demo.value == 10
    assert demo.value == 10
    assert demo.calls == 1
