"""Tests for di-effect-collections helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_stdlib.collections.bidict as collections_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_bidict_wrapper(monkeypatch):
    class DummyModule:
        def bidict(self, *args, **kwargs):
            return ('bidict', args, kwargs)

    monkeypatch.setattr(collections_module, '_BIDICT', FakeOptional(True, DummyModule()))
    result = collections_module.bidict({'a': 1})
    assert result[0] == 'bidict'
