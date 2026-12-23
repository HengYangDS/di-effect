"""Hot-path window budget judgement.

Responsibility: Judge ordered hot-path windows of stage latencies against the target stage budget
and name the first degradation action when a stage exceeds its budget for three consecutive
windows.
Usage: Call ``judge_hot_path_windows`` with the windows oldest first, each mapping the four
stages to their p99 latency in seconds.
Boundary: Does not measure latency, emit signals or run a hot path.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from math import fsum
from math import isfinite

from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

STAGE_BUDGETS_S: tuple[tuple[str, float], ...] = (
    ("ingest", 1.5),
    ("normalize", 0.7),
    ("aggregate", 2.0),
    ("publish", 0.8),
)
# The guide's degradation order; a breach names only its first action.
DEGRADATION_ORDER: tuple[str, ...] = (
    "drop_heavy_metrics",
    "raise_watermark",
    "batch_patch_writes",
    "defer_enrichment",
    "backfill_and_reconcile",
)
DEGRADATION_WINDOWS = 3

# ============================================================================
# Public API
# ============================================================================


@frozen
class HotPathBudget:
    """The judgement of one sequence of hot-path windows.

    Attributes:
        over_budget: The stages above their budget in the latest window, in budget order.
        breached: The stages above their budget for at least the threshold of consecutive windows
            ending at the latest.
        total_s: The sum of the latest window's stage latencies.
        degradation: The first action of the target degradation order when a stage is breached,
            else ``None``.
    """

    over_budget: tuple[str, ...]
    breached: tuple[str, ...]
    total_s: float
    degradation: str | None


def judge_hot_path_windows(
    windows: Sequence[Mapping[str, object]],
    *,
    threshold: int = DEGRADATION_WINDOWS,
) -> HotPathBudget:
    """Judge ordered windows against the four stage budgets.

    A latency above its budget counts as over; a latency equal to it does not. A stage over
    budget in consecutive windows ending at the latest for at least ``threshold`` windows is
    breached, and the first degradation action is named.

    Raises:
        ValueError: No window is given, the threshold is not a positive integer, or a window
            does not give exactly the four stages with non-negative finite numbers.
    """
    if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 1:
        raise ValueError(f"threshold must be a positive integer, not {threshold!r}")
    if not windows:
        raise ValueError("a hot-path judgement needs at least one window")
    ordered = [_latencies(window, index) for index, window in enumerate(windows)]
    over_budget = tuple(stage for stage, budget in STAGE_BUDGETS_S if ordered[-1][stage] > budget)
    breached = tuple(
        stage for stage, budget in STAGE_BUDGETS_S if _streak(ordered, stage, budget) >= threshold
    )
    return HotPathBudget(
        over_budget=over_budget,
        breached=breached,
        total_s=fsum(ordered[-1][stage] for stage, _ in STAGE_BUDGETS_S),
        degradation=DEGRADATION_ORDER[0] if breached else None,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _streak(windows: list[dict[str, float]], stage: str, budget: float) -> int:
    count = 0
    for window in reversed(windows):
        if window[stage] <= budget:
            break
        count += 1
    return count


def _latencies(window: Mapping[str, object], index: int) -> dict[str, float]:
    expected = {stage for stage, _ in STAGE_BUDGETS_S}
    keys = set(window)
    if keys != expected:
        missing = sorted(expected - keys)
        unknown = sorted(str(key) for key in keys - expected)
        raise ValueError(
            f"window {index} must name the stages {sorted(expected)};"
            f" missing {missing}, unknown {unknown}"
        )
    values: dict[str, float] = {}
    for stage, _ in STAGE_BUDGETS_S:
        value = window[stage]
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        latency: float | None = None
        if number:
            try:
                latency = float(value)
            except OverflowError:
                latency = None
        if latency is None or not isfinite(latency) or latency < 0:
            raise ValueError(
                f"window {index} {stage} latency must be a non-negative finite number,"
                f" not {value!r}"
            )
        values[stage] = latency
    return values
