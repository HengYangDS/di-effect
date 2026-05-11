"""Task-branch promotion and ref helpers.

Responsibility: fast-forward local branches, materialize submit refs, and push updated refs.
Usage: import from task-branch workflows after replay succeeds.
Boundary: ref mutation only; replay and runtime concerns stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.git.commands.graph import git_is_ancestor
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.task_branch.support.runtime import GitRefExists
from di_effect_tooling.repo.task_branch.support.runtime import IsAncestor
from di_effect_tooling.repo.task_branch.support.runtime import RevParse
from di_effect_tooling.repo.task_branch.support.runtime import RunGit

# ============================================================================
# Public API
# ============================================================================


def fast_forward_primary(
    root: Path,
    *,
    integration_worktree_branch: str,
    run_git_fn: RunGit,
) -> None:
    """Fast-forward the primary integration branch from the integration worktree result."""
    result = run_git_fn(
        root,
        ['merge', '--ff-only', integration_worktree_branch],
        capture_output=True,
        disable_hooks=True,
    )
    require_command_ok(
        result,
        f'fast-forward the primary integration branch from {integration_worktree_branch}',
        default_detail='unknown merge error',
    )


def promote_release_branch(
    root: Path,
    *,
    integration_branch: str,
    run_git_fn: RunGit,
    git_ref_exists_fn: GitRefExists,
    is_ancestor_fn: IsAncestor,
    release_branches: Optional[Sequence[str]] = None,
) -> str:
    """Fast-forward the canonical release branch from the integrated primary branch."""
    release_branch = release_branch_name(release_branches=release_branches)
    if not git_ref_exists_fn(root, f'refs/heads/{release_branch}'):
        message = f'Release branch is missing locally: {release_branch}'
        raise RuntimeError(message)
    if not is_ancestor_fn(root, older=release_branch, newer=integration_branch):
        message = f'Release branch {release_branch} is not an ancestor of {integration_branch}; fast-forward blocked.'
        raise RuntimeError(message)
    result = run_git_fn(
        root,
        ['branch', '-f', release_branch, integration_branch],
        capture_output=True,
    )
    require_command_ok(
        result,
        f'fast-forward release branch {release_branch}',
    )
    return release_branch


def materialize_branch_from_ref(
    root: Path,
    *,
    branch_name: str,
    start_ref: str,
    run_git_fn: RunGit,
    rev_parse_fn: RevParse,
) -> str:
    """Create or refresh one local branch from a tracked proof ref and return its commit SHA."""
    result = run_git_fn(
        root,
        ['branch', '-f', branch_name, start_ref],
        capture_output=True,
    )
    require_command_ok(
        result,
        f'materialize local branch {branch_name} from {start_ref}',
        default_detail='unknown branch update error',
    )
    branch_sha = rev_parse_fn(root, branch_name)
    if branch_sha:
        return branch_sha
    message = f'Failed to resolve exported commit for local branch {branch_name}.'
    raise RuntimeError(message)


def release_branch_name(*, release_branches: Optional[Sequence[str]] = None) -> str:
    """Return the canonical release branch for local promotion."""
    branches = tuple(release_branches or BRANCH_PROMOTION_RELEASE_BRANCHES)
    if not branches:
        raise RuntimeError('Branch promotion policy must declare at least one release branch.')
    token = normalize_branch_name(branches[0]).strip()
    if token:
        return token
    raise RuntimeError('First release branch token resolved to empty.')


def push_branch_ref(
    root: Path,
    *,
    remote_name: str,
    local_branch: str,
    remote_branch: str,
    run_git_fn: RunGit,
) -> None:
    """Push one local branch to one remote branch using force-with-lease semantics."""
    command = [
        'push',
        '--force-with-lease',
        remote_name,
        f'refs/heads/{local_branch}:refs/heads/{remote_branch}',
    ]
    result = run_git_fn(root, command, capture_output=True)
    require_command_ok(
        result,
        f'push submit branch {remote_branch} via {remote_name}',
        default_detail='unknown push error',
    )


def push_updated_refs(
    root: Path,
    *,
    remote_name: str,
    refs: Sequence[str],
    run_git_fn: RunGit,
) -> None:
    """Push updated local refs after successful local integration."""
    command = ['push', remote_name, *_unique_refs(refs)]
    result = run_git_fn(root, command, capture_output=True)
    require_command_ok(
        result,
        f'push updated refs via {remote_name}',
        default_detail='unknown push error',
    )


def rev_parse(root: Path, ref: str, *, run_git_fn: RunGit) -> Optional[str]:
    """Resolve one ref to its SHA when available."""
    result = run_git_fn(
        root,
        ['rev-parse', ref],
        capture_output=True,
    )
    if not command_ok(result):
        return None
    token = command_stdout(result).strip()
    return token or None


def is_ancestor(root: Path, *, older: str, newer: str, run_git_fn: RunGit) -> bool:
    """Return whether one ref is an ancestor of another."""
    return git_is_ancestor(
        root,
        older=older,
        newer=newer,
        run_git_fn=run_git_fn,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _unique_refs(refs: Sequence[str]) -> List[str]:
    seen = set()
    ordered = []
    for raw in refs:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered
