"""ACP-2 git command runner.

Responsibility: Execute git commands with ACP-2 repo context.
Usage: Use git_run() as the base for other git helpers.
Boundary: No interpretation of git output.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from typing import List
from typing import Optional

from di_effect_cli.agents.io.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_run',
]

# ============================================================================
# Types and Constants
# ============================================================================

_GIT_BIN = shutil.which('git') or 'git'

# ============================================================================
# Public API
# ============================================================================


def git_run(args: List[str]) -> Optional[subprocess.CompletedProcess]:
    """Run a git command and return the completed process.

    Args:
        args (List[str]): Git arguments to execute.

    Returns:
        Optional[subprocess.CompletedProcess]: Completed process or None on failure.
    """
    try:
        return subprocess.run(  # noqa: S603 - args are internal ACP-2 git invocations
            [_GIT_BIN, *args],
            cwd=str(get_paths().root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError):
        return None
