"""Shared linked-worktree bootstrap control helpers.

Responsibility: coordinate canonical linked-worktree bootstrap over shared plan, runtime, and path helpers.
Usage: import from task and integration worktree control modules.
Boundary: bootstrap orchestration only; branch-specific planning and upstream hygiene stay in caller modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_worktree.linked_checkout.models import LinkedWorktreeBootstrapPlan
from di_effect_tooling.repo.task_worktree.linked_checkout.models import (
    LinkedWorktreeBootstrapResult,
)
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import (
    assert_active_worktree_target_available,
)
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import find_active_branch_worktree
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import same_path
from di_effect_tooling.repo.task_worktree.linked_checkout.runtime import (
    LinkedWorktreeBootstrapRuntime,
)
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus

# ============================================================================
# Types and Constants
# ============================================================================

_CommandRunner = Callable[..., object]

# ============================================================================
# Definition Bindings
# ============================================================================

_PrimaryStatusResolver = Callable[..., PrimaryWorktreeStatus]

# ============================================================================
# Public API
# ============================================================================


def resolve_bootstrap_primary_status(
    root: Path,
    *,
    current_root: Path | None,
    expected_branch: str | None,
    repair_primary: bool,
    repair_primary_worktree: _PrimaryStatusResolver,
    evaluate_primary_worktree: _PrimaryStatusResolver,
) -> PrimaryWorktreeStatus:
    """Return the primary-worktree status for one linked-worktree bootstrap cycle."""
    if repair_primary:
        return repair_primary_worktree(
            root,
            current_root=current_root,
            expected_branch=expected_branch,
        )
    return evaluate_primary_worktree(
        root,
        current_root=current_root,
        expected_branch=expected_branch,
    )


def ensure_linked_worktree(
    root: Path,
    *,
    current_root: Path | None,
    target_path: Path | None,
    expected_branch: str | None,
    repair_primary: bool,
    plan: LinkedWorktreeBootstrapPlan,
    runtime: LinkedWorktreeBootstrapRuntime,
) -> LinkedWorktreeBootstrapResult:
    """Create or reuse one linked worktree for a branch-specific bootstrap flow."""
    status = resolve_bootstrap_primary_status(
        root,
        current_root=current_root,
        expected_branch=expected_branch,
        repair_primary=repair_primary,
        repair_primary_worktree=runtime.repair_primary_worktree,
        evaluate_primary_worktree=runtime.evaluate_primary_worktree,
    )
    primary_root = status.primary_worktree.path
    runtime.prune_worktrees(primary_root)
    worktrees = runtime.list_worktrees(primary_root)
    resolved_target = (
        Path(target_path).resolve()
        if target_path is not None
        else plan.resolve_default_target(primary_root).resolve()
    )
    existing_worktree = find_active_branch_worktree(worktrees, plan.worktree_branch)
    if existing_worktree is not None:
        if target_path is not None:
            _assert_non_conflicting_branch_target(
                branch_label=plan.branch_label,
                branch_name=plan.worktree_branch,
                existing_path=existing_worktree.path,
                target_path=resolved_target,
            )
        plan.repair_branch_upstream(primary_root, status.expected_branch)
        return LinkedWorktreeBootstrapResult(
            branch_name=plan.worktree_branch,
            worktree_path=existing_worktree.path.resolve(),
            created=False,
            reused_existing=True,
            primary_status=resolve_bootstrap_primary_status(
                primary_root,
                current_root=current_root,
                expected_branch=status.expected_branch,
                repair_primary=repair_primary,
                repair_primary_worktree=runtime.repair_primary_worktree,
                evaluate_primary_worktree=runtime.evaluate_primary_worktree,
            ),
        )
    assert_active_worktree_target_available(worktrees, resolved_target)
    _run_worktree_add(
        primary_root,
        command=plan.build_add_command(primary_root, resolved_target, status.expected_branch),
        command_runner=runtime.command_runner,
    )
    plan.repair_branch_upstream(primary_root, status.expected_branch)
    return LinkedWorktreeBootstrapResult(
        branch_name=plan.worktree_branch,
        worktree_path=resolved_target,
        created=True,
        reused_existing=False,
        primary_status=resolve_bootstrap_primary_status(
            primary_root,
            current_root=current_root,
            expected_branch=status.expected_branch,
            repair_primary=repair_primary,
            repair_primary_worktree=runtime.repair_primary_worktree,
            evaluate_primary_worktree=runtime.evaluate_primary_worktree,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _assert_non_conflicting_branch_target(
    *,
    branch_label: str,
    branch_name: str,
    existing_path: Path,
    target_path: Path,
) -> None:
    if same_path(existing_path, target_path):
        return
    message = f'{branch_label} {branch_name} is already checked out at {existing_path.as_posix()}; refusing conflicting target {target_path.as_posix()}.'
    raise RuntimeError(message)


def _run_worktree_add(
    root: Path,
    *,
    command: list[str],
    command_runner: _CommandRunner,
) -> None:
    result = command_runner(
        command,
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, 'run git worktree add')
