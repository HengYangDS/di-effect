"""Task-branch replay helpers.

Responsibility: reset proof lanes, discover replay commits, and cherry-pick linear task history.
Usage: import from task-branch integration workflows.
Boundary: replay only; remote validation and ref promotion stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.git.commands.graph import git_patch_equivalent_commits
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_output
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_message
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_branch.lifecycle.runtime import RunGit

# ============================================================================
# Public API
# ============================================================================


def reset_integration_worktree(root: Path, *, authoritative_ref: str, run_git_fn: RunGit) -> None:
    """Reset the dedicated integration branch to the authoritative integration ref."""
    result = run_git_fn(
        root,
        ['reset', '--hard', authoritative_ref],
        capture_output=True,
    )
    require_command_ok(
        result,
        f'reset the dedicated integration worktree to {authoritative_ref}',
    )


def merge_base(
    root: Path,
    *,
    authoritative_ref: str,
    source_branch: str,
    run_git_fn: RunGit,
) -> str:
    """Return the merge-base between the integration ref and the source task branch."""
    result = run_git_fn(
        root,
        ['merge-base', authoritative_ref, source_branch],
        capture_output=True,
    )
    require_command_ok(
        result,
        f'resolve merge-base for {authoritative_ref} and {source_branch}',
    )
    resolved_base = command_stdout(result).strip()
    if resolved_base:
        return resolved_base
    message = f'Merge-base resolution returned an empty ref for {source_branch}.'
    raise RuntimeError(message)


def source_replay_commits(
    root: Path,
    *,
    base_ref: str,
    primary_ref: str,
    head_ref: str,
    run_git_fn: RunGit,
) -> tuple[str, ...]:
    """Return the linear commit list that must be replayed into the integration worktree."""
    merge_result = run_git_fn(
        root,
        ['rev-list', '--merges', f'{base_ref}..{head_ref}'],
        capture_output=True,
    )
    require_command_ok(merge_result, f'inspect merge commits for {head_ref}')
    merge_commits = tuple(
        line.strip() for line in command_stdout(merge_result).splitlines() if line.strip()
    )
    if merge_commits:
        message = (
            f'Task branch {head_ref} contains merge commits after {base_ref}; replay through the dedicated '
            'integration worktree supports linear task branches only.'
        )
        raise RuntimeError(message)
    result = run_git_fn(
        root,
        ['rev-list', '--reverse', f'{base_ref}..{head_ref}'],
        capture_output=True,
    )
    require_command_ok(result, f'list replay commits for {head_ref}')
    commits = [line.strip() for line in command_stdout(result).splitlines() if line.strip()]
    if not commits:
        return ()
    already_landed = git_patch_equivalent_commits(
        root,
        upstream=primary_ref,
        head=head_ref,
        run_git_fn=run_git_fn,
    )
    return tuple(commit for commit in commits if commit not in already_landed)


def cherry_pick_commits(
    root: Path,
    commits: Sequence[str],
    *,
    run_git_fn: RunGit,
) -> None:
    """Replay one linear commit range into the integration worktree."""
    replay_commits = list(commits)
    command = ['cherry-pick', *replay_commits]
    result = run_git_fn(root, command, capture_output=True, disable_hooks=True)
    if command_ok(result):
        return
    for _commit in replay_commits:
        if not _cherry_pick_became_empty(result):
            break
        result = run_git_fn(
            root,
            ['cherry-pick', '--skip'],
            capture_output=True,
            disable_hooks=True,
        )
        if command_ok(result):
            return
    abort_cherry_pick(root, run_git_fn=run_git_fn)
    raise RuntimeError(
        command_failure_message(
            'replay task commits in the dedicated integration worktree',
            result,
            default_detail='unknown cherry-pick error',
        )
    )


def abort_cherry_pick(root: Path, *, run_git_fn: RunGit) -> None:
    """Best-effort cleanup for failed cherry-pick attempts."""
    run_git_fn(root, ['cherry-pick', '--abort'], capture_output=True, disable_hooks=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _cherry_pick_became_empty(result: object) -> bool:
    """Return whether Git stopped because the selected replay commit has no net effect."""
    output = command_output(result, stderr_first=True).lower()
    return 'cherry-pick is now empty' in output
