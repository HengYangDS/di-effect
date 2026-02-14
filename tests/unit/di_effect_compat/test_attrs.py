"""Tests for attrs compatibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import typing

import di_effect_compat.attrs as attrs_module

# ============================================================================
# Tests
# ============================================================================


def test_is_generic_subclass_handles_non_type_generic(monkeypatch):
    monkeypatch.setattr(typing, 'Generic', 123)
    assert attrs_module._is_generic_subclass(str) is False


def test_is_generic_subclass_handles_subclasscheck_typeerror(monkeypatch):
    class GenericSentinelMeta(type):
        def __subclasscheck__(cls, subclass):
            raise TypeError('boom')

    class GenericSentinel(metaclass=GenericSentinelMeta):
        pass

    class Sample:
        pass

    monkeypatch.setattr(typing, 'Generic', GenericSentinel)
    assert attrs_module._is_generic_subclass(Sample) is False


def test_define_decorator_path():
    decorator = attrs_module.define()

    @decorator
    class Config:
        value: int = attrs_module.field(default=0)

    assert attrs_module.has(Config)
