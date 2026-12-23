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
_REPLACEMENT = [
    {"dt": date(2026, 1, 2), "symbol": "600000.SH", "value": 0.77},
    {"dt": date(2026, 1, 2), "symbol": "000001.SZ", "value": 0.88},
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
    history = ducklake_module.list_ducklake_snapshots(connection)
    assert [item.snapshot_id for item in history] == sorted(item.snapshot_id for item in history)

    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SECOND), mode="replace"
    )
    history = ducklake_module.list_ducklake_snapshots(connection)
    assert [item.snapshot_id for item in history] == sorted(item.snapshot_id for item in history)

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
    assert sorted(row["value"] for row in by_time) == sorted(row["value"] for row in _FIRST)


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
    # The lakehouse writers turn inlining off for the whole catalog, which other tests share.
    _run(
        connection,
        f"CALL lake.set_option('data_inlining_row_limit', 10, table_name => '{dataset}')",
    )
    before = set(data.rglob("*.parquet"))
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SECOND), mode="append"
    )

    assert set(data.rglob("*.parquet")) - before == set()
    assert ducklake_module.read_ducklake_dataset(connection, dataset).num_rows == 4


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
        paths = ", ".join("'" + str(file).replace("'", "''") + "'" for file in files)
        count = plain.execute(f"SELECT count(*) FROM read_parquet([{paths}])").fetchone()[0]
    finally:
        plain.close()
    assert count == _BULK_ROWS


def test_a_second_catalog_is_reachable_without_a_code_change(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    catalog = f"ducklake:sqlite:{tmp_path / 'catalog.sqlite'}"
    prepared = duckdb.connect()
    try:
        prepared.execute("INSTALL ducklake; LOAD ducklake;")
        prepared.execute(f"ATTACH '{catalog}' AS prototype (DATA_PATH '{data}')")
        prepared.execute("CREATE TABLE prototype.marker (note VARCHAR)")
        prepared.execute("INSERT INTO prototype.marker VALUES ('prepared')")
    finally:
        prepared.close()
    connection = ducklake_module.connect_ducklake(
        catalog=catalog,
        data_path=str(data),
        alias="second",
    )
    try:
        written = ducklake_module.write_ducklake_dataset(
            connection,
            "second_catalog_dataset",
            pa.Table.from_pylist(_FIRST),
            mode="replace",
            alias="second",
        )
        rows = ducklake_module.read_ducklake_dataset(
            connection, "second_catalog_dataset", alias="second"
        )
        marker = ducklake_module.read_ducklake_dataset(connection, "marker", alias="second")
    finally:
        connection.close()

    assert written == len(_FIRST)
    assert sorted(row["symbol"] for row in rows.to_pylist()) == sorted(
        row["symbol"] for row in _FIRST
    )
    assert marker.to_pylist() == [{"note": "prepared"}]


def test_a_replaced_day_holds_only_the_new_rows(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )
    day = date(2026, 1, 2)
    others = sorted((row for row in _FIRST if row["dt"] != day), key=lambda row: row["symbol"])

    commit = ducklake_module.run_ducklake_transaction(
        connection,
        lambda open_lake: ducklake_module.replace_ducklake_partitions(
            open_lake,
            dataset,
            pa.Table.from_pylist(_REPLACEMENT),
            column="dt",
            values=[day],
        ),
    )

    rows = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    replaced = sorted((row for row in rows if row["dt"] == day), key=lambda row: row["symbol"])
    untouched = sorted((row for row in rows if row["dt"] != day), key=lambda row: row["symbol"])
    assert commit.attempts == 1
    assert replaced == sorted(_REPLACEMENT, key=lambda row: row["symbol"])
    assert untouched == others


def test_a_row_outside_the_named_partitions_is_refused(lake: tuple[object, str, Path]) -> None:
    connection, dataset, _data = lake
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_FIRST), mode="replace"
    )
    before = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    stray = [*_REPLACEMENT, {"dt": date(2026, 1, 5), "symbol": "600000.SH", "value": 0.5}]

    with pytest.raises(ValueError, match="dt"):
        ducklake_module.replace_ducklake_partitions(
            connection,
            dataset,
            pa.Table.from_pylist(stray),
            column="dt",
            values=[date(2026, 1, 2)],
        )

    after = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    assert sorted(after, key=lambda row: (row["dt"], row["symbol"])) == sorted(
        before, key=lambda row: (row["dt"], row["symbol"])
    )
