"""Tests for zoneinfo compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import sys

import pytest

from tests._factories import reload_module
from tests._namespace import module_double


def _stub_module(name: object, **attrs: object) -> object:
    """Return stub module."""
    module = module_double(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_zoneinfo_prefers_stdlib(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_zoneinfo = _stub_module(
        'zoneinfo',
        ZoneInfo=object,
        available_timezones=lambda: {'UTC'},
    )

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'zoneinfo', fake_zoneinfo)
        module = reload_module('di_effect_compat.stdlib.zoneinfo')
        assert module.ZoneInfo is object
        assert module.available_timezones() == {'UTC'}

    reload_module('di_effect_compat.stdlib.zoneinfo')


def test_zoneinfo_fallbacks_when_stdlib_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    backport_zoneinfo = _stub_module(
        'backports.zoneinfo',
        ZoneInfo=type('ZoneInfo', (), {}),
        available_timezones=lambda: {'UTC'},
    )
    original_import = builtins.__import__

    def _import(name: object, *args: object, **kwargs: object) -> object:
        if name == 'zoneinfo':
            raise ImportError('missing zoneinfo')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', _import)
        patch.setitem(sys.modules, 'backports.zoneinfo', backport_zoneinfo)

        module = reload_module('di_effect_compat.stdlib.zoneinfo')
        assert module.ZoneInfo is backport_zoneinfo.ZoneInfo
        assert module.available_timezones is backport_zoneinfo.available_timezones

    reload_module('di_effect_compat.stdlib.zoneinfo')


def test_zoneinfo_raises_when_backport_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    original_import = builtins.__import__

    def _import(name: object, *args: object, **kwargs: object) -> object:
        if name == 'zoneinfo':
            raise ImportError('missing zoneinfo')
        if name == 'backports.zoneinfo':
            raise ImportError('missing backports')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', _import)
        patch.delitem(sys.modules, 'zoneinfo', raising=False)
        patch.delitem(sys.modules, 'backports.zoneinfo', raising=False)

        with pytest.raises(ImportError, match='backports.zoneinfo is required'):
            reload_module('di_effect_compat.stdlib.zoneinfo')

    reload_module('di_effect_compat.stdlib.zoneinfo')
