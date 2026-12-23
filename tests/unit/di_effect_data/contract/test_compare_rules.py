"""Tests for the compare's choice of arbitration rule by knowledge time."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.contract.compare import CompareResult
from di_effect_data.contract.compare import compare_sources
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

AAPL = "AAPL|2026-01-02"
NOON = "2026-01-05T12:00:00"
FIRST: dict[str, object] = {"rule_version": "arb-1", "candidates": [LEFT, RIGHT]}
SECOND: dict[str, object] = {
    "rule_version": "arb-2",
    "candidates": [RIGHT, LEFT],
    "known_from": NOON,
}
RELEASE = {"id": "rel-1", "approver": "reviewer", "released_at": K2}

# ============================================================================
# Private Helpers
# ============================================================================


def _compare(
    rules: list[dict[str, object]],
    *,
    claims: list[dict[str, object]] | None = None,
    **options: object,
) -> CompareResult:
    contract = {**_contract(), "arbitration": rules}
    equal = [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL),
    ]
    return compare_sources(
        contract,
        equal if claims is None else claims,
        left=LEFT,
        right=RIGHT,
        **options,  # type: ignore[arg-type]
    )


def _ruling(result: CompareResult) -> tuple[object, object]:
    (verdict,) = result.verdicts
    return verdict["winner"], verdict["rule_version"]


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("rules", [[FIRST, SECOND], [SECOND, FIRST]])
def test_an_earlier_cutoff_replays_the_earlier_rule(rules: list[dict[str, object]]) -> None:
    assert _ruling(_compare(rules, as_of=K1)) == (LEFT, "arb-1")
    assert _ruling(_compare(rules, as_of=NOON)) == (RIGHT, "arb-2")
    assert _ruling(_compare(rules, as_of=K2)) == (RIGHT, "arb-2")


def test_a_later_cutoff_replays_under_older_rules() -> None:
    current = _compare([FIRST, SECOND], as_of=K2)
    replay = _compare([FIRST, SECOND], as_of=K2, rules_as_of=K1)

    assert _ruling(replay) == (LEFT, "arb-1")
    (current_evidence,) = current.evidence
    (evidence,) = replay.evidence
    assert evidence["detail"]["rules_as_of"] == K1  # type: ignore[index]
    assert evidence["detail"]["rule_version"] == "arb-1"  # type: ignore[index]
    assert current_evidence["detail"]["rules_as_of"] == K2  # type: ignore[index]
    assert current_evidence["detail"]["rule_version"] == "arb-2"  # type: ignore[index]
    assert evidence["reference"] != current_evidence["reference"]
    assert replay.verdicts[0]["evidence_ref"] == evidence["reference"]


def test_rules_from_after_the_cutoff_are_refused() -> None:
    with pytest.raises(ValueError, match="later than as_of"):
        _compare([FIRST, SECOND], as_of=K1, rules_as_of=K2)


def test_a_cutoff_before_the_first_rule_is_unknown() -> None:
    result = _compare([SECOND], as_of=K1)

    assert result.gate == "unknown"
    assert result.reasons == ("no_rule",)
    assert result.verdicts == ()
    assert result.evidence[0]["detail"]["rule_version"] is None  # type: ignore[index]


def test_a_difference_outranks_a_missing_rule() -> None:
    result = _compare([SECOND], claims=_pair(), as_of=K1)

    assert result.gate == "block"
    assert result.reasons == ("difference", "no_rule")


def test_a_rule_change_that_flips_a_winner_needs_a_release() -> None:
    rules = [FIRST, SECOND]
    first = _compare(rules, as_of=K1)

    blocked = _compare(rules, as_of=K2, previous_verdicts=first.verdicts)
    released = _compare(rules, as_of=K2, previous_verdicts=first.verdicts, release=RELEASE)

    assert blocked.gate == "block"
    assert blocked.reasons == ("flip",)
    assert blocked.verdicts == ()
    assert released.gate == "pass"
    assert _ruling(released) == (RIGHT, "arb-2")
    assert released.verdicts[0]["supersedes"] == first.verdicts[0]["verdict_id"]


@pytest.mark.parametrize(
    "rules",
    [
        [SECOND, {**FIRST, "known_from": NOON}],
        [FIRST, {**FIRST, "rule_version": "arb-3"}],
        [{**FIRST, "known_from": "yesterday"}],
    ],
)
def test_a_compare_over_rules_without_an_order_is_refused(rules: list[dict[str, object]]) -> None:
    with pytest.raises(ValueError, match="known_from"):
        _compare(rules, as_of=K2)
