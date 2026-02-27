"""ACP-2 git helpers."""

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

from scripts.agents.core.files import _normalize_file_entry
from scripts.agents.core.paths import _paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_git_checkout_branch',
    '_git_count_file_lines',
    '_git_current_branch',
    '_git_diff_numstat',
    '_git_has_staged_changes',
    '_git_is_clean',
    '_git_run',
    '_git_status_entries',
    '_git_status_files',
    '_normalize_branch_name',
]

# ============================================================================
# Config
# ============================================================================

MIN_ENTRY_PARTS = 3
MIN_DIFF_PARTS = 3

# ============================================================================
# Helpers
# ============================================================================


def _git_run(args: List[str]) -> Optional[subprocess.CompletedProcess]:
    try:
        return subprocess.run(
            ['git', *args],
            cwd=str(_paths().root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError):
        return None


def _git_status_entries() -> List[Dict[str, Any]]:
    result = _git_run(['status', '--porcelain', '-z'])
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
        if len(entry) < MIN_ENTRY_PARTS:
            continue
        status = entry[:2]
        payload = entry[3:]
        rename_from = None
        if ('R' in status or 'C' in status) and idx < len(parts) and parts[idx]:
            rename_from = _normalize_file_entry(payload)
            payload = parts[idx]
            idx += 1
        normalized = _normalize_file_entry(payload)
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


def _git_status_files() -> List[str]:
    entries = _git_status_entries()
    files: List[str] = []
    seen = set()
    for entry in entries:
        path = entry.get('path')
        if not path or path in seen:
            continue
        seen.add(path)
        files.append(path)
    return files


def _git_is_clean(
    entries: Optional[List[Dict[str, Any]]] = None, allow_untracked: bool = False
) -> bool:
    if entries is None:
        entries = _git_status_entries()
    for entry in entries:
        if entry.get('untracked') and allow_untracked:
            continue
        return False
    return True


def _git_has_staged_changes() -> bool:
    result = _git_run(['diff', '--cached', '--name-only', '-z'])
    if not result or result.returncode != 0:
        return False
    return bool(result.stdout.strip('\x00'))


def _git_current_branch() -> Optional[str]:
    result = _git_run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if not result or result.returncode != 0:
        return None
    value = result.stdout.strip()
    return value or None


def _git_branch_exists(branch: str) -> bool:
    result = _git_run(['show-ref', '--verify', '--quiet', 'refs/heads/{0}'.format(branch)])
    return bool(result and result.returncode == 0)


def _normalize_branch_name(value: str) -> str:
    safe = re.sub(r'[^A-Za-z0-9._-]+', '-', value.strip())
    safe = re.sub(r'-{2,}', '-', safe).strip('-')
    return safe or 'work'


def _git_checkout_branch(branch: str) -> bool:
    if _git_branch_exists(branch):
        result = _git_run(['checkout', branch])
    else:
        result = _git_run(['checkout', '-b', branch])
    return bool(result and result.returncode == 0)


def _git_diff_numstat(paths: List[str]) -> Dict[str, Tuple[Optional[int], Optional[int]]]:
    if not paths:
        return {}
    result = _git_run(['diff', '--numstat', '--', *paths])
    if not result or result.returncode != 0:
        return {}
    stats: Dict[str, Tuple[Optional[int], Optional[int]]] = {}
    for line in result.stdout.splitlines():
        parts = line.split('\t', 2)
        if len(parts) < MIN_DIFF_PARTS:
            continue
        added_raw, deleted_raw, path = parts[0], parts[1], _normalize_file_entry(parts[2])
        try:
            added = int(added_raw)
            deleted = int(deleted_raw)
        except ValueError:
            added = None
            deleted = None
        stats[path] = (added, deleted)
    return stats


def _git_count_file_lines(path: Path) -> int:
    try:
        data = path.read_bytes()
    except OSError:
        return 0
    if not data:
        return 0
    return data.count(b'\n') + 1
