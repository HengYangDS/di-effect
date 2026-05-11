"""Control-plane git status helpers.

Responsibility: Parse git status output for control-plane automation.
Usage: Call git_status_entries()/git_status_files() for change lists.
Boundary: Uses git_run(); no higher-level policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.git.run import git_run
from di_effect_cli.control_plane.io.files import normalize_file_entry
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_ENTRY_PARTS = 3

# ============================================================================
# Public API
# ============================================================================


def git_status_entries(*, cwd: Optional[object] = None) -> List[Dict[str, object]]:
    """Return parsed git status entries for the repo."""
    result = git_run(['status', '--porcelain', '-z'], cwd=cwd)
    if result is None or not command_ok(result):
        return []
    data = command_stdout(result)
    if not data:
        return []
    entries: List[Dict[str, object]] = []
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


def git_status_files(*, cwd: Optional[object] = None) -> List[str]:
    """Return unique file paths from git status."""
    entries = git_status_entries(cwd=cwd)
    files: List[str] = []
    seen = set()
    for entry in entries:
        path = str(entry.get('path') or '').strip()
        if not path or path in seen:
            continue
        seen.add(path)
        files.append(path)
    return files


def git_is_clean(
    entries: Optional[List[Dict[str, object]]] = None,
    *,
    allow_untracked: bool = False,
    cwd: Optional[object] = None,
) -> bool:
    """Return True when git status has no changes."""
    if entries is None:
        entries = git_status_entries(cwd=cwd)
    for entry in entries:
        if entry.get('untracked') and allow_untracked:
            continue
        return False
    return True


def git_has_staged_changes(*, cwd: Optional[object] = None) -> bool:
    """Return True when the git index has staged changes."""
    result = git_run(['diff', '--cached', '--name-only', '-z'], cwd=cwd)
    if result is None or not command_ok(result):
        return False
    return bool(command_stdout(result).strip('\x00'))
