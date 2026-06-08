"""Tests for experiment-lane bounded mutation helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.task_experiment.matrix as experiment_matrix
import di_effect_tooling.repo.task_experiment.operations as module
import di_effect_tooling.repo.task_experiment.planning as experiment_planning
import di_effect_tooling.repo.task_experiment.retrospective as experiment_retrospective
from tests._json import load_json_document_file

# ============================================================================
# Private Helpers
# ============================================================================


def _primary_status(root: Path) -> SimpleNamespace:
    return SimpleNamespace(
        expected_branch='dev',
        primary_worktree=SimpleNamespace(path=root),
    )


def _status(root: Path, *candidates: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'schema_version': 'di-effect.experiment-lane-status.v1',
        'primary_root': root.as_posix(),
        'experiment_slug': 'map-probe',
        'candidates': candidates,
    }


def _candidate_row(
    *,
    evidence_refs: tuple[str, ...],
    policy_gaps: tuple[str, ...] = (),
    remote_publication_violation: bool = False,
) -> Mapping[str, object]:
    return {
        'candidate': 'alpha',
        'branch': 'task/map-probe/candidate/alpha',
        'head': 'aaaaaaa',
        'local_branch_present': True,
        'worktree_state': 'clean',
        'evidence_state': 'present' if evidence_refs else 'missing',
        'evidence_refs': evidence_refs,
        'policy_gaps': policy_gaps,
        'remote_publication_violation': remote_publication_violation,
        'status': 'ready' if evidence_refs and not policy_gaps else 'needs_evidence',
        'recommended_action': 'compare_candidate',
    }


# ============================================================================
# Tests
# ============================================================================


def test_initialize_experiment_lane_writes_plan_artifact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(experiment_planning, 'utc_now', lambda: '2026-06-08T00:00:00Z')

    result = experiment_planning.initialize_experiment_lane(
        tmp_path,
        experiment_slug='Map Probe',
        hypothesis='explicit registry reduces drift',
        success_criteria=('policy passes',),
        evaluation_rubric=('lowest absorption risk',),
        matrix_axes=('model=explicit,derived', 'timing=eager,lazy'),
    )

    payload = load_json_document_file(result.plan_path)
    assert result.experiment_slug == 'map-probe'
    assert result.plan_path == tmp_path / 'var/artifacts/experiments/map-probe/plan.json'
    assert payload['schema_version'] == 'di-effect.experiment-lane-plan.v1'
    assert payload['generated_at'] == '2026-06-08T00:00:00Z'
    assert payload['candidate_names'] == [
        'model-explicit-timing-eager',
        'model-explicit-timing-lazy',
        'model-derived-timing-eager',
        'model-derived-timing-lazy',
    ]
    assert payload['agent_loop']['remote_review_branch_role'] == 'submit/*'


def test_create_experiment_matrix_candidates_expands_bounded_axes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_branches: list[str] = []
    monkeypatch.setattr(experiment_matrix, 'utc_now', lambda: '2026-06-08T00:00:00Z')

    def _ensure_task_worktree(root: Path, **kwargs: object) -> object:
        branch_name = str(kwargs['branch_name'])
        captured_branches.append(branch_name)
        return SimpleNamespace(
            task_branch=branch_name,
            worktree_path=root / branch_name.replace('/', '-'),
            created=True,
            reused_existing=False,
            primary_status=_primary_status(root),
        )

    monkeypatch.setattr(module, 'ensure_task_worktree', _ensure_task_worktree)

    result = experiment_matrix.create_experiment_matrix_candidates(
        tmp_path,
        experiment_slug='map-probe',
        axes=('model=explicit,derived', 'timing=eager,lazy'),
        base_ref='dev',
        max_candidates=4,
    )

    payload = load_json_document_file(result.matrix_path)
    assert len(result.creations) == 4
    assert captured_branches == [
        'task/map-probe/candidate/model-explicit-timing-eager',
        'task/map-probe/candidate/model-explicit-timing-lazy',
        'task/map-probe/candidate/model-derived-timing-eager',
        'task/map-probe/candidate/model-derived-timing-lazy',
    ]
    assert payload['schema_version'] == 'di-effect.experiment-lane-matrix.v1'
    assert payload['candidate_count'] == 4
    assert payload['branch_names'] == captured_branches


def test_write_experiment_retrospective_writes_json_and_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(experiment_retrospective, 'utc_now', lambda: '2026-06-08T00:00:00Z')
    monkeypatch.setattr(
        experiment_retrospective,
        'build_experiment_lane_comparison',
        lambda *_args, **_kwargs: {
            'overall_status': 'ready_for_decision',
            'summary': {'candidate_count': 2},
            'gates': {'ready_for_decision_record': True},
        },
    )
    monkeypatch.setattr(
        experiment_retrospective,
        'build_experiment_lane_audit',
        lambda *_args, **_kwargs: {
            'overall_status': 'ready_for_winner_absorption',
            'summary': {'candidate_count': 2},
            'gates': {'ready_for_winner_absorption': True},
        },
    )

    result = experiment_retrospective.write_experiment_retrospective(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
        decision_summary='alpha keeps the contract smaller',
        lessons=('matrix evidence made the tradeoff visible',),
        next_steps=('absorb alpha through task closeout',),
    )

    payload = load_json_document_file(result.retrospective_json_path)
    markdown = result.retrospective_markdown_path.read_text(encoding='utf-8')
    assert payload['schema_version'] == 'di-effect.experiment-lane-retrospective.v1'
    assert payload['winner_candidate'] == 'alpha'
    assert payload['comparison']['overall_status'] == 'ready_for_decision'
    assert '# Experiment Retrospective: map-probe' in markdown
    assert '- Winner: `alpha`' in markdown


def test_create_experiment_candidate_uses_canonical_task_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    bootstrap = SimpleNamespace(
        task_branch='task/map-probe/candidate/alpha',
        worktree_path=tmp_path / 'candidate',
        created=True,
        reused_existing=False,
        primary_status=_primary_status(tmp_path),
    )

    def _ensure_task_worktree(root: Path, **kwargs: object) -> object:
        captured['root'] = root
        captured.update(kwargs)
        return bootstrap

    monkeypatch.setattr(module, 'ensure_task_worktree', _ensure_task_worktree)

    result = module.create_experiment_candidate(
        tmp_path,
        experiment_slug='Map Probe',
        candidate='Alpha',
        base_ref='HEAD~1',
        expected_primary_branch='dev',
    )

    assert result.experiment_slug == 'map-probe'
    assert result.candidate == 'alpha'
    assert result.branch_name == 'task/map-probe/candidate/alpha'
    assert captured['branch_name'] == 'task/map-probe/candidate/alpha'
    assert captured['base_ref'] == 'HEAD~1'
    assert captured['expected_primary_branch'] == 'dev'


def test_create_experiment_candidate_requires_explicit_experiment_slug(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match='Experiment slug is required'):
        module.create_experiment_candidate(
            tmp_path,
            experiment_slug='',
            candidate='alpha',
        )


def test_absorb_experiment_winner_requires_retained_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            tmp_path,
            _candidate_row(evidence_refs=()),
        ),
    )
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *_args, **_kwargs: pytest.fail('closeout should not run'),
    )

    with pytest.raises(RuntimeError, match='requires retained evidence'):
        module.absorb_experiment_winner(
            tmp_path,
            experiment_slug='map-probe',
            winner_candidate='alpha',
        )


def test_absorb_experiment_winner_blocks_remote_policy_gap(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            tmp_path,
            _candidate_row(
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
                policy_gaps=('remote_candidate_branch_published',),
                remote_publication_violation=True,
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *_args, **_kwargs: pytest.fail('closeout should not run'),
    )

    with pytest.raises(RuntimeError, match='policy gaps remain'):
        module.absorb_experiment_winner(
            tmp_path,
            experiment_slug='map-probe',
            winner_candidate='alpha',
        )


def test_absorb_experiment_winner_delegates_to_closeout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    closeout = SimpleNamespace(
        branch_name='task/map-probe/candidate/alpha',
        integration_result=None,
        retirement_result=None,
        archive_result=None,
        primary_status=_primary_status(tmp_path),
        preserved_branch='',
        preserved_worktree_path=None,
        decision_summary=None,
    )
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            tmp_path,
            _candidate_row(
                evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
            ),
        ),
    )

    def _closeout_task_branch(root: Path, **kwargs: object) -> object:
        captured['root'] = root
        captured.update(kwargs)
        return closeout

    monkeypatch.setattr(module, 'closeout_task_branch', _closeout_task_branch)

    result = module.absorb_experiment_winner(
        tmp_path,
        experiment_slug='map-probe',
        winner_candidate='alpha',
        delete=True,
    )

    assert result.branch_name == 'task/map-probe/candidate/alpha'
    assert result.evidence_refs == ('var/artifacts/experiments/map-probe/alpha/proof.json',)
    assert captured['branch_name'] == 'task/map-probe/candidate/alpha'
    assert captured['delete'] is True


def test_dispose_experiment_candidate_requires_reason_and_evidence_refs(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match='non-empty reason'):
        module.dispose_experiment_candidate(
            tmp_path,
            experiment_slug='map-probe',
            candidate='alpha',
            disposition='rejected',
            reason='',
            evidence_refs=('var/artifacts/experiments/map-probe/alpha/proof.json',),
        )

    with pytest.raises(ValueError, match='at least one evidence ref'):
        module.dispose_experiment_candidate(
            tmp_path,
            experiment_slug='map-probe',
            candidate='alpha',
            disposition='rejected',
            reason='prototype is slower',
            evidence_refs=(),
        )


def test_dispose_experiment_candidate_writes_disposition_without_cleanup_by_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence_ref = 'var/artifacts/experiments/map-probe/alpha/proof.json'
    evidence_path = tmp_path / evidence_ref
    evidence_path.parent.mkdir(parents=True)
    evidence_path.write_text('{"status":"pass"}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-06-06T00:00:00Z')
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            tmp_path,
            _candidate_row(evidence_refs=(evidence_ref,)),
        ),
    )
    monkeypatch.setattr(
        module,
        'retire_task_worktree',
        lambda *_args, **_kwargs: pytest.fail('retire should not run'),
    )
    monkeypatch.setattr(
        module,
        'archive_task_branch_refs',
        lambda *_args, **_kwargs: pytest.fail('archive should not run'),
    )

    result = module.dispose_experiment_candidate(
        tmp_path,
        experiment_slug='map-probe',
        candidate='alpha',
        disposition='superseded',
        reason='winner covers the migration with lower risk',
        evidence_refs=(evidence_ref,),
    )

    assert result.retirement is None
    assert result.archive is None
    assert result.disposition_path == (
        tmp_path / 'var/artifacts/experiments/map-probe/dispositions/alpha.json'
    )
    payload = load_json_document_file(result.disposition_path)
    assert payload['schema_version'] == 'di-effect.experiment-candidate-disposition.v1'
    assert payload['generated_at'] == '2026-06-06T00:00:00Z'
    assert payload['disposition'] == 'superseded'
    assert payload['evidence_refs'] == [evidence_ref]


def test_dispose_experiment_candidate_can_explicitly_retire_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence_ref = 'var/evidence/experiments/map-probe/alpha/proof.log'
    evidence_path = tmp_path / evidence_ref
    evidence_path.parent.mkdir(parents=True)
    evidence_path.write_text('pass\n', encoding='utf-8')
    captured: dict[str, object] = {}
    retirement = SimpleNamespace(
        branch_name='task/map-probe/candidate/alpha',
        worktree_path=tmp_path / 'candidate',
        archive_result=SimpleNamespace(archive_root=tmp_path / 'archive', archived_refs=()),
    )
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-06-06T00:00:00Z')
    monkeypatch.setattr(
        module,
        'build_experiment_lane_status',
        lambda *_args, **_kwargs: _status(
            tmp_path,
            _candidate_row(evidence_refs=(evidence_ref,)),
        ),
    )

    def _retire_task_worktree(root: Path, **kwargs: object) -> object:
        captured['root'] = root
        captured.update(kwargs)
        return retirement

    monkeypatch.setattr(module, 'retire_task_worktree', _retire_task_worktree)

    result = module.dispose_experiment_candidate(
        tmp_path,
        experiment_slug='map-probe',
        candidate='alpha',
        disposition='rejected',
        reason='proof failed the latency target',
        evidence_refs=(evidence_ref,),
        retire_worktree=True,
    )

    assert result.retirement is retirement
    assert captured['branch_name'] == 'task/map-probe/candidate/alpha'
    assert captured['preserve_unlanded'] is True
    assert captured['delete'] is False
