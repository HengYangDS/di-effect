"""Local-first task-branch proof, landing, and submit-branch helpers.

Responsibility: Replay finished task branches through the proof lane while the primary checkout stays on the integration branch.
Usage: Import from local Git scripts that coordinate offline landing and online submit-branch export.
Boundary: May mutate git refs and worktrees only inside the dedicated integration checkout, the primary integration/release branches, and tracked submit refs.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.task_branch_integration_support as support
from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo._branch_naming_common import resolve_branch_role_suffix
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import (
    BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES,
)
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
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
    'TaskBranchSubmitResult',
    'TaskBranchIntegrationResult',
    'assert_primary_promotion_path_aligned',
    'export_submit_branch',
    'integrate_task_branch',
    'normalize_submit_branch_name',
]

# ============================================================================
# Public API
# ============================================================================


class TaskBranchIntegrationResult(NamedTuple):
    """Structured outcome for one local task-branch integration cycle.

    Attributes:
        source_branch (str): Canonical local task branch that was replayed.
        integration_branch (str): Canonical integration branch kept on the primary checkout.
        integration_worktree_branch (str): Local-only integration worktree branch used for proof.
        integration_worktree_path (Path): Filesystem path for the linked integration worktree.
        replayed_commits (Tuple[str, ...]): Linear commit list replayed into the proof lane.
        promoted_release_branch (Optional[str]): Release branch promoted after integration, if any.
        pushed_refs (Tuple[str, ...]): Refs pushed to the remote after local integration.
        primary_status (PrimaryWorktreeStatus): Final primary-worktree status after integration.
    """

    source_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    replayed_commits: Tuple[str, ...]
    promoted_release_branch: Optional[str]
    pushed_refs: Tuple[str, ...]
    primary_status: PrimaryWorktreeStatus


class TaskBranchSubmitResult(NamedTuple):
    """Structured outcome for one submit-branch export cycle.

    Attributes:
        source_branch (str): Canonical local task branch that was replayed.
        submit_branch (str): Local tracked submit branch materialized from the proof lane.
        remote_submit_branch (str): Remote submit branch name used for push or export.
        integration_branch (str): Canonical integration branch kept on the primary checkout.
        integration_worktree_branch (str): Local-only integration worktree branch used for proof.
        integration_worktree_path (Path): Filesystem path for the linked integration worktree.
        replayed_commits (Tuple[str, ...]): Linear commit list replayed into the proof lane.
        exported_commit (str): Commit SHA exported into the submit branch.
        pushed_refs (Tuple[str, ...]): Refs pushed to the remote after export.
        primary_status (PrimaryWorktreeStatus): Final primary-worktree status after export.
    """

    source_branch: str
    submit_branch: str
    remote_submit_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    replayed_commits: Tuple[str, ...]
    exported_commit: str
    pushed_refs: Tuple[str, ...]
    primary_status: PrimaryWorktreeStatus


def normalize_submit_branch_name(value: object, *, source_branch: object = None) -> str:
    """Normalize one submit branch token to ``submit/<slug>``.

    Args:
        value (object): Candidate submit branch token.
        source_branch (object): Optional task branch used to derive the submit suffix.

    Returns:
        str: Canonical submit branch name.

    Raises:
        ValueError: If the candidate branch token is empty or violates submit-branch rules.
    """
    review_prefix = BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
    token = normalize_branch_name(value).strip().strip('/')
    if token in BRANCH_PROMOTION_INTEGRATION_BRANCHES or token in BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise ValueError('Submit branch must not reuse protected integration or release branches.')
    if any(token.startswith(prefix) for prefix in BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES):
        raise ValueError('Submit branch must not reuse task/* or integration/* naming.')
    default_suffix = None
    if source_branch is not None:
        task_branch = normalize_task_branch_name(source_branch)
        default_suffix = task_branch.split('/', 1)[1]
    suffix = resolve_branch_role_suffix(
        value,
        prefix=review_prefix,
        default_value=default_suffix,
        empty_message='Submit branch name must be non-empty.',
        missing_suffix_message=f'Submit branch name must include a suffix after {review_prefix}.',
        invalid_pattern_message=f'Submit branches must use {review_prefix}* naming.',
    )
    return '{0}{1}'.format(review_prefix, suffix)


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
    """Replay one task branch through the dedicated integration worktree.

    Args:
        root (Path): Repository root.
        source_branch (object): Candidate local task branch to replay.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        target_path (Optional[Path]): Optional explicit integration worktree path override.
        expected_primary_branch (Optional[str]): Expected primary integration branch override.
        promote_release (bool): Whether to fast-forward the release branch after integration.
        push (bool): Whether to push updated refs after local integration.
        remote_name (str): Remote name used when pushing refs.

    Returns:
        TaskBranchIntegrationResult: Structured local integration outcome.
    """
    if push:
        _assert_push_remote_exists(root, remote_name=remote_name)
    prepared = _prepare_task_branch_replay(
        root,
        source_branch=source_branch,
        current_root=current_root,
        target_path=target_path,
        expected_primary_branch=expected_primary_branch,
        remote_name=remote_name,
    )
    _fast_forward_primary(
        prepared.primary_root,
        integration_worktree_branch=prepared.integration_worktree_branch,
    )
    aligned_submit_branch = _align_existing_submit_branch(
        prepared.primary_root,
        source_branch=prepared.source_branch,
        integration_branch=prepared.integration_branch,
    )
    promoted_release_branch = None
    if promote_release:
        promoted_release_branch = _promote_release_branch(
            prepared.primary_root,
            integration_branch=prepared.integration_branch,
        )
    pushed_refs: Tuple[str, ...] = ()
    if push:
        refs = [prepared.integration_branch]
        if aligned_submit_branch is not None:
            refs.append(aligned_submit_branch)
        if promoted_release_branch:
            refs.append(promoted_release_branch)
        _push_updated_refs(prepared.primary_root, remote_name=remote_name, refs=refs)
        pushed_refs = tuple(refs)
    final_status = evaluate_primary_worktree_branch(
        prepared.primary_root,
        current_root=current_root,
        expected_branch=prepared.integration_branch,
    )
    return TaskBranchIntegrationResult(
        source_branch=prepared.source_branch,
        integration_branch=prepared.integration_branch,
        integration_worktree_branch=prepared.integration_worktree_branch,
        integration_worktree_path=prepared.integration_worktree_path.resolve(),
        replayed_commits=prepared.replayed_commits,
        promoted_release_branch=promoted_release_branch,
        pushed_refs=pushed_refs,
        primary_status=final_status,
    )


def export_submit_branch(
    root: Path,
    *,
    source_branch: object,
    submit_branch: object = None,
    remote_submit_branch: object = None,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    push: bool = False,
    remote_name: str = 'origin',
) -> TaskBranchSubmitResult:
    """Replay one task branch locally and export one tracked ``submit/*`` branch.

    Args:
        root (Path): Repository root.
        source_branch (object): Candidate local task branch to replay.
        submit_branch (object): Optional local submit branch override.
        remote_submit_branch (object): Optional remote submit branch override.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        target_path (Optional[Path]): Optional explicit integration worktree path override.
        expected_primary_branch (Optional[str]): Expected primary integration branch override.
        push (bool): Whether to push the exported submit branch to the remote.
        remote_name (str): Remote name used when pushing refs.

    Returns:
        TaskBranchSubmitResult: Structured submit-branch export outcome.
    """
    if push:
        _assert_push_remote_exists(root, remote_name=remote_name)
    assert_primary_promotion_path_aligned(
        root,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    prepared = _prepare_task_branch_replay(
        root,
        source_branch=source_branch,
        current_root=current_root,
        target_path=target_path,
        expected_primary_branch=expected_primary_branch,
        remote_name=remote_name,
    )
    local_submit_branch = normalize_submit_branch_name(
        submit_branch,
        source_branch=prepared.source_branch,
    )
    remote_submit_branch_name = normalize_submit_branch_name(
        remote_submit_branch,
        source_branch=prepared.source_branch,
    )
    exported_commit = _materialize_branch_from_ref(
        prepared.primary_root,
        branch_name=local_submit_branch,
        start_ref=prepared.integration_branch,
    )
    _align_branch_to_ref(
        prepared.integration_worktree_path,
        start_ref=prepared.integration_branch,
    )
    pushed_refs: Tuple[str, ...] = ()
    if push:
        _push_branch_ref(
            prepared.primary_root,
            remote_name=remote_name,
            local_branch=local_submit_branch,
            remote_branch=remote_submit_branch_name,
        )
        pushed_refs = (remote_submit_branch_name,)
    final_status = evaluate_primary_worktree_branch(
        prepared.primary_root,
        current_root=current_root,
        expected_branch=prepared.integration_branch,
    )
    return TaskBranchSubmitResult(
        source_branch=prepared.source_branch,
        submit_branch=local_submit_branch,
        remote_submit_branch=remote_submit_branch_name,
        integration_branch=prepared.integration_branch,
        integration_worktree_branch=prepared.integration_worktree_branch,
        integration_worktree_path=prepared.integration_worktree_path.resolve(),
        replayed_commits=prepared.replayed_commits,
        exported_commit=exported_commit,
        pushed_refs=pushed_refs,
        primary_status=final_status,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _PreparedTaskBranchReplay(NamedTuple):
    """Prepared replay context shared by local landing and submit export.

    Attributes:
        source_branch (str): Canonical local task branch that was replayed.
        integration_branch (str): Canonical integration branch kept on the primary checkout.
        integration_worktree_branch (str): Local-only integration worktree branch used for proof.
        integration_worktree_path (Path): Filesystem path for the linked integration worktree.
        primary_root (Path): Primary checkout root that remains on the integration branch.
        replayed_commits (Tuple[str, ...]): Linear commit list replayed into the proof lane.
    """

    source_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    primary_root: Path
    replayed_commits: Tuple[str, ...]


def assert_primary_promotion_path_aligned(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> PrimaryWorktreeStatus:
    """Require the local promotion path to agree before export or closeout.

    The guarded baseline is limited to the primary promotion path:
    ``dev`` (or the configured primary integration branch), ``master``, and
    the local-only ``integration/<primary>`` worktree branch. ``submit/*`` is
    intentionally excluded because it represents an MR/export lane rather than
    a permanently aligned baseline ref.
    """
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    integration_branch = status.expected_branch
    integration_branch_suffix = resolve_branch_role_suffix(
        integration_branch,
        prefix='integration/',
        empty_message='Primary integration branch must be non-empty.',
        missing_suffix_message='Primary integration branch must include a suffix after integration/.',
        invalid_pattern_message='Primary integration worktree branch must use integration/* naming.',
    )
    integration_worktree_branch = 'integration/{0}'.format(integration_branch_suffix)
    release_branch = _release_branch_name()
    refs = (integration_branch, release_branch, integration_worktree_branch)
    resolved = {ref: _rev_parse(primary_root, ref) for ref in refs}
    missing = tuple(ref for ref, sha in resolved.items() if not sha)
    if missing:
        raise RuntimeError(
            'Primary promotion path is incomplete; missing refs: {0}'.format(', '.join(missing))
        )
    unique_shas = {sha for sha in resolved.values() if sha}
    if len(unique_shas) > 1:
        detail = ', '.join('{0}={1}'.format(ref, resolved[ref]) for ref in refs)
        raise RuntimeError(
            'Primary promotion path must be aligned before export or closeout: {0}'.format(detail)
        )
    return status


def _prepare_task_branch_replay(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path],
    target_path: Optional[Path],
    expected_primary_branch: Optional[str],
    remote_name: str,
) -> _PreparedTaskBranchReplay:
    """Replay one task branch into the dedicated integration worktree.

    Args:
        root (Path): Repository root.
        source_branch (object): Candidate local task branch to replay.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        target_path (Optional[Path]): Optional explicit integration worktree path override.
        expected_primary_branch (Optional[str]): Expected primary integration branch override.
        remote_name (str): Remote name used to resolve the authoritative integration ref.

    Returns:
        _PreparedTaskBranchReplay: Prepared replay context used by landing and submit export.
    """
    task_branch = normalize_task_branch_name(source_branch)
    integration_branch = normalize_branch_name(expected_primary_branch).strip()
    if not integration_branch:
        integration_branch = primary_integration_branch()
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
        primary_root,
        authoritative_ref=authoritative_ref,
        source_branch=task_branch,
    )
    replayed_commits = _source_replay_commits(
        primary_root,
        base_ref=merge_base,
        primary_ref=authoritative_ref,
        head_ref=task_branch,
    )
    if replayed_commits:
        _cherry_pick_commits(integration_root, replayed_commits)
    return _PreparedTaskBranchReplay(
        source_branch=task_branch,
        integration_branch=integration_branch,
        integration_worktree_branch=bootstrap.worktree_branch,
        integration_worktree_path=integration_root.resolve(),
        primary_root=primary_root,
        replayed_commits=tuple(replayed_commits),
    )


def _assert_push_remote_exists(root: Path, *, remote_name: str) -> None:
    """Delegate push-remote validation to support helpers.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name that must exist before push.
    """
    support._assert_push_remote_exists(root, remote_name=remote_name, run_git_fn=_run_git)


def _assert_source_branch_exists(root: Path, branch_name: str) -> None:
    """Delegate task-branch existence validation to support helpers.

    Args:
        root (Path): Repository root.
        branch_name (str): Canonical local task branch name.
    """
    support._assert_source_branch_exists(
        root,
        branch_name,
        git_ref_exists_fn=git_ref_exists,
    )


def _assert_clean_checkout(root: Path, *, label: str) -> None:
    """Delegate clean-checkout validation to support helpers.

    Args:
        root (Path): Checkout root to inspect.
        label (str): Human-readable label used in diagnostics.
    """
    support._assert_clean_checkout(root, label=label, git_is_dirty_fn=git_is_dirty)


def _reset_integration_worktree(root: Path, *, authoritative_ref: str) -> None:
    """Delegate integration reset to support helpers.

    Args:
        root (Path): Integration worktree root.
        authoritative_ref (str): Authoritative integration ref used as the reset target.
    """
    support._reset_integration_worktree(
        root,
        authoritative_ref=authoritative_ref,
        run_git_fn=_run_git,
    )


def _merge_base(root: Path, *, authoritative_ref: str, source_branch: str) -> str:
    """Delegate merge-base resolution to support helpers.

    Args:
        root (Path): Repository root.
        authoritative_ref (str): Authoritative integration ref.
        source_branch (str): Canonical local task branch name.

    Returns:
        str: Merge-base SHA between the integration ref and source branch.
    """
    return support._merge_base(
        root,
        authoritative_ref=authoritative_ref,
        source_branch=source_branch,
        run_git_fn=_run_git,
    )


def _source_replay_commits(
    root: Path,
    *,
    base_ref: str,
    primary_ref: str,
    head_ref: str,
) -> Tuple[str, ...]:
    """Delegate replay-commit discovery to support helpers.

    Args:
        root (Path): Repository root.
        base_ref (str): Merge-base used as the replay boundary.
        primary_ref (str): Authoritative integration ref used for patch-equivalence inspection.
        head_ref (str): Task branch head ref used as the replay source.

    Returns:
        Tuple[str, ...]: Linear commit SHAs that must be replayed in order.
    """
    return support._source_replay_commits(
        root,
        base_ref=base_ref,
        primary_ref=primary_ref,
        head_ref=head_ref,
        run_git_fn=_run_git,
    )


def _cherry_pick_commits(root: Path, commits: Sequence[str]) -> None:
    """Delegate commit replay to support helpers.

    Args:
        root (Path): Integration worktree root.
        commits (Sequence[str]): Linear commit SHAs to replay.
    """
    support._cherry_pick_commits(root, commits, run_git_fn=_run_git)


def _abort_cherry_pick(root: Path) -> None:
    """Delegate cherry-pick abort cleanup to support helpers.

    Args:
        root (Path): Integration worktree root.
    """
    support._abort_cherry_pick(root, run_git_fn=_run_git)


def _fast_forward_primary(root: Path, *, integration_worktree_branch: str) -> None:
    """Delegate primary fast-forward to support helpers.

    Args:
        root (Path): Primary checkout root.
        integration_worktree_branch (str): Local-only proof ref to merge.
    """
    support._fast_forward_primary(
        root,
        integration_worktree_branch=integration_worktree_branch,
        run_git_fn=_run_git,
    )


def _promote_release_branch(root: Path, *, integration_branch: str) -> str:
    """Delegate release-branch promotion to support helpers.

    Args:
        root (Path): Primary checkout root.
        integration_branch (str): Canonical integration branch already updated locally.

    Returns:
        str: Promoted release branch name.
    """
    return support._promote_release_branch(
        root,
        integration_branch=integration_branch,
        run_git_fn=_run_git,
        git_ref_exists_fn=git_ref_exists,
        is_ancestor_fn=_is_ancestor,
        release_branches=BRANCH_PROMOTION_RELEASE_BRANCHES,
    )


def _materialize_branch_from_ref(root: Path, *, branch_name: str, start_ref: str) -> str:
    """Delegate submit-branch materialization to support helpers.

    Args:
        root (Path): Repository root.
        branch_name (str): Local branch name to create or refresh.
        start_ref (str): Proof ref used as the branch start point.

    Returns:
        str: Commit SHA resolved for the refreshed branch.
    """
    return support._materialize_branch_from_ref(
        root,
        branch_name=branch_name,
        start_ref=start_ref,
        run_git_fn=_run_git,
        rev_parse_fn=_rev_parse,
    )


def _align_branch_to_ref(root: Path, *, start_ref: str) -> None:
    """Reset the current integration worktree branch to the specified start ref.

    Args:
        root (Path): Integration worktree root where the branch is currently checked out.
        start_ref (str): Target ref that the checked out branch must point to.
    """
    _run_git(
        root,
        ['reset', '--hard', start_ref],
        capture_output=False,
    )


def _align_existing_submit_branch(
    root: Path,
    *,
    source_branch: str,
    integration_branch: str,
) -> Optional[str]:
    """Fast-forward one existing local submit branch for the task onto the integrated branch.

    Args:
        root (Path): Repository root.
        source_branch (str): Canonical task branch that was just integrated.
        integration_branch (str): Canonical integration branch already updated locally.

    Returns:
        Optional[str]: Submit branch name when one existed locally and was aligned; otherwise
        ``None``.
    """
    submit_branch = normalize_submit_branch_name(None, source_branch=source_branch)
    submit_ref = 'refs/heads/{0}'.format(submit_branch)
    if not git_ref_exists(root, submit_ref):
        return None
    _materialize_branch_from_ref(root, branch_name=submit_branch, start_ref=integration_branch)
    return submit_branch


def _release_branch_name() -> str:
    """Return the canonical release branch for local promotion.

    Returns:
        str: Canonical release branch name used for local promotion.

    Raises:
        RuntimeError: If the release-branch policy is missing or resolves to a blank token.
    """
    if not BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise RuntimeError('Branch promotion policy must declare at least one release branch.')
    token = normalize_branch_name(BRANCH_PROMOTION_RELEASE_BRANCHES[0]).strip()
    if not token:
        raise RuntimeError('First release branch token resolved to empty.')
    return token


def _push_branch_ref(
    root: Path,
    *,
    remote_name: str,
    local_branch: str,
    remote_branch: str,
) -> None:
    """Delegate submit-branch push to support helpers.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name used for push.
        local_branch (str): Local branch name to push.
        remote_branch (str): Remote branch name to update.
    """
    support._push_branch_ref(
        root,
        remote_name=remote_name,
        local_branch=local_branch,
        remote_branch=remote_branch,
        run_git_fn=_run_git,
    )


def _push_updated_refs(root: Path, *, remote_name: str, refs: Sequence[str]) -> None:
    """Delegate post-integration ref push to support helpers.

    Args:
        root (Path): Repository root.
        remote_name (str): Remote name used for push.
        refs (Sequence[str]): Local refs that must be pushed.
    """
    support._push_updated_refs(
        root,
        remote_name=remote_name,
        refs=refs,
        run_git_fn=_run_git,
    )


def _rev_parse(root: Path, ref: str) -> Optional[str]:
    """Delegate ref resolution to support helpers.

    Args:
        root (Path): Repository root.
        ref (str): Git ref to resolve.

    Returns:
        Optional[str]: Resolved SHA when the ref exists; otherwise ``None``.
    """
    return support._rev_parse(root, ref, run_git_fn=_run_git)


def _is_ancestor(root: Path, *, older: str, newer: str) -> bool:
    """Delegate ancestry checks to support helpers.

    Args:
        root (Path): Repository root.
        older (str): Candidate ancestor ref.
        newer (str): Candidate descendant ref.

    Returns:
        bool: True when ``older`` is an ancestor of ``newer``.
    """
    return support._is_ancestor(root, older=older, newer=newer, run_git_fn=_run_git)


def _resolve_git_dir(root: Path) -> Path:
    """Delegate git-directory resolution to support helpers.

    Args:
        root (Path): Checkout root whose ``.git`` entry should be resolved.

    Returns:
        Path: Concrete git directory for the checkout or linked worktree.
    """
    return support._resolve_git_dir(root)


def _disabled_hooks_path(root: Path) -> Path:
    """Delegate hook-isolation path resolution to support helpers.

    Args:
        root (Path): Checkout root whose git metadata owns the hook-isolation directory.

    Returns:
        Path: Empty hooks directory used for integration plumbing commands.
    """
    return support._disabled_hooks_path(root)


def _run_git(
    root: Path,
    args: Sequence[str],
    *,
    capture_output: bool,
    disable_hooks: bool = False,
) -> subprocess.CompletedProcess:
    """Run one git command inside the repository checkout.

    Args:
        root (Path): Checkout root used as the git working directory.
        args (Sequence[str]): Git arguments excluding the ``git`` executable itself.
        capture_output (bool): Whether command stdout and stderr should be captured.
        disable_hooks (bool): Whether to run git with an isolated empty hooks directory.

    Returns:
        subprocess.CompletedProcess: Command result returned by ``run_command``.
    """
    return support._run_git(
        root,
        args,
        capture_output=capture_output,
        run_command_fn=run_command,
        disable_hooks=disable_hooks,
    )
