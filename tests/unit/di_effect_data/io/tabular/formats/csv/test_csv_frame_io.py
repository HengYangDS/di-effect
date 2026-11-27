"""Tests for DataFrame-oriented CSV IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.io.tabular.dependencies as dependencies_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.tabular.formats.csv.frame import read_csv
from di_effect_data.io.tabular.formats.csv.frame import write_csv
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_read_csv_uses_pandas() -> None:
    class FakePandas:
        @staticmethod
        def read_csv(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    result = read_csv("data.csv", pandas_module=FakePandas, sep="|")
    assert result == ("pandas", "data.csv", {"sep": "|"})


def test_read_csv_uses_polars() -> None:
    class FakePolars:
        @staticmethod
        def read_csv(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_csv("data.csv", polars_module=FakePolars, ignore_errors=True)
    assert result == ("polars", "data.csv", {"ignore_errors": True})


def test_read_csv_falls_back_when_pandas_missing_reader() -> None:
    class FakePandas:
        read_csv = None

    class FakePolars:
        @staticmethod
        def read_csv(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    result = read_csv(
        "data.csv",
        pandas_module=FakePandas,
        polars_module=FakePolars,
        has_header=False,
    )
    assert result == ("polars", "data.csv", {"has_header": False})


def test_read_csv_raises_when_modules_missing_readers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePandas:
        read_csv = None

    class FakePolars:
        read_csv = None

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    with pytest.raises(DependencyError):
        read_csv("data.csv", pandas_module=FakePandas, polars_module=FakePolars)


def test_read_csv_uses_optional_pandas(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePandas:
        @staticmethod
        def read_csv(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("pandas", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    result = read_csv("data.csv", sep=",")
    assert result == ("pandas", "data.csv", {"sep": ","})


def test_read_csv_uses_optional_polars(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePolars:
        @staticmethod
        def read_csv(path: str, **kwargs: object) -> tuple[str, str, dict[str, object]]:
            return ("polars", path, kwargs)

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    result = read_csv("data.csv", ignore_errors=True)
    assert result == ("polars", "data.csv", {"ignore_errors": True})


def test_write_csv_prefers_dataframe_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def to_csv(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_csv(frame, "out.csv", index=False)
    assert result == "ok"
    assert frame.calls == [("out.csv", {"index": False})]


def test_write_csv_prefers_polars_method() -> None:
    class FakeFrame:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def write_csv(self, path: str, **kwargs: object) -> str:
            self.calls.append((path, dict(kwargs)))
            return "ok"

    frame = FakeFrame()
    result = write_csv(frame, "out.csv", separator=";")
    assert result == "ok"
    assert frame.calls == [("out.csv", {"separator": ";"})]


def test_write_csv_builds_pandas_frame_when_needed() -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

        def to_csv(self, path: str, **kwargs: object) -> tuple[str, object, str, dict[str, object]]:
            return ("pandas", self.data, path, kwargs)

    class FakePandas:
        DataFrame = FakeFrame

    result = write_csv({"x": [1]}, "out.csv", pandas_module=FakePandas, index=False)
    assert result == ("pandas", {"x": [1]}, "out.csv", {"index": False})


def test_write_csv_builds_polars_frame_when_needed() -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

        def write_csv(
            self,
            path: str,
            **kwargs: object,
        ) -> tuple[str, object, str, dict[str, object]]:
            return ("polars", self.data, path, kwargs)

    class FakePolars:
        DataFrame = FakeFrame

    result = write_csv({"x": [1]}, "out.csv", polars_module=FakePolars, separator=";")
    assert result == ("polars", {"x": [1]}, "out.csv", {"separator": ";"})


def test_write_csv_uses_optional_pandas(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

        def to_csv(self, path: str, **kwargs: object) -> tuple[str, object, str, dict[str, object]]:
            return ("pandas", self.data, path, kwargs)

    class FakePandas:
        DataFrame = FakeFrame

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    result = write_csv({"x": [1]}, "out.csv", index=True)
    assert result == ("pandas", {"x": [1]}, "out.csv", {"index": True})


def test_write_csv_uses_optional_polars(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

        def write_csv(
            self,
            path: str,
            **kwargs: object,
        ) -> tuple[str, object, str, dict[str, object]]:
            return ("polars", self.data, path, kwargs)

    class FakePolars:
        DataFrame = FakeFrame

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    result = write_csv({"x": [1]}, "out.csv", separator=";")
    assert result == ("polars", {"x": [1]}, "out.csv", {"separator": ";"})


def test_write_csv_optional_pandas_requires_dataframe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePandas:
        DataFrame = None

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv")


def test_write_csv_optional_pandas_requires_writer(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

    class FakePandas:
        DataFrame = FakeFrame

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: FakePandas)
    )
    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv")


def test_write_csv_optional_polars_requires_dataframe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePolars:
        DataFrame = None

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv")


def test_write_csv_optional_polars_requires_writer(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

    class FakePolars:
        DataFrame = FakeFrame

    monkeypatch.setattr(
        dependencies_module, "_PANDAS", TestNamespace(require=lambda *_args, **_kwargs: None)
    )
    monkeypatch.setattr(
        dependencies_module, "_POLARS", TestNamespace(require=lambda *_args, **_kwargs: FakePolars)
    )
    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv")


def test_read_csv_requires_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PANDAS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_POLARS", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        read_csv("data.csv")


def test_write_csv_requires_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PANDAS", TestNamespace(require=_raise))
    monkeypatch.setattr(dependencies_module, "_POLARS", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        write_csv({"x": [1]}, "out.csv")


def test_write_csv_requires_pandas_frame_class() -> None:
    class FakePandas:
        DataFrame = None

    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv", pandas_module=FakePandas)


def test_write_csv_requires_polars_frame_class() -> None:
    class FakePolars:
        DataFrame = None

    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv", polars_module=FakePolars)


def test_write_csv_requires_pandas_writer() -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

    class FakePandas:
        DataFrame = FakeFrame

    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv", pandas_module=FakePandas)


def test_write_csv_requires_polars_writer() -> None:
    class FakeFrame:
        def __init__(self, data: object) -> None:
            self.data = data

    class FakePolars:
        DataFrame = FakeFrame

    with pytest.raises(AttributeError):
        write_csv({"x": [1]}, "out.csv", polars_module=FakePolars)
