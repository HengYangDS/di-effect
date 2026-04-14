"""Tests for SQL builder helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.db.sql_builder import _resolve_placeholders
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_create_table_sql
from di_effect_adapters.db.sql_builder import build_delete_all_sql
from di_effect_adapters.db.sql_builder import build_drop_table_sql
from di_effect_adapters.db.sql_builder import build_insert_sql
from di_effect_adapters.db.sql_builder import build_replace_sql
from di_effect_adapters.db.sql_builder import build_select_literal_sql
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_clause
from di_effect_adapters.db.sql_builder import build_where_comparison
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_adapters.db.sql_builder import build_where_in
from di_effect_adapters.db.sql_builder import build_where_like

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


def test_build_create_table_sql_rejects_empty_columns() -> None:
    try:
        build_create_table_sql('daily_prices', [])
    except ValueError as exc:
        assert 'columns must not be empty' in str(exc)
    else:
        raise AssertionError('expected ValueError for empty columns')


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


def test_build_drop_table_sql_without_if_exists() -> None:
    sql = build_drop_table_sql('trade_log', if_exists=False, quote_identifiers=True)
    assert sql == 'DROP TABLE "trade_log"'


def test_build_select_sql_with_order_by_and_quoted_wildcard() -> None:
    sql = build_select_sql(
        'daily_bars',
        ['daily_bars.*', 'symbol'],
        order_by=['trade_date'],
        quote_identifiers=True,
    )
    assert sql == 'SELECT "daily_bars".*, "symbol" FROM "daily_bars" ORDER BY "trade_date"'


def test_build_insert_sql_rejects_empty_columns() -> None:
    try:
        build_insert_sql('metrics', [])
    except ValueError as exc:
        assert 'column must not be empty' in str(exc)
    else:
        raise AssertionError('expected ValueError for empty columns')


def test_build_insert_sql_rejects_bad_placeholder_style() -> None:
    try:
        build_insert_sql('metrics', ['a'], placeholder_style='bad')
    except ValueError as exc:
        assert 'placeholder_style' in str(exc)
    else:
        raise AssertionError('expected ValueError for placeholder_style')


def test_build_insert_sql_rejects_value_length_mismatch() -> None:
    try:
        build_insert_sql('metrics', ['a', 'b'], values=['1'])
    except ValueError as exc:
        assert 'values must match columns length' in str(exc)
    else:
        raise AssertionError('expected ValueError for value length mismatch')


def test_build_replace_sql_with_literals() -> None:
    sql = build_replace_sql(
        'snapshots',
        ['trade_date', 'updated_at'],
        values=['%s', 'NOW()'],
    )
    assert sql == 'REPLACE INTO snapshots (trade_date, updated_at) VALUES (%s, NOW())'


def test_build_replace_sql_default_placeholders() -> None:
    sql = build_replace_sql('snapshots', ['trade_date'])
    assert sql == 'REPLACE INTO snapshots (trade_date) VALUES (%s)'


def test_build_replace_sql_rejects_value_length_mismatch() -> None:
    try:
        build_replace_sql('snapshots', ['trade_date'], values=['%s', '%s'])
    except ValueError as exc:
        assert 'values must match columns length' in str(exc)
    else:
        raise AssertionError('expected ValueError for value length mismatch')


def test_build_where_clause_requires_clauses() -> None:
    try:
        append_where_clause('SELECT 1', [])
    except ValueError:
        raise AssertionError('append_where_clause should not raise on empty clauses')

    try:
        build_where_clause([])
    except ValueError as exc:
        assert 'clauses must not be empty' in str(exc)
    else:
        raise AssertionError('expected ValueError for empty clauses')


def test_build_select_sql_rejects_empty_columns() -> None:
    try:
        build_select_sql('daily_bars', [])
    except ValueError as exc:
        assert 'column must not be empty' in str(exc)
    else:
        raise AssertionError('expected ValueError for empty columns')


def test_resolve_placeholders_rejects_empty_columns_for_named() -> None:
    try:
        _resolve_placeholders(1, 'named', None)
    except ValueError as exc:
        assert 'named placeholders require columns' in str(exc)
    else:
        raise AssertionError('expected ValueError for missing columns')


def test_resolve_placeholders_rejects_non_positive_count() -> None:
    try:
        _resolve_placeholders(0, 'qmark', ['a'])
    except ValueError as exc:
        assert 'placeholder count must be positive' in str(exc)
    else:
        raise AssertionError('expected ValueError for non-positive count')


def test_build_where_in_rejects_non_positive_count() -> None:
    try:
        build_where_in('state', 0)
    except ValueError as exc:
        assert 'placeholder count' in str(exc)
    else:
        raise AssertionError('expected ValueError for non-positive count')


def test_build_select_literal_sql_rejects_non_numeric() -> None:
    try:
        build_select_literal_sql('1 OR 1=1')
    except ValueError as exc:
        assert 'literal must be numeric' in str(exc)
    else:
        raise AssertionError('expected ValueError for non-numeric literal')


def test_build_where_comparison_rejects_operator() -> None:
    try:
        build_where_comparison('order_id', '~~')
    except ValueError as exc:
        assert 'comparison operator' in str(exc)
    else:
        raise AssertionError('expected ValueError for invalid operator')


def test_build_select_sql_rejects_invalid_quote_char() -> None:
    try:
        build_select_sql('daily_bars', ['*'], quote_identifiers=True, quote_char='""')
    except ValueError as exc:
        assert 'quote_char' in str(exc)
    else:
        raise AssertionError('expected ValueError for invalid quote_char')
