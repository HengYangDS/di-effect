"""Tests for fusion helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.cdc.multi_source import build_fused_cdc_payload
from di_effect_data.cdc.multi_source import build_multi_source_cdc_payload
from di_effect_data.cdc.multi_source import merge_latest_rows
from di_effect_data.cdc.state.zipper import merge_cdc_events

# ============================================================================
# Tests
# ============================================================================


def test_merge_latest_rows_selects_latest() -> None:
    rdbms_rows = [
        {"order_id": 1, "updated_at": 10, "source": "rdbms"},
        {"order_id": 2, "updated_at": 10, "source": "rdbms"},
    ]
    csv_rows = [
        {"order_id": 2, "updated_at": 20, "source": "csv"},
        {"order_id": 3, "updated_at": 5, "source": "csv"},
    ]
    merged = merge_latest_rows(rdbms_rows, csv_rows, key_field="order_id", ts_field="updated_at")
    merged_ids = sorted(int(item["order_id"]) for item in merged)
    assert merged_ids == [1, 2, 3]


def test_merge_latest_rows_skips_older_rows() -> None:
    rdbms_rows = [
        {"order_id": 1, "updated_at": 20, "source": "rdbms"},
    ]
    csv_rows = [
        {"order_id": 1, "updated_at": 10, "source": "csv"},
    ]
    merged = merge_latest_rows(rdbms_rows, csv_rows, key_field="order_id", ts_field="updated_at")
    assert merged[0]["source"] == "rdbms"


def test_build_multi_source_cdc_payload_metrics() -> None:
    rdbms_rows = [
        {"order_id": 1, "updated_at": 10, "source": "rdbms"},
    ]
    csv_rows = [
        {"order_id": 1, "updated_at": 20, "source": "csv"},
        {"order_id": 2, "updated_at": 30, "source": "csv"},
        {"order_id": 3, "updated_at": 40, "source": "api"},
    ]
    payload = build_multi_source_cdc_payload(rdbms_rows, csv_rows, ingest_ts="2026-01-01T00:45:00")
    metrics = payload["metrics"]
    assert metrics["input_counts"]["rdbms"] == 1
    assert metrics["input_counts"]["csv"] == 3
    assert metrics["unique_keys"] == 3
    assert metrics["overlap_keys"] == 1
    assert metrics["events_total"] == 4
    assert metrics["latest_source"] == {"rdbms": 0, "csv": 3}


def test_fused_cdc_orders_three_sources_without_mutating_rows() -> None:
    database = {"id": 1, "updated_at": 20, "source": "wrong", "value": "database"}
    api = {"id": 1, "updated_at": 10, "value": "api"}
    csv = {"id": 2, "updated_at": 20, "value": "csv"}
    payload = build_fused_cdc_payload(
        {"database": iter((database,)), "api": iter((api,)), "csv": iter((csv,))},
        ingest_ts="2026-01-01T00:30:00",
    )

    assert payload["metrics"] == {
        "input_counts": {"database": 1, "api": 1, "csv": 1},
        "unique_keys": 2,
        "overlap_keys": 1,
        "events_total": 3,
        "latest_source": {"database": 1, "api": 0, "csv": 1},
    }
    events = payload["events"]
    assert [event["payload"] for event in events] == [
        {"id": 1, "value": "api"},
        {"id": 1, "value": "database"},
        {"id": 2, "value": "csv"},
    ]
    assert [event["source_seq"] for event in events] == [1, 2, 1]
    assert [event["op"] for event in events] == ["u", "u", "u"]
    assert [event["source_ts"] for event in events] == [
        "2026-01-01T00:10:00",
        "2026-01-01T00:20:00",
        "2026-01-01T00:20:00",
    ]
    assert all(event["ingest_ts"] == "2026-01-01T00:30:00" for event in events)
    assert all(event["hash"].startswith("sha256:") for event in events)
    assert database["source"] == "wrong"
    assert "source" not in api
    assert "source" not in csv


@pytest.mark.parametrize("after_fields", [None, (), ("value", "missing"), ("key", "value")])
def test_fused_cdc_projection_keeps_key_and_empty_source_counts(
    after_fields: tuple[str, ...] | None,
) -> None:
    payload = build_fused_cdc_payload(
        {"first": ({"key": 1, "tick": 2, "value": None, "extra": 3},), "empty": ()},
        ingest_ts="2026-01-01T00:30:00",
        key_field="key",
        ts_field="tick",
        source_field="origin",
        after_fields=after_fields,
    )
    expected = {"key": 1, "value": None, "extra": 3}
    if after_fields is not None:
        expected = {"key": 1}
        if "value" in after_fields:
            expected["value"] = None
    assert payload["events"][0]["payload"] == expected
    assert payload["metrics"]["input_counts"] == {"first": 1, "empty": 0}
    assert payload["metrics"]["latest_source"] == {"first": 1, "empty": 0}


def test_fused_cdc_empty_sources() -> None:
    assert build_fused_cdc_payload({}, ingest_ts="2026-01-01T00:30:00") == {
        "events": [],
        "metrics": {
            "input_counts": {},
            "unique_keys": 0,
            "overlap_keys": 0,
            "events_total": 0,
            "latest_source": {},
        },
    }


def test_multi_source_cdc_keeps_row_origin_and_create_semantics() -> None:
    payload = build_multi_source_cdc_payload(
        iter(
            (
                {"order_id": 1, "updated_at": 10, "source": "rdbms", "value": "db"},
                {"order_id": 2, "updated_at": 30, "source": "rdbms", "value": "later"},
            )
        ),
        iter(
            (
                {"order_id": 1, "updated_at": 10, "source": "csv", "value": "tie"},
                {"order_id": 2, "updated_at": 5, "source": "api", "value": "earlier"},
            )
        ),
        ingest_ts="2026-01-01T00:45:00",
        after_fields=("value", "missing"),
    )
    events = payload["events"]
    assert [event["op"] for event in events] == ["u", "c", "u", "u"]
    assert [event["source_seq"] for event in events] == [1, 1, 2, 2]
    assert [event["payload"] for event in events] == [
        {"order_id": 2, "value": "earlier"},
        {"order_id": 1, "value": "db"},
        {"order_id": 1, "value": "tie"},
        {"order_id": 2, "value": "later"},
    ]
    assert payload["metrics"]["latest_source"] == {"rdbms": 2, "csv": 0}
    assert payload["metrics"]["overlap_keys"] == 2


def test_merge_latest_rows_keeps_the_first_source_on_equal_timestamp() -> None:
    first = {"id": 1, "updated_at": 10, "value": "first"}
    last = {"id": 1, "updated_at": 10, "value": "last"}
    assert merge_latest_rows(
        iter((first,)), iter((last,)), key_field="id", ts_field="updated_at"
    ) == [first]
    assert merge_latest_rows(
        iter((last,)), iter((first,)), key_field="id", ts_field="updated_at"
    ) == [last]


def test_fused_cdc_equal_timestamps_follow_declared_source_priority() -> None:
    database = ({"id": 1, "updated_at": 10, "value": "database"},)
    api = ({"id": 1, "updated_at": 10, "value": "api"},)
    payload = build_fused_cdc_payload(
        {"database": database, "api": api}, ingest_ts="2026-01-01T01:00:00"
    )
    assert payload["metrics"]["latest_source"] == {"database": 1, "api": 0}
    assert [event["source_priority"] for event in payload["events"]] == [2, 1]
    view = merge_cdc_events(payload["events"])
    assert [row["payload"] for row in view] == ['{"id": 1, "value": "database"}']
    reversed_payload = build_fused_cdc_payload(
        {"api": api, "database": database}, ingest_ts="2026-01-01T01:00:00"
    )
    assert reversed_payload["metrics"]["latest_source"] == {"api": 1, "database": 0}


def test_multi_source_priority_follows_the_declared_source_not_the_row_label() -> None:
    rdbms_rows = (
        {"order_id": 1, "updated_at": 10, "source": "vendor_a", "value": "database"},
        {"order_id": 2, "updated_at": 10, "value": "database"},
    )
    csv_rows = ({"order_id": 1, "updated_at": 10, "source": "vendor_b", "value": "csv"},)
    payload = build_multi_source_cdc_payload(rdbms_rows, csv_rows, ingest_ts="2026-01-02T00:00:00")
    assert payload["metrics"]["latest_source"] == {"rdbms": 2, "csv": 0}
    assert [event["op"] for event in payload["events"]] == ["c", "c", "u"]
    assert [event["source_priority"] for event in payload["events"]] == [2, 2, 1]
    view = merge_cdc_events(payload["events"])
    assert [row["payload"] for row in view] == [
        '{"order_id": 1, "value": "database"}',
        '{"order_id": 2, "value": "database"}',
    ]


def test_fused_cdc_refuses_rows_without_ingest_time() -> None:
    rows = {"database": ({"id": 1, "updated_at": 10, "value": "database"},)}
    with pytest.raises(ValueError, match="ingest_ts"):
        build_fused_cdc_payload(rows)
    with pytest.raises(ValueError, match="ingest_ts"):
        build_fused_cdc_payload(rows, ingest_ts="")


def test_multi_source_cdc_refuses_a_missing_ingest_time() -> None:
    rows = ({"order_id": 1, "updated_at": 10, "source": "rdbms"},)
    with pytest.raises(ValueError, match="ingest_ts"):
        build_multi_source_cdc_payload(rows, ())
    with pytest.raises(ValueError, match="ingest_ts"):
        build_multi_source_cdc_payload(rows, (), ingest_ts="")
