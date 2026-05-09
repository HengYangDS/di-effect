"""Task-branch replay-probe helpers.

Responsibility: diagnose whether one local task branch can replay cleanly onto the primary branch.
Usage: import from repo audit/classification flows and public repo CLI surfaces.
Boundary: read-only Git diagnostics only; no branch mutation or worktree creation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.graph import git_unique_patch_commits
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_message
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskBranchReplayProbeResult:
    """Structured replay-probe diagnostics for one task branch."""

    source_branch: str
    status: str
    conflict_paths: Tuple[str, ...]
    failure_detail: Optional[str]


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
    if not git_ref_exists(primary_root, f'refs/heads/{task_branch}'):
        message = f'Task branch does not exist locally: {task_branch}'
        raise RuntimeError(message)
    unlanded_commits = git_unique_patch_commits(
        primary_root,
        upstream=status.expected_branch,
        head=task_branch,
    )
    if not unlanded_commits:
        return TaskBranchReplayProbeResult(
            source_branch=task_branch,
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
    )
    if command_ok(result):
        return TaskBranchReplayProbeResult(
            source_branch=task_branch,
            status='replayable',
            conflict_paths=(),
            failure_detail=None,
        )
    if command_exit_code(result) == 1:
        return TaskBranchReplayProbeResult(
            source_branch=task_branch,
            status='conflicted',
            conflict_paths=_parse_conflict_paths(command_stdout(result)),
            failure_detail=command_stderr(result).strip() or None,
        )
    raise RuntimeError(
        command_failure_message(
            f'probe replay for {task_branch}',
            result,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_conflict_paths(output: str) -> Tuple[str, ...]:
    paths = []
    for raw_line in output.splitlines():
        token = raw_line.strip()
        if not token or _looks_like_object_id(token):
            continue
        if token not in paths:
            paths.append(token)
    return tuple(paths)


def _looks_like_object_id(token: str) -> bool:
    if len(token) not in (40, 64):
        return False
    return all(char in '0123456789abcdef' for char in token.lower())
