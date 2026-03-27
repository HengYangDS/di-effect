"""Data platform monitoring helpers.

Responsibility: Format monitoring payloads for pipeline runs.
Usage: Use to report run status and metrics.
Boundary: Does not emit to external monitoring systems.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_data.cdc.events import parse_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_monitoring_snapshot',
    'compute_backpressure_ratio',
    'compute_cdc_lag_seconds',
    'compute_failure_rate',
    'compute_pit_merge_latency_s',
]

# ============================================================================
# Public API
# ============================================================================


def compute_backpressure_ratio(current: int, capacity: int) -> float:
    """Compute the current backpressure ratio.

    Args:
        current (int): Current in-flight items.
        capacity (int): Maximum capacity.

    Returns:
        float: Backpressure ratio between current and capacity.

    Raises:
        ValueError: If inputs are negative or capacity is zero.
    """
    if capacity <= 0:
        raise ValueError('capacity must be positive')
    if current < 0:
        raise ValueError('current must be non-negative')
    return current / float(capacity)


def compute_cdc_lag_seconds(events: Iterable[Mapping[str, object]]) -> Optional[float]:
    """Compute max CDC lag in seconds from event records.

    Args:
        events (Iterable[Mapping[str, object]]): Iterable of CDC event mappings.

    Returns:
        Optional[float]: Max lag in seconds or `None` if no timestamps are available.
    """
    lags = []
    for event in events:
        source_ts = event.get('source_ts')
        ingest_ts = event.get('ingest_ts') or source_ts
        if not source_ts or not ingest_ts:
            continue
        lag = (parse_ts(str(ingest_ts)) - parse_ts(str(source_ts))).total_seconds()
        lags.append(lag)
    if not lags:
        return None
    return max(lags)


def compute_pit_merge_latency_s(start_ts: str, end_ts: str) -> float:
    """Compute PIT merge latency in seconds.

    Args:
        start_ts (str): Merge start timestamp.
        end_ts (str): Merge end timestamp.

    Returns:
        float: Merge latency in seconds.
    """
    return (parse_ts(end_ts) - parse_ts(start_ts)).total_seconds()


def compute_failure_rate(total: int, failed: int) -> float:
    """Compute failure rate for runs.

    Args:
        total (int): Total number of runs.
        failed (int): Number of failed runs.

    Returns:
        float: Failure rate as a float.

    Raises:
        ValueError: If totals are invalid.
    """
    if total <= 0:
        raise ValueError('total must be positive')
    if failed < 0:
        raise ValueError('failed must be >= 0')
    return failed / float(total)


def build_monitoring_snapshot(
    *,
    cdc_events: Iterable[Mapping[str, object]],
    merge_start_ts: Optional[str] = None,
    merge_end_ts: Optional[str] = None,
    runs_total: Optional[int] = None,
    runs_failed: Optional[int] = None,
    stream_current: Optional[int] = None,
    stream_capacity: Optional[int] = None,
    snapshot_time: Optional[str] = None,
) -> dict:
    """Build a monitoring snapshot payload.

    Args:
        cdc_events (Iterable[Mapping[str, object]]): CDC event records used to compute lag.
        merge_start_ts (Optional[str]): Optional PIT merge start timestamp.
        merge_end_ts (Optional[str]): Optional PIT merge end timestamp.
        runs_total (Optional[int]): Optional total run count.
        runs_failed (Optional[int]): Optional failed run count.
        stream_current (Optional[int]): Optional current stream batch size.
        stream_capacity (Optional[int]): Optional stream batch capacity.
        snapshot_time (Optional[str]): Optional snapshot timestamp.

    Returns:
        dict: Monitoring snapshot payload.

    Raises:
        ValueError: If stream metrics are invalid.
    """
    payload: Dict[str, object] = {}
    if snapshot_time is None:
        snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    payload['snapshot_time'] = snapshot_time
    lag = compute_cdc_lag_seconds(cdc_events)
    if lag is not None:
        payload['data.cdc.lag_s'] = lag
    if merge_start_ts and merge_end_ts:
        payload['pit.merge.latency_s'] = compute_pit_merge_latency_s(merge_start_ts, merge_end_ts)
    if runs_total is not None and runs_failed is not None:
        payload['run.failure_rate'] = compute_failure_rate(runs_total, runs_failed)
    if stream_current is not None:
        if (
            not isinstance(stream_current, int)
            or isinstance(stream_current, bool)
            or stream_current < 0
        ):
            raise ValueError('stream_current must be a non-negative integer')
        payload['stream.batch_size'] = stream_current
    if stream_capacity is not None:
        if (
            not isinstance(stream_capacity, int)
            or isinstance(stream_capacity, bool)
            or stream_capacity <= 0
        ):
            raise ValueError('stream_capacity must be a positive integer')
        payload['stream.batch_capacity'] = stream_capacity
    if stream_current is not None and stream_capacity is not None:
        payload['stream.backpressure_ratio'] = compute_backpressure_ratio(
            stream_current,
            stream_capacity,
        )
    return payload
