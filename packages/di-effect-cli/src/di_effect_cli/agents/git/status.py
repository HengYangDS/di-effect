"""control-plane git status helpers.

Responsibility: Parse git status output for control-plane automation.
Usage: Call git_status_entries()/git_status_files() for change lists.
Boundary: Uses git_run(); no higher-level policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.git.run import git_run
from di_effect_cli.agents.io.files import normalize_file_entry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_has_staged_changes',
    'git_is_clean',
    'git_status_entries',
    'git_status_files',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_ENTRY_PARTS = 3

# ============================================================================
# Public API
# ============================================================================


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
    entries: Optional[List[Dict[str, Any]]] = None, *, allow_untracked: bool = False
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

