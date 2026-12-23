"""Tests for retiring exported warehouse partitions after reconciliation."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.io.storage.lakehouse.retirement import PartitionRetirement
from di_effect_data.io.storage.lakehouse.retirement import retirable_partitions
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
    held = _warehouse(FIRST, SECOND)

    result = retirable_partitions(connection, BARS, through=FIRST, held=held)

    assert result == PartitionRetirement(deletable=(FIRST,), held=((SECOND, "in_window"),))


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


def test_a_lake_partition_disagreeing_with_the_manifest_is_held() -> None:
    connection = _exported(FIRST, SECOND)
    connection.raw.execute("DELETE FROM lake.curated.bars WHERE dt = ?", [FIRST])
    held = _warehouse(FIRST, SECOND)

    result = retirable_partitions(connection, BARS, through=SECOND, held=held)

    assert result == PartitionRetirement(deletable=(SECOND,), held=((FIRST, "lake_mismatch"),))
