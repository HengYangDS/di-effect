"""Task-worktree project-local MCP config synchronization.

Responsibility: sync repo-local AI client MCP configs inside a task worktree.
Usage: import from post-create orchestration.
Boundary: MCP config sync only; checkout-time convergence and payload rendering live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.task_worktree.post_create.environment import (
    build_post_create_command_env,
)

# ============================================================================
# Public API
# ============================================================================


def sync_project_local_mcp_configs(
    worktree_root: Path,
    *,
    ensure_venv: bool = False,
    env: Optional[Mapping[str, str]] = None,
) -> None:
    """Sync project-local AI and Junie MCP configs inside one task worktree."""
    extra_args: Tuple[str, ...] = ()
    if ensure_venv:
        extra_args = ('--ensure-venv',)
    command = build_required_command_plane_tool_command(
        'workspace.mcp.sync-local-clients',
        '--profile',
        authoritative_repo_local_profile(),
        *extra_args,
    )
    result = run_command(
        command,
        cwd=worktree_root,
        env=build_post_create_command_env(worktree_root, env),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'sync project-local MCP configs in {worktree_root.as_posix()}',
    )
