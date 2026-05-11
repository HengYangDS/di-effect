"""Task-worktree base-ref resolution.

Responsibility: resolve the start ref used for new task-worktree branches.
Usage: import from task-worktree bootstrap control flows and focused creation tests.
Boundary: base-ref selection only; linked-worktree orchestration lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.repo.task_branch.integration.refs import (
    resolve_authoritative_integration_ref,
)

# ============================================================================
# Public API
# ============================================================================


def resolve_task_worktree_start_ref(
    root: Path,
    *,
    expected_branch: str,
    requested: Optional[str],
) -> str:
    """Return the start ref used for new task-worktree branches."""
    candidate = str(requested or '').strip()
    if candidate:
        if git_ref_exists(root, candidate):
            return candidate
        message = f'Requested base ref does not exist: {candidate}'
        raise RuntimeError(message)
    try:
        return resolve_authoritative_integration_ref(
            root,
            branch_name=expected_branch,
        )
    except RuntimeError as exc:
        message = f'Unable to resolve task worktree base ref for {expected_branch}: {exc}'
        raise RuntimeError(message) from exc
