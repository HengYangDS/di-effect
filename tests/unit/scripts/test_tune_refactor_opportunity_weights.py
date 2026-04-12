"""Tests for scripts.maintenance.tune_refactor_opportunity_weights."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import refactor_opportunity_scoring as scoring_support
from scripts.maintenance import tune_refactor_opportunity_weights as tune_weights
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _profile_args(**overrides):
    values = {
        'chronicle_path': 'var/system/chronicle.jsonl',
        'opportunities_json': 'var/artifacts/refactor/opportunities.json',
        'opportunities_history_glob': 'var/artifacts/refactor/history/opportunities_*.json',
        'output_json': 'var/artifacts/refactor/opportunity_weights.json',
        'window_days': 56,
        'profile': 'unattended',
        'target_completion': None,
        'min_samples': None,
        'signal_step': None,
        'domain_step': None,
        'max_signal_delta': None,
        'max_domain_delta': None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_load_scoring_weights_extracts_nested_scoring_payload(tmp_path):
    path = tmp_path / 'opportunity_weights.json'
    write_json_document_file(
        path,
        {
            'scoring': {
                'signal_weights': {'module_size': 1.2},
                'domain_multipliers': {'core-architecture': 1.1},
            }
        },
        indent=None,
        ensure_ascii=True,
    )

    payload = scoring_support._load_scoring_weights(path)  # noqa: SLF001

    assert payload == {
        'signal_weights': {'module_size': 1.2},
        'domain_multipliers': {'core-architecture': 1.1},
    }


def test_resolve_profile_uses_unattended_defaults():
    resolved = tune_weights._resolve_profile(_profile_args())  # noqa: SLF001

    assert resolved.target_completion == 0.80
    assert resolved.min_samples == 4
    assert resolved.signal_step == 0.05
    assert resolved.domain_step == 0.05
    assert resolved.max_signal_delta == 0.05
    assert resolved.max_domain_delta == 0.05


def test_weighted_signal_score_preserves_zero_scores():
    assert (
        scoring_support._weighted_signal_score(  # noqa: SLF001
            raw_score=0,
            signal_name='module_size',
            domain='core-architecture',
            scoring={'signal_weights': {'module_size': 1.5}},
        )
        == 0
    )


def test_opportunity_task_kernel_metadata_snapshot_merges_explicit_and_derived_fields():
    payload = scoring_support.opportunity_task_kernel_metadata_snapshot(
        {
            'recommended_lane': 'kernel',
            'action': 'extract-shared-kernel',
            'signals': ['chronicle_compaction_required'],
            'details': {
                'chronicle_compaction_required': {
                    'subject_ids': ['repo.kernel'],
                    'transition_ids': ['transition.commit.repo.kernel'],
                    'reuse_decisions': ['extract'],
                }
            },
        }
    )

    assert payload == {
        'recommended_lane': 'kernel',
        'kernel_compaction_frontload': True,
        'compaction_required': True,
        'transition_reuse_decisions': ['extract'],
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }


def test_tune_scoring_adjusts_signal_and_domain_weights_from_metrics():
    metrics = {
        'by_signal': {
            'module_size': {'samples': 5, 'completion_rate': 0.50, 'reopen_rate': 0.30},
            'quality_gate_failures': {'samples': 5, 'completion_rate': 0.95, 'reopen_rate': 0.0},
        },
        'by_domain': {
            'core-architecture': {'samples': 5, 'completion_rate': 0.50, 'reopen_rate': 0.30},
            'docs-governance': {'samples': 5, 'completion_rate': 0.95, 'reopen_rate': 0.0},
        },
    }
    baseline = {
        'signal_weights': {'module_size': 1.0, 'quality_gate_failures': 1.0},
        'domain_multipliers': {'core-architecture': 1.0, 'docs-governance': 1.0},
    }

    scoring, adjustments = tune_weights._tune_scoring(  # noqa: SLF001
        metrics=metrics,
        baseline_scoring=baseline,
        target_completion=0.80,
        min_samples=4,
        signal_step=0.05,
        domain_step=0.05,
    )

    assert scoring['signal_weights']['module_size'] == 0.95
    assert scoring['signal_weights']['quality_gate_failures'] == 1.05
    assert scoring['domain_multipliers']['core-architecture'] == 0.95
    assert scoring['domain_multipliers']['docs-governance'] == 1.05
    assert len(adjustments) == 4


def test_apply_drift_guard_caps_signal_and_domain_deltas():
    guarded, adjustments = tune_weights._apply_drift_guard(  # noqa: SLF001
        scoring={
            'signal_weights': {'module_size': 1.35},
            'domain_multipliers': {'core-architecture': 1.35},
        },
        previous_scoring={
            'signal_weights': {'module_size': 1.0},
            'domain_multipliers': {'core-architecture': 1.0},
        },
        max_signal_delta=0.05,
        max_domain_delta=0.10,
    )

    assert guarded['signal_weights']['module_size'] == 1.05
    assert guarded['domain_multipliers']['core-architecture'] == 1.10
    assert {str(item['kind']) for item in adjustments} == {
        'domain_multiplier',
        'signal_weight',
    }
