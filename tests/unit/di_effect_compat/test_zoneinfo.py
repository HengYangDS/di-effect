"""Tests for zoneinfo compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import sys
import types

import pytest

# ============================================================================
# Helpers
# ============================================================================


def _reload_module(name):
    """Return reload module."""
    sys.modules.pop(name, None)
    return importlib.import_module(name)


def _stub_module(name, **attrs):
    """Return stub module."""
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_zoneinfo_prefers_stdlib(monkeypatch):
    fake_zoneinfo = _stub_module(
        'zoneinfo',
        ZoneInfo=object,
        available_timezones=lambda: {'UTC'},
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'zoneinfo', fake_zoneinfo)
        module = _reload_module('di_effect_compat.zoneinfo')
        assert module.ZoneInfo is object
        assert module.available_timezones() == {'UTC'}

    _reload_module('di_effect_compat.zoneinfo')


def test_zoneinfo_fallbacks_when_stdlib_missing(monkeypatch):
    backport_zoneinfo = _stub_module(
        'backports.zoneinfo',
        ZoneInfo=type('ZoneInfo', (), {}),
        available_timezones=lambda: {'UTC'},
    )
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'zoneinfo':
            raise ImportError('missing zoneinfo')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', _import)
        patch.setitem(sys.modules, 'backports.zoneinfo', backport_zoneinfo)

        module = _reload_module('di_effect_compat.zoneinfo')
        assert module.ZoneInfo is backport_zoneinfo.ZoneInfo
        assert module.available_timezones is backport_zoneinfo.available_timezones

    _reload_module('di_effect_compat.zoneinfo')


def test_zoneinfo_raises_when_backport_missing(monkeypatch):
    original_import = builtins.__import__

    def _import(name, *args, **kwargs):
        if name == 'zoneinfo':
            raise ImportError('missing zoneinfo')
        if name == 'backports.zoneinfo':
            raise ImportError('missing backports')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', _import)

        with pytest.raises(ImportError, match='backports.zoneinfo is required'):
            _reload_module('di_effect_compat.zoneinfo')

    _reload_module('di_effect_compat.zoneinfo')
