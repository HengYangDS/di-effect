"""Tests for core constants."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core import constants

# ============================================================================
# Tests
# ============================================================================


def test_core_constants_defaults_and_types():
    assert constants.DEFAULT_ENCODING == 'utf-8'
    assert constants.DEFAULT_MAX_COLLECTION_SIZE > 0
    assert constants.DEFAULT_MAX_RECURSION_DEPTH > 0
    assert constants.JSON_MAX_SIZE > 0
    assert constants.MAX_DELIMITER_LENGTH > 0
