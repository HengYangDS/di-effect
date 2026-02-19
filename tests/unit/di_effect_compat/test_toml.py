"""Tests for tomllib compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import builtins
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


def test_tomllib_fallbacks_when_missing(monkeypatch):
    tomli_stub = types.ModuleType('tomli')

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'tomli', tomli_stub)
        original_import = builtins.__import__

        def _import(name, *args, **kwargs):
            if name == 'tomllib':
                raise ImportError('missing tomllib')
            return original_import(name, *args, **kwargs)

        patch.setattr(builtins, '__import__', _import)

        module = _reload_module('di_effect_compat.toml')
        assert module.tomllib is tomli_stub

    _reload_module('di_effect_compat.toml')
