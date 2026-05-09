"""Tests for tomllib compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import sys

import pytest

from tests._factories import reload_module
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_tomllib_fallbacks_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    tomli_stub = module_double('tomli')

    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, 'tomli', tomli_stub)
        original_import = builtins.__import__

        def _import(name: object, *args: object, **kwargs: object) -> object:
            if name == 'tomllib':
                raise ImportError('missing tomllib')
            return original_import(name, *args, **kwargs)

        patch.setattr(builtins, '__import__', _import)

        module = reload_module('di_effect_compat.packaging.toml')
        assert module.tomllib is tomli_stub

    reload_module('di_effect_compat.packaging.toml')
