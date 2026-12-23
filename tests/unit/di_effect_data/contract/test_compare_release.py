"""Tests for the compare's contract flip threshold, large-batch threshold and named release."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.contract.compare import compare_sources
from tests.unit.di_effect_data.contract.test_compare import EQUAL
from tests.unit.di_effect_data.contract.test_compare import K1
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _contract
from tests.unit.di_effect_data.contract.test_compare import _pair

# ============================================================================
# Test Data
# ============================================================================

PAIR = [
    _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
    _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
]
WITH_MSFT = [
    *PAIR,
    _claim("left-MSFT", LEFT, "MSFT|2026-01-02", EQUAL),
    _claim("right-MSFT", RIGHT, "MSFT|2026-01-02", EQUAL),
]
FLIPPED_AAPL = [
    {
        "verdict_id": "v-1",
        "pk": "AAPL|2026-01-02",
        "winner": RIGHT,
        "known_from": K1,
        "gate": "pass",
    }
]
RELEASE = {"id": "rel-1", "approver": "risk-owner", "released_at": K2}


def _gated(**gate: object) -> dict[str, object]:
    contract = _contract()
    contract["gate"] = {"blocking_scope": "partition", "fail_closed": True, **gate}
    return contract


# ============================================================================
# Tests
# ============================================================================


def test_a_flip_within_the_contract_threshold_publishes() -> None:
    result = compare_sources(
        _gated(flip_threshold=1),
        PAIR,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
    )

    assert result.gate == "pass"
    assert "flip" not in result.reasons
    assert len(result.verdicts) == 1
    assert len(result.flips) == 1
    assert result.release is None


def test_an_oversized_change_set_needs_a_named_release() -> None:
    result = compare_sources(
        _gated(flip_threshold=1, large_batch_threshold=1),
        WITH_MSFT,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
    )

    assert result.gate == "block"
    assert result.reasons == ("release_required",)
    assert result.verdicts == ()
    assert len(result.flips) == 1
    assert result.release is None


def test_a_named_release_publishes_past_the_thresholds() -> None:
    oversized = compare_sources(
        _gated(flip_threshold=1, large_batch_threshold=1),
        WITH_MSFT,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
        release=RELEASE,
    )
    flipped = compare_sources(
        _contract(),
        PAIR,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
        release=RELEASE,
    )

    assert oversized.gate == "pass"
    assert len(oversized.verdicts) == 2
    assert len(oversized.flips) == 1
    assert oversized.release == RELEASE
    assert oversized.evidence[0]["detail"]["release"] == "rel-1"
    assert flipped.gate == "pass"
    assert len(flipped.verdicts) == 1
    assert "flip" not in flipped.reasons
    assert flipped.release == RELEASE


def test_a_release_not_needed_is_not_recorded() -> None:
    result = compare_sources(
        _contract(),
        PAIR,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        release=RELEASE,
    )

    assert result.gate == "pass"
    assert result.release is None
    assert result.evidence[0]["detail"]["release"] is None


@pytest.mark.parametrize(
    "release",
    [
        {"approver": "risk-owner", "released_at": K2},
        {"id": "rel-1", "released_at": K2},
        {"id": "rel-1", "approver": "risk-owner"},
        {"id": "", "approver": "risk-owner", "released_at": K2},
        {"id": "rel-1", "approver": "  ", "released_at": K2},
        {"id": "rel-1", "approver": "risk-owner", "released_at": 7},
        {"id": "rel-1", "approver": "risk-owner", "released_at": ""},
    ],
)
def test_an_incomplete_release_is_refused(release: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="named release"):
        compare_sources(
            _contract(),
            PAIR,
            left=LEFT,
            right=RIGHT,
            as_of=K1,
            release=release,
        )


def test_two_flips_above_a_flip_threshold_of_one_block() -> None:
    published = [
        *FLIPPED_AAPL,
        {
            "verdict_id": "v-2",
            "pk": "MSFT|2026-01-02",
            "winner": "other",
            "known_from": K1,
            "gate": "pass",
        },
    ]

    result = compare_sources(
        _gated(flip_threshold=1, large_batch_threshold=10),
        WITH_MSFT,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=published,
    )

    assert result.gate == "block"
    assert result.reasons == ("flip",)
    assert len(result.flips) == 2
    assert result.verdicts == ()


def test_a_change_set_at_the_large_batch_threshold_publishes() -> None:
    at_threshold = compare_sources(
        _gated(flip_threshold=1, large_batch_threshold=2),
        WITH_MSFT,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
    )
    over_threshold = compare_sources(
        _gated(flip_threshold=1, large_batch_threshold=1),
        WITH_MSFT,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
    )

    assert at_threshold.gate == "pass"
    assert len(at_threshold.verdicts) == 2
    assert over_threshold.gate == "block"
    assert over_threshold.reasons == ("release_required",)


def test_a_gate_without_thresholds_blocks_every_flip() -> None:
    result = compare_sources(
        _gated(flip_threshold=0),
        PAIR,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
    )

    assert result.gate == "block"
    assert result.reasons == ("flip",)


def test_a_release_with_extra_fields_keeps_only_its_three_fields() -> None:
    release = {**RELEASE, "ticket": "CHG-7"}

    result = compare_sources(
        _contract(),
        PAIR,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        previous_verdicts=FLIPPED_AAPL,
        release=release,
    )

    assert result.release == RELEASE


def test_a_release_on_a_blocked_compare_is_validated_but_not_recorded() -> None:
    blocked = compare_sources(
        _contract(),
        _pair(),
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        release=RELEASE,
    )

    assert blocked.gate == "block"
    assert blocked.release is None
    with pytest.raises(ValueError, match="named release"):
        compare_sources(
            _contract(),
            _pair(),
            left=LEFT,
            right=RIGHT,
            as_of=K1,
            release={"id": "rel-1", "approver": "risk-owner"},
        )


def test_an_invalid_contract_threshold_is_refused() -> None:
    with pytest.raises(ValueError, match="flip_threshold"):
        compare_sources(
            _gated(flip_threshold=-1),
            PAIR,
            left=LEFT,
            right=RIGHT,
            as_of=K1,
        )
    with pytest.raises(ValueError, match="large_batch_threshold"):
        compare_sources(
            _gated(large_batch_threshold=None),
            PAIR,
            left=LEFT,
            right=RIGHT,
            as_of=K1,
        )
    with pytest.raises(TypeError, match="gate must be a mapping"):
        compare_sources(
            {**_contract(), "gate": None},
            PAIR,
            left=LEFT,
            right=RIGHT,
            as_of=K1,
        )
