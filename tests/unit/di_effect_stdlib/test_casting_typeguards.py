"""Tests for casting and typeguards utilities."""

import datetime
from decimal import Decimal
from typing import Deque
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union

import pytest

from di_effect_compat.constants import MAX_CAST_RECURSION_DEPTH
import di_effect_stdlib.casting as casting_module
import di_effect_stdlib.typeguards as tg


def test_cast_basic_types():
    assert casting_module.cast('123', int) == 123
    assert casting_module.cast('1.5', float) == 1.5
    assert casting_module.cast('true', bool) is True
    assert casting_module.cast('a,b', list) == ['a', 'b']
    assert casting_module.cast('{"a": 1}', dict) == {'a': 1}


def test_cast_result_and_try_cast():
    result = casting_module.cast_result('123', int)
    assert result.is_success()
    assert result.value == 123

    failure = casting_module.cast_result('bad', int)
    assert failure.is_failure()

    assert casting_module.try_cast('bad', int, default=7) == 7
    assert casting_module.try_cast('8', int, default=7) == 8


def test_cast_generics_and_union():
    assert casting_module.cast('1,2,3', List[int]) == [1, 2, 3]
    assert casting_module.cast('{"a": 1}', Dict[str, int]) == {'a': 1}
    assert casting_module.cast('1,2', Tuple[int, ...]) == (1, 2)

    assert casting_module.cast(None, Optional[int]) is None
    assert casting_module.cast('123', Union[int, str]) == 123

    with pytest.raises(TypeError):
        casting_module.cast('abc', Union[int, float])
    with pytest.raises(TypeError):
        casting_module.cast('1,2', Tuple[int, str])


def test_cast_temporal_and_bytes():
    dt = casting_module.cast('2024-01-01T10:00:00Z', datetime.datetime)
    assert isinstance(dt, datetime.datetime)
    assert casting_module.cast('hello', bytes) == b'hello'
    assert casting_module.cast(bytearray(b'hi'), bytes) == b'hi'
    assert casting_module.cast('hi', bytearray) == bytearray(b'hi')

    date_value = casting_module.cast('2024-01-02', datetime.date)
    assert isinstance(date_value, datetime.date)

    time_value = casting_module.cast('12:30:15', datetime.time)
    assert isinstance(time_value, datetime.time)


def test_cast_temporal_fallback_without_dateutil(monkeypatch):
    class MissingDateutil:
        available = False

    casting_module._get_isoparse.cache_clear()
    monkeypatch.setattr(casting_module, '_DATEUTIL', MissingDateutil())
    parser = casting_module._get_isoparse()
    dt = parser('2024-01-01T10:00:00Z')
    assert isinstance(dt, datetime.datetime)
    casting_module._get_isoparse.cache_clear()


def test_cast_temporal_prefers_dateutil_when_available(monkeypatch):
    class DateutilModule:
        @staticmethod
        def isoparse(value):
            return f'parsed:{value}'

    class AvailableDateutil:
        available = True

        def require(self, _feature=''):
            return DateutilModule

    casting_module._get_isoparse.cache_clear()
    monkeypatch.setattr(casting_module, '_DATEUTIL', AvailableDateutil())
    parser = casting_module._get_isoparse()
    assert parser('2024-01-01') == 'parsed:2024-01-01'
    casting_module._get_isoparse.cache_clear()


def test_cast_custom_strategy_auto_register():
    class Dummy:
        def __init__(self, value: str) -> None:
            self.value = value

    original = casting_module.list_cast_strategies()

    class DummyStrategy(casting_module.CastStrategyBase):
        def can_cast(self, value, target):
            return target is Dummy and isinstance(value, str)

        def cast(self, value, target):
            return Dummy(value)

    try:
        result = casting_module.cast('ok', Dummy)
        assert isinstance(result, Dummy)
        assert result.value == 'ok'
    finally:
        casting_module.reset_cast_strategies(original)


def test_typeguards_helpers():
    assert tg.is_true_int(1) is True
    assert tg.is_true_int(True) is False
    assert tg.is_true_float(1.0) is True
    assert tg.is_true_float(False) is False
    assert tg.strip_or_raise('  a ', 'str') == 'a'
    assert tg.strip_or_none('   ') is None

    assert tg.parse_json_safe('{"a": 1}', dict) == {'a': 1}
    with pytest.raises(TypeError):
        tg.parse_json_safe('{"a": 1}', list)

    assert tg.parse_list_from_str('["x", "y"]', ',') == ['x', 'y']
    assert tg.parse_list_from_str('a, b, c', ',') == ['a', 'b', 'c']


def test_cast_additional_branches():
    assert casting_module.cast(1, bool) is True
    assert casting_module.cast(0.0, bool) is False

    with pytest.raises(ValueError):
        casting_module.cast(2, bool)

    assert casting_module.cast({'a': '1'}, dict) == {'a': '1'}
    assert casting_module.cast({'a': '1'}, Dict[str, str]) == {'a': '1'}

    assert casting_module.cast('1|2|3', set, delim='|') == {'1', '2', '3'}
    assert casting_module.cast('1|2', frozenset, delim='|') == frozenset(['1', '2'])

    assert casting_module.cast(1234567890, datetime.datetime, tz=datetime.timezone.utc).tzinfo is not None

    with pytest.raises(TypeError):
        casting_module.cast(5, bytes)


def test_typeguards_more_helpers():
    assert tg.is_empty_or_whitespace('   ') is True
    assert tg.is_valid_bool_int(1) is True
    assert tg.is_valid_bool_float(0.0) is True
    assert tg.has_type_args((int,)) is True

    err = tg.make_cast_type_error([], 'int')
    assert isinstance(err, TypeError)
    err_val = tg.make_cast_value_error('x', 'int', 'bad')
    assert isinstance(err_val, ValueError)
    err_val_default = tg.make_cast_value_error('x', 'int')
    assert isinstance(err_val_default, ValueError)
    err_union = tg.make_union_cast_error('x', ['int: bad'])
    assert isinstance(err_union, TypeError)


def test_cast_edge_cases_basic():
    assert casting_module.cast('123.0', int) == 123
    with pytest.raises(ValueError):
        casting_module.cast('123.5', int)
    with pytest.raises(ValueError):
        casting_module.cast('maybe', bool)

    assert casting_module.cast('1.25', Decimal) == Decimal('1.25')
    assert casting_module.cast('1,2', List[int]) == [1, 2]

    assert casting_module.cast(None, dict) == {}
    assert casting_module.cast((1, 2), list) == [1, 2]

    with pytest.raises(ValueError):
        casting_module.cast('bad', datetime.time)

    with pytest.raises(ValueError):
        casting_module.cast('1', list, delim='')

    with pytest.raises(RecursionError):
        casting_module.cast('1', int, _depth=MAX_CAST_RECURSION_DEPTH + 1)

    ok, result = casting_module._try_identity_cast(
        datetime.datetime(2024, 1, 1),
        datetime.date,
    )
    assert ok is False
    assert isinstance(result, datetime.datetime)

    assert casting_module.cast('5', Optional[int]) == 5
    assert casting_module.cast('1,2', Tuple) == ('1', '2')

    with pytest.raises(TypeError):
        casting_module.cast('1,2', Deque[int])


def test_cast_edge_cases_custom_and_strategies():
    class Custom:
        def __init__(self, value: str) -> None:
            self.value = value

    assert casting_module.cast('ok', Custom).value == 'ok'

    class Exploding:
        def __init__(self, _value: str) -> None:
            raise ValueError('boom')

    with pytest.raises(ValueError):
        casting_module.cast('x', Exploding)

    original = casting_module.list_cast_strategies()

    class BadStrategy:
        def can_cast(self, value, target):
            raise RuntimeError('nope')

        def cast(self, value, target):
            return value

    casting_module.register_cast_strategy(BadStrategy())
    try:
        assert casting_module.cast('1', int) == 1
    finally:
        casting_module.reset_cast_strategies(original)

    class AbstractStrategy(casting_module.CastStrategyBase, register=False):
        def can_cast(self, value, target):
            return False

        def cast(self, value, target):
            return value

    assert isinstance(AbstractStrategy(), casting_module.CastStrategyBase)


def test_cast_edge_cases_internal_helpers(monkeypatch):
    assert casting_module._to_bool(True) is True
    with pytest.raises(ValueError):
        casting_module._to_bool(2.5)
    with pytest.raises(TypeError):
        casting_module._to_bool([])

    assert casting_module._to_int(5) == 5
    assert casting_module._to_int(1.2) == 1
    assert casting_module._to_float(1.5) == 1.5
    assert casting_module._to_float(2) == 2.0
    assert casting_module._to_decimal(Decimal('1.0')) == Decimal('1.0')
    assert casting_module._to_decimal(1.5) == Decimal('1.5')
    assert casting_module._to_decimal('2.0') == Decimal('2.0')
    assert casting_module._to_decimal(2) == Decimal('2')

    assert casting_module._to_datetime(
        datetime.datetime(2024, 1, 1),
        {},
    ).year == 2024

    with pytest.raises(TypeError):
        casting_module._to_datetime([], {})

    def fake_isoparse(_value):
        return datetime.date(2024, 1, 2)

    monkeypatch.setattr(casting_module, '_get_isoparse', lambda: fake_isoparse)
    with pytest.raises(TypeError):
        casting_module._to_datetime('2024-01-02', {})

    assert casting_module._to_date(datetime.date(2024, 1, 3)) == datetime.date(2024, 1, 3)
    assert casting_module._to_date(datetime.datetime(2024, 1, 4, 1, 2, 3)) == datetime.date(2024, 1, 4)
    assert casting_module._to_date('2024-01-05') == datetime.date(2024, 1, 2)

    assert casting_module._to_time(datetime.datetime(2024, 1, 6, 4, 5, 6)).second == 6
    assert casting_module._to_time(datetime.time(7, 8, 9)).minute == 8
    with pytest.raises(TypeError):
        casting_module._to_time(5)

    assert casting_module._to_dict(' ') == {}
    assert casting_module._to_dict('{"a": 1}') == {'a': 1}
    assert casting_module._to_dict([('a', 1), ('b', 2)]) == {'a': 1, 'b': 2}
    assert casting_module._to_dict([]) == {}
    with pytest.raises(TypeError):
        casting_module._to_dict(['a', 'b'])
    with pytest.raises(TypeError):
        casting_module._to_dict(5)

    assert casting_module._to_list((1, 2), ',') == [1, 2]
    assert casting_module._to_list(5, ',') == [5]
    assert casting_module._to_bytes(b'x') == b'x'
    with pytest.raises(TypeError):
        casting_module._to_bytes(5)
    assert casting_module._to_bytearray(bytearray(b'x')) == bytearray(b'x')


def test_cast_edge_cases_generic_helpers():
    ok, result = casting_module._try_identity_cast('x', List[int])
    assert ok is False
    assert result == 'x'

    assert casting_module._cast_list_generic('1,2', (int,), ',', 0) == [1, 2]
    assert casting_module._cast_list_generic('1,2', (), ',', 0) == ['1', '2']
    assert casting_module._cast_dict_generic('{"a": 1}', (), ',', 0) == {'a': 1}
    assert casting_module._cast_tuple_generic('1,2', (), ',', 0) == ('1', '2')
    assert casting_module._cast_set_generic('1,2', (), ',', 0) == {'1', '2'}
    assert casting_module._cast_frozenset_generic('1,2', (), ',', 0) == frozenset(['1', '2'])
    assert casting_module._cast_set_generic('1,2', (int,), ',', 0) == {1, 2}
    assert casting_module._cast_frozenset_generic('1,2', (int,), ',', 0) == frozenset([1, 2])


def test_cast_additional_coverage_paths():
    assert casting_module.cast('1,2', tuple) == ('1', '2')
    assert casting_module._to_tuple('a,b', ',') == ('a', 'b')
    assert casting_module._to_bytes([65, 66]) == b'AB'
    with pytest.raises(TypeError):
        casting_module._to_date(5)

    original = casting_module.list_cast_strategies()

    class NoMatchStrategy:
        def can_cast(self, value, target):
            return False

        def cast(self, value, target):
            return value

    casting_module.register_cast_strategy(NoMatchStrategy())
    try:
        assert casting_module.cast('7', int) == 7
    finally:
        casting_module.reset_cast_strategies(original)


def test_typeguards_more_branches():
    assert tg.is_iterable_not_string(['x']) is True
    assert tg.has_fractional_part(1) is False
    assert tg.has_fractional_part(1.5) is True
    with pytest.raises(ValueError):
        tg.strip_or_raise('   ', 'int')

    with pytest.raises(ValueError):
        tg.parse_json_safe('{"a": 1}', dict, max_size=1)

    assert tg.parse_list_from_str('[not json', ',') == ['[not json']
    assert tg.parse_list_from_str('   ', ',') == []


def test_stdlib_isoparse_fallback_and_normalize(monkeypatch):
    assert casting_module._normalize_iso('2024-01-01T00:00:00Z') == '2024-01-01T00:00:00+00:00'

    with pytest.raises(ValueError):
        casting_module._stdlib_isoparse('  ')

    with pytest.raises(ValueError):
        casting_module._stdlib_isoparse('bad-value')

    original_datetime = casting_module.datetime.datetime

    class LegacyDateTime:
        @staticmethod
        def strptime(value, fmt):
            return original_datetime.strptime(value, fmt)

    monkeypatch.setattr(casting_module.datetime, 'datetime', LegacyDateTime)
    parsed = casting_module._stdlib_isoparse('2024-01-01T00:00:00Z')
    assert isinstance(parsed, original_datetime)
    assert parsed.tzinfo is not None


def test_cast_unsupported_target_raises(monkeypatch):
    registry = casting_module.StrategyRegistry()
    monkeypatch.setattr(casting_module, '_builtin_strategy_registry', registry)
    with pytest.raises(TypeError):
        casting_module.cast('x', int)
