"""Tests for stdlib constants."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.constants import bools as bool_constants
from di_effect_stdlib.constants import limits as limit_constants
from di_effect_stdlib.constants import strings as string_constants
from di_effect_stdlib.constants import types as type_constants

# ============================================================================
# Tests
# ============================================================================


def test_stdlib_constants_defaults_and_types():
    assert string_constants.DEFAULT_DELIMITER == ','
    assert limit_constants.DEFAULT_LRU_CACHE_SIZE > 0
    assert string_constants.DEFAULT_STR_LINE_LENGTH > 0

    assert type_constants.DICT_TYPE_ARGS == 2
    assert set(bool_constants.VALID_BOOL_INTS) == {0, 1}
    assert set(bool_constants.VALID_BOOL_FLOATS) == {0.0, 1.0}

    assert 'true' in bool_constants.STR_TO_BOOL
    assert bool_constants.STR_TO_BOOL['true'] is True
    assert bool_constants.STR_TO_BOOL['false'] is False

    assert isinstance(type_constants.PRIMITIVES, tuple)
    assert isinstance(type_constants.TEMPORAL_TYPES, tuple)
    assert isinstance(type_constants.STR_CONVERTIBLE_TYPES, tuple)
    assert isinstance(type_constants.COLLECTION_TYPES, tuple)
    assert isinstance(type_constants.SEQUENCE_TYPES, tuple)
