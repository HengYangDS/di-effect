"""Tests for the OpenMetadata attribute projection."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.catalog.openmetadata import OPENMETADATA_TIER_TAGS
from di_effect_governance.catalog.openmetadata import build_openmetadata_table_request


def test_attributes_cross_to_openmetadata_but_rules_do_not() -> None:
    entry = CatalogEntry(
        asset=DataAssetRef(
            name="bars",
            owner="team:data-platform",
            tags=("internal", "cn"),
        ),
        description="curated bars",
        schema={"fields": [{"name": "close", "type": "double"}]},
        metadata={"tier": "gold", "domain": "market-data"},
    )
    request = build_openmetadata_table_request(
        entry, schema_fqn="lake_core.curated", owners=[{"id": "o-1", "type": "team"}]
    )
    assert request["owners"] == [{"id": "o-1", "type": "team"}]
    assert request["domains"] == ["market-data"]
    tag_fqns = [tag["tagFQN"] for tag in request["tags"]]  # type: ignore[index]
    assert tag_fqns == ["internal", "cn", OPENMETADATA_TIER_TAGS["gold"]]
    for forbidden in ("rules", "policy", "conditions", "obligations", "Rules", "Obligations"):
        with pytest.raises(ValueError, match="not rules"):
            build_openmetadata_table_request(
                CatalogEntry(
                    asset=DataAssetRef(name="bars"),
                    metadata={forbidden: {"read": "all"}},
                ),
                schema_fqn="lake_core.curated",
            )
