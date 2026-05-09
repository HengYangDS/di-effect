"""Tests for the string compatibility helper used in the repo."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.stdlib.strings import removesuffix

# ============================================================================
# Tests
# ============================================================================


def test_removesuffix_matches_expected_behavior() -> None:
    assert removesuffix('value.py', '.py') == 'value'
    assert removesuffix('value.py', '') == 'value.py'
    assert removesuffix('value.py', '.txt') == 'value.py'
