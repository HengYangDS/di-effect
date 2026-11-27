"""Tests for DuckDB connector registration."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from pathlib import Path

from di_effect_data.io.connectors.registration.database.duckdb.register import register_duckdb_io
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Private Helpers
# ============================================================================


class _RecordingDriver:
    """Driver double with DuckDB's ``connect`` entry point, backed by SQLite."""

    def __init__(self) -> None:
        self.databases: list[str] = []

    def connect(self, database: str) -> sqlite3.Connection:
        self.databases.append(database)
        return sqlite3.connect(database, isolation_level=None)


# ============================================================================
# Tests
# ============================================================================


def test_register_duckdb_io_roundtrip(tmp_path: Path) -> None:
    db_path = tmp_path / "orders.duckdb"
    manager = IOManager()
    register_duckdb_io(manager)

    written = manager.write(
        {
            "sink.type": "duckdb",
            "sink.table": "orders",
            "sink.database": str(db_path),
            "sink.mode": "overwrite",
        },
        [{"order_id": 1, "amount": 10.0}, {"order_id": 2, "amount": 12.5}],
    )
    appended = manager.write(
        {"sink.type": "duckdb", "sink.table": "orders", "sink.database": str(db_path)},
        [{"order_id": 3, "amount": 7.25}],
    )
    rows = manager.read(
        {
            "source.type": "duckdb",
            "source.table": "orders",
            "source.params": {"database": str(db_path)},
        }
    )

    assert written == 2
    assert appended == 1
    assert rows == [
        {"order_id": 1, "amount": 10.0},
        {"order_id": 2, "amount": 12.5},
        {"order_id": 3, "amount": 7.25},
    ]


def test_register_duckdb_io_passes_the_driver_module_to_both_handlers(tmp_path: Path) -> None:
    db_path = tmp_path / "orders.db"
    driver = _RecordingDriver()
    manager = IOManager()
    register_duckdb_io(manager, module=driver)

    written = manager.write(
        {"sink.type": "duckdb", "sink.table": "orders", "sink.database": str(db_path)},
        [{"order_id": 1, "amount": 10.0}],
    )
    rows = manager.read(
        {
            "source.type": "duckdb",
            "source.table": "orders",
            "source.params": {"database": str(db_path)},
        }
    )

    assert written == 1
    assert rows == [{"order_id": 1, "amount": 10.0}]
    assert driver.databases == [str(db_path), str(db_path)]
