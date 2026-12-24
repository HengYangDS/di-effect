"""Acceptance of the research lake's daily bar factors job against a real DuckLake catalog.

The factored days come from the curated lake: each test exports bars into ``curated.bars`` with
the real export from a warehouse held in memory, and the job reads the export manifest and the
curated table itself. The job's own work creates a factor dataset, updates it with a new factor
version, reads its first state back by snapshot, adds one day alone, ignores an unlisted day,
refuses a damaged day, writes one day from two processes at once, commits a backfill in batches
within its bar budget, runs one day over the budget alone, keeps the batches before a failing
one, and records the input pin, source digest and factor version on each row.

They run only when a catalog and a data directory are named in the environment, as the storage
module's own DuckLake tests do.
"""

# ============================================================================
# Imports
# ============================================================================

import itertools
import json
import math
import os
import subprocess
import sys
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest

# The extras are optional, so the module imports without them and the marker below skips the
# tests, as in `tests/integration/di_effect_data/test_ducklake_dataset.py`.
try:
    import duckdb
    import pyarrow as pa
except ImportError:  # pragma: no cover - the extras are optional
    duckdb = None
    pa = None

import di_effect_data.io.storage.ducklake as ducklake_module
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import export_lake
from examples.data_platform.lakehouse.pipeline import BARS_LAKE
from examples.data_platform.research.pipeline import FactorWrite
from examples.data_platform.research.pipeline import ResearchSettings
from examples.data_platform.research.pipeline import run_bar_factors
from tests._factories import repository_root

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

INSTRUMENTS = ("000001.SZ", "000002.SZ", "600000.SH", "600036.SH")
MINUTES = 30
# Each test uses its own trading days, so the shared curated bars table never couples two tests.
LIFE_DAYS = (date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3))
NEW_DAY_DAYS = (date(2027, 1, 4), date(2027, 1, 5), date(2027, 1, 6))
DAMAGED_DAYS = (date(2027, 2, 1),)
UNLISTED_DAYS = (date(2027, 3, 1), date(2027, 3, 2))
RACE_DAYS = (date(2027, 4, 1), date(2027, 4, 2))
PIN_DAYS = (date(2027, 5, 3), date(2027, 5, 4))
PIN_NEW_DAYS = (date(2027, 5, 5),)
BATCH_DAYS = (
    date(2027, 6, 1),
    date(2027, 6, 2),
    date(2027, 6, 3),
    date(2027, 6, 4),
    date(2027, 6, 7),
)
BATCH_FAIL_DAYS = (date(2027, 7, 1), date(2027, 7, 2), date(2027, 7, 5))
CATALOG = "lake"
# Each contender runs the job's work, then waits until both have written before it commits. The
# catalog and the data directory reach it through the environment, never its command line.
_CHILD = """
import json, os, sys, time
from pathlib import Path

from di_effect_data.io.storage.ducklake import connect_ducklake, run_ducklake_transaction
from examples.data_platform.research.pipeline import derive_bar_factors

dataset, barrier, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
connection = connect_ducklake(
    catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
    data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
)

def work(lake):
    written = derive_bar_factors(lake, dataset=dataset, version="1")
    (barrier / name).touch()
    deadline = time.monotonic() + 60
    while len(list(barrier.iterdir())) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
    return written

commit = run_ducklake_transaction(connection, work)
connection.close()
print(json.dumps({"attempts": commit.attempts, "days": [d.isoformat() for d in commit.value.days]}))
"""
CHILD_TIMEOUT_SECONDS = 120


class MemoryBars:
    """The warehouse's minute bars, held in memory, returned in the source's own types."""

    def __init__(self, days: Sequence[date]) -> None:
        self.rows = {day: bars(day) for day in days}

    def describe(self) -> Mapping[str, str]:
        return {"engine": "memory", "version": "1"}

    def partitions(self, _dataset: object, through: date) -> Sequence[date]:
        return [day for day in self.rows if day <= through]

    def fetch(self, _dataset: object, day: date) -> object:
        return pa.Table.from_pylist(self.rows[day])


def bars(day: date) -> list[dict[str, object]]:
    """Return one day of minute bars for every instrument, at the declared scales."""
    rows = []
    opening = datetime(day.year, day.month, day.day, 9, 30)  # noqa: DTZ001 - the warehouse is naive
    for index, instrument in enumerate(INSTRUMENTS):
        for minute in range(MINUTES):
            open_ = round(10 + index + 0.01 * minute + 0.1 * day.day, 4)
            close = round(open_ + 0.005 * ((minute * 7 + index) % 5 - 2), 4)
            volume = 100 * (1 + (minute + index) % 7)
            rows.append(
                {
                    "instrument": instrument,
                    "ts": opening + timedelta(minutes=minute),
                    "open": open_,
                    "high": round(max(open_, close) + 0.01, 4),
                    "low": round(min(open_, close) - 0.01, 4),
                    "close": close,
                    "volume": volume,
                    "amount": round(close * volume, 2),
                    "dt": day,
                }
            )
    return rows


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake() -> Iterator[tuple[ResearchSettings, str, object]]:
    """Return the job's settings, a fresh dataset name, and a connection for reading it."""
    settings = ResearchSettings(
        catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
        data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
    )
    connection = ducklake_module.connect_ducklake(
        catalog=settings.catalog, data_path=settings.data_path
    )
    try:
        yield settings, f"factors_{uuid4().hex[:10]}", connection
    finally:
        connection.close()


# ============================================================================
# Private Helpers
# ============================================================================


def _export(connection: object, days: Sequence[date]) -> None:
    """Export the given days of bars into the lake's curated namespace with the real export."""
    export_lake(connection, BARS_LAKE, MemoryBars(days), through=max(days))


def _rows(connection: object, dataset: str, *, snapshot: int | None = None) -> list[dict]:
    """Return a factor dataset's rows, ordered by day and instrument."""
    table = ducklake_module.read_ducklake_dataset(
        connection, f"research.{dataset}", snapshot=snapshot
    )
    return sorted(table.to_pylist(), key=lambda row: (row["dt"], row["instrument"]))


def _snapshots(connection: object) -> tuple[int, ...]:
    return tuple(item.snapshot_id for item in ducklake_module.list_ducklake_snapshots(connection))


def _manifest(connection: object) -> dict[date, tuple[int, str, int]]:
    """Return each listed day's latest export manifest revision, fingerprint and row count."""
    rows = connection.execute(  # type: ignore[attr-defined]
        "SELECT partition_day, revision, fingerprint, rows FROM lake.lake_export_manifest"
        " WHERE dataset = ? ORDER BY partition_day, revision",
        [BARS_LAKE.qualified],
    ).fetchall()
    latest: dict[date, tuple[int, str, int]] = {}
    for day, revision, fingerprint, count in rows:
        latest[day] = (int(revision), str(fingerprint), int(count))
    return latest


def _batches(
    manifest: Mapping[date, tuple[int, str, int]], batch_bars: int
) -> list[tuple[date, ...]]:
    """Group the listed days, in day order, into the batches a run with this budget commits."""
    batches: list[list[date]] = []
    bars = 0
    for day in sorted(manifest):
        rows = manifest[day][2]
        if not batches or bars + rows > batch_bars:
            batches.append([])
            bars = 0
        batches[-1].append(day)
        bars += rows
    return [tuple(batch) for batch in batches]


def _unlist(connection: object, listed: date, unlisted: date) -> None:
    """Insert rows of one listed day into the curated table under a day the manifest omits."""
    connection.execute(  # type: ignore[attr-defined]
        "INSERT INTO lake.curated.bars"
        " SELECT instrument, ts, open, high, low, close, volume, amount, CAST(? AS DATE)"
        " FROM lake.curated.bars WHERE dt = CAST(? AS DATE)",
        [unlisted, listed],
    )


def _expected(rows: Sequence[Mapping[str, object]], instrument: str) -> dict[str, float]:
    """Compute one instrument's factors in plain Python, independently of DuckDB."""
    own = sorted((row for row in rows if row["instrument"] == instrument), key=lambda r: r["ts"])
    closes = [float(row["close"]) for row in own]
    volume = sum(int(row["volume"]) for row in own)
    amount = sum(float(row["amount"]) for row in own)
    return {
        "ret": closes[-1] / float(own[0]["open"]) - 1,
        "volatility": math.sqrt(sum(math.log(b / a) ** 2 for a, b in itertools.pairwise(closes))),
        "volume": volume,
        "amount": amount,
        "vwap": amount / volume,
    }


def _contender(dataset: str, barrier: Path, name: str):  # noqa: ANN202
    return subprocess.Popen(
        [sys.executable, "-c", _CHILD, dataset, str(barrier), name],
        cwd=repository_root(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_the_job_creates_updates_and_time_travels_a_factor_dataset(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, LIFE_DAYS[:2])
    first_read = _snapshots(connection)[-1]

    created = run_bar_factors(settings, dataset=dataset, version="1")
    first_state = _snapshots(connection)[-1]
    first_rows = _rows(connection, dataset)

    manifest = _manifest(connection)
    listed = tuple(sorted(manifest))
    assert set(LIFE_DAYS[:2]) <= set(manifest)
    assert created.value == FactorWrite(days=listed, rows=len(listed) * len(INSTRUMENTS))
    assert created.attempts == 1
    for row in first_rows:
        assert row["source_catalog"] == CATALOG
        assert row["source_snapshot"] == first_read
        assert row["source_digest"] == manifest[row["dt"]][1]
        assert row["factor_version"] == "1"
    derived = next(row for row in first_rows if row["dt"] == LIFE_DAYS[0])
    expected = _expected(bars(LIFE_DAYS[0]), derived["instrument"])
    assert {name: derived[name] for name in expected} == pytest.approx(expected, rel=1e-9)

    second_read = _snapshots(connection)[-1]
    updated = run_bar_factors(settings, dataset=dataset, version="2")

    assert updated.value.days == listed
    current = _rows(connection, dataset)
    assert len(current) == len(first_rows)
    assert {row["factor_version"] for row in current} == {"2"}
    assert {row["source_snapshot"] for row in current} == {second_read}
    assert _rows(connection, dataset, snapshot=first_state) == first_rows


def test_factors_recompute_only_when_an_input_pin_changes(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, PIN_DAYS)
    first_read = _snapshots(connection)[-1]
    first = run_bar_factors(settings, dataset=dataset)
    rows = _rows(connection, dataset)
    manifest = _manifest(connection)
    assert first.value.days == tuple(sorted(manifest))
    for row in rows:
        assert (row["source_catalog"], row["source_snapshot"]) == (CATALOG, first_read)
        assert row["source_digest"] == manifest[row["dt"]][1]

    # A commit that leaves every listed day's digest as it was: an unlisted day's rows written
    # into the curated table advances the catalog snapshot without changing a listed day.
    _unlist(connection, PIN_DAYS[1], date(2027, 5, 6))
    advanced = _snapshots(connection)
    assert advanced[-1] > first_read
    idle = run_bar_factors(settings, dataset=dataset)

    assert idle.value == FactorWrite(days=(), rows=0)
    assert _snapshots(connection) == advanced
    assert _rows(connection, dataset) == rows

    # A new listed day keeps the other days' rows and pins, and records the snapshot it read.
    _export(connection, PIN_NEW_DAYS)
    second_read = _snapshots(connection)[-1]
    added = run_bar_factors(settings, dataset=dataset)
    after = _rows(connection, dataset)
    manifest = _manifest(connection)

    assert added.value.days == PIN_NEW_DAYS
    assert [row for row in after if row["dt"] != PIN_NEW_DAYS[0]] == rows
    new_rows = [row for row in after if row["dt"] == PIN_NEW_DAYS[0]]
    assert {row["source_snapshot"] for row in new_rows} == {second_read}
    assert {row["source_digest"] for row in new_rows} == {manifest[PIN_NEW_DAYS[0]][1]}


def test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, NEW_DAY_DAYS[:2])
    run_bar_factors(settings, dataset=dataset)
    before = _rows(connection, dataset)
    _export(connection, NEW_DAY_DAYS)
    unlisted = date(2027, 1, 7)
    _unlist(connection, NEW_DAY_DAYS[2], unlisted)

    added = run_bar_factors(settings, dataset=dataset)

    assert added.value.days == (NEW_DAY_DAYS[2],)
    after = _rows(connection, dataset)
    assert [row for row in after if row["dt"] != NEW_DAY_DAYS[2]] == before
    assert all(row["dt"] != unlisted for row in after)
    snapshots = _snapshots(connection)

    idle = run_bar_factors(settings, dataset=dataset)

    assert idle.value == FactorWrite(days=(), rows=0)
    assert _snapshots(connection) == snapshots


def test_an_unlisted_lake_day_is_not_read(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, UNLISTED_DAYS)
    unlisted = date(2027, 3, 3)
    _unlist(connection, UNLISTED_DAYS[1], unlisted)

    written = run_bar_factors(settings, dataset=dataset)

    manifest = _manifest(connection)
    assert set(UNLISTED_DAYS) <= set(manifest) <= set(written.value.days)
    assert unlisted not in written.value.days
    rows = _rows(connection, dataset)
    assert {row["dt"] for row in rows} == set(manifest)
    assert all(row["dt"] != unlisted for row in rows)


def test_a_damaged_listed_day_refuses_the_run(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, DAMAGED_DAYS)
    connection.execute(  # type: ignore[attr-defined]
        "UPDATE lake.curated.bars SET close = close + 1 WHERE dt = CAST(? AS DATE)",
        [DAMAGED_DAYS[0]],
    )
    snapshots = _snapshots(connection)

    try:
        with pytest.raises(LakeError, match=f"curated.bars {DAMAGED_DAYS[0].isoformat()}:"):
            run_bar_factors(settings, dataset=dataset)

        assert _snapshots(connection) == snapshots
        with pytest.raises(ducklake_module.DuckLakeError):
            ducklake_module.read_ducklake_dataset(connection, f"research.{dataset}")
    finally:
        # Restore the day so the shared curated table agrees with its manifest for later tests.
        connection.execute(  # type: ignore[attr-defined]
            "UPDATE lake.curated.bars SET close = close - 1 WHERE dt = CAST(? AS DATE)",
            [DAMAGED_DAYS[0]],
        )


def test_two_processes_deriving_the_same_new_day_leave_it_once(
    lake: tuple[ResearchSettings, str, object],
    tmp_path: Path,
) -> None:
    settings, dataset, connection = lake
    _export(connection, RACE_DAYS[:1])
    run_bar_factors(settings, dataset=dataset)
    _export(connection, RACE_DAYS)
    barrier = tmp_path / "barrier"
    barrier.mkdir()

    contenders = [_contender(dataset, barrier, name) for name in ("a", "b")]
    outcomes = []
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

    assert sorted(outcome["attempts"] for outcome in outcomes) == [1, 2]
    assert sorted(outcome["days"] for outcome in outcomes) == [[], [RACE_DAYS[1].isoformat()]]
    day = [row["instrument"] for row in _rows(connection, dataset) if row["dt"] == RACE_DAYS[1]]
    assert sorted(day) == sorted(INSTRUMENTS)


def test_a_backfill_over_more_bars_than_the_budget_commits_in_batches(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, BATCH_DAYS)
    manifest = _manifest(connection)
    assert set(BATCH_DAYS) <= set(manifest)
    listed = tuple(sorted(manifest))
    budget = 2 * max(manifest[day][2] for day in BATCH_DAYS)
    batches = _batches(manifest, budget)
    assert len(batches) > 1
    before = _snapshots(connection)

    written = run_bar_factors(settings, dataset=dataset, batch_bars=budget)

    after = _snapshots(connection)
    new = after[len(before) :]
    assert written.value == FactorWrite(days=listed, rows=len(listed) * len(INSTRUMENTS))
    assert (len(new), written.attempts) == (len(batches), len(batches))
    rows = _rows(connection, dataset)
    reads = [before[-1], *new[:-1]]
    for batch, read in zip(batches, reads, strict=True):
        assert {row["source_snapshot"] for row in rows if row["dt"] in batch} == {read}


def test_a_day_larger_than_the_budget_runs_alone(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, BATCH_DAYS)
    manifest = _manifest(connection)
    assert set(BATCH_DAYS) <= set(manifest)
    listed = tuple(sorted(manifest))
    budget = min(manifest[day][2] for day in BATCH_DAYS) - 1
    before = _snapshots(connection)

    written = run_bar_factors(settings, dataset=dataset, batch_bars=budget)

    after = _snapshots(connection)
    new = after[len(before) :]
    assert written.value.days == listed
    assert written.value.rows == len(listed) * len(INSTRUMENTS)
    assert written.attempts == len(new)
    rows = _rows(connection, dataset)
    own = {day: {row["source_snapshot"] for row in rows if row["dt"] == day} for day in BATCH_DAYS}
    assert all(len(snapshots) == 1 for snapshots in own.values())
    alone = [next(iter(snapshots)) for snapshots in own.values()]
    assert len(set(alone)) == len(alone)
    assert set(alone) <= set(new)


def test_a_failing_batch_keeps_the_batches_before_it(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(connection, BATCH_FAIL_DAYS)
    manifest = _manifest(connection)
    assert set(BATCH_FAIL_DAYS) <= set(manifest)
    damaged = BATCH_FAIL_DAYS[-1]
    budget = min(manifest[day][2] for day in BATCH_FAIL_DAYS) - 1
    connection.execute(  # type: ignore[attr-defined]
        "UPDATE lake.curated.bars SET close = close + 1 WHERE dt = CAST(? AS DATE)", [damaged]
    )
    try:
        with pytest.raises(LakeError, match=f"curated.bars {damaged.isoformat()}:"):
            run_bar_factors(settings, dataset=dataset, batch_bars=budget)
        partial = _rows(connection, dataset)
    finally:
        connection.execute(  # type: ignore[attr-defined]
            "UPDATE lake.curated.bars SET close = close - 1 WHERE dt = CAST(? AS DATE)", [damaged]
        )

    earlier = tuple(day for day in sorted(manifest) if day < damaged)
    assert tuple(sorted({row["dt"] for row in partial})) == earlier

    rest = run_bar_factors(settings, dataset=dataset, batch_bars=budget)

    later = tuple(day for day in sorted(manifest) if day >= damaged)
    assert rest.value == FactorWrite(days=later, rows=len(later) * len(INSTRUMENTS))
    assert [row for row in _rows(connection, dataset) if row["dt"] < damaged] == partial
