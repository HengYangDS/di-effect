"""Tests for di_effect_adapters.storage.filesystem."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

import pytest

import di_effect_adapters.storage.filesystem as fsspec_module
from di_effect_core.exceptions.resolution.optional import DependencyError

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: bool, module: object | None = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = "") -> object:
        if not self.available:
            raise RuntimeError("missing dependency")
        return self._module


class DummyFsspec:
    def __init__(self) -> None:
        self.calls = []

    def filesystem(self, protocol: str, **kwargs: object) -> object:
        self.calls.append(("filesystem", protocol, kwargs))
        return {"fs": protocol}

    def open(self, path: str, mode: str = "rb", **kwargs: object) -> object:
        self.calls.append(("open", path, mode, kwargs))
        return {"file": path, "mode": mode}

    def open_files(self, paths: Sequence[str], mode: str = "rb", **kwargs: object) -> object:
        self.calls.append(("open_files", list(paths), mode, kwargs))
        return {"files": list(paths), "mode": mode}


# ============================================================================
# Tests
# ============================================================================


def test_fsspec_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = DummyFsspec()
    monkeypatch.setattr(fsspec_module, "_FSSPEC", FakeOptional(True, dummy))
    fs = fsspec_module.filesystem_for("s3", storage_options={"a": 1}, token="t")
    assert fs["fs"] == "s3"
    file_obj = fsspec_module.open_file("s3://bucket/key", mode="wb")
    assert file_obj["mode"] == "wb"
    files_obj = fsspec_module.open_files(["a", "b"])
    assert files_obj["files"] == ["a", "b"]
    assert dummy.calls[0] == ("filesystem", "s3", {"a": 1, "token": "t"})


def test_given_module_is_used_without_the_probe() -> None:
    dummy = DummyFsspec()
    assert fsspec_module.open_file("memory://x", fsspec_module=dummy) == {
        "file": "memory://x",
        "mode": "rb",
    }


def test_open_files_requires_paths() -> None:
    with pytest.raises(ValueError):
        fsspec_module.open_files([])


def test_missing_fsspec_names_the_adapters_module(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Missing:
        def require(self, feature: str = "") -> object:
            raise DependencyError("fsspec is not installed", package="fsspec", feature=feature)

    monkeypatch.setattr(fsspec_module, "_FSSPEC", _Missing())
    with pytest.raises(DependencyError) as caught:
        fsspec_module.filesystem_for("memory")
    assert caught.value.context.to_dict()["feature"] == "di_effect_adapters.storage.filesystem"
