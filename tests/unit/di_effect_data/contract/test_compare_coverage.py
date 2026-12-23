"""Tests for the compare's coverage registration and lag window checks."""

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

# ============================================================================
# Private Helpers
# ============================================================================

AAPL = "AAPL|2026-01-02"
MSFT = "MSFT|2026-01-02"
GOOG = "GOOG|2026-01-02"


def _equal_pair() -> list[dict[str, object]]:
    return [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL),
    ]


def _windowed(lag_window: str) -> dict[str, object]:
    contract = _contract()
    contract["window"] = {"lag_window": lag_window, "late_policy": "reprocess"}
    return contract


# ============================================================================
# Tests
# ============================================================================


def test_a_covered_partition_passes() -> None:
    result = compare_sources(
        _contract(),
        _equal_pair(),
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        coverage={"registered": [AAPL]},
    )

    assert result.gate == "pass"
    assert result.coverage == ()
    assert len(result.verdicts) == 1


def test_a_key_with_no_coverage_holds_the_gate_at_unknown() -> None:
    claims = [
        *_equal_pair(),
        _claim("left-MSFT", LEFT, MSFT, EQUAL),
        _claim("right-MSFT", RIGHT, MSFT, EQUAL),
    ]

    result = compare_sources(
        _contract(),
        claims,
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        coverage={"registered": [AAPL]},
    )

    assert result.gate == "unknown"
    assert "no_coverage" in result.reasons
    assert result.verdicts == ()
    assert result.coverage == ({"pk": MSFT, "state": "no_coverage"},)


def test_a_registered_no_event_key_holds_the_gate_at_unknown() -> None:
    result = compare_sources(
        _contract(),
        _equal_pair(),
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        coverage={"registered": [AAPL, GOOG], "no_event": [GOOG]},
    )

    assert result.gate == "unknown"
    assert "no_event" in result.reasons
    assert result.verdicts == ()
    assert result.coverage == ({"pk": GOOG, "state": "no_event"},)


def test_an_expected_key_with_no_row_is_abnormal_missing() -> None:
    result = compare_sources(
        _contract(),
        _equal_pair(),
        left=LEFT,
        right=RIGHT,
        as_of=K1,
        coverage={"registered": [AAPL, MSFT]},
    )

    assert result.gate == "block"
    assert "abnormal_missing" in result.reasons
    assert result.verdicts == ()
    assert result.coverage == ({"pk": MSFT, "state": "abnormal_missing"},)


@pytest.mark.parametrize(
    ("coverage", "error"),
    [
        (["AAPL|2026-01-02"], TypeError),
        ({"registered": AAPL}, TypeError),
        ({"registered": [""]}, ValueError),
        ({"registered": [3]}, ValueError),
        ({"registered": [AAPL], "no_event": [MSFT]}, ValueError),
        ({"registered": [AAPL], "regsitered": []}, ValueError),
        ({}, ValueError),
    ],
)
def test_a_malformed_coverage_is_refused(coverage: object, error: type[Exception]) -> None:
    with pytest.raises(error, match="coverage"):
        compare_sources(
            _contract(),
            _equal_pair(),
            left=LEFT,
            right=RIGHT,
            as_of=K1,
            coverage=coverage,  # type: ignore[arg-type]
        )


def test_a_lag_within_the_window_passes() -> None:
    claims = [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL, known_from=K1),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL, known_from=K2),
    ]

    result = compare_sources(_windowed("1d"), claims, left=LEFT, right=RIGHT, as_of=K2)

    assert result.gate == "pass"
    assert result.lag_window == {
        "left_cutoff": K1,
        "right_cutoff": K2,
        "allowed": "1d",
        "within": True,
    }


def test_a_lag_beyond_the_window_blocks() -> None:
    claims = [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL, known_from=K1),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL, known_from=K2),
    ]

    result = compare_sources(_windowed("1h"), claims, left=LEFT, right=RIGHT, as_of=K2)

    assert result.gate == "block"
    assert "lag_window" in result.reasons
    assert result.verdicts == ()
    assert result.lag_window is not None
    assert result.lag_window["left_cutoff"] == K1
    assert result.lag_window["right_cutoff"] == K2
    assert result.lag_window["within"] is False


def test_an_unreadable_lag_window_is_refused() -> None:
    with pytest.raises(ValueError, match="lag_window"):
        compare_sources(
            _windowed("1 day"),
            _equal_pair(),
            left=LEFT,
            right=RIGHT,
            as_of=K1,
        )


def test_a_registered_key_on_one_side_only_is_covered() -> None:
    claims = [_claim("left-AAPL", LEFT, AAPL, LEFT_AAPL)]

    registered = compare_sources(
        _contract(), claims, left=LEFT, right=RIGHT, as_of=K1, coverage={"registered": [AAPL]}
    )
    unregistered = compare_sources(
        _contract(), claims, left=LEFT, right=RIGHT, as_of=K1, coverage={"registered": []}
    )

    assert registered.coverage == ()
    assert unregistered.coverage == ({"pk": AAPL, "state": "no_coverage"},)


def test_a_masked_key_is_still_covered() -> None:
    left_delete = _correction(
        claim_id="del-left", source=LEFT, target="left-AAPL", content_type="delete"
    )
    right_delete = _correction(
        claim_id="del-right",
        source=RIGHT,
        target="right-AAPL",
        content_type="delete",
        idempotency_key="corr-key-2",
    )
    left_delete.pop("payload")
    right_delete.pop("payload")
    claims = [
        *_equal_pair(),
        build_correction(left_delete, published_at=K2),
        build_correction(right_delete, published_at=K2),
    ]

    result = compare_sources(
        _contract(),
        claims,
        left=LEFT,
        right=RIGHT,
        as_of=K2,
        coverage={"registered": [AAPL]},
    )

    assert result.coverage == ()


def test_a_contract_without_a_window_skips_the_lag_window() -> None:
    result = compare_sources(_contract(), _equal_pair(), left=LEFT, right=RIGHT, as_of=K1)

    assert result.lag_window is None


def test_a_missing_side_skips_the_lag_window() -> None:
    claims = [_claim("left-AAPL", LEFT, AAPL, LEFT_AAPL)]

    result = compare_sources(_windowed("1h"), claims, left=LEFT, right=RIGHT, as_of=K1)

    assert result.gate == "unknown"
    assert "source_missing" in result.reasons
    assert result.lag_window is None


def test_a_lag_equal_to_the_window_passes() -> None:
    claims = [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL, known_from=K1),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL, known_from=K2),
    ]

    result = compare_sources(_windowed("6h"), claims, left=LEFT, right=RIGHT, as_of=K2)

    assert result.gate == "pass"
    assert result.lag_window is not None
    assert result.lag_window["within"] is True


def test_a_masked_row_counts_toward_the_side_cutoff() -> None:
    delete = _correction(
        claim_id="del-left", source=LEFT, target="left-AAPL", content_type="delete"
    )
    delete.pop("payload")
    claims = [
        *_equal_pair(),
        build_correction(delete, published_at=K2),
    ]

    result = compare_sources(_windowed("1h"), claims, left=LEFT, right=RIGHT, as_of=K2)

    assert result.lag_window is not None
    assert result.lag_window["left_cutoff"] == K2
    assert result.lag_window["right_cutoff"] == K1
    assert result.lag_window["within"] is False


def test_a_correction_advances_the_side_cutoff() -> None:
    correction = _correction(claim_id="corr-left", source=LEFT, target="left-AAPL")
    claims = [
        _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL, known_from=K1),
        _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL, known_from=K2),
        build_correction(correction, published_at=K2),
    ]

    result = compare_sources(_windowed("1h"), claims, left=LEFT, right=RIGHT, as_of=K2)

    assert result.gate == "pass"
    assert result.lag_window is not None
    assert result.lag_window["left_cutoff"] == K2
    assert result.lag_window["right_cutoff"] == K2
    assert result.lag_window["within"] is True
