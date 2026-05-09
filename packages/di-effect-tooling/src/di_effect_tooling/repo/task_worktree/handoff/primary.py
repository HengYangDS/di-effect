"""Dirty primary-worktree handoff orchestration.

Responsibility: transfer dirty primary checkout scope into a clean linked task worktree.
Usage: import from CLI surfaces or recovery flows that evacuate dirty primary checkouts.
Boundary: primary handoff orchestration only; scope capture and transfer live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.handoff.branches import resolve_handoff_task_branch
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.handoff.scope import collect_dirty_worktree_scope
from di_effect_tooling.repo.task_worktree.handoff.transfer import apply_scope_to_worktree
from di_effect_tooling.repo.task_worktree.handoff.transfer import drop_scope_from_checkout
from di_effect_tooling.repo.task_worktree.handoff.transfer import require_clean_handoff_target
from di_effect_tooling.repo.task_worktree.primary.repair import repair_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.support.paths import same_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class DirtyWorktreeHandoffResult:
    """Structured result for one primary dirty-worktree handoff."""

    source_status: PrimaryWorktreeStatus
    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult
    scope: DirtyWorktreeScope
    dropped_from_source: bool
    primary_repaired: bool


def handoff_primary_dirty_worktree(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    drop_source: bool = False,
    repair_primary: bool = False,
) -> DirtyWorktreeHandoffResult:
    """Transfer dirty primary-checkout state into a clean linked task worktree."""
    if repair_primary and not drop_source:
        raise RuntimeError(
            'repair_primary requires drop_source=True so the primary checkout is clean before repair.'
        )
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    if not status.primary_is_current:
        raise RuntimeError(
            'Primary dirty-worktree handoff must run from the primary checkout root.'
        )
    scope = collect_dirty_worktree_scope(status.primary_worktree.path)
    if not scope.has_changes:
        raise RuntimeError('Primary checkout is clean; there is no dirty scope to hand off.')
    task_branch = resolve_handoff_task_branch(status, requested=branch_name)
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=status.primary_worktree.path,
        target_path=target_path,
        base_ref=base_ref,
        expected_primary_branch=status.expected_branch,
        repair_primary=False,
    )
    target_root = bootstrap.worktree_path.resolve()
    if same_path(target_root, status.primary_worktree.path):
        raise RuntimeError(
            'Resolved handoff worktree path is still the primary checkout; choose a different task branch.'
        )
    require_clean_handoff_target(target_root)
    apply_scope_to_worktree(
        source_root=status.primary_worktree.path,
        target_root=target_root,
        scope=scope,
    )
    dropped = False
    repaired = False
    if drop_source:
        drop_scope_from_checkout(status.primary_worktree.path, scope=scope)
        dropped = True
        if repair_primary:
            repaired_status = repair_primary_worktree_branch(
                status.primary_worktree.path,
                current_root=status.primary_worktree.path,
                expected_branch=status.expected_branch,
            )
            repaired = repaired_status.primary_matches_expected
    return DirtyWorktreeHandoffResult(
        source_status=status,
        task_branch=task_branch,
        worktree_path=target_root,
        bootstrap=bootstrap,
        scope=scope,
        dropped_from_source=dropped,
        primary_repaired=repaired,
    )
