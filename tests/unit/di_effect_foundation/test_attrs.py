"""Tests for attrs foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import inspect
import typing

import pytest

import di_effect_foundation.runtime.attrs as foundation_attrs
from di_effect_core.types import T
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_is_generic_subclass_handles_non_class() -> None:
    assert foundation_attrs._is_generic_subclass(object()) is False


def test_is_generic_subclass_handles_non_type_generic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(typing, 'Generic', 123)
    assert foundation_attrs._is_generic_subclass(str) is False


def test_is_generic_subclass_handles_subclasscheck_typeerror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class GenericSentinelMeta(type):
        def __subclasscheck__(cls, subclass: object) -> bool:
            raise TypeError('boom')

    class GenericSentinel(metaclass=GenericSentinelMeta):
        pass

    class Sample:
        pass

    monkeypatch.setattr(typing, 'Generic', GenericSentinel)
    assert foundation_attrs._is_generic_subclass(Sample) is False


def test_apply_slots_policy_respects_explicit_slots() -> None:
    options = {'slots': True, 'repr': False}
    result = foundation_attrs._apply_slots_policy(str, options)
    assert result is options


def test_slots_policy_disables_generic_when_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(foundation_attrs, '_supports_generic_slots', lambda: False)

    @foundation_attrs.define
    class GenericDefine(typing.Generic[T]):
        value: int = 1

    @foundation_attrs.frozen
    class GenericFrozen(typing.Generic[T]):
        value: int = 2

    @foundation_attrs.mutable
    class GenericMutable(typing.Generic[T]):
        value: int = 3

    assert '__slots__' not in GenericDefine.__dict__
    assert '__slots__' not in GenericFrozen.__dict__
    assert '__slots__' not in GenericMutable.__dict__


def test_slots_policy_keeps_slots_for_non_generic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(foundation_attrs, '_supports_generic_slots', lambda: False)

    @foundation_attrs.define
    class PlainDefine:
        value: int = 1

    @foundation_attrs.frozen
    class PlainFrozen:
        value: int = 2

    @foundation_attrs.mutable
    class PlainMutable:
        value: int = 3

    assert '__slots__' in PlainDefine.__dict__
    assert '__slots__' in PlainFrozen.__dict__
    assert '__slots__' in PlainMutable.__dict__


def test_attrs_class_decorators_use_static_field_specifiers() -> None:
    source = inspect.getsource(foundation_attrs)
    decorator_lines = [line.strip() for line in source.splitlines() if line.strip().startswith('@')]

    assert (
        decorator_lines.count('@typing_extensions.dataclass_transform(field_specifiers=(field,))')
        == 3
    )
    assert (
        '@typing_extensions.dataclass_transform(field_descriptors=(field,))' not in decorator_lines
    )


def test_dataclass_transform_accepts_field_specifiers() -> None:
    decorator = foundation_attrs.typing_extensions.dataclass_transform(
        field_specifiers=(foundation_attrs.field,),
    )

    assert callable(decorator)


def test_supports_generic_slots_false_on_typeerror(monkeypatch: pytest.MonkeyPatch) -> None:
    foundation_attrs._supports_generic_slots.cache_clear()

    def _fail(*args: object, **kwargs: object) -> typing.NoReturn:
        raise TypeError('unsupported')

    monkeypatch.setattr(foundation_attrs, '_attrs', TestNamespace(define=_fail))
    assert foundation_attrs._supports_generic_slots() is False
    foundation_attrs._supports_generic_slots.cache_clear()


def test_supports_generic_slots_true(monkeypatch: pytest.MonkeyPatch) -> None:
    foundation_attrs._supports_generic_slots.cache_clear()

    def _define(*_args: object, **_kwargs: object) -> object:
        def decorator(cls: object) -> object:
            return cls

        return decorator

    monkeypatch.setattr(foundation_attrs, '_attrs', TestNamespace(define=_define))
    assert foundation_attrs._supports_generic_slots() is True
    foundation_attrs._supports_generic_slots.cache_clear()


def test_wrap_attrs_factory_passes_through_non_class() -> None:
    calls: dict[str, object] = {}

    def factory(*args: object, **kwargs: object) -> str:
        calls['args'] = args
        calls['kwargs'] = kwargs
        return 'ok'

    wrapper = foundation_attrs._wrap_attrs_factory(factory)
    assert wrapper('value', flag=True) == 'ok'
    assert calls['args'] == ('value',)
    assert calls['kwargs'] == {'flag': True}


def test_define_decorator_path() -> None:
    decorator = foundation_attrs.define()

    @decorator
    class Config:
        value: int = foundation_attrs.field(default=0)

    assert foundation_attrs.has(Config)
