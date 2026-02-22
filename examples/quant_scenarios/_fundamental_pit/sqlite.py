"""SQLite bootstrap for the fundamental PIT example."""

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
        cursor.execute('DROP TABLE IF EXISTS income_statement')
        cursor.execute('DROP TABLE IF EXISTS balance_sheet')
        cursor.execute('DROP TABLE IF EXISTS cashflow_statement')
        cursor.execute(
            'CREATE TABLE daily_prices (trade_date TEXT, symbol TEXT, open REAL, close REAL)'
        )
        cursor.execute(
            'CREATE TABLE income_statement (symbol TEXT, report_end TEXT, ann_date TEXT, net_income REAL)'
        )
        cursor.execute(
            'CREATE TABLE balance_sheet (symbol TEXT, report_end TEXT, ann_date TEXT, total_equity REAL)'
        )
        cursor.execute(
            'CREATE TABLE cashflow_statement (symbol TEXT, report_end TEXT, ann_date TEXT, operating_cashflow REAL)'
        )

        prices = [
            ('2024-01-02', '000001.SZ', 10.0, 10.5),
            ('2024-01-03', '000001.SZ', 10.6, 10.4),
            ('2024-01-04', '000001.SZ', 10.4, 10.8),
            ('2024-01-02', '600000.SH', 12.0, 12.2),
            ('2024-01-03', '600000.SH', 12.3, 12.1),
            ('2024-01-04', '600000.SH', 12.1, 12.5),
        ]
        cursor.executemany(
            'INSERT INTO daily_prices (trade_date, symbol, open, close) VALUES (?, ?, ?, ?)',
            prices,
        )

        income_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 120.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 150.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 200.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 230.0),
        ]
        balance_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 800.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 820.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 1500.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 1530.0),
        ]
        cashflow_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 90.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 110.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 160.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 180.0),
        ]
        cursor.executemany(
            'INSERT INTO income_statement (symbol, report_end, ann_date, net_income) VALUES (?, ?, ?, ?)',
            income_rows,
        )
        cursor.executemany(
            'INSERT INTO balance_sheet (symbol, report_end, ann_date, total_equity) VALUES (?, ?, ?, ?)',
            balance_rows,
        )
        cursor.executemany(
            'INSERT INTO cashflow_statement (symbol, report_end, ann_date, operating_cashflow) VALUES (?, ?, ?, ?)',
            cashflow_rows,
        )
        conn.commit()
