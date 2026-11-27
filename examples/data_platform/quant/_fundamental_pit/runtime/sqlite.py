"""SQLite bootstrap for the fundamental PIT example."""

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
        tables = {
            "daily_prices": [
                ("trade_date", "TEXT"),
                ("symbol", "TEXT"),
                ("open", "REAL"),
                ("close", "REAL"),
            ],
            "income_statement": [
                ("symbol", "TEXT"),
                ("report_end", "TEXT"),
                ("ann_date", "TEXT"),
                ("net_income", "REAL"),
            ],
            "balance_sheet": [
                ("symbol", "TEXT"),
                ("report_end", "TEXT"),
                ("ann_date", "TEXT"),
                ("total_equity", "REAL"),
            ],
            "cashflow_statement": [
                ("symbol", "TEXT"),
                ("report_end", "TEXT"),
                ("ann_date", "TEXT"),
                ("operating_cashflow", "REAL"),
            ],
        }
        for table, columns in tables.items():
            cursor.execute(build_drop_table_sql(table))
            cursor.execute(build_create_table_sql(table, columns))

        prices = [
            ("2024-01-02", "000001.SZ", 10.0, 10.5),
            ("2024-01-03", "000001.SZ", 10.6, 10.4),
            ("2024-01-04", "000001.SZ", 10.4, 10.8),
            ("2024-01-02", "600000.SH", 12.0, 12.2),
            ("2024-01-03", "600000.SH", 12.3, 12.1),
            ("2024-01-04", "600000.SH", 12.1, 12.5),
        ]
        cursor.executemany(
            build_insert_sql("daily_prices", ["trade_date", "symbol", "open", "close"]),
            prices,
        )

        income_rows = [
            ("000001.SZ", "2023-09-30", "2023-10-30", 120.0),
            ("000001.SZ", "2023-12-31", "2024-04-20", 150.0),
            ("600000.SH", "2023-09-30", "2023-10-28", 200.0),
            ("600000.SH", "2023-12-31", "2024-04-18", 230.0),
        ]
        balance_rows = [
            ("000001.SZ", "2023-09-30", "2023-10-30", 800.0),
            ("000001.SZ", "2023-12-31", "2024-04-20", 820.0),
            ("600000.SH", "2023-09-30", "2023-10-28", 1500.0),
            ("600000.SH", "2023-12-31", "2024-04-18", 1530.0),
        ]
        cashflow_rows = [
            ("000001.SZ", "2023-09-30", "2023-10-30", 90.0),
            ("000001.SZ", "2023-12-31", "2024-04-20", 110.0),
            ("600000.SH", "2023-09-30", "2023-10-28", 160.0),
            ("600000.SH", "2023-12-31", "2024-04-18", 180.0),
        ]
        cursor.executemany(
            build_insert_sql(
                "income_statement",
                ["symbol", "report_end", "ann_date", "net_income"],
            ),
            income_rows,
        )
        cursor.executemany(
            build_insert_sql(
                "balance_sheet",
                ["symbol", "report_end", "ann_date", "total_equity"],
            ),
            balance_rows,
        )
        cursor.executemany(
            build_insert_sql(
                "cashflow_statement",
                ["symbol", "report_end", "ann_date", "operating_cashflow"],
            ),
            cashflow_rows,
        )
        conn.commit()
