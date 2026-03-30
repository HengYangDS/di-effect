"""Shared primary-worktree guard runners for git hooks.

Responsibility: run primary-worktree guard modules from hook entrypoints with one shared wrapper.
Usage: import from git-hook entrypoints that need primary-branch or mutation isolation checks.
Boundary: invokes Python module subprocesses only; no hook planning, staging, or git mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Any
from typing import Callable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PRIMARY_WORKTREE_BRANCH_GUARD_MODULE',
    'PRIMARY_WORKTREE_MUTATION_GUARD_MODULE',
    'run_primary_worktree_branch_guard',
    'run_primary_worktree_mutation_guard',
]

# ============================================================================
# Types and Constants
# ============================================================================

PRIMARY_WORKTREE_BRANCH_GUARD_MODULE = 'scripts.checks.check_primary_worktree_branch'
PRIMARY_WORKTREE_MUTATION_GUARD_MODULE = 'scripts.checks.check_primary_worktree_mutation'

# ============================================================================
# Public API
# ============================================================================


def run_primary_worktree_branch_guard(
    *,
    repo_root: Path,
    run_command: Callable[..., Any],
) -> int:
    """Run the primary-branch guard and return its exit code."""
    return _run_guard(
        PRIMARY_WORKTREE_BRANCH_GUARD_MODULE,
        repo_root=repo_root,
        run_command=run_command,
    )


def run_primary_worktree_mutation_guard(
    *,
    repo_root: Path,
    run_command: Callable[..., Any],
) -> int:
    """Run the primary-mutation guard and return its exit code."""
    return _run_guard(
        PRIMARY_WORKTREE_MUTATION_GUARD_MODULE,
        repo_root=repo_root,
        run_command=run_command,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_guard(
    module_name: str,
    *,
    repo_root: Path,
    run_command: Callable[..., Any],
) -> int:
    """Run one Python module-based guard from a git hook context."""
    command = [sys.executable, '-m', module_name]
    try:
        result = run_command(command, cwd=repo_root, capture=False)
    except TypeError:
        result = run_command(command, cwd=repo_root)
    if isinstance(result, int):
        return int(result)
    return int(result.returncode)
