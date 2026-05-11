"""Tests for Arrow table helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

import pytest

from di_effect_data.artifacts.data_asset import DataAsset
from di_effect_data.io.tabular.frames.arrow import asset_to_arrow_table
from di_effect_data.io.tabular.frames.arrow import create_arrow_table
from di_effect_data.io.tabular.frames.arrow import polars_to_arrow

# ============================================================================
# Tests
# ============================================================================


def test_polars_to_arrow_success() -> None:
    class FakeFrame:
        def to_arrow(self) -> Tuple[str, int]:
            return ('arrow', 1)

    assert polars_to_arrow(FakeFrame()) == ('arrow', 1)


def test_polars_to_arrow_missing_method() -> None:
    class FakeFrame:
        pass

    with pytest.raises(AttributeError):
        polars_to_arrow(FakeFrame())


def test_create_arrow_table_success() -> None:
    class FakeTable:
        @staticmethod
        def from_pydict(data: Dict[str, List[int]]) -> Tuple[str, Dict[str, List[int]]]:
            return ('table', data)

    class FakeArrow:
        Table = FakeTable

    table = create_arrow_table({'x': [1]}, arrow_module=FakeArrow)
    assert table == ('table', {'x': [1]})


def test_create_arrow_table_missing_factory() -> None:
    class FakeArrow:
        Table = None

    with pytest.raises(AttributeError):
        create_arrow_table({'x': [1]}, arrow_module=FakeArrow)


def test_asset_to_arrow_table_success() -> None:
    class FakeTable:
        @staticmethod
        def from_pydict(data: Dict[str, List[int]]) -> Tuple[str, Dict[str, List[int]]]:
            return ('table', data)

    class FakeArrow:
        Table = FakeTable

    asset = DataAsset(name='asset', data={'x': [1]})
    table = asset_to_arrow_table(asset, arrow_module=FakeArrow)
    assert table == ('table', {'x': [1]})


def test_asset_to_arrow_table_requires_mapping() -> None:
    asset = DataAsset(name='asset', data=[1, 2, 3])
    with pytest.raises(TypeError):
        asset_to_arrow_table(asset)
