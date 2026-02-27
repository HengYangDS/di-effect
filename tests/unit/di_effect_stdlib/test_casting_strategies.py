"""Tests for stdlib casting strategies."""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import Union

import pytest

from di_effect_stdlib.casting import strategies

# ============================================================================
# Tests
# ============================================================================


def test_try_identity_cast_rejects_special_cases():
    dt = datetime.datetime(2020, 1, 1, 0, 0, 0)
    success, _value = strategies._try_identity_cast(dt, datetime.date)
    assert success is False

    success, _value = strategies._try_identity_cast(True, int)
    assert success is False


def test_try_identity_cast_accepts_match():
    success, value = strategies._try_identity_cast('alpha', str)
    assert success is True
    assert value == 'alpha'


def test_cast_union_single_non_none():
    ctx = strategies.CastContext(
        value='1',
        target=int,
        origin=Union,
        args=(int, type(None)),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: 'casted',
    )
    assert strategies._cast_union(ctx) == 'casted'


def test_cast_union_accumulates_errors():
    def _raise(*_args):
        raise TypeError('bad')

    ctx = strategies.CastContext(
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
        strategies._cast_union(ctx)
    message = str(excinfo.value)
    assert 'Union' in message
    assert 'int: bad' in message
    assert 'float: bad' in message


def test_cast_tuple_generic_rejects_heterogeneous():
    ctx = strategies.CastContext(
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
        strategies._cast_tuple_generic(ctx)


def test_cast_generic_unsupported():
    ctx = strategies.CastContext(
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
        strategies._cast_generic(ctx)


def test_converter_strategy_uses_converter():
    ctx = strategies.CastContext(
        value='2',
        target=int,
        origin=None,
        args=(),
        delim=',',
        depth=0,
        opts={},
        caster=lambda _value, _target, *_args: _value,
    )
    result = strategies._ConverterStrategy().cast(ctx)
    assert result == 2


def test_fallback_strategy_wraps_value_error():
    ctx = strategies.CastContext(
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
        strategies._FallbackStrategy().cast(ctx)
    assert 'int' in str(excinfo.value)


def test_ensure_builtin_strategies_idempotent():
    strategies._ensure_builtin_strategies()
    first_len = len(strategies._builtin_strategy_registry)
    strategies._ensure_builtin_strategies()
    assert len(strategies._builtin_strategy_registry) == first_len
    assert strategies._BUILTIN_STRATEGIES_READY is True
