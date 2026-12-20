"""Tests for the lakehouse warm-back over a real DuckDB connection and a target double."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timedelta

import pytest

from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.io.storage.lakehouse.warmback import WarmBack
from di_effect_data.io.storage.lakehouse.warmback import warm_back
from tests._lakehouse import BARS
from tests._lakehouse import LAKE_TYPES
from tests._lakehouse import LakeConnection
from tests._lakehouse import Rows
from tests._lakehouse import hard_rows
from tests._lakehouse import source_rows

# ============================================================================
# Test Data
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)
_VOLUME = 4
_DAY_COLUMN = 8


class MemorySource:
    """A warehouse held in memory, returning rows in the source's own types."""

    def __init__(self, *days: date) -> None:
        self.rows: dict[date, list[dict[str, object]]] = {day: hard_rows(day) for day in days}

    def describe(self) -> dict[str, str]:
        return {"engine": "memory", "version": "1"}

    def partitions(self, dataset: LakeDataset, through: date) -> list[date]:
        return [day for day in self.rows if day <= through]

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        return source_rows(self.rows[day])


class MemoryTarget:
    """A holder that keeps its rows and marks in memory and can corrupt its read-back."""

    def __init__(self) -> None:
        self.marks: dict[date, str] = {}
        self.fingerprints: dict[date, str] = {}
        self.events: list[tuple[str, date]] = []
        self.loaded_days: list[date] = []
        self.types: dict[date, list[str]] = {}
        self.corrupt: str | None = None
        self.fail_record = False

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        self.events.append(("loaded", day))
        if day not in self.marks:
            return None
        return self.marks[day], self.fingerprints[day]

    def load(self, dataset: LakeDataset, day: date, rows: object) -> object:
        self.events.append(("load", day))
        self.loaded_days.append(day)
        self.types[day] = [str(kind) for kind in rows.types]  # type: ignore[attr-defined]
        values = [list(row) for row in rows.fetchall()]  # type: ignore[attr-defined]
        if self.corrupt == "change":
            values[-1][_VOLUME] = (values[-1][_VOLUME] or 0) + 1
        elif self.corrupt == "other_day":
            values[-1][_DAY_COLUMN] = day + timedelta(days=1)
        elif self.corrupt == "drop":
            values = values[:-1]
        return Rows(LAKE_TYPES, tuple(tuple(row) for row in values))

    def record(
        self,
        dataset: LakeDataset,
        day: date,
        *,
        high_water_mark: str,
        fingerprint: str,
    ) -> None:
        self.events.append(("record", day))
        if self.fail_record:
            raise RuntimeError("holder went away")
        self.marks[day] = high_water_mark
        self.fingerprints[day] = fingerprint


def exported() -> tuple[LakeConnection, MemorySource]:
    """Return a lake holding FIRST and SECOND exported, and the source that wrote them."""
    connection = LakeConnection()
    source = MemorySource(FIRST, SECOND, TODAY)
    export_lake(connection, BARS, source, through=SECOND)
    return connection, source


def _stamp(connection: LakeConnection, day: date) -> tuple[int, str, str]:
    """Return the latest manifest revision's rows, high-water mark and fingerprint."""
    row = connection.raw.execute(
        "SELECT rows, high_water_mark, fingerprint FROM lake.lake_export_manifest"
        " WHERE dataset = 'bars' AND partition_day = ? ORDER BY revision DESC LIMIT 1",
        [day],
    ).fetchone()
    return int(row[0]), str(row[1]), str(row[2])


# ============================================================================
# Tests
# ============================================================================


def test_a_lake_without_a_manifest_warms_back_nothing() -> None:
    target = MemoryTarget()

    result = warm_back(LakeConnection(), BARS, target, through=SECOND)

    assert result == WarmBack(loaded=(), unchanged=())
    assert target.events == []


def test_a_day_without_a_mark_is_loaded_and_recorded() -> None:
    connection, _source = exported()
    target = MemoryTarget()

    result = warm_back(connection, BARS, target, through=SECOND)

    assert result == WarmBack(loaded=(FIRST, SECOND), unchanged=())
    assert target.loaded_days == [FIRST, SECOND]
    for day in (FIRST, SECOND):
        _rows, mark, fingerprint = _stamp(connection, day)
        assert (target.marks[day], target.fingerprints[day]) == (mark, fingerprint)
        assert target.events.index(("load", day)) < target.events.index(("record", day))
    assert target.types[FIRST] == [
        "VARCHAR",
        "TIMESTAMP WITH TIME ZONE",
        "DECIMAL(18,4)",
        "DOUBLE",
        "BIGINT",
        "VARCHAR",
        "BOOLEAN",
        "DATE",
        "DATE",
    ]


def test_a_matching_mark_and_fingerprint_skip_the_day() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    _rows, mark, fingerprint = _stamp(connection, FIRST)
    target.marks[FIRST] = mark
    target.fingerprints[FIRST] = fingerprint

    result = warm_back(connection, BARS, target, through=SECOND)

    assert result == WarmBack(loaded=(SECOND,), unchanged=(FIRST,))
    assert target.loaded_days == [SECOND]
    assert target.events[:2] == [("loaded", FIRST), ("loaded", SECOND)]


def test_an_older_mark_reloads_the_day() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.marks[FIRST] = "1"
    target.fingerprints[FIRST] = "old"

    result = warm_back(connection, BARS, target, through=FIRST)

    assert result == WarmBack(loaded=(FIRST,), unchanged=())
    assert target.marks[FIRST] == _stamp(connection, FIRST)[1]


def test_a_second_run_without_changes_skips_every_day() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    warm_back(connection, BARS, target, through=SECOND)

    result = warm_back(connection, BARS, target, through=SECOND)

    assert result == WarmBack(loaded=(), unchanged=(FIRST, SECOND))
    assert target.loaded_days == [FIRST, SECOND]


def test_a_read_back_that_stamps_differently_is_refused_and_not_recorded() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.corrupt = "change"

    with pytest.raises(LakeError, match="the mark is not recorded"):
        warm_back(connection, BARS, target, through=FIRST)

    assert target.marks == {}
    assert ("record", FIRST) not in target.events


def test_a_dropped_read_back_row_is_refused() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.corrupt = "drop"

    with pytest.raises(LakeError, match="the manifest holds"):
        warm_back(connection, BARS, target, through=FIRST)

    assert target.marks == {}


def test_a_read_back_row_outside_the_day_is_refused() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.corrupt = "other_day"

    with pytest.raises(LakeError, match="bars 2026-01-02: the holder reads back 1 rows outside"):
        warm_back(connection, BARS, target, through=FIRST)

    assert target.marks == {}


def test_a_crash_before_the_mark_leaves_the_old_mark_and_the_next_run_reloads() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.fail_record = True

    with pytest.raises(RuntimeError, match="holder went away"):
        warm_back(connection, BARS, target, through=FIRST)

    assert target.marks == {}
    target.fail_record = False

    result = warm_back(connection, BARS, target, through=FIRST)

    assert result == WarmBack(loaded=(FIRST,), unchanged=())
    assert target.loaded_days == [FIRST, FIRST]
    assert target.marks[FIRST] == _stamp(connection, FIRST)[1]


def test_the_latest_revision_is_the_one_warmed_back() -> None:
    connection, source = exported()
    source.rows[FIRST].append(
        {
            **hard_rows(FIRST)[0],
            "symbol": "601318.SH",
            "ts": datetime(2026, 1, 2, 10, 0),  # noqa: DTZ001 - naive by design
        }
    )
    export_lake(connection, BARS, source, through=FIRST, days=[FIRST])
    target = MemoryTarget()

    result = warm_back(connection, BARS, target, through=FIRST)

    rows, mark, fingerprint = _stamp(connection, FIRST)
    assert rows == 6
    assert result == WarmBack(loaded=(FIRST,), unchanged=())
    assert (target.marks[FIRST], target.fingerprints[FIRST]) == (mark, fingerprint)


def test_a_revision_that_keeps_the_mark_is_loaded_for_its_new_fingerprint() -> None:
    connection, source = exported()
    before_rows, before_mark, before_fingerprint = _stamp(connection, FIRST)
    source.rows[FIRST].append(
        {
            **hard_rows(FIRST)[0],
            "symbol": "601318.SH",
            "ts": datetime(2026, 1, 2, 9, 0),  # noqa: DTZ001 - naive by design
        }
    )
    export_lake(connection, BARS, source, through=FIRST, days=[FIRST])
    rows, mark, fingerprint = _stamp(connection, FIRST)
    assert (rows, mark) == (before_rows + 1, before_mark)
    assert fingerprint != before_fingerprint
    target = MemoryTarget()
    target.marks[FIRST] = before_mark
    target.fingerprints[FIRST] = before_fingerprint

    result = warm_back(connection, BARS, target, through=FIRST)

    assert result == WarmBack(loaded=(FIRST,), unchanged=())
    assert (target.marks[FIRST], target.fingerprints[FIRST]) == (mark, fingerprint)


def test_a_pinned_snapshot_pins_the_manifest_and_the_rows() -> None:
    connection, _source = exported()
    target = MemoryTarget()

    result = warm_back(connection, BARS, target, through=FIRST, snapshot=7)

    assert result.loaded == (FIRST,)
    assert connection.pins == [7, 7]


def test_the_current_state_reads_without_a_pin() -> None:
    connection, _source = exported()

    warm_back(connection, BARS, MemoryTarget(), through=FIRST)

    assert connection.pins == []


@pytest.mark.parametrize("snapshot", [-1, True, "1", 1.5])
def test_an_invalid_snapshot_is_refused(snapshot: object) -> None:
    connection, _source = exported()

    with pytest.raises(ValueError, match="snapshot must be a non-negative integer"):
        warm_back(
            connection,
            BARS,
            MemoryTarget(),
            through=FIRST,
            snapshot=snapshot,  # type: ignore[arg-type]
        )


def test_days_after_through_are_not_warmed_back() -> None:
    connection, _source = exported()
    target = MemoryTarget()

    result = warm_back(connection, BARS, target, through=FIRST)

    assert result == WarmBack(loaded=(FIRST,), unchanged=())


def test_another_datasets_manifest_rows_are_ignored() -> None:
    connection, _source = exported()
    other = BARS.__class__(
        name="other",
        partition_column=BARS.partition_column,
        columns=BARS.columns,
        order=BARS.order,
        watermark=BARS.watermark,
        time_zone=BARS.time_zone,
    )

    assert warm_back(connection, other, MemoryTarget(), through=SECOND) == WarmBack((), ())


def test_an_invalid_alias_is_refused() -> None:
    with pytest.raises(ValueError, match="alias must be a plain identifier"):
        warm_back(LakeConnection(), BARS, MemoryTarget(), through=FIRST, alias="bad alias")
