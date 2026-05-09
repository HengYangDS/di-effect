"""Shared linked-worktree bootstrap models.

Responsibility: define shared plan and result data contracts for linked-worktree bootstrap.
Usage: import from task and integration worktree orchestration modules.
Boundary: data modeling only; git execution and path validation stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus

# ============================================================================
# Public API
# ============================================================================


@frozen
class LinkedWorktreeBootstrapResult:
    """Structured outcome for one linked-worktree bootstrap cycle."""

    branch_name: str
    worktree_path: Path
    created: bool
    reused_existing: bool
    primary_status: PrimaryWorktreeStatus


@frozen
class LinkedWorktreeBootstrapPlan:
    """Branch-specific plan for one linked-worktree bootstrap cycle."""

    worktree_branch: str
    branch_label: str
    resolve_default_target: Callable[[Path], Path]
    build_add_command: Callable[[Path, Path, str], List[str]]
    repair_branch_upstream: Callable[[Path, str], None]
