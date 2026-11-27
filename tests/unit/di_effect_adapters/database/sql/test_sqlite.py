"""Tests for SQLite SQL helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.sqlite import build_sqlite_pragma
from di_effect_adapters.database.sql.sqlite import build_sqlite_table_info_sql

# ============================================================================
# Tests
# ============================================================================


def test_build_sqlite_pragma_without_value() -> None:
    assert build_sqlite_pragma("foreign_keys") == "PRAGMA foreign_keys"


def test_build_sqlite_pragma_with_value() -> None:
    assert build_sqlite_pragma("cache_size", 1000) == "PRAGMA cache_size = 1000"


def test_build_sqlite_pragma_rejects_invalid_name() -> None:
    try:
        build_sqlite_pragma("bad-name")
    except ValueError as exc:
        assert "pragma" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid pragma name")


def test_build_sqlite_pragma_rejects_invalid_value() -> None:
    try:
        build_sqlite_pragma("cache_size", "")
    except ValueError as exc:
        assert "pragma value" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid pragma value")


def test_build_sqlite_table_info_sql() -> None:
    assert build_sqlite_table_info_sql("daily_bars") == "PRAGMA table_info(daily_bars)"


def test_build_sqlite_table_info_sql_rejects_invalid_name() -> None:
    try:
        build_sqlite_table_info_sql("bad-name")
    except ValueError as exc:
        assert "table" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid table name")
