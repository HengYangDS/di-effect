"""Tests for di_effect_tooling.repo.task_branch_integration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch_integration as module
from di_effect_tooling.repo.integration_worktree import IntegrationWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo


# ============================================================================
# Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _status(primary_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=primary_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


def _bootstrap(primary_root: Path, integration_root: Path) -> IntegrationWorktreeBootstrapResult:
    status = _status(primary_root)
    return IntegrationWorktreeBootstrapResult(
        integration_branch='dev',
*�        worktree_branch='integration/dev',
        worktree_path=integration_root.resolve(),
        created=True,
        reused_existing=False,
        primary_status=status,
    )


# ============================================================================
# Tests
# ============================================================================


def test_integrate_task_branch_replays_commits_promotes_release_and_pushes(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            _completed(stdout='https://example.test/repo.git\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout='c1\nc2\n'),
            _completed(),
            _completed(),
            _completed(),
            _completed(),
        ]
    )

    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref in {'refs/heads/task/demo', 'refs/heads/master'}

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        side_effect=_fake_ref_exists,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=_status(primary),
    ), patch.object(
        module,
        'BRANCH_PROMOTION_RELEASE_BRANCHES',
        ('master',),
    ):
        result = module.integrate_task_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            promote_release=True,
            push=True,
        )

    assert result.source_branch == 'task/demo'
    assert result.replayed_commits == ('c1', 'c2')
    assert result.promoted_release_branch == 'master'
    assert result.pushed_refs == ('dev', 'master')
    assert run_command.call_args_list[1].args[0] == ['git', 'reset', '--hard', 'origin/dev']
    assert run_command.call_args_list[5].args[0] == ['git', 'cherry-pick', 'c1', 'c2']
    assert run_command.call_args_list[6].args[0] == ['git', 'merge', '--ff-only', 'integration/dev']
    assert run_command.call_args_list[7].args[0] == ['git', 'branch', '-f', 'master', 'dev']
    assert run_command.call_args_list[8].args[0] == ['git', 'push', 'origin', 'dev', 'master']


def test_integrate_task_branch_rejects_dirty_integration_worktree(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        side_effect=[False, True],
    ), pytest.raises(RuntimeError, match='Dedicated integration worktree must be clean'):
        module.integrate_task_branch(primary, source_branch='demo', current_root=primary)


def test_integrate_task_branch_rejects_merge_commits_in_source_range(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout='merge123\n'),
        ]
    )

    with patch.o*�bject(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ), pytest.raises(RuntimeError, match='merge commits'):
        module.integrate_task_branch(primary, source_branch='demo', current_root=primary)
