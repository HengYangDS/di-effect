"""Tests for normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
from di_effect_core.normalize.tokens.booleans import bool_token
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.numbers import optional_int_token
from di_effect_core.normalize.tokens.numbers import positive_int_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens
from di_effect_core.normalize.tokens.sequences.lists import sorted_list_tokens
from di_effect_core.normalize.tokens.sequences.rendered import rendered_values
from di_effect_core.normalize.tokens.sequences.rendered import unique_rendered_values
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.sequences.text import sorted_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_values
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import has_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_in
from di_effect_core.normalize.tokens.text import text_token_is
from di_effect_core.normalize.tokens.text import value_token

# ============================================================================
# Tests
# ============================================================================


def test_normalize_non_empty_str_trims_and_lowers() -> None:
    assert normalize_non_empty_str('  Foo  ', field='name', lower=True) == 'foo'


def test_normalize_non_empty_str_rejects_invalid() -> None:
    with pytest.raises(ValueError):
        normalize_non_empty_str(1, field='name')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_non_empty_str('   ', field='name')


def test_normalize_optional_str_handles_none_and_trim() -> None:
    assert normalize_optional_str(None, field='name') is None
    assert normalize_optional_str('  Foo  ', field='name', lower=True) == 'foo'
    assert normalize_optional_str('   ', field='name') is None


def test_normalize_optional_str_rejects_non_string() -> None:
    with pytest.raises(TypeError):
        normalize_optional_str(1, field='name')  # type: ignore[arg-type]


def test_normalize_str_sequence_trims_and_lowers() -> None:
    assert normalize_str_sequence([' Foo ', 'Bar'], field='tags', lower=True) == ('foo', 'bar')
    with pytest.raises(ValueError):
        normalize_str_sequence([''], field='tags')
    with pytest.raises(ValueError):
        normalize_str_sequence([1], field='tags')  # type: ignore[list-item]


def test_normalize_choice_missing_and_invalid_messages() -> None:
    with pytest.raises(ValueError, match='missing'):
        normalize_choice('', field='scope', allowed=('a',), missing_message='missing')
    with pytest.raises(ValueError, match='missing'):
        normalize_choice('   ', field='scope', allowed=('a',), missing_message='missing')
    with pytest.raises(ValueError, match='bad x'):
        normalize_choice('X', field='scope', allowed=('a',), invalid_message='bad {value}')


def test_normalize_choice_default_message_and_case() -> None:
    assert normalize_choice('A', field='scope', allowed=('A',), lower=False) == 'A'
    with pytest.raises(ValueError, match='scope must be one of'):
        normalize_choice('z', field='scope', allowed=('a', 'b'))


def test_normalize_dotted_name_normalizes_and_validates() -> None:
    assert normalize_dotted_name(' foo . bar ', field='NameKey canonical') == 'foo.bar'
    with pytest.raises(TypeError):
        normalize_dotted_name(123, field='NameKey canonical')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_dotted_name('   ', field='NameKey canonical')


def test_normalize_path_normalizes_and_validates() -> None:
    assert normalize_path([' foo ', '', 'bar'], field='Path') == 'foo.bar'
    with pytest.raises(TypeError):
        normalize_path([1], field='Path')  # type: ignore[list-item]
    with pytest.raises(ValueError):
        normalize_path(['', ' '], field='Path')


def test_normalize_delimiter_validation() -> None:
    assert normalize_delimiter('|') == '|'
    with pytest.raises(TypeError):
        normalize_delimiter(1)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_delimiter('')
    with pytest.raises(ValueError):
        normalize_delimiter('x' * (MAX_DELIMITER_LENGTH + 1))


def test_normalize_char_validation() -> None:
    assert normalize_char(';') == ';'
    assert normalize_char(1, field='digit') == '1'
    with pytest.raises(ValueError):
        normalize_char(None, field='empty')
    with pytest.raises(ValueError):
        normalize_char('', field='empty')
    with pytest.raises(ValueError):
        normalize_char('ab', field='multi')


def test_normalize_optional_char() -> None:
    assert normalize_optional_char(None, field='opt') is None
    assert normalize_optional_char('|', field='opt') == '|'


def test_normalize_int_accepts_common_scalar_inputs() -> None:
    assert normalize_int(None, default=7) == 7
    assert normalize_int(True) == 1
    assert normalize_int(5.9) == 5
    assert normalize_int('42') == 42
    assert normalize_int(b'11') == 11
    assert normalize_int('bad', default=3) == 3


def test_normalize_float_accepts_common_scalar_inputs() -> None:
    assert normalize_float(None, default=1.5) == 1.5
    assert normalize_float(False) == 0.0
    assert normalize_float(5) == 5.0
    assert normalize_float('4.25') == 4.25
    assert normalize_float(bytearray(b'2.5')) == 2.5
    assert normalize_float('bad', default=3.75) == 3.75


def test_projection_token_helpers_are_total_and_permissive(tmp_path: Path) -> None:
    assert text_token('  value  ') == 'value'
    assert collapsed_text_token('  many \n spaces\t ') == 'many spaces'
    assert text_token(0) == ''
    assert non_negative_int_token('-3') == 0
    assert positive_int_token('0') == 1
    assert optional_int_token('7') == 7
    assert optional_int_token('bad') is None
    assert bool_token('yes') is True
    assert bool_token('off') is False
    assert path_token(tmp_path / 'demo') == (tmp_path / 'demo').as_posix()
    assert path_token(tmp_path / 'demo', resolve=True).endswith('/demo')


def test_projection_token_list_helpers_preserve_expected_ordering() -> None:
    assert text_values(' a, b, a ', split_commas=True) == ['a', 'b', 'a']
    assert text_tokens([' a ', '', None, 'b', 'a']) == ['a', 'b']
    assert sorted_text_tokens(' b, a, b ', split_commas=True) == ['a', 'b']
    assert collect_text_tokens('a,b', ['b', 'c'], split_commas=True) == ['a', 'b', 'c']
    assert rendered_values([None, 0, False]) == ['None', '0', 'False']
    assert unique_rendered_values(['x', 'x', 0]) == ['x', '0']


def test_projection_value_token_helpers_preserve_explicit_falsey_values() -> None:
    assert value_token(False) == 'False'
    assert list_tokens([' task-1 ', '', 0, None, False]) == [
        'task-1',
        '0',
        'None',
        'False',
    ]
    assert merge_list_tokens(
        [' task-1 ', '', 'task-2'],
        ['task-2', None, ' task-3 '],
        ('task-4',),
    ) == ['task-1', 'task-2', 'task-3']
    assert sorted_list_tokens(['b', ' a ', 'b', '', None]) == ['None', 'a', 'b']
    assert collect_value_tokens(
        ' task-1 ',
        ['task-2', 'task-1', ''],
        ('task-3', None),
        {'task-4'},
        {'ignored': True},
    ) == ['task-1', 'task-2', 'task-3', 'None', 'task-4']


def test_projection_text_token_predicates_and_fallbacks_are_total() -> None:
    assert first_text_token('', None, '  active ', 'ignored') == 'active'
    assert first_text_token('', None, 0) == ''
    assert has_text_token(' value ')
    assert not has_text_token(0)
    assert text_token_is(' blocking ', 'blocking')
    assert text_token_in(' handoff ', ('handoff', 'dependency'))
