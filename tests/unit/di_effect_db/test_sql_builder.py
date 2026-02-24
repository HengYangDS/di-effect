"""Tests for SQL builder helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_db.sql_builder import build_create_table_sql
from di_effect_db.sql_builder import build_delete_all_sql
from di_effect_db.sql_builder import build_insert_sql
from di_effect_db.sql_builder import build_select_sql

# ============================================================================
# Tests
# ============================================================================


def test_build_create_table_sql_with_primary_key() -> None:
    sql = build_create_table_sql(
        'daily_prices',
        [
            ('trade_date', 'TEXT'),
            ('symbol', 'TEXT'),
            ('open', 'REAL'),
            ('close', 'REAL'),
        ],
        if_not_exists=True,
        primary_key=['trade_date', 'symbol'],
    )
    assert (
        sql == 'CREATE TABLE IF NOT EXISTS daily_prices '
        '(trade_date TEXT, symbol TEXT, open REAL, close REAL, '
        'PRIMARY KEY (trade_date, symbol))'
    )


def test_build_insert_sql_named_placeholders_with_quotes() -> None:
    sql = build_insert_sql(
        'metrics',
        ['bar_id', 'value'],
        placeholder_style='named',
        quote_identifiers=True,
    )
    assert sql == 'INSERT INTO "metrics" ("bar_id", "value") VALUES (:bar_id, :value)'


def test_build_select_sql_wildcard() -> None:
    sql = build_select_sql('daily_bars', ['*'], quote_identifiers=True)
    assert sql == 'SELECT * FROM "daily_bars"'


def test_build_delete_all_sql_with_quotes() -> None:
    sql = build_delete_all_sql('daily_bars', quote_identifiers=True)
    assert sql == 'DELETE FROM "daily_bars"'
