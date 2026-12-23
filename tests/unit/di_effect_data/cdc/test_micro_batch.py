"""Tests for the CDC micro-batch checkpoint and watermark step."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.cdc.micro_batch import run_micro_batch
from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.checkpoint import build_watermark

# ============================================================================
# Private Helpers
# ============================================================================


def _event(
    pk: str,
    source_ts: str,
    source_seq: int,
    *,
    ingest_ts: str | None = None,
) -> dict[str, object]:
    return {
        "pk": pk,
        "op": "c",
        "source_ts": source_ts,
        "source_seq": source_seq,
        "ingest_ts": ingest_ts or "2026-01-02T10:00:30",
        "payload": {"pk": pk, "amount": source_seq},
    }


def _watermark(event_time: str) -> dict[str, object]:
    return build_watermark(
        [_event("w", event_time, 0)],
        job="cdc",
        table_name="orders",
        updated_at="2026-01-02T10:00:01",
    )


def _checkpoint(source_ts: str, source_seq: int, table: str = "orders") -> dict[str, object]:
    return build_checkpoint([_event("c", source_ts, source_seq)], table=table)


# ============================================================================
# Tests
# ============================================================================


def test_late_events_are_routed_against_the_previous_watermark() -> None:
    late = _event("1", "2026-01-02T09:59:00", 10)
    fresh = _event("2", "2026-01-02T10:01:00", 11)
    watermark = _watermark("2026-01-02T10:00:00")

    dropped = run_micro_batch([late, fresh], watermark=watermark, policy="drop")
    assert [event["pk"] for event in dropped.dropped] == ["1"]
    assert [event["pk"] for event in dropped.accepted] == ["2"]
    assert dropped.quarantined == ()

    reprocessed = run_micro_batch([late, fresh], watermark=watermark, policy="reprocess")
    assert [event["pk"] for event in reprocessed.accepted] == ["1", "2"]
    assert reprocessed.dropped == ()
    assert reprocessed.quarantined == ()

    quarantined = run_micro_batch([late, fresh], watermark=watermark, policy="quarantine")
    assert [event["pk"] for event in quarantined.quarantined] == ["1"]
    assert [event["pk"] for event in quarantined.accepted] == ["2"]
    assert quarantined.dropped == ()


def test_an_unknown_policy_is_refused() -> None:
    with pytest.raises(ValueError, match="late policy"):
        run_micro_batch([], policy="ignore")
    with pytest.raises(ValueError, match="late policy"):
        run_micro_batch([_event("1", "2026-01-02T10:01:00", 1)], policy="ignore")


def test_the_watermark_advances_and_never_moves_backwards() -> None:
    prior = _watermark("2026-01-02T10:00:00")
    later = run_micro_batch(
        [_event("1", "2026-01-02T10:03:00", 1), _event("2", "2026-01-02T10:05:00", 2)],
        watermark=prior,
    )
    assert later.watermark is not None
    assert later.watermark["event_time"] == "2026-01-02T10:05:00"

    older = run_micro_batch(
        [_event("3", "2026-01-02T09:00:00", 3), _event("4", "2026-01-02T09:30:00", 4)],
        watermark=prior,
    )
    assert older.watermark == prior


def test_the_checkpoint_advances_and_never_moves_backwards() -> None:
    prior = _checkpoint("2026-01-02T10:00:00", 5)
    later = run_micro_batch(
        [_event("1", "2026-01-02T10:01:00", 6), _event("2", "2026-01-02T10:02:00", 7)],
        checkpoint=prior,
    )
    assert later.checkpoint is not None
    assert later.checkpoint["last_source_ts"] == "2026-01-02T10:02:00"
    assert later.checkpoint["last_source_seq"] == 7

    older = run_micro_batch(
        [_event("3", "2026-01-02T09:00:00", 1), _event("4", "2026-01-02T10:00:00", 5)],
        checkpoint=prior,
    )
    assert older.checkpoint == prior


def test_an_empty_batch_keeps_the_checkpoint_and_watermark() -> None:
    checkpoint = _checkpoint("2026-01-02T10:00:00", 5)
    watermark = _watermark("2026-01-02T10:00:00")
    result = run_micro_batch([], checkpoint=checkpoint, watermark=watermark)
    assert result.accepted == ()
    assert result.dropped == ()
    assert result.quarantined == ()
    assert result.checkpoint == checkpoint
    assert result.watermark == watermark

    first = run_micro_batch([])
    assert first.checkpoint is None
    assert first.watermark is None
