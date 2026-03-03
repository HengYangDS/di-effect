"""Tests for scripts.maintenance.tune_skill_opportunity_weights."""

# ============================================================================
# Imports
# ============================================================================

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
