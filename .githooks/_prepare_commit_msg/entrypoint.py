"""Prepare-commit-msg guard flow."""

# ============================================================================
# Imports
# ============================================================================

import subprocess

import _hook.repo.loading as repo_loading
from _hook.worktree.primary import _run_primary_worktree_branch_guard
from _hook.worktree.primary import _run_primary_worktree_mutation_guard

# ============================================================================
# Public API
# ============================================================================


def run_prepare_commit_msg_guard() -> int:
    """Run primary-worktree guards before commit creation continues."""
    branch_code = _run_primary_worktree_branch_guard(
        repo_root=repo_loading.REPO_ROOT,
        run_command=subprocess.run,
    )
    if branch_code != 0:
        return branch_code
    return _run_primary_worktree_mutation_guard(
        repo_root=repo_loading.REPO_ROOT,
        run_command=subprocess.run,
    )
