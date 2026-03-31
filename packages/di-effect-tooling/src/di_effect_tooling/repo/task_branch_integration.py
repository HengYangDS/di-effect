"""Local-first task-branch integration helpers.

Responsibility: Replay finished task branches through a dedicated integration worktree while the primary checkout stays on the integration branch.
Usage: Import from local Git scripts that coordinate `task/* -> dev -> master` promotion.
Boundary: May mutate git refs and worktrees only inside the dedicated integration checkout and the primary integration/release branches.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion_policy import normalize_branch_name
from di_effect_tooling.repo.integration_branch import resolve_authoritative_integration_ref
from di_effect_tooling.repo.integration_worktree import ensure_integration_worktree
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import primary_integration_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TaskBranchIntegrationResult',
    'integrate_task_branch',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DISABLED_HOOKS_DIRNAME = 'no-hooks'
_GITDIR_FILE_PREFIX = 'gitdir:'

# ============================================================================
# Public API
# ============================================================================


class TaskBranchIntegrationResult(NamedTuple):
    """Structured outcome for one local task-branch integration cycle."""

    source_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    replayed_commits: Tuple[str, ...]
    promoted_release_branch: Optional[str]
    pushed_refs: Tuple[str, ...]
    primary_status: PrimaryWorktreeStatus


def integrate_task_branch(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    promote_release: bool = False,
    push: bool = False,
    remote_name: str = 'origin',
) -> TaskBranchIntegrationResult:
    """Replay one task branch through the dedicated integration worktree."""
    task_branch = normalize_task_branch_name(source_branch)
    integration_branch = normalize_branch_name(expected_primary_branch).strip()
    if not integration_branch:
        integration_branch = primary_integration_branch()
    if push:
        _assert_push_remote_exists(root, remote_name=remote_name)
    bootstrap = ensure_integration_worktree(
        root,
        current_root=current_root,
        target_path=target_path,
        expected_primary_branch=integration_branch,
        repair_primary=True,
    )
    primary_root = bootstrap.primary_status.primary_worktree.path
    integration_root = bootstrap.worktree_path
    _assert_source_branch_exists(primary_root, task_branch)
    _assert_clean_checkout(primary_root, label='Primary checkout on {0}'.format(integration_branch))
    _assert_clean_checkout(integration_root, label='Dedicated integration worktree')
    authoritative_ref = resolve_authoritative_integration_ref(
        primary_root,
        branch_name=integration_branch,
        remote_name=remote_name,
    )
    _reset_integration_worktree(integration_root, authoritative_ref=authoritative_ref)
    merge_base = _merge_base(
        primary_root, authoritative_ref=authoritative_ref, source_branch=task_branch
    )
    replayed_commits = _source_replay_commits(
        primary_root,
        base_ref=merge_base,
        head_ref=task_branch,
    )
    if replayed_commits:
        _cherry_pick_commits(integration_root, replayed_commits)
    _fast_forward_primary(primary_root, integration_worktree_branch=bootstrap.worktree_branch)
    promoted_release_branch = None
    if promote_release:
        promoted_release_branch = _promote_release_branch(
            primary_root,
            integration_branch=integration_branch,
        )
    pushed_refs = ()
    if push:
        refs = [integration_branch]
        if promoted_release_branch:
            refs.append(promoted_release_branch)
        _push_updated_refs(primary_root, remote_name=remote_name, refs=refs)
        pushed_refs = tuple(refs)
    final_status = evaluate_primary_worktree_branch(
        primary_root,
        current_root=current_root,
        expected_branch=integration_branch,
    )
    return TaskBranchIntegrationResult(
        source_branch=task_branch,
        integration_branch=integration_branch,
        integration_worktree_branch=bootstrap.worktree_branch,
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=tuple(replayed_commits),
        promoted_release_branch=promoted_release_branch,
        pushed_refs=pushed_refs,
        primary_status=final_status,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _assert_push_remote_exists(root: Path, *, remote_name: str) -> None:
    """Fail early when push was requested but the target remote is unavailable."""
    result = _run_git(
        root,
        ['remote', 'get-url', remote_name],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Push requested, but remote {0} is unavailable: {1}'.format(
            remote_name,
            detail or 'missing remote',
        )
        raise RuntimeError(message)


def _assert_source_branch_exists(root: Path, branch_name: str) -> None:
    """Require the task branch to exist locally before replay begins."""
    if git_ref_exists(root, 'refs/heads/{0}'.format(branch_name)):
        return
    message = 'Task branch does not exist locally: {0}'.format(branch_name)
    raise RuntimeError(message)


def _assert_clean_checkout(root: Path, *, label: str) -> None:
    """Fail when a checkout is dirty or its dirty state cannot be determined."""
    dirty = git_is_dirty(root)
    if dirty is None:
        message = 'Unable to determine whether {0} is dirty: {1}'.format(label, root)
        raise RuntimeError(message)
    if dirty:
        message = '{0} must be clean before local branch integration can run.'.format(label)
        raise RuntimeError(message)


def _reset_integration_worktree(root: Path, *, authoritative_ref: str) -> None:
    """Reset the dedicated integration branch to the authoritative integration ref."""
    result = _run_git(
        root,
        ['reset', '--hard', authoritative_ref],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to reset the dedicated integration worktree to {0}: {1}'.format(
            authoritative_ref,
            detail or 'unknown error',
        )
        raise RuntimeError(message)


def _merge_base(root: Path, *, authoritative_ref: str, source_branch: str) -> str:
    """Return the merge-base between the integration ref and the source task branch."""
    result = _run_git(
        root,
        ['merge-base', authoritative_ref, source_branch],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to resolve merge-base for {0} and {1}: {2}'.format(
            authoritative_ref,
            source_branch,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    merge_base = str(result.stdout or '').strip()
    if not merge_base:
        message = 'Merge-base resolution returned an empty ref for {0}.'.format(source_branch)
        raise RuntimeError(message)
    return merge_base


def _source_replay_commits(root: Path, *, base_ref: str, head_ref: str) -> Tuple[str, ...]:
    """Return the linear commit list that must be replayed into the integration worktree."""
    merge_result = _run_git(
        root,
        ['rev-list', '--merges', '{0}..{1}'.format(base_ref, head_ref)],
        capture_output=True,
    )
    if merge_result.returncode != 0:
        detail = str(merge_result.stderr or merge_result.stdout or '').strip()
        message = 'Failed to inspect merge commits for {0}: {1}'.format(
            head_ref,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    merge_commits = tuple(
        line.strip() for line in str(merge_result.stdout or '').splitlines() if line.strip()
    )
    if merge_commits:
        message = (
            'Task branch {0} contains merge commits after {1}; replay through the dedicated '
            'integration worktree supports linear task branches only.'
        ).format(
            head_ref,
            base_ref,
        )
        raise RuntimeError(message)
    result = _run_git(
        root,
        ['rev-list', '--reverse', '{0}..{1}'.format(base_ref, head_ref)],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to list replay commits for {0}: {1}'.format(
            head_ref,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    commits = [line.strip() for line in str(result.stdout or '').splitlines() if line.strip()]
    return tuple(commits)


def _cherry_pick_commits(root: Path, commits: Sequence[str]) -> None:
    """Replay one linear commit range into the integration worktree."""
    command = ['cherry-pick', *list(commits)]
    result = _run_git(root, command, capture_output=True, disable_hooks=True)
    if result.returncode == 0:
        return
    _abort_cherry_pick(root)
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to replay task commits in the dedicated integration worktree: {0}'.format(
        detail or 'unknown cherry-pick error',
    )
    raise RuntimeError(message)


def _abort_cherry_pick(root: Path) -> None:
    """Best-effort cleanup for failed cherry-pick attempts."""
    _run_git(root, ['cherry-pick', '--abort'], capture_output=True, disable_hooks=True)


def _fast_forward_primary(root: Path, *, integration_worktree_branch: str) -> None:
    """Fast-forward the primary integration branch from the integration worktree result."""
    result = _run_git(
        root,
        ['merge', '--ff-only', integration_worktree_branch],
        capture_output=True,
        disable_hooks=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to fast-forward the primary integration branch from {0}: {1}'.format(
            integration_worktree_branch,
            detail or 'unknown merge error',
        )
        raise RuntimeError(message)


def _promote_release_branch(root: Path, *, integration_branch: str) -> str:
    """Fast-forward the canonical release branch from the integrated primary branch."""
    release_branch = _release_branch_name()
    if not git_ref_exists(root, 'refs/heads/{0}'.format(release_branch)):
        message = 'Release branch is missing locally: {0}'.format(release_branch)
        raise RuntimeError(message)
    if not _is_ancestor(root, older=release_branch, newer=integration_branch):
        message = 'Release branch {0} is not an ancestor of {1}; fast-forward blocked.'.format(
            release_branch,
            integration_branch,
        )
        raise RuntimeError(message)
    result = _run_git(
        root,
        ['branch', '-f', release_branch, integration_branch],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to fast-forward release branch {0}: {1}'.format(
            release_branch,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return release_branch


def _release_branch_name() -> str:
    """Return the canonical release branch for local promotion."""
    if not BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise RuntimeError('Branch promotion policy must declare at least one release branch.')
    token = normalize_branch_name(BRANCH_PROMOTION_RELEASE_BRANCHES[0]).strip()
    if not token:
        raise RuntimeError('First release branch token resolved to empty.')
    return token


def _push_updated_refs(root: Path, *, remote_name: str, refs: Sequence[str]) -> None:
    """Push updated local refs after successful local integration."""
    command = ['push', remote_name, *_unique_refs(refs)]
    result = _run_git(root, command, capture_output=True)
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to push updated refs via {0}: {1}'.format(
            remote_name,
            detail or 'unknown push error',
        )
        raise RuntimeError(message)


def _unique_refs(refs: Sequence[str]) -> list:
    """Return refs in stable order with duplicates removed."""
    seen = set()
    ordered = []
    for raw in refs:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered


def _is_ancestor(root: Path, *, older: str, newer: str) -> bool:
    """Return whether one ref is an ancestor of another."""
    result = _run_git(
        root,
        ['merge-base', '--is-ancestor', older, newer],
        capture_output=True,
    )
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to compare refs {0} and {1}: {2}'.format(
        older,
        newer,
        detail or 'unknown merge-base error',
    )
    raise RuntimeError(message)


def _resolve_git_dir(root: Path) -> Path:
    """Resolve the concrete git directory for a checkout or linked worktree."""
    git_entry = root / '.git'
    if git_entry.is_dir():
        return git_entry.resolve()
    if git_entry.is_file():
        payload = git_entry.read_text(encoding='utf-8', errors='replace').strip()
        if not payload.lower().startswith(_GITDIR_FILE_PREFIX):
            message = 'Malformed .git file at {0}.'.format(git_entry)
            raise RuntimeError(message)
        raw_git_dir = payload[len(_GITDIR_FILE_PREFIX) :].strip()
        if not raw_git_dir:
            message = 'Malformed .git file at {0}.'.format(git_entry)
            raise RuntimeError(message)
        git_dir = Path(raw_git_dir)
        if not git_dir.is_absolute():
            git_dir = (git_entry.parent / git_dir).resolve()
        return git_dir.resolve()
    message = 'Git metadata is missing for checkout: {0}'.format(root)
    raise RuntimeError(message)


def _disabled_hooks_path(root: Path) -> Path:
    """Return the empty hooks directory used to isolate integration plumbing."""
    hooks_path = (_resolve_git_dir(root) / _DISABLED_HOOKS_DIRNAME).resolve()
    hooks_path.mkdir(parents=True, exist_ok=True)
    return hooks_path


def _run_git(
    root: Path,
    args: Sequence[str],
    *,
    capture_output: bool,
    disable_hooks: bool = False,
):
    """Run one git command inside the repository checkout."""
    command = ['git']
    if disable_hooks:
        command.extend(['-c', 'core.hooksPath={0}'.format(_disabled_hooks_path(root).as_posix())])
    command.extend(list(args))
    return run_command(
        command,
        cwd=root,
        capture_output=capture_output,
        encoding='utf-8',
        errors='replace',
    )
