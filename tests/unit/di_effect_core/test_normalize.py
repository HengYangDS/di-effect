"""Tests for normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.constants import MAX_DELIMITER_LENGTH
from di_effect_core.normalize.chars import normalize_char
from di_effect_core.normalize.chars import normalize_optional_char
from di_effect_core.normalize.delimiter import normalize_delimiter
from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.path import normalize_dotted_name
from di_effect_core.normalize.path import normalize_path
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Tests
# ============================================================================


def test_normalize_non_empty_str_trims_and_lowers():
    assert normalize_non_empty_str('  Foo  ', field='name', lower=True) == 'foo'


def test_normalize_non_empty_str_rejects_invalid():
    with pytest.raises(ValueError):
        normalize_non_empty_str(1, field='name')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_non_empty_str('   ', field='name')


def test_normalize_optional_str_handles_none_and_trim():
    assert normalize_optional_str(None, field='name') is None
    assert normalize_optional_str('  Foo  ', field='name', lower=True) == 'foo'
    assert normalize_optional_str('   ', field='name') is None


def test_normalize_optional_str_rejects_non_string():
    with pytest.raises(TypeError):
        normalize_optional_str(1, field='name')  # type: ignore[arg-type]


def test_normalize_str_sequence_trims_and_lowers():
    assert normalize_str_sequence([' Foo ', 'Bar'], field='tags', lower=True) == ('foo', 'bar')
    with pytest.raises(ValueError):
        normalize_str_sequence([''], field='tags')
    with pytest.raises(ValueError):
        normalize_str_sequence([1], field='tags')  # type: ignore[list-item]


def test_normalize_choice_missing_and_invalid_messages():
    with pytest.raises(ValueError, match='missing'):
        normalize_choice('', field='scope', allowed=('a',), missing_message='missing')
    with pytest.raises(ValueError, match='missing'):
        normalize_choice('   ', field='scope', allowed=('a',), missing_message='missing')
    with pytest.raises(ValueError, match='bad x'):
        normalize_choice('X', field='scope', allowed=('a',), invalid_message='bad {value}')


def test_normalize_choice_default_message_and_case():
    assert normalize_choice('A', field='scope', allowed=('A',), lower=False) == 'A'
    with pytest.raises(ValueError, match='scope must be one of'):
        normalize_choice('z', field='scope', allowed=('a', 'b'))


def test_normalize_dotted_name_normalizes_and_validates():
    assert normalize_dotted_name(' foo . bar ', field='NameKey canonical') == 'foo.bar'
    with pytest.raises(TypeError):
        normalize_dotted_name(123, field='NameKey canonical')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_dotted_name('   ', field='NameKey canonical')


def test_normalize_path_normalizes_and_validates():
    assert normalize_path([' foo ', '', 'bar'], field='Path') == 'foo.bar'
    with pytest.raises(TypeError):
        normalize_path([1], field='Path')  # type: ignore[list-item]
    with pytest.raises(ValueError):
        normalize_path(['', ' '], field='Path')


def test_normalize_delimiter_validation():
    assert normalize_delimiter('|') == '|'
    with pytest.raises(TypeError):
        normalize_delimiter(1)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_delimiter('')
    with pytest.raises(ValueError):
        normalize_delimiter('x' * (MAX_DELIMITER_LENGTH + 1))


def test_normalize_char_validation():
    assert normalize_char(';') == ';'
    assert normalize_char(1, field='digit') == '1'
    with pytest.raises(ValueError):
        normalize_char(None, field='empty')
    with pytest.raises(ValueError):
        normalize_char('', field='empty')
    with pytest.raises(ValueError):
        normalize_char('ab', field='multi')


def test_normalize_optional_char():
    assert normalize_optional_char(None, field='opt') is None
    assert normalize_optional_char('|', field='opt') == '|'


def test_normalize_int_accepts_common_scalar_inputs():
    assert normalize_int(None, default=7) == 7
    assert normalize_int(True) == 1
    assert normalize_int(5.9) == 5
    assert normalize_int('42') == 42
    assert normalize_int(b'11') == 11
    assert normalize_int('bad', default=3) == 3


def test_normalize_float_accepts_common_scalar_inputs():
    assert normalize_float(None, default=1.5) == 1.5
    assert normalize_float(False) == 0.0
    assert normalize_float(5) == 5.0
    assert normalize_float('4.25') == 4.25
    assert normalize_float(bytearray(b'2.5')) == 2.5
    assert normalize_float('bad', default=3.75) == 3.75
