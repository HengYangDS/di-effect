"""SQLite bootstrap for the minute bar example."""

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
        cursor.execute(build_drop_table_sql('minute_bars'))
        cursor.execute(
            build_create_table_sql(
                'minute_bars',
                [
                    ('trade_dt', 'TEXT'),
                    ('symbol', 'TEXT'),
                    ('price', 'REAL'),
                    ('volume', 'REAL'),
                    ('amount', 'REAL'),
                ],
            )
        )
        rows = [
            ('2024-01-02 09:31', '000001.SZ', 10.0, 100.0, 1000.0),
            ('2024-01-02 09:32', '000001.SZ', 10.1, 200.0, 2020.0),
            ('2024-01-02 09:31', '600000.SH', 12.0, 150.0, 1800.0),
            ('2024-01-02 09:32', '600000.SH', 12.1, 100.0, 1210.0),
        ]
        cursor.executemany(
            build_insert_sql(
                'minute_bars',
                ['trade_dt', 'symbol', 'price', 'volume', 'amount'],
            ),
            rows,
        )
        conn.commit()
