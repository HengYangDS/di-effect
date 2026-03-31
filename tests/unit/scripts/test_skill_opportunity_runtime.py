"""Tests for scripts.maintenance.skill_opportunity_runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone

from scripts.maintenance import skill_opportunity_runtime as runtime

# ============================================================================
# Helpers
# ============================================================================


def _write_sync_report(path, *, actions=None, skipped=None, generated_at=None):  # noqa: ANN001
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                'generated_at': generated_at
                or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'actions': actions or [],
                'planning': {
                    'skipped': skipped or [],
                },
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_sync_feedback_stats_tracks_converged_skips_separately():
    stats = {}

    runtime._collect_sync_feedback_stats(  # noqa: SLF001
        {
            'actions': [],
            'planning': {
                'skipped': [
                    {'domain': 'coordination', 'reason': 'already_open'},
                    {'domain': 'coordination', 'reason': 'below_score_threshold'},
                    {'domain': 'coordination', 'reason': 'invalid_payload'},
                ]
            },
        },
        stats,
    )

    assert stats == {
        'coordination': {
            'positives': 0,
            'negatives': 0,
            'low_signal_skips': 1,
            'neutral_skips': 1,
            'converged_skips': 1,
            'preview_actions': 0,
        }
    }


def test_collect_sync_feedback_stats_tracks_preview_actions_separately():
    stats = {}

    runtime._collect_sync_feedback_stats(  # noqa: SLF001
        {
            'actions': [
                {'domain': 'coordination', 'status': 'planned'},
                {'domain': 'coordination', 'status': 'created'},
            ],
            'planning': {'skipped': []},
        },
        stats,
    )

    assert stats == {
        'coordination': {
            'positives': 1,
            'negatives': 0,
            'low_signal_skips': 0,
            'neutral_skips': 0,
            'converged_skips': 0,
            'preview_actions': 1,
        }
    }


def test_load_sync_feedback_weights_ignores_converged_only_samples(tmp_path):
    report_path = tmp_path / 'sync-report.json'
    _write_sync_report(
        report_path,
        skipped=[
            {'domain': 'coordination', 'reason': 'already_open'},
            {'domain': 'coordination', 'reason': 'already_open'},
            {'domain': 'coordination', 'reason': 'already_open'},
            {'domain': 'coordination', 'reason': 'already_open'},
        ],
    )

    payload = runtime._load_sync_feedback_weights(  # noqa: SLF001
        root=tmp_path,
        window_days=30,
        latest_report_path=report_path,
        history_glob='history/*.json',
    )

    assert payload['weights'] == {}
    assert payload['diagnostics'] == {}
    assert payload['domains'] == 0


def test_load_sync_feedback_weights_ignores_preview_only_actions(tmp_path):
    report_path = tmp_path / 'sync-report.json'
    _write_sync_report(
        report_path,
        actions=[
            {'domain': 'coordination', 'status': 'planned'},
            {'domain': 'coordination', 'status': 'planned'},
            {'domain': 'coordination', 'status': 'planned'},
            {'domain': 'coordination', 'status': 'planned'},
        ],
    )

    payload = runtime._load_sync_feedback_weights(  # noqa: SLF001
        root=tmp_path,
        window_days=30,
        latest_report_path=report_path,
        history_glob='history/*.json',
    )

    assert payload['weights'] == {}
    assert payload['diagnostics'] == {}
    assert payload['domains'] == 0


def test_load_sync_feedback_weights_excludes_converged_skips_from_learning_samples(tmp_path):
    report_path = tmp_path / 'sync-report.json'
    _write_sync_report(
        report_path,
        actions=[
            {'domain': 'coordination', 'status': 'created'},
            {'domain': 'coordination', 'status': 'created'},
            {'domain': 'coordination', 'status': 'planned'},
        ],
        skipped=[
            {'domain': 'coordination', 'reason': 'below_score_threshold'},
            {'domain': 'coordination', 'reason': 'already_open'},
        ],
    )

    payload = runtime._load_sync_feedback_weights(  # noqa: SLF001
        root=tmp_path,
        window_days=30,
        latest_report_path=report_path,
        history_glob='history/*.json',
    )

    assert payload['domains'] == 1
    assert payload['weights']['coordination'] == 1.07
    assert payload['diagnostics']['coordination'] == {
        'samples': 3,
        'positives': 2,
        'negatives': 0,
        'low_signal_skips': 1,
        'neutral_skips': 0,
        'converged_skips': 1,
        'preview_actions': 1,
        'quality': 1.0,
        'stability': 0.667,
        'weight': 1.07,
    }
