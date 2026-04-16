"""Tests for attrs compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import types
import typing

import di_effect_compat.attrs as compat_attrs

# ============================================================================
# Helpers
# ============================================================================


def _reset_generic_slots_cache() -> None:
    """Reset generic slots cache."""
    compat_attrs._supports_generic_slots.cache_clear()


# ============================================================================
# Tests
# ============================================================================


def test_is_generic_subclass_handles_non_class():
    assert compat_attrs._is_generic_subclass(object()) is False


def test_is_generic_subclass_handles_non_type_generic(monkeypatch):
    monkeypatch.setattr(typing, 'Generic', 123)
    assert compat_attrs._is_generic_subclass(str) is False


def test_is_generic_subclass_handles_subclasscheck_typeerror(monkeypatch):
    class GenericSentinelMeta(type):
        def __subclasscheck__(cls, subclass):
            raise TypeError('boom')

    class GenericSentinel(metaclass=GenericSentinelMeta):
        pass

    class Sample:
        pass

    monkeypatch.setattr(typing, 'Generic', GenericSentinel)
    assert compat_attrs._is_generic_subclass(Sample) is False


def test_apply_slots_policy_respects_explicit_slots():
    options = {'slots': True, 'repr': False}
    result = compat_attrs._apply_slots_policy(str, options)
    assert result is options


def test_slots_policy_disables_generic_when_unsupported(monkeypatch):
    monkeypatch.setattr(compat_attrs, '_supports_generic_slots', lambda: False)
    T = typing.TypeVar('T')

    @compat_attrs.define
    class GenericDefine(typing.Generic[T]):
        value: int = 1

    @compat_attrs.frozen
    class GenericFrozen(typing.Generic[T]):
        value: int = 2

    @compat_attrs.mutable
    class GenericMutable(typing.Generic[T]):
        value: int = 3

    assert '__slots__' not in GenericDefine.__dict__
    assert '__slots__' not in GenericFrozen.__dict__
    assert '__slots__' not in GenericMutable.__dict__


def test_slots_policy_keeps_slots_for_non_generic(monkeypatch):
    monkeypatch.setattr(compat_attrs, '_supports_generic_slots', lambda: False)

    @compat_attrs.define
    class PlainDefine:
        value: int = 1

    @compat_attrs.frozen
    class PlainFrozen:
        value: int = 2

    @compat_attrs.mutable
    class PlainMutable:
        value: int = 3

    assert '__slots__' in PlainDefine.__dict__
    assert '__slots__' in PlainFrozen.__dict__
    assert '__slots__' in PlainMutable.__dict__


def test_supports_generic_slots_false_on_typeerror(monkeypatch):
    _reset_generic_slots_cache()

    def _fail(*args, **kwargs):
        raise TypeError('unsupported')

    monkeypatch.setattr(compat_attrs, '_attrs', types.SimpleNamespace(define=_fail))
    assert compat_attrs._supports_generic_slots() is False
    _reset_generic_slots_cache()


def test_supports_generic_slots_true(monkeypatch):
    _reset_generic_slots_cache()

    def _define(*_args, **_kwargs):
        def decorator(cls):
            return cls

        return decorator

    monkeypatch.setattr(compat_attrs, '_attrs', types.SimpleNamespace(define=_define))
    assert compat_attrs._supports_generic_slots() is True
    _reset_generic_slots_cache()


def test_wrap_attrs_factory_passes_through_non_class():
    calls = {}

    def factory(*args, **kwargs):
        calls['args'] = args
        calls['kwargs'] = kwargs
        return 'ok'

    wrapper = compat_attrs._wrap_attrs_factory(factory)
    assert wrapper('value', flag=True) == 'ok'
    assert calls['args'] == ('value',)
    assert calls['kwargs'] == {'flag': True}


def test_build_attrs_dataclass_transform_falls_back_without_field_specifiers(monkeypatch):
    calls = []

    def _fake_dataclass_transform(**kwargs):
        calls.append(kwargs)
        if 'field_specifiers' in kwargs:
            raise TypeError('unsupported')

        def _decorate(function):
            return function

        return _decorate

    monkeypatch.setattr(compat_attrs, '_dataclass_transform', _fake_dataclass_transform)

    decorator = compat_attrs._build_attrs_dataclass_transform()

    def _sample():
        return None

    assert decorator(_sample) is _sample
    assert calls == [{'field_specifiers': (compat_attrs.field,)}, {}]


def test_define_decorator_path():
    decorator = compat_attrs.define()

    @decorator
    class Config:
        value: int = compat_attrs.field(default=0)

    assert compat_attrs.has(Config)
