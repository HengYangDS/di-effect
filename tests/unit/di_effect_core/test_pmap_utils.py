"""Tests for pmap helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pmap import to_pmap

# ============================================================================
# Tests
# ============================================================================


def test_to_pmap_handles_none_and_empty():
    assert to_pmap(None).to_dict() == {}
    assert to_pmap({}).to_dict() == {}


def test_to_pmap_converts_mapping():
    data = {'a': 1, 'b': 2}
    result = to_pmap(data)
    assert result.to_dict() == data
    assert result.get('a') == 1
