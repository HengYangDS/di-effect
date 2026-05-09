"""Task-worktree branch identity helpers.

Responsibility: normalize task-branch names and derive task-worktree bindings.
Usage: import from task-worktree callers that need canonical branch or target-path resolution.
Boundary: derive branch names and bindings only; primary-worktree state lives under `primary`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.branch_naming import resolve_branch_role_suffix
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_TASK_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.support.paths import build_default_worktree_path

# ============================================================================
# Public API
# ============================================================================


def normalize_task_branch_name(value: object) -> str:
    """Normalize one task branch token to ``task/<slug>``."""
    token = normalize_branch_name(value).strip().strip('/')
    if token in BRANCH_PROMOTION_INTEGRATION_BRANCHES or token in BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise ValueError('Task branch must not reuse protected integration or release branches.')
    task_prefix = BRANCH_PROMOTION_TASK_BRANCH_PREFIX
    suffix = resolve_branch_role_suffix(
        value,
        prefix=task_prefix,
        empty_message='Task branch name must be non-empty.',
        missing_suffix_message=f'Task branch name must include a suffix after {task_prefix}.',
        invalid_pattern_message=f'Task worktree branches must use {task_prefix}* naming.',
    )
    return f'{task_prefix}{suffix}'


def build_default_task_worktree_path(primary_root: Path, branch_name: object) -> Path:
    """Return the canonical sibling path for one task worktree."""
    normalized_branch = normalize_task_branch_name(branch_name)
    return build_default_worktree_path(primary_root, normalized_branch)


def describe_task_worktree_binding(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> '_TaskWorktreeBinding':
    """Return the current checkout binding for one task branch."""
    primary_status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    task_branch = normalize_task_branch_name(branch_name)
    current_branch = str(primary_status.current_worktree.branch or '').strip()
    return _TaskWorktreeBinding(
        current_root=primary_status.current_root,
        current_branch=current_branch,
        current_checkout_kind='primary' if primary_status.primary_is_current else 'linked',
        primary_root=primary_status.primary_worktree.path,
        primary_expected_branch=primary_status.expected_branch,
        primary_matches_expected=primary_status.primary_matches_expected,
        task_branch=task_branch,
        expected_task_worktree_path=build_default_task_worktree_path(
            primary_status.primary_worktree.path,
            task_branch,
        ).resolve(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _TaskWorktreeBinding:
    """Resolved task-branch and worktree binding for one checkout context."""

    current_root: Path
    current_branch: str
    current_checkout_kind: str
    primary_root: Path
    primary_expected_branch: str
    primary_matches_expected: bool
    task_branch: str
    expected_task_worktree_path: Path
