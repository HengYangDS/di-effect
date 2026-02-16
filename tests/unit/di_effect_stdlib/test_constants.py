"""Tests for stdlib constants."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib import constants

# ============================================================================
# Tests
# ============================================================================


def test_stdlib_constants_defaults_and_types():
    assert constants.DEFAULT_DELIMITER == ','
    assert constants.DEFAULT_LRU_CACHE_SIZE > 0
    assert constants.DEFAULT_STR_LINE_LENGTH > 0

    assert constants.DICT_TYPE_ARGS == 2
    assert set(constants.VALID_BOOL_INTS) == {0, 1}
    assert set(constants.VALID_BOOL_FLOATS) == {0.0, 1.0}

    assert 'true' in constants.STR_TO_BOOL
    assert constants.STR_TO_BOOL['true'] is True
    assert constants.STR_TO_BOOL['false'] is False

    assert isinstance(constants.PRIMITIVES, tuple)
    assert isinstance(constants.TEMPORAL_TYPES, tuple)
    assert isinstance(constants.STR_CONVERTIBLE_TYPES, tuple)
    assert isinstance(constants.COLLECTION_TYPES, tuple)
    assert isinstance(constants.SEQUENCE_TYPES, tuple)
