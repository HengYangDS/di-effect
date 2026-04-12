"""Tests for scripts.maintenance.tune_skill_sync_policy."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.maintenance import tune_skill_sync_policy as tune

# ============================================================================
# Tests
# ============================================================================


def test_collect_outcome_samples_extracts_features_and_reopen_outcome():
    rows = [
        {
            'type': 'task.add',
            'ts': '2099-01-01T00:00:00Z',
            'task_id': 'skill-opp-docs-a',
            'goal': (
                'Resolve opportunity x: domain=docs-governance, action=create, score=70, '
                'priority=72, confidence=0.78, roi=0.66, trend=new, runs=1, ready=True.'
            ),
            'status': 'next',
        },
        {
            'type': 'task.move',
            'ts': '2099-01-02T00:00:00Z',
            'task_id': 'skill-opp-docs-a',
            'status': 'done',
        },
        {
            'type': 'task.move',
            'ts': '2099-01-03T00:00:00Z',
            'task_id': 'skill-opp-docs-a',
            'status': 'next',
        },
    ]
    samples = tune._collect_outcome_samples(rows=rows, window_days=36500)  # noqa: SLF001
    assert len(samples) == 1
    sample = samples[0]
    assert sample['priority_score'] == 72
    assert float(sample['confidence']) == 0.78
    assert float(sample['expected_roi']) == 0.66
    assert sample['completed'] is True
    assert sample['reopened'] == 1
    assert float(sample['outcome_score']) < 1.0


def test_tune_thresholds_returns_default_when_insufficient_samples():
    thresholds, metrics = tune._tune_thresholds(  # noqa: SLF001
        outcome_samples=[],
        opportunity_pool=[],
        target_success=0.72,
        target_volume=0.22,
        min_samples=5,
    )
    assert thresholds == tune.DEFAULT_THRESHOLDS  # noqa: SLF001
    assert metrics['reason'] == 'insufficient_samples'


def test_tune_thresholds_optimizes_with_sufficient_samples():
    outcome_samples = [
        {
            'priority_score': 80,
            'confidence': 0.82,
            'expected_roi': 0.72,
            'outcome_score': 1.0,
            'reopened': 0,
        },
        {
            'priority_score': 74,
            'confidence': 0.76,
            'expected_roi': 0.68,
            'outcome_score': 1.0,
            'reopened': 0,
        },
        {
            'priority_score': 30,
            'confidence': 0.40,
            'expected_roi': 0.20,
            'outcome_score': 0.0,
            'reopened': 0,
        },
        {
            'priority_score': 24,
            'confidence': 0.36,
            'expected_roi': 0.16,
            'outcome_score': 0.0,
            'reopened': 0,
        },
    ]
    opportunity_pool = [
        {'priority_score': 80, 'confidence': 0.82, 'expected_roi': 0.72},
        {'priority_score': 74, 'confidence': 0.76, 'expected_roi': 0.68},
        {'priority_score': 30, 'confidence': 0.40, 'expected_roi': 0.20},
        {'priority_score': 24, 'confidence': 0.36, 'expected_roi': 0.16},
    ]
    thresholds, metrics = tune._tune_thresholds(  # noqa: SLF001
        outcome_samples=outcome_samples,
        opportunity_pool=opportunity_pool,
        target_success=0.72,
        target_volume=0.22,
        min_samples=3,
    )
    assert metrics['reason'] == 'optimized'
    assert int(thresholds['min_priority_score']) >= 10
    assert 0.30 <= float(thresholds['min_confidence']) <= 0.60
    assert 0.15 <= float(thresholds['min_expected_roi']) <= 0.40
    assert float(metrics['selected_success']) >= 0.5


def test_apply_drift_guard_clamps_threshold_changes():
    thresholds, adjustments = tune._apply_drift_guard(  # noqa: SLF001
        thresholds={'min_priority_score': 35, 'min_confidence': 0.70, 'min_expected_roi': 0.55},
        previous={'min_priority_score': 20, 'min_confidence': 0.45, 'min_expected_roi': 0.25},
        max_priority_delta=2,
        max_confidence_delta=0.05,
        max_roi_delta=0.05,
    )
    assert thresholds['min_priority_score'] == 22
    assert float(thresholds['min_confidence']) == 0.50
    assert float(thresholds['min_expected_roi']) == 0.30
    assert len(adjustments) == 3


def test_resolve_profile_uses_defaults_and_rejects_invalid_profile():
    args = SimpleNamespace(
        chronicle_path='var/system/chronicle.jsonl',
        opportunities_json='var/artifacts/skills/opportunities.json',
        opportunities_history_glob='var/artifacts/skills/history/opportunities_*.json',
        output_json='var/artifacts/skills/opportunity_sync_policy.json',
        window_days=56,
        profile='supervised',
        target_success=None,
        target_volume=None,
        min_samples=None,
        max_priority_delta=None,
        max_confidence_delta=None,
        max_roi_delta=None,
    )
    resolved = tune._resolve_profile(args)  # noqa: SLF001
    assert resolved.target_success == 0.66
    assert resolved.target_volume == 0.32
    assert resolved.min_samples == 12

    args.profile = 'weekly'
    with pytest.raises(typer.BadParameter):
        tune._resolve_profile(args)  # noqa: SLF001
