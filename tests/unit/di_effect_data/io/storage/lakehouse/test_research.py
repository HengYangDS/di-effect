"""Tests for the lakehouse research writer over a real DuckDB connection."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime

import pytest
from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.research import replace_research_partitions
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import SECOND
from tests._lakehouse import LakeConnection
from tests._lakehouse import hard_rows
from tests._lakehouse import lake_rows

# ============================================================================
# Test Data
# ============================================================================

RESEARCH = evolve(BARS, namespace="research", name="bar_factors_daily")
TABLE = f"lake.research.{RESEARCH.name}"


def _count(connection: LakeConnection, day: object) -> int:
    return connection.raw.execute(f"SELECT count(*) FROM {TABLE} WHERE dt = ?", [day]).fetchone()[0]


# ============================================================================
# Tests
# ============================================================================


def test_a_research_table_is_created_in_the_research_namespace() -> None:
    connection = LakeConnection()

    replace_research_partitions(connection, RESEARCH, lake_rows(hard_rows(FIRST)), days=[FIRST])

    statements = connection.statements
    schema = "CREATE SCHEMA IF NOT EXISTS lake.research"
    create = f"CREATE TABLE IF NOT EXISTS {TABLE} ({RESEARCH.duckdb_columns()})"
    assert schema in statements
    assert create in statements
    assert statements.index(schema) < statements.index(create)
    assert f'ALTER TABLE {TABLE} SET PARTITIONED BY ("dt")' in statements
    tables = connection.raw.execute(
        "SELECT schema_name FROM duckdb_tables() WHERE database_name = ? AND table_name = ?",
        [connection.alias, RESEARCH.name],
    ).fetchall()
    assert tables == [("research",)]
    assert _count(connection, FIRST) == 5


def test_a_research_replacement_outside_the_research_namespace_is_refused() -> None:
    connection = LakeConnection()
    curated = evolve(BARS, namespace="curated")

    with pytest.raises(LakeError, match="research writer refuses a 'curated' declaration"):
        replace_research_partitions(connection, curated, lake_rows(hard_rows(FIRST)), days=[FIRST])

    assert connection.statements == []


def test_a_replacement_rewrites_only_the_named_days_of_an_existing_table() -> None:
    connection = LakeConnection()
    rows = [*hard_rows(FIRST), *hard_rows(SECOND)]
    replace_research_partitions(connection, RESEARCH, lake_rows(rows), days=[FIRST, SECOND])
    second_before = connection.raw.execute(
        f"SELECT * FROM {TABLE} WHERE dt = ? ORDER BY symbol, ts", [SECOND]
    ).fetchall()
    connection.statements.clear()

    replace_research_partitions(
        connection, RESEARCH, lake_rows([hard_rows(FIRST)[0]]), days=[FIRST]
    )

    assert not any(statement.startswith("CREATE") for statement in connection.statements)
    assert _count(connection, FIRST) == 1
    assert _count(connection, SECOND) == 5
    assert (
        connection.raw.execute(
            f"SELECT * FROM {TABLE} WHERE dt = ? ORDER BY symbol, ts", [SECOND]
        ).fetchall()
        == second_before
    )


def test_rows_outside_the_named_days_are_refused() -> None:
    connection = LakeConnection()
    replace_research_partitions(connection, RESEARCH, lake_rows(hard_rows(FIRST)), days=[FIRST])

    with pytest.raises(ValueError, match="1 rows whose dt is not among the named values"):
        replace_research_partitions(
            connection, RESEARCH, lake_rows(hard_rows(SECOND)[:1]), days=[FIRST]
        )

    assert _count(connection, FIRST) == 5
    assert _count(connection, SECOND) == 0


def test_refused_rows_create_no_table_and_set_no_option() -> None:
    connection = LakeConnection()

    with pytest.raises(ValueError, match="1 rows whose dt is not among the named values"):
        replace_research_partitions(
            connection, RESEARCH, lake_rows(hard_rows(SECOND)[:1]), days=[FIRST]
        )

    assert connection.options == []
    assert not any(statement.startswith("CREATE") for statement in connection.statements)
    assert (
        connection.raw.execute(
            "SELECT count(*) FROM duckdb_tables() WHERE database_name = ? AND table_name = ?",
            [connection.alias, RESEARCH.name],
        ).fetchone()[0]
        == 0
    )


def test_the_research_writer_sets_the_write_discipline() -> None:
    connection = LakeConnection()

    replace_research_partitions(connection, RESEARCH, lake_rows(hard_rows(FIRST)), days=[FIRST])

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
    ]
    statements = connection.statements
    options = statements.index(
        "SELECT option_name, value FROM lake.options() WHERE scope = 'GLOBAL'"
    )
    calls = [
        index for index, statement in enumerate(statements) if statement.startswith("CALL lake.")
    ]
    schema = statements.index("CREATE SCHEMA IF NOT EXISTS lake.research")
    assert calls == [options + 1, options + 2]
    assert calls[-1] < schema


def test_no_day_or_a_non_date_day_is_refused() -> None:
    connection = LakeConnection()
    rows = lake_rows(hard_rows(FIRST))

    with pytest.raises(ValueError, match="days must name at least one partition"):
        replace_research_partitions(connection, RESEARCH, rows, days=[])
    with pytest.raises(ValueError, match="days must hold dates"):
        replace_research_partitions(
            connection,
            RESEARCH,
            rows,
            days=[datetime(2026, 1, 2, 9, 30)],  # noqa: DTZ001
        )

    assert connection.statements == []


def test_an_invalid_alias_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(ValueError, match="alias must be a plain identifier"):
        replace_research_partitions(
            connection,
            RESEARCH,
            lake_rows(hard_rows(FIRST)),
            days=[FIRST],
            alias="bad alias",
        )

    assert connection.statements == []
