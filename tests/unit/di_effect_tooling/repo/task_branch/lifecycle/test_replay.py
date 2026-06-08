"""Tests for di_effect_tooling.repo.task_branch.lifecycle.replay."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess

import pytest

import di_effect_tooling.repo.task_branch.lifecycle.replay as module

# ============================================================================
# Private Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> CompletedProcess:
    return CompletedProcess(args=['git'], returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_reset_integration_worktree_raises_on_git_failure(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Failed to reset the dedicated integration worktree'):
        module.reset_integration_worktree(
            tmp_path,
            authoritative_ref='origin/dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(
                returncode=1,
                stderr='reset failed',
            ),
        )


def test_merge_base_raises_when_git_returns_empty_stdout(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='empty ref'):
        module.merge_base(
            tmp_path,
            authoritative_ref='origin/dev',
            source_branch='task/demo',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(stdout=''),
        )


def test_source_replay_commits_raises_when_reverse_listing_fails(tmp_path: Path) -> None:
    results = iter(
        [
            _completed(stdout=''),
            _completed(returncode=1, stderr='rev-list failed'),
        ]
    )

    def _fake_run_git(
        _root: Path,
        _args: list[str],
        *,
        capture_output: bool,
        disable_hooks: bool = False,
    ) -> CompletedProcess:
        assert capture_output is True
        assert disable_hooks is False
        return next(results)

    with pytest.raises(RuntimeError, match='Failed to list replay commits'):
        module.source_replay_commits(
            tmp_path,
            base_ref='base123',
            primary_ref='origin/dev',
            head_ref='task/demo',
            run_git_fn=_fake_run_git,
        )


def test_source_replay_commits_skips_patch_equivalent_commits(tmp_path: Path) -> None:
    calls: list[list[str]] = []
    results = iter(
        [
            _completed(stdout=''),
            _completed(stdout='c1\nc2\n'),
            _completed(stdout='- c1\n+ c2\n'),
        ]
    )

    def _fake_run_git(
        _root: Path,
        args: list[str],
        *,
        capture_output: bool,
        disable_hooks: bool = False,
    ) -> CompletedProcess:
        assert capture_output is True
        assert disable_hooks is False
        calls.append(list(args))
        return next(results)

    result = module.source_replay_commits(
        tmp_path,
        base_ref='base123',
        primary_ref='origin/dev',
        head_ref='task/demo',
        run_git_fn=_fake_run_git,
    )

    assert result == ('c2',)
    assert calls[2] == ['cherry', 'origin/dev', 'task/demo']


def test_source_replay_commits_raises_when_cherry_inspection_fails(tmp_path: Path) -> None:
    results = iter(
        [
            _completed(stdout=''),
            _completed(stdout='c1\n'),
            _completed(returncode=1, stderr='cherry failed'),
        ]
    )

    def _fake_run_git(
        _root: Path,
        _args: list[str],
        *,
        capture_output: bool,
        disable_hooks: bool = False,
    ) -> CompletedProcess:
        assert capture_output is True
        assert disable_hooks is False
        return next(results)

    with pytest.raises(RuntimeError, match='Failed to compare patch equivalence'):
        module.source_replay_commits(
            tmp_path,
            base_ref='base123',
            primary_ref='origin/dev',
            head_ref='task/demo',
            run_git_fn=_fake_run_git,
        )


def test_cherry_pick_commits_aborts_and_raises_on_failure(tmp_path: Path) -> None:
    calls: list[tuple[list[str], bool]] = []
    results = iter(
        [
            _completed(returncode=1, stderr='conflict'),
            _completed(),
        ]
    )

    def _fake_run_git(
        _root: Path,
        args: list[str],
        *,
        capture_output: bool,
        disable_hooks: bool = False,
    ) -> CompletedProcess:
        assert capture_output is True
        calls.append((list(args), disable_hooks))
        return next(results)

    with pytest.raises(RuntimeError, match='Failed to replay task commits'):
        module.cherry_pick_commits(tmp_path, ('c1', 'c2'), run_git_fn=_fake_run_git)

    assert calls[0] == (['cherry-pick', 'c1', 'c2'], True)
    assert calls[1] == (['cherry-pick', '--abort'], True)


def test_cherry_pick_commits_skips_empty_replay_commit(tmp_path: Path) -> None:
    calls: list[tuple[list[str], bool]] = []
    results = iter(
        [
            _completed(
                returncode=1,
                stderr='The previous cherry-pick is now empty, possibly due to conflict resolution.',
            ),
            _completed(),
        ]
    )

    def _fake_run_git(
        _root: Path,
        args: list[str],
        *,
        capture_output: bool,
        disable_hooks: bool = False,
    ) -> CompletedProcess:
        assert capture_output is True
        calls.append((list(args), disable_hooks))
        return next(results)

    module.cherry_pick_commits(tmp_path, ('c1',), run_git_fn=_fake_run_git)

    assert calls == [
        (['cherry-pick', 'c1'], True),
        (['cherry-pick', '--skip'], True),
    ]
