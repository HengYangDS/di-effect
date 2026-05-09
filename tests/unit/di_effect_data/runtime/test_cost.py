"""Tests for di_effect_data.runtime.cost."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.runtime.cost import BudgetDecision
from di_effect_data.runtime.cost import CostProfile
from di_effect_data.runtime.cost import build_cost_snapshot
from di_effect_data.runtime.cost import estimate_run_cost
from di_effect_data.runtime.cost import evaluate_budget

# ============================================================================
# Tests
# ============================================================================


def test_estimate_run_cost_and_budget() -> None:
    profile = CostProfile(cpu_per_s=0.01, memory_mb_per_s=0.001, row_cost=0.0001)
    cost = estimate_run_cost(duration_s=10.0, cpu=2.0, memory_mb=100.0, rows=1000, profile=profile)
    assert cost > 0
    decision = evaluate_budget(cost, budget=10.0)
    assert isinstance(decision, BudgetDecision)


def test_estimate_run_cost_invalid_inputs() -> None:
    profile = CostProfile(cpu_per_s=0.01, memory_mb_per_s=0.001, row_cost=0.0)
    with pytest.raises(ValueError):
        estimate_run_cost(duration_s=-1.0, cpu=1.0, memory_mb=10.0, rows=None, profile=profile)
    with pytest.raises(ValueError):
        estimate_run_cost(duration_s=1.0, cpu=-1.0, memory_mb=10.0, rows=None, profile=profile)
    with pytest.raises(ValueError):
        estimate_run_cost(duration_s=1.0, cpu=1.0, memory_mb=-10.0, rows=None, profile=profile)


def test_cost_profile_negative_values() -> None:
    with pytest.raises(ValueError):
        CostProfile(cpu_per_s=-0.1, memory_mb_per_s=0.1, row_cost=0.0)
    with pytest.raises(ValueError):
        CostProfile(cpu_per_s=0.1, memory_mb_per_s=-0.1, row_cost=0.0)
    with pytest.raises(ValueError):
        CostProfile(cpu_per_s=0.1, memory_mb_per_s=0.1, row_cost=-0.1)


def test_build_cost_snapshot() -> None:
    decision = BudgetDecision('warn', 0.9)
    snapshot = build_cost_snapshot(
        cost=9.0, budget=10.0, decision=decision, metadata={'team': 'platform'}
    )
    assert snapshot['status'] == 'warn'
    assert snapshot['metadata']['team'] == 'platform'


def test_evaluate_budget_thresholds_and_default_decision() -> None:
    decision = evaluate_budget(9.0, budget=10.0, warn=0.5, throttle=0.8, freeze=1.1)
    assert decision.status == 'throttle'
    decision = evaluate_budget(12.5, budget=10.0)
    assert decision.status == 'freeze'
    decision = evaluate_budget(7.0, budget=10.0, warn=0.6, throttle=0.8, freeze=1.1)
    assert decision.status == 'warn'
    decision = evaluate_budget(1.0, budget=10.0, warn=0.6, throttle=0.8, freeze=1.1)
    assert decision.status == 'ok'
    snapshot = build_cost_snapshot(cost=1.0, budget=10.0)
    assert snapshot['status'] in ('ok', 'warn', 'throttle', 'freeze')


def test_evaluate_budget_invalid_budget() -> None:
    with pytest.raises(ValueError):
        evaluate_budget(1.0, budget=0.0)
