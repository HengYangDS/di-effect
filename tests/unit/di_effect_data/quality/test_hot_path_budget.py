"""Tests for judging hot-path windows against the stage budget."""

# ============================================================================
# Imports
# ============================================================================

import pytest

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


def test_three_consecutive_over_budget_windows_name_the_first_action() -> None:
    windows = [_window(ingest=1.6), _window(ingest=1.7), _window(ingest=1.8)]

    result = judge_hot_path_windows(windows)

    assert result.over_budget == ("ingest",)
    assert result.breached == ("ingest",)
    assert result.degradation == "drop_heavy_metrics"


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


def test_an_invalid_window_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one window"):
        judge_hot_path_windows([])
    with pytest.raises(ValueError, match="missing"):
        judge_hot_path_windows([{"ingest": 1.0, "normalize": 0.5, "aggregate": 1.0}])
    with pytest.raises(ValueError, match="unknown"):
        judge_hot_path_windows([{**_window(), "other": 1.0}])
    with pytest.raises(ValueError, match="latency"):
        judge_hot_path_windows([_window(ingest=-0.1)])
    with pytest.raises(ValueError, match="latency"):
        judge_hot_path_windows([{**_window(), "publish": "0.5"}])
    with pytest.raises(ValueError, match="threshold"):
        judge_hot_path_windows([_window()], threshold=0)
