"""Tests for feather frame IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.io.tabular.dependencies as dependencies_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.tabular.formats.feather import read_feather
from di_effect_data.io.tabular.formats.feather import write_feather
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_read_feather_uses_pandas() -> None:
    class FakePandas:
        @staticmethod
        def read_feather(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    result = read_feather("data.feather", pandas_module=FakePandas, columns=["x"])
    assert result == ("pandas", "data.feather", {"columns": ["x"]})


def test_read_feather_uses_polars() -> None:
    class FakePolars:
        @staticmethod
        def read_ipc(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_feather("data.feather", polars_module=FakePolars, memory_map=True)
    assert result == ("polars", "data.feather", {"memory_map": True})


def test_read_feather_falls_back_when_pandas_missing_reader() -> None:
    class FakePandas:
        read_feather = None

    class FakePolars:
        @staticmethod
        def read_ipc(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_feather(
        "data.feather",
        pandas_module=FakePandas,
        polars_module=FakePolars,
        memory_map=False,
    )
    assert result == ("polars", "data.feather", {"memory_map": False})


def test_read_feather_uses_optional_pandas(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePandas:
        @staticmethod
        def read_feather(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    result = read_feather("data.feather", columns=["x"])
    assert result == ("pandas", "data.feather", {"columns": ["x"]})


def test_read_feather_uses_optional_polars(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePolars:
        @staticmethod
        def read_ipc(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    result = read_feather("data.feather", memory_map=True)
    assert result == ("polars", "data.feather", {"memory_map": True})


def test_read_feather_falls_back_to_optional_arrow(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePandas:
        read_feather = None

    class FakePolars:
        read_ipc = None

    class FakeFeather:
        @staticmethod
        def read_table(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("arrow", path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    monkeypatch.setattr(
        dependencies_module, "_PYARROW", TestNamespace(require=lambda *_args, **_kwargs: FakeArrow)
    )
    result = read_feather("data.feather", pandas_module=FakePandas, polars_module=FakePolars)
    assert result == ("arrow", "data.feather", {})


def test_read_feather_optional_arrow_missing_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeArrow:
        feather = object()

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_PYARROW", TestNamespace(require=lambda *_args, **_kwargs: FakeArrow)
    )
    with pytest.raises(AttributeError):
        read_feather("data.feather")


def test_read_feather_falls_back_to_pyarrow() -> None:
    class FakeFeather:
        @staticmethod
        def read_table(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("arrow", path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    result = read_feather("data.feather", arrow_module=FakeArrow, memory_map=True)
    assert result == ("arrow", "data.feather", {"memory_map": True})


def test_write_feather_prefers_dataframe_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def to_feather(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_feather(frame, "out.feather", compression="lz4")
    assert result == "ok"
    assert frame.calls == [("out.feather", {"compression": "lz4"})]


def test_write_feather_prefers_polars_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def write_ipc(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_feather(frame, "out.feather", compression="lz4")
    assert result == "ok"
    assert frame.calls == [("out.feather", {"compression": "lz4"})]


def test_write_feather_uses_pyarrow_when_no_dataframe_method() -> None:
    class FakeFeather:
        @staticmethod
        def write_feather(
            table: object,
            path: str,
            **kwargs: object,
        ) -> tuple[str, object, str, dict[str, object]]:
            return ("arrow", table, path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    table = object()
    result = write_feather(table, "out.feather", arrow_module=FakeArrow, compression="zstd")
    assert result == ("arrow", table, "out.feather", {"compression": "zstd"})


def test_read_feather_requires_arrow_reader() -> None:
    class FakeArrow:
        feather = object()

    with pytest.raises(AttributeError):
        read_feather("data.feather", arrow_module=FakeArrow)


def test_read_feather_requires_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PANDAS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_POLARS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_PYARROW", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        read_feather("data.feather")


def test_write_feather_requires_arrow_writer() -> None:
    class FakeArrow:
        feather = object()

    with pytest.raises(AttributeError):
        write_feather(object(), "data.feather", arrow_module=FakeArrow)


def test_write_feather_requires_arrow(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PYARROW", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        write_feather(object(), "data.feather")
