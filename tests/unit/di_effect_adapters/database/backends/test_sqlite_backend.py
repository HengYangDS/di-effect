"""Tests for di_effect_adapters.database.backends.sqlite."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.backends.sqlite import create_sqlite_connection

# ============================================================================
# Tests
# ============================================================================


def test_connection_returns_rows_addressable_by_column_name(tmp_path: Path) -> None:
    database = tmp_path / "rows.db"
    conn = create_sqlite_connection(str(database))
    try:
        conn.execute("CREATE TABLE bars (symbol TEXT, close REAL)")
        conn.execute("INSERT INTO bars VALUES ('AAA', 1.5)")
        rows = conn.execute("SELECT * FROM bars").fetchall()
    finally:
        conn.close()

    assert [dict(row) for row in rows] == [{"symbol": "AAA", "close": 1.5}]


def test_database_name_is_used_as_given(tmp_path: Path) -> None:
    database = tmp_path / " padded.db "
    create_sqlite_connection(str(database)).close()

    assert [path.name for path in tmp_path.iterdir()] == [" padded.db "]


def test_empty_database_name_is_refused() -> None:
    with pytest.raises(ValueError, match="database must be a non-empty string"):
        create_sqlite_connection("")
