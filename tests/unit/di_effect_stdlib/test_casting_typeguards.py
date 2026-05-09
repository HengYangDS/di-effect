"""Tests for casting and typeguards utilities."""

# ============================================================================
# Imports
# ============================================================================

import datetime
from decimal import Decimal
from typing import Deque
from typing import Dict
from typing import List
from typing import NoReturn
from typing import Optional
from typing import Tuple
from typing import Union

import pytest

import di_effect_stdlib.casting.converters as converters_module
import di_effect_stdlib.casting.core as casting_module
import di_effect_stdlib.casting.strategies as strategies_module
import di_effect_stdlib.typeguards.collections as tg_collections
import di_effect_stdlib.typeguards.errors as tg_errors
import di_effect_stdlib.typeguards.numbers as tg_numbers
import di_effect_stdlib.typeguards.typing as tg_typing
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.constants.limits import MAX_CAST_RECURSION_DEPTH

# ============================================================================
# Tests
# ============================================================================


def test_cast_basic_types() -> None:
    assert casting_module.cast('123', int) == 123
    assert casting_module.cast('1.5', float) == 1.5
    assert casting_module.cast('true', bool) is True
    assert casting_module.cast('a,b', list) == ['a', 'b']
    assert casting_module.cast('{"a": 1}', dict) == {'a': 1}


def test_cast_result_and_try_cast() -> None:
    result = casting_module.cast_result('123', int)
    assert result.is_success()
    assert result.value == 123

    failure = casting_module.cast_result('bad', int)
    assert failure.is_failure()

    assert casting_module.try_cast('bad', int, default=7) == 7
    assert casting_module.try_cast('8', int, default=7) == 8


def test_cast_generics_and_union() -> None:
    assert casting_module.cast('1,2,3', List[int]) == [1, 2, 3]
    assert casting_module.cast('{"a": 1}', Dict[str, int]) == {'a': 1}
    assert casting_module.cast('1,2', Tuple[int, ...]) == (1, 2)

    assert casting_module.cast(None, Optional[int]) is None
    assert casting_module.cast('123', Union[int, str]) == 123

    with pytest.raises(TypeError):
        casting_module.cast('abc', Union[int, float])
    with pytest.raises(TypeError):
        casting_module.cast('1,2', Tuple[int, str])


def test_cast_temporal_and_bytes() -> None:
    dt = casting_module.cast('2024-01-01T10:00:00Z', datetime.datetime)
    assert isinstance(dt, datetime.datetime)
    assert casting_module.cast('hello', bytes) == b'hello'
    assert casting_module.cast(bytearray(b'hi'), bytes) == b'hi'
    assert casting_module.cast('hi', bytearray) == bytearray(b'hi')

    date_value = casting_module.cast('2024-01-02', datetime.date)
    assert isinstance(date_value, datetime.date)

    time_value = casting_module.cast('12:30:15', datetime.time)
    assert isinstance(time_value, datetime.time)


def test_cast_temporal_fallback_without_dateutil(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingDateutil:
        available = False

    converters_module._get_isoparse.cache_clear()
    monkeypatch.setattr(converters_module, '_DATEUTIL', MissingDateutil())
    parser = converters_module._get_isoparse()
    dt = parser('2024-01-01T10:00:00Z')
    assert isinstance(dt, datetime.datetime)
    converters_module._get_isoparse.cache_clear()


def test_cast_temporal_prefers_dateutil_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    class DateutilModule:
        @staticmethod
        def isoparse(value: object) -> str:
            return f'parsed:{value}'

    class AvailableDateutil:
        available = True

        def require(self, _feature: object = '') -> object:
            return DateutilModule

    converters_module._get_isoparse.cache_clear()
    monkeypatch.setattr(converters_module, '_DATEUTIL', AvailableDateutil())
    parser = converters_module._get_isoparse()
    assert parser('2024-01-01') == 'parsed:2024-01-01'
    converters_module._get_isoparse.cache_clear()


def test_cast_custom_strategy_auto_register() -> None:
    class Dummy:
        def __init__(self, value: str) -> None:
            self.value = value

    original = strategies_module.list_cast_strategies()

    class DummyStrategy(strategies_module.CastStrategyBase):
        def can_cast(self, value: object, target: object) -> object:
            return target is Dummy and isinstance(value, str)

        def cast(self, value: object, target: object) -> object:
            return Dummy(value)

    try:
        result = casting_module.cast('ok', Dummy)
        assert isinstance(result, Dummy)
        assert result.value == 'ok'
    finally:
        strategies_module.reset_cast_strategies(original)


def test_typeguards_helpers() -> None:
    assert tg_numbers.is_true_int(1) is True
    assert tg_numbers.is_true_int(True) is False
    assert tg_numbers.is_true_float(1.0) is True
    assert tg_numbers.is_true_float(False) is False


def test_cast_additional_branches() -> None:
    assert casting_module.cast(1, bool) is True
    assert casting_module.cast(0.0, bool) is False

    with pytest.raises(ValueError):
        casting_module.cast(2, bool)

    assert casting_module.cast({'a': '1'}, dict) == {'a': '1'}
    assert casting_module.cast({'a': '1'}, Dict[str, str]) == {'a': '1'}

    assert casting_module.cast('1|2|3', set, delim='|') == {'1', '2', '3'}
    assert casting_module.cast('1|2', frozenset, delim='|') == frozenset(['1', '2'])

    assert (
        casting_module.cast(1234567890, datetime.datetime, tz=datetime.timezone.utc).tzinfo
        is not None
    )

    with pytest.raises(TypeError):
        casting_module.cast(5, bytes)


def test_typeguards_more_helpers() -> None:
    assert tg_numbers.is_valid_bool_int(1) is True
    assert tg_numbers.is_valid_bool_float(0.0) is True
    assert tg_typing.has_type_args((int,)) is True

    err = tg_errors.make_cast_type_error([], 'int')
    assert isinstance(err, TypeError)
    err_val = tg_errors.make_cast_value_error('x', 'int', 'bad')
    assert isinstance(err_val, ValueError)
    err_val_default = tg_errors.make_cast_value_error('x', 'int')
    assert isinstance(err_val_default, ValueError)
    err_union = tg_errors.make_union_cast_error('x', ['int: bad'])
    assert isinstance(err_union, TypeError)


def test_cast_edge_cases_basic() -> None:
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

    ok, result = strategies_module._try_identity_cast(
        datetime.datetime(2024, 1, 1),
        datetime.date,
    )
    assert ok is False
    assert isinstance(result, datetime.datetime)

    assert casting_module.cast('5', Optional[int]) == 5
    assert casting_module.cast('1,2', Tuple) == ('1', '2')

    with pytest.raises(TypeError):
        casting_module.cast('1,2', Deque[int])


def test_cast_edge_cases_custom_and_strategies() -> None:
    class Custom:
        def __init__(self, value: str) -> None:
            self.value = value

    assert casting_module.cast('ok', Custom).value == 'ok'

    class Exploding:
        def __init__(self, _value: str) -> None:
            raise ValueError('boom')

    with pytest.raises(ValueError):
        casting_module.cast('x', Exploding)

    original = strategies_module.list_cast_strategies()

    class BadStrategy:
        def can_cast(self, value: object, target: object) -> NoReturn:
            raise RuntimeError('nope')

        def cast(self, value: object, target: object) -> object:
            return value

    strategies_module.register_cast_strategy(BadStrategy())
    try:
        assert casting_module.cast('1', int) == 1
    finally:
        strategies_module.reset_cast_strategies(original)

    class AbstractStrategy(strategies_module.CastStrategyBase, register=False):
        def can_cast(self, value: object, target: object) -> bool:
            return False

        def cast(self, value: object, target: object) -> object:
            return value

    assert isinstance(AbstractStrategy(), strategies_module.CastStrategyBase)


def test_cast_edge_cases_internal_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    assert converters_module._to_bool(True) is True
    with pytest.raises(ValueError):
        converters_module._to_bool(2.5)
    with pytest.raises(TypeError):
        converters_module._to_bool([])

    assert converters_module._to_int(5) == 5
    assert converters_module._to_int(1.2) == 1
    assert converters_module._to_float(1.5) == 1.5
    assert converters_module._to_float(2) == 2.0
    assert converters_module._to_decimal(Decimal('1.0')) == Decimal('1.0')
    assert converters_module._to_decimal(1.5) == Decimal('1.5')
    assert converters_module._to_decimal('2.0') == Decimal('2.0')
    assert converters_module._to_decimal(2) == Decimal('2')

    assert (
        converters_module._to_datetime(
            datetime.datetime(2024, 1, 1),
            {},
        ).year
        == 2024
    )

    with pytest.raises(TypeError):
        converters_module._to_datetime([], {})

    def fake_isoparse(_value: object) -> object:
        return datetime.date(2024, 1, 2)

    monkeypatch.setattr(converters_module, '_get_isoparse', lambda: fake_isoparse)
    with pytest.raises(TypeError):
        converters_module._to_datetime('2024-01-02', {})

    assert converters_module._to_date(datetime.date(2024, 1, 3)) == datetime.date(2024, 1, 3)
    assert converters_module._to_date(datetime.datetime(2024, 1, 4, 1, 2, 3)) == datetime.date(
        2024, 1, 4
    )
    assert converters_module._to_date('2024-01-05') == datetime.date(2024, 1, 2)

    assert converters_module._to_time(datetime.datetime(2024, 1, 6, 4, 5, 6)).second == 6
    assert converters_module._to_time(datetime.time(7, 8, 9)).minute == 8
    with pytest.raises(TypeError):
        converters_module._to_time(5)

    assert converters_module.to_dict_value(' ') == {}
    assert converters_module.to_dict_value('{"a": 1}') == {'a': 1}
    assert converters_module.to_dict_value([('a', 1), ('b', 2)]) == {'a': 1, 'b': 2}
    assert converters_module.to_dict_value([]) == {}
    with pytest.raises(TypeError):
        converters_module.to_dict_value(['a', 'b'])
    with pytest.raises(TypeError):
        converters_module.to_dict_value(5)

    assert converters_module.to_list_value((1, 2), ',') == [1, 2]
    assert converters_module.to_list_value(5, ',') == [5]
    assert converters_module._to_bytes(b'x') == b'x'
    with pytest.raises(TypeError):
        converters_module._to_bytes(5)
    assert converters_module._to_bytearray(bytearray(b'x')) == bytearray(b'x')


def test_cast_edge_cases_generic_helpers() -> None:
    ok, result = strategies_module._try_identity_cast('x', List[int])
    assert ok is False
    assert result == 'x'

    def _context(value: object, target: object, origin: object, args: object) -> object:
        return strategies_module.CastContext(
            value=value,
            target=target,
            origin=origin,
            args=args,
            delim=',',
            depth=0,
            opts={},
            caster=lambda item, item_target, delim, depth, opts: casting_module.cast(
                item,
                item_target,
                delim=delim,
                _depth=depth + 1,
                **opts,
            ),
        )

    assert strategies_module._cast_list_generic(_context('1,2', list, list, (int,))) == [1, 2]
    assert strategies_module._cast_list_generic(_context('1,2', list, list, ())) == ['1', '2']
    assert strategies_module._cast_dict_generic(_context('{"a": 1}', dict, dict, ())) == {'a': 1}
    assert strategies_module._cast_tuple_generic(_context('1,2', tuple, tuple, ())) == ('1', '2')
    assert strategies_module._cast_set_generic(_context('1,2', set, set, ())) == {'1', '2'}
    assert strategies_module._cast_frozenset_generic(
        _context('1,2', frozenset, frozenset, ())
    ) == frozenset(['1', '2'])
    assert strategies_module._cast_set_generic(_context('1,2', set, set, (int,))) == {1, 2}
    assert strategies_module._cast_frozenset_generic(
        _context('1,2', frozenset, frozenset, (int,))
    ) == frozenset([1, 2])


def test_cast_additional_coverage_paths() -> None:
    assert casting_module.cast('1,2', tuple) == ('1', '2')
    assert converters_module._to_tuple('a,b', ',') == ('a', 'b')
    assert converters_module._to_bytes([65, 66]) == b'AB'
    with pytest.raises(TypeError):
        converters_module._to_date(5)

    original = strategies_module.list_cast_strategies()

    class NoMatchStrategy:
        def can_cast(self, value: object, target: object) -> bool:
            return False

        def cast(self, value: object, target: object) -> object:
            return value

    strategies_module.register_cast_strategy(NoMatchStrategy())
    try:
        assert casting_module.cast('7', int) == 7
    finally:
        strategies_module.reset_cast_strategies(original)


def test_typeguards_more_branches() -> None:
    assert tg_collections.is_iterable_not_string(['x']) is True
    assert tg_numbers.has_fractional_part(1) is False
    assert tg_numbers.has_fractional_part(1.5) is True


def test_stdlib_isoparse_fallback_and_normalize() -> None:
    assert converters_module._normalize_iso('2024-01-01T00:00:00Z') == '2024-01-01T00:00:00+00:00'

    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('  ')

    with pytest.raises(ValueError):
        converters_module._stdlib_isoparse('bad-value')
    parsed = converters_module._stdlib_isoparse('2024-01-01T00:00:00Z')
    assert isinstance(parsed, datetime.datetime)
    assert parsed.tzinfo is not None


def test_cast_unsupported_target_raises() -> None:
    registry = StrategyRegistry()
    original_registry = strategies_module.BUILTIN_STRATEGY_REGISTRY
    original_ensure = strategies_module.ensure_builtin_strategies
    strategies_module.BUILTIN_STRATEGY_REGISTRY = registry
    strategies_module.ensure_builtin_strategies = lambda: None
    try:
        with pytest.raises(TypeError):
            casting_module.cast('x', int)
    finally:
        strategies_module.BUILTIN_STRATEGY_REGISTRY = original_registry
        strategies_module.ensure_builtin_strategies = original_ensure


def test_iso_helpers_compact_timezone_paths() -> None:
    base, suffix = converters_module._split_iso_tz('2024-01-01T01:02:03+02:30')
    assert base == '2024-01-01T01:02:03'
    assert suffix == '+02:30'

    base, suffix = converters_module._split_iso_tz('2024-01-01T01:02:03-0230')
    assert base == '2024-01-01T01:02:03'
    assert suffix == '-0230'
    assert converters_module._normalize_tz_suffix(suffix) == '-02:30'


def test_parse_iso_with_format_date() -> None:
    parsed = converters_module._parse_iso_with_format('2024-01-02', '+00:00', '%Y-%m-%d')
    assert isinstance(parsed, datetime.date)


def test_parse_iso_manual_strips_timezone_for_naive() -> None:
    parsed = converters_module._parse_iso_manual('2024-01-02T03:04:05')
    assert isinstance(parsed, datetime.datetime)
    assert parsed.tzinfo is None


def test_cast_union_collects_errors() -> None:
    def _caster(
        _value: object, _target: object, _delim: object, _depth: object, _opts: object
    ) -> NoReturn:
        raise TypeError('boom')

    ctx = strategies_module.CastContext(
        value='x',
        target=object,
        origin=Union,
        args=(int, float),
        delim=',',
        depth=0,
        opts={},
        caster=_caster,
    )

    with pytest.raises(TypeError) as excinfo:
        strategies_module._cast_union(ctx)
    message = str(excinfo.value)
    assert 'Errors:' in message
    assert 'int' in message
    assert 'float' in message


def test_cast_union_single_non_none_uses_caster() -> None:
    def _caster(
        value: object, target: object, _delim: object, _depth: object, _opts: object
    ) -> object:
        return value, target

    ctx = strategies_module.CastContext(
        value='1',
        target=object,
        origin=Union,
        args=(int, type(None)),
        delim=',',
        depth=0,
        opts={},
        caster=_caster,
    )

    result = strategies_module._cast_union(ctx)
    assert result == ('1', int)
