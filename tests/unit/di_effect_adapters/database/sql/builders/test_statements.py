"""Tests for SQL statement builders."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_delete_all_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_replace_sql
from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql

# ============================================================================
# Tests
# ============================================================================


def test_build_create_table_sql_with_primary_key() -> None:
    sql = build_create_table_sql(
        "daily_prices",
        [
            ("trade_date", "TEXT"),
            ("symbol", "TEXT"),
            ("open", "REAL"),
            ("close", "REAL"),
        ],
        if_not_exists=True,
        primary_key=["trade_date", "symbol"],
    )

    assert sql == (
        "CREATE TABLE IF NOT EXISTS daily_prices "
        "(trade_date TEXT, symbol TEXT, open REAL, close REAL, "
        "PRIMARY KEY (trade_date, symbol))"
    )


def test_build_create_table_sql_rejects_empty_columns() -> None:
    try:
        build_create_table_sql("daily_prices", [])
    except ValueError as exc:
        assert "columns must not be empty" in str(exc)
    else:
        raise AssertionError("expected ValueError for empty columns")


def test_build_insert_sql_named_placeholders_with_quotes() -> None:
    sql = build_insert_sql(
        "metrics",
        ["bar_id", "value"],
        placeholder_style="named",
        quote_identifiers=True,
    )

    assert sql == 'INSERT INTO "metrics" ("bar_id", "value") VALUES (:bar_id, :value)'


def test_build_select_sql_wildcard() -> None:
    assert (
        build_select_sql("daily_bars", ["*"], quote_identifiers=True)
        == 'SELECT * FROM "daily_bars"'
    )


def test_build_delete_all_sql_with_quotes() -> None:
    assert build_delete_all_sql("daily_bars", quote_identifiers=True) == 'DELETE FROM "daily_bars"'


def test_build_insert_sql_with_literal_values() -> None:
    sql = build_insert_sql(
        "checkpoints",
        ["key", "payload", "updated_at"],
        values=["%s", "%s", "NOW()"],
        placeholder_style="format",
    )

    assert sql == "INSERT INTO checkpoints (key, payload, updated_at) VALUES (%s, %s, NOW())"


def test_build_select_literal_sql() -> None:
    assert build_select_literal_sql("1", alias="order_id") == "SELECT 1 AS order_id"


def test_build_drop_table_sql_without_if_exists() -> None:
    sql = build_drop_table_sql("trade_log", if_exists=False, quote_identifiers=True)

    assert sql == 'DROP TABLE "trade_log"'


def test_build_select_sql_with_order_by_and_quoted_wildcard() -> None:
    sql = build_select_sql(
        "daily_bars",
        ["daily_bars.*", "symbol"],
        order_by=["trade_date"],
        quote_identifiers=True,
    )

    assert sql == 'SELECT "daily_bars".*, "symbol" FROM "daily_bars" ORDER BY "trade_date"'


def test_build_insert_sql_rejects_empty_columns() -> None:
    try:
        build_insert_sql("metrics", [])
    except ValueError as exc:
        assert "column must not be empty" in str(exc)
    else:
        raise AssertionError("expected ValueError for empty columns")


def test_build_insert_sql_rejects_bad_placeholder_style() -> None:
    try:
        build_insert_sql("metrics", ["a"], placeholder_style="bad")
    except ValueError as exc:
        assert "placeholder_style" in str(exc)
    else:
        raise AssertionError("expected ValueError for placeholder_style")


def test_build_insert_sql_rejects_value_length_mismatch() -> None:
    try:
        build_insert_sql("metrics", ["a", "b"], values=["1"])
    except ValueError as exc:
        assert "values must match columns length" in str(exc)
    else:
        raise AssertionError("expected ValueError for value length mismatch")


def test_build_replace_sql_with_literals() -> None:
    sql = build_replace_sql(
        "snapshots",
        ["trade_date", "updated_at"],
        values=["%s", "NOW()"],
    )

    assert sql == "REPLACE INTO snapshots (trade_date, updated_at) VALUES (%s, NOW())"


def test_build_replace_sql_default_placeholders() -> None:
    assert (
        build_replace_sql("snapshots", ["trade_date"])
        == "REPLACE INTO snapshots (trade_date) VALUES (%s)"
    )


def test_build_replace_sql_rejects_value_length_mismatch() -> None:
    try:
        build_replace_sql("snapshots", ["trade_date"], values=["%s", "%s"])
    except ValueError as exc:
        assert "values must match columns length" in str(exc)
    else:
        raise AssertionError("expected ValueError for value length mismatch")


def test_build_select_sql_rejects_empty_columns() -> None:
    try:
        build_select_sql("daily_bars", [])
    except ValueError as exc:
        assert "column must not be empty" in str(exc)
    else:
        raise AssertionError("expected ValueError for empty columns")


def test_build_select_literal_sql_rejects_non_numeric() -> None:
    try:
        build_select_literal_sql("1 OR 1=1")
    except ValueError as exc:
        assert "literal must be numeric" in str(exc)
    else:
        raise AssertionError("expected ValueError for non-numeric literal")


def test_build_select_sql_rejects_invalid_quote_char() -> None:
    try:
        build_select_sql("daily_bars", ["*"], quote_identifiers=True, quote_char='""')
    except ValueError as exc:
        assert "quote_char" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid quote_char")
