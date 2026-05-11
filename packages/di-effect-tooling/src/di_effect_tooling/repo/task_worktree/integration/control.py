"""Integration-worktree bootstrap orchestration.

Responsibility: create or reuse the canonical linked integration worktree safely.
Usage: import from task-branch proof-lane workflows that need a dedicated non-primary integration checkout.
Boundary: orchestration and the owner-local bootstrap result contract only; naming, creation
planning, and upstream cleanup live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.task_worktree.integration.branches import (
    build_default_integration_worktree_path,
)
from di_effect_tooling.repo.task_worktree.integration.branches import (
    normalize_integration_worktree_branch_name,
)
from di_effect_tooling.repo.task_worktree.integration.creation import (
    build_integration_worktree_add_command,
)
from di_effect_tooling.repo.task_worktree.integration.upstream import (
    repair_integration_branch_upstream,
)
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
from di_effect_tooling.repo.task_worktree.primary.repair import repair_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees
from di_effect_tooling.repo.task_worktree.support.bootstrap import ensure_linked_worktree
from di_effect_tooling.repo.task_worktree.support.models import LinkedWorktreeBootstrapPlan
from di_effect_tooling.repo.task_worktree.support.runtime import LinkedWorktreeBootstrapRuntime

# ============================================================================
# Public API
# ============================================================================


@frozen
class IntegrationWorktreeBootstrapResult:
    """Structured result for one integration-worktree bootstrap cycle."""

    integration_branch: str
    worktree_branch: str
    worktree_path: Path
    created: bool
    reused_existing: bool
    primary_status: PrimaryWorktreeStatus


def ensure_integration_worktree(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    repair_primary: bool = True,
) -> IntegrationWorktreeBootstrapResult:
    """Create or reuse the canonical integration worktree for the primary branch."""
    worktree_branch = normalize_integration_worktree_branch_name(expected_primary_branch)
    integration_branch = worktree_branch.split('/', 1)[1]

    def _resolve_default_target(primary_root: Path) -> Path:
        return build_default_integration_worktree_path(primary_root, integration_branch)

    def _build_add_command(
        primary_root: Path, resolved_target: Path, expected_branch: str
    ) -> List[str]:
        return build_integration_worktree_add_command(
            primary_root,
            branch_name=worktree_branch,
            target_path=resolved_target,
            integration_branch=expected_branch,
        )

    def _repair_upstream(primary_root: Path, expected_branch: str) -> None:
        repair_integration_branch_upstream(
            primary_root,
            branch_name=worktree_branch,
            expected_branch=expected_branch,
        )

    plan = LinkedWorktreeBootstrapPlan(
        worktree_branch=worktree_branch,
        branch_label='Integration branch',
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
        expected_branch=integration_branch,
        repair_primary=repair_primary,
        plan=plan,
        runtime=runtime,
    )
    return IntegrationWorktreeBootstrapResult(
        integration_branch=result.primary_status.expected_branch,
        worktree_branch=result.branch_name,
        worktree_path=result.worktree_path,
        created=result.created,
        reused_existing=result.reused_existing,
        primary_status=result.primary_status,
    )
