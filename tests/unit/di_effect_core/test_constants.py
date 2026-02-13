"""Tests for core constants."""

import di_effect_core.constants as constants


def test_core_constants_defaults_and_types():
    assert constants.DEFAULT_ENCODING == 'utf-8'
    assert constants.DEFAULT_MAX_COLLECTION_SIZE > 0
    assert constants.DEFAULT_MAX_RECURSION_DEPTH > 0
    assert constants.JSON_MAX_SIZE > 0
    assert constants.MAX_DELIMITER_LENGTH > 0
