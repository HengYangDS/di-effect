"""control-plane git diff helpers.

Responsibility: Provide diff stats and file line counts for control-plane automation.
Usage: Call git_diff_numstat()/git_count_file_lines() when evaluating commit scope.
Boundary: Uses git_run(); no policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.git.run import git_run
from di_effect_cli.agents.io.files import normalize_file_entry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_count_file_lines',
    'git_diff_numstat',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_DIFF_PARTS = 3

# ============================================================================
# Public API
# ============================================================================


def git_diff_numstat(paths: List[str]) -> Dict[str, Tuple[Optional[int], Optional[int]]]:
    """Return added/deleted line counts for paths from git diff --numstat.

    Args:
        paths (List[str]): Paths to include in the diff.

    Returns:
        Dict[str, Tuple[Optional[int], Optional[int]]]: Path-to-(added, deleted) map.
    """
    if not paths:
        return {}
    result = git_run(['diff', '--numstat', '--', *paths])
    if not result or result.returncode != 0:
        return {}
    stats: Dict[str, Tuple[Optional[int], Optional[int]]] = {}
    for line in result.stdout.splitlines():
        parts = line.split('\t', 2)
        if len(parts) < _MIN_DIFF_PARTS:
            continue
        added_raw, deleted_raw, path = parts[0], parts[1], normalize_file_entry(parts[2])
        try:
            added = int(added_raw)
            deleted = int(deleted_raw)
        except ValueError:
            added = None
            deleted = None
        stats[path] = (added, deleted)
    return stats


def git_count_file_lines(path: Path) -> int:
    """Return the line count for a file on disk.

    Args:
        path (Path): File path to count.

    Returns:
        int: Line count for the file.
    """
    try:
        data = path.read_bytes()
    except OSError:
        return 0
    if not data:
        return 0
    return data.count(b'\n') + 1

