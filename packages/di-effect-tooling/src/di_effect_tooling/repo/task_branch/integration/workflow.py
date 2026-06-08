"""Local-first task-branch proof, landing, and submit-branch helpers.

Responsibility: Replay finished task branches through the proof lane while the primary checkout stays on the integration branch.
Usage: Import from local Git scripts that coordinate offline landing and online submit-branch export.
Boundary: May mutate git refs and worktrees only inside the dedicated integration checkout, the primary integration/release branches, and tracked submit refs.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from collections.abc import Sequence
from functools import partial
from pathlib import Path

from attrs import frozen

from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.branch_naming import resolve_branch_role_suffix
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import (
    BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES,
)
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch
from di_effect_tooling.repo.openspec_spec.archive_identity import canonical_archive_dir_name
from di_effect_tooling.repo.task_branch.integration.refs import (
    resolve_authoritative_integration_ref,
)
from di_effect_tooling.repo.task_branch.lifecycle.promotion import fast_forward_primary
from di_effect_tooling.repo.task_branch.lifecycle.promotion import is_ancestor
from di_effect_tooling.repo.task_branch.lifecycle.promotion import materialize_branch_from_ref
from di_effect_tooling.repo.task_branch.lifecycle.promotion import promote_release_branch
from di_effect_tooling.repo.task_branch.lifecycle.promotion import push_branch_ref
from di_effect_tooling.repo.task_branch.lifecycle.promotion import push_updated_refs
from di_effect_tooling.repo.task_branch.lifecycle.promotion import rev_parse
from di_effect_tooling.repo.task_branch.lifecycle.replay import cherry_pick_commits
from di_effect_tooling.repo.task_branch.lifecycle.replay import merge_base
from di_effect_tooling.repo.task_branch.lifecycle.replay import reset_integration_worktree
from di_effect_tooling.repo.task_branch.lifecycle.replay import source_replay_commits
from di_effect_tooling.repo.task_branch.lifecycle.runtime import RunGit
from di_effect_tooling.repo.task_branch.lifecycle.runtime import run_git as run_task_branch_git
from di_effect_tooling.repo.task_branch.lifecycle.validation import assert_clean_checkout
from di_effect_tooling.repo.task_branch.lifecycle.validation import assert_push_remote_exists
from di_effect_tooling.repo.task_branch.lifecycle.validation import assert_source_branch_exists
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.integration.control import ensure_integration_worktree
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskBranchIntegrationResult:
    """Structured outcome for one local task-branch integration cycle."""

    source_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    replayed_commits: tuple[str, ...]
    promoted_release_branch: str | None
    pushed_refs: tuple[str, ...]
    primary_status: PrimaryWorktreeStatus


@frozen
class TaskBranchSubmitResult:
    """Structured outcome for one submit-branch export cycle."""

    source_branch: str
    submit_branch: str
    remote_submit_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    replayed_commits: tuple[str, ...]
    exported_commit: str
    pushed_refs: tuple[str, ...]
    primary_status: PrimaryWorktreeStatus


def normalize_submit_branch_name(value: object, *, source_branch: object = None) -> str:
    """Normalize one submit branch token to ``submit/<slug>``."""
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
    return f'{review_prefix}{suffix}'


def integrate_task_branch(
    root: Path,
    *,
    source_branch: object,
    current_root: Path | None = None,
    target_path: Path | None = None,
    expected_primary_branch: str | None = None,
    promote_release: bool = False,
    push: bool = False,
    remote_name: str = 'origin',
) -> TaskBranchIntegrationResult:
    """Replay one task branch through the dedicated integration worktree."""
    if push:
        assert_push_remote_exists(root, remote_name=remote_name, run_git_fn=_run_git)
    prepared = _prepare_task_branch_replay(
        root,
        source_branch=source_branch,
        current_root=current_root,
        target_path=target_path,
        expected_primary_branch=expected_primary_branch,
        remote_name=remote_name,
    )
    fast_forward_primary(
        prepared.primary_root,
        integration_worktree_branch=prepared.integration_worktree_branch,
        run_git_fn=_run_git,
    )
    promoted_release_branch = None
    if promote_release:
        promoted_release_branch = promote_release_branch(
            prepared.primary_root,
            integration_branch=prepared.integration_branch,
            run_git_fn=_run_git,
            git_ref_exists_fn=git_ref_exists,
            is_ancestor_fn=partial(is_ancestor, run_git_fn=_run_git),
            release_branches=BRANCH_PROMOTION_RELEASE_BRANCHES,
        )
    pushed_refs: tuple[str, ...] = ()
    if push:
        refs = [prepared.integration_branch]
        if promoted_release_branch:
            refs.append(promoted_release_branch)
        push_updated_refs(
            prepared.primary_root,
            remote_name=remote_name,
            refs=refs,
            run_git_fn=_run_git,
        )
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
    current_root: Path | None = None,
    target_path: Path | None = None,
    expected_primary_branch: str | None = None,
    push: bool = False,
    remote_name: str = 'origin',
) -> TaskBranchSubmitResult:
    """Replay one task branch locally and export one tracked ``submit/*`` branch."""
    if push:
        assert_push_remote_exists(root, remote_name=remote_name, run_git_fn=_run_git)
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
    exported_commit = materialize_branch_from_ref(
        prepared.primary_root,
        branch_name=local_submit_branch,
        start_ref=prepared.integration_worktree_branch,
        run_git_fn=_run_git,
        rev_parse_fn=partial(rev_parse, run_git_fn=_run_git),
    )
    pushed_refs: tuple[str, ...] = ()
    if push:
        push_branch_ref(
            prepared.primary_root,
            remote_name=remote_name,
            local_branch=local_submit_branch,
            remote_branch=remote_submit_branch_name,
            run_git_fn=_run_git,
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


@frozen
class _PreparedTaskBranchReplay:
    source_branch: str
    integration_branch: str
    integration_worktree_branch: str
    integration_worktree_path: Path
    primary_root: Path
    replayed_commits: tuple[str, ...]


def _prepare_task_branch_replay(
    root: Path,
    *,
    source_branch: object,
    current_root: Path | None,
    target_path: Path | None,
    expected_primary_branch: str | None,
    remote_name: str,
) -> _PreparedTaskBranchReplay:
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
    assert_source_branch_exists(
        primary_root,
        task_branch,
        git_ref_exists_fn=git_ref_exists,
    )
    assert_clean_checkout(
        primary_root,
        label=f'Primary checkout on {integration_branch}',
        git_is_dirty_fn=git_is_dirty,
    )
    assert_clean_checkout(
        integration_root,
        label='Dedicated integration worktree',
        git_is_dirty_fn=git_is_dirty,
    )
    authoritative_ref = resolve_authoritative_integration_ref(
        primary_root,
        branch_name=integration_branch,
        remote_name=remote_name,
    )
    reset_integration_worktree(
        integration_root,
        authoritative_ref=authoritative_ref,
        run_git_fn=_run_git,
    )
    replay_base = merge_base(
        primary_root,
        authoritative_ref=authoritative_ref,
        source_branch=task_branch,
        run_git_fn=_run_git,
    )
    replayed_commits = source_replay_commits(
        primary_root,
        base_ref=replay_base,
        primary_ref=authoritative_ref,
        head_ref=task_branch,
        run_git_fn=_run_git,
    )
    if replayed_commits:
        cherry_pick_commits(
            integration_root,
            replayed_commits,
            run_git_fn=_run_git,
        )
        _commit_replayed_archive_dir_normalization(
            integration_root,
            run_git_fn=_run_git,
        )
    return _PreparedTaskBranchReplay(
        source_branch=task_branch,
        integration_branch=integration_branch,
        integration_worktree_branch=bootstrap.worktree_branch,
        integration_worktree_path=integration_root.resolve(),
        primary_root=primary_root,
        replayed_commits=tuple(replayed_commits),
    )


def _commit_replayed_archive_dir_normalization(
    root: Path,
    *,
    run_git_fn: RunGit,
) -> tuple[tuple[str, str], ...]:
    moves = _normalize_openspec_archive_dir_names(root)
    if not moves:
        return ()
    add_result = run_git_fn(
        root,
        ['add', '--', 'openspec/changes/archive'],
        capture_output=True,
        disable_hooks=True,
    )
    require_command_ok(add_result, 'stage normalized OpenSpec archive directory names')
    commit_result = run_git_fn(
        root,
        [
            'commit',
            '--no-verify',
            '-m',
            'fix(openspec): normalize replayed archive date suffixes',
        ],
        capture_output=True,
        disable_hooks=True,
    )
    require_command_ok(commit_result, 'commit normalized OpenSpec archive directory names')
    return moves


def _normalize_openspec_archive_dir_names(root: Path) -> tuple[tuple[str, str], ...]:
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return ()
    moves: list[tuple[str, str]] = []
    for archive_dir in sorted(archive_root.iterdir(), key=lambda item: item.name):
        if not archive_dir.is_dir():
            continue
        canonical_name = canonical_archive_dir_name(archive_dir.name)
        if canonical_name == archive_dir.name:
            continue
        target = archive_dir.with_name(canonical_name)
        if target.exists():
            raise RuntimeError(
                'cannot normalize replayed OpenSpec archive directory '
                f'{_rel(root, archive_dir)} to {_rel(root, target)}: target already exists'
            )
        archive_dir.rename(target)
        moves.append((_rel(root, archive_dir), _rel(root, target)))
    return tuple(moves)


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _run_git(
    root: Path,
    args: Sequence[str],
    *,
    capture_output: bool,
    disable_hooks: bool = False,
) -> subprocess.CompletedProcess:
    return run_task_branch_git(
        root,
        args,
        capture_output=capture_output,
        run_command_fn=run_command,
        disable_hooks=disable_hooks,
    )
