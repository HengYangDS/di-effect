"""Tests for stdlib typeguards and constants."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

# ============================================================================
# Tests
# ============================================================================


def test_stdlib_constants_exports():
    import di_effect_stdlib as stdlib_pkg
    import di_effect_stdlib.casting as casting_pkg
    import di_effect_stdlib.config as config_pkg
    import di_effect_stdlib.constants as constants_pkg
    import di_effect_stdlib.logging as logging_pkg
    import di_effect_stdlib.typeguards as typeguards_pkg
    from di_effect_stdlib.constants import bools as bool_constants
    from di_effect_stdlib.constants import limits as limits_constants
    from di_effect_stdlib.constants import strings as string_constants
    from di_effect_stdlib.constants import types as type_constants

    assert stdlib_pkg.__all__ == []
    assert casting_pkg.__all__ == []
    assert config_pkg.__all__ == []
    assert constants_pkg.__all__ == []
    assert logging_pkg.__all__ == []
    assert typeguards_pkg.__all__ == []
    assert bool_constants.STR_TO_BOOL['true'] is True
    assert bool_constants.STR_TO_BOOL['false'] is False
    assert frozenset({0, 1}) == bool_constants.VALID_BOOL_INTS
    assert frozenset({0.0, 1.0}) == bool_constants.VALID_BOOL_FLOATS
    assert limits_constants.MAX_CAST_RECURSION_DEPTH > 0
    assert limits_constants.DEFAULT_LRU_CACHE_SIZE >= 1
    assert string_constants.DEFAULT_DELIMITER == ','
    assert string_constants.DECIMAL_POINT == '.'
    assert string_constants.DEFAULT_STR_LINE_LENGTH >= 1
    assert type_constants.DICT_TYPE_ARGS == 2
    assert type(None) in type_constants.PRIMITIVES
    assert list in type_constants.COLLECTION_TYPES
    assert tuple in type_constants.SEQUENCE_TYPES


def test_typeguard_shared_helpers():
    from di_effect_stdlib.typeguards import _shared as shared_guards

    assert shared_guards._is_non_bool_instance(1, int) is True
    assert shared_guards._is_non_bool_instance(True, int) is False
    assert shared_guards._is_none_type(type(None)) is True
    assert shared_guards._is_any_type(Any) is True
    msg = shared_guards._format_cast_message('x', 'int', use_type_name=False, reason='oops')
    assert 'oops' in msg


def test_collection_typeguards():
    from di_effect_stdlib.typeguards import collections as collections_guards

    assert collections_guards.is_mapping({'alpha': 1}) is True
    assert collections_guards.is_iterable_not_string([1, 2]) is True
    assert collections_guards.is_iterable_not_string('hi') is False
    assert collections_guards.is_iterable_not_string(b'hi') is False


def test_error_helpers():
    from di_effect_stdlib.typeguards import errors as error_guards

    type_err = error_guards.make_cast_type_error('x', 'int')
    assert isinstance(type_err, TypeError)
    assert 'int' in str(type_err)
    value_err = error_guards.make_cast_value_error('x', 'int', reason='bad')
    assert isinstance(value_err, ValueError)
    assert 'bad' in str(value_err)
    ambiguous = error_guards.make_ambiguous_int_error(5)
    assert isinstance(ambiguous, TypeError)
    union_err = error_guards.make_union_cast_error('x', ['a', 'b'])
    assert 'Errors' in str(union_err)


def test_list_helpers():
    from di_effect_stdlib.typeguards import lists as list_guards

    filtered = list_guards.filter_none_types((int, type(None), str))
    assert type(None) not in filtered


def test_number_typeguards():
    from di_effect_stdlib.typeguards import numbers as number_guards

    assert number_guards.is_true_int(1) is True
    assert number_guards.is_true_int(True) is False
    assert number_guards.is_true_float(1.5) is True
    assert number_guards.is_true_float(True) is False
    assert number_guards.is_numeric(2.0) is True
    assert number_guards.is_numeric(False) is False
    assert number_guards.has_fractional_part(1.5) is True
    assert number_guards.has_fractional_part(2) is False
    assert number_guards.is_valid_bool_int(1) is True
    assert number_guards.is_valid_bool_int(2) is False
    assert number_guards.is_valid_bool_float(1.0) is True
    assert number_guards.is_valid_bool_float(0.5) is False


def test_typing_helpers():
    from di_effect_stdlib.typeguards import typing as typing_guards

    assert typing_guards.is_none_value(None) is True
    assert typing_guards.is_none_value(0) is False
    assert typing_guards.has_type_args((int,)) is True
    assert typing_guards.has_type_args(()) is False
    assert typing_guards.has_type_args((Any,)) is False
