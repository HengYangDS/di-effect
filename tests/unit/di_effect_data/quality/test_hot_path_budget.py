"""Tests for judging hot-path windows against the stage budget."""

# ============================================================================
# Imports
# ============================================================================

import math

import pytest

from di_effect_data.quality.hot_path_budget import STAGE_BUDGETS_S
from di_effect_data.quality.hot_path_budget import judge_hot_path_windows

# ============================================================================
# Private Helpers
# ============================================================================


def _window(
    ingest: float = 1.0,
    normalize: float = 0.5,
    aggregate: float = 1.5,
    publish: float = 0.5,
) -> dict[str, float]:
    return {
        "ingest": ingest,
        "normalize": normalize,
        "aggregate": aggregate,
        "publish": publish,
    }


# ============================================================================
# Tests
# ============================================================================


def test_a_stage_over_its_budget_is_reported() -> None:
    result = judge_hot_path_windows([_window(ingest=1.6)])

    assert result.over_budget == ("ingest",)
    assert result.breached == ()
    assert result.degradation is None
    assert result.total_s == pytest.approx(1.6 + 0.5 + 1.5 + 0.5)


def test_a_latency_at_the_budget_is_within() -> None:
    result = judge_hot_path_windows([_window(1.5, 0.7, 2.0, 0.8)])

    assert result.over_budget == ()
    assert result.breached == ()
    assert result.degradation is None
    assert result.total_s == pytest.approx(5.0)


@pytest.mark.parametrize(("stage", "budget"), STAGE_BUDGETS_S)
def test_each_stage_budget_is_pinned(stage: str, budget: float) -> None:
    over = judge_hot_path_windows([{**_window(), stage: budget + 0.01}])
    assert over.over_budget == (stage,)

    within = judge_hot_path_windows([{**_window(), stage: budget}])
    assert within.over_budget == ()


def test_three_consecutive_over_budget_windows_name_the_first_action() -> None:
    windows = [_window(ingest=1.6), _window(ingest=1.7), _window(ingest=1.8)]

    result = judge_hot_path_windows(windows)

    assert result.over_budget == ("ingest",)
    assert result.breached == ("ingest",)
    assert result.degradation == "drop_heavy_metrics"
    assert result.total_s == pytest.approx(1.8 + 0.5 + 1.5 + 0.5)


def test_a_stage_back_within_budget_resets_its_streak() -> None:
    windows = [
        _window(ingest=1.6),
        _window(ingest=1.7),
        _window(ingest=1.5),
        _window(ingest=1.8),
    ]

    result = judge_hot_path_windows(windows)

    assert result.over_budget == ("ingest",)
    assert result.breached == ()
    assert result.degradation is None


def test_the_latest_window_is_the_one_judged() -> None:
    windows = [_window(ingest=2.0), _window(ingest=2.0), _window(ingest=2.0), _window()]

    result = judge_hot_path_windows(windows)

    assert result.over_budget == ()
    assert result.breached == ()
    assert result.degradation is None
    assert result.total_s == pytest.approx(3.5)


def test_several_breached_stages_keep_budget_order() -> None:
    window = _window(ingest=1.6, normalize=0.8)
    result = judge_hot_path_windows([window, window, window])

    assert result.over_budget == ("ingest", "normalize")
    assert result.breached == ("ingest", "normalize")
    assert result.degradation == "drop_heavy_metrics"


def test_the_threshold_edges() -> None:
    window = _window(ingest=1.6)

    assert judge_hot_path_windows([window], threshold=1).breached == ("ingest",)
    assert judge_hot_path_windows([window, window, window], threshold=4).breached == ()


def test_an_invalid_window_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one window"):
        judge_hot_path_windows([])
    with pytest.raises(ValueError, match="missing"):
        judge_hot_path_windows([{"ingest": 1.0, "normalize": 0.5, "aggregate": 1.0}])
    with pytest.raises(ValueError, match="unknown"):
        judge_hot_path_windows([{**_window(), "other": 1.0}])
    for bad in (-0.1, "0.5", True, math.nan, math.inf, 10**400):
        with pytest.raises(ValueError, match="latency"):
            judge_hot_path_windows([{**_window(), "publish": bad}])
    for bad_threshold in (0, -1, True, 3.0):
        with pytest.raises(ValueError, match="threshold"):
            judge_hot_path_windows([_window()], threshold=bad_threshold)  # type: ignore[arg-type]
