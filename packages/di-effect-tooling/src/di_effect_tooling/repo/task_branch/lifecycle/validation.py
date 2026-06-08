"""Task-branch validation helpers.

Responsibility: validate remote availability, branch existence, and checkout cleanliness.
Usage: import from task-branch workflows before replay or export begins.
Boundary: validation only; git mutation lives in sibling replay and promotion helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.checked import command_failure_detail
from di_effect_tooling.repo.task_branch.lifecycle.runtime import GitIsDirty
from di_effect_tooling.repo.task_branch.lifecycle.runtime import GitRefExists
from di_effect_tooling.repo.task_branch.lifecycle.runtime import RunGit

# ============================================================================
# Public API
# ============================================================================


def assert_push_remote_exists(root: Path, *, remote_name: str, run_git_fn: RunGit) -> None:
    """Fail early when push was requested but the target remote is unavailable."""
    result = run_git_fn(
        root,
        ['remote', 'get-url', remote_name],
        capture_output=True,
    )
    if command_ok(result):
        return
    message = 'Push requested, but remote {} is unavailable: {}'.format(
        remote_name,
        command_failure_detail(result, default_detail='missing remote'),
    )
    raise RuntimeError(message)


def assert_source_branch_exists(
    root: Path,
    branch_name: str,
    *,
    git_ref_exists_fn: GitRefExists,
) -> None:
    """Require the task branch to exist locally before replay begins."""
    if git_ref_exists_fn(root, f'refs/heads/{branch_name}'):
        return
    message = f'Task branch does not exist locally: {branch_name}'
    raise RuntimeError(message)


def assert_clean_checkout(root: Path, *, label: str, git_is_dirty_fn: GitIsDirty) -> None:
    """Fail when a checkout is dirty or its dirty state cannot be determined."""
    dirty = git_is_dirty_fn(root)
    if dirty is None:
        message = f'Unable to determine whether {label} is dirty: {root}'
        raise RuntimeError(message)
    if not dirty:
        return
    message = f'{label} must be clean before local branch integration can run.'
    raise RuntimeError(message)
