"""Tests for monitoring helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.artifacts.snapshots.monitoring import build_monitoring_snapshot
from di_effect_data.artifacts.snapshots.monitoring import compute_backpressure_ratio
from di_effect_data.artifacts.snapshots.monitoring import compute_cdc_lag_seconds
from di_effect_data.artifacts.snapshots.monitoring import compute_failure_rate
from di_effect_data.artifacts.snapshots.monitoring import compute_pit_merge_latency_s

# ============================================================================
# Tests
# ============================================================================


def test_compute_backpressure_ratio() -> None:
    assert compute_backpressure_ratio(10, 20) == 0.5
    assert compute_backpressure_ratio(0, 5) == 0.0
    with pytest.raises(ValueError):
        compute_backpressure_ratio(-1, 10)
    with pytest.raises(ValueError):
        compute_backpressure_ratio(1, 0)


def test_compute_cdc_lag_seconds() -> None:
    events = [
        {
            "source_ts": "2026-01-01T00:00:00",
            "ingest_ts": "2026-01-01T00:00:05",
        },
        {
            "source_ts": "2026-01-01T00:01:00",
            "ingest_ts": "2026-01-01T00:01:02",
        },
    ]
    assert compute_cdc_lag_seconds(events) == 5.0


def test_compute_cdc_lag_seconds_empty() -> None:
    assert compute_cdc_lag_seconds([{"source_ts": None}]) is None


def test_compute_cdc_lag_seconds_refuses_an_event_without_ingest_ts() -> None:
    with pytest.raises(ValueError, match="ingest_ts"):
        compute_cdc_lag_seconds([{"source_ts": "2026-01-01T00:00:00"}])


def test_compute_pit_merge_latency_s() -> None:
    assert compute_pit_merge_latency_s("2026-01-01T00:00:00", "2026-01-01T00:00:10") == 10.0


def test_compute_failure_rate() -> None:
    assert compute_failure_rate(10, 2) == 0.2
    with pytest.raises(ValueError):
        compute_failure_rate(0, 0)
    with pytest.raises(ValueError):
        compute_failure_rate(1, -1)


def test_build_monitoring_snapshot() -> None:
    payload = build_monitoring_snapshot(
        cdc_events=[{"source_ts": "2026-01-01T00:00:00", "ingest_ts": "2026-01-01T00:00:01"}],
        merge_start_ts="2026-01-01T00:00:00",
        merge_end_ts="2026-01-01T00:00:03",
        runs_total=5,
        runs_failed=1,
        stream_current=4,
        stream_capacity=10,
        snapshot_time="2026-01-01T00:00:10",
    )
    assert payload["data.cdc.lag_s"] == 1.0
    assert payload["pit.merge.latency_s"] == 3.0
    assert payload["run.failure_rate"] == 0.2
    assert payload["stream.batch_size"] == 4
    assert payload["stream.batch_capacity"] == 10
    assert payload["stream.backpressure_ratio"] == 0.4


def test_build_monitoring_snapshot_minimal() -> None:
    payload = build_monitoring_snapshot(cdc_events=[], snapshot_time="2026-01-01T00:00:00")
    assert payload == {"snapshot_time": "2026-01-01T00:00:00"}


def test_build_monitoring_snapshot_invalid_stream_values() -> None:
    with pytest.raises(ValueError):
        build_monitoring_snapshot(cdc_events=[], stream_current=-1)
    with pytest.raises(ValueError):
        build_monitoring_snapshot(cdc_events=[], stream_capacity=0)
