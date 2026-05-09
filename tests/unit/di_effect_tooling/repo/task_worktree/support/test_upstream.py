"""Tests for di_effect_tooling.repo.task_worktree.support.upstream."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.task_worktree.support.upstream as module
from tests.unit.di_effect_tooling.repo.task_worktree._support import completed

# ============================================================================
# Tests
# ============================================================================


def test_clear_branch_upstream_if_matches_unsets_matching_upstream(tmp_path: Path) -> None:
    calls = []

    def _command_runner(command: List[str], **kwargs: object) -> object:
        calls.append((command, kwargs))
        return completed()

    module.clear_branch_upstream_if_matches(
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
            },
        )
    ]


def test_clear_branch_upstream_if_matches_skips_nonmatching_upstream(tmp_path: Path) -> None:
    calls = []

    def _command_runner(command: List[str], **kwargs: object) -> object:
        calls.append((command, kwargs))
        return completed()

    module.clear_branch_upstream_if_matches(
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
        module.clear_branch_upstream_if_matches(
            tmp_path,
            branch_name='task/demo',
            expected_branch='dev',
            failure_label='task branch upstream',
            resolve_upstream=lambda _root, *, branch_name: 'origin/dev',
            command_runner=lambda *_args, **_kwargs: completed(returncode=1, stderr='blocked'),
        )
