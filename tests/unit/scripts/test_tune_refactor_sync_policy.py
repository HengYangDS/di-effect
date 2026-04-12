"""Tests for scripts.maintenance.tune_refactor_sync_policy."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import tune_refactor_sync_policy as tune_policy

# ============================================================================
# Helpers
# ============================================================================


def _profile_args(**overrides):
    values = {
        'chronicle_path': 'var/system/chronicle.jsonl',
        'opportunities_json': 'var/artifacts/refactor/opportunities.json',
        'opportunities_history_glob': 'var/artifacts/refactor/history/opportunities_*.json',
        'output_json': 'var/artifacts/refactor/opportunity_sync_policy.json',
        'window_days': 56,
        'profile': 'unattended',
        'target_success': None,
        'target_volume': None,
        'min_samples': None,
        'max_score_delta': None,
        'max_reactivate_delta': None,
        'max_actions_delta': None,
        'max_priority_delta': None,
        'max_utility_delta': None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_resolve_profile_uses_unattended_defaults():
    resolved = tune_policy._resolve_profile(_profile_args())  # noqa: SLF001

    assert resolved.target_success == 0.80
    assert resolved.target_volume == 0.18
    assert resolved.min_samples == 8
    assert resolved.max_score_delta == 2
    assert resolved.max_reactivate_delta == 2
    assert resolved.max_actions_delta == 1
    assert resolved.max_priority_delta == 1
    assert resolved.max_utility_delta == 2.0


def test_tune_thresholds_tightens_policy_on_poor_outcomes():
    outcome_samples = [
        {'completed': False, 'reopened': 0, 'destructive_candidate': False, 'outcome_score': 0.2}
        for _ in range(8)
    ]
    opportunity_pool = [
        {
            'score': 40,
            'priority': 4,
            'utility_score': 32.0,
            'promotion_ready': True,
            'destructive_candidate': False,
        }
        for _ in range(6)
    ]

    thresholds, metrics = tune_policy._tune_thresholds(  # noqa: SLF001
        outcome_samples=outcome_samples,
        opportunity_pool=opportunity_pool,
        baseline=tune_policy.DEFAULT_THRESHOLDS,
        target_success=0.80,
        target_volume=0.18,
        min_samples=4,
    )

    assert thresholds['score_threshold'] == 25
    assert thresholds['reactivate_threshold'] == 37
    assert thresholds['min_priority'] == 3
    assert thresholds['min_utility_score'] == 20.0
    assert thresholds['max_actions'] == 3
    assert thresholds['apply_mode'] == 'canary'
    assert thresholds['canary_create_limit'] == 1
    assert thresholds['destructive_create_limit'] == 1
    assert metrics['mean_outcome_score'] == 0.2


def test_tune_thresholds_relaxes_policy_on_strong_outcomes_and_low_volume():
    outcome_samples = [
        {'completed': True, 'reopened': 0, 'destructive_candidate': False, 'outcome_score': 1.0}
        for _ in range(8)
    ]
    opportunity_pool = [
        {
            'score': 40,
            'priority': 4,
            'utility_score': 28.0,
            'promotion_ready': True,
            'destructive_candidate': False,
        }
    ] + [
        {
            'score': 20,
            'priority': 1,
            'utility_score': 8.0,
            'promotion_ready': True,
            'destructive_candidate': False,
        }
        for _ in range(9)
    ]

    thresholds, metrics = tune_policy._tune_thresholds(  # noqa: SLF001
        outcome_samples=outcome_samples,
        opportunity_pool=opportunity_pool,
        baseline=tune_policy.DEFAULT_THRESHOLDS,
        target_success=0.80,
        target_volume=0.40,
        min_samples=4,
    )

    assert thresholds['score_threshold'] == 23
    assert thresholds['reactivate_threshold'] == 35
    assert thresholds['min_priority'] == 1
    assert thresholds['min_utility_score'] == 16.0
    assert thresholds['max_actions'] == 5
    assert thresholds['apply_mode'] == 'full'
    assert thresholds['canary_create_limit'] == 2
    assert metrics['candidate_selected_ratio'] == 0.1


def test_selected_ratio_frontloads_kernel_compaction_candidates():
    pool = [
        {
            'score': 16,
            'priority': 3,
            'utility_score': 16.0,
            'promotion_ready': True,
            'destructive_candidate': False,
            'kernel_compaction_frontload': True,
        },
        {
            'score': 16,
            'priority': 1,
            'utility_score': 16.0,
            'promotion_ready': True,
            'destructive_candidate': False,
            'kernel_compaction_frontload': False,
        },
    ]

    ratio = tune_policy._selected_ratio(  # noqa: SLF001
        pool,
        tune_policy.DEFAULT_THRESHOLDS,
    )

    assert ratio == 0.5


def test_apply_drift_guard_caps_threshold_deltas():
    guarded, adjustments = tune_policy._apply_drift_guard(  # noqa: SLF001
        thresholds={
            'score_threshold': 40,
            'reactivate_threshold': 55,
            'max_actions': 8,
            'min_priority': 5,
            'min_utility_score': 30.0,
            'apply_mode': 'canary',
            'canary_create_limit': 5,
            'destructive_create_limit': 4,
        },
        previous=tune_policy.DEFAULT_THRESHOLDS,
        max_score_delta=2,
        max_reactivate_delta=3,
        max_actions_delta=1,
        max_priority_delta=1,
        max_utility_delta=2.0,
    )

    assert guarded['score_threshold'] == 26
    assert guarded['reactivate_threshold'] == 39
    assert guarded['max_actions'] == 5
    assert guarded['min_priority'] == 3
    assert guarded['min_utility_score'] == 20.0
    assert guarded['apply_mode'] == 'canary'
    assert guarded['canary_create_limit'] == 2
    assert guarded['destructive_create_limit'] == 2
    assert {str(item['field']) for item in adjustments} >= {
        'score_threshold',
        'reactivate_threshold',
        'max_actions',
        'min_priority',
        'min_utility_score',
        'canary_create_limit',
        'destructive_create_limit',
    }
