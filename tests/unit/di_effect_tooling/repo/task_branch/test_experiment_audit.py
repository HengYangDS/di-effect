"""Tests for experiment-lane closure audit reports."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.experiment.audit as module
from tests._json import write_json_document_file

# ============================================================================
# Private Helpers
# ============================================================================


def _status(*candidates: Mapping[str, object], root: Path) -> Mapping[str, object]:
    return {
        'schema_version': 'di-effect.experiment-lane-status.v1',
        'primary_root': root.as_posix(),
        'experiment_slug': 'map-probe',
        'candidates': candidates,
    }


def _candidate(
    name: str,
    *,
    evidence_refs: tuple[str, ...],
    policy_gaps: tuple[str, ...] = (),
    remote_publication_violation: bool = False,
) -> Mapping[str, object]:
    return {
        'candidate': name,
        'branch': f'task/map-probe/candidate/{name}',
        'head': f'{name[:1] * 7}',
        'worktree_state': 'clean',
        'evidence_state': 'present' if evidence_refs else 'missing',
        'evidence_refs': evidence_refs,
        'policy_gaps': policy_gaps,
        'remote_publication_violation': remote_publication_violation,
        'status': 'ready' if evidence_refs and not policy_gaps else 'policy_gap',
        'recommended_action': 'compare_candidate',
    }


def _write_disposition(root: Path, *, candidate: str, disposition: str = 'superseded') -> None:
    write_json_document_file(
        root / f'var/artifacts/experiments/map-probe/dispositions/{candidate}.json',
        {
            'schema_version': 'di-effect.experiment-candidate-disposition.v1',
            'experiment_slug': 'map-probe',
            'candidate': candidate,
            'branch_name': f'task/map-probe/candidate/{candidate}',
            'disposition': disposition,
            'reason': 'winner covers this invariant with lower risk',
            'evidence_refs': (f'var/artifacts/experiments/map-probe/{candidate}/proof.json',),
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _write_plan(root: Path, *, single_candidate_justification: str = '') -> None:
    write_json_document_file(
        root / 'var/artifacts/experiments/map-probe/plan.json',
        {
            'schema_version': 'di-effect.experiment-lane-plan.v1',
            'experiment_slug': 'map-probe',
            'hypothesis': 'explicit map backend reduces policy drift',
            'success_criteria': ('policy passes',),
            'evaluation_rubric': ('lowest absorption risk',),
            'candidate_names': ('alpha', 'beta'),
            'single_candidate_justification': single_candidate_justification,
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _write_comparison(root: Path, *, winner: str = 'alpha') -> None:
    write_json_document_file(
        root / 'var/artifacts/experiments/map-probe/comparison.json',
        {
            'schema_version': 'di-effect.experiment-lane-comparison.v1',
            'experiment_slug': 'map-probe',
            'winner_candidate': winner,
            'overall_status': 'ready_for_decision',
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_experiment_audit_reports_ready_after_loser_disposition(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_plan(tmp_path)
    _write_comparison(tmp_path)
    _write_disposition(tmp_path, candidate='beta')
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            _candidate(
                'alpha',
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
            ),
            _candidate(
                'beta',
                evidence_refs=('var/artifacts/experiments/map-probe/beta/proof.json',),
            ),
            root=tmp_path,
        ),
    )

    payload = module.build_experiment_lane_audit(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    rows = {row['candidate']: row for row in payload['rows']}
    assert payload['schema_version'] == 'di-effect.experiment-lane-audit.v1'
    assert payload['overall_status'] == 'ready_for_winner_absorption'
    assert payload['gates']['plan_valid'] is True
    assert payload['gates']['comparison_decision_valid'] is True
    assert payload['gates']['ready_for_winner_absorption'] is True
    assert rows['beta']['selection_state'] == 'not_selected'
    assert rows['beta']['disposition']['state'] == 'present'
    assert rows['beta']['issue_codes'] == ()


def test_experiment_audit_requires_loser_disposition_after_winner_selection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_plan(tmp_path)
    _write_comparison(tmp_path)
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            _candidate(
                'alpha',
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
            ),
            _candidate(
                'beta',
                evidence_refs=('var/artifacts/experiments/map-probe/beta/proof.json',),
            ),
            root=tmp_path,
        ),
    )

    payload = module.build_experiment_lane_audit(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    rows = {row['candidate']: row for row in payload['rows']}
    assert payload['overall_status'] == 'needs_disposition'
    assert payload['summary']['missing_disposition_count'] == 1
    assert rows['beta']['issue_codes'] == ('losing_candidate_disposition_missing',)


def test_experiment_audit_requires_plan_and_comparison_decision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            _candidate(
                'alpha',
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
            ),
            _candidate(
                'beta',
                evidence_refs=('var/artifacts/experiments/map-probe/beta/proof.json',),
            ),
            root=tmp_path,
        ),
    )

    payload = module.build_experiment_lane_audit(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    assert payload['overall_status'] == 'needs_plan'
    assert payload['gates']['plan_valid'] is False
    assert payload['gates']['comparison_decision_valid'] is False


def test_experiment_audit_reports_remote_policy_gap_before_disposition(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            _candidate(
                'alpha',
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
                policy_gaps=('remote_candidate_branch_published',),
                remote_publication_violation=True,
            ),
            root=tmp_path,
        ),
    )

    payload = module.build_experiment_lane_audit(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
    )

    row = payload['rows'][0]
    assert payload['overall_status'] == 'policy_gap'
    assert payload['summary']['remote_publication_violation_count'] == 1
    assert 'remote_candidate_branch_published' in row['issue_codes']
