"""Tests for dependency key helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.description import key_metadata
from di_effect_core.keys.identity import key_canonical
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.identity import key_kind
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.keys.normalize import name_key_from_path
from di_effect_core.keys.normalize import normalize_path

# ============================================================================
# Private Helpers
# ============================================================================


class _Dep:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_name_key_normalizes_and_defaults_display() -> None:
    key = NameKey("  service.core  ")
    assert key.canonical == "service.core"
    assert key.display == "service.core"
    assert key.name == "service.core"
    assert str(key) == "service.core"


def test_name_key_rejects_invalid_values() -> None:
    with pytest.raises(TypeError):
        NameKey(123)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        NameKey("   ")


def test_normalize_path_trims_and_validates() -> None:
    assert normalize_path([" service ", "", "core"]) == "service.core"
    with pytest.raises(TypeError):
        normalize_path([1])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        normalize_path(["", " "])


def test_ensure_dep_key_accepts_only_known_types() -> None:
    key = TypeKey(_Dep)
    assert ensure_dep_key(key) is key
    with pytest.raises(TypeError):
        ensure_dep_key("bad")  # type: ignore[arg-type]


def test_key_helpers_and_metadata() -> None:
    type_key = TypeKey(_Dep)
    name_key = NameKey("service.core", display="svc")

    assert key_kind(type_key) == "type"
    assert key_kind(name_key) == "name"
    assert key_canonical(name_key) == "service.core"
    assert key_display(name_key) == "svc"
    assert key_display(NameKey("service.core")) == "service.core"
    assert key_id(type_key).startswith("type:")

    meta = key_metadata(type_key)
    assert meta["kind"] == "type"
    assert meta["module"] == _Dep.__module__
    assert meta["qualname"] == _Dep.__qualname__

    meta_name = key_metadata(name_key)
    assert meta_name["display"] == "svc"


def test_key_helpers_reject_invalid_key_type() -> None:
    bad: DepKey = "bad"  # type: ignore[assignment]
    with pytest.raises(TypeError):
        key_kind(bad)
    with pytest.raises(TypeError):
        key_canonical(bad)
    with pytest.raises(TypeError):
        key_display(bad)
    with pytest.raises(TypeError):
        key_metadata(bad)


def test_name_key_from_path_builds_canonical() -> None:
    key = name_key_from_path([" service ", "core"])
    assert key.canonical == "service.core"
