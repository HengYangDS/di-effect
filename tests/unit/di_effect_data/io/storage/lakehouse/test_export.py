"""Tests for the lakehouse export and its write discipline over a real DuckDB connection.

The default environment has no DuckLake extension. ``LakeConnection`` attaches an in-memory DuckDB
database under the lake alias: the export's transactions, table creation, inserts, stamps and
manifest rows run for real, while the two DuckLake-only statements (the catalog options and the
partition clause) are recorded instead of run. The real DuckLake acceptance is the integration
test.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import date
from datetime import datetime
from decimal import Decimal

import pytest
from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.export import MANIFEST_TABLE
from di_effect_data.io.storage.lakehouse.export import LakeExport
from di_effect_data.io.storage.lakehouse.export import ManifestRevision
from di_effect_data.io.storage.lakehouse.export import apply_write_discipline
from di_effect_data.io.storage.lakehouse.export import export_lake
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import SECOND
from tests._lakehouse import TODAY
from tests._lakehouse import LakeConnection
from tests._lakehouse import MemorySource
from tests._lakehouse import hard_rows
from tests._lakehouse import reference_stamp

# ============================================================================
# Test Data
# ============================================================================

ALLOWED = (
    "CALL",
    "CREATE SCHEMA IF NOT EXISTS",
    "CREATE TABLE IF NOT EXISTS",
    "ALTER TABLE",
    "INSERT INTO {alias}.curated.bars",
    "INSERT INTO {alias}.{manifest}",
    "SELECT",
    "BEGIN TRANSACTION",
    "COMMIT",
    "ROLLBACK",
)


def _source(*days: date) -> MemorySource:
    return MemorySource(days or (FIRST, SECOND, TODAY))


def _kind(statement: str, alias: str = "lake") -> str:
    """Return the statement's kind, refusing anything outside the write discipline."""
    for pattern in ALLOWED:
        prefix = pattern.format(alias=alias, manifest=MANIFEST_TABLE)
        if statement.startswith(prefix):
            return pattern
    if statement == f'ALTER TABLE {alias}.curated.bars SET PARTITIONED BY ("dt")':
        return "ALTER TABLE"
    raise AssertionError(f"statement outside the write discipline: {statement}")


def _manifest(connection: LakeConnection) -> list[tuple[object, ...]]:
    """Return every manifest row of the lake connection in partition and revision order."""
    exists = connection.raw.execute(
        "SELECT count(*) FROM duckdb_tables() WHERE database_name = ? AND table_name = ?",
        [connection.alias, MANIFEST_TABLE],
    ).fetchone()[0]
    if not exists:
        return []
    return connection.raw.execute(
        f"SELECT dataset, partition_day, revision, rows, high_water_mark, fingerprint,"
        f" engine, engine_version FROM {connection.alias}.{MANIFEST_TABLE}"
        " ORDER BY partition_day, revision"
    ).fetchall()


def _day_count(connection: LakeConnection, day: date) -> int:
    return connection.raw.execute(
        f"SELECT count(*) FROM {connection.alias}.curated.bars WHERE dt = ?", [day]
    ).fetchone()[0]


# ============================================================================
# Tests
# ============================================================================


def test_a_first_export_writes_rows_and_manifest_in_one_transaction() -> None:
    connection = LakeConnection()
    source = _source()

    result = export_lake(connection, BARS, source, through=SECOND)

    assert result == LakeExport(published=(FIRST, SECOND), unchanged=())
    assert _day_count(connection, FIRST) == 5
    assert _day_count(connection, SECOND) == 5
    assert _manifest(connection) == [
        (
            "curated.bars",
            FIRST,
            1,
            5,
            reference_stamp(BARS, hard_rows(FIRST)).high_water_mark,
            reference_stamp(BARS, hard_rows(FIRST)).fingerprint,
            "memory",
            "1",
        ),
        (
            "curated.bars",
            SECOND,
            1,
            5,
            reference_stamp(BARS, hard_rows(SECOND)).high_water_mark,
            reference_stamp(BARS, hard_rows(SECOND)).fingerprint,
            "memory",
            "1",
        ),
    ]
    row = connection.raw.execute(
        "SELECT ts, price, ratio, flagged FROM lake.curated.bars"
        " WHERE symbol = '000001.SZ' AND dt = ? ORDER BY ts LIMIT 1",
        [FIRST],
    ).fetchone()
    assert row is not None
    instant, price, ratio, flagged = row
    assert instant == datetime(2026, 1, 2, 1, 30, tzinfo=UTC)
    assert (price, ratio, flagged) == (Decimal("1.2300"), 0.03125, True)


def test_the_export_sets_the_catalog_options_and_partitions_the_table_once() -> None:
    connection = LakeConnection()
    export_lake(connection, BARS, _source(), through=SECOND)

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
    ]
    assert connection.partitions == ['ALTER TABLE lake.curated.bars SET PARTITIONED BY ("dt")']


def test_only_append_and_create_statements_are_issued() -> None:
    connection = LakeConnection()
    export_lake(connection, BARS, _source(), through=SECOND)

    kinds = {_kind(statement) for statement in connection.statements}

    assert kinds == {
        "CALL",
        "CREATE SCHEMA IF NOT EXISTS",
        "CREATE TABLE IF NOT EXISTS",
        "ALTER TABLE",
        "INSERT INTO {alias}.curated.bars",
        "INSERT INTO {alias}.{manifest}",
        "SELECT",
        "BEGIN TRANSACTION",
        "COMMIT",
    }
    for statement in connection.statements:
        _kind(statement)


def test_each_days_rows_and_manifest_row_share_one_transaction() -> None:
    connection = LakeConnection()
    export_lake(connection, BARS, _source(), through=FIRST)

    statements = connection.statements
    begin = statements.index("BEGIN TRANSACTION")
    rows = next(
        i for i, s in enumerate(statements) if s.startswith("INSERT INTO lake.curated.bars")
    )
    manifest = next(
        i for i, s in enumerate(statements) if s.startswith("INSERT INTO lake.lake_export_manifest")
    )
    commit = statements.index("COMMIT")
    assert begin < rows < manifest < commit


def test_a_repeat_export_writes_nothing() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=SECOND)
    connection.statements.clear()

    result = export_lake(connection, BARS, source, through=SECOND)

    assert result == LakeExport(published=(), unchanged=(FIRST, SECOND))
    assert not any(statement.startswith("INSERT INTO") for statement in connection.statements)
    assert len(_manifest(connection)) == 2
    assert _day_count(connection, FIRST) == 5


def test_rows_added_to_a_closed_partition_are_appended_as_a_revision() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=SECOND)
    extra = {
        **hard_rows(SECOND)[0],
        "symbol": "601318.SH",
        "ts": datetime(2026, 1, 5, 10, 0),  # noqa: DTZ001 - naive by design
    }
    source.rows[SECOND].append(extra)
    connection.statements.clear()

    result = export_lake(connection, BARS, source, through=SECOND, days=[SECOND])

    assert result == LakeExport(published=(SECOND,), unchanged=())
    updated = reference_stamp(BARS, source.rows[SECOND])
    rows = _manifest(connection)
    assert [(row[1], row[2], row[3]) for row in rows] == [
        (FIRST, 1, 5),
        (SECOND, 1, 5),
        (SECOND, 2, 6),
    ]
    assert rows[-1][4:] == (updated.high_water_mark, updated.fingerprint, "memory", "1")
    assert _day_count(connection, SECOND) == 6
    appended = next(
        s for s in connection.statements if s.startswith("INSERT INTO lake.curated.bars")
    )
    assert "WHERE NOT EXISTS (SELECT 1 FROM lake.curated.bars AS l" in appended


def test_a_changed_exported_row_is_refused_and_nothing_is_written() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=SECOND)
    source.rows[SECOND][0]["volume"] = 999
    connection.statements.clear()

    with pytest.raises(
        LakeError,
        match="changed or removed 1 rows of an exported partition; a closed partition accepts",
    ):
        export_lake(connection, BARS, source, through=SECOND, days=[SECOND])

    assert len(_manifest(connection)) == 2
    assert _day_count(connection, SECOND) == 5
    assert not any(statement.startswith("INSERT INTO") for statement in connection.statements)
    assert "ROLLBACK" in connection.statements


def test_a_removed_exported_row_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=SECOND)
    source.rows[SECOND].pop()

    with pytest.raises(LakeError, match="changed or removed 1 rows"):
        export_lake(connection, BARS, source, through=SECOND, days=[SECOND])

    assert _day_count(connection, SECOND) == 5


def test_a_changed_row_beside_an_added_row_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=SECOND)
    source.rows[SECOND][0]["note"] = "rewritten"
    source.rows[SECOND].append(
        {
            **hard_rows(SECOND)[0],
            "symbol": "601318.SH",
            "ts": datetime(2026, 1, 5, 10, 0),  # noqa: DTZ001 - naive by design
        }
    )

    with pytest.raises(LakeError, match="changed or removed 1 rows"):
        export_lake(connection, BARS, source, through=SECOND, days=[SECOND])

    assert len(_manifest(connection)) == 2
    assert _day_count(connection, SECOND) == 5


def test_a_duplicate_order_in_the_source_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    source.rows[FIRST].append(dict(source.rows[FIRST][0]))

    with pytest.raises(LakeError, match=r"the order \('symbol', 'ts'\) is not a key"):
        export_lake(connection, BARS, source, through=FIRST)

    assert _manifest(connection) == []


def test_a_null_order_value_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    source.rows[FIRST][0]["ts"] = None

    with pytest.raises(LakeError, match="1 rows hold a null in the order"):
        export_lake(connection, BARS, source, through=FIRST)

    assert _manifest(connection) == []


def test_a_day_with_no_rows_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    source.rows[TODAY] = []

    with pytest.raises(LakeError, match="bars 2026-01-06: the source holds no rows"):
        export_lake(connection, BARS, source, through=TODAY, days=[TODAY])

    assert _manifest(connection) == []


def test_rows_outside_the_day_are_refused() -> None:
    connection = LakeConnection()
    source = _source()
    source.rows[FIRST].append({**hard_rows(SECOND)[0]})

    with pytest.raises(LakeError, match="2026-01-02: the source returned 1 rows outside the day"):
        export_lake(connection, BARS, source, through=SECOND, days=[FIRST])

    assert _manifest(connection) == []


def test_a_day_after_through_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(LakeError, match="bars: \\['2026-01-06'\\] are after 2026-01-05"):
        export_lake(connection, BARS, _source(), through=SECOND, days=[TODAY])


def test_days_default_to_the_source_partitions_up_to_through() -> None:
    connection = LakeConnection()

    result = export_lake(connection, BARS, _source(), through=SECOND)

    assert result == LakeExport(published=(FIRST, SECOND), unchanged=())
    assert connection.raw.execute(
        "SELECT DISTINCT dt FROM lake.curated.bars ORDER BY dt"
    ).fetchall() == [
        (FIRST,),
        (SECOND,),
    ]


def test_chosen_days_are_sorted_and_deduplicated() -> None:
    connection = LakeConnection()

    result = export_lake(connection, BARS, _source(), through=SECOND, days=[SECOND, FIRST, FIRST])

    assert result.published == (FIRST, SECOND)


def test_a_custom_alias_and_expiry_reach_the_discipline_and_the_lake() -> None:
    connection = LakeConnection(alias="warehouse")

    export_lake(
        connection,
        BARS,
        _source(),
        through=FIRST,
        days=[FIRST],
        alias="warehouse",
        expiry="30 days",
    )

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", "'30 days'"),
    ]
    assert connection.partitions == ['ALTER TABLE warehouse.curated.bars SET PARTITIONED BY ("dt")']
    tables = connection.raw.execute(
        "SELECT database_name FROM duckdb_tables() WHERE table_name = ? ORDER BY database_name",
        [MANIFEST_TABLE],
    ).fetchall()
    assert tables == [("warehouse",)]


def test_the_write_discipline_is_idempotent() -> None:
    connection = LakeConnection()

    apply_write_discipline(connection)
    apply_write_discipline(connection)
    apply_write_discipline(connection, expiry="30 days")
    apply_write_discipline(connection, expiry="30 days")

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
        ("expire_older_than", "'30 days'"),
    ]
    calls = [s for s in connection.statements if s.startswith("CALL lake.set_option(")]
    assert len(calls) == 3


def test_an_invalid_alias_or_expiry_is_refused() -> None:
    connection = LakeConnection()

    with pytest.raises(ValueError, match="alias must be a plain identifier"):
        apply_write_discipline(connection, alias="bad alias")
    with pytest.raises(ValueError, match="expiry must be a non-empty interval"):
        apply_write_discipline(connection, expiry="  ")
    with pytest.raises(ValueError, match="alias must be a plain identifier"):
        export_lake(connection, BARS, _source(), through=FIRST, alias="1lake")


def test_a_manifest_revision_stamps_as_the_partition_stamp_it_records() -> None:
    revision = ManifestRevision(
        dataset="bars",
        partition_day=FIRST,
        revision=1,
        rows=5,
        high_water_mark="1767317400000",
        fingerprint="ab" * 16,
        engine="memory",
        engine_version="1",
    )

    assert revision.stamp() == PartitionStamp(
        rows=5, high_water_mark="1767317400000", fingerprint="ab" * 16
    )


def test_a_manifest_that_disagrees_with_the_lake_rows_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=FIRST)
    connection.raw.execute(f"UPDATE lake.{MANIFEST_TABLE} SET fingerprint = 'stale'")

    with pytest.raises(
        LakeError, match="bars 2026-01-02: the source stamp differs from the manifest but no row"
    ):
        export_lake(connection, BARS, source, through=FIRST)

    assert _day_count(connection, FIRST) == 5


def test_a_table_holding_the_day_outside_the_export_is_refused() -> None:
    connection = LakeConnection()
    source = _source()
    export_lake(connection, BARS, source, through=FIRST)
    connection.raw.execute(f"DELETE FROM lake.{MANIFEST_TABLE}")

    with pytest.raises(LakeError, match="bars 2026-01-02: the lake partition reads as"):
        export_lake(connection, BARS, source, through=FIRST)

    assert _day_count(connection, FIRST) == 5
    assert _manifest(connection) == []


def test_an_exported_table_is_created_in_the_curated_namespace() -> None:
    connection = LakeConnection()

    export_lake(connection, BARS, _source(), through=FIRST)

    schema = "CREATE SCHEMA IF NOT EXISTS lake.curated"
    create = "CREATE TABLE IF NOT EXISTS lake.curated.bars"
    statements = connection.statements
    created = next(i for i, s in enumerate(statements) if s.startswith(f"{create} ("))
    assert schema in statements
    assert statements.index(schema) < created
    tables = connection.raw.execute(
        "SELECT schema_name FROM duckdb_tables() WHERE database_name = ? AND table_name = ?",
        [connection.alias, "bars"],
    ).fetchall()
    assert tables == [("curated",)]
    assert _day_count(connection, FIRST) == 5


def test_an_export_outside_the_curated_namespace_is_refused() -> None:
    connection = LakeConnection()
    raw = evolve(BARS, namespace="raw")

    with pytest.raises(LakeError, match="curated writer refuses a 'raw' declaration"):
        export_lake(connection, raw, _source(), through=FIRST)

    assert connection.statements == []


def test_an_engine_error_is_a_lake_error_and_rolls_the_day_back() -> None:
    connection = LakeConnection()
    connection.raw.execute("CREATE SCHEMA lake.curated")
    connection.raw.execute("CREATE TABLE lake.curated.bars (symbol VARCHAR)")

    with pytest.raises(LakeError, match="duckdb refused a lakehouse statement: "):
        export_lake(connection, BARS, _source(), through=FIRST)

    assert "ROLLBACK" in connection.statements
