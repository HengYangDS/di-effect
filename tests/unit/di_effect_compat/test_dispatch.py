"""Tests for dispatch compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools
import importlib
import sys
import types

# ============================================================================
# Helpers
# ============================================================================


def _reload_module(name):
    """Internal helper for reload module."""
    sys.modules.pop(name, None)
    return importlib.import_module(name)


# ============================================================================
# Tests
# ============================================================================


def test_dispatch_fallbacks_when_missing(monkeypatch):
    module_name = 'di_effect_compat.dispatch'
    dispatch_mod = types.ModuleType('singledispatchmethod')
    dispatch_mod.singledispatchmethod = lambda fn: fn

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'singledispatchmethod', dispatch_mod)
        patch.delattr(functools, 'singledispatchmethod', raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)
        assert module.singledispatchmethod is dispatch_mod.singledispatchmethod

    _reload_module(module_name)
