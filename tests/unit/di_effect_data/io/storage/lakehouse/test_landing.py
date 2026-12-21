"""Tests for the lakehouse raw ODS landing over a real DuckDB connection."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

import pytest
from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.landing import RawLanding
from di_effect_data.io.storage.lakehouse.landing import RawManifestRevision
from di_effect_data.io.storage.lakehouse.landing import lake_raw_manifest
from di_effect_data.io.storage.lakehouse.landing import land_raw_ods
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import SECOND
from tests._lakehouse import LakeConnection
from tests._lakehouse import hard_rows
from tests._lakehouse import reference_stamp
from tests._lakehouse import source_rows

# ============================================================================
# Test Data
# ============================================================================

RAW = evolve(BARS, namespace="raw")
TABLE = f"lake.raw.{RAW.name}"


def _day_count(connection: LakeConnection, day: object) -> int:
    return connection.raw.execute(f"SELECT count(*) FROM {TABLE} WHERE dt = ?", [day]).fetchone()[0]


def _tables(connection: LakeConnection) -> list[tuple[str, ...]]:
    return connection.raw.execute(
        "SELECT schema_name FROM duckdb_tables() WHERE database_name = ? AND table_name = ?",
        [connection.alias, RAW.name],
    ).fetchall()


# ============================================================================
# Tests
# ============================================================================


def test_a_raw_table_is_created_in_the_raw_namespace() -> None:
    connection = LakeConnection()

    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")

    statements = connection.statements
    schema = "CREATE SCHEMA IF NOT EXISTS lake.raw"
    create = f"CREATE TABLE IF NOT EXISTS {TABLE}"
    created = next(i for i, s in enumerate(statements) if s.startswith(f"{create} ("))
    assert schema in statements
    assert statements.index(schema) < created
    assert f'ALTER TABLE {TABLE} SET PARTITIONED BY ("dt")' in statements
    assert _tables(connection) == [("raw",)]
    assert _day_count(connection, FIRST) == 5


def test_a_raw_landing_outside_the_raw_namespace_is_refused() -> None:
    connection = LakeConnection()
    curated = evolve(BARS, namespace="curated")

    with pytest.raises(LakeError, match="raw writer refuses a 'curated' declaration"):
        land_raw_ods(
            connection, curated, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1"
        )

    assert connection.statements == []


def test_a_day_lands_with_its_fingerprint() -> None:
    connection = LakeConnection()

    landing = land_raw_ods(
        connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1"
    )

    assert landing == RawLanding(written=True, revision=1, rows=5)
    assert _day_count(connection, FIRST) == 5
    assert lake_raw_manifest(connection, RAW) == (
        RawManifestRevision(
            dataset="raw.bars",
            partition_day=FIRST,
            revision=1,
            rows=5,
            fingerprint="obj-1",
        ),
    )
    row = connection.raw.execute(
        f"SELECT ts FROM {TABLE} WHERE symbol = '000001.SZ' AND dt = ? ORDER BY ts LIMIT 1",
        [FIRST],
    ).fetchone()
    assert row == (datetime(2026, 1, 2, 1, 30, tzinfo=UTC),)
    partition = f"SELECT * FROM {TABLE} WHERE dt = DATE '{FIRST.isoformat()}'"
    assert duckdb_stamp(connection, RAW, f"({partition})") == reference_stamp(RAW, hard_rows(FIRST))


def test_a_repeated_fingerprint_writes_nothing() -> None:
    connection = LakeConnection()
    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")
    connection.statements.clear()

    landing = land_raw_ods(
        connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1"
    )

    assert landing == RawLanding(written=False, revision=1, rows=0)
    assert not any(
        statement.startswith(("DELETE FROM", "INSERT INTO")) for statement in connection.statements
    )
    assert len(lake_raw_manifest(connection, RAW)) == 1
    assert _day_count(connection, FIRST) == 5


def test_a_new_fingerprint_appends_the_next_revision() -> None:
    connection = LakeConnection()
    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")
    new_rows = hard_rows(FIRST)[:3]

    landing = land_raw_ods(connection, RAW, source_rows(new_rows), day=FIRST, fingerprint="obj-2")

    assert landing == RawLanding(written=True, revision=2, rows=3)
    assert _day_count(connection, FIRST) == 3
    assert lake_raw_manifest(connection, RAW) == (
        RawManifestRevision("raw.bars", FIRST, 1, 5, "obj-1"),
        RawManifestRevision("raw.bars", FIRST, 2, 3, "obj-2"),
    )
    partition = f"SELECT * FROM {TABLE} WHERE dt = DATE '{FIRST.isoformat()}'"
    assert duckdb_stamp(connection, RAW, f"({partition})") == reference_stamp(RAW, new_rows)


def test_other_days_are_left_alone() -> None:
    connection = LakeConnection()
    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")
    land_raw_ods(connection, RAW, source_rows(hard_rows(SECOND)), day=SECOND, fingerprint="obj-2")

    landing = land_raw_ods(
        connection, RAW, source_rows(hard_rows(SECOND)[:2]), day=SECOND, fingerprint="obj-3"
    )

    assert landing == RawLanding(written=True, revision=2, rows=2)
    assert _day_count(connection, FIRST) == 5
    assert _day_count(connection, SECOND) == 2
    assert [(r.partition_day, r.revision, r.rows) for r in lake_raw_manifest(connection, RAW)] == [
        (FIRST, 1, 5),
        (SECOND, 1, 5),
        (SECOND, 2, 2),
    ]


def test_rows_outside_the_day_are_refused() -> None:
    connection = LakeConnection()
    rows = [*hard_rows(FIRST), hard_rows(SECOND)[0]]

    with pytest.raises(LakeError, match="raw.bars 2026-01-02: the landing returned 1 rows outside"):
        land_raw_ods(connection, RAW, source_rows(rows), day=FIRST, fingerprint="obj-1")

    assert "ROLLBACK" in connection.statements
    assert connection.options == []
    assert _tables(connection) == []
    assert lake_raw_manifest(connection, RAW) == ()


def test_an_empty_day_or_fingerprint_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(LakeError, match="raw.bars 2026-01-02: the landing holds no rows"):
        land_raw_ods(connection, RAW, source_rows([]), day=FIRST, fingerprint="obj-1")
    assert "ROLLBACK" in connection.statements
    assert connection.options == []
    assert _tables(connection) == []

    connection.statements.clear()
    with pytest.raises(ValueError, match="fingerprint must be a non-empty string"):
        land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="  ")
    assert connection.statements == []
    assert lake_raw_manifest(connection, RAW) == ()


def test_a_day_that_is_not_a_date_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(TypeError, match="day must be a date"):
        land_raw_ods(
            connection,
            RAW,
            source_rows(hard_rows(FIRST)),
            day=datetime(2026, 1, 2, 9, 30),  # noqa: DTZ001
            fingerprint="obj-1",
        )

    assert connection.statements == []


def test_the_landing_sets_the_write_discipline() -> None:
    connection = LakeConnection()

    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
    ]
    statements = connection.statements
    assert statements[0] == "BEGIN TRANSACTION"
    options = statements.index(
        "SELECT option_name, value FROM lake.options() WHERE scope = 'GLOBAL'"
    )
    calls = [
        index for index, statement in enumerate(statements) if statement.startswith("CALL lake.")
    ]
    inserted = next(
        index
        for index, statement in enumerate(statements)
        if statement.startswith(f"INSERT INTO {TABLE}")
    )
    assert calls == [options + 1, options + 2]
    assert statements.index("BEGIN TRANSACTION") < options < calls[-1] < inserted


def test_a_custom_alias_and_expiry_reach_the_discipline_and_the_lake() -> None:
    connection = LakeConnection(alias="warehouse")

    land_raw_ods(
        connection,
        RAW,
        source_rows(hard_rows(FIRST)),
        day=FIRST,
        fingerprint="obj-1",
        alias="warehouse",
        expiry="30 days",
    )

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", "'30 days'"),
    ]
    assert connection.raw.execute("SELECT count(*) FROM warehouse.raw.bars").fetchone()[0] == 5


def test_lake_raw_manifest_returns_nothing_without_the_manifest_table() -> None:
    assert lake_raw_manifest(LakeConnection(), RAW) == ()


def test_lake_raw_manifest_ignores_another_datasets_revisions() -> None:
    connection = LakeConnection()
    land_raw_ods(connection, RAW, source_rows(hard_rows(FIRST)), day=FIRST, fingerprint="obj-1")

    assert lake_raw_manifest(connection, evolve(RAW, name="other")) == ()


def test_an_invalid_alias_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(ValueError, match="alias must be a plain identifier"):
        land_raw_ods(
            connection,
            RAW,
            source_rows(hard_rows(FIRST)),
            day=FIRST,
            fingerprint="obj-1",
            alias="bad alias",
        )

    assert connection.statements == []
