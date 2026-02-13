"""Tests for compat attrs wrappers."""

import typing

import di_effect_compat.attrs as compat_attrs


def test_is_generic_subclass_detects_generic():
    T = typing.TypeVar('T')

    class Foo(typing.Generic[T]):
        pass

    class Bar:
        pass

    assert compat_attrs._is_generic_subclass(Foo) is True
    assert compat_attrs._is_generic_subclass(Bar) is False


def test_apply_slots_policy_respects_explicit_override():
    kwargs = {'slots': True}
    assert compat_attrs._apply_slots_policy(object, kwargs) is kwargs


def test_apply_slots_policy_disables_slots_for_generic_when_unsupported(monkeypatch):
    T = typing.TypeVar('T')

    class Foo(typing.Generic[T]):
        pass

    monkeypatch.setattr(compat_attrs, '_supports_generic_slots', lambda: False)
    updated = compat_attrs._apply_slots_policy(Foo, {})
    assert updated['slots'] is False


def test_wrap_attrs_factory_applies_policy_on_decorator(monkeypatch):
    T = typing.TypeVar('T')

    class Foo(typing.Generic[T]):
        pass

    calls = []

    def factory(cls, **kwargs):
        calls.append((cls, kwargs))
        return cls, kwargs

    monkeypatch.setattr(compat_attrs, '_supports_generic_slots', lambda: False)

    wrapped = compat_attrs._wrap_attrs_factory(factory)
    decorator = wrapped()
    result = decorator(Foo)
    assert result[1]['slots'] is False
    assert calls
