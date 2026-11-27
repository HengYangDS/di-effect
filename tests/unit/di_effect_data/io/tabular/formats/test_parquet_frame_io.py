"""Tests for parquet frame IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.io.tabular.dependencies as dependencies_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.tabular.formats.parquet import read_parquet
from di_effect_data.io.tabular.formats.parquet import write_parquet
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_read_parquet_uses_pandas() -> None:
    class FakePandas:
        @staticmethod
        def read_parquet(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    result = read_parquet("data.parquet", pandas_module=FakePandas, engine="auto")
    assert result == ("pandas", "data.parquet", {"engine": "auto"})


def test_read_parquet_uses_polars() -> None:
    class FakePolars:
        @staticmethod
        def read_parquet(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_parquet("data.parquet", polars_module=FakePolars, use_statistics=True)
    assert result == ("polars", "data.parquet", {"use_statistics": True})


def test_read_parquet_falls_back_when_pandas_missing_reader() -> None:
    class FakePandas:
        read_parquet = None

    class FakePolars:
        @staticmethod
        def read_parquet(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_parquet(
        "data.parquet",
        pandas_module=FakePandas,
        polars_module=FakePolars,
        use_statistics=False,
    )
    assert result == ("polars", "data.parquet", {"use_statistics": False})


def test_read_parquet_uses_optional_pandas(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePandas:
        @staticmethod
        def read_parquet(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    result = read_parquet("data.parquet", engine="auto")
    assert result == ("pandas", "data.parquet", {"engine": "auto"})


def test_read_parquet_uses_optional_polars(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePolars:
        @staticmethod
        def read_parquet(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    result = read_parquet("data.parquet", use_statistics=True)
    assert result == ("polars", "data.parquet", {"use_statistics": True})


def test_read_parquet_falls_back_to_optional_arrow(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePandas:
        read_parquet = None

    class FakePolars:
        read_parquet = None

    class FakeParquet:
        @staticmethod
        def read_table(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("arrow", path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    monkeypatch.setattr(
        dependencies_module, "_PYARROW", TestNamespace(require=lambda *_args, **_kwargs: FakeArrow)
    )
    result = read_parquet("data.parquet", pandas_module=FakePandas, polars_module=FakePolars)
    assert result == ("arrow", "data.parquet", {})


def test_read_parquet_optional_arrow_missing_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeArrow:
        parquet = object()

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
        read_parquet("data.parquet")


def test_read_parquet_falls_back_to_pyarrow() -> None:
    class FakeParquet:
        @staticmethod
        def read_table(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("arrow", path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    result = read_parquet("data.parquet", arrow_module=FakeArrow, memory_map=True)
    assert result == ("arrow", "data.parquet", {"memory_map": True})


def test_write_parquet_prefers_dataframe_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def to_parquet(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_parquet(frame, "out.parquet", compression="zstd")
    assert result == "ok"
    assert frame.calls == [("out.parquet", {"compression": "zstd"})]


def test_write_parquet_prefers_polars_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def write_parquet(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_parquet(frame, "out.parquet", compression="zstd")
    assert result == "ok"
    assert frame.calls == [("out.parquet", {"compression": "zstd"})]


def test_write_parquet_uses_pyarrow_when_no_dataframe_method() -> None:
    class FakeParquet:
        @staticmethod
        def write_table(
            table: object,
            path: str,
            **kwargs: object,
        ) -> tuple[str, object, str, dict[str, object]]:
            return ("arrow", table, path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    table = object()
    result = write_parquet(table, "out.parquet", arrow_module=FakeArrow, flavor="spark")
    assert result == ("arrow", table, "out.parquet", {"flavor": "spark"})


def test_read_parquet_requires_arrow_reader() -> None:
    class FakeArrow:
        parquet = object()

    with pytest.raises(AttributeError):
        read_parquet("data.parquet", arrow_module=FakeArrow)


def test_read_parquet_requires_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PANDAS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_POLARS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_PYARROW", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        read_parquet("data.parquet")


def test_write_parquet_requires_arrow_writer() -> None:
    class FakeArrow:
        parquet = object()

    with pytest.raises(AttributeError):
        write_parquet(object(), "data.parquet", arrow_module=FakeArrow)


def test_write_parquet_requires_arrow(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PYARROW", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        write_parquet(object(), "data.parquet")
