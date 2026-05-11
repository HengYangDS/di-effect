"""Tests for polars frame helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

import pytest

from di_effect_data.artifacts.data_asset import DataAsset
from di_effect_data.io.tabular.frames.polars import arrow_to_polars
from di_effect_data.io.tabular.frames.polars import asset_to_polars
from di_effect_data.io.tabular.frames.polars import create_polars_frame

# ============================================================================
# Tests
# ============================================================================


def test_create_polars_frame_uses_dataframe_class() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame({'x': [1]}, polars_module=FakePolars, orient='col')
    assert isinstance(frame, FakeFrame)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {'orient': 'col'}


def test_create_polars_frame_with_schema() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame({'x': [1]}, schema={'x': 'int'}, polars_module=FakePolars)
    assert isinstance(frame, FakeFrame)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {'schema': {'x': 'int'}}


def test_create_polars_frame_missing_factory() -> None:
    class FakePolars:
        DataFrame = None

    with pytest.raises(AttributeError):
        create_polars_frame({'x': [1]}, polars_module=FakePolars)


def test_create_polars_frame_without_schema() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame([1, 2, 3], polars_module=FakePolars)
    assert frame.data == [1, 2, 3]
    assert frame.kwargs == {}


def test_arrow_to_polars_success() -> None:
    class FakePolars:
        @staticmethod
        def from_arrow(table: object) -> Tuple[str, object]:
            return ('polars', table)

    assert arrow_to_polars('table', polars_module=FakePolars) == ('polars', 'table')


def test_arrow_to_polars_missing_converter() -> None:
    class FakePolars:
        from_arrow = None

    with pytest.raises(AttributeError):
        arrow_to_polars('table', polars_module=FakePolars)


def test_asset_to_polars_uses_asset_data() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    asset = DataAsset(name='asset', data={'x': [1]})
    frame = asset_to_polars(asset, polars_module=FakePolars)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {}


def test_asset_to_polars_accepts_raw_data() -> None:
    class FakeFrame:
        def __init__(self, data: object, **kwargs: object) -> None:
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = asset_to_polars([1, 2], polars_module=FakePolars)
    assert frame.data == [1, 2]
