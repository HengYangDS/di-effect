"""Task-worktree post-create orchestration.

Responsibility: run tracked post-create actions after a task worktree already exists.
Usage: import from task-worktree CLI surfaces or execution workflows.
Boundary: orchestration and the owner-local post-create result contract only; commands and
launcher behavior live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.task_worktree.post_create.control_plane import (
    initialize_control_plane_runtime,
)
from di_effect_tooling.repo.task_worktree.post_create.ide import apply_ide_template
from di_effect_tooling.repo.task_worktree.post_create.launcher import launch_pycharm
from di_effect_tooling.repo.task_worktree.post_create.launcher import resolve_pycharm_launcher
from di_effect_tooling.repo.task_worktree.post_create.mcp import sync_project_local_mcp_configs

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskWorktreePostCreateResult:
    """Structured outcome for one task-worktree post-create cycle."""

    control_plane_initialized: bool
    project_mcp_synced: bool
    ide_template_applied: bool
    pycharm_launched: bool
    launcher: Optional[str]


def run_post_create_actions(
    worktree_root: Path,
    *,
    ide_apply: bool = False,
    mcp_sync_local_clients: bool = False,
    mcp_ensure_venv: bool = False,
    open_pycharm: bool = False,
    pycharm_launcher: Optional[str] = None,
    python_executable: str = sys.executable,
    env: Optional[Mapping[str, str]] = None,
) -> TaskWorktreePostCreateResult:
    """Run tracked post-create actions for one task worktree."""
    initialize_control_plane_runtime(
        worktree_root,
        python_executable=python_executable,
        env=env,
    )
    project_mcp_synced = bool(mcp_sync_local_clients or mcp_ensure_venv)
    if project_mcp_synced:
        sync_project_local_mcp_configs(
            worktree_root,
            ensure_venv=mcp_ensure_venv,
            env=env,
        )
    ide_template_applied = False
    pycharm_launched = False
    launcher = None
    if ide_apply:
        apply_ide_template(
            worktree_root,
            env=env,
        )
        ide_template_applied = True
    if open_pycharm:
        launcher = resolve_pycharm_launcher(pycharm_launcher)
        launch_pycharm(launcher=launcher, worktree_root=worktree_root)
        pycharm_launched = True
    return TaskWorktreePostCreateResult(
        control_plane_initialized=True,
        project_mcp_synced=project_mcp_synced,
        ide_template_applied=ide_template_applied,
        pycharm_launched=pycharm_launched,
        launcher=launcher,
    )
