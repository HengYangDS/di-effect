"""ACP-2 git command runner.

Responsibility: Execute git commands with ACP-2 repo context.
Usage: Use git_run() as the base for other git helpers.
Boundary: No interpretation of git output.
"""

# ============================================================================
# Imports
# ============================================================================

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
        return subprocess.run(
            ['git', *args],
            cwd=str(get_paths().root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError):
        return None
