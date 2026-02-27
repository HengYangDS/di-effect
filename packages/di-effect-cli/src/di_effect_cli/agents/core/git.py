"""ACP-2 git helpers.

Responsibility: Provide git status, diff, and branch operations for ACP-2 automation.
Usage: Call git_status_entries()/git_status_files() for changes and git_run() for raw commands.
Boundary: Only shells out to git; does not interpret ACP-2 task semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import subprocess
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.core.files import normalize_file_entry
from di_effect_cli.agents.core.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_branch_exists',
    'git_checkout_branch',
    'git_count_file_lines',
    'git_current_branch',
    'git_diff_numstat',
    'git_has_staged_changes',
    'git_is_clean',
    'git_run',
    'git_status_entries',
    'git_status_files',
    'normalize_branch_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_ENTRY_PARTS = 3
_MIN_DIFF_PARTS = 3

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


def git_status_entries() -> List[Dict[str, Any]]:
    """Return parsed git status entries for the repo.

    Returns:
        List[Dict[str, Any]]: Parsed git status entries.
    """
    result = git_run(['status', '--porcelain', '-z'])
    if not result or result.returncode != 0:
        return []
    data = result.stdout
    if not data:
        return []
    entries: List[Dict[str, Any]] = []
    parts = data.split('\x00')
    idx = 0
    while idx < len(parts):
        entry = parts[idx]
        idx += 1
        if not entry:
            continue
        if len(entry) < _MIN_ENTRY_PARTS:
            continue
        status = entry[:2]
        payload = entry[3:]
        rename_from = None
        if ('R' in status or 'C' in status) and idx < len(parts) and parts[idx]:
            rename_from = normalize_file_entry(payload)
            payload = parts[idx]
            idx += 1
        normalized = normalize_file_entry(payload)
        if not normalized:
            continue
        staged = status[0] not in (' ', '?')
        unstaged = status[1] not in (' ', '?')
        untracked = status == '??'
        entries.append(
            {
                'path': normalized,
                'status': status,
                'staged': staged,
                'unstaged': unstaged,
                'untracked': untracked,
                'rename_from': rename_from,
            }
        )
    return entries


def git_status_files() -> List[str]:
    """Return unique file paths from git status.

    Returns:
        List[str]: Unique file paths.
    """
    entries = git_status_entries()
    files: List[str] = []
    seen = set()
    for entry in entries:
        path = entry.get('path')
        if not path or path in seen:
            continue
        seen.add(path)
        files.append(path)
    return files


def git_is_clean(
    entries: Optional[List[Dict[str, Any]]] = None, allow_untracked: bool = False
) -> bool:
    """Return True when git status has no changes.

    Args:
        entries (Optional[List[Dict[str, Any]]]): Optional status entries to inspect.
        allow_untracked (bool): Whether to ignore untracked files.

    Returns:
        bool: True when the repo is clean.
    """
    if entries is None:
        entries = git_status_entries()
    for entry in entries:
        if entry.get('untracked') and allow_untracked:
            continue
        return False
    return True


def git_has_staged_changes() -> bool:
    """Return True when the git index has staged changes.

    Returns:
        bool: True when staged changes are present.
    """
    result = git_run(['diff', '--cached', '--name-only', '-z'])
    if not result or result.returncode != 0:
        return False
    return bool(result.stdout.strip('\x00'))


def git_current_branch() -> Optional[str]:
    """Return the current git branch name.

    Returns:
        Optional[str]: Current branch name or None when unavailable.
    """
    result = git_run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if not result or result.returncode != 0:
        return None
    value = result.stdout.strip()
    return value or None


def git_branch_exists(branch: str) -> bool:
    """Return True when the branch exists locally.

    Args:
        branch (str): Branch name to check.

    Returns:
        bool: True when the branch exists locally.
    """
    result = git_run(['show-ref', '--verify', '--quiet', 'refs/heads/{0}'.format(branch)])
    return bool(result and result.returncode == 0)


def normalize_branch_name(value: str) -> str:
    """Normalize a branch name segment for safe git usage.

    Args:
        value (str): Raw branch name segment.

    Returns:
        str: Normalized branch name segment.
    """
    safe = re.sub(r'[^A-Za-z0-9._-]+', '-', value.strip())
    safe = re.sub(r'-{2,}', '-', safe).strip('-')
    return safe or 'work'


def git_checkout_branch(branch: str) -> bool:
    """Checkout or create the specified branch.

    Args:
        branch (str): Branch name to checkout.

    Returns:
        bool: True when checkout succeeds.
    """
    if git_branch_exists(branch):
        result = git_run(['checkout', branch])
    else:
        result = git_run(['checkout', '-b', branch])
    return bool(result and result.returncode == 0)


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
