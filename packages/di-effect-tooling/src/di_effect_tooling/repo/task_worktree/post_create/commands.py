"""Task-worktree post-create command execution.

Responsibility: initialize control-plane runtime and apply the tracked IDE template inside a task worktree.
Usage: import from post-create control flows and focused post-create command tests.
Boundary: shell command execution only; launcher resolution lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command_text
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Public API
# ============================================================================


def initialize_control_plane_runtime(
    worktree_root: Path,
    *,
    python_executable: str = sys.executable,
    env: Optional[Mapping[str, str]] = None,
) -> None:
    """Initialize the shared control-plane runtime in one task worktree."""
    result = run_command(
        build_control_plane_cli_command('init', python_executable=python_executable),
        cwd=worktree_root,
        env=_command_env(worktree_root, env),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'initialize control-plane runtime in {worktree_root.as_posix()}',
    )


def control_plane_init_command_text() -> str:
    """Return the canonical control-plane initialization command text."""
    return build_control_plane_cli_command_text('init')


def apply_ide_template(
    worktree_root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> None:
    """Apply the tracked PyCharm template inside one task worktree."""
    command = build_required_command_plane_tool_command(
        'workspace.ide.apply',
        '--ide-dir',
        '.idea',
    )
    result = run_command(
        command,
        cwd=worktree_root,
        env=_command_env(worktree_root, env),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'apply PyCharm template in {worktree_root.as_posix()}',
    )


def sync_project_local_mcp_configs(
    worktree_root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> None:
    """Sync project-local AI and Junie MCP configs inside one task worktree."""
    profile = authoritative_repo_local_profile()
    command = build_required_command_plane_tool_command(
        'workspace.mcp.sync-local-clients',
        '--profile',
        profile,
        '--ensure-venv',
    )
    result = run_command(
        command,
        cwd=worktree_root,
        env=_command_env(worktree_root, env),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'sync project-local MCP configs in {worktree_root.as_posix()}',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _command_env(worktree_root: Path, env: Optional[Mapping[str, str]]) -> Dict[str, str]:
    command_env = apply_pythonpath(
        env=dict(env) if env is not None else None,
        root=worktree_root,
        bind_current_python=False,
    )
    command_env['DI_EFFECT_REPO_ROOT'] = str(worktree_root)
    command_env.pop('DI_EFFECT_PYTHON', None)
    return command_env
