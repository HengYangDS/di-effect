"""CDC micro-batch step.

Responsibility: Run one CDC micro-batch with the previous checkpoint and watermark and return the
routed events and the next checkpoint and watermark.
Usage: Call ``run_micro_batch`` with the batch's events and the checkpoint and watermark the
previous batch returned.
Boundary: Does not read a source, store a checkpoint, build claims or land rows.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from datetime import datetime

from attrs import frozen

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import checkpoint_sort_key
from di_effect_data.cdc.events.normalize import normalize_cdc_events
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.late_policy import DEFAULT_LATE_POLICY
from di_effect_data.cdc.late_policy import LATE_POLICY_KEY
from di_effect_data.cdc.late_policy import apply_late_policy
from di_effect_data.cdc.late_policy import read_late_policy
from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.checkpoint import build_watermark

# ============================================================================
# Public API
# ============================================================================


@frozen
class MicroBatch:
    """The routed events of one CDC micro-batch and the state it leaves behind.

    Attributes:
        accepted: Normalized events the late policy accepted.
        dropped: Normalized events before the previous watermark dropped by the policy.
        quarantined: Normalized events before the previous watermark set aside by the policy.
        checkpoint: The next checkpoint, or the previous one when the batch did not advance.
        watermark: The next watermark, or the previous one when the batch did not advance.
    """

    accepted: tuple[Mapping[str, object], ...]
    dropped: tuple[Mapping[str, object], ...]
    quarantined: tuple[Mapping[str, object], ...]
    checkpoint: Row | None
    watermark: Row | None


def run_micro_batch(
    events: Iterable[Mapping[str, object]],
    *,
    checkpoint: Mapping[str, object] | None = None,
    watermark: Mapping[str, object] | None = None,
    policy: str = DEFAULT_LATE_POLICY,
    table: str | None = None,
    job: str | None = None,
) -> MicroBatch:
    """Run one CDC micro-batch from the previous checkpoint and watermark.

    An unknown late policy raises ``ValueError``. The watermark advances to the batch's latest
    source time and the checkpoint to its latest position; neither moves backwards. ``table``
    and ``job`` override the names the previous checkpoint and watermark carry.
    """
    if policy is None:
        raise ValueError("unsupported late policy: None")
    chosen = read_late_policy({LATE_POLICY_KEY: policy})
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    routed = _route(ordered, watermark, chosen)
    return MicroBatch(
        accepted=tuple(routed["accepted"]),
        dropped=tuple(routed["dropped"]),
        quarantined=tuple(routed["quarantined"]),
        checkpoint=_next_checkpoint(ordered, checkpoint, table),
        watermark=_next_watermark(ordered, watermark, job, table),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _route(
    ordered: list[Row],
    watermark: Mapping[str, object] | None,
    policy: str,
) -> dict[str, list[Mapping[str, object]]]:
    cutoff = _event_time(watermark)
    if cutoff is None:
        return {"accepted": list(ordered), "dropped": [], "quarantined": []}
    return apply_late_policy(ordered, watermark=cutoff, policy=policy)


def _event_time(watermark: Mapping[str, object] | None) -> str | None:
    if not watermark or watermark.get("event_time") in (None, ""):
        return None
    return str(watermark["event_time"])


def _position(checkpoint: Mapping[str, object] | None) -> tuple[datetime, int] | None:
    if not checkpoint or checkpoint.get("last_source_ts") in (None, ""):
        return None
    return checkpoint_sort_key(
        {
            "source_ts": str(checkpoint["last_source_ts"]),
            "source_seq": normalize_int(checkpoint.get("last_source_seq")),
        }
    )


def _copy(state: Mapping[str, object] | None) -> Row | None:
    if state is None:
        return None
    return {key: state[key] for key in state}


def _choose(caller: str | None, previous: object) -> str | None:
    if caller is not None:
        return caller
    return None if previous in (None, "") else str(previous)


def _next_checkpoint(
    ordered: list[Row],
    checkpoint: Mapping[str, object] | None,
    table: str | None,
) -> Row | None:
    if not ordered:
        return _copy(checkpoint)
    last = ordered[-1]
    prior = _position(checkpoint)
    if prior is not None and checkpoint_sort_key(last) <= prior:
        return _copy(checkpoint)
    previous_table = checkpoint.get("table") if checkpoint is not None else None
    return build_checkpoint([last], table=_choose(table, previous_table) or "orders")


def _next_watermark(
    ordered: list[Row],
    watermark: Mapping[str, object] | None,
    job: str | None,
    table: str | None,
) -> Row | None:
    if not ordered:
        return _copy(watermark)
    last = ordered[-1]
    prior = _event_time(watermark)
    if prior is not None and parse_ts(str(last["source_ts"])) <= parse_ts(prior):
        return _copy(watermark)
    previous_job = watermark.get("job") if watermark is not None else None
    previous_table = watermark.get("table_name") if watermark is not None else None
    return build_watermark(
        [last],
        job=_choose(job, previous_job) or "cdc",
        table_name=_choose(table, previous_table) or "orders",
    )
