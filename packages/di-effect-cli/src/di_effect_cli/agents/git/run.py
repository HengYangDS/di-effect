"""control-plane git command runner.

Responsibility: Execute git commands with control-plane repo context.
Usage: Use git_run() as the base for other git helpers.
Boundary: No interpretation of git output.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from subprocess import CompletedProcess
from typing import List
from typing import Optional

from di_effect_cli.agents.io.paths import get_paths
from di_effect_tooling.process.commands import run_command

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


def git_run(args: List[str]) -> Optional[CompletedProcess]:
    """Run a git command and return the completed process.

    Args:
        args (List[str]): Git arguments to execute.

    Returns:
        Optional[CompletedProcess]: Completed process or None on failure.
    """
    try:
        return run_command(
            [_GIT_BIN, *args],
            cwd=get_paths().root,
            capture_output=True,
            check=False,
        )
    except (OSError, ValueError):
        return None

