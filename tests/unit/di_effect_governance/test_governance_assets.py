"""Tests for di_effect_governance.catalog.assets."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.catalog.assets import DataAssetRef

# ============================================================================
# Tests
# ============================================================================


def test_data_asset_ref_normalization() -> None:
    asset = DataAssetRef(name=' asset ', version=' v1 ', owner=' owner ', tags=(' a ', 'b'))
    assert asset.name == 'asset'
    assert asset.version == 'v1'
    assert asset.owner == 'owner'
    assert asset.tags == ('a', 'b')
    assert asset.key == 'asset:v1'


def test_data_asset_ref_metadata_type_guard() -> None:
    with pytest.raises(TypeError):
        DataAssetRef(name='asset', metadata=['bad'])


def test_data_asset_ref_key_without_version() -> None:
    asset = DataAssetRef(name='asset')
    assert asset.key == 'asset'
