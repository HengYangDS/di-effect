"""Tests for di_effect_data.dataframe.frames."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.dataframe.frames import arrow_to_polars
from di_effect_data.dataframe.frames import create_arrow_table
from di_effect_data.dataframe.frames import create_polars_frame
from di_effect_data.dataframe.frames import polars_to_arrow

# ============================================================================
# Tests
# ============================================================================


def test_create_polars_frame_with_schema():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame({'x': [1]}, schema={'x': 'int'}, polars_module=FakePolars)
    assert isinstance(frame, FakeFrame)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {'schema': {'x': 'int'}}


def test_create_polars_frame_missing_factory():
    class FakePolars:
        DataFrame = None

    with pytest.raises(AttributeError):
        create_polars_frame({'x': [1]}, polars_module=FakePolars)


def test_create_polars_frame_without_schema():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame([1, 2, 3], polars_module=FakePolars)
    assert frame.data == [1, 2, 3]
    assert frame.kwargs == {}


def test_polars_to_arrow_success():
    class FakeFrame:
        def to_arrow(self):
            return ('arrow', 1)

    assert polars_to_arrow(FakeFrame()) == ('arrow', 1)


def test_polars_to_arrow_missing_method():
    class FakeFrame:
        pass

    with pytest.raises(AttributeError):
        polars_to_arrow(FakeFrame())


def test_arrow_to_polars_success():
    class FakePolars:
        @staticmethod
        def from_arrow(table):
            return ('polars', table)

    assert arrow_to_polars('table', polars_module=FakePolars) == ('polars', 'table')


def test_arrow_to_polars_missing_converter():
    class FakePolars:
        from_arrow = None

    with pytest.raises(AttributeError):
        arrow_to_polars('table', polars_module=FakePolars)


def test_create_arrow_table_success():
    class FakeTable:
        @staticmethod
        def from_pydict(data):
            return ('table', data)

    class FakeArrow:
        Table = FakeTable

    table = create_arrow_table({'x': [1]}, arrow_module=FakeArrow)
    assert table == ('table', {'x': [1]})


def test_create_arrow_table_missing_factory():
    class FakeArrow:
        Table = None

    with pytest.raises(AttributeError):
        create_arrow_table({'x': [1]}, arrow_module=FakeArrow)
