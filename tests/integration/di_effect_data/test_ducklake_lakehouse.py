"""Acceptance of the lakehouse export, raw landing and warm-back against a real DuckLake catalog.

They run only when a catalog and a data directory are named in the environment, as the other
DuckLake integration tests do. The export and raw landing read a warehouse held in a DuckDB
temporary table, so every statement they and the warm-back issue is DuckLake's own.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import date
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest
from attrs import evolve

# The extras are optional, so the module imports without them and the marker below skips the
# tests. A module-level `importorskip` would instead record a collection error.
try:
    import duckdb
    import pyarrow as pa
except ImportError:  # pragma: no cover - the extras are optional
    duckdb = None
    pa = None

import di_effect_data.io.storage.ducklake as ducklake_module
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.export import MANIFEST_TABLE
from di_effect_data.io.storage.lakehouse.export import LakeExport
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.io.storage.lakehouse.landing import RawLanding
from di_effect_data.io.storage.lakehouse.landing import RawManifestRevision
from di_effect_data.io.storage.lakehouse.landing import lake_raw_manifest
from di_effect_data.io.storage.lakehouse.landing import land_raw_ods
from di_effect_data.io.storage.lakehouse.warmback import WarmBack
from di_effect_data.io.storage.lakehouse.warmback import warm_back
from tests._factories import repository_root
from tests._lakehouse import BARS
from tests._lakehouse import SOURCE_TYPES
from tests._lakehouse import hard_rows
from tests._lakehouse import reference_stamp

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

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)
ADDED = {
    "symbol": "601318.SH",
    "ts": None,
    "price": None,
    "ratio": 0.5,
    "volume": 1,
    "note": "added",
    "flagged": False,
    "trade_day": SECOND,
    "dt": SECOND,
}

# Each contender lands the same new object for one day, starting together, then reports what its
# landing did. The catalog and the data directory reach it through the environment.
_LAND_CHILD = """
import json, os, sys, time
from datetime import date
from pathlib import Path

from attrs import evolve

from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.lakehouse.landing import land_raw_ods
from tests._lakehouse import BARS, SOURCE_TYPES, hard_rows

dataset, day_text, fingerprint, barrier, name = sys.argv[1:6]
dataset = evolve(BARS, namespace="raw", name=dataset)
day = date.fromisoformat(day_text)
connection = connect_ducklake(
    catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
    data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
)
rows = hard_rows(day)[:3]
columns = list(SOURCE_TYPES)
select = ", ".join(f'CAST(? AS {kind}) AS "{column}"' for column, kind in SOURCE_TYPES.items())
parameters = [row[column] for row in rows for column in columns]
connection.execute(
    "CREATE TEMP TABLE _land_source AS "
    + " UNION ALL ".join(f"SELECT {select}" for _ in rows),
    parameters,
)
root = Path(barrier)
(root / name).touch()
deadline = time.monotonic() + 60
while len(list(root.iterdir())) < 2 and time.monotonic() < deadline:
    time.sleep(0.05)
landing = land_raw_ods(
    connection, dataset, connection.sql("SELECT * FROM _land_source"), day=day,
    fingerprint=fingerprint,
)
connection.close()
print(json.dumps({"written": landing.written, "revision": landing.revision, "rows": landing.rows}))
"""
CHILD_TIMEOUT_SECONDS = 120


# ============================================================================
# Fakes
# ============================================================================


class WarehouseSource:
    """A warehouse held in a DuckDB temporary table, returning relations in the source types."""

    def __init__(self, connection: object, dataset: LakeDataset, days: Sequence[date]) -> None:
        self._connection = connection
        self._name = f"_lakehouse_it_src_{uuid4().hex[:10]}"
        self._names = [column.name for column in dataset.columns]
        self.rows: dict[date, list[dict[str, object]]] = {day: hard_rows(day) for day in days}
        definitions = ", ".join(f'"{name}" {SOURCE_TYPES[name]}' for name in self._names)
        self._run(f"CREATE TEMP TABLE {self._name} ({definitions})")
        for rows in self.rows.values():
            for row in rows:
                self.append(row)

    def append(self, row: Mapping[str, object]) -> None:
        """Insert one row into the source table."""
        placeholders = ", ".join("?" for _ in self._names)
        self._run(
            f"INSERT INTO {self._name} VALUES ({placeholders})",
            [row[name] for name in self._names],
        )

    def describe(self) -> Mapping[str, str]:
        return {"engine": "duckdb-table", "version": "1"}

    def partitions(self, dataset: LakeDataset, through: date) -> Sequence[date]:
        return [day for day in self.rows if day <= through]

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        columns = ", ".join(f'"{name}"' for name in self._names)
        return self._connection.sql(  # type: ignore[attr-defined]
            f"SELECT {columns} FROM {self._name} WHERE dt = DATE '{day.isoformat()}'"
        )

    def _run(self, statement: str, parameters: Sequence[object] = ()) -> None:
        self._connection.execute(statement, list(parameters))  # type: ignore[attr-defined]


class ArrowTarget:
    """A holder that keeps the Arrow table the lake hands it and the marks it recorded."""

    def __init__(self) -> None:
        self.tables: dict[date, object] = {}
        self.marks: dict[date, str] = {}
        self.fingerprints: dict[date, str] = {}
        self.loads: list[date] = []

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        if day not in self.marks:
            return None
        return self.marks[day], self.fingerprints[day]

    def load(self, dataset: LakeDataset, day: date, rows: object) -> object:
        table = rows.to_arrow_table()  # type: ignore[attr-defined]
        self.tables[day] = table
        self.loads.append(day)
        return table

    def record(
        self,
        dataset: LakeDataset,
        day: date,
        *,
        high_water_mark: str,
        fingerprint: str,
    ) -> None:
        self.marks[day] = high_water_mark
        self.fingerprints[day] = fingerprint


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake() -> Iterator[tuple[object, LakeDataset, Path]]:
    """Return an open connection, a fresh declaration name and the data directory."""
    data = Path(os.environ["DI_EFFECT_DUCKLAKE_DATA"])
    connection = ducklake_module.connect_ducklake(
        catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
        data_path=str(data),
    )
    dataset = evolve(BARS, name=f"bars_{uuid4().hex[:10]}")
    try:
        yield connection, dataset, data
    finally:
        connection.close()


def _snapshot(connection: object) -> int:
    """Return the catalog's latest snapshot id."""
    return int(connection.execute("SELECT max(snapshot_id) FROM lake.snapshots()").fetchone()[0])


def _count(connection: object, dataset: LakeDataset, day: date, snapshot: int | None = None) -> int:
    pin = "" if snapshot is None else f" AT (VERSION => {snapshot})"
    return int(
        connection.execute(
            f"SELECT count(*) FROM lake.{dataset.qualified}{pin}"
            f" WHERE dt = DATE '{day.isoformat()}'"
        ).fetchone()[0]
    )


def _manifest(
    connection: object, dataset: LakeDataset, snapshot: int | None = None
) -> list[tuple[object, ...]]:
    pin = "" if snapshot is None else f" AT (VERSION => {snapshot})"
    return connection.execute(
        f"SELECT partition_day, revision, rows, high_water_mark, fingerprint"
        f" FROM lake.{MANIFEST_TABLE}{pin} WHERE dataset = ? ORDER BY partition_day, revision",
        [dataset.qualified],
    ).fetchall()


def _options(connection: object) -> dict[str, str]:
    return {
        str(row[0]): str(row[2])
        for row in connection.execute(
            "SELECT * FROM lake.options() WHERE scope = 'GLOBAL'"
        ).fetchall()
    }


# ============================================================================
# Tests
# ============================================================================


def test_each_exported_day_commits_its_data_and_manifest_in_one_snapshot(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, dataset, _data = lake
    source = WarehouseSource(connection, dataset, (FIRST, SECOND, TODAY))

    assert export_lake(connection, dataset, source, through=FIRST) == LakeExport(
        published=(FIRST,), unchanged=()
    )
    first = _snapshot(connection)
    assert _count(connection, dataset, FIRST) == 5
    stamp = reference_stamp(dataset, hard_rows(FIRST))
    assert _manifest(connection, dataset) == [
        (FIRST, 1, 5, stamp.high_water_mark, stamp.fingerprint)
    ]

    assert export_lake(connection, dataset, source, through=SECOND) == LakeExport(
        published=(SECOND,), unchanged=(FIRST,)
    )
    second = _snapshot(connection)
    assert second > first
    assert _count(connection, dataset, SECOND) == 5
    assert [row[0] for row in _manifest(connection, dataset)] == [FIRST, SECOND]

    # The earlier snapshot keeps the one day it committed, and the later one holds both.
    assert [row[0] for row in _manifest(connection, dataset, snapshot=first)] == [FIRST]
    assert _count(connection, dataset, SECOND, snapshot=first) == 0
    assert [row[0] for row in _manifest(connection, dataset, snapshot=second)] == [FIRST, SECOND]


def test_the_write_discipline_options_and_partitioning_hold(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, dataset, data = lake
    source = WarehouseSource(connection, dataset, (FIRST, SECOND))

    export_lake(connection, dataset, source, through=SECOND)

    options = _options(connection)
    assert options["data_inlining_row_limit"] == "0"
    assert options["expire_older_than"] == "3650 days"
    partitions = sorted(
        path.parent.name
        for path in (data / "curated" / dataset.name).rglob("dt=*/ducklake-*.parquet")
    )
    assert partitions == ["dt=2026-01-02", "dt=2026-01-05"]
    files = connection.execute(
        f"SELECT count(*) FROM ducklake_list_files('lake', '{dataset.name}', schema => 'curated')"
    ).fetchone()[0]
    assert files == 2


def test_a_repeat_export_writes_nothing_and_a_new_row_appends_a_revision(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, dataset, _data = lake
    source = WarehouseSource(connection, dataset, (FIRST, SECOND))
    export_lake(connection, dataset, source, through=SECOND)
    before = _snapshot(connection)

    assert export_lake(connection, dataset, source, through=SECOND) == LakeExport(
        published=(), unchanged=(FIRST, SECOND)
    )
    assert _snapshot(connection) == before

    added = {**ADDED, "ts": hard_rows(SECOND)[0]["ts"].replace(hour=10)}  # type: ignore[union-attr]
    source.rows[SECOND].append(added)
    source.append(added)
    stamp = reference_stamp(dataset, source.rows[SECOND])

    assert export_lake(connection, dataset, source, through=SECOND, days=[SECOND]) == LakeExport(
        published=(SECOND,), unchanged=()
    )
    assert _count(connection, dataset, SECOND) == 6
    assert _count(connection, dataset, SECOND, snapshot=before) == 5
    latest = [row for row in _manifest(connection, dataset) if row[0] == SECOND]
    assert latest[-1] == (SECOND, 2, 6, stamp.high_water_mark, stamp.fingerprint)


def test_a_changed_exported_row_is_refused_and_the_catalog_is_unchanged(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, dataset, _data = lake
    source = WarehouseSource(connection, dataset, (FIRST, SECOND))
    export_lake(connection, dataset, source, through=SECOND)
    before = _snapshot(connection)
    connection.execute(
        f"UPDATE {source._name} SET volume = 999"  # noqa: SLF001 - the test owns the source
        " WHERE symbol = '000001.SZ' AND volume = 100"
    )

    with pytest.raises(LakeError, match="changed or removed 1 rows of an exported partition"):
        export_lake(connection, dataset, source, through=SECOND, days=[SECOND])

    assert _snapshot(connection) == before
    assert _count(connection, dataset, SECOND) == 5


def test_warm_back_from_a_pinned_snapshot_loads_once_and_skips_on_repeat(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, dataset, _data = lake
    source = WarehouseSource(connection, dataset, (FIRST, SECOND))
    export_lake(connection, dataset, source, through=SECOND)
    pinned = _snapshot(connection)
    added = {**ADDED, "ts": hard_rows(SECOND)[0]["ts"].replace(hour=10)}  # type: ignore[union-attr]
    source.rows[SECOND].append(added)
    source.append(added)
    export_lake(connection, dataset, source, through=SECOND, days=[SECOND])
    target = ArrowTarget()

    first = warm_back(connection, dataset, target, through=SECOND, snapshot=pinned)

    assert first == WarmBack(loaded=(FIRST, SECOND), unchanged=())
    assert target.loads == [FIRST, SECOND]
    assert target.marks == {
        FIRST: reference_stamp(dataset, hard_rows(FIRST)).high_water_mark,
        SECOND: reference_stamp(dataset, source.rows[SECOND][:5]).high_water_mark,
    }
    second = target.tables[SECOND]
    assert second.num_rows == 5
    stamp_type = second.schema.field("ts").type
    assert pa.types.is_timestamp(stamp_type)
    assert stamp_type.tz is not None
    assert second.column("ts").to_pylist()[:1] == [datetime(2026, 1, 5, 1, 30, tzinfo=UTC)]
    assert second.schema.field("price").type == pa.decimal128(18, 4)

    again = warm_back(connection, dataset, target, through=SECOND, snapshot=pinned)

    assert again == WarmBack(loaded=(), unchanged=(FIRST, SECOND))
    assert target.loads == [FIRST, SECOND]

    # The current state adds the appended row of the second day.
    current = warm_back(connection, dataset, target, through=SECOND)

    assert current == WarmBack(loaded=(SECOND,), unchanged=(FIRST,))
    assert target.tables[SECOND].num_rows == 6


def test_a_raw_day_lands_once_per_fingerprint(
    lake: tuple[object, LakeDataset, Path],
) -> None:
    connection, _curated, _data = lake
    raw = evolve(BARS, namespace="raw", name=f"raw_bars_{uuid4().hex[:10]}")
    source = WarehouseSource(connection, raw, (FIRST, SECOND))
    stamp = reference_stamp(raw, hard_rows(FIRST))
    landing = land_raw_ods(
        connection, raw, source.fetch(raw, FIRST), day=FIRST, fingerprint="object-1"
    )

    assert landing == RawLanding(written=True, revision=1, rows=5)
    assert _count(connection, raw, FIRST) == 5
    assert lake_raw_manifest(connection, raw) == (
        RawManifestRevision(raw.qualified, FIRST, 1, 5, "object-1"),
    )
    partition = f"SELECT * FROM lake.{raw.qualified} WHERE dt = DATE '{FIRST.isoformat()}'"
    assert duckdb_stamp(connection, raw, f"({partition})") == stamp
    before = _snapshot(connection)

    again = land_raw_ods(
        connection, raw, source.fetch(raw, FIRST), day=FIRST, fingerprint="object-1"
    )

    assert again == RawLanding(written=False, revision=1, rows=0)
    assert _snapshot(connection) == before
    assert _count(connection, raw, FIRST) == 5
    assert len(lake_raw_manifest(connection, raw)) == 1


def test_two_landings_of_one_object_leave_it_once(
    lake: tuple[object, LakeDataset, Path],
    tmp_path: Path,
) -> None:
    connection, _curated, _data = lake
    raw = evolve(BARS, namespace="raw", name=f"raw_bars_{uuid4().hex[:10]}")
    source = WarehouseSource(connection, raw, (FIRST,))
    land_raw_ods(connection, raw, source.fetch(raw, FIRST), day=FIRST, fingerprint="seed")
    barrier = tmp_path / "barrier"
    barrier.mkdir()

    contenders = [
        subprocess.Popen(
            [
                sys.executable,
                "-c",
                _LAND_CHILD,
                raw.name,
                FIRST.isoformat(),
                "object-2",
                str(barrier),
                name,
            ],
            cwd=repository_root(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for name in ("a", "b")
    ]
    outcomes: list[dict[str, object]] = []
    try:
        for process in contenders:
            output, errors = process.communicate(timeout=CHILD_TIMEOUT_SECONDS)
            assert process.returncode == 0, errors
            outcomes.append(json.loads(output.strip().splitlines()[-1]))
    finally:
        for process in contenders:
            if process.poll() is None:
                process.kill()
                process.wait()

    assert sorted(outcome["written"] for outcome in outcomes) == [False, True]
    assert [outcome["revision"] for outcome in outcomes] == [2, 2]
    assert sorted(outcome["rows"] for outcome in outcomes) == [0, 3]
    assert _count(connection, raw, FIRST) == 3
    assert [(r.revision, r.rows, r.fingerprint) for r in lake_raw_manifest(connection, raw)] == [
        (1, 5, "seed"),
        (2, 3, "object-2"),
    ]
