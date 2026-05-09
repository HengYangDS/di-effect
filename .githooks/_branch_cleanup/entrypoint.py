"""Branch cleanup for post-merge and post-rewrite hooks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from _hook.repo.surfaces.runtime import load_repo_workspace_branch_cleanup_module

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Public API
# ============================================================================


def run_branch_cleanup(*, quiet_default: bool = False) -> int:
    """Run merged-branch cleanup with stable cleanup-profile defaults."""
    branch_cleanup_module = load_repo_workspace_branch_cleanup_module()
    return int(
        branch_cleanup_module.run_branch_cleanup(
            _REPO_ROOT,
            dry_run=False,
            quiet=bool(quiet_default),
            require_protected_branch=True,
        )
    )
