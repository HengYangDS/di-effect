"""Tests for stdlib casting helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime
from decimal import Decimal
from typing import Dict
from typing import List
from typing import NoReturn
from typing import Sequence
from typing import Union

import pytest

import di_effect_stdlib.casting.converters as converters_module
import di_effect_stdlib.casting.strategies as strategies_module
from di_effect_core.constants import MAX_DELIMITER_LENGTH
from di_effect_core.result.outcomes import Failure
from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.casting.core import try_cast
from di_effect_stdlib.casting.strategies import CastStrategyBase
from di_effect_stdlib.casting.strategies import list_cast_strategies
from di_effect_stdlib.casting.strategies import reset_cast_strategies
from di_effect_stdlib.constants.limits import MAX_CAST_RECURSION_DEPTH
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_cast_validate_inputs() -> None:
    with pytest.raises(ValueError):
        cast('1,2', list, delim='x' * (MAX_DELIMITER_LENGTH + 1))
    with pytest.raises(RecursionError):
        cast(1, int, _depth=MAX_CAST_RECURSION_DEPTH + 1)


def test_cast_numeric_and_bool_paths() -> None:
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


def test_cast_bytes_and_collections() -> None:
    with pytest.raises(TypeError):
        cast(5, bytes)
    with pytest.raises(TypeError):
        cast(True, bytes)
    assert cast(None, dict) == {}
    assert cast('1|2|3', list, delim='|') == ['1', '2', '3']
    assert cast('{"a": 1}', dict) == {'a': 1}


def test_cast_dict_generic_respects_delimiter() -> None:
    data = {'items': '1|2'}
    result = cast(data, Dict[str, List[int]], delim='|')
    assert result == {'items': [1, 2]}


def test_cast_temporal_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    value = datetime.datetime(2020, 1, 1, 12, 0, 0)
    result = cast(value, datetime.date)
    assert isinstance(result, datetime.date)
    assert not isinstance(result, datetime.datetime)

    def fake_isoparse() -> object:
        return lambda _value: datetime.date(2020, 1, 1)

    monkeypatch.setattr(converters_module, '_get_isoparse', fake_isoparse)
    with pytest.raises(TypeError):
        cast('2020-01-01', datetime.datetime)

    date_value = cast('2020-01-02', datetime.date)
    assert isinstance(date_value, datetime.date)

    time_value = cast('01:02:03.4', datetime.time)
    assert isinstance(time_value, datetime.time)
    assert time_value.hour == 1
    assert time_value.minute == 2
    assert time_value.second == 3
    assert time_value.microsecond == 400000
    with pytest.raises(ValueError):
        cast('bad-time', datetime.time)


def test_stdlib_isoparse_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('not-a-date')
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('  ')


def test_stdlib_isoparse_handles_datetime_inputs() -> None:
    parsed = converters_module._stdlib_isoparse('2020-01-01T00:00:00Z')
    assert isinstance(parsed, datetime.datetime)
    assert parsed.tzinfo == datetime.timezone.utc
    parsed_no_tz = converters_module._stdlib_isoparse('2020-01-01T00:00:00')
    assert isinstance(parsed_no_tz, datetime.datetime)
    assert parsed_no_tz.tzinfo is None
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('bad')


def test_stdlib_isoparse_handles_date_inputs() -> None:
    assert isinstance(converters_module._stdlib_isoparse('2020-01-01T00:00:00'), datetime.datetime)
    assert isinstance(converters_module._stdlib_isoparse('2020-01-01'), datetime.date)
    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('bad')


def test_cast_union_and_generic_errors() -> None:
    assert cast(None, Union[int, None]) is None
    with pytest.raises(TypeError):
        cast('bad', Union[int, float])
    with pytest.raises(TypeError):
        cast('1', Sequence[int])


def test_custom_strategies_and_result_helpers() -> None:
    original = list_cast_strategies()
    try:
        reset_cast_strategies()

        class BoomStrategy(CastStrategyBase):
            def can_cast(self, value: object, target: object) -> NoReturn:
                raise RuntimeError('boom')

            def cast(self, value: object, target: object) -> str:
                return 'nope'

        class UpperStrategy(CastStrategyBase):
            def can_cast(self, value: object, target: type) -> bool:
                return target is str and value == 'upper'

            def cast(self, value: object, target: object) -> str:
                return 'UPPER'

        assert cast('upper', str) == 'UPPER'

        result = cast_result('bad', int)
        assert isinstance(result, Failure)
        assert try_cast('bad', int, default=5) == 5
    finally:
        reset_cast_strategies(original)


def test_split_iso_tz_variants() -> None:
    base, suffix = converters_module._split_iso_tz('2020-01-01T00:00:00+00:00')
    assert base == '2020-01-01T00:00:00'
    assert suffix == '+00:00'

    base, suffix = converters_module._split_iso_tz('2020-01-01T00:00:00+0000')
    assert base == '2020-01-01T00:00:00'
    assert suffix == '+0000'

    base, suffix = converters_module._split_iso_tz('2020-01-01T00:00:00')
    assert base == '2020-01-01T00:00:00'
    assert suffix is None


def test_normalize_tz_suffix_compact() -> None:
    assert converters_module._normalize_tz_suffix('+0130') == '+01:30'
    assert converters_module._normalize_tz_suffix('+01:30') == '+01:30'


def test_strptime_tz_suffix_variants_include_py36_compact_offset() -> None:
    assert converters_module._strptime_tz_suffix_variants('+01:30') == ('+01:30', '+0130')
    assert converters_module._strptime_tz_suffix_variants('+0130') == ('+0130',)


def test_parse_iso_with_format_date() -> None:
    parsed = converters_module._parse_iso_with_format('2020-01-01', '+00:00', '%Y-%m-%d')
    assert isinstance(parsed, datetime.date)


def test_parse_iso_manual_removes_tz_when_missing() -> None:
    parsed = converters_module._parse_iso_manual('2020-01-01T00:00:00')
    assert isinstance(parsed, datetime.datetime)
    assert parsed.tzinfo is None


def test_parse_iso_manual_compact_offset() -> None:
    parsed = converters_module._parse_iso_manual('2020-01-01T00:00:00+0130')
    assert isinstance(parsed, datetime.datetime)
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == datetime.timedelta(hours=1, minutes=30)


def test_get_isoparse_prefers_dateutil(monkeypatch: pytest.MonkeyPatch) -> None:
    converters_module._get_isoparse.cache_clear()
    monkeypatch.setattr(converters_module, 'optional_available', lambda _opt: True)

    class DummyParser:
        @staticmethod
        def isoparse(value: object) -> str:
            return f'parsed:{value}'

    monkeypatch.setattr(
        converters_module,
        '_DATEUTIL',
        TestNamespace(require=lambda _reason: DummyParser),
    )
    try:
        parser = converters_module._get_isoparse()
        assert parser('value') == 'parsed:value'
    finally:
        converters_module._get_isoparse.cache_clear()


def test_parse_bool_invalid() -> None:
    with pytest.raises(ValueError):
        converters_module._parse_bool('maybe')


def test_to_dict_iterable_pairs() -> None:
    payload = converters_module.to_dict_value([('alpha', 1), ('beta', 2)])
    assert payload == {'alpha': 1, 'beta': 2}


def test_to_dict_iterable_invalid_pairs() -> None:
    with pytest.raises(TypeError):
        converters_module.to_dict_value([1, 2])


def test_to_dict_string_variants() -> None:
    assert converters_module.to_dict_value('  ') == {}
    assert converters_module.to_dict_value('{"alpha": 1}') == {'alpha': 1}


def test_to_list_variants() -> None:
    assert converters_module.to_list_value('a|b', '|') == ['a', 'b']
    assert converters_module.to_list_value([1, 2], ',') == [1, 2]
    assert converters_module.to_list_value(5, ',') == [5]


def test_to_bytes_and_bytearray() -> None:
    assert converters_module._to_bytes('hi') == b'hi'
    assert converters_module._to_bytes(bytearray(b'hi')) == b'hi'
    assert converters_module._to_bytearray('hi') == bytearray(b'hi')


def test_to_datetime_numeric_with_tz() -> None:
    tz = datetime.timezone(datetime.timedelta(hours=2))
    parsed = converters_module._to_datetime(0, {'tz': tz})
    assert parsed.tzinfo == tz


def test_to_date_from_datetime_string(monkeypatch: pytest.MonkeyPatch) -> None:
    converters_module._get_isoparse.cache_clear()
    monkeypatch.setattr(
        converters_module,
        '_get_isoparse',
        lambda: lambda _value: datetime.datetime(2020, 1, 1, 0, 0, 0),
    )
    parsed = converters_module._to_date('2020-01-01')
    assert parsed == datetime.date(2020, 1, 1)


def test_try_identity_cast_rejects_special_cases() -> None:
    dt = datetime.datetime(2020, 1, 1, 0, 0, 0)
    success, _value = strategies_module._try_identity_cast(dt, datetime.date)
    assert success is False

    success, _value = strategies_module._try_identity_cast(True, int)
    assert success is False


def test_try_identity_cast_accepts_match() -> None:
    success, value = strategies_module._try_identity_cast('alpha', str)
    assert success is True
    assert value == 'alpha'


def test_cast_union_single_non_none() -> None:
    ctx = strategies_module.CastContext(
        value='1',
        target=int,
        origin=Union,
        args=(int, type(None)),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: 'casted',
    )
    assert strategies_module._cast_union(ctx) == 'casted'


def test_cast_union_accumulates_errors() -> None:
    def _raise(*_args: object) -> NoReturn:
        raise TypeError('bad')

    ctx = strategies_module.CastContext(
        value='x',
        target=object,
        origin=Union,
        args=(int, float),
        delim=',',
        depth=0,
        opts={},
        caster=_raise,
    )
    with pytest.raises(TypeError) as excinfo:
        strategies_module._cast_union(ctx)
    message = str(excinfo.value)
    assert 'Union' in message
    assert 'int: bad' in message
    assert 'float: bad' in message


def test_cast_tuple_generic_rejects_heterogeneous() -> None:
    ctx = strategies_module.CastContext(
        value='1,2',
        target=tuple,
        origin=tuple,
        args=(int, str),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: _value,
    )
    with pytest.raises(TypeError, match='Heterogeneous tuples'):
        strategies_module._cast_tuple_generic(ctx)


def test_cast_generic_unsupported() -> None:
    ctx = strategies_module.CastContext(
        value='x',
        target=object,
        origin=object,
        args=(),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: _value,
    )
    with pytest.raises(TypeError, match='Unsupported generic'):
        strategies_module._cast_generic(ctx)


def test_converter_strategy_uses_converter() -> None:
    ctx = strategies_module.CastContext(
        value='2',
        target=int,
        origin=None,
        args=(),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: _value,
    )
    result = strategies_module._ConverterStrategy().cast(ctx)
    assert result == 2


def test_fallback_strategy_wraps_value_error() -> None:
    ctx = strategies_module.CastContext(
        value='bad',
        target=int,
        origin=None,
        args=(),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: _value,
    )
    with pytest.raises(ValueError) as excinfo:
        strategies_module._FallbackStrategy().cast(ctx)
    assert 'int' in str(excinfo.value)


def test_ensure_builtin_strategies_idempotent() -> None:
    strategies_module.ensure_builtin_strategies()
    first_len = len(strategies_module.BUILTIN_STRATEGY_REGISTRY)
    strategies_module.ensure_builtin_strategies()
    assert len(strategies_module.BUILTIN_STRATEGY_REGISTRY) == first_len
