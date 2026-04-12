"""Tests for scripts.maintenance.tune_skill_opportunity_weights."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.maintenance import tune_skill_opportunity_weights as tune

# ============================================================================
# Tests
# ============================================================================


def test_collect_metrics_tracks_completion_and_reopen_rates():
    rows = [
        {
            'type': 'task.add',
            'ts': '2099-01-01T00:00:00Z',
            'task_id': 'skill-opp-docs-1',
            'title': 'skill opportunity: update `x` (docs-governance)',
            'status': 'next',
        },
        {
            'type': 'task.move',
            'ts': '2099-01-02T00:00:00Z',
            'task_id': 'skill-opp-docs-1',
            'status': 'done',
        },
        {
            'type': 'task.move',
            'ts': '2099-01-03T00:00:00Z',
            'task_id': 'skill-opp-docs-1',
            'status': 'next',
        },
        {
            'type': 'task.add',
            'ts': '2099-01-04T00:00:00Z',
            'task_id': 'skill-opp-docs-2',
            'goal': 'Resolve opportunity x: domain=docs-governance, action=update',
            'status': 'next',
        },
        {
            'type': 'task.move',
            'ts': '2099-01-05T00:00:00Z',
            'task_id': 'skill-opp-docs-2',
            'status': 'done',
        },
        {
            'type': 'task.add',
            'ts': '2099-01-06T00:00:00Z',
            'task_id': 'skill-opp-feature-1',
            'title': 'skill opportunity: create `y` (feature-delivery)',
            'status': 'next',
        },
    ]
    metrics = tune._collect_metrics(rows=rows, window_days=36500)  # noqa: SLF001
    overall = metrics['overall']
    domains = metrics['domains']

    assert overall['created'] == 3
    assert overall['completed'] == 2
    assert overall['reopened'] == 1
    assert float(overall['completion_rate']) == 0.6667
    assert float(overall['reopen_rate']) == 0.5
    assert float(domains['docs-governance']['completion_rate']) == 1.0
    assert float(domains['docs-governance']['reopen_rate']) == 0.5


def test_tune_scoring_adjusts_global_and_domain_weights():
    metrics = {
        'overall': {
            'samples': 12,
            'created': 6,
            'completed': 2,
            'reopened': 1,
            'completion_rate': 0.3333,
            'reopen_rate': 0.5,
            'regression_rate': 0.1667,
        },
        'domains': {
            'docs-governance': {
                'samples': 4,
                'created': 2,
                'completed': 1,
                'reopened': 1,
                'completion_rate': 0.5,
                'reopen_rate': 1.0,
                'regression_rate': 0.5,
            },
            'feature-delivery': {
                'samples': 4,
                'created': 2,
                'completed': 2,
                'reopened': 0,
                'completion_rate': 1.0,
                'reopen_rate': 0.0,
                'regression_rate': 0.0,
            },
        },
    }
    scoring, adjustments = tune._tune_scoring(  # noqa: SLF001
        metrics=metrics,
        target_completion=0.7,
        min_samples=3,
    )
    assert int(scoring['revisit_weight']) > int(tune.DEFAULT_SCORING['revisit_weight'])  # noqa: SLF001
    assert int(scoring['gate_failure_weight']) > int(tune.DEFAULT_SCORING['gate_failure_weight'])  # noqa: SLF001
    assert int(scoring['create_bonus']) < int(tune.DEFAULT_SCORING['create_bonus'])  # noqa: SLF001
    assert int(scoring['task_hit_weight']) <= int(tune.DEFAULT_SCORING['task_hit_weight'])  # noqa: SLF001
    multipliers = scoring['domain_multipliers']
    assert float(multipliers['docs-governance']) == 1.1
    assert float(multipliers['feature-delivery']) == 0.9
    assert len(adjustments) >= 2


def test_resolve_tuning_profile_uses_profile_defaults():
    args = SimpleNamespace(
        chronicle_path='var/system/chronicle.jsonl',
        output_json='var/artifacts/skills/opportunity_weights.json',
        sync_task_report_path='var/artifacts/skills/opportunity_tasks.json',
        sync_task_history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
        causality_report_glob='var/evidence/*/skill-opportunity-causality.json',
        window_days=56,
        profile='supervised',
        target_completion=None,
        min_samples=None,
        global_step=None,
        domain_step=None,
        max_global_delta=None,
        max_domain_delta=None,
    )
    resolved = tune._resolve_tuning_profile(args)  # noqa: SLF001
    assert resolved.target_completion == 0.74
    assert resolved.min_samples == 3
    assert resolved.global_step == 1
    assert resolved.max_domain_delta == 0.07


def test_resolve_tuning_profile_rejects_invalid_profile():
    args = SimpleNamespace(
        chronicle_path='var/system/chronicle.jsonl',
        output_json='var/artifacts/skills/opportunity_weights.json',
        sync_task_report_path='var/artifacts/skills/opportunity_tasks.json',
        sync_task_history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
        causality_report_glob='var/evidence/*/skill-opportunity-causality.json',
        window_days=56,
        profile='weekly',
        target_completion=None,
        min_samples=None,
        global_step=None,
        domain_step=None,
        max_global_delta=None,
        max_domain_delta=None,
    )
    with pytest.raises(typer.BadParameter):
        tune._resolve_tuning_profile(args)  # noqa: SLF001


def test_resolve_tuning_profile_honors_overrides():
    args = SimpleNamespace(
        chronicle_path='var/system/chronicle.jsonl',
        output_json='var/artifacts/skills/opportunity_weights.json',
        sync_task_report_path='var/artifacts/skills/opportunity_tasks.json',
        sync_task_history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
        causality_report_glob='var/evidence/*/skill-opportunity-causality.json',
        window_days=56,
        profile='unattended',
        target_completion=0.81,
        min_samples=5,
        global_step=2,
        domain_step=0.11,
        max_global_delta=2,
        max_domain_delta=0.12,
    )
    resolved = tune._resolve_tuning_profile(args)  # noqa: SLF001
    assert resolved.target_completion == 0.81
    assert resolved.min_samples == 5
    assert resolved.global_step == 2
    assert resolved.domain_step == 0.11
    assert resolved.max_global_delta == 2
    assert resolved.max_domain_delta == 0.12


def test_apply_drift_guard_clamps_large_global_and_domain_changes():
    previous = {
        'task_hit_weight': 3,
        'revisit_weight': 6,
        'gate_failure_weight': 10,
        'coverage_gap_weight': 100,
        'create_bonus': 8,
        'domain_multipliers': {'docs-governance': 1.05},
    }
    candidate = {
        'task_hit_weight': 7,
        'revisit_weight': 12,
        'gate_failure_weight': 16,
        'coverage_gap_weight': 180,
        'create_bonus': 4,
        'domain_multipliers': {'docs-governance': 1.25, 'feature-delivery': 0.75},
    }
    guarded, drift = tune._apply_drift_guard(  # noqa: SLF001
        scoring=candidate,
        previous_scoring=previous,
        max_global_delta=1,
        max_domain_delta=0.05,
    )
    assert guarded['task_hit_weight'] == 4
    assert guarded['revisit_weight'] == 7
    assert guarded['gate_failure_weight'] == 11
    assert guarded['coverage_gap_weight'] == 101
    assert guarded['create_bonus'] == 7
    domains = guarded['domain_multipliers']
    assert domains['docs-governance'] == 1.1
    assert domains['feature-delivery'] == 0.95
    assert len(drift) >= 3


def test_apply_drift_guard_moves_removed_domain_gradually_to_one():
    previous = {'domain_multipliers': {'quality-gates': 1.12}}
    candidate = {'domain_multipliers': {}}
    guarded, _ = tune._apply_drift_guard(  # noqa: SLF001
        scoring=candidate,
        previous_scoring=previous,
        max_global_delta=1,
        max_domain_delta=0.05,
    )
    domains = guarded['domain_multipliers']
    assert domains['quality-gates'] == 1.07


def test_collect_sync_feedback_metrics_aggregates_actions_and_skips(tmp_path):
    report = tmp_path / 'var' / 'artifacts' / 'skills' / 'opportunity_tasks.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        (
            '{'
            '"generated_at":"2099-01-01T00:00:00Z",'
            '"actions":['
            '{"domain":"docs-governance","status":"created"},'
            '{"domain":"docs-governance","status":"reopened"},'
            '{"domain":"quality-gates","status":"failed"}'
            '],'
            '"planning":{"skipped":['
            '{"domain":"quality-gates","reason":"below_confidence"},'
            '{"domain":"docs-governance","reason":"already_open"}'
            ']}}'
        ),
        encoding='utf-8',
    )
    metrics = tune._collect_sync_feedback_metrics(  # noqa: SLF001
        root=tmp_path,
        latest_report_path=report,
        history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
        window_days=36500,
    )
    docs = metrics['domains']['docs-governance']
    quality = metrics['domains']['quality-gates']
    assert docs['positives'] == 2
    assert docs['neutral_skips'] == 1
    assert quality['negatives'] == 1
    assert quality['low_signal_skips'] == 1


def test_tune_scoring_applies_sync_feedback_adjustments():
    metrics = {
        'overall': {
            'samples': 12,
            'created': 6,
            'completed': 2,
            'reopened': 1,
            'completion_rate': 0.3333,
            'reopen_rate': 0.5,
            'regression_rate': 0.1667,
        },
        'domains': {
            'docs-governance': {
                'samples': 4,
                'created': 2,
                'completed': 1,
                'reopened': 1,
                'completion_rate': 0.5,
                'reopen_rate': 1.0,
                'regression_rate': 0.5,
            },
            'feature-delivery': {
                'samples': 4,
                'created': 2,
                'completed': 2,
                'reopened': 0,
                'completion_rate': 1.0,
                'reopen_rate': 0.0,
                'regression_rate': 0.0,
            },
        },
    }
    sync_feedback = {
        'overall': {'samples': 12, 'quality': -0.4, 'stability': 0.5},
        'domains': {
            'docs-governance': {'samples': 6, 'quality': -0.5, 'stability': 0.5},
            'feature-delivery': {'samples': 6, 'quality': 0.6, 'stability': 0.9},
        },
    }
    scoring, adjustments = tune._tune_scoring(  # noqa: SLF001
        metrics=metrics,
        sync_feedback_metrics=sync_feedback,
        target_completion=0.7,
        min_samples=3,
        global_step=1,
        domain_step=0.10,
    )
    assert int(scoring['revisit_weight']) >= int(tune.DEFAULT_SCORING['revisit_weight'])  # noqa: SLF001
    assert int(scoring['create_bonus']) <= int(tune.DEFAULT_SCORING['create_bonus'])  # noqa: SLF001
    multipliers = scoring['domain_multipliers']
    assert float(multipliers['docs-governance']) >= 1.0
    assert float(multipliers['feature-delivery']) < 1.0
    reasons = {str(item.get('reason') or '') for item in adjustments}
    assert 'sync_feedback_negative_quality' in reasons


def test_collect_causality_feedback_metrics_aggregates_divergence_and_shift(tmp_path):
    report = tmp_path / 'var' / 'evidence' / 'run-a' / 'skill-opportunity-causality.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        (
            '{'
            '"generated_at":"2099-01-01T00:00:00Z",'
            '"inferred_links":['
            '{"domain":"docs-governance","relation":"diverged"},'
            '{"domain":"docs-governance","relation":"aligned"},'
            '{"domain":"quality-gates","relation":"diverged"}'
            '],'
            '"ranking_deltas":['
            '{"domain":"docs-governance","state":"new"},'
            '{"domain":"quality-gates","state":"resolved"},'
            '{"domain":"quality-gates","state":"stable"}'
            ']'
            '}'
        ),
        encoding='utf-8',
    )
    metrics = tune._collect_causality_feedback_metrics(  # noqa: SLF001
        root=tmp_path,
        history_glob='var/evidence/*/skill-opportunity-causality.json',
        window_days=36500,
    )
    docs = metrics['domains']['docs-governance']
    quality = metrics['domains']['quality-gates']
    assert docs['diverged'] == 1
    assert docs['aligned'] == 1
    assert docs['shifts'] == 1
    assert quality['diverged'] == 1
    assert quality['shifts'] == 1


def test_tune_scoring_applies_causality_feedback_adjustments():
    metrics = {
        'overall': {
            'samples': 12,
            'created': 6,
            'completed': 4,
            'reopened': 1,
            'completion_rate': 0.6667,
            'reopen_rate': 0.25,
            'regression_rate': 0.1667,
        },
        'domains': {
            'docs-governance': {
                'samples': 4,
                'created': 2,
                'completed': 1,
                'reopened': 1,
                'completion_rate': 0.5,
                'reopen_rate': 1.0,
                'regression_rate': 0.5,
            },
            'feature-delivery': {
                'samples': 4,
                'created': 2,
                'completed': 2,
                'reopened': 0,
                'completion_rate': 1.0,
                'reopen_rate': 0.0,
                'regression_rate': 0.0,
            },
        },
    }
    causality_feedback = {
        'overall': {
            'samples': 8,
            'diverged': 5,
            'aligned': 1,
            'weak': 1,
            'shifts': 4,
            'divergence_rate': 0.8333,
            'alignment_rate': 0.1667,
            'shift_rate': 0.5,
        },
        'domains': {
            'docs-governance': {
                'samples': 4,
                'diverged': 3,
                'aligned': 0,
                'weak': 0,
                'shifts': 2,
                'divergence_rate': 1.0,
                'alignment_rate': 0.0,
                'shift_rate': 0.5,
            },
            'feature-delivery': {
                'samples': 4,
                'diverged': 0,
                'aligned': 3,
                'weak': 0,
                'shifts': 0,
                'divergence_rate': 0.0,
                'alignment_rate': 1.0,
                'shift_rate': 0.0,
            },
        },
    }
    scoring, adjustments = tune._tune_scoring(  # noqa: SLF001
        metrics=metrics,
        causality_feedback_metrics=causality_feedback,
        target_completion=0.7,
        min_samples=3,
        global_step=1,
        domain_step=0.10,
    )
    assert int(scoring['causality_divergence_weight']) > int(
        tune.DEFAULT_SCORING['causality_divergence_weight']  # noqa: SLF001
    )
    multipliers = scoring['domain_multipliers']
    assert float(multipliers['docs-governance']) >= 1.0
    assert float(multipliers['feature-delivery']) < 1.0
    reasons = {str(item.get('reason') or '') for item in adjustments}
    assert 'causality_high_divergence' in reasons
