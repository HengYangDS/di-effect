"""Tests for immutable CDC claims and their as-of-k derived view."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.cdc.state.claims import FAR_FUTURE_TS
from di_effect_data.cdc.state.claims import as_of_view
from di_effect_data.cdc.state.claims import build_claim
from di_effect_data.cdc.state.claims import build_claims
from di_effect_data.cdc.state.claims import claims_from_view
from di_effect_data.cdc.state.zipper import apply_cdc_events
from di_effect_data.cdc.state.zipper import merge_cdc_events

# ============================================================================
# Private Helpers
# ============================================================================

_CLAIM_FIELDS = {
    "pk",
    "op",
    "payload",
    "hash",
    "valid_from",
    "valid_to",
    "event_time",
    "ingested_at",
    "known_from",
    "source_priority",
    "source_position",
    "revision",
    "finality",
    "source_published_at",
    "source_published_basis",
}


def _event(
    pk: str,
    op: str,
    source_ts: str,
    ingest_ts: str,
    amount: float | None = None,
    **extra: object,
) -> dict[str, object]:
    event: dict[str, object] = {
        "pk": pk,
        "op": op,
        "source_ts": source_ts,
        "source_seq": extra.pop("source_seq", 1),
        "ingest_ts": ingest_ts,
        "payload": None if op == "d" else {"amount": amount},
    }
    event.update(extra)
    return event


def _stream() -> list[dict[str, object]]:
    return [
        _event("1", "c", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0, source_seq=1),
        _event("1", "u", "2026-01-01T00:02:00", "2026-01-01T00:02:10", 15.0, source_seq=2),
        _event("1", "u", "2026-01-01T00:01:00", "2026-01-01T00:05:00", 12.0, source_seq=3),
    ]


def _spans(rows: list[dict[str, object]]) -> list[tuple[str, str, str]]:
    return [
        (str(row["valid_from_ts"]), str(row["valid_to_ts"]), str(row["payload"])) for row in rows
    ]


# ============================================================================
# Tests
# ============================================================================


def test_a_claim_carries_valid_time_arrival_time_and_knowledge_time_apart() -> None:
    claim = build_claim(
        _event(
            "1",
            "c",
            "2026-01-01T00:00:00",
            "2026-01-01T00:00:30",
            10.0,
            source_seq=3,
            known_from="2026-01-01T00:01:00",
        )
    )
    assert set(claim) == _CLAIM_FIELDS
    assert claim["valid_from"] == "2026-01-01T00:00:00"
    assert claim["event_time"] == "2026-01-01T00:00:00"
    assert claim["ingested_at"] == "2026-01-01T00:00:30"
    assert claim["known_from"] == "2026-01-01T00:01:00"
    assert claim["source_position"] == 3
    assert claim["finality"] == "final"
    assert claim["source_published_at"] is None
    assert claim["source_published_basis"] is None


def test_a_provider_time_needs_a_declared_basis() -> None:
    event = _event(
        "1",
        "c",
        "2026-01-01T00:00:00",
        "2026-01-01T00:00:30",
        1.0,
        source_published_at="2025-12-31T23:59:00",
    )
    with pytest.raises(ValueError, match="source_published_basis"):
        build_claim(event)
    with pytest.raises(ValueError, match="source_published_basis"):
        build_claim({**event, "source_published_basis": "guess"})
    claim = build_claim({**event, "source_published_at": None, "source_published_basis": "unknown"})
    assert claim["source_published_at"] is None
    assert claim["source_published_basis"] == "unknown"


def test_a_provider_time_with_a_basis_is_recorded() -> None:
    claim = build_claim(
        _event(
            "1",
            "c",
            "2026-01-01T00:00:00",
            "2026-01-01T00:00:30",
            1.0,
            source_published_at="2025-12-31T23:59:00",
            source_published_basis="provider_field",
        )
    )
    assert claim["source_published_at"] == "2025-12-31T23:59:00"
    assert claim["source_published_basis"] == "provider_field"


def test_an_unknown_finality_is_refused() -> None:
    with pytest.raises(ValueError, match="finality"):
        build_claim(
            _event("1", "c", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 1.0, finality="draft")
        )


def test_a_read_at_an_earlier_knowledge_cutoff_returns_the_old_state() -> None:
    claims = build_claims(_stream())
    early = as_of_view(claims, as_of="2026-01-01T00:03:00")
    assert _spans(early) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:02:00", '{"amount": 10.0}'),
        ("2026-01-01T00:02:00", FAR_FUTURE_TS, '{"amount": 15.0}'),
    ]
    assert early == merge_cdc_events(_stream()[:2])


def test_an_earlier_cutoff_excludes_a_later_known_claim() -> None:
    claims = build_claims(_stream())
    before_late = as_of_view(claims, as_of="2026-01-01T00:04:00")
    assert [row["payload"] for row in before_late] == ['{"amount": 10.0}', '{"amount": 15.0}']
    after_late = as_of_view(claims, as_of="2026-01-01T00:06:00")
    assert _spans(after_late) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:01:00", '{"amount": 10.0}'),
        ("2026-01-01T00:01:00", "2026-01-01T00:02:00", '{"amount": 12.0}'),
        ("2026-01-01T00:02:00", FAR_FUTURE_TS, '{"amount": 15.0}'),
    ]


def test_a_late_event_appends_a_claim_and_never_inverts_an_interval() -> None:
    current = merge_cdc_events(
        [_event("1", "u", "2026-01-01T00:02:00", "2026-01-01T00:02:10", 15.0)]
    )
    late = _event("1", "u", "2026-01-01T00:01:00", "2026-01-01T00:05:00", 12.0, source_seq=2)
    rows = apply_cdc_events(current, [late])
    assert _spans(rows) == [
        ("2026-01-01T00:01:00", "2026-01-01T00:02:00", '{"amount": 12.0}'),
        ("2026-01-01T00:02:00", FAR_FUTURE_TS, '{"amount": 15.0}'),
    ]
    assert all(str(row["valid_from_ts"]) < str(row["valid_to_ts"]) for row in rows)
    assert [row["is_current"] for row in rows] == [False, True]
    assert _spans(current) == [("2026-01-01T00:02:00", FAR_FUTURE_TS, '{"amount": 15.0}')]


def test_a_late_event_changes_only_the_read_at_a_later_cutoff() -> None:
    before = build_claims(_stream()[:2])
    after = build_claims(_stream())
    assert as_of_view(before, as_of="2026-01-01T00:03:00") == as_of_view(
        after, as_of="2026-01-01T00:03:00"
    )
    assert as_of_view(before, as_of="2026-01-01T00:06:00") != as_of_view(
        after, as_of="2026-01-01T00:06:00"
    )


def test_merge_equals_apply() -> None:
    events = [
        *_stream(),
        _event("1", "d", "2026-01-01T00:04:00", "2026-01-01T00:04:10", source_seq=4),
    ]
    assert apply_cdc_events([], events) == merge_cdc_events(events)
    batched = apply_cdc_events(apply_cdc_events([], events[:2]), events[2:])
    assert batched == merge_cdc_events(events)
    one_by_one: list[dict[str, object]] = []
    for event in events:
        one_by_one = apply_cdc_events(one_by_one, [event])
    assert one_by_one == merge_cdc_events(events)


def test_merge_equals_apply_with_a_late_event() -> None:
    events = _stream()
    view = apply_cdc_events(apply_cdc_events([], events[:2]), events[2:])
    assert view == merge_cdc_events(events)
    assert _spans(view)[1] == ("2026-01-01T00:01:00", "2026-01-01T00:02:00", '{"amount": 12.0}')


def test_the_derivation_is_idempotent() -> None:
    events = [
        *_stream(),
        _event(
            "2",
            "c",
            "2026-01-01T00:00:00",
            "2026-01-01T00:00:10",
            5.0,
            valid_to="2026-01-01T00:04:00",
        ),
        _event("2", "c", "2026-01-01T00:06:00", "2026-01-01T00:06:10", 7.0, source_seq=2),
    ]
    view = as_of_view(build_claims(events))
    again = as_of_view(claims_from_view(view))
    assert again == view
    assert as_of_view(claims_from_view(again)) == view
    assert [row["pk"] for row in view] == ["1", "1", "1", "2", "2"]
    assert [row["valid_from_ts"] for row in view if row["pk"] == "2"] == [
        "2026-01-01T00:00:00",
        "2026-01-01T00:06:00",
    ]
    assert [row["valid_to_ts"] for row in view if row["pk"] == "2"] == [
        "2026-01-01T00:04:00",
        FAR_FUTURE_TS,
    ]


def test_a_claim_at_a_later_valid_time_keeps_its_boundary() -> None:
    rows = merge_cdc_events(
        [
            _event("1", "u", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0, source_seq=1),
            _event("1", "u", "2026-01-01T00:10:00", "2026-01-01T00:10:10", 10.0, source_seq=2),
        ]
    )
    assert _spans(rows) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:10:00", '{"amount": 10.0}'),
        ("2026-01-01T00:10:00", FAR_FUTURE_TS, '{"amount": 10.0}'),
    ]


def test_a_spoofed_hash_does_not_merge_different_payloads() -> None:
    events = [
        _event(
            "1",
            "u",
            "2026-01-01T00:00:00",
            "2026-01-01T00:00:10",
            10.0,
            source_seq=1,
            hash="sha256:same",
        ),
        _event(
            "1",
            "u",
            "2026-01-01T00:05:00",
            "2026-01-01T00:05:10",
            20.0,
            source_seq=2,
            hash="sha256:same",
        ),
    ]
    rows = merge_cdc_events(events)
    assert [row["payload"] for row in rows] == ['{"amount": 10.0}', '{"amount": 20.0}']


def test_a_final_claim_wins_a_tie_with_a_provisional_one() -> None:
    base = _event("1", "u", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0)
    provisional = {**base, "finality": "provisional", "payload": {"amount": 1.0}}
    final = {**base, "finality": "final", "payload": {"amount": 2.0}}
    assert [row["payload"] for row in merge_cdc_events([provisional, final])] == ['{"amount": 2.0}']
    assert [row["payload"] for row in merge_cdc_events([final, provisional])] == ['{"amount": 2.0}']
    assert [row["finality"] for row in merge_cdc_events([final, provisional])] == ["final"]


def test_claim_times_are_checked() -> None:
    with pytest.raises(ValueError, match="valid_to"):
        build_claim(
            _event(
                "1",
                "c",
                "2026-01-01T00:05:00",
                "2026-01-01T00:05:10",
                1.0,
                valid_to="2026-01-01T00:05:00",
            )
        )
    with pytest.raises(ValueError, match="known_from"):
        build_claim(
            _event(
                "1",
                "c",
                "2026-01-01T00:00:00",
                "2026-01-01T00:05:10",
                1.0,
                known_from="2026-01-01T00:05:00",
            )
        )
    with pytest.raises(ValueError, match="FAR_FUTURE_TS"):
        build_claim(_event("1", "c", "2100-01-01T00:00:00", "2100-01-01T00:00:10", 1.0))


def test_merge_equals_apply_with_an_explicit_valid_to() -> None:
    events = [
        _event("1", "c", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0, source_seq=1),
        _event(
            "1",
            "u",
            "2026-01-01T00:05:00",
            "2026-01-01T00:05:10",
            20.0,
            source_seq=2,
            valid_to="2026-01-01T00:10:00",
        ),
        _event("1", "u", "2026-01-01T00:07:00", "2026-01-01T00:20:10", 30.0, source_seq=3),
    ]
    merged = merge_cdc_events(events)
    applied = apply_cdc_events(apply_cdc_events([], events[:2]), events[2:])
    assert applied == merged
    assert _spans(merged) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:05:00", '{"amount": 10.0}'),
        ("2026-01-01T00:05:00", "2026-01-01T00:07:00", '{"amount": 20.0}'),
        ("2026-01-01T00:07:00", FAR_FUTURE_TS, '{"amount": 30.0}'),
    ]


def test_merge_equals_apply_when_a_late_event_arrives_after_a_repeated_value() -> None:
    unchanged = _event("1", "u", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0, source_seq=1)
    repeat = _event("1", "u", "2026-01-01T00:10:00", "2026-01-01T00:10:10", 10.0, source_seq=2)
    late = _event("1", "u", "2026-01-01T00:05:00", "2026-01-01T00:20:10", 12.0, source_seq=3)
    merged = merge_cdc_events([unchanged, repeat, late])
    applied = apply_cdc_events(merge_cdc_events([unchanged, repeat]), [late])
    assert applied == merged
    assert _spans(merged) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:05:00", '{"amount": 10.0}'),
        ("2026-01-01T00:05:00", "2026-01-01T00:10:00", '{"amount": 12.0}'),
        ("2026-01-01T00:10:00", FAR_FUTURE_TS, '{"amount": 10.0}'),
    ]


def test_the_winner_at_equal_knowledge_time_follows_priority_then_revision() -> None:
    base = _event("1", "c", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 1.0)
    preferred = {**base, "payload": {"amount": 2.0}, "source_priority": 1}
    revised = {**preferred, "payload": {"amount": 3.0}, "revision": 1}
    claims = build_claims([base, preferred, revised])
    assert [row["payload"] for row in as_of_view(claims)] == ['{"amount": 3.0}']
    reversed_claims = build_claims([revised, preferred, base])
    assert as_of_view(reversed_claims) == as_of_view(claims)


def test_a_delete_closes_the_interval() -> None:
    events = [
        _event("1", "c", "2026-01-01T00:00:00", "2026-01-01T00:00:10", 10.0, source_seq=1),
        _event("1", "d", "2026-01-01T00:02:00", "2026-01-01T00:02:10", source_seq=2),
    ]
    rows = merge_cdc_events(events)
    assert [
        (row["op"], row["valid_from_ts"], row["valid_to_ts"], row["is_current"]) for row in rows
    ] == [
        ("c", "2026-01-01T00:00:00", "2026-01-01T00:02:00", False),
        ("d", "2026-01-01T00:02:00", FAR_FUTURE_TS, True),
    ]
    assert rows[-1]["payload"] == ""


def test_an_explicit_valid_to_ends_the_interval() -> None:
    event = _event(
        "1",
        "c",
        "2026-01-01T00:00:00",
        "2026-01-01T00:00:10",
        10.0,
        valid_to="2026-01-01T00:05:00",
    )
    rows = merge_cdc_events([event])
    assert _spans(rows) == [
        ("2026-01-01T00:00:00", "2026-01-01T00:05:00", '{"amount": 10.0}'),
    ]
    assert rows[0]["is_current"] is False
