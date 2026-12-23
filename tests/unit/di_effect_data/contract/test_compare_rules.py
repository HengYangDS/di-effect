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
THIRD: dict[str, object] = {**FIRST, "rule_version": "arb-3", "known_from": "2026-01-05T14:00:00"}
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


@pytest.mark.parametrize("rules", [[FIRST, SECOND, THIRD], [THIRD, SECOND, FIRST]])
def test_the_latest_known_rule_is_in_force(rules: list[dict[str, object]]) -> None:
    assert _ruling(_compare(rules, as_of=NOON)) == (RIGHT, "arb-2")
    assert _ruling(_compare(rules, as_of=K2)) == (LEFT, "arb-3")


def test_naming_the_default_rules_cutoff_changes_nothing() -> None:
    default = _compare([FIRST, SECOND], as_of=K2)

    assert _compare([FIRST, SECOND], as_of=K2, rules_as_of=K2) == default
    digest = default.verdicts[0]["input_digest"]
    assert default.evidence[0]["reference"] == f"quant.daily_bars:{LEFT}:{RIGHT}:{K2}:{digest}"


def test_an_evidence_reference_identifies_its_inputs() -> None:
    other = [
        _claim("left-next", LEFT, "AAPL|2026-01-05", LEFT_AAPL),
        _claim("right-next", RIGHT, "AAPL|2026-01-05", LEFT_AAPL),
    ]

    first, again = _compare([FIRST], as_of=K1), _compare([FIRST], as_of=K1)
    second = _compare([FIRST], claims=other, as_of=K1)

    # Within the comparator's threshold, so the compare passes on another right-hand value.
    near = _claim("right-near", RIGHT, AAPL, {**LEFT_AAPL, "close": "10.001"})
    third = _compare([FIRST], claims=[_claim("left-AAPL", LEFT, AAPL, LEFT_AAPL), near], as_of=K1)

    assert third.gate == "pass"
    assert first.evidence[0]["reference"] == again.evidence[0]["reference"]
    assert len({result.evidence[0]["reference"] for result in (first, second, third)}) == 3


def test_another_rules_verdict_at_the_same_cutoff_is_superseded() -> None:
    first = _compare([FIRST], as_of=K1)
    published = _compare([FIRST], as_of=K2, previous_verdicts=first.verdicts)

    renamed = _compare(
        [{**FIRST, "rule_version": "arb-3"}], as_of=K2, previous_verdicts=published.verdicts
    )

    assert renamed.verdicts[0]["supersedes"] == published.verdicts[0]["verdict_id"]


def test_a_rerun_gives_the_published_verdict() -> None:
    first = _compare([FIRST], as_of=K1)
    published = _compare([FIRST], as_of=K2, previous_verdicts=first.verdicts)

    rerun = _compare([FIRST], as_of=K2, previous_verdicts=[*first.verdicts, *published.verdicts])

    assert rerun.verdicts == published.verdicts
    assert rerun.verdicts[0]["supersedes"] == first.verdicts[0]["verdict_id"]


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


def test_a_rule_change_flips_even_when_the_vendors_deliver_again() -> None:
    rules = [FIRST, SECOND]
    first = _compare(rules, as_of=K1)
    delivered = [
        _claim("left-again", LEFT, AAPL, LEFT_AAPL, known_from="2026-01-05T14:00:00"),
        _claim("right-again", RIGHT, AAPL, LEFT_AAPL, known_from="2026-01-05T14:00:00"),
    ]

    result = _compare(rules, claims=delivered, as_of=K2, previous_verdicts=first.verdicts)

    assert result.gate == "block"
    assert result.reasons == ("flip",)


@pytest.mark.parametrize(
    ("rules", "error", "message"),
    [
        ([SECOND, {**FIRST, "known_from": NOON}], ValueError, "shares its known_from"),
        ([FIRST, {**FIRST, "rule_version": "arb-3"}], ValueError, "shares its known_from"),
        ([FIRST, {**SECOND, "rule_version": "arb-1"}], ValueError, "rule_version is repeated"),
        ([{**FIRST, "known_from": "yesterday"}], ValueError, "not a timestamp"),
        ([{"candidates": [LEFT]}], ValueError, "rule_version must be non-empty"),
        ([FIRST, "arb-2"], TypeError, "must be a mapping"),
        ([], TypeError, "needs an arbitration rule"),
    ],
)
def test_a_compare_over_rules_without_an_order_is_refused(
    rules: list[dict[str, object]], error: type[Exception], message: str
) -> None:
    with pytest.raises(error, match=message):
        _compare(rules, as_of=K2)
