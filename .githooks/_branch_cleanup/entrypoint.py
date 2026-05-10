"""Branch cleanup for post-merge and post-rewrite hooks."""

# ============================================================================
# Imports
# ============================================================================

import _hook.repo.loading as repo_loading
from _hook.repo.surfaces.runtime import load_repo_workspace_branch_cleanup_module

# ============================================================================
# Public API
# ============================================================================


def run_branch_cleanup(*, quiet_default: bool = False) -> int:
    """Run merged-branch cleanup with stable cleanup-profile defaults."""
    branch_cleanup_module = load_repo_workspace_branch_cleanup_module()
    return int(
        branch_cleanup_module.run_branch_cleanup(
            repo_loading.REPO_ROOT,
            dry_run=False,
            quiet=bool(quiet_default),
            require_protected_branch=True,
        )
    )
