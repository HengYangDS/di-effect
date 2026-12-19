"""Tests for the archive lake's export, with pyarrow replaced by a double writing through DuckDB.

The default test environment has no pyarrow. The double stands in for the library alone: the
export's staging, verification, publishing and manifest run for real, and DuckDB writes and
re-reads the Parquet files. `tests/integration/di_effect_data/test_archive_export.py` repeats what
only the real library can prove.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from pathlib import Path

import pytest

import di_effect_data.io.storage.archive.dataset as dataset_module
import di_effect_data.io.storage.archive.export as export_module
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.io.storage.archive.export import export_archive
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import hold_dataset
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.reconcile import reconcile_archive
from tests._archive import BARS
from tests._archive import MemorySource
from tests._archive import archive_tree
from tests._archive import hard_rows
from tests._archive import published_file
from tests._archive import reference_digest
from tests._archive import write_with_duckdb

# ============================================================================
# Fakes
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)
DECLARED = "declared schema"


class FakeSchema:
    def __init__(self, value: object) -> None:
        self.value = value

    def equals(self, other: object) -> bool:
        return self.value == other

    def __repr__(self) -> str:
        return repr(self.value)


class FakeTable:
    def __init__(self, rows: list[dict[str, object]], schema: object) -> None:
        self.rows = rows
        self.schema = FakeSchema(schema)

    def replace_schema_metadata(self, _metadata: object) -> FakeTable:
        return self


class FakeParquet:
    @staticmethod
    def write_table(table: FakeTable, path: Path) -> None:
        write_with_duckdb(path, table.rows)


class FakeArrow:
    """Builds every schema as the same marker; each Arrow type is its own name."""

    def __getattr__(self, name: str) -> object:
        return lambda *_arguments: name

    def schema(self, _fields: object) -> str:
        return DECLARED


class FakeOptional:
    def require(self, _feature: str = "") -> object:
        return FakeArrow()


class NonKeySource(MemorySource):
    """A warehouse whose digest refuses one day because its order is not a key."""

    refused: date | None = None

    def digest(self, dataset: ArchiveDataset, day: date) -> PartitionDigest:
        if day == self.refused:
            raise ArchiveError(f"bars {day.isoformat()} order is not a key")
        return super().digest(dataset, day)


@pytest.fixture
def source(monkeypatch: pytest.MonkeyPatch) -> MemorySource:
    """Return an in-memory warehouse of three days, with pyarrow replaced by doubles."""
    monkeypatch.setattr(dataset_module, "_PYARROW", FakeOptional())
    monkeypatch.setattr(export_module, "_parquet", FakeParquet)
    return MemorySource(FakeTable, (FIRST, SECOND, TODAY))


# ============================================================================
# Tests
# ============================================================================


def test_closed_days_are_published_and_listed(source: MemorySource, tmp_path: Path) -> None:
    result = export_archive(BARS, source, tmp_path, through=SECOND)

    assert result.published == (FIRST, SECOND)
    manifest = read_manifest(tmp_path / "bars" / MANIFEST)
    assert manifest is not None
    assert manifest.partitions["2026-01-02"].digest() == reference_digest(BARS, hard_rows(FIRST))
    assert manifest.source == {"engine": "memory", "version": "1"}
    assert sorted(archive_tree(tmp_path)) == [
        "_manifest.json",
        "dt=2026-01-02/part-0.parquet",
        "dt=2026-01-05/part-0.parquet",
    ]


def test_a_failure_while_staging_leaves_the_archive_unchanged(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    export_archive(BARS, source, tmp_path, through=FIRST)
    before = archive_tree(tmp_path)
    source.fail_fetch = TODAY

    with pytest.raises(ConnectionError):
        export_archive(BARS, source, tmp_path, through=TODAY)

    assert archive_tree(tmp_path) == before


def test_a_failure_while_publishing_leaves_the_manifest_unchanged(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    export_archive(BARS, source, tmp_path, through=FIRST)
    (tmp_path / "bars" / "dt=2026-01-05").write_bytes(b"not a directory")
    before = archive_tree(tmp_path)

    with pytest.raises(OSError):
        export_archive(BARS, source, tmp_path, through=SECOND)

    assert archive_tree(tmp_path) == before


def test_a_staged_file_that_disagrees_with_the_warehouse_is_not_published(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    source.wrong_digest = SECOND

    with pytest.raises(ArchiveError, match="2026-01-05: the staged file reads as"):
        export_archive(BARS, source, tmp_path, through=SECOND)

    assert archive_tree(tmp_path) == {}


def test_a_day_without_rows_is_refused(source: MemorySource, tmp_path: Path) -> None:
    source.rows[FIRST] = []

    with pytest.raises(ArchiveError, match="2026-01-02: the warehouse holds no rows"):
        export_archive(BARS, source, tmp_path, through=FIRST)


def test_a_repeated_export_leaves_the_files_and_manifest_unchanged(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    export_archive(BARS, source, tmp_path, through=SECOND)
    before = archive_tree(tmp_path)

    again = export_archive(BARS, source, tmp_path, through=SECOND, days=[SECOND, FIRST, FIRST])

    assert (again.published, again.unchanged) == ((), (FIRST, SECOND))
    assert archive_tree(tmp_path) == before
    assert export_archive(BARS, source, tmp_path, through=SECOND).published == ()
    assert archive_tree(tmp_path) == before


def test_a_changed_published_day_is_refused(source: MemorySource, tmp_path: Path) -> None:
    export_archive(BARS, source, tmp_path, through=SECOND)
    before = archive_tree(tmp_path)
    source.rows[SECOND].append({**source.rows[SECOND][0], "instrument": "601318.SH"})

    with pytest.raises(ArchiveError, match="2026-01-05: the warehouse changed a published"):
        export_archive(BARS, source, tmp_path, through=SECOND, days=[SECOND])

    assert archive_tree(tmp_path) == before


def test_no_day_after_the_last_closed_one_is_exported(source: MemorySource, tmp_path: Path) -> None:
    result = export_archive(BARS, source, tmp_path, through=SECOND)

    assert TODAY not in result.published
    assert sorted(path.name for path in (tmp_path / "bars").glob("dt=*")) == sorted(
        partition_name(BARS, day) for day in (FIRST, SECOND)
    )
    with pytest.raises(ArchiveError, match=r"\['2026-01-06'\] are after 2026-01-05"):
        export_archive(BARS, source, tmp_path, through=SECOND, days=[TODAY])


def test_a_quarantined_day_is_exported_again(source: MemorySource, tmp_path: Path) -> None:
    export_archive(BARS, source, tmp_path, through=SECOND)
    path = published_file(tmp_path, FIRST)
    original = path.read_bytes()
    half = len(original) // 2
    path.write_bytes(original[:half] + b"\xff" * (len(original) - half))

    assert not reconcile_archive(BARS, tmp_path).clean
    repaired = export_archive(BARS, source, tmp_path, through=SECOND)

    assert repaired.published == (FIRST,)
    assert path.read_bytes() == original
    assert reconcile_archive(BARS, tmp_path).clean


def test_an_unlisted_directory_left_by_a_crash_is_replaced(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    leftover = published_file(tmp_path, FIRST).parent
    leftover.mkdir(parents=True)
    (leftover / "part-0.parquet").write_bytes(b"half written")
    (leftover / "part-1.parquet").write_bytes(b"stray")

    export_archive(BARS, source, tmp_path, through=FIRST)

    assert sorted(path.name for path in leftover.iterdir()) == ["part-0.parquet"]
    assert reconcile_archive(BARS, tmp_path).clean


def test_a_table_with_another_schema_is_refused(source: MemorySource, tmp_path: Path) -> None:
    source.schema = "another schema"

    with pytest.raises(ArchiveError, match="the source returned schema 'another schema'"):
        export_archive(BARS, source, tmp_path, through=FIRST)

    assert archive_tree(tmp_path) == {}


def test_a_day_whose_order_is_not_a_key_is_refused(tmp_path: Path) -> None:
    refusing = NonKeySource(FakeTable, (FIRST, SECOND, TODAY))
    refusing.refused = FIRST

    with pytest.raises(ArchiveError, match=r"2026-01-02.*order is not a key"):
        export_archive(BARS, refusing, tmp_path, through=SECOND)

    assert archive_tree(tmp_path) == {}


def test_a_hive_read_types_the_partition_column_as_a_date(
    source: MemorySource,
    tmp_path: Path,
) -> None:
    import duckdb  # noqa: PLC0415 - present in the archive test environment, loaded where used

    export_archive(BARS, source, tmp_path, through=SECOND)
    glob = str(tmp_path / "bars" / "*" / "*.parquet")
    connection = duckdb.connect()
    try:
        type_name = connection.execute(
            f"SELECT typeof(dt) FROM read_parquet('{glob}', hive_partitioning = true) LIMIT 1"
        ).fetchone()[0]
        count = connection.execute(
            f"SELECT count(*) FROM read_parquet('{glob}', hive_partitioning = true)"
            " WHERE dt = DATE '2026-01-02'"
        ).fetchone()[0]
        earliest = connection.execute(
            f"SELECT min(ts) FROM read_parquet('{glob}', hive_partitioning = true)"
            " WHERE dt = DATE '2026-01-02'"
        ).fetchone()[0]
    finally:
        connection.close()

    assert type_name == "DATE"
    assert count == len(hard_rows(FIRST))
    assert earliest == datetime(2026, 1, 2, 9, 30)


def test_a_held_dataset_is_refused_unchanged(source: MemorySource, tmp_path: Path) -> None:
    with hold_dataset(tmp_path, BARS), pytest.raises(ArchiveError, match="held by another"):
        export_archive(BARS, source, tmp_path, through=SECOND)

    assert archive_tree(tmp_path) == {}
