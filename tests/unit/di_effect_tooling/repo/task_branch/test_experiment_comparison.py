"""Tests for experiment-lane comparison reports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.experiment.comparison as module
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


def _write_plan(root: Path) -> None:
    write_json_document_file(
        root / 'var/artifacts/experiments/map-probe/plan.json',
        {
            'schema_version': 'di-effect.experiment-lane-plan.v1',
            'experiment_slug': 'map-probe',
            'hypothesis': 'explicit map backend reduces policy drift',
            'success_criteria': ('policy passes',),
            'evaluation_rubric': ('lowest absorption risk',),
            'candidate_names': ('alpha', 'beta'),
            'single_candidate_justification': '',
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def test_experiment_comparison_builds_retained_evidence_matrix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_plan(tmp_path)
    status = {
        'schema_version': 'di-effect.experiment-lane-status.v1',
        'primary_root': tmp_path.as_posix(),
        'experiment_slug': 'map-probe',
        'candidates': (
            {
                'candidate': 'alpha',
                'branch': 'task/map-probe/candidate/alpha',
                'head': 'aaaaaaa',
                'worktree_state': 'clean',
                'evidence_state': 'present',
                'evidence_refs': ('var/artifacts/experiments/map-probe/alpha/proof.json',),
                'policy_gaps': (),
                'status': 'ready',
                'recommended_action': 'compare_candidate',
            },
            {
                'candidate': 'beta',
                'branch': 'task/map-probe/candidate/beta',
                'head': 'bbbbbbb',
                'worktree_state': 'dirty',
                'evidence_state': 'present',
                'evidence_refs': ('var/evidence/experiments/map-probe/beta/proof.log',),
                'policy_gaps': (),
                'status': 'dirty_with_evidence',
                'recommended_action': 'capture_or_commit_candidate_delta_before_selection',
            },
        ),
    }
    monkeypatch.setattr(module, 'build_experiment_lane_status', lambda *_args, **_kwargs: status)
    monkeypatch.setattr(
        module,
        '_git_command',
        lambda *_args, **_kwargs: '10\t2\tpackages/demo.py\n1\t0\ttests/test_demo.py\n',
    )

    payload = module.build_experiment_lane_comparison(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    rows = {item['candidate']: item for item in payload['matrix']['rows']}
    assert payload['schema_version'] == 'di-effect.experiment-lane-comparison.v1'
    assert payload['overall_status'] == 'ready_for_decision'
    assert payload['gates']['plan_valid'] is True
    assert payload['gates']['ready_for_decision_record'] is True
    assert rows['alpha']['selection_state'] == 'selected'
    assert rows['beta']['selection_state'] == 'not_selected_needs_disposition'
    assert rows['alpha']['changed_path_count'] == 2
    assert rows['alpha']['absorption_risk'] == 'medium'
    assert payload['gates']['losing_dispositions_needed'] == ('beta',)
    assert payload['policy']['chooses_winner'] is False


def test_experiment_comparison_blocks_on_policy_gap_before_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_plan(tmp_path)
    status = {
        'schema_version': 'di-effect.experiment-lane-status.v1',
        'primary_root': tmp_path.as_posix(),
        'experiment_slug': 'map-probe',
        'candidates': (
            {
                'candidate': 'alpha',
                'branch': 'task/map-probe/candidate/alpha',
                'head': 'aaaaaaa',
                'worktree_state': 'clean',
                'evidence_state': 'missing',
                'evidence_refs': (),
                'policy_gaps': ('remote_candidate_branch_published',),
                'status': 'policy_gap',
                'recommended_action': 'remove_remote_candidate_ref_before_closeout',
            },
            {
                'candidate': 'beta',
                'branch': 'task/map-probe/candidate/beta',
                'head': 'bbbbbbb',
                'worktree_state': 'clean',
                'evidence_state': 'present',
                'evidence_refs': ('var/evidence/experiments/map-probe/beta/proof.log',),
                'policy_gaps': (),
                'status': 'ready',
                'recommended_action': 'compare_candidate',
            },
        ),
    }
    monkeypatch.setattr(module, 'build_experiment_lane_status', lambda *_args, **_kwargs: status)

    payload = module.build_experiment_lane_comparison(tmp_path, experiment_slug='map-probe')

    assert payload['overall_status'] == 'policy_gap'
    assert payload['summary']['policy_gap_count'] == 1
    assert payload['gates']['remote_policy_clear'] is False


def test_experiment_comparison_requires_plan_before_decision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    status = {
        'schema_version': 'di-effect.experiment-lane-status.v1',
        'primary_root': tmp_path.as_posix(),
        'experiment_slug': 'map-probe',
        'candidates': (
            {
                'candidate': 'alpha',
                'branch': 'task/map-probe/candidate/alpha',
                'head': 'aaaaaaa',
                'worktree_state': 'clean',
                'evidence_state': 'present',
                'evidence_refs': ('var/artifacts/experiments/map-probe/alpha/proof.json',),
                'policy_gaps': (),
                'status': 'ready',
                'recommended_action': 'compare_candidate',
            },
            {
                'candidate': 'beta',
                'branch': 'task/map-probe/candidate/beta',
                'head': 'bbbbbbb',
                'worktree_state': 'clean',
                'evidence_state': 'present',
                'evidence_refs': ('var/artifacts/experiments/map-probe/beta/proof.json',),
                'policy_gaps': (),
                'status': 'ready',
                'recommended_action': 'compare_candidate',
            },
        ),
    }
    monkeypatch.setattr(module, 'build_experiment_lane_status', lambda *_args, **_kwargs: status)

    payload = module.build_experiment_lane_comparison(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    assert payload['overall_status'] == 'needs_plan'
    assert payload['gates']['plan_valid'] is False
    assert payload['gates']['ready_for_decision_record'] is False
