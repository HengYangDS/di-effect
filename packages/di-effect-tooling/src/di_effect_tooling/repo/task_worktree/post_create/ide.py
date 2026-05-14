"""Task-worktree IDE template application.

Responsibility: apply tracked IDE workspace templates inside a task worktree.
Usage: import from post-create orchestration.
Boundary: IDE template command execution only; launcher discovery lives in launcher.py.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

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
        env=build_post_create_command_env(worktree_root, env),
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(
        result,
        f'apply PyCharm template in {worktree_root.as_posix()}',
    )
