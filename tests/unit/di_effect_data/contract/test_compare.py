"""Tests for the two-source compare, its difference rows and the gate."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.contract.claims import build_claim
from di_effect_data.contract.claims import build_correction
from di_effect_data.contract.compare import compare_sources
from examples.data_platform.quant._daily_two_source.runner import build_daily_two_source_payload

# ============================================================================
# Test Data
# ============================================================================

DATASET = "quant.daily_bars"
LEFT = "vendor_primary"
RIGHT = "vendor_backup"
K1 = "2026-01-05T09:00:00"
K2 = "2026-01-05T15:00:00"
DAY_START = "2026-01-02T00:00:00"
DAY_END = "2026-01-03T00:00:00"
LEFT_AAPL = {"close": "10.00", "volume": "100"}
RIGHT_AAPL = {"close": "10.05", "volume": "100"}
EQUAL = {"close": "20.00", "volume": "200"}

# ============================================================================
# Private Helpers
# ============================================================================


def _contract(
    *,
    rule_version: str = "arb-1",
    fields: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "id": DATASET,
        "version": "1.0.0",
        "comparison": {
            "fields": fields
            if fields is not None
            else [
                {
                    "name": "close",
                    "comparator": "decimal",
                    "threshold": "0.01",
                    "precision": 2,
                    "null_semantics": "equal",
                },
                {"name": "volume", "comparator": "exact", "null_semantics": "equal"},
            ]
        },
        "arbitration": [
            {
                "rule_version": rule_version,
                "tie_break": "declared-priority",
                "evidence_level": "digest",
                "candidates": [LEFT, RIGHT],
            }
        ],
    }


def _claim(
    claim_id: str,
    source: str,
    pk: str,
    payload: dict[str, str],
    *,
    known_from: str = K1,
) -> dict[str, object]:
    return build_claim(
        {
            "claim_id": claim_id,
            "dataset": DATASET,
            "pk": pk,
            "source": source,
            "source_kind": "vendor",
            "payload": payload,
            "valid_from": DAY_START,
            "valid_to": DAY_END,
            "ingested_at": known_from,
            "known_from": known_from,
        }
    )


def _pair() -> list[dict[str, object]]:
    return [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("left-MSFT", LEFT, "MSFT|2026-01-02", EQUAL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", RIGHT_AAPL),
        _claim("right-MSFT", RIGHT, "MSFT|2026-01-02", EQUAL),
    ]


def _correction(**overrides: object) -> dict[str, object]:
    record: dict[str, object] = {
        "claim_id": "corr-AAPL",
        "dataset": DATASET,
        "pk": "AAPL|2026-01-02",
        "source": RIGHT,
        "target": "right-AAPL",
        "binding": "claim",
        "content_type": "overwrite",
        "payload": LEFT_AAPL,
        "valid_from": DAY_START,
        "ingested_at": K2,
        "submitter": "analyst",
        "approver": "reviewer",
        "reason": "restatement",
        "evidence_ref": "evidence://restatement/1",
        "before_digest": payload_hash(RIGHT_AAPL),
        "after_digest": payload_hash(LEFT_AAPL),
        "idempotency_key": "corr-key-1",
    }
    record.update(overrides)
    return record


# ============================================================================
# Tests
# ============================================================================


def test_two_sources_are_compared_at_one_knowledge_cutoff() -> None:
    result = compare_sources(_contract(), _pair(), left=LEFT, right=RIGHT, as_of=K1)

    assert result.checked_keys == 2
    assert len(result.differences) == 1
    difference = result.differences[0]
    assert difference["pk"] == "AAPL|2026-01-02"
    assert difference["field"] == "close"
    assert difference["kind"] == "decimal"
    assert difference["magnitude"] == "0.05"
    assert result.gate == "block"
    assert result.verdicts == ()

    equal = compare_sources(
        _contract(),
        [
            _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
            _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
        ],
        left=LEFT,
        right=RIGHT,
        as_of=K1,
    )
    assert equal.differences == ()
    assert equal.gate == "pass"


def test_difference_rows_keep_digests_and_magnitudes_only() -> None:
    result = compare_sources(_contract(), _pair(), left=LEFT, right=RIGHT, as_of=K1)
    difference = result.differences[0]

    assert set(difference) == {"pk", "field", "kind", "magnitude", "left_digest", "right_digest"}
    assert difference["left_digest"] == payload_hash(LEFT_AAPL)
    assert difference["right_digest"] == payload_hash(RIGHT_AAPL)
    text = json.dumps(difference, sort_keys=True)
    assert "10.00" not in text
    assert "10.05" not in text


def test_decimal_threshold_and_null_semantics() -> None:
    within = compare_sources(
        _contract(),
        [
            _claim("left", LEFT, "AAPL|2026-01-02", {"close": "10.004", "volume": "100"}),
            _claim("right", RIGHT, "AAPL|2026-01-02", {"close": "10.00", "volume": "100"}),
        ],
        left=LEFT,
        right=RIGHT,
        as_of=K1,
    )
    assert within.differences == ()

    both_null = compare_sources(
        _contract(),
        [
            _claim("left", LEFT, "AAPL|2026-01-02", {"close": None, "volume": "100"}),
            _claim("right", RIGHT, "AAPL|2026-01-02", {"close": None, "volume": "100"}),
        ],
        left=LEFT,
        right=RIGHT,
        as_of=K1,
    )
    assert both_null.differences == ()

    one_null = compare_sources(
        _contract(),
        [
            _claim("left", LEFT, "AAPL|2026-01-02", {"close": None, "volume": "100"}),
            _claim("right", RIGHT, "AAPL|2026-01-02", {"close": "10.00", "volume": "100"}),
        ],
        left=LEFT,
        right=RIGHT,
        as_of=K1,
    )
    assert one_null.differences[0]["kind"] == "null"

    mismatch_fields = [{"name": "close", "comparator": "exact", "null_semantics": "mismatch"}]
    both_null_mismatch = compare_sources(
        _contract(fields=mismatch_fields),
        [
            _claim("left", LEFT, "AAPL|2026-01-02", {"close": None}),
            _claim("right", RIGHT, "AAPL|2026-01-02", {"close": None}),
        ],
        left=LEFT,
        right=RIGHT,
        as_of=K1,
    )
    assert both_null_mismatch.differences[0]["kind"] == "null"


def test_a_difference_blocks_the_gate() -> None:
    result = compare_sources(_contract(), _pair(), left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "block"
    assert "difference" in result.reasons
    assert result.verdicts == ()


def test_an_unresolved_correction_conflict_blocks_the_gate() -> None:
    other = {"close": "9.99", "volume": "100"}
    first = build_correction(_correction(claim_id="corr-1"), published_at=K2)
    second = build_correction(
        _correction(
            claim_id="corr-2",
            payload=other,
            after_digest=payload_hash(other),
            idempotency_key="corr-key-2",
        ),
        published_at=K2,
    )

    result = compare_sources(
        _contract(), [*_pair(), first, second], left=LEFT, right=RIGHT, as_of=K2
    )

    assert result.gate == "block"
    assert "correction_conflict" in result.reasons
    assert len(result.conflicts) == 1


def test_a_missing_source_blocks_the_gate() -> None:
    left_only = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("left-MSFT", LEFT, "MSFT|2026-01-02", EQUAL),
    ]

    result = compare_sources(_contract(), left_only, left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "unknown"
    assert "source_missing" in result.reasons
    assert result.verdicts == ()


def test_a_pending_correction_holds_the_gate_at_unknown() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]

    result = compare_sources(
        _contract(),
        equal_pair,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        pending=[{"claim_id": "corr-pending", "pk": "AAPL|2026-01-02"}],
    )

    assert result.gate == "unknown"
    assert "pending_correction" in result.reasons
    assert result.verdicts == ()


def test_a_correction_rerun_passes() -> None:
    correction = build_correction(_correction(), published_at=K2)
    claims = [*_pair(), correction]

    first = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)
    rerun = compare_sources(
        _contract(), claims, left=LEFT, right=RIGHT, as_of=K2, previous_verdicts=first.verdicts
    )

    assert first.gate == "block"
    assert rerun.gate == "pass"
    assert rerun.differences == ()
    assert len(rerun.verdicts) == 2
    for verdict in rerun.verdicts:
        assert verdict["winner"] == LEFT
        assert verdict["rule_version"] == "arb-1"
        assert verdict["gate"] == "pass"
        assert str(verdict["input_digest"]).startswith("sha256:")
        assert verdict["evidence_ref"] != ""
        assert verdict["supersedes"] is None


def test_the_daily_two_source_example_blocks_corrects_and_reruns() -> None:
    payload = build_daily_two_source_payload()

    assert payload["contract_valid"] is True
    assert payload["first_gate"] == "block"
    assert payload["rerun_gate"] == "pass"
    assert payload["earlier_gate"] == "block"
    assert payload["first_differences"] == payload["earlier_differences"]
    differences = payload["first_differences"]
    assert isinstance(differences, list)
    assert differences[0]["pk"] == "AAPL|2026-01-02"
    assert differences[0]["field"] == "close"
    assert differences[0]["magnitude"] == "0.05"
    verdicts = payload["rerun_verdicts"]
    assert isinstance(verdicts, list)
    assert len(verdicts) == 2
    assert {verdict["winner"] for verdict in verdicts} == {LEFT}
    corrected = {row["pk"]: row for row in payload["corrected_rows"]}  # type: ignore[attr-defined]
    assert corrected["AAPL|2026-01-02"]["correction"] == "corr-AAPL-close"
    assert json.loads(str(corrected["AAPL|2026-01-02"]["payload"]))["close"] == "10.00"


def test_an_earlier_cutoff_reads_the_old_difference_and_gate() -> None:
    correction = build_correction(_correction(), published_at=K2)
    claims = [*_pair(), correction]

    at_k2 = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K2)
    at_k1 = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert at_k2.gate == "pass"
    assert at_k1.gate == "block"
    assert len(at_k1.differences) == 1
    assert at_k1.differences[0]["magnitude"] == "0.05"
    assert at_k1.verdicts == ()


def test_a_missing_key_produces_a_missing_difference_row() -> None:
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-MSFT", RIGHT, "MSFT|2026-01-02", EQUAL),
    ]

    result = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "block"
    assert len(result.differences) == 2
    by_pk = {row["pk"]: row for row in result.differences}
    assert by_pk["AAPL|2026-01-02"]["kind"] == "missing"
    assert by_pk["AAPL|2026-01-02"]["right_digest"] is None
    assert by_pk["AAPL|2026-01-02"]["left_digest"] == payload_hash(LEFT_AAPL)
    assert by_pk["MSFT|2026-01-02"]["kind"] == "missing"
    assert by_pk["MSFT|2026-01-02"]["left_digest"] is None
    assert by_pk["MSFT|2026-01-02"]["right_digest"] == payload_hash(EQUAL)


def test_an_exact_field_difference_keeps_only_digests() -> None:
    left_row = {"close": "10.00", "volume": "100"}
    right_row = {"close": "10.00", "volume": "101"}
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", left_row),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", right_row),
    ]

    result = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "block"
    assert len(result.differences) == 1
    difference = result.differences[0]
    assert difference["field"] == "volume"
    assert difference["kind"] == "value"
    assert "101" not in json.dumps(difference)
    assert "100" not in json.dumps(difference)


def test_a_passing_rerun_supersedes_the_earlier_verdict() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("left-MSFT", LEFT, "MSFT|2026-01-02", EQUAL),
        _claim("right-MSFT", RIGHT, "MSFT|2026-01-02", EQUAL),
    ]
    first = compare_sources(_contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K1)
    assert first.gate == "pass"

    rerun = compare_sources(
        _contract(rule_version="arb-2"),
        equal_pair,
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        previous_verdicts=first.verdicts,
    )

    assert rerun.gate == "pass"
    previous = {row["pk"]: row["verdict_id"] for row in first.verdicts}
    for verdict in rerun.verdicts:
        assert verdict["supersedes"] == previous[verdict["pk"]]
        assert verdict["rule_version"] == "arb-2"
    assert rerun.verdicts[0]["verdict_id"] != first.verdicts[0]["verdict_id"]


def test_long_decimals_compare_without_losing_precision() -> None:
    value = {"close": "123456789012345678901234567890.12", "volume": "100"}
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", value),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", value),
    ]

    result = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert result.differences == ()
    assert result.gate == "pass"


def test_a_non_object_payload_blocks_as_a_payload_difference() -> None:
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", {"close": "10.00", "volume": "100"}),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", {"close": "10.00", "volume": "100"}),
    ]
    claims[1]["payload"] = "10"
    claims[1]["digest"] = payload_hash("10")

    result = compare_sources(_contract(), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "block"
    assert result.differences[0]["kind"] == "payload"


def test_a_pending_correction_on_a_masked_key_holds_the_gate_at_unknown() -> None:
    left_record = _correction(
        claim_id="del-left", source=LEFT, target="left-AAPL", content_type="delete"
    )
    right_record = _correction(
        claim_id="del-right",
        source=RIGHT,
        target="right-AAPL",
        content_type="delete",
        idempotency_key="corr-key-2",
    )
    left_record.pop("payload")
    right_record.pop("payload")
    claims = [
        *_pair(),
        build_correction(left_record, published_at=K2),
        build_correction(right_record, published_at=K2),
    ]

    result = compare_sources(
        _contract(),
        claims,
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        pending=[{"claim_id": "corr-pending", "pk": "AAPL|2026-01-02"}],
    )

    assert result.gate == "unknown"
    assert "pending_correction" in result.reasons
    assert "pending_correction" in result.reasons


def test_a_cross_table_falsification_vetoes_the_gate_and_derives_nothing() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("left-MSFT", LEFT, "MSFT|2026-01-02", EQUAL),
        _claim("right-MSFT", RIGHT, "MSFT|2026-01-02", EQUAL),
    ]

    result = compare_sources(
        _contract(),
        equal_pair,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        falsifications=[
            {"pk": "AAPL|2026-01-02", "table": "corporate_actions", "reason": "split mismatch"}
        ],
    )

    assert result.gate == "block"
    assert "falsified" in result.reasons
    assert result.differences == ()
    assert result.verdicts == ()
    assert result.falsifications == (
        {"pk": "AAPL|2026-01-02", "table": "corporate_actions", "reason": "split mismatch"},
    )


def test_a_falsification_for_another_partition_does_not_block() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]

    result = compare_sources(
        _contract(),
        equal_pair,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        falsifications=[{"pk": "TSLA|2026-01-02", "table": "corporate_actions"}],
    )

    assert result.gate == "pass"
    assert result.falsifications == ()
    assert len(result.verdicts) == 1


def test_a_falsification_finding_without_a_key_is_refused() -> None:
    with pytest.raises(ValueError, match="pk"):
        compare_sources(
            _contract(),
            _pair(),
            left=LEFT,
            right=RIGHT,
            as_of=K1,
            falsifications=[{"table": "corporate_actions"}],
        )


def test_a_flip_against_the_last_published_verdict_blocks() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]
    published = [
        {
            "verdict_id": "v-1",
            "pk": "AAPL|2026-01-02",
            "winner": RIGHT,
            "known_from": K1,
            "gate": "pass",
        }
    ]

    result = compare_sources(
        _contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K1, previous_verdicts=published
    )

    assert result.gate == "block"
    assert "flip" in result.reasons
    assert result.verdicts == ()
    assert result.flips == (
        {
            "pk": "AAPL|2026-01-02",
            "previous_winner": RIGHT,
            "winner": LEFT,
            "previous_verdict": "v-1",
        },
    )

    derived = _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL, known_from=K2)
    derived["source_kind"] = "derived"
    later_derived = compare_sources(
        _contract(),
        [derived, _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL)],
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        previous_verdicts=published,
    )
    assert later_derived.gate == "block"
    assert "flip" in later_derived.reasons


def test_a_later_vendor_observation_is_not_a_flip() -> None:
    published = [
        {
            "verdict_id": "v-1",
            "pk": "AAPL|2026-01-02",
            "winner": RIGHT,
            "known_from": K1,
            "gate": "pass",
        }
    ]
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL, known_from=K2),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]

    result = compare_sources(
        _contract(), claims, left=LEFT, right=RIGHT, as_of=K2, previous_verdicts=published
    )

    assert result.gate == "pass"
    assert result.flips == ()
    assert len(result.verdicts) == 1


def test_an_unchanged_winner_is_not_a_flip() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]
    first = compare_sources(_contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K1)

    rerun = compare_sources(
        _contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K2, previous_verdicts=first.verdicts
    )

    assert rerun.gate == "pass"
    assert rerun.flips == ()
    assert len(rerun.verdicts) == 1
