"""Tests for RDBMS connector registration."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path

from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_register_rdbms_io_sqlite() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "orders.db"
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        cursor = None
        try:
            cursor = conn.cursor()
            columns = [("order_id", "INTEGER"), ("amount", "REAL")]
            cursor.execute(build_create_table_sql("orders", columns))
            cursor.executemany(
                build_insert_sql(
                    "orders",
                    [column for column, _ in columns],
                    placeholder_style="qmark",
                ),
                [(1, 10.0), (2, 12.5)],
            )
            conn.commit()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

        manager = IOManager()
        register_rdbms_io(manager)
        rows = manager.read(
            {
                "source.type": "rdbms",
                "source.table": "orders",
                "source.params": {"database": str(db_path)},
            }
        )
        assert rows[0]["order_id"] == 1
        written = manager.write(
            {
                "sink.type": "rdbms",
                "sink.table": "orders_out",
                "sink.database": str(db_path),
                "sink.mode": "overwrite",
            },
            [{"order_id": 10, "amount": 42.0}],
        )
        assert written == 1
