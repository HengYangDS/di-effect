"""Tests for rebuilding a warehouse projection from the lake export manifest."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from attrs import evolve

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.warmback import WarmBack
from di_effect_data.io.storage.lakehouse.warmback import rebuild_projection
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import SECOND
from tests._lakehouse import LakeConnection
from tests.unit.di_effect_data.io.storage.lakehouse.test_warmback import MemoryTarget
from tests.unit.di_effect_data.io.storage.lakehouse.test_warmback import _stamp
from tests.unit.di_effect_data.io.storage.lakehouse.test_warmback import exported

# ============================================================================
# Tests
# ============================================================================


def test_a_rebuild_loads_every_exported_day() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    before = len(connection.statements)

    result = rebuild_projection(connection, BARS, target)

    assert result == WarmBack(loaded=(FIRST, SECOND), unchanged=())
    assert target.loaded_days == [FIRST, SECOND]
    for day in (FIRST, SECOND):
        _rows, mark, fingerprint = _stamp(connection, day)
        assert (target.marks[day], target.fingerprints[day]) == (mark, fingerprint)
    sent = connection.statements[before:]
    assert [s for s in sent if not s.lstrip().upper().startswith("SELECT")] == []


def test_a_second_rebuild_skips_every_day() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    rebuild_projection(connection, BARS, target)

    result = rebuild_projection(connection, BARS, target)

    assert result == WarmBack(loaded=(), unchanged=(FIRST, SECOND))
    assert target.loaded_days == [FIRST, SECOND]


def test_a_lake_listing_no_day_rebuilds_nothing() -> None:
    target = MemoryTarget()
    assert rebuild_projection(LakeConnection(), BARS, target) == WarmBack(loaded=(), unchanged=())

    connection, _source = exported()
    assert rebuild_projection(connection, evolve(BARS, name="trades"), target) == WarmBack(
        loaded=(), unchanged=()
    )
    assert target.events == []


def test_a_pinned_snapshot_pins_the_rebuild() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    before = len(connection.statements)

    result = rebuild_projection(connection, BARS, target, snapshot=7)

    assert result.loaded == (FIRST, SECOND)
    sent = connection.statements[before:]
    manifest = [s for s in sent if "FROM lake.lake_export_manifest" in s]
    rows = [s for s in sent if "FROM lake.curated.bars" in s]
    assert len(manifest) == 1
    assert len(rows) == 2
    assert all("AT (VERSION => 7)" in s for s in manifest + rows)
    assert set(connection.pins) == {7}


def test_a_read_back_that_stamps_differently_is_refused_and_not_recorded() -> None:
    connection, _source = exported()
    target = MemoryTarget()
    target.corrupt = "change"

    with pytest.raises(LakeError):
        rebuild_projection(connection, BARS, target)

    assert target.marks == {}
    assert target.fingerprints == {}
