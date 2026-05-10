"""Post-checkout repair flow."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys

import _hook.repo.loading as repo_loading
from _hook.worktree.convergence import _sync_repo_local_mcp_after_checkout
from _hook.worktree.primary import _run_primary_worktree_branch_guard

# ============================================================================
# Types and Constants
# ============================================================================

_PRIMARY_WORKTREE_AUTOFIX_ENV = 'DI_EFFECT_PRIMARY_WORKTREE_AUTOFIX_ACTIVE'

# ============================================================================
# Public API
# ============================================================================


def run_post_checkout_repair() -> int:
    """Repair the primary checkout back to the integration branch when safe."""
    if os.environ.get(_PRIMARY_WORKTREE_AUTOFIX_ENV) == '1':
        return 0
    branch_code = _run_primary_worktree_branch_guard(
        repo_root=repo_loading.REPO_ROOT,
        run_command=subprocess.run,
        repair=True,
    )
    if branch_code != 0:
        return branch_code
    _sync_repo_local_mcp_after_checkout(
        repo_root=repo_loading.REPO_ROOT,
        emit_warning=_emit_warning,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_warning(message: str) -> None:
    """Emit one post-checkout best-effort repair warning."""
    sys.stderr.write(f'{message}\n')
