"""Tests for the compare's cross-table falsification veto and flip guard."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.contract.claims import build_correction
from di_effect_data.contract.compare import compare_sources
from tests.unit.di_effect_data.contract.test_compare import EQUAL
from tests.unit.di_effect_data.contract.test_compare import K1
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _contract
from tests.unit.di_effect_data.contract.test_compare import _correction
from tests.unit.di_effect_data.contract.test_compare import _pair

# ============================================================================
# Tests
# ============================================================================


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
    assert result.evidence[0]["detail"]["gate"] == "block"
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


@pytest.mark.parametrize(
    "finding", [{"table": "corporate_actions"}, {"pk": ""}, {"pk": "  "}, {"pk": 7}]
)
def test_a_falsification_finding_without_a_key_is_refused(
    finding: dict[str, object],
) -> None:
    with pytest.raises(ValueError, match="pk"):
        compare_sources(
            _contract(),
            _pair(),
            left=LEFT,
            right=RIGHT,
            as_of=K1,
            falsifications=[finding],
        )


def test_a_falsification_on_a_masked_key_still_vetoes() -> None:
    delete = _correction(
        claim_id="del-left", source=LEFT, target="left-AAPL", content_type="delete"
    )
    delete.pop("payload")
    claims = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
        build_correction(delete, published_at=K2),
    ]

    result = compare_sources(
        _contract(),
        claims,
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        falsifications=[{"pk": "AAPL|2026-01-02", "table": "corporate_actions"}],
    )

    assert result.gate == "block"
    assert "falsified" in result.reasons
    assert len(result.falsifications) == 1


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


def test_a_generator_of_previous_verdicts_still_guards_a_flip() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]
    published = (
        row
        for row in [
            {
                "verdict_id": "v-1",
                "pk": "AAPL|2026-01-02",
                "winner": RIGHT,
                "known_from": K1,
                "gate": "pass",
            }
        ]
    )

    result = compare_sources(
        _contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K1, previous_verdicts=published
    )

    assert result.gate == "block"
    assert "flip" in result.reasons
    assert result.verdicts == ()
    assert len(result.flips) == 1


def test_a_blocked_previous_verdict_is_not_the_last_published_verdict() -> None:
    equal_pair = [
        _claim("left-AAPL", LEFT, "AAPL|2026-01-02", LEFT_AAPL),
        _claim("right-AAPL", RIGHT, "AAPL|2026-01-02", LEFT_AAPL),
    ]
    published = [
        {
            "verdict_id": "v-0",
            "pk": "AAPL|2026-01-02",
            "winner": RIGHT,
            "known_from": K2,
            "gate": "block",
        },
        {
            "verdict_id": "v-1",
            "pk": "AAPL|2026-01-02",
            "winner": LEFT,
            "known_from": K1,
            "gate": "pass",
        },
    ]

    result = compare_sources(
        _contract(), equal_pair, left=LEFT, right=RIGHT, as_of=K2, previous_verdicts=published
    )

    assert result.gate == "pass"
    assert result.flips == ()
    assert result.verdicts[0]["supersedes"] == "v-1"


def test_a_blocked_compare_does_not_report_a_flip() -> None:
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
        _contract(), _pair(), left=LEFT, right=RIGHT, as_of=K1, previous_verdicts=published
    )

    assert result.gate == "block"
    assert "flip" not in result.reasons
    assert result.flips == ()
