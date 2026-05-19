"""Control-plane git command runner.

Responsibility: Execute git commands with control-plane repo context.
Usage: Use git_run() as the base for other git helpers.
Boundary: No interpretation of git output.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from subprocess import CompletedProcess

from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_tooling.process.commands.execution.run import run_command

# ============================================================================
# Types and Constants
# ============================================================================

_GIT_BIN = shutil.which('git') or 'git'

# ============================================================================
# Public API
# ============================================================================


def git_run(
    args: list[str],
    *,
    cwd: object | None = None,
    paths: object | None = None,
) -> CompletedProcess | None:
    """Run a git command and return the completed process."""
    try:
        return run_command(
            [_GIT_BIN, *args],
            cwd=_resolve_git_cwd(cwd=cwd, paths=paths),
            capture_output=True,
            check=False,
        )
    except (OSError, ValueError):
        return None


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_git_cwd(*, cwd: object | None, paths: object | None) -> object:
    if cwd is not None:
        return cwd
    if paths is not None:
        root = getattr(paths, 'root', None) or getattr(paths, 'checkout_root', None)
        if root is not None:
            return root
    return get_paths().root
