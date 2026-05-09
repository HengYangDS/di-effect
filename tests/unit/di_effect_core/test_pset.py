"""Tests for ``di_effect_core.collections.pset``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.collections.pset import pset
from di_effect_core.collections.pset import to_pset

# ============================================================================
# Tests
# ============================================================================


def test_pset_handles_none_and_iterable() -> None:
    assert len(pset()) == 0
    assert set(pset([1, 2, 2])) == {1, 2}


def test_to_pset_handles_none_and_iterable() -> None:
    assert len(to_pset(None)) == 0
    assert set(to_pset(['a', 'b'])) == {'a', 'b'}
