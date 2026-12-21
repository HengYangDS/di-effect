"""Tests for CDC zipper state helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.cdc.state.zipper import FAR_FUTURE_TS
from di_effect_data.cdc.state.zipper import apply_cdc_events
from di_effect_data.cdc.state.zipper import build_zipper_row
from di_effect_data.cdc.state.zipper import merge_cdc_events

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_events() -> list[dict[str, object]]:
    return [
        {
            "pk": "1",
            "op": "c",
            "source_ts": "2026-01-01T00:00:00",
            "source_seq": 1,
            "ingest_ts": "2026-01-01T00:00:01",
            "payload": {"order_id": 1, "amount": 10.0},
            "binlog_file": "mysql-bin.000001",
            "log_pos": 10,
        },
        {
            "pk": "1",
            "op": "u",
            "source_ts": "2026-01-01T00:01:00",
            "source_seq": 2,
            "ingest_ts": "2026-01-01T00:01:01",
            "payload": {"order_id": 1, "amount": 15.0},
            "binlog_file": "mysql-bin.000001",
            "log_pos": 20,
        },
    ]


# ============================================================================
def _state_at(rows: list[dict[str, object]], instant: str) -> list[dict[str, object]]:
    """Return the rows whose half-open valid window contains ``instant``, a delete excepted."""
    return [
        row
        for row in rows
        if str(row["valid_from_ts"]) <= instant < str(row["valid_to_ts"]) and row["op"] != "d"
    ]


# Tests
# ============================================================================


def test_merge_cdc_events_idempotent() -> None:
    events = _sample_events()
    duplicate = dict(events[-1])
    events.append(duplicate)
    rows = merge_cdc_events(events)
    assert len(rows) == 2
    assert rows[-1]["is_current"] is True


def test_merge_cdc_events_delete_and_payload_sources() -> None:
    events = [
        {
            "pk": "1",
            "op": "c",
            "source_ts": "2026-01-01T00:00:00",
            "ingest_ts": "2026-01-01T00:00:01",
            "payload": {"order_id": 1, "amount": 10.0},
        },
        {
            "pk": "1",
            "op": "u",
            "source_ts": "2026-01-01T00:01:00",
            "ingest_ts": "2026-01-01T00:01:01",
            "payload": {"order_id": 1, "amount": 10.0},
        },
        {
            "pk": "1",
            "op": "d",
            "source_ts": "2026-01-01T00:02:00",
            "ingest_ts": "2026-01-01T00:02:01",
            "payload": None,
        },
    ]
    rows = merge_cdc_events(events)
    assert rows[-1]["op"] == "d"
    assert rows[-1]["is_current"] is True


def test_apply_cdc_events_bootstrap_and_update() -> None:
    events = _sample_events()
    rows = apply_cdc_events([], events[:1])
    assert len(rows) == 1
    assert rows[0]["version"] == 1
    assert rows[0]["valid_to_ts"] == FAR_FUTURE_TS
    updated = apply_cdc_events(rows, events[1:])
    assert len(updated) == 2
    assert updated[0]["is_current"] is False
    assert updated[0]["valid_to_ts"] == events[1]["source_ts"]
    assert updated[-1]["version"] == 2
    assert updated[-1]["is_current"] is True


def test_apply_cdc_events_deletes_current_row() -> None:
    events = [
        {
            "pk": "1",
            "op": "c",
            "source_ts": "2026-01-01T00:00:00",
            "source_seq": 1,
            "ingest_ts": "2026-01-01T00:00:01",
            "payload": {"order_id": 1, "amount": 10.0},
        },
        {
            "pk": "1",
            "op": "d",
            "source_ts": "2026-01-01T00:02:00",
            "source_seq": 2,
            "ingest_ts": "2026-01-01T00:02:01",
        },
    ]
    rows = apply_cdc_events([], events)
    assert len(rows) == 2
    assert rows[-1]["op"] == "d"
    assert rows[-1]["is_current"] is True


def test_the_state_at_a_timestamp_is_recovered_from_the_zipper() -> None:
    events = [
        {
            "pk": "1",
            "op": "c",
            "source_ts": "2026-01-01T00:00:00",
            "source_seq": 1,
            "ingest_ts": "2026-01-01T00:00:30",
            "payload": {"order_id": 1, "amount": 10.0},
        },
        {
            "pk": "1",
            "op": "u",
            "source_ts": "2026-01-01T00:02:00",
            "source_seq": 2,
            "ingest_ts": "2026-01-01T00:02:30",
            "payload": {"order_id": 1, "amount": 15.0},
        },
        {
            "pk": "1",
            "op": "d",
            "source_ts": "2026-01-01T00:04:00",
            "source_seq": 3,
            "ingest_ts": "2026-01-01T00:04:30",
        },
    ]
    rows = apply_cdc_events([], events)

    assert [row["version"] for row in _state_at(rows, "2026-01-01T00:00:00")] == [1]
    assert [row["version"] for row in _state_at(rows, "2026-01-01T00:00:10")] == [1]
    updated = _state_at(rows, "2026-01-01T00:03:00")
    assert [row["version"] for row in updated] == [2]
    assert "15.0" in updated[0]["payload"]
    assert _state_at(rows, "2026-01-01T00:04:00") == []
    assert _state_at(rows, "2026-01-01T00:05:00") == []


def test_zipper_rows_carry_valid_time_and_knowledge_time_separately() -> None:
    events = _sample_events()
    rows = merge_cdc_events(events)
    assert [row["valid_from_ts"] for row in rows] == [
        "2026-01-01T00:00:00",
        "2026-01-01T00:01:00",
    ]
    assert [row["ingest_ts"] for row in rows] == [
        "2026-01-01T00:00:01",
        "2026-01-01T00:01:01",
    ]
    assert [row["known_from"] for row in rows] == [
        "2026-01-01T00:00:01",
        "2026-01-01T00:01:01",
    ]
    assert rows[0]["valid_to_ts"] == "2026-01-01T00:01:00"
    assert rows[1]["valid_to_ts"] == FAR_FUTURE_TS


def test_build_zipper_row_without_hash() -> None:
    row = build_zipper_row(
        "1",
        "{}",
        source_ts="2026-01-01T00:00:00",
        source_seq=1,
        ingest_ts="2026-01-01T00:00:01",
        op="c",
        version=1,
        valid_to_ts="2099-12-31T23:59:59",
        is_current=True,
    )
    assert "hash" not in row
