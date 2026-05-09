"""Canonical operator command strings for task closeout flows.

Responsibility: define stable user-facing commands for proof, closeout,
handoff, retirement, promotion, and replay guidance across task-closeout
surfaces.
Usage: import from control-plane closeout derivation and repo closeout audit
surfaces when emitting actionable remediation.
Boundary: string shaping only; no subprocess execution, git inspection, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Public API
# ============================================================================


def kernel_convergence_close_first_command() -> str:
    """Return the canonical kernel-convergence close-first proof command."""
    return build_command_plane_tool_text('test.run', '--kernel-convergence-close-first')


def task_branch_closeout_command(branch_name: str) -> str:
    """Return the canonical task-branch closeout command for one branch."""
    branch = str(branch_name or '').strip()
    if not branch:
        return ''
    return build_command_plane_tool_text('repo.task-branch.closeout', branch, '[--delete]')


def task_worktree_retire_landed_command(branch_name: str) -> str:
    """Return the canonical landed-task-worktree retirement command."""
    branch = str(branch_name or '').strip()
    if not branch:
        return ''
    return build_command_plane_tool_text(
        'repo.task-worktree.retire-landed',
        branch,
        '[--delete]',
    )


def task_worktree_handoff_command(branch_name: str) -> str:
    """Return the canonical task-worktree handoff command."""
    branch = str(branch_name or '').strip()
    if not branch:
        return ''
    return build_command_plane_tool_text('repo.task-worktree.handoff', branch)


def task_branch_promote_preserved_worktree_command(branch_name: str) -> str:
    """Return the canonical preserved-worktree promotion command."""
    branch = str(branch_name or '').strip()
    if not branch:
        return ''
    return build_command_plane_tool_text(
        'repo.task-branch.promote-preserved-worktree',
        branch,
        '[--branch <task/*>]',
        '[--delete]',
    )


def task_branch_probe_replay_command(branch_name: str) -> str:
    """Return the canonical replay-probe command."""
    branch = str(branch_name or '').strip()
    if not branch:
        return ''
    return build_command_plane_tool_text('repo.task-branch.probe-replay', branch)
