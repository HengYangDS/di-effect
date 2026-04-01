"""Integration-worktree bootstrap helpers.

Responsibility: Create or reuse canonical linked integration worktrees safely.
Usage: Import from local branch-integration entrypoints that need a dedicated non-primary integration checkout.
Boundary: Delegates primary-worktree discovery/repair to worktree_runtime and mutates git only through `git worktree add`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion_policy import is_integration_branch
from di_effect_tooling.repo.branch_promotion_policy import normalize_branch_name
from di_effect_tooling.repo.integration_branch import resolve_authoritative_integration_ref
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import primary_integration_branch
from di_effect_tooling.repo.worktree_runtime import prune_git_worktrees
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IntegrationWorktreeBootstrapResult',
    'build_default_integration_worktree_path',
    'ensure_integration_worktree',
    'normalize_integration_worktree_branch_name',
]

# ============================================================================
# Public API
# ============================================================================


class IntegrationWorktreeBootstrapResult(NamedTuple):
    """Structured result for one integration-worktree bootstrap cycle.

    Attributes:
        integration_branch (str): Canonical integration branch kept on the primary checkout.
        worktree_branch (str): Local-only integration worktree branch name.
        worktree_path (Path): Filesystem path for the linked integration worktree.
        created (bool): True when the worktree was created during this call.
        reused_existing (bool): True when an existing worktree was reused.
        primary_status (PrimaryWorktreeStatus): Final primary-worktree status after bootstrap.
    """

    integration_branch: str
    worktree_branch: str
    worktree_path: Path
    created: bool
    reused_existing: bool
    primary_status: PrimaryWorktreeStatus


def normalize_integration_worktree_branch_name(branch_name: object) -> str:
    """Normalize one integration-worktree branch token to ``integration/<branch>``.

    Args:
        branch_name (object): Candidate integration-worktree branch token.

    Returns:
        str: Canonical local-only integration branch name.

    Raises:
        ValueError: If the branch targets a protected release branch or violates naming rules.
    """
    token = normalize_branch_name(branch_name).strip()
    proof_prefix = BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
    if not token:
        token = primary_integration_branch()
    token = token.strip('/')
    if token in BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise ValueError('Integration worktree must not target a protected release branch.')
    if token.startswith(proof_prefix):
        suffix = token[len(proof_prefix) :].strip('/')
        if not suffix:
            message = f'Integration worktree branch must include a suffix after {proof_prefix}.'
            raise ValueError(message)
        token = suffix
    if '/' in token:
        message = f'Integration worktree branches must use {proof_prefix}* naming.'
        raise ValueError(message)
    if not is_integration_branch(token):
        raise ValueError('Integration worktree must target a configured integration branch.')
    return '{0}{1}'.format(proof_prefix, token)


def build_default_integration_worktree_path(primary_root: Path, branch_name: object = None) -> Path:
    """Return the canonical sibling path for one integration worktree.

    Args:
        primary_root (Path): Primary checkout root.
        branch_name (object): Candidate integration-worktree branch token.

    Returns:
        Path: Canonical sibling path for the linked integration worktree.
    """
    normalized_branch = normalize_integration_worktree_branch_name(branch_name)
    suffix = normalized_branch.replace('/', '-')
    return primary_root.parent / '{0}-{1}'.format(primary_root.name, suffix)


def ensure_integration_worktree(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    repair_primary: bool = True,
) -> IntegrationWorktreeBootstrapResult:
    """Create or reuse the canonical integration worktree for the primary branch.

    Args:
        root (Path): Repository root.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        target_path (Optional[Path]): Optional explicit integration worktree path override.
        expected_primary_branch (Optional[str]): Expected primary integration branch override.
        repair_primary (bool): Whether to repair the primary checkout before/after bootstrap.

    Returns:
        IntegrationWorktreeBootstrapResult: Structured bootstrap outcome.

    Raises:
        RuntimeError: If bootstrap cannot reuse or create the integration worktree safely.
    """
    worktree_branch = normalize_integration_worktree_branch_name(expected_primary_branch)
    integration_branch = worktree_branch.split('/', 1)[1]
    if repair_primary:
        status = repair_primary_worktree_branch(
            root,
            current_root=current_root,
            expected_branch=integration_branch,
        )
    else:
        status = evaluate_primary_worktree_branch(
            root,
            current_root=current_root,
            expected_branch=integration_branch,
        )
    primary_root = status.primary_worktree.path
    prune_git_worktrees(primary_root)
    worktrees = list_git_worktrees(primary_root)
    resolved_target = (
        Path(target_path).resolve()
        if target_path is not None
        else build_default_integration_worktree_path(primary_root, integration_branch).resolve()
    )
    existing_worktree = _find_branch_worktree(worktrees, worktree_branch)
    if existing_worktree is not None:
        if target_path is not None and not _same_path(existing_worktree.path, resolved_target):
            message = (
                'Integration branch {0} is already checked out at {1}; refusing conflicting target {2}.'
            ).format(
                worktree_branch,
                existing_worktree.path.as_posix(),
                resolved_target.as_posix(),
            )
            raise RuntimeError(message)
        final_status = _evaluate_final_status(
            primary_root,
            current_root=current_root,
            expected_branch=integration_branch,
            repair_primary=repair_primary,
        )
        _repair_integration_branch_upstream(
            primary_root,
            branch_name=worktree_branch,
            expected_branch=integration_branch,
        )
        return IntegrationWorktreeBootstrapResult(
            integration_branch=integration_branch,
            worktree_branch=worktree_branch,
            worktree_path=existing_worktree.path.resolve(),
            created=False,
            reused_existing=True,
            primary_status=final_status,
        )
    _assert_integration_worktree_target_available(worktrees, resolved_target)
    command = _build_integration_worktree_add_command(
        primary_root,
        branch_name=worktree_branch,
        target_path=resolved_target,
        integration_branch=integration_branch,
    )
    result = run_command(
        command,
        cwd=primary_root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'git worktree add failed: {0}'.format(detail or 'unknown error')
        raise RuntimeError(message)
    _repair_integration_branch_upstream(
        primary_root,
        branch_name=worktree_branch,
        expected_branch=integration_branch,
    )
    final_status = _evaluate_final_status(
        primary_root,
        current_root=current_root,
        expected_branch=integration_branch,
        repair_primary=repair_primary,
    )
    return IntegrationWorktreeBootstrapResult(
        integration_branch=integration_branch,
        worktree_branch=worktree_branch,
        worktree_path=resolved_target,
        created=True,
        reused_existing=False,
        primary_status=final_status,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _evaluate_final_status(
    root: Path,
    *,
    current_root: Optional[Path],
    expected_branch: str,
    repair_primary: bool,
) -> PrimaryWorktreeStatus:
    """Return the final primary-worktree status for one bootstrap cycle.

    Args:
        root (Path): Repository root.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        expected_branch (str): Expected primary integration branch.
        repair_primary (bool): Whether to repair the primary checkout before evaluating status.

    Returns:
        PrimaryWorktreeStatus: Final primary-worktree status for the bootstrap cycle.
    """
    if repair_primary:
        return repair_primary_worktree_branch(
            root,
            current_root=current_root,
            expected_branch=expected_branch,
        )
    return evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_branch,
    )


def _build_integration_worktree_add_command(
    root: Path,
    *,
    branch_name: str,
    target_path: Path,
    integration_branch: str,
) -> list:
    """Return one ``git worktree add`` command for an integration branch.

    Args:
        root (Path): Repository root.
        branch_name (str): Local-only integration worktree branch name.
        target_path (Path): Target filesystem path for the linked worktree.
        integration_branch (str): Canonical integration branch used as the worktree base.

    Returns:
        list: Git command arguments used to create or reuse the worktree branch.
    """
    local_branch_ref = 'refs/heads/{0}'.format(branch_name)
    if git_ref_exists(root, local_branch_ref):
        return ['git', 'worktree', 'add', str(target_path), branch_name]
    start_ref = _resolve_integration_worktree_start_ref(
        root,
        integration_branch=integration_branch,
    )
    return ['git', 'worktree', 'add', '--no-track', '-b', branch_name, str(target_path), start_ref]


def _resolve_integration_worktree_start_ref(root: Path, *, integration_branch: str) -> str:
    """Return the start ref used for new integration-worktree branches.

    Args:
        root (Path): Repository root.
        integration_branch (str): Canonical integration branch to resolve.

    Returns:
        str: Authoritative ref used to create a new integration worktree branch.

    Raises:
        RuntimeError: If the authoritative integration ref cannot be resolved.
    """
    try:
        return resolve_authoritative_integration_ref(root, branch_name=integration_branch)
    except RuntimeError as exc:
        message = 'Unable to resolve integration worktree base ref for {0}: {1}'.format(
            integration_branch,
            exc,
        )
        raise RuntimeError(message) from exc


def _find_branch_worktree(
    worktrees: Tuple[WorktreeInfo, ...],
    branch_name: str,
) -> Optional[WorktreeInfo]:
    """Return the active worktree row for one branch, if present.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Active git worktree rows.
        branch_name (str): Branch name to locate.

    Returns:
        Optional[WorktreeInfo]: Matching worktree row when the branch is already checked out.
    """
    for worktree in worktrees:
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree
    return None


def _repair_integration_branch_upstream(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
) -> None:
    """Clear accidental integration-branch upstreams from the integration worktree branch.

    Args:
        root (Path): Repository root.
        branch_name (str): Local-only integration worktree branch name.
        expected_branch (str): Canonical integration branch that must not remain as upstream.

    Raises:
        RuntimeError: If Git cannot clear a conflicting upstream configuration.
    """
    upstream = _resolve_branch_upstream(root, branch_name=branch_name)
    if not _upstream_targets_integration_branch(upstream, expected_branch=expected_branch):
        return
    result = run_command(
        ['git', 'branch', '--unset-upstream', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to clear integration branch upstream for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)


def _resolve_branch_upstream(root: Path, *, branch_name: str) -> str:
    """Return the configured upstream for one branch, if present.

    Args:
        root (Path): Repository root.
        branch_name (str): Branch name whose upstream should be inspected.

    Returns:
        str: Upstream short ref, or an empty string when none is configured.

    Raises:
        RuntimeError: If Git cannot inspect the branch upstream.
    """
    result = run_command(
        [
            'git',
            'for-each-ref',
            '--format=%(upstream:short)',
            'refs/heads/{0}'.format(branch_name),
        ],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Unable to inspect upstream for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _upstream_targets_integration_branch(upstream: str, *, expected_branch: str) -> bool:
    """Return whether one upstream points at the integration branch.

    Args:
        upstream (str): Configured upstream short ref.
        expected_branch (str): Canonical integration branch name.

    Returns:
        bool: True when the upstream resolves to the integration branch.
    """
    token = str(upstream or '').strip()
    if not token:
        return False
    if token == expected_branch:
        return True
    return token.endswith('/{0}'.format(expected_branch))


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First candidate path.
        right (Path): Second candidate path.

    Returns:
        bool: True when both paths resolve to the same filesystem location.
    """
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def _assert_integration_worktree_target_available(
    worktrees: Tuple[WorktreeInfo, ...],
    target_path: Path,
) -> None:
    """Reject conflicting integration-worktree paths.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Active git worktree rows.
        target_path (Path): Candidate filesystem path for the integration worktree.

    Raises:
        RuntimeError: If the target path is already used or is a non-empty directory.
    """
    for worktree in worktrees:
        if worktree.is_prunable:
            continue
        if _same_path(worktree.path, target_path):
            message = 'Target worktree path is already in use: {0}.'.format(target_path.as_posix())
            raise RuntimeError(message)
    if not target_path.exists():
        return
    if target_path.is_dir() and not any(target_path.iterdir()):
        return
    message = 'Target worktree path already exists and is not empty: {0}.'.format(
        target_path.as_posix()
    )
    raise RuntimeError(message)
