"""DocOS git-history helpers."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from datetime import date
from pathlib import Path
from typing import Callable
from typing import Optional

from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

LastModifiedResolver = Callable[[str, Path], Optional[date]]

# ============================================================================
# Public API
# ============================================================================


def resolve_git_last_modified_date(path: str, root: Path) -> Optional[date]:
    """Return the last committed modification date for one repo-relative path."""
    if shutil.which('git') is None:
        return None
    try:
        result = run_command(
            ['git', 'log', '-1', '--format=%cI', '--', path],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if command_exit_code(result) != 0:
        return None
    value = command_stdout(result).strip()
    if not value:
        return None
    try:
        return date_fromisoformat(value[:10])
    except ValueError:
        return None


def resolve_last_modified_resolver(
    resolver: Optional[LastModifiedResolver],
) -> LastModifiedResolver:
    """Return an explicit resolver or the default git-history resolver."""
    if resolver is not None:
        return resolver
    return resolve_git_last_modified_date
