"""Tests for di_effect_governance.catalog.core."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import Catalog
from di_effect_governance.catalog.core import CatalogEntry

# ============================================================================
# Tests
# ============================================================================


def test_catalog_entry_schema_type_guard() -> None:
    asset = DataAssetRef(name="asset")
    with pytest.raises(TypeError):
        CatalogEntry(asset=asset, schema=["bad"])


def test_catalog_entry_metadata_type_guard() -> None:
    asset = DataAssetRef(name="asset")
    with pytest.raises(TypeError):
        CatalogEntry(asset=asset, metadata=["bad"])


def test_catalog_register_and_get() -> None:
    catalog = Catalog()
    asset = DataAssetRef(name="asset", version="v1")
    entry = CatalogEntry(asset=asset, description="desc")
    catalog.register(entry)
    assert catalog.get("asset:v1") is entry
    assert catalog.list_entries() == (entry,)
