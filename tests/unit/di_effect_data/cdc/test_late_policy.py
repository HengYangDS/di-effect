"""Tests for the late-event policy reader and router."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.cdc.late_policy import apply_late_policy
from di_effect_data.cdc.late_policy import read_late_policy

# ============================================================================
# Private Helpers
# ============================================================================


def _events() -> list[dict[str, object]]:
    return [
        {"pk": "1", "source_ts": "2026-01-02T09:00:00"},
        {"pk": "2", "source_ts": "2026-01-02T09:05:00"},
        {"pk": "3", "source_ts": "2026-01-02T09:10:00"},
    ]


# ============================================================================
# Tests
# ============================================================================


def test_read_late_policy_returns_the_declared_policy() -> None:
    for policy in ("drop", "reprocess", "quarantine"):
        assert read_late_policy({"backfill.late_policy": policy}) == policy


def test_read_late_policy_defaults_to_reprocess() -> None:
    assert read_late_policy({}) == "reprocess"


def test_read_late_policy_refuses_an_unknown_policy() -> None:
    with pytest.raises(ValueError, match="late policy"):
        read_late_policy({"backfill.late_policy": "ignore"})


def test_apply_late_policy_reprocesses_events_before_the_watermark() -> None:
    events = _events()
    routed = apply_late_policy(events, watermark="2026-01-02T09:05:00", policy="reprocess")
    assert routed["accepted"] == events
    assert routed["dropped"] == []
    assert routed["quarantined"] == []


def test_apply_late_policy_drops_events_before_the_watermark() -> None:
    events = _events()
    routed = apply_late_policy(events, watermark="2026-01-02T09:05:00", policy="drop")
    assert routed["accepted"] == events[1:]
    assert routed["dropped"] == events[:1]
    assert routed["quarantined"] == []


def test_apply_late_policy_quarantines_events_before_the_watermark() -> None:
    events = _events()
    routed = apply_late_policy(events, watermark="2026-01-02T09:05:00", policy="quarantine")
    assert routed["accepted"] == events[1:]
    assert routed["dropped"] == []
    assert routed["quarantined"] == events[:1]


def test_apply_late_policy_accepts_events_at_or_after_the_watermark() -> None:
    events = _events()
    for policy in ("drop", "reprocess", "quarantine"):
        routed = apply_late_policy(events, watermark="2026-01-02T09:05:00", policy=policy)
        assert routed["accepted"][-2:] == events[1:]


def test_apply_late_policy_defaults_to_reprocess() -> None:
    events = _events()
    assert apply_late_policy(events, watermark="2026-01-02T09:05:00") == apply_late_policy(
        events, watermark="2026-01-02T09:05:00", policy="reprocess"
    )


def test_read_late_policy_trims_and_folds_the_declared_value() -> None:
    assert read_late_policy({"backfill.late_policy": " Quarantine "}) == "quarantine"


def test_apply_late_policy_refuses_an_unknown_policy() -> None:
    with pytest.raises(ValueError, match="late policy"):
        apply_late_policy(_events(), watermark="2026-01-02T09:05:00", policy="ignore")
