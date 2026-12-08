"""Tests for encoding v1's DuckDB rendering and the manifest of the archive lake."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest
from attrs import evolve

from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.encoding import duckdb_digest
from di_effect_data.io.storage.archive.encoding import duckdb_value_sql
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import PartitionFile
from di_effect_data.io.storage.archive.manifest import check_manifest
from di_effect_data.io.storage.archive.manifest import empty_manifest
from di_effect_data.io.storage.archive.manifest import manifest_bytes
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.manifest import write_manifest
from tests._archive import BARS
from tests._archive import hard_rows
from tests._archive import reference_digest
from tests._archive import write_with_duckdb

# ============================================================================
# Test Data
# ============================================================================

DAY = date(2026, 1, 2)
SOURCE = {"engine": "dolphindb", "version": "3.00.6"}

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("column", "sql"),
    [
        (
            ArchiveColumn("s", "string"),
            "CAST(strlen(coalesce(x, '')) AS VARCHAR) || ':' || coalesce(x, '')",
        ),
        (ArchiveColumn("i", "integer"), "coalesce(CAST(x AS VARCHAR), '')"),
        (
            ArchiveColumn("d", "double", scale=4),
            "coalesce(CAST(CAST(round(x * 10000) AS BIGINT) AS VARCHAR), '')",
        ),
        (ArchiveColumn("t", "timestamp", unit="ns"), "coalesce(CAST(epoch_ns(x) AS VARCHAR), '')"),
        (
            ArchiveColumn("dd", "date"),
            "coalesce(CAST(date_diff('day', DATE '1970-01-01', x) AS VARCHAR), '')",
        ),
    ],
)
def test_each_kind_renders_its_rule_in_duckdb(column: ArchiveColumn, sql: str) -> None:
    assert duckdb_value_sql(column, "x") == sql


def test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases(tmp_path: Path) -> None:
    rows = hard_rows(DAY)
    path = tmp_path / "part-0.parquet"
    write_with_duckdb(path, rows)

    assert duckdb_digest(BARS, [path]) == reference_digest(BARS, rows)


def test_a_rounding_tie_rounds_away_from_zero(tmp_path: Path) -> None:
    path = tmp_path / "part-0.parquet"
    write_with_duckdb(path, hard_rows(DAY)[:1])

    # 0.03125 at four decimals is 312.5, which encodes as 313 rather than an even 312.
    assert _encoded_line(path).split("|")[2] == "313"


def test_a_file_duckdb_cannot_read_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "part-0.parquet"
    path.write_bytes(b"not parquet")

    with pytest.raises(ArchiveError, match="duckdb could not digest 'bars'"):
        duckdb_digest(BARS, [path])


def test_a_manifest_round_trip_keeps_its_bytes(tmp_path: Path) -> None:
    entry = PartitionEntry(
        rows=5,
        watermark="1767346261000",
        checksum="0" * 32,
        files=(PartitionFile(path="part-0.parquet", size=1234),),
    )
    manifest = evolve(empty_manifest(BARS, SOURCE), partitions={"2026-01-02": entry})
    path = tmp_path / "_manifest.json"

    write_manifest(path, manifest)
    reread = read_manifest(path)

    assert reread == manifest
    assert path.read_bytes() == manifest_bytes(manifest)
    assert manifest_bytes(reread) == manifest_bytes(manifest)
    assert [item.name for item in tmp_path.iterdir()] == ["_manifest.json"]


def test_an_absent_manifest_reads_as_none(tmp_path: Path) -> None:
    assert read_manifest(tmp_path / "_manifest.json") is None


def test_a_file_that_is_not_a_manifest_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "_manifest.json"
    path.write_text('{"dataset": "bars"}\n', encoding="utf-8")

    with pytest.raises(ArchiveError, match="is not a readable manifest"):
        read_manifest(path)


def test_a_count_that_is_not_an_integer_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "_manifest.json"
    write_manifest(path, empty_manifest(BARS, SOURCE))
    text = path.read_text(encoding="utf-8").replace(
        '"partitions": {}',
        '"partitions": {"2026-01-02":'
        ' {"checksum": "", "files": [], "rows": true, "watermark": ""}}',
    )
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ArchiveError, match="True is not an integer"):
        read_manifest(path)


def test_a_failed_manifest_write_leaves_the_old_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "_manifest.json"
    write_manifest(path, empty_manifest(BARS, SOURCE))
    before = path.read_bytes()

    def _fail(_descriptor: int) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("os.fsync", _fail)
    entry = PartitionEntry(rows=1, watermark="1", checksum="c", files=())
    with pytest.raises(OSError, match="disk full"):
        write_manifest(path, evolve(empty_manifest(BARS, SOURCE), partitions={"2026-01-02": entry}))

    assert path.read_bytes() == before
    assert [item.name for item in tmp_path.iterdir()] == ["_manifest.json"]


def test_a_manifest_written_for_another_declaration_is_refused() -> None:
    other = ArchiveDataset(
        name="bars",
        partition_column="dt",
        columns=BARS.columns[:2],
        order=BARS.order,
        watermark=BARS.watermark,
    )

    check_manifest(empty_manifest(BARS, SOURCE), BARS)
    with pytest.raises(ArchiveError, match="written for another declaration"):
        check_manifest(empty_manifest(other, SOURCE), BARS)


# ============================================================================
# Private Helpers
# ============================================================================


def _encoded_line(path: Path) -> str:
    """Return the encoded text of the first row of a BARS file, read with DuckDB."""
    import duckdb  # noqa: PLC0415 - present in every test environment

    from di_effect_data.io.storage.archive.encoding import duckdb_row_sql  # noqa: PLC0415

    connection = duckdb.connect()
    try:
        row = connection.execute(
            f"SELECT {duckdb_row_sql(BARS)} FROM read_parquet('{path}')"  # noqa: S608
        ).fetchone()
    finally:
        connection.close()
    assert row is not None
    return str(row[0])
