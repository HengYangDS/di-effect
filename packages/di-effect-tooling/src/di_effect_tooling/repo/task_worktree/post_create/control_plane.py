"""Task-worktree control-plane runtime initialization.

Responsibility: initialize the shared control-plane runtime inside a task worktree.
Usage: import from post-create orchestration and recovery guidance renderers.
Boundary: control-plane initialization only; MCP, IDE, and launcher behavior live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command_text
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_worktree.post_create.environment import (
    build_post_create_command_env,
)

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
        env=build_post_create_command_env(worktree_root, env),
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
