"""Shared fixtures for task-worktree tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Public API
# ============================================================================


def make_primary_checkout(root: Path) -> Path:
    """Create one primary-checkout skeleton for tests."""
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    return root


def make_linked_checkout(root: Path) -> Path:
    """Create one linked-worktree skeleton for tests."""
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: ../.git/worktrees/demo\n', encoding='utf-8')
    return root


def completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> TestNamespace:
    """Return one lightweight completed-process stub."""
    return command_result(returncode=returncode, stdout=stdout, stderr=stderr)


def primary_status(
    primary_root: Path,
    current_root: Path,
    *,
    expected_branch: str = 'dev',
    primary_branch: str = 'dev',
    current_branch: str = 'dev',
    primary_is_dirty: bool = False,
    primary_matches_expected: bool = True,
) -> PrimaryWorktreeStatus:
    """Return one reusable primary-worktree status stub."""
    return PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch=expected_branch,
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch=primary_branch,
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='abc123',
            branch=current_branch,
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=primary_is_dirty,
        primary_matches_expected=primary_matches_expected,
    )
