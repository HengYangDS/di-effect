"""Tests for SQL builder helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_db.sql_builder import append_where_clause
from di_effect_db.sql_builder import build_create_table_sql
from di_effect_db.sql_builder import build_delete_all_sql
from di_effect_db.sql_builder import build_insert_sql
from di_effect_db.sql_builder import build_select_literal_sql
from di_effect_db.sql_builder import build_select_sql
from di_effect_db.sql_builder import build_where_comparison
from di_effect_db.sql_builder import build_where_equal
from di_effect_db.sql_builder import build_where_in
from di_effect_db.sql_builder import build_where_like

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


def test_build_insert_sql_with_literal_values() -> None:
    sql = build_insert_sql(
        'checkpoints',
        ['key', 'payload', 'updated_at'],
        values=['%s', '%s', 'NOW()'],
        placeholder_style='format',
    )
    assert sql == ('INSERT INTO checkpoints (key, payload, updated_at) VALUES (%s, %s, NOW())')


def test_append_where_clause_with_in_list() -> None:
    base = build_select_sql('dag_run', ['id', 'run_id'])
    clauses = [
        build_where_equal('dag_id', placeholder='?'),
        build_where_in('state', 2, placeholder='?'),
    ]
    sql = append_where_clause(base, clauses)
    assert sql == ('SELECT id, run_id FROM dag_run WHERE dag_id = ? AND state IN (?, ?)')


def test_build_where_like() -> None:
    clause = build_where_like('logical_date', placeholder='?')
    assert clause == 'logical_date LIKE ?'


def test_build_select_literal_sql() -> None:
    sql = build_select_literal_sql('1', alias='order_id')
    assert sql == 'SELECT 1 AS order_id'


def test_build_where_comparison() -> None:
    clause = build_where_comparison('order_id', '>', placeholder=':min_id')
    assert clause == 'order_id > :min_id'
