"""Low-level git plumbing for task-branch integration flows.

Responsibility: Hold reusable git mutations and proof-lane checks for landing and submit export.
Usage: Import from task_branch_integration wrappers or focused unit tests.
Boundary: Mutates git refs and worktree state only through injected git/process callables.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name

# ============================================================================
# Types and Constants
# ============================================================================

_DISABLED_HOOKS_DIRNAME = 'no-hooks'
_GITDIR_FILE_PREFIX = 'gitdir:'
_RunGit = Callable[..., subprocess.CompletedProcess]
_RunCommand = Callable[..., subprocess.CompletedProcess]
_GitRefExists = Callable[[Path, str], bool]
_GitIsDirty = Callable[[Path], Optional[bool]]
_IsAncestor = Callable[..., bool]
_RevParse = Callable[..., Optional[str]]

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'abort_cherry_pick',
    'assert_clean_checkout',
    'assert_push_remote_exists',
    'assert_source_branch_exists',
    'cherry_pick_commits',
    'disabled_hooks_path',
    'fast_forward_primary',
    'is_ancestor',
    'materialize_branch_from_ref',
    'merge_base',
    'promote_release_branch',
    'push_branch_ref',
    'push_updated_refs',
    'reset_integration_worktree',
    'resolve_git_dir',
    'rev_parse',
    'run_git',
    'source_replay_commits',
]

# ============================================================================
# Helper API
# ============================================================================


def assert_push_remote_exists(root: Path, *, remote_name: str, run_git_fn: _RunGit) -> None:
    """Fail early when push was requested but the target remote is unavailable.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name that must exist before push.
        run_git_fn (_RunGit): Git runner used to inspect the remote.

    Raises:
        RuntimeError: If the requested remote cannot be resolved.
    """
    result = run_git_fn(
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


def assert_source_branch_exists(
    root: Path,
    branch_name: str,
    *,
    git_ref_exists_fn: _GitRefExists,
) -> None:
    """Require the task branch to exist locally before replay begins.

    Args:
        root (Path): Repository root.
        branch_name (str): Canonical local task branch name.
        git_ref_exists_fn (_GitRefExists): Ref existence probe used for validation.

    Raises:
        RuntimeError: If the task branch is missing locally.
    """
    if git_ref_exists_fn(root, 'refs/heads/{0}'.format(branch_name)):
        return
    message = 'Task branch does not exist locally: {0}'.format(branch_name)
    raise RuntimeError(message)


def assert_clean_checkout(root: Path, *, label: str, git_is_dirty_fn: _GitIsDirty) -> None:
    """Fail when a checkout is dirty or its dirty state cannot be determined.

    Args:
        root (Path): Checkout root to inspect.
        label (str): Human-readable label used in diagnostics.
        git_is_dirty_fn (_GitIsDirty): Dirty-state probe used for validation.

    Raises:
        RuntimeError: If the checkout is dirty or its dirty state cannot be resolved.
    """
    dirty = git_is_dirty_fn(root)
    if dirty is None:
        message = 'Unable to determine whether {0} is dirty: {1}'.format(label, root)
        raise RuntimeError(message)
    if dirty:
        message = '{0} must be clean before local branch integration can run.'.format(label)
        raise RuntimeError(message)


def reset_integration_worktree(
    root: Path,
    *,
    authoritative_ref: str,
    run_git_fn: _RunGit,
) -> None:
    """Reset the dedicated integration branch to the authoritative integration ref.

    Args:
        root (Path): Integration worktree root.
        authoritative_ref (str): Authoritative integration ref used as the hard-reset target.
        run_git_fn (_RunGit): Git runner used for the reset.

    Raises:
        RuntimeError: If Git cannot reset the integration worktree to the authoritative ref.
    """
    result = run_git_fn(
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


def merge_base(
    root: Path,
    *,
    authoritative_ref: str,
    source_branch: str,
    run_git_fn: _RunGit,
) -> str:
    """Return the merge-base between the integration ref and the source task branch.

    Args:
        root (Path): Repository root.
        authoritative_ref (str): Authoritative integration ref.
        source_branch (str): Canonical local task branch name.
        run_git_fn (_RunGit): Git runner used for merge-base resolution.

    Returns:
        str: Merge-base SHA between the integration ref and source branch.

    Raises:
        RuntimeError: If Git cannot resolve a non-empty merge-base.
    """
    result = run_git_fn(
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


def source_replay_commits(
    root: Path,
    *,
    base_ref: str,
    primary_ref: str,
    head_ref: str,
    run_git_fn: _RunGit,
) -> Tuple[str, ...]:
    """Return the linear commit list that must be replayed into the integration worktree.

    Args:
        root (Path): Repository root.
        base_ref (str): Merge-base used as the replay boundary.
        primary_ref (str): Authoritative integration ref used for patch-equivalence inspection.
        head_ref (str): Task branch head ref used as the replay source.
        run_git_fn (_RunGit): Git runner used to inspect branch history.

    Returns:
        Tuple[str, ...]: Linear commit SHAs that must be replayed in order.

    Raises:
        RuntimeError: If the task branch contains merge commits or Git cannot list commits.
    """
    merge_result = run_git_fn(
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
    result = run_git_fn(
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
    if not commits:
        return ()
    already_landed = _patch_equivalent_commits(
        root,
        primary_ref=primary_ref,
        head_ref=head_ref,
        run_git_fn=run_git_fn,
    )
    return tuple(commit for commit in commits if commit not in already_landed)


def cherry_pick_commits(
    root: Path,
    commits: Sequence[str],
    *,
    run_git_fn: _RunGit,
) -> None:
    """Replay one linear commit range into the integration worktree.

    Args:
        root (Path): Integration worktree root.
        commits (Sequence[str]): Linear commit SHAs to replay.
        run_git_fn (_RunGit): Git runner used for cherry-pick and abort flows.

    Raises:
        RuntimeError: If Git cannot replay the commit sequence cleanly.
    """
    command = ['cherry-pick', *list(commits)]
    result = run_git_fn(root, command, capture_output=True, disable_hooks=True)
    if result.returncode == 0:
        return
    abort_cherry_pick(root, run_git_fn=run_git_fn)
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to replay task commits in the dedicated integration worktree: {0}'.format(
        detail or 'unknown cherry-pick error',
    )
    raise RuntimeError(message)


def _patch_equivalent_commits(
    root: Path,
    *,
    primary_ref: str,
    head_ref: str,
    run_git_fn: _RunGit,
) -> Tuple[str, ...]:
    """Return branch commits whose patches already exist in the primary ref."""
    result = run_git_fn(
        root,
        ['cherry', primary_ref, head_ref],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to inspect patch-equivalent commits for {0}: {1}'.format(
            head_ref,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    commits = []
    for raw_line in str(result.stdout or '').splitlines():
        line = raw_line.strip()
        if not line.startswith('- '):
            continue
        remainder = line[2:].strip()
        commit, _, _ = remainder.partition(' ')
        if commit:
            commits.append(commit)
    return tuple(commits)


def abort_cherry_pick(root: Path, *, run_git_fn: _RunGit) -> None:
    """Best-effort cleanup for failed cherry-pick attempts.

    Args:
        root (Path): Integration worktree root.
        run_git_fn (_RunGit): Git runner used for the abort operation.
    """
    run_git_fn(root, ['cherry-pick', '--abort'], capture_output=True, disable_hooks=True)


def fast_forward_primary(
    root: Path,
    *,
    integration_worktree_branch: str,
    run_git_fn: _RunGit,
) -> None:
    """Fast-forward the primary integration branch from the integration worktree result.

    Args:
        root (Path): Primary checkout root.
        integration_worktree_branch (str): Local-only integration worktree branch to merge.
        run_git_fn (_RunGit): Git runner used for the fast-forward merge.

    Raises:
        RuntimeError: If the primary integration branch cannot be fast-forwarded.
    """
    result = run_git_fn(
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


def promote_release_branch(
    root: Path,
    *,
    integration_branch: str,
    run_git_fn: _RunGit,
    git_ref_exists_fn: _GitRefExists,
    is_ancestor_fn: _IsAncestor,
    release_branches: Optional[Sequence[str]] = None,
) -> str:
    """Fast-forward the canonical release branch from the integrated primary branch.

    Args:
        root (Path): Primary checkout root.
        integration_branch (str): Canonical integration branch that has already been integrated.
        run_git_fn (_RunGit): Git runner used for release-branch mutation.
        git_ref_exists_fn (_GitRefExists): Ref existence probe used for validation.
        is_ancestor_fn (_IsAncestor): Ref ancestry predicate used for fast-forward safety.
        release_branches (Optional[Sequence[str]]): Optional release-branch override sequence.

    Returns:
        str: Promoted release branch name.

    Raises:
        RuntimeError: If the release branch is missing, diverged, or cannot be updated.
    """
    release_branch = _release_branch_name(release_branches=release_branches)
    if not git_ref_exists_fn(root, 'refs/heads/{0}'.format(release_branch)):
        message = 'Release branch is missing locally: {0}'.format(release_branch)
        raise RuntimeError(message)
    if not is_ancestor_fn(root, older=release_branch, newer=integration_branch):
        message = 'Release branch {0} is not an ancestor of {1}; fast-forward blocked.'.format(
            release_branch,
            integration_branch,
        )
        raise RuntimeError(message)
    result = run_git_fn(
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


def materialize_branch_from_ref(
    root: Path,
    *,
    branch_name: str,
    start_ref: str,
    run_git_fn: _RunGit,
    rev_parse_fn: _RevParse,
) -> str:
    """Create or refresh one local branch from a tracked proof ref and return its commit SHA.

    Args:
        root (Path): Repository root.
        branch_name (str): Local branch name to create or refresh.
        start_ref (str): Proof ref used as the branch start point.
        run_git_fn (_RunGit): Git runner used for branch mutation.
        rev_parse_fn (_RevParse): Ref resolver used to obtain the exported commit SHA.

    Returns:
        str: Commit SHA resolved for the refreshed branch.

    Raises:
        RuntimeError: If the local branch cannot be updated or its SHA cannot be resolved.
    """
    result = run_git_fn(
        root,
        ['branch', '-f', branch_name, start_ref],
        capture_output=True,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to materialize local branch {0} from {1}: {2}'.format(
            branch_name,
            start_ref,
            detail or 'unknown branch update error',
        )
        raise RuntimeError(message)
    branch_sha = rev_parse_fn(root, branch_name)
    if not branch_sha:
        message = 'Failed to resolve exported commit for local branch {0}.'.format(branch_name)
        raise RuntimeError(message)
    return branch_sha


def _release_branch_name(*, release_branches: Optional[Sequence[str]] = None) -> str:
    """Return the canonical release branch for local promotion.

    Args:
        release_branches (Optional[Sequence[str]]): Optional release-branch override sequence.

    Returns:
        str: Canonical release branch name used for local promotion.

    Raises:
        RuntimeError: If the branch-promotion policy does not resolve a release branch.
    """
    branches = tuple(release_branches or BRANCH_PROMOTION_RELEASE_BRANCHES)
    if not branches:
        raise RuntimeError('Branch promotion policy must declare at least one release branch.')
    token = normalize_branch_name(branches[0]).strip()
    if not token:
        raise RuntimeError('First release branch token resolved to empty.')
    return token


def push_branch_ref(
    root: Path,
    *,
    remote_name: str,
    local_branch: str,
    remote_branch: str,
    run_git_fn: _RunGit,
) -> None:
    """Push one local branch to one remote branch using force-with-lease semantics.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name used for push.
        local_branch (str): Local branch name to push.
        remote_branch (str): Remote branch name to update.
        run_git_fn (_RunGit): Git runner used for the push command.

    Raises:
        RuntimeError: If the submit branch cannot be pushed to the remote.
    """
    command = [
        'push',
        '--force-with-lease',
        remote_name,
        'refs/heads/{0}:refs/heads/{1}'.format(local_branch, remote_branch),
    ]
    result = run_git_fn(root, command, capture_output=True)
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to push submit branch {0} via {1}: {2}'.format(
            remote_branch,
            remote_name,
            detail or 'unknown push error',
        )
        raise RuntimeError(message)


def push_updated_refs(
    root: Path,
    *,
    remote_name: str,
    refs: Sequence[str],
    run_git_fn: _RunGit,
) -> None:
    """Push updated local refs after successful local integration.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name used for push.
        refs (Sequence[str]): Local refs that must be pushed.
        run_git_fn (_RunGit): Git runner used for the push command.

    Raises:
        RuntimeError: If Git cannot push the requested refs.
    """
    command = ['push', remote_name, *_unique_refs(refs)]
    result = run_git_fn(root, command, capture_output=True)
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to push updated refs via {0}: {1}'.format(
            remote_name,
            detail or 'unknown push error',
        )
        raise RuntimeError(message)


def _unique_refs(refs: Sequence[str]) -> list:
    """Return refs in stable order with duplicates removed.

    Args:
        refs (Sequence[str]): Candidate ref names in input order.

    Returns:
        list: Stable ordered ref names with empty values and duplicates removed.
    """
    seen = set()
    ordered = []
    for raw in refs:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered


def rev_parse(root: Path, ref: str, *, run_git_fn: _RunGit) -> Optional[str]:
    """Resolve one ref to its SHA when available.

    Args:
        root (Path): Repository root.
        ref (str): Git ref to resolve.
        run_git_fn (_RunGit): Git runner used for ref resolution.

    Returns:
        Optional[str]: Resolved SHA when the ref exists; otherwise ``None``.
    """
    result = run_git_fn(
        root,
        ['rev-parse', ref],
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    token = str(result.stdout or '').strip()
    return token or None


def is_ancestor(root: Path, *, older: str, newer: str, run_git_fn: _RunGit) -> bool:
    """Return whether one ref is an ancestor of another.

    Args:
        root (Path): Repository root.
        older (str): Candidate ancestor ref.
        newer (str): Candidate descendant ref.
        run_git_fn (_RunGit): Git runner used for merge-base ancestry checks.

    Returns:
        bool: True when ``older`` is an ancestor of ``newer``.

    Raises:
        RuntimeError: If Git cannot compare the two refs.
    """
    result = run_git_fn(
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


def resolve_git_dir(root: Path) -> Path:
    """Resolve the concrete git directory for a checkout or linked worktree.

    Args:
        root (Path): Checkout root whose ``.git`` entry should be resolved.

    Returns:
        Path: Concrete git directory for the checkout or linked worktree.

    Raises:
        RuntimeError: If git metadata is missing or malformed.
    """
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


def disabled_hooks_path(root: Path) -> Path:
    """Return the empty hooks directory used to isolate integration plumbing.

    Args:
        root (Path): Checkout root whose git metadata owns the hook-isolation directory.

    Returns:
        Path: Empty hooks directory used for integration plumbing commands.
    """
    hooks_path = (resolve_git_dir(root) / _DISABLED_HOOKS_DIRNAME).resolve()
    hooks_path.mkdir(parents=True, exist_ok=True)
    return hooks_path


def run_git(
    root: Path,
    args: Sequence[str],
    *,
    capture_output: bool,
    run_command_fn: _RunCommand,
    disable_hooks: bool = False,
) -> subprocess.CompletedProcess:
    """Run one git command inside the repository checkout.

    Args:
        root (Path): Checkout root used as the git working directory.
        args (Sequence[str]): Git arguments excluding the ``git`` executable itself.
        capture_output (bool): Whether command stdout/stderr should be captured.
        run_command_fn (_RunCommand): Process runner used to execute git.
        disable_hooks (bool): Whether to run git with an isolated empty hooks directory.

    Returns:
        subprocess.CompletedProcess: Command result returned by ``run_command``.
    """
    command = ['git']
    if disable_hooks:
        command.extend(['-c', 'core.hooksPath={0}'.format(disabled_hooks_path(root).as_posix())])
    command.extend(list(args))
    return run_command_fn(
        command,
        cwd=root,
        capture_output=capture_output,
        encoding='utf-8',
        errors='replace',
    )
