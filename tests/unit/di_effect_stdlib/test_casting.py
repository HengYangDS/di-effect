"""Tests for stdlib casting helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime
from decimal import Decimal
from typing import Dict
from typing import List
from typing import Sequence
from typing import Union

import pytest

import di_effect_stdlib.casting.converters as converters_module
from di_effect_core.constants import MAX_DELIMITER_LENGTH
from di_effect_core.result.outcomes import Failure
from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.casting.core import try_cast
from di_effect_stdlib.casting.strategies import CastStrategyBase
from di_effect_stdlib.casting.strategies import list_cast_strategies
from di_effect_stdlib.casting.strategies import reset_cast_strategies
from di_effect_stdlib.constants.limits import MAX_CAST_RECURSION_DEPTH

# ============================================================================
# Tests
# ============================================================================


def test_cast_validate_inputs():
    with pytest.raises(ValueError):
        cast('1,2', list, delim='x' * (MAX_DELIMITER_LENGTH + 1))
    with pytest.raises(RecursionError):
        cast(1, int, _depth=MAX_CAST_RECURSION_DEPTH + 1)


def test_cast_numeric_and_bool_paths():
    assert cast('2.0', int) == 2
    with pytest.raises(ValueError):
        cast('2.5', int)
    with pytest.raises(TypeError):
        cast(True, int)
    with pytest.raises(TypeError):
        cast(False, float)
    with pytest.raises(TypeError):
        cast(True, Decimal)
    with pytest.raises(ValueError):
        cast(2, bool)
    with pytest.raises(ValueError):
        cast(0.5, bool)


def test_cast_bytes_and_collections():
    with pytest.raises(TypeError):
        cast(5, bytes)
    with pytest.raises(TypeError):
        cast(True, bytes)
    assert cast(None, dict) == {}
    assert cast('1|2|3', list, delim='|') == ['1', '2', '3']
    assert cast('{"a": 1}', dict) == {'a': 1}


def test_cast_dict_generic_respects_delimiter():
    data = {'items': '1|2'}
    result = cast(data, Dict[str, List[int]], delim='|')
    assert result == {'items': [1, 2]}


def test_cast_temporal_paths(monkeypatch):
    value = datetime.datetime(2020, 1, 1, 12, 0, 0)
    result = cast(value, datetime.date)
    assert isinstance(result, datetime.date)
    assert not isinstance(result, datetime.datetime)

    def fake_isoparse():
        return lambda _value: datetime.date(2020, 1, 1)

    monkeypatch.setattr(converters_module, '_get_isoparse', fake_isoparse)
    with pytest.raises(TypeError):
        cast('2020-01-01', datetime.datetime)

    date_value = cast('2020-01-02', datetime.date)
    assert isinstance(date_value, datetime.date)

    time_value = cast('01:02:03.4', datetime.time)
    assert time_value.hour == 1
    assert time_value.minute == 2
    assert time_value.second == 3
    assert time_value.microsecond == 400000
    with pytest.raises(ValueError):
        cast('bad-time', datetime.time)


def test_stdlib_isoparse_invalid_inputs():
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('not-a-date')
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('  ')


def test_stdlib_isoparse_manual_branch(monkeypatch):
    real_datetime = converters_module.datetime.datetime

    class DummyDatetime:
        @classmethod
        def strptime(cls, value, fmt):
            return real_datetime.strptime(value, fmt)

    monkeypatch.setattr(converters_module.datetime, 'datetime', DummyDatetime)
    parsed = converters_module._stdlib_isoparse('2020-01-01T00:00:00Z')
    assert isinstance(parsed, real_datetime)
    assert parsed.tzinfo == datetime.timezone.utc
    parsed_no_tz = converters_module._stdlib_isoparse('2020-01-01T00:00:00')
    assert isinstance(parsed_no_tz, real_datetime)
    assert parsed_no_tz.tzinfo is None
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('bad')


def test_stdlib_isoparse_fromisoformat_branches(monkeypatch):
    real_datetime = converters_module.datetime.datetime
    real_date = converters_module.datetime.date

    class DummyDatetime:
        @classmethod
        def fromisoformat(cls, value):
            if 'T' not in value:
                raise ValueError('bad')
            return real_datetime(2020, 1, 1, 0, 0, 0)

    class DummyDate:
        @classmethod
        def fromisoformat(cls, value):
            if value == 'bad':
                raise ValueError('bad-date')
            return real_date(2020, 1, 1)

    monkeypatch.setattr(converters_module.datetime, 'datetime', DummyDatetime)
    monkeypatch.setattr(converters_module.datetime, 'date', DummyDate)

    assert isinstance(converters_module._stdlib_isoparse('2020-01-01T00:00:00'), real_datetime)
    assert isinstance(converters_module._stdlib_isoparse('2020-01-01'), real_date)
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('bad')


def test_cast_union_and_generic_errors():
    assert cast(None, Union[int, None]) is None
    with pytest.raises(TypeError):
        cast('bad', Union[int, float])
    with pytest.raises(TypeError):
        cast('1', Sequence[int])


def test_custom_strategies_and_result_helpers():
    original = list_cast_strategies()
    try:
        reset_cast_strategies()

        class BoomStrategy(CastStrategyBase):
            def can_cast(self, value, target):
                raise RuntimeError('boom')

            def cast(self, value, target):
                return 'nope'

        class UpperStrategy(CastStrategyBase):
            def can_cast(self, value, target):
                return target is str and value == 'upper'

            def cast(self, value, target):
                return 'UPPER'

        assert cast('upper', str) == 'UPPER'

        result = cast_result('bad', int)
        assert isinstance(result, Failure)
        assert try_cast('bad', int, default=5) == 5
    finally:
        reset_cast_strategies(original)
