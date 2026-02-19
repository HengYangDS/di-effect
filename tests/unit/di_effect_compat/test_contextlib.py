"""Tests for contextlib compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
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


def test_contextlib_prefers_stdlib(monkeypatch):
    module_name = 'di_effect_compat.contextlib'

    def _asynccontextmanager(func):
        return func

    @contextlib.contextmanager
    def _nullcontext(enter_result=None):
        yield enter_result

    with monkeypatch.context() as patch:
        patch.setattr(contextlib, 'asynccontextmanager', _asynccontextmanager, raising=False)
        patch.setattr(contextlib, 'nullcontext', _nullcontext, raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)
        assert module.asynccontextmanager is contextlib.asynccontextmanager
        assert module.nullcontext is contextlib.nullcontext

    _reload_module(module_name)


def test_contextlib_fallbacks_when_missing(monkeypatch):
    module_name = 'di_effect_compat.contextlib'
    async_gen_mod = types.ModuleType('async_generator')
    async_gen_mod.asynccontextmanager = lambda fn: fn

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'async_generator', async_gen_mod)
        patch.delattr(contextlib, 'asynccontextmanager', raising=False)
        patch.delattr(contextlib, 'nullcontext', raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)
        assert module.asynccontextmanager is async_gen_mod.asynccontextmanager

        with module.nullcontext(123) as value:
            assert value == 123

    _reload_module(module_name)
