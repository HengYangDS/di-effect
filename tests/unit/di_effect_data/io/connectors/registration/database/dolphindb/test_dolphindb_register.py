"""Tests for DolphinDB connector registration."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path

from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_TABLE_PARTITION
from di_effect_data.metadata.keys.database import DDB_TABLE_TYPE
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI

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


# ============================================================================
# Tests
# ============================================================================


def test_register_dolphindb_io_fallback_path() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "ddb.json"
        manager = IOManager()
        register_dolphindb_io(manager)
        written = manager.write(
            {
                "sink.type": "dolphindb",
                "sink.database": "dfs://warehouse",
                "sink.table": "orders",
                "sink.path": str(path),
            },
            [{"order_id": 1}],
        )
        assert written == 1
        payload = path.read_text(encoding="utf-8")
        assert '"orders"' in payload


def test_register_dolphindb_io_merges_table_intent() -> None:
    client = _StubDdbClient()
    manager = IOManager()
    register_dolphindb_io(manager, client=client)
    manager.write(
        {
            "sink.type": "dolphindb",
            "sink.table": "orders",
            RESOURCE_URI: "res://di-effect/examples/ddb/examples/orders/load-orders@v1",
            RESOURCE_TYPE: "ddb",
            DDB_TARGET_TABLE: "orders",
            DDB_TABLE_TYPE: "tsdb",
            DDB_TABLE_PARTITION: {"type": "hash", "columns": ["symbol"], "buckets": 8},
            DDB_PARAMS: {"mode": "append"},
        },
        [{"order_id": 1}],
    )
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == "res://di-effect/examples/ddb/examples/orders/load-orders@v1"
    assert params["mode"] == "append"
    assert params[DDB_TARGET_TABLE] == "orders"
    assert params[DDB_TABLE_TYPE] == "tsdb"
    assert client.data == [[{"order_id": 1}]]


def test_a_client_sink_without_rows_runs_no_script() -> None:
    client = _StubDdbClient()
    manager = IOManager()
    register_dolphindb_io(manager, client=client)
    written = manager.write(
        {
            "sink.type": "dolphindb",
            "sink.table": "orders",
            RESOURCE_URI: "res://di-effect/examples/ddb/examples/io/append-rows@v1",
            RESOURCE_TYPE: "ddb",
            DDB_TARGET_TABLE: "orders",
        },
        [],
    )
    assert written == 0
    assert client.calls == []
