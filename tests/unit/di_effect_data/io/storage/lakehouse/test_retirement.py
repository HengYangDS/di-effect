"""Tests for retiring exported warehouse partitions after reconciliation."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime

import pytest
from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.io.storage.lakehouse.export import source_day_stamp
from di_effect_data.io.storage.lakehouse.retirement import PartitionRetirement
from di_effect_data.io.storage.lakehouse.retirement import retirable_partitions
from di_effect_data.io.storage.lakehouse.retirement import retire_exported_partitions
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import SECOND
from tests._lakehouse import TODAY
from tests._lakehouse import LakeConnection
from tests._lakehouse import MemorySource
from tests._lakehouse import hard_rows
from tests._lakehouse import reference_stamp

# ============================================================================
# Private Helpers
# ============================================================================


def _exported(*days: date) -> LakeConnection:
    connection = LakeConnection()
    export_lake(
        connection, BARS, MemorySource((FIRST, SECOND, TODAY)), through=max(days), days=days
    )
    return connection


def _warehouse(*days: date) -> dict[date, PartitionStamp]:
    return {day: reference_stamp(BARS, hard_rows(day)) for day in days}


class DroppingWarehouse(MemorySource):
    """A memory warehouse that records dropped days and can gain rows before a drop."""

    def __init__(self, *days: date, grows_on: date | None = None) -> None:
        super().__init__(days)
        self.dropped: list[date] = []
        self._grows_on = grows_on

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        if day == self._grows_on and self.dropped:
            self.rows[day] = [*self.rows[day], self.rows[day][0]]
        return super().fetch(dataset, day)

    def drop_day(self, dataset: LakeDataset, day: date) -> None:
        self.dropped.append(day)
        del self.rows[day]


# ============================================================================
# Tests
# ============================================================================


def test_an_exported_partition_past_the_window_is_retirable() -> None:
    connection = _exported(FIRST, SECOND)
    held = _warehouse(FIRST, SECOND)

    result = retirable_partitions(connection, BARS, through=SECOND, held=held)

    assert result == PartitionRetirement(deletable=(FIRST, SECOND), held=())


def test_a_partition_inside_the_service_window_is_held() -> None:
    connection = _exported(FIRST, SECOND)
    held = _warehouse(FIRST, SECOND, TODAY)

    result = retirable_partitions(connection, BARS, through=FIRST, held=held)

    assert result == PartitionRetirement(
        deletable=(FIRST,),
        held=((SECOND, "in_window"), (TODAY, "in_window")),
    )

    fresh = retirable_partitions(LakeConnection(), BARS, through=FIRST, held=_warehouse(TODAY))
    assert fresh == PartitionRetirement(deletable=(), held=((TODAY, "in_window"),))


def test_an_unexported_partition_is_held() -> None:
    connection = _exported(FIRST)
    held = _warehouse(FIRST, SECOND)

    result = retirable_partitions(connection, BARS, through=SECOND, held=held)

    assert result == PartitionRetirement(deletable=(FIRST,), held=((SECOND, "not_exported"),))


def test_a_warehouse_partition_changed_since_export_is_held() -> None:
    connection = _exported(FIRST, SECOND)
    held = _warehouse(FIRST, SECOND)
    held[FIRST] = evolve(held[FIRST], rows=held[FIRST].rows + 1)

    result = retirable_partitions(connection, BARS, through=SECOND, held=held)

    assert result == PartitionRetirement(deletable=(SECOND,), held=((FIRST, "source_changed"),))


def test_a_stamp_differing_beyond_rows_is_source_changed() -> None:
    connection = _exported(FIRST)
    stamp = reference_stamp(BARS, hard_rows(FIRST))
    for changed in (
        evolve(stamp, fingerprint="0" * 32),
        evolve(stamp, high_water_mark=f"{stamp.high_water_mark}9"),
    ):
        result = retirable_partitions(connection, BARS, through=FIRST, held={FIRST: changed})
        assert result == PartitionRetirement(deletable=(), held=((FIRST, "source_changed"),))


def test_a_lake_partition_disagreeing_with_the_manifest_is_held() -> None:
    connection = _exported(FIRST, SECOND)
    connection.raw.execute("DELETE FROM lake.curated.bars WHERE dt = ?", [FIRST])
    held = _warehouse(FIRST, SECOND)

    result = retirable_partitions(connection, BARS, through=SECOND, held=held)

    assert result == PartitionRetirement(deletable=(SECOND,), held=((FIRST, "lake_mismatch"),))


def test_the_latest_revision_is_the_reference() -> None:
    connection = LakeConnection()
    source = MemorySource((FIRST, SECOND, TODAY))
    export_lake(connection, BARS, source, through=SECOND, days=[FIRST, SECOND])
    revision_one = reference_stamp(BARS, source.rows[FIRST])
    extra = {
        **hard_rows(FIRST)[0],
        "symbol": "601318.SH",
        "ts": datetime(2026, 1, 2, 10, 0),  # noqa: DTZ001 - naive by design
    }
    source.rows[FIRST].append(extra)
    export_lake(connection, BARS, source, through=SECOND, days=[FIRST])
    revision_two = reference_stamp(BARS, source.rows[FIRST])

    current = retirable_partitions(connection, BARS, through=SECOND, held={FIRST: revision_two})
    assert current == PartitionRetirement(deletable=(FIRST,), held=())

    stale = retirable_partitions(connection, BARS, through=SECOND, held={FIRST: revision_one})
    assert stale == PartitionRetirement(deletable=(), held=((FIRST, "source_changed"),))


def test_the_declaration_and_the_manifest_are_required() -> None:
    connection = _exported(FIRST)
    held = _warehouse(FIRST)

    with pytest.raises(LakeError):
        retirable_partitions(connection, evolve(BARS, namespace="raw"), through=FIRST, held=held)
    with pytest.raises(ValueError, match="alias"):
        retirable_partitions(connection, BARS, through=FIRST, held=held, alias="bad-alias")
    with pytest.raises(LakeError):
        retirable_partitions(LakeConnection(), BARS, through=FIRST, held=held)


def test_retire_drops_exported_days_past_the_window() -> None:
    connection = _exported(FIRST, SECOND)
    warehouse = DroppingWarehouse(FIRST, TODAY)

    result = retire_exported_partitions(connection, BARS, warehouse, through=SECOND)

    assert result == PartitionRetirement(deletable=(FIRST,), held=((TODAY, "in_window"),))
    assert warehouse.dropped == [FIRST]
    assert set(warehouse.rows) == {TODAY}


def test_retire_keeps_days_inside_the_window() -> None:
    connection = _exported(FIRST, SECOND)
    warehouse = DroppingWarehouse(FIRST, SECOND, TODAY)

    result = retire_exported_partitions(connection, BARS, warehouse, through=FIRST)

    assert result == PartitionRetirement(
        deletable=(FIRST,),
        held=((SECOND, "in_window"), (TODAY, "in_window")),
    )
    assert warehouse.dropped == [FIRST]


def test_retire_keeps_a_day_that_changed_before_its_drop() -> None:
    connection = _exported(FIRST, SECOND)
    warehouse = DroppingWarehouse(FIRST, SECOND, grows_on=SECOND)

    result = retire_exported_partitions(connection, BARS, warehouse, through=SECOND)

    assert result == PartitionRetirement(deletable=(FIRST,), held=((SECOND, "source_changed"),))
    assert warehouse.dropped == [FIRST]
    assert SECOND in warehouse.rows


def test_retire_keeps_a_day_the_manifest_lacks() -> None:
    connection = _exported(FIRST)
    warehouse = DroppingWarehouse(FIRST, SECOND)

    result = retire_exported_partitions(connection, BARS, warehouse, through=SECOND)

    assert result == PartitionRetirement(deletable=(FIRST,), held=((SECOND, "not_exported"),))
    assert warehouse.dropped == [FIRST]
    assert SECOND in warehouse.rows


def test_a_second_retirement_drops_nothing() -> None:
    connection = _exported(FIRST, SECOND)
    warehouse = DroppingWarehouse(FIRST, SECOND)

    first = retire_exported_partitions(connection, BARS, warehouse, through=SECOND)
    again = retire_exported_partitions(connection, BARS, warehouse, through=SECOND)

    assert first == PartitionRetirement(deletable=(FIRST, SECOND), held=())
    assert again == PartitionRetirement(deletable=(), held=())
    assert warehouse.dropped == [FIRST, SECOND]


def test_source_day_stamp_is_the_reference_stamp_of_the_day() -> None:
    connection = LakeConnection()
    source = MemorySource((FIRST,))

    stamp = source_day_stamp(connection, BARS, source, FIRST)

    assert stamp == reference_stamp(BARS, hard_rows(FIRST))
