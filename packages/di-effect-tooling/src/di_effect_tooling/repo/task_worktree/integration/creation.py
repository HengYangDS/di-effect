"""Integration-worktree creation planning.

Responsibility: resolve authoritative start refs and build `git worktree add` commands.
Usage: import from integration control flows and focused creation tests.
Boundary: creation planning only; command execution lives in sibling control modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.repo.task_branch.integration.refs import (
    resolve_authoritative_integration_ref,
)
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import build_worktree_add_command

# ============================================================================
# Public API
# ============================================================================


def build_integration_worktree_add_command(
    root: Path,
    *,
    branch_name: str,
    target_path: Path,
    integration_branch: str,
) -> list:
    """Return one `git worktree add` command for an integration branch."""
    return build_worktree_add_command(
        root,
        branch_name=branch_name,
        target_path=target_path,
        resolve_start_ref=lambda root_path: _resolve_integration_worktree_start_ref(
            root_path,
            integration_branch=integration_branch,
        ),
        ref_exists=git_ref_exists,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_integration_worktree_start_ref(root: Path, *, integration_branch: str) -> str:
    try:
        return resolve_authoritative_integration_ref(root, branch_name=integration_branch)
    except RuntimeError as exc:
        message = f'Unable to resolve integration worktree base ref for {integration_branch}: {exc}'
        raise RuntimeError(message) from exc
