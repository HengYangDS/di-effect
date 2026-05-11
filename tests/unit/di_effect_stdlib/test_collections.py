"""Tests for stdlib collection helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.interop.collections as collections_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_bidict_wrapper(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModule:
        def bidict(self, *args: object, **kwargs: object) -> object:
            return ('bidict', args, kwargs)

    monkeypatch.setattr(collections_module, '_BIDICT', FakeOptional(True, DummyModule()))
    result = collections_module.bidict({'a': 1})
    assert result[0] == 'bidict'
