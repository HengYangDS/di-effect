"""Tests for experiment-lane candidate status reports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.experiment.status as module

# ============================================================================
# Tests
# ============================================================================


def test_experiment_status_discovers_candidate_worktrees_and_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    alpha_root = tmp_path / 'alpha'
    beta_root = tmp_path / 'beta'
    alpha_root.mkdir()
    beta_root.mkdir()
    evidence = tmp_path / 'var' / 'artifacts' / 'experiments' / 'map-probe' / 'alpha' / 'proof.json'
    evidence.parent.mkdir(parents=True)
    evidence.write_text('{"status":"pass"}\n', encoding='utf-8')

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'task/map-probe\n'
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {tmp_path.as_posix()}\n'
                'HEAD 820cbddaa111\n'
                'branch refs/heads/dev\n'
                '\n'
                f'worktree {alpha_root.as_posix()}\n'
                'HEAD aaaaaaaaaaaa\n'
                'branch refs/heads/task/map-probe/candidate/alpha\n'
                '\n'
                f'worktree {beta_root.as_posix()}\n'
                'HEAD bbbbbbbbbbbb\n'
                'branch refs/heads/task/map-probe/candidate/beta\n'
                '\n'
            )
        if tokens == (
            'for-each-ref',
            '--format=%(refname:short) %(objectname:short)',
            'refs/heads/task',
        ):
            return 'task/map-probe/candidate/alpha aaaaaaa\ntask/map-probe/candidate/beta bbbbbbb\n'
        if tokens == ('for-each-ref', '--format=%(refname:short)', 'refs/remotes'):
            return ''
        if tokens == ('status', '--short') and root == beta_root:
            return ' M packages/demo.py\n'
        if tokens == ('status', '--short'):
            return ''
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_experiment_lane_status(tmp_path, experiment_slug='map-probe')

    candidates = {item['candidate']: item for item in payload['candidates']}
    assert payload['schema_version'] == 'di-effect.experiment-lane-status.v1'
    assert payload['candidate_count'] == 2
    assert candidates['alpha']['status'] == 'ready'
    assert candidates['alpha']['evidence_refs'] == (
        'var/artifacts/experiments/map-probe/alpha/proof.json',
    )
    assert candidates['beta']['status'] == 'needs_evidence'
    assert candidates['beta']['worktree']['changed_path_preview'] == ['packages/demo.py']
    assert payload['policy']['remote_candidate_publication_allowed'] is False


def test_experiment_status_reports_remote_candidate_publication_gap(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    worktree_root = tmp_path / 'alpha'
    worktree_root.mkdir()

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'dev\n'
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {worktree_root.as_posix()}\n'
                'HEAD aaaaaaaaaaaa\n'
                'branch refs/heads/task/map-probe/candidate/alpha\n'
                '\n'
            )
        if tokens == (
            'for-each-ref',
            '--format=%(refname:short) %(objectname:short)',
            'refs/heads/task',
        ):
            return 'task/map-probe/candidate/alpha aaaaaaa\n'
        if tokens == ('for-each-ref', '--format=%(refname:short)', 'refs/remotes'):
            return 'origin/task/map-probe/candidate/alpha\n'
        if tokens == ('status', '--short'):
            return ''
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_experiment_lane_status(tmp_path, experiment_slug='map-probe')

    candidate = payload['candidates'][0]
    assert candidate['status'] == 'policy_gap'
    assert candidate['remote_refs'] == ('origin/task/map-probe/candidate/alpha',)
    assert candidate['policy_gaps'] == ('remote_candidate_branch_published',)
    assert payload['remote_publication_violation_count'] == 1


def test_experiment_status_limits_visible_candidates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'task/map-probe\n'
        if tokens == ('worktree', 'list', '--porcelain'):
            return ''
        if tokens == (
            'for-each-ref',
            '--format=%(refname:short) %(objectname:short)',
            'refs/heads/task',
        ):
            return 'task/map-probe/candidate/alpha aaaaaaa\ntask/map-probe/candidate/beta bbbbbbb\n'
        if tokens == ('for-each-ref', '--format=%(refname:short)', 'refs/remotes'):
            return ''
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_experiment_lane_status(
        tmp_path,
        experiment_slug='map-probe',
        max_candidates=1,
    )

    assert payload['candidate_count'] == 2
    assert payload['visible_candidate_count'] == 1
    assert payload['omitted_candidate_count'] == 1
