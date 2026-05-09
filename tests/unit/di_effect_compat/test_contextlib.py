"""Tests for contextlib compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import importlib
import sys

import pytest

from tests._factories import reload_module
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_contextlib_prefers_stdlib(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = 'di_effect_compat.stdlib.contextlib'

    def _asynccontextmanager(func: object) -> object:
        return func

    @contextlib.contextmanager
    def _nullcontext(enter_result: object = None) -> None:
        yield enter_result

    with monkeypatch.context() as patch:
        patch.setattr(contextlib, 'asynccontextmanager', _asynccontextmanager, raising=False)
        patch.setattr(contextlib, 'nullcontext', _nullcontext, raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)

        def _sample() -> None:
            return None

        assert module.asynccontextmanager(_sample) is contextlib.asynccontextmanager(_sample)
        with module.nullcontext(42) as value:
            assert value == 42

    reload_module(module_name)


def test_contextlib_fallbacks_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = 'di_effect_compat.stdlib.contextlib'
    async_gen_mod = module_double('async_generator')
    async_gen_mod.asynccontextmanager = lambda fn: fn

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'async_generator', async_gen_mod)
        patch.delattr(contextlib, 'asynccontextmanager', raising=False)
        patch.delattr(contextlib, 'nullcontext', raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)

        def _sample() -> None:
            return None

        assert module.asynccontextmanager(_sample) is async_gen_mod.asynccontextmanager(_sample)

        with module.nullcontext(123) as value:
            assert value == 123

    reload_module(module_name)
