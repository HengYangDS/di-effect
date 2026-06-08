"""Task-worktree bootstrap upstream hygiene.

Responsibility: clear accidental integration upstream tracking from local task branches.
Usage: import from task-worktree bootstrap control flows and focused upstream tests.
Boundary: upstream cleanup only; branch naming and worktree creation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.task_worktree.linked_checkout.upstream import (
    clear_branch_upstream_if_matches,
)

# ============================================================================
# Public API
# ============================================================================


def repair_task_branch_upstream(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
) -> None:
    """Clear accidental integration-branch upstreams from task branches."""
    clear_branch_upstream_if_matches(
        root,
        branch_name=branch_name,
        expected_branch=expected_branch,
        failure_label='task branch upstream',
        command_runner=run_command,
    )
