"""Tests for DolphinDB IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.dolphindb.source import dolphindb_source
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
# Tests
# ============================================================================


def test_dolphindb_sink_allows_optional_path() -> None:
    metadata = dolphindb_sink(
        database="dfs://warehouse",
        table="orders",
        path="/tmp/orders.json",
        mode="defer",
        table_type="tsdb",
        table_partition={"type": "hash", "columns": ["symbol"], "buckets": 16},
        table_options={"compression": "lz4"},
    )
    assert metadata == {
        "sink.type": "dolphindb",
        "sink.database": "dfs://warehouse",
        "sink.table": "orders",
        "sink.path": "/tmp/orders.json",
        "sink.mode": "defer",
        DDB_TABLE_TYPE: "tsdb",
        DDB_TABLE_PARTITION: {"type": "hash", "columns": ["symbol"], "buckets": 16},
        DDB_TABLE_OPTIONS: {"compression": "lz4"},
    }


def test_dolphindb_source_accepts_resource_uri() -> None:
    metadata = dolphindb_source(
        resource_uri=DDB_RESOURCE_URI,
        target_table="orders",
        params={"limit": 10},
    )
    assert metadata == {
        "source.type": "dolphindb",
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: "ddb",
        DDB_TARGET_TABLE: "orders",
        "source.params": {"limit": 10},
    }


def test_dolphindb_spec_helpers_cover_optional_paths() -> None:
    metadata = dolphindb_sink(
        database="dfs://warehouse",
        table="orders",
        table_type="tsdb",
        table_partition={"type": "hash", "columns": ["symbol"], "buckets": 8},
        table_options={"compression": "lz4"},
        plugin_name="textdb",
        params={"mode": "append"},
    )
    assert metadata[DDB_PLUGIN_NAME] == "textdb"
    assert metadata["sink.params"]["mode"] == "append"

    metadata = dolphindb_source(
        resource_uri=DDB_RESOURCE_URI,
        target_table="orders",
        database="dfs://warehouse",
        params={"limit": 10},
        ddb_params={"schema": "v1"},
    )
    assert metadata[DDB_DATABASE] == "dfs://warehouse"
    assert metadata[DDB_PARAMS]["schema"] == "v1"
