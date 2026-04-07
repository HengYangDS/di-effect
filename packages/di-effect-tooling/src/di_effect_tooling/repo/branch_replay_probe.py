"""Task-branch replay probe helpers.

Responsibility: Probe whether a task branch can replay cleanly onto the primary branch.
Usage: Import from audit flows that need lightweight replayability diagnostics.
Boundary: Runs read-only git plumbing against the primary repository root.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TaskBranchReplayProbeResult',
    'probe_task_branch_replay',
]

# ============================================================================
# Public API
# ============================================================================


class TaskBranchReplayProbeResult(NamedTuple):
    """Structured replay-probe diagnostics for one task branch."""

    status: str
    conflict_paths: Tuple[str, ...]
    failure_detail: Optional[str] = None


def probe_task_branch_replay(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> TaskBranchReplayProbeResult:
    """Return whether one task branch can replay cleanly onto the primary branch."""
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    task_branch = normalize_task_branch_name(source_branch)
    if not git_ref_exists(primary_root, 'refs/heads/{0}'.format(task_branch)):
        message = 'Task branch does not exist locally: {0}'.format(task_branch)
        raise RuntimeError(message)
    unlanded_commits = _unlanded_patch_commits(
        primary_root,
        primary_branch=status.expected_branch,
        source_branch=task_branch,
    )
    if not unlanded_commits:
        return TaskBranchReplayProbeResult(
            status='already_landed',
            conflict_paths=(),
            failure_detail=None,
        )
    result = run_command(
        [
            'git',
            'merge-tree',
            '--write-tree',
            '--name-only',
            '--no-messages',
            status.expected_branch,
            task_branch,
        ],
        cwd=primary_root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return TaskBranchReplayProbeResult(
            status='replayable',
            conflict_paths=(),
            failure_detail=None,
        )
    if result.returncode == 1:
        return TaskBranchReplayProbeResult(
            status='conflicted',
            conflict_paths=_parse_conflict_paths(str(result.stdout or '')),
            failure_detail=str(result.stderr or '').strip() or None,
        )
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Replay probe failed for {0}: {1}'.format(
        task_branch,
        detail or 'unknown error',
    )
    raise RuntimeError(message)


def _unlanded_patch_commits(
    root: Path,
    *,
    primary_branch: str,
    source_branch: str,
) -> Tuple[str, ...]:
    """Return source-branch commits whose patches are not yet in the primary branch."""
    result = run_command(
        ['git', 'cherry', primary_branch, source_branch],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to inspect patch-equivalent commits for {0}: {1}'.format(
            source_branch,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    commits = []
    for raw_line in str(result.stdout or '').splitlines():
        line = raw_line.strip()
        if not line.startswith('+ '):
            continue
        remainder = line[2:].strip()
        commit, _, _ = remainder.partition(' ')
        if commit:
            commits.append(commit)
    return tuple(commits)


def _parse_conflict_paths(output: str) -> Tuple[str, ...]:
    """Return ordered conflict paths from one merge-tree stdout payload."""
    paths = []
    for raw_line in output.splitlines():
        token = raw_line.strip()
        if not token or _looks_like_object_id(token):
            continue
        if token not in paths:
            paths.append(token)
    return tuple(paths)


def _looks_like_object_id(token: str) -> bool:
    """Return whether one token looks like a Git object id."""
    if len(token) not in (40, 64):
        return False
    return all(char in '0123456789abcdef' for char in token.lower())
