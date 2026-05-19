"""Tests for the string foundation helper used in the repo."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.stdlib.strings import removeprefix
from di_effect_foundation.stdlib.strings import removesuffix

# ============================================================================
# Tests
# ============================================================================


def test_removeprefix_matches_expected_behavior() -> None:
    assert removeprefix('task/value', 'task/') == 'value'
    assert removeprefix('task/value', '') == 'task/value'
    assert removeprefix('task/value', 'submit/') == 'task/value'


def test_removesuffix_matches_expected_behavior() -> None:
    assert removesuffix('value.py', '.py') == 'value'
    assert removesuffix('value.py', '') == 'value.py'
    assert removesuffix('value.py', '.txt') == 'value.py'
