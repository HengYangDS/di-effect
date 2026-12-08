"""Integration tests for the DuckLake research-dataset helpers.

They run only when a catalog and a data directory are named in the environment, so the default
check stays offline. `DI_EFFECT_DUCKLAKE_CATALOG` holds a DuckLake catalog connection string and
`DI_EFFECT_DUCKLAKE_DATA` a directory the catalog's data files are written under.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

# The extras are optional, so the module imports without them and the marker below skips the
# tests. A module-level `importorskip` would instead record a collection error, whose entry the
# JUnit report and pytest's own event stream name differently.
try:
    import duckdb
    import pyarrow as pa
except ImportError:  # pragma: no cover - the extras are optional
    duckdb = None
    pa = None

import di_effect_data.io.storage.ducklake as ducklake_module

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        duckdb is None or pa is None,
        reason="install the duckdb and pyarrow extras to run",
    ),
    pytest.mark.skipif(
        not (
            os.environ.get("DI_EFFECT_DUCKLAKE_CATALOG")
            and os.environ.get("DI_EFFECT_DUCKLAKE_DATA")
        ),
        reason="set DI_EFFECT_DUCKLAKE_CATALOG and DI_EFFECT_DUCKLAKE_DATA to run",
    ),
]

_FIRST = [
    {"dt": date(2026, 1, 2), "symbol": "600000.SH", "value": 0.31},
    {"dt": date(2026, 1, 5), "symbol": "000001.SZ", "value": 0.12},
]
_SECOND = [
    {"dt": date(2026, 1, 2), "symbol": "600000.SH", "value": 0.44},
    {"dt": date(2026, 1, 5), "symbol": "000001.SZ", "value": 0.90},
]
_BULK_ROWS = 50_000

# ============================================================================
# Fixtures
# ============================================================================


def _run(connection: object, statement: str) -> None:
    """Run one statement on a connection the fixture holds as an object."""
    execute = getattr(connection, "execute", None)
    assert callable(execute)
    execute(statement)


@pytest.fixture
def lake() -> Iterator[tuple[object, str, Path]]:
    """Return an open connection, a fresh dataset name, and the data directory."""
    data = Path(os.environ["DI_EFFECT_DUCKLAKE_DATA"])
    connection = ducklake_module.connect_ducklake(
        catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
        data_path=str(data),
    )
    try:
        yield connection, f"factor_{uuid4().hex[:10]}", data
    finally:
        connection.close()


# ============================================================================
# Tests
# ============================================================================


def test_a_write_is_read_back(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake

    written = ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )

    rows = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    assert written == len(_FIRST)
    assert sorted(rows, key=lambda row: row["symbol"]) == sorted(
        _FIRST, key=lambda row: row["symbol"]
    )


def test_an_appended_write_adds_rows(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )

    written = ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SECOND[:1])
    )

    assert written == 1
    assert ducklake_module.read_ducklake_dataset(connection, dataset).num_rows == 3


def test_an_earlier_snapshot_is_unchanged_by_a_later_write(
    lake: tuple[object, str, Path],
) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )
    first = ducklake_module.list_ducklake_snapshots(connection)[-1]

    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SECOND), mode="replace"
    )

    pinned = ducklake_module.read_ducklake_dataset(
        connection, dataset, snapshot=first.snapshot_id
    ).to_pylist()
    current = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    assert sorted(row["value"] for row in pinned) == sorted(row["value"] for row in _FIRST)
    assert sorted(row["value"] for row in current) == sorted(row["value"] for row in _SECOND)


def test_a_snapshot_can_be_named_by_time(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )
    first = ducklake_module.list_ducklake_snapshots(connection)[-1]
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SECOND), mode="replace"
    )

    by_time = ducklake_module.read_ducklake_dataset(
        connection, dataset, as_of=first.snapshot_time
    ).to_pylist()
    by_id = ducklake_module.read_ducklake_dataset(
        connection, dataset, snapshot=first.snapshot_id
    ).to_pylist()

    assert by_time == by_id


def test_an_unknown_snapshot_is_refused(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )

    with pytest.raises(ducklake_module.DuckLakeError) as raised:
        ducklake_module.read_ducklake_dataset(connection, dataset, snapshot=10_000_000)

    assert "10000000" in str(raised.value)


def test_schema_evolution_preserves_an_earlier_snapshot(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )
    first = ducklake_module.list_ducklake_snapshots(connection)[-1]

    _run(connection, f"ALTER TABLE lake.{dataset} ADD COLUMN source VARCHAR")
    _run(connection, f"UPDATE lake.{dataset} SET source = 'pilot'")

    pinned = ducklake_module.read_ducklake_dataset(connection, dataset, snapshot=first.snapshot_id)
    exposed = pinned.column("source").to_pylist() if "source" in pinned.column_names else []
    assert all(value is None for value in exposed)
    assert pinned.num_rows == len(_FIRST)


def test_a_small_dataset_is_held_inside_the_catalog(lake: tuple[object, str, Path]) -> None:
    connection, dataset, data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )

    dataset_dir = data / "main" / dataset
    files = sorted(dataset_dir.rglob("*.parquet")) if dataset_dir.exists() else []
    assert files == []
    assert ducklake_module.read_ducklake_dataset(connection, dataset).num_rows == len(_FIRST)


def test_a_data_file_is_readable_without_the_catalog(lake: tuple[object, str, Path]) -> None:
    connection, dataset, data = lake
    bulk = pa.table(
        {
            "dt": [date(2026, 2, 1)] * _BULK_ROWS,
            "symbol": [f"S{index:06d}" for index in range(_BULK_ROWS)],
            "value": [float(index) for index in range(_BULK_ROWS)],
        }
    )
    ducklake_module.write_ducklake_dataset(connection, dataset, bulk, mode="replace")

    files = sorted((data / "main" / dataset).rglob("*.parquet"))
    assert files, "a dataset this size should have been written as files"

    plain = duckdb.connect()
    try:
        count = plain.execute(f"SELECT count(*) FROM read_parquet('{files[0]}')").fetchone()[0]
    finally:
        plain.close()
    assert count > 0
