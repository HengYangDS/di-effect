"""Tests for di_effect_governance.catalog.openmetadata."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.catalog.openmetadata import build_openmetadata_table_payload
from di_effect_governance.catalog.openmetadata import emit_openmetadata_table
from di_effect_governance.catalog.openmetadata import openmetadata_table_fqn
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def build_entry() -> object:
    asset = DataAssetRef(
        name="bars",
        owner="quant-data",
        tags=("ohlcv",),
        metadata={"asset_class": "equity"},
    )
    return CatalogEntry(
        asset=asset,
        description="Daily OHLCV bars",
        schema={"fields": [{"name": "trade_date"}]},
        metadata={"retention": "10y"},
    )


# ============================================================================
# Tests
# ============================================================================


def test_openmetadata_table_fqn() -> None:
    assert openmetadata_table_fqn("warehouse", "market", "daily", "bars") == (
        "warehouse.market.daily.bars"
    )


def test_build_openmetadata_table_payload_merges_metadata() -> None:
    payload = build_openmetadata_table_payload(
        build_entry(),
        service="warehouse",
        database="market",
        schema_name="daily",
        custom_properties={"tier": "gold"},
    )

    assert payload["fullyQualifiedName"] == "warehouse.market.daily.bars"
    assert payload["name"] == "bars"
    assert payload["tags"] == ["ohlcv"]
    assert payload["schema"] == {"fields": [{"name": "trade_date"}]}
    assert payload["extension"] == {
        "retention": "10y",
        "asset_class": "equity",
        "tier": "gold",
    }


def test_emit_openmetadata_table_with_client() -> None:
    calls = []

    class FakeClient:
        def create_or_update(self, payload: object) -> None:
            calls.append(payload)

    payload = emit_openmetadata_table(
        build_entry(),
        service="warehouse",
        database="market",
        client=FakeClient(),
    )

    assert calls == [payload]


def test_emit_openmetadata_table_with_client_factory() -> None:
    calls = []

    class FakeClient:
        def emit(self, payload: object) -> None:
            calls.append(payload)

    payload = emit_openmetadata_table(
        build_entry(),
        service="warehouse",
        database="market",
        client_factory=FakeClient,
    )

    assert calls == [payload]


def test_emit_openmetadata_table_with_module() -> None:
    calls = []

    class FakeOpenMetadata:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def create_or_update_by_name(self, entity: object = None) -> None:
            calls.append(entity)

    module = TestNamespace(OpenMetadata=FakeOpenMetadata)
    payload = emit_openmetadata_table(
        build_entry(),
        service="warehouse",
        database="market",
        openmetadata_module=module,
        host_port="http://openmetadata",
    )

    assert calls == [payload]


def test_emit_openmetadata_table_requires_emit_method() -> None:
    with pytest.raises(AttributeError, match="OpenMetadata emit method not callable"):
        emit_openmetadata_table(
            build_entry(),
            service="warehouse",
            database="market",
            client=object(),
        )
