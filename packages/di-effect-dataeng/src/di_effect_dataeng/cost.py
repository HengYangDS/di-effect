"""Cost estimation helpers.

Responsibility: Estimate resource and runtime costs for data operations.
Usage: Use to annotate pipeline steps with cost hints.
Boundary: Does not perform billing or metering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BudgetDecision',
    'CostProfile',
    'build_cost_snapshot',
    'estimate_run_cost',
    'evaluate_budget',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class CostProfile:
    """Simple cost profile for run estimation.

    Attributes:
        cpu_per_s (float): Stored cpu per s.
        memory_mb_per_s (float): Stored memory mb per s.
        row_cost (float): Stored row cost.
    """

    cpu_per_s: float
    memory_mb_per_s: float
    row_cost: float = 0.0

    def __attrs_post_init__(self) -> None:
        """Validate profile values.

        Raises:
            ValueError: Raised when the operation fails.
        """
        if self.cpu_per_s < 0 or self.memory_mb_per_s < 0 or self.row_cost < 0:
            raise ValueError('cost profile values must be non-negative')


@frozen
class BudgetDecision:
    """Budget evaluation result.

    Attributes:
        status (str): Stored status.
        ratio (float): Stored ratio.
    """

    status: str
    ratio: float


def estimate_run_cost(
    *,
    duration_s: float,
    cpu: float,
    memory_mb: float,
    rows: Optional[int],
    profile: CostProfile,
) -> float:
    """Estimate run cost from resource usage.

    Args:
        duration_s (float): Run duration in seconds.
        cpu (float): CPU units consumed.
        memory_mb (float): Memory in MB consumed.
        rows (Optional[int]): Optional row count processed.
        profile (CostProfile): Cost profile to apply.

    Returns:
        float: Estimated run cost.

    Raises:
        ValueError: If inputs are negative.
    """
    if duration_s < 0:
        raise ValueError('duration_s must be non-negative')
    if cpu < 0 or memory_mb < 0:
        raise ValueError('cpu and memory_mb must be non-negative')
    base = duration_s * (cpu * profile.cpu_per_s + memory_mb * profile.memory_mb_per_s)
    row_component = 0.0 if rows is None else rows * profile.row_cost
    return base + row_component


def evaluate_budget(
    cost: float,
    *,
    budget: float,
    warn: float = 0.8,
    throttle: float = 1.0,
    freeze: float = 1.2,
) -> BudgetDecision:
    """Evaluate a cost against budget thresholds.

    Args:
        cost (float): Estimated cost.
        budget (float): Budget limit.
        warn (float): Warn threshold ratio.
        throttle (float): Throttle threshold ratio.
        freeze (float): Freeze threshold ratio.

    Returns:
        BudgetDecision: Budget decision with status and ratio.

    Raises:
        ValueError: If budget is non-positive.
    """
    if budget <= 0:
        raise ValueError('budget must be positive')
    ratio = cost / budget
    if ratio >= freeze:
        return BudgetDecision('freeze', ratio)
    if ratio >= throttle:
        return BudgetDecision('throttle', ratio)
    if ratio >= warn:
        return BudgetDecision('warn', ratio)
    return BudgetDecision('ok', ratio)


def build_cost_snapshot(
    *,
    cost: float,
    budget: float,
    decision: Optional[BudgetDecision] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build a cost snapshot payload.

    Args:
        cost (float): Estimated cost.
        budget (float): Budget limit.
        decision (Optional[BudgetDecision]): Optional precomputed decision.
        metadata (Optional[Mapping[str, object]]): Optional extra metadata to include.

    Returns:
        Mapping[str, object]: Cost snapshot mapping.
    """
    if decision is None:
        decision = evaluate_budget(cost, budget=budget)
    payload = {
        'cost': cost,
        'budget': budget,
        'status': decision.status,
        'ratio': decision.ratio,
    }
    if metadata:
        payload['metadata'] = dict(metadata)
    return payload
