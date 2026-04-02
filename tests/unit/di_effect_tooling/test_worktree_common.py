"""Tests for shared worktree bootstrap helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import pytest

import di_effect_tooling.repo._worktree_common as _worktree_common
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

# ============================================================================
# Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_same_path_accepts_equivalent_paths(tmp_path: Path) -> None:
    target = tmp_path / 'worktree'
    target.mkdir()

    assert _worktree_common.same_path(target, target / '..' / 'worktree')


def test_assert_worktree_target_available_allows_empty_directory(tmp_path: Path) -> None:
    target = tmp_path / 'empty'
    target.mkdir()

    _worktree_common.assert_worktree_target_available((), target)


def test_assert_worktree_target_available_rejects_used_path(tmp_path: Path) -> None:
    target = tmp_path / 'used'
    target.mkdir()
    worktrees = (
        WorktreeInfo(
            path=target,
            head='abc123',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with pytest.raises(RuntimeError, match='already in use'):
        _worktree_common.assert_worktree_target_available(worktrees, target)


def test_assert_worktree_target_available_rejects_nonempty_directory(tmp_path: Path) -> None:
    target = tmp_path / 'nonempty'
    target.mkdir()
    (target / 'marker.txt').write_text('x', encoding='utf-8')

    with pytest.raises(RuntimeError, match='already exists and is not empty'):
        _worktree_common.assert_worktree_target_available((), target)


def test_clear_branch_upstream_if_matches_unsets_matching_upstream(tmp_path: Path) -> None:
    calls = []

    def _command_runner(command: List[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        return _completed()

    _worktree_common.clear_branch_upstream_if_matches(
        tmp_path,
        branch_name='task/demo',
        expected_branch='dev',
        failure_label='task branch upstream',
        resolve_upstream=lambda _root, *, branch_name: 'origin/dev',
        command_runner=_command_runner,
    )

    assert calls == [
        (
            ['git', 'branch', '--unset-upstream', 'task/demo'],
            {
                'cwd': tmp_path,
                'capture_output': True,
                'encoding': 'utf-8',
                'errors': 'replace',
            },
        )
    ]


def test_clear_branch_upstream_if_matches_skips_nonmatching_upstream(tmp_path: Path) -> None:
    calls = []

    def _command_runner(command: List[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        return _completed()

    _worktree_common.clear_branch_upstream_if_matches(
        tmp_path,
        branch_name='task/demo',
        expected_branch='dev',
        failure_label='task branch upstream',
        resolve_upstream=lambda _root, *, branch_name: 'origin/task/demo',
        command_runner=_command_runner,
    )

    assert calls == []


def test_clear_branch_upstream_if_matches_raises_when_unset_fails(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Failed to clear task branch upstream'):
        _worktree_common.clear_branch_upstream_if_matches(
            tmp_path,
            branch_name='task/demo',
            expected_branch='dev',
            failure_label='task branch upstream',
            resolve_upstream=lambda _root, *, branch_name: 'origin/dev',
            command_runner=lambda *_args, **_kwargs: _completed(returncode=1, stderr='blocked'),
        )
