"""Workspace branch cleanup runtime.

Responsibility: Remove merged local branch residue while preserving protected and active worktree branches.
Usage: Imported by tracked git hooks and the public clean-branches command.
Boundary: Local git branch cleanup only; remote publication state is untouched.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Set

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch

# ============================================================================
# Types and Constants
# ============================================================================

_BRANCH_LIST_MARKER_WIDTH = 2

# ============================================================================
# Public API
# ============================================================================


def run_branch_cleanup(
    root: Path,
    *,
    dry_run: bool = False,
    quiet: bool = False,
    require_protected_branch: bool = False,
) -> int:
    """Run hook-safe branch cleanup for one repository root."""
    _ = require_protected_branch
    root_path = Path(root).resolve()
    protected = _protected_branches(root_path)
    merged = _merged_local_branches(root_path)
    candidates = [branch for branch in sorted(merged) if branch not in protected]
    if not candidates:
        if not quiet:
            emit_line('No merged local branches to clean.')
        return 0
    for branch in candidates:
        if dry_run:
            emit_line(f'Would delete merged local branch: {branch}')
            continue
        result = run_command(
            ['git', 'branch', '-d', branch],
            cwd=root_path,
            capture_output=True,
            encoding='utf-8',
        )
        if command_ok(result):
            emit_line(f'Deleted merged local branch: {branch}')
            continue
        emit_line(command_detail(result) or f'Failed to delete {branch}')
        return command_exit_code(result)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _protected_branches(root: Path) -> Set[str]:
    protected = {primary_integration_branch(), 'dev', 'main', 'master'}
    protected.update(_active_worktree_branches(root))
    return {branch for branch in protected if branch}


def _active_worktree_branches(root: Path) -> Set[str]:
    result = run_command(
        ['git', 'worktree', 'list', '--porcelain'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if not command_ok(result):
        return set()
    branches = set()
    for line in command_stdout(result).splitlines():
        if not line.startswith('branch '):
            continue
        branch = line[len('branch ') :].strip()
        if branch.startswith('refs/heads/'):
            branch = branch[len('refs/heads/') :]
        if branch:
            branches.add(branch)
    return branches


def _merged_local_branches(root: Path) -> Set[str]:
    result = run_command(
        ['git', 'branch', '--merged'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if not command_ok(result):
        return set()
    branches = set()
    for raw in command_stdout(result).splitlines():
        branch = _branch_name_from_branch_list_line(raw)
        if branch:
            branches.add(branch)
    return branches


def _branch_name_from_branch_list_line(line: str) -> str:
    """Return one branch name from ``git branch`` status output."""
    text = line.strip()
    if len(text) >= _BRANCH_LIST_MARKER_WIDTH and text[0] in {'*', '+'} and text[1].isspace():
        return text[_BRANCH_LIST_MARKER_WIDTH:].strip()
    return text
