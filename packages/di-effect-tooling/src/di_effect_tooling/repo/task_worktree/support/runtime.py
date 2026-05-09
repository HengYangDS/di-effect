"""Shared linked-worktree bootstrap runtime bindings.

Responsibility: bundle runtime dependencies for shared linked-worktree bootstrap flows.
Usage: import from task and integration worktree orchestration modules.
Boundary: dependency wiring only; branch planning and git/path helpers stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Callable
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo

# ============================================================================
# Public API
# ============================================================================


@frozen
class LinkedWorktreeBootstrapRuntime:
    """Runtime dependencies for one linked-worktree bootstrap cycle."""

    repair_primary_worktree: Callable[..., PrimaryWorktreeStatus]
    evaluate_primary_worktree: Callable[..., PrimaryWorktreeStatus]
    list_worktrees: Callable[[Path], Tuple['WorktreeInfo', ...]]
    prune_worktrees: Callable[[Path], None]
    command_runner: Callable[..., object] = run_command
