"""Task-worktree bootstrap orchestration.

Responsibility: create or reuse canonical linked task worktrees safely.
Usage: import from agent/runtime entrypoints that need task-scoped execution roots.
Boundary: orchestration and the owner-local bootstrap result contract only; base-ref resolution
and upstream hygiene live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.task_worktree.bootstrap.creation import resolve_task_worktree_start_ref
from di_effect_tooling.repo.task_worktree.bootstrap.upstream import repair_task_branch_upstream
from di_effect_tooling.repo.task_worktree.branches.identity import build_default_task_worktree_path
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
from di_effect_tooling.repo.task_worktree.primary.repair import repair_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees
from di_effect_tooling.repo.task_worktree.support.bootstrap import ensure_linked_worktree
from di_effect_tooling.repo.task_worktree.support.models import LinkedWorktreeBootstrapPlan
from di_effect_tooling.repo.task_worktree.support.paths import build_worktree_add_command
from di_effect_tooling.repo.task_worktree.support.runtime import LinkedWorktreeBootstrapRuntime

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskWorktreeBootstrapResult:
    """Structured result for one task-worktree bootstrap cycle."""

    task_branch: str
    worktree_path: Path
    created: bool
    reused_existing: bool
    primary_status: PrimaryWorktreeStatus


def ensure_task_worktree(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    repair_primary: bool = True,
) -> TaskWorktreeBootstrapResult:
    """Create or reuse the canonical task worktree for one `task/*` branch."""
    task_branch = normalize_task_branch_name(branch_name)

    def _resolve_default_target(primary_root: Path) -> Path:
        return build_default_task_worktree_path(primary_root, task_branch)

    def _build_add_command(
        primary_root: Path, resolved_target: Path, expected_branch: str
    ) -> List[str]:
        return build_worktree_add_command(
            primary_root,
            branch_name=task_branch,
            target_path=resolved_target,
            resolve_start_ref=lambda root_path: resolve_task_worktree_start_ref(
                root_path,
                expected_branch=expected_branch,
                requested=base_ref,
            ),
        )

    def _repair_upstream(primary_root: Path, expected_branch: str) -> None:
        repair_task_branch_upstream(
            primary_root,
            branch_name=task_branch,
            expected_branch=expected_branch,
        )

    plan = LinkedWorktreeBootstrapPlan(
        worktree_branch=task_branch,
        branch_label='Task branch',
        resolve_default_target=_resolve_default_target,
        build_add_command=_build_add_command,
        repair_branch_upstream=_repair_upstream,
    )
    runtime = LinkedWorktreeBootstrapRuntime(
        repair_primary_worktree=repair_primary_worktree_branch,
        evaluate_primary_worktree=evaluate_primary_worktree_branch,
        list_worktrees=list_git_worktrees,
        prune_worktrees=prune_git_worktrees,
        command_runner=run_command,
    )
    result = ensure_linked_worktree(
        root,
        current_root=current_root,
        target_path=target_path,
        expected_branch=expected_primary_branch,
        repair_primary=repair_primary,
        plan=plan,
        runtime=runtime,
    )
    return TaskWorktreeBootstrapResult(
        task_branch=result.branch_name,
        worktree_path=result.worktree_path,
        created=result.created,
        reused_existing=result.reused_existing,
        primary_status=result.primary_status,
    )
