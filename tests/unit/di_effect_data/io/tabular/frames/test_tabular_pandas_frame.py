"""Tests for pandas frame helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.io.tabular.dependencies as dependencies_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.tabular.frames.pandas import create_pandas_frame
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_create_pandas_frame_uses_dataframe_class() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePandas:
        DataFrame = FakeFrame

    frame = create_pandas_frame({"x": [1]}, pandas_module=FakePandas, copy=False)
    assert isinstance(frame, FakeFrame)
    assert frame.data == {"x": [1]}
    assert frame.kwargs == {"copy": False}


def test_create_pandas_frame_requires_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> object:
        raise DependencyError("missing")

    monkeypatch.setattr(dependencies_module, "_PANDAS", TestNamespace(require=_raise))
    with pytest.raises(DependencyError):
        create_pandas_frame({"x": [1]})


def test_create_pandas_frame_requires_dataframe_class() -> None:
    class FakePandas:
        DataFrame = None

    with pytest.raises(AttributeError):
        create_pandas_frame({"x": [1]}, pandas_module=FakePandas)
