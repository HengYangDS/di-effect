"""Prepare-commit-msg guard flow."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

from _hook.worktree.primary import _run_primary_worktree_branch_guard
from _hook.worktree.primary import _run_primary_worktree_mutation_guard

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Public API
# ============================================================================


def run_prepare_commit_msg_guard() -> int:
    """Run primary-worktree guards before commit creation continues."""
    branch_code = _run_primary_worktree_branch_guard(
        repo_root=_REPO_ROOT,
        run_command=subprocess.run,
    )
    if branch_code != 0:
        return branch_code
    return _run_primary_worktree_mutation_guard(
        repo_root=_REPO_ROOT,
        run_command=subprocess.run,
    )
