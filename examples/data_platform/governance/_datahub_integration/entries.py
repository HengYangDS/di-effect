"""Catalog entry builders for the DataHub integration example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from examples.data_platform.governance._datahub_integration.constants import DATASETS

# ============================================================================
# Public API
# ============================================================================


def build_catalog_entries() -> list[CatalogEntry]:
    """Build catalog entries."""
    entries = []
    for item in DATASETS:
        entries.append(
            CatalogEntry(
                asset=DataAssetRef(
                    name=item['name'],
                    owner=item['owner'],
                    tags=item['tags'],
                    metadata=item['metadata'],
                ),
                description=item['description'],
                schema=item['schema'],
                metadata=item['governance'],
            )
        )
    return entries
