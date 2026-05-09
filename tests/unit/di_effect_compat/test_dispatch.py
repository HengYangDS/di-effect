"""Tests for dispatch compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import functools
import importlib
import sys

import pytest

from tests._factories import reload_module
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_dispatch_fallbacks_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = 'di_effect_compat.runtime.dispatch'
    dispatch_mod = module_double('singledispatchmethod')
    dispatch_mod.singledispatchmethod = lambda fn: fn

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'singledispatchmethod', dispatch_mod)
        patch.delattr(functools, 'singledispatchmethod', raising=False)
        sys.modules.pop(module_name, None)

        module = importlib.import_module(module_name)
        assert module.singledispatchmethod is dispatch_mod.singledispatchmethod

    reload_module(module_name)
