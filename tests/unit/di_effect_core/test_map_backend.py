"""Tests for MapBackend selection and semantics."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib.util
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from typing import assert_type

import pytest

import di_effect_core.runtime.maps.backend as map_backend_module
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.runtime.maps.backend import map_backend_info
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _BaseMap:
    def __init__(self, data: Mapping[object, object] | None = None) -> None:
        self.data = dict(data or {})

    def _clone(self, data: Mapping[object, object]) -> object:
        return type(self)(data)

    def get(self, key: object, default: object = None) -> object:
        return self.data.get(key, default)

    def set(self, key: object, value: object) -> object:
        data = dict(self.data)
        data[key] = value
        return self._clone(data)

    def update(self, values: Mapping[object, object]) -> object:
        data = dict(self.data)
        data.update(values)
        return self._clone(data)

    def items(self) -> object:
        return list(self.data.items())

    def __contains__(self, key: object) -> bool:
        return key in self.data

    def __getitem__(self, key: object) -> object:
        return self.data[key]

    def __iter__(self) -> object:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)


class _FakeImmutablesMap(_BaseMap):
    def delete(self, key: object) -> object:
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


class _DeleteOnlyMap(_BaseMap):
    def delete(self, key: object) -> object:
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


class _RemoveOnlyMap(_BaseMap):
    def remove(self, key: object) -> object:
        data = dict(self.data)
        data.pop(key, None)
        return self._clone(data)


def _force_import_error(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Return force import error."""
    original_import = builtins.__import__

    def _import(
        module_name: str,
        globals: Mapping[str, object] | None = None,
        locals: Mapping[str, object] | None = None,
        fromlist: Sequence[str] = (),
        level: int = 0,
    ) -> object:
        if module_name == name:
            message = f"missing {name}"
            raise ImportError(message)
        return original_import(module_name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _import)


# ============================================================================
# Tests
# ============================================================================


def test_map_backend_semantics() -> None:
    backend = map_backend()
    assert backend.get("missing") is None
    with pytest.raises(KeyError):
        _ = backend["missing"]

    updated = backend.set("a", 1)
    assert backend.get("a") is None
    assert updated.get("a") == 1
    assert updated["a"] == 1
    assert "a" in updated
    assert len(updated) == 1
    assert dict(updated.items()) == {"a": 1}

    assert set(iter(updated)) == {"a"}
    assert updated.to_dict() == {"a": 1}

    removed = updated.delete("a")
    assert "a" not in removed

    with pytest.raises(KeyError):
        removed.delete("missing")


def test_map_backend_accepts_backend_values() -> None:
    backend = map_backend({"a": 1})
    assert isinstance(backend, Mapping)
    assert map_backend(backend) is backend

    updated = backend.update(map_backend({"b": 2}))
    assert updated.get("a") == 1
    assert updated.get("b") == 2


def test_map_backend_is_map_backend_requires_mapping() -> None:
    assert map_backend_module._is_map_backend(object()) is False


@pytest.mark.parametrize("fallback", ["fallback"])
def test_map_backend_get_with_default(fallback: str) -> None:
    backend = map_backend_module._MapBackend[str, int]({"a": 1})
    mapping: Mapping[str, int] = backend
    assert_type(backend.get("missing"), int | None)
    assert_type(backend.get("missing", None), int | None)
    assert_type(backend.get("missing", 0), int)
    assert_type(backend.get("missing", fallback), int | str)
    assert_type(backend.get(object(), fallback), int | str)
    assert backend.get("missing", None) is None
    assert backend.get("missing", 0) == 0
    assert backend.get("missing", "fallback") == "fallback"
    assert mapping.get("a") == 1
    assert mapping.get("missing", None) is None
    assert mapping.get(object(), "fallback") == "fallback"


def test_map_backend_delete_requires_backend_api() -> None:
    backend = map_backend_module._MapBackend({"a": 1})
    with pytest.raises(TypeError):
        backend.delete("a")


def test_map_backend_delete_rejects_discard_only() -> None:
    class DiscardOnly:
        def discard(self, key: object) -> object:
            return self

        def get(self, key: object, default: object = None) -> object:
            return default

        def set(self, key: object, value: object) -> object:
            return self

        def update(self, values: object) -> object:
            return self

        def items(self) -> object:
            return []

        def __contains__(self, key: object) -> bool:
            return False

        def __getitem__(self, key: object) -> None:
            raise KeyError(key)

        def __iter__(self) -> object:
            return iter(())

        def __len__(self) -> int:
            return 0

    backend = map_backend_module._MapBackend(DiscardOnly())
    with pytest.raises(TypeError):
        backend.delete("missing")


def test_map_backend_delete_uses_delete_or_remove() -> None:
    backend = map_backend_module._MapBackend(_DeleteOnlyMap({"a": 1}))
    removed = backend.delete("a")
    assert removed.get("a") is None
    assert list(iter(removed)) == []

    backend = map_backend_module._MapBackend(_RemoveOnlyMap({"b": 2}))
    removed = backend.delete("b")
    assert removed.get("b") is None

    updated = backend.update({"c": 3})
    assert updated.get("c") == 3


def test_map_backend_delete_requires_present_key() -> None:
    backend = map_backend_module._MapBackend(_DeleteOnlyMap({"a": 1}))
    backend.delete("a")
    with pytest.raises(KeyError):
        backend.delete("missing")

    backend = map_backend_module._MapBackend(_RemoveOnlyMap({"b": 2}))
    backend.delete("b")
    with pytest.raises(KeyError):
        backend.delete("missing")


def test_map_backend_explicit_pyrsistent() -> None:
    backend = map_backend(mode="pyrsistent")
    assert backend.set("k", "v").get("k") == "v"


def test_map_backend_explicit_immutables(monkeypatch: pytest.MonkeyPatch) -> None:
    if importlib.util.find_spec("immutables") is None:
        fake_module = TestNamespace(Map=_FakeImmutablesMap, __version__="1.0")
        monkeypatch.setitem(sys.modules, "immutables", fake_module)
    backend = map_backend(mode="immutables")
    assert backend.set("k", "v").get("k") == "v"


def test_map_backend_explicit_immutables_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _force_import_error(monkeypatch, "immutables")
    monkeypatch.delitem(sys.modules, "immutables", raising=False)
    map_backend_module._select_backend.cache_clear()
    with pytest.raises(ImportError, match="immutables"):
        map_backend(mode="immutables")


def test_map_backend_public_surface_is_closed() -> None:
    names = sorted(vars(map_backend_module))

    assert names == [
        "Callable",
        "MapBackend",
        "MapBackendFactory",
        "MapBackendSelection",
        "MappingABC",
        "Protocol",
        "TYPE_CHECKING",
        "TypingItemsView",
        "TypingIterator",
        "TypingKeysView",
        "TypingMapping",
        "TypingValuesView",
        "_IMMUTABLES_EXCEPTIONS",
        "_MapBackend",
        "__builtins__",
        "__cached__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "_build_backend_info",
        "_empty_persistent_map",
        "_immutables_factory",
        "_is_map_backend",
        "_load_immutables",
        "_load_pyrsistent",
        "_pyrsistent_factory",
        "_select_backend",
        "annotations",
        "attrs",
        "cast",
        "functools",
        "map_backend",
        "map_backend_info",
        "map_backend_info_for",
        "overload",
        "select_map_backend",
    ]


def test_map_backend_invalid_mode_raises() -> None:
    with pytest.raises(ValueError, match="auto, immutables, or pyrsistent"):
        map_backend(mode="nope")


def test_select_backend_immutables_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = TestNamespace(Map=_FakeImmutablesMap, __version__="1.0")
    monkeypatch.setitem(sys.modules, "immutables", fake_module)

    factory, info = map_backend_module._select_backend("immutables")
    backend = factory({"x": 1})
    assert backend.get("x") == 1
    assert info["selected"] == "immutables"


def test_map_backend_info() -> None:
    info = map_backend_info()
    assert info.get("selected") in ("immutables", "pyrsistent")
    assert info.get("mode") in ("auto", "immutables", "pyrsistent")


def test_map_backend_info_mode_override() -> None:
    info = map_backend_info(mode="pyrsistent")
    assert info.get("selected") == "pyrsistent"


def test_map_backend_info_selection_override() -> None:
    selection = map_backend_module.select_map_backend("pyrsistent")
    info = map_backend_info(selection=selection)
    assert info["selected"] == "pyrsistent"


def test_map_backend_auto_falls_back_when_immutables_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _force_import_error(monkeypatch, "immutables")
    map_backend_module._select_backend.cache_clear()
    backend = map_backend(mode="auto")
    assert backend.set("k", "v").get("k") == "v"
    assert map_backend_info(mode="auto")["selected"] == "pyrsistent"


def test_map_backend_import_without_pyrsistent_typing(monkeypatch: pytest.MonkeyPatch) -> None:
    _force_import_error(monkeypatch, "pyrsistent.typing")
    spec = importlib.util.spec_from_file_location("map_backend_alt", map_backend_module.__file__)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert module.map_backend(mode="pyrsistent").set("k", "v").get("k") == "v"
