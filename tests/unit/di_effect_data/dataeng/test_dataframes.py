"""Tests for di_effect_data.dataeng.dataframes."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.dataeng.assets import DataAsset
from di_effect_data.dataeng.dataframes import asset_to_arrow_table
from di_effect_data.dataeng.dataframes import asset_to_polars

# ============================================================================
# Tests
# ============================================================================


def test_asset_to_polars_uses_asset_data():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    asset = DataAsset(name='asset', data={'x': [1]})
    frame = asset_to_polars(asset, polars_module=FakePolars)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {}


def test_asset_to_polars_accepts_raw_data():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = asset_to_polars([1, 2], polars_module=FakePolars)
    assert frame.data == [1, 2]


def test_asset_to_arrow_table_success():
    class FakeTable:
        @staticmethod
        def from_pydict(data):
            return ('table', data)

    class FakeArrow:
        Table = FakeTable

    asset = DataAsset(name='asset', data={'x': [1]})
    table = asset_to_arrow_table(asset, arrow_module=FakeArrow)
    assert table == ('table', {'x': [1]})


def test_asset_to_arrow_table_requires_mapping():
    asset = DataAsset(name='asset', data=[1, 2, 3])
    with pytest.raises(TypeError):
        asset_to_arrow_table(asset)
