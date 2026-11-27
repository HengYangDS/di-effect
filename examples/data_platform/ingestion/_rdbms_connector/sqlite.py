"""SQLite bootstrap for the RDBMS connector example."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3

from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql

# ============================================================================
# Private Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(build_drop_table_sql("daily_prices"))
        cursor.execute(
            build_create_table_sql(
                "daily_prices",
                [
                    ("trade_date", "TEXT"),
                    ("symbol", "TEXT"),
                    ("open", "REAL"),
                    ("close", "REAL"),
                ],
            )
        )
        cursor.executemany(
            build_insert_sql("daily_prices", ["trade_date", "symbol", "open", "close"]),
            [
                ("2026-01-02", "600000.SH", 10.0, 10.5),
                ("2026-01-02", "000001.SZ", 12.0, 12.6),
            ],
        )
        conn.commit()
