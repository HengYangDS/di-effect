"""Integration-worktree upstream hygiene.

Responsibility: clear accidental upstream tracking from local-only integration worktree branches.
Usage: import from integration control flows that create or reuse proof-lane worktrees.
Boundary: upstream cleanup only; worktree discovery and creation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.task_worktree.linked_checkout.upstream import (
    clear_branch_upstream_if_matches,
)

# ============================================================================
# Public API
# ============================================================================


def repair_integration_branch_upstream(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
) -> None:
    """Clear accidental integration-branch upstreams from the integration worktree branch."""
    clear_branch_upstream_if_matches(
        root,
        branch_name=branch_name,
        expected_branch=expected_branch,
        failure_label='integration branch upstream',
    )
