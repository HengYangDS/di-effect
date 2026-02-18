"""Tests for pmap helpers."""

# ============================================================================
# Imports
# ============================================================================

from pyrsistent import pmap

from di_effect_core.collections.pmap import to_pmap

# ============================================================================
# Tests
# ============================================================================


def test_to_pmap_handles_none_and_empty():
    assert to_pmap(None) == pmap()
    assert to_pmap({}) == pmap()


def test_to_pmap_converts_mapping():
    data = {'a': 1, 'b': 2}
    result = to_pmap(data)
    assert result == pmap(data)
