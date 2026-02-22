"""SQLite bootstrap for the RDBMS connector example."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS daily_prices')
        cursor.execute(
            'CREATE TABLE daily_prices (trade_date TEXT, symbol TEXT, open REAL, close REAL)'
        )
        cursor.executemany(
            'INSERT INTO daily_prices (trade_date, symbol, open, close) VALUES (?, ?, ?, ?)',
            [
                ('2026-01-02', '600000.SH', 10.0, 10.5),
                ('2026-01-02', '000001.SZ', 12.0, 12.6),
            ],
        )
        conn.commit()
