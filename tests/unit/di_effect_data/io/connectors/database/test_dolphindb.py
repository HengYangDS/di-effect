"""Tests for DolphinDB IO connectors."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.connectors.database.dolphindb.source import read_dolphindb_source
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_PLUGIN_NAME
from di_effect_data.metadata.keys.database import DDB_TABLE_OPTIONS
from di_effect_data.metadata.keys.database import DDB_TABLE_PARTITION
from di_effect_data.metadata.keys.database import DDB_TABLE_TYPE
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Test Data
# ============================================================================

DDB_RESOURCE_URI = "res://di-effect/examples/ddb/examples/orders/derive-orders@v1"

# ============================================================================
# Private Helpers
# ============================================================================


class _StubDdbClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []
        self.data: list[object] = []

    def run_script(self, script_path: str, params: object, *, data: object = None) -> object:
        self.calls.append((script_path, dict(params)))
        self.data.append(data)
        return {"ok": True}


class _NoResultClient:
    def run_script(self, _script_path: str, _params: object, *, data: object = None) -> None:
        return None


# ============================================================================
# Tests
# ============================================================================


def test_read_dolphindb_source_merges_table_intent() -> None:
    client = _StubDdbClient()
    metadata = {
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: "ddb",
        DDB_TARGET_TABLE: "orders",
        DDB_DATABASE: "dfs://warehouse",
        DDB_TABLE_TYPE: "tsdb",
        DDB_TABLE_PARTITION: {"type": "hash", "columns": ["symbol"], "buckets": 8},
        DDB_TABLE_OPTIONS: {"compression": "lz4"},
        DDB_PLUGIN_NAME: "textdb",
        DDB_PARAMS: {"limit": 10},
    }
    result = read_dolphindb_source(metadata, client=client)
    assert result == {"ok": True}
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == DDB_RESOURCE_URI
    assert params["limit"] == 10
    assert params[DDB_TARGET_TABLE] == "orders"
    assert params[DDB_TABLE_TYPE] == "tsdb"
    assert params[DDB_TABLE_PARTITION]["buckets"] == 8
    assert params[DDB_TABLE_OPTIONS]["compression"] == "lz4"
    assert params[DDB_PLUGIN_NAME] == "textdb"


def test_read_dolphindb_source_preserves_explicit_params() -> None:
    client = _StubDdbClient()
    metadata = {
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: "ddb",
        DDB_TARGET_TABLE: "orders",
        DDB_DATABASE: "dfs://warehouse",
        DDB_TABLE_TYPE: "tsdb",
        DDB_PARAMS: {
            DDB_TARGET_TABLE: "orders_override",
            DDB_TABLE_TYPE: "olap",
        },
    }
    read_dolphindb_source(metadata, client=client)
    assert client.calls
    _, params = client.calls[0]
    assert params[DDB_TARGET_TABLE] == "orders_override"
    assert params[DDB_TABLE_TYPE] == "olap"
    assert params[DDB_DATABASE] == "dfs://warehouse"


def test_dolphindb_source_rejects_non_resource_uri() -> None:
    client = _StubDdbClient()
    metadata = {
        RESOURCE_URI: "ddb://orders.dos",
        DDB_DATABASE: "db",
        DDB_TABLE_TYPE: "tsdb",
        DDB_PARAMS: {DDB_TABLE_TYPE: "olap"},
    }

    with pytest.raises(ValueError, match="resource.uri must be a res:// URI for dolphindb source"):
        read_dolphindb_source(metadata, client=client)

    assert client.calls == []


def test_a_source_without_a_result_fails_naming_the_missing_result() -> None:
    with pytest.raises(ValueError, match="returned no result"):
        read_dolphindb_source(
            {
                RESOURCE_URI: DDB_RESOURCE_URI,
                RESOURCE_TYPE: "ddb",
                DDB_TARGET_TABLE: "orders",
            },
            client=_NoResultClient(),
        )
