"""Tests for the string compatibility helper used in the repo."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.stdlib.strings import removeprefix
from di_effect_compat.stdlib.strings import removesuffix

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
