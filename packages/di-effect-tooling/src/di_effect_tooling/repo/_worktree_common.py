"""Shared worktree bootstrap helpers.

Responsibility: Centralize common linked-worktree path and branch-upstream checks.
Usage: Import from task/integration worktree helpers.
Boundary: Pure git/path helpers only; no worktree creation logic.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Callable
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo._branch_naming_common import branch_name_slug

if TYPE_CHECKING:
    from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'assert_worktree_target_available',
    'build_default_worktree_path',
    'clear_branch_upstream_if_matches',
    'same_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

RunCommand = Callable[..., object]
ResolveUpstream = Callable[..., str]

# ============================================================================
# Public API
# ============================================================================


def same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First candidate path.
        right (Path): Second candidate path.

    Returns:
        bool: True when both paths resolve to the same filesystem location.
    """
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def build_default_worktree_path(primary_root: Path, branch_name: object) -> Path:
    """Return the canonical sibling path for one linked worktree branch.

    Args:
        primary_root (Path): Primary checkout root.
        branch_name (object): Canonical branch token assigned to the linked worktree.

    Returns:
        Path: Canonical sibling path for the linked worktree.
    """
    suffix = branch_name_slug(branch_name)
    return primary_root.parent / '{0}-{1}'.format(primary_root.name, suffix)


def assert_worktree_target_available(
    worktrees: Tuple['WorktreeInfo', ...],
    target_path: Path,
) -> None:
    """Reject conflicting linked-worktree target paths.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Active git worktree rows to compare against.
        target_path (Path): Candidate filesystem path for the linked worktree.

    Raises:
        RuntimeError: If the target path is already in use or is a non-empty directory.
    """
    for worktree in worktrees:
        if same_path(worktree.path, target_path):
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


def clear_branch_upstream_if_matches(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
    failure_label: str,
    resolve_upstream: Optional[ResolveUpstream] = None,
    command_runner: RunCommand = run_command,
) -> None:
    """Clear one branch upstream when it accidentally targets the integration branch.

    Args:
        root (Path): Repository root.
        branch_name (str): Branch whose upstream may need clearing.
        expected_branch (str): Integration branch that must not remain as the upstream.
        failure_label (str): Human-readable label used in failure diagnostics.
        resolve_upstream (Optional[ResolveUpstream]): Optional upstream resolver override for tests.
        command_runner (RunCommand): Command runner used to unset the upstream.

    Raises:
        RuntimeError: If Git cannot clear a conflicting upstream configuration.
    """
    if resolve_upstream is None:
        upstream = _resolve_branch_upstream(root, branch_name=branch_name)
    else:
        upstream = resolve_upstream(root, branch_name=branch_name)
    if not _upstream_targets_branch(upstream, expected_branch=expected_branch):
        return
    result = command_runner(
        ['git', 'branch', '--unset-upstream', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to clear {0} for {1}: {2}'.format(
            failure_label,
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)


# ============================================================================
# Private Helpers
# ============================================================================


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
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Unable to inspect upstream for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _upstream_targets_branch(upstream: str, *, expected_branch: str) -> bool:
    """Return whether one upstream points at the expected branch.

    Args:
        upstream (str): Configured upstream short ref.
        expected_branch (str): Branch name that should count as a conflicting upstream.

    Returns:
        bool: True when the upstream resolves to the expected branch.
    """
    token = str(upstream or '').strip()
    if not token:
        return False
    if token == expected_branch:
        return True
    return token.endswith('/{0}'.format(expected_branch))
