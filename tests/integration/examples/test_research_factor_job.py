"""Acceptance of the research lake's daily bar factors job against a real DuckLake catalog.

The job's own work creates a factor dataset, updates it with a new factor version, reads its first
state back by snapshot, adds one day alone, refuses a damaged day, and writes one day from two
processes at once. The archive it reads is built by the real export from bars held in memory, whose
digest is the reference encoding's.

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
import shutil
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
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.io.storage.archive.export import export_archive
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import read_manifest
from examples.data_platform.archive.pipeline import BARS_ARCHIVE
from examples.data_platform.research.pipeline import FactorWrite
from examples.data_platform.research.pipeline import ResearchSettings
from examples.data_platform.research.pipeline import run_bar_factors
from tests._archive import reference_digest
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
DAYS = (date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3))
# Each contender runs the job's work, then waits until both have written before it commits. The
# catalog and the data directory reach it through the environment, never its command line.
_CHILD = """
import json, os, sys, time
from pathlib import Path

from di_effect_data.io.storage.ducklake import connect_ducklake, run_ducklake_transaction
from examples.data_platform.research.pipeline import derive_bar_factors

root, dataset, barrier, name = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
connection = connect_ducklake(
    catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
    data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
)

def work(lake):
    written = derive_bar_factors(lake, root, dataset=dataset, version="1")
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
    """The warehouse's minute bars, held in memory; its digest is the reference encoding's."""

    def __init__(self, days: Sequence[date]) -> None:
        self.rows = {day: bars(day) for day in days}

    def describe(self) -> Mapping[str, str]:
        return {"engine": "memory", "version": "1"}

    def partitions(self, _dataset: ArchiveDataset, through: date) -> Sequence[date]:
        return [day for day in self.rows if day <= through]

    def digest(self, dataset: ArchiveDataset, day: date) -> PartitionDigest:
        return reference_digest(dataset, self.rows[day])

    def fetch(self, dataset: ArchiveDataset, day: date) -> object:
        return pa.Table.from_pylist(self.rows[day], schema=dataset.arrow_schema())


def bars(day: date) -> list[dict[str, object]]:
    """Return one day of minute bars for every instrument, at the declared scales."""
    rows = []
    opening = datetime(day.year, day.month, day.day, 9, 30)  # noqa: DTZ001 - the archive is naive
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
                }
            )
    return rows


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake(tmp_path: Path) -> Iterator[tuple[ResearchSettings, str, object]]:
    """Return the job's settings, a fresh dataset name, and a connection for reading it."""
    settings = ResearchSettings(
        archive_root=tmp_path / "archive",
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


def _export(settings: ResearchSettings, days: Sequence[date]) -> None:
    """Publish the given days of bars into the archive with the real export."""
    export_archive(BARS_ARCHIVE, MemoryBars(days), settings.archive_root, through=max(days))


def _rows(connection: object, dataset: str, *, snapshot: int | None = None) -> list[dict]:
    """Return a dataset's rows, ordered by day and instrument."""
    table = ducklake_module.read_ducklake_dataset(connection, dataset, snapshot=snapshot)
    return sorted(table.to_pylist(), key=lambda row: (row["dt"], row["instrument"]))


def _snapshots(connection: object) -> tuple[int, ...]:
    return tuple(item.snapshot_id for item in ducklake_module.list_ducklake_snapshots(connection))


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


def _contender(settings: ResearchSettings, dataset: str, barrier: Path, name: str):  # noqa: ANN202
    return subprocess.Popen(
        [sys.executable, "-c", _CHILD, str(settings.archive_root), dataset, str(barrier), name],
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
    _export(settings, DAYS[:2])

    created = run_bar_factors(settings, dataset=dataset, version="1")
    first_state = _snapshots(connection)[-1]
    first_rows = _rows(connection, dataset)

    assert created.value == FactorWrite(days=DAYS[:2], rows=2 * len(INSTRUMENTS))
    assert created.attempts == 1
    manifest = read_manifest(settings.archive_root / BARS_ARCHIVE.name / MANIFEST)
    assert manifest is not None
    for row in first_rows:
        assert row["source_checksum"] == manifest.partitions[row["dt"].isoformat()].checksum
        assert row["factor_version"] == "1"
    derived = next(row for row in first_rows if row["dt"] == DAYS[0])
    expected = _expected(bars(DAYS[0]), derived["instrument"])
    assert {name: derived[name] for name in expected} == pytest.approx(expected, rel=1e-9)

    updated = run_bar_factors(settings, dataset=dataset, version="2")

    assert updated.value.days == DAYS[:2]
    current = _rows(connection, dataset)
    assert len(current) == len(first_rows)
    assert {row["factor_version"] for row in current} == {"2"}
    assert _rows(connection, dataset, snapshot=first_state) == first_rows


def test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(settings, DAYS[:2])
    run_bar_factors(settings, dataset=dataset)
    before = _rows(connection, dataset)
    _export(settings, DAYS)
    # Files of a day the manifest does not list are never read.
    home = settings.archive_root / BARS_ARCHIVE.name
    unlisted = date(2026, 12, 4)
    shutil.copytree(
        home / partition_name(BARS_ARCHIVE, DAYS[0]), home / partition_name(BARS_ARCHIVE, unlisted)
    )

    added = run_bar_factors(settings, dataset=dataset)

    assert added.value.days == (DAYS[2],)
    after = _rows(connection, dataset)
    assert [row for row in after if row["dt"] != DAYS[2]] == before
    assert all(row["dt"] != unlisted for row in after)
    snapshots = _snapshots(connection)

    idle = run_bar_factors(settings, dataset=dataset)

    assert idle.value == FactorWrite(days=(), rows=0)
    assert _snapshots(connection) == snapshots


def test_a_damaged_listed_day_refuses_the_run(
    lake: tuple[ResearchSettings, str, object],
) -> None:
    settings, dataset, connection = lake
    _export(settings, DAYS[:1])
    published = (
        settings.archive_root
        / BARS_ARCHIVE.name
        / partition_name(BARS_ARCHIVE, DAYS[0])
        / "part-0.parquet"
    )
    with published.open("ab") as stream:
        stream.write(b"\0")
    snapshots = _snapshots(connection)

    with pytest.raises(ArchiveError, match="2026-12-01 mismatch"):
        run_bar_factors(settings, dataset=dataset)

    assert _snapshots(connection) == snapshots
    with pytest.raises(ducklake_module.DuckLakeError):
        ducklake_module.read_ducklake_dataset(connection, dataset)


def test_two_processes_deriving_the_same_new_day_leave_it_once(
    lake: tuple[ResearchSettings, str, object],
    tmp_path: Path,
) -> None:
    settings, dataset, connection = lake
    _export(settings, DAYS[:1])
    run_bar_factors(settings, dataset=dataset)
    _export(settings, DAYS[:2])
    barrier = tmp_path / "barrier"
    barrier.mkdir()

    contenders = [_contender(settings, dataset, barrier, name) for name in ("a", "b")]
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
    assert sorted(outcome["days"] for outcome in outcomes) == [[], [DAYS[1].isoformat()]]
    day = [row["instrument"] for row in _rows(connection, dataset) if row["dt"] == DAYS[1]]
    assert sorted(day) == sorted(INSTRUMENTS)
