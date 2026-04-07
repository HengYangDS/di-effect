"""Tests for di_effect_tooling.repo.integration_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.integration_worktree as module
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo


# ============================================================================
# Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _status(primary_root: Path, current_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=current_root,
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
            path=current_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_default_integration_worktree_path_uses_primary_root_name(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'

    result = module.build_default_integration_worktree_path(primary, 'dev')

    assert result == tmp_path / 'di-effect-integration-dev'


def test_normalize_integration_worktree_branch_rejects_release_branch() -> None:
    with pytest.raises(ValueError, match='release branch'):
        module.normalize_integration_worktree_branch_name('master')


def test_ensure_integration_worktree_reuses_existing_active_branch(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)
    worktrees = (
        status.primary_worktree,
        WorktreeInfo(
            path=linked,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        return_value=status,
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=worktrees,
    ), patch.object(
        module,
        '_repair_integration_branch_upstream',
    ):
        result = module.ensure_integration_worktree(primary, current_root=primary)

    assert result.created is False
    assert*� result.reused_existing is True
    assert result.worktree_path == linked.resolve()
    assert result.worktree_branch == 'integration/dev'


def test_ensure_integration_worktree_creates_new_branch_from_authoritative_ref(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        side_effect=[status, status],
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=(status.primary_worktree,),
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command, patch.object(
        module,
        '_repair_integration_branch_upstream',
    ) as repair_upstream:
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
        )

    assert result.created is True
    assert result.reused_existing is False
    assert result.worktree_path == target.resolve()
    assert run_command.call_args.args[0] == [
        'git',
        'worktree',
        'add',
        '--no-track',
        '-b',
        'integration/dev',
        str(target.resolve()),
        'origin/dev',
    ]
    repair_upstream.assert_called_once_with(
        primary,
        branch_name='integration/dev',
        expected_branch='dev',
    )
