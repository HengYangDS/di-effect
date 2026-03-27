"""Tests for ``di_effect_core.collections.pmap``."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_core.collections.pmap as pmap_mod

# ============================================================================
# Helpers
# ============================================================================


def _reload_pmap():
    return importlib.reload(pmap_mod)


# ============================================================================
# Tests
# ============================================================================


def test_to_pmap_handles_none_and_empty():
    module = _reload_pmap()
    assert module.to_pmap(None).to_dict() == {}
    assert module.to_pmap({}).to_dict() == {}


def test_to_pmap_converts_mapping():
    module = _reload_pmap()
    data = {'a': 1, 'b': 2}
    result = module.to_pmap(data)
    assert result.to_dict() == data
    assert result.get('a') == 1
