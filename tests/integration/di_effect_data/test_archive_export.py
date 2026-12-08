"""Integration tests for the archive lake's export with the real pyarrow.

The export's logic is covered by its unit tests with pyarrow replaced. These tests prove what only
the library can: that its files carry the declared types, that a Hive-aware reader types the day
as a date, and that writing the same rows twice yields the same bytes. The default test
environment has no pyarrow, so they run in the ``services`` session and report skipped elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import duckdb
import pytest

# The extra is optional, so the module imports without it and the marker below skips the tests. A
# module-level `importorskip` would instead record a collection error, whose entry the JUnit report
# and pytest's own event stream name differently.
try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover - the extra is optional
    pa = None
    pq = None

from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.export import export_archive
from di_effect_data.io.storage.archive.reconcile import reconcile_archive
from tests._archive import BARS
from tests._archive import MemorySource
from tests._archive import archive_tree
from tests._archive import hard_rows
from tests._archive import published_file

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(pa is None, reason="install the data package's archive extra to run"),
]

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)


def _arrow(rows: list[dict[str, object]], schema: object) -> object:
    """Return rows as an Arrow table of the given schema."""
    return pa.Table.from_pylist(rows, schema=schema)


# ============================================================================
# Tests
# ============================================================================


def test_the_files_carry_the_declared_types(tmp_path: Path) -> None:
    export_archive(BARS, MemorySource(_arrow, (FIRST,)), tmp_path, through=FIRST)

    schema = pq.read_schema(published_file(tmp_path, FIRST))

    assert schema.equals(BARS.arrow_schema())
    assert schema.field("volume").type == pa.int64()
    assert reconcile_archive(BARS, tmp_path).clean


def test_a_reader_with_hive_partitioning_reads_the_day_as_a_date(tmp_path: Path) -> None:
    export_archive(BARS, MemorySource(_arrow, (FIRST, SECOND)), tmp_path, through=SECOND)
    pattern = str(tmp_path / "bars" / "*" / "*.parquet")
    scan = f"read_parquet('{pattern}', hive_partitioning = true)"

    connection = duckdb.connect()
    try:
        kind = connection.execute(f"SELECT DISTINCT typeof(dt) FROM {scan}").fetchall()  # noqa: S608
        count = connection.execute(
            f"SELECT count(*) FROM {scan} WHERE dt = DATE '2026-01-05'"  # noqa: S608
        ).fetchone()
    finally:
        connection.close()

    assert kind == [("DATE",)]
    assert count == (len(hard_rows(SECOND)),)


def test_a_repeated_export_after_repair_writes_the_same_bytes(tmp_path: Path) -> None:
    source = MemorySource(_arrow, (FIRST, SECOND))
    export_archive(BARS, source, tmp_path, through=SECOND)
    before = archive_tree(tmp_path)
    published_file(tmp_path, FIRST).write_bytes(b"\x00" * 64)

    assert not reconcile_archive(BARS, tmp_path).clean
    export_archive(BARS, source, tmp_path, through=SECOND)

    after = archive_tree(tmp_path)
    assert {
        name: data for name, data in after.items() if not name.startswith("_quarantine")
    } == before


def test_a_table_with_another_arrow_type_is_refused(tmp_path: Path) -> None:
    source = MemorySource(_arrow, (FIRST,))
    source.schema = BARS.arrow_schema().set(1, pa.field("ts", pa.timestamp("us")))

    with pytest.raises(ArchiveError, match="the source returned schema"):
        export_archive(BARS, source, tmp_path, through=FIRST)

    assert archive_tree(tmp_path) == {}
