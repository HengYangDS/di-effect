"""Tests for di_effect_data.artifacts.data_asset."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.artifacts.data_asset import DataAsset

# ============================================================================
# Tests
# ============================================================================


def test_data_asset_normalizes_and_copies_metadata() -> None:
    metadata = {"source": "unit"}
    asset = DataAsset(
        name=" asset ", data=1, metadata=metadata, owner=" owner ", description=" desc "
    )
    assert asset.name == "asset"
    assert asset.owner == "owner"
    assert asset.description == "desc"
    assert asset.metadata == {"source": "unit"}
    assert asset.metadata is not metadata


def test_data_asset_metadata_type_guard() -> None:
    with pytest.raises(TypeError):
        DataAsset(name="asset", data=1, metadata=["bad"])


def test_data_asset_with_metadata() -> None:
    asset = DataAsset(name="asset", data=1, metadata={"a": 1})
    updated = asset.with_metadata(b=2)
    assert updated.metadata == {"a": 1, "b": 2}
