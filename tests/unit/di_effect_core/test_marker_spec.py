"""Tests for marker spec parsing."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.kinds import KIND_CONFIG
from di_effect_core.markers.kinds import KIND_INJECT
from di_effect_core.markers.kinds import KIND_MISSING
from di_effect_core.markers.kinds import KIND_PARAM
from di_effect_core.markers.kinds import KIND_UNMARKED
from di_effect_core.markers.kinds import KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_parse_param_annotation_missing_and_unmarked() -> None:
    assert parse_param_annotation("missing", None).kind == KIND_MISSING
    assert parse_param_annotation("value", int).kind == KIND_UNMARKED


def test_parse_param_annotation_param_and_inject() -> None:
    spec = parse_param_annotation("count", Param[int])
    assert spec.kind == KIND_PARAM
    assert spec.target is int

    spec = parse_param_annotation("dep", Inject[Foo])
    assert spec.kind == KIND_INJECT
    assert spec.target is Foo


def test_parse_param_annotation_value_and_config() -> None:
    spec = parse_param_annotation("limit", Value[int])
    assert spec.kind == KIND_VALUE
    assert spec.target == NameKey("limit")

    spec = parse_param_annotation("region", ConfigKey[str])
    assert spec.kind == KIND_CONFIG
    assert spec.target == NameKey("config.region")


def test_parse_param_annotation_lazy_inject() -> None:
    spec = parse_param_annotation("dep", Lazy[Inject[Foo]])
    assert spec.kind == KIND_INJECT
    assert spec.target is Foo
    assert spec.lazy is True


def test_parse_param_annotation_unhashable() -> None:
    spec = parse_param_annotation("list", [])
    assert spec.kind == KIND_UNMARKED


def test_parse_param_annotation_unknown_marker_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    import di_effect_core.markers.spec as spec_module

    sentinel = object()
    monkeypatch.setattr(spec_module, "_marker_origin", lambda _value: sentinel)
    spec = spec_module.parse_param_annotation("list", [])
    assert spec.kind == KIND_UNMARKED
