"""Commit planning for ACP-2 git commits.

Responsibility: Build commit candidate plans from git status and config.
Usage: Call build_commit_plan(...) during commit workflows.
Boundary: Does not stage or commit changes; reads git status only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.git.diff import git_count_file_lines
from di_effect_cli.agents.git.diff import git_diff_numstat
from di_effect_cli.agents.git.status import git_status_entries
from di_effect_cli.agents.io.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_commit_plan',
]

# ============================================================================
# Public API
# ============================================================================


def build_commit_plan(  # noqa: C901, PLR0912, PLR0915
    task_data: Optional[Dict[str, Any]],
    config: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Build a commit plan from git status and config.

    Args:
        task_data (Optional[Dict[str, Any]]): Task metadata for file scoping.
        config (Dict[str, Any]): Git commit config.

    Returns:
        Tuple[Optional[Dict[str, Any]], Optional[str]]: Plan payload and error message.
    """
    if task_data is None:
        return None, 'Task context missing.'
    entries = git_status_entries()
    if not entries:
        return None, 'No git changes to commit.'
    entry_map: Dict[str, Dict[str, Any]] = {}
    changed_paths: List[str] = []
    for entry in entries:
        path = entry.get('path')
        if not path:
            continue
        entry_map[path] = entry
        changed_paths.append(path)
    task_files = task_data.get('files') or []
    candidates: List[str] = []
    if task_files:
        task_file_set = set(task_files)
        for entry in entries:
            path = entry.get('path')
            if not path:
                continue
            if path in task_file_set or entry.get('rename_from') in task_file_set:
                candidates.append(path)
    else:
        candidates = list(changed_paths)
    candidates = [item for item in candidates if item]
    candidates = list(dict.fromkeys(candidates))
    auto_include_unrelated = bool(config.get('auto_include_unrelated'))
    auto_include_untracked = bool(config.get('auto_include_untracked'))
    if not candidates:
        return None, 'No matching git changes for task files. Sync task files first.'
    untracked = [entry['path'] for entry in entries if entry.get('untracked')]
    if untracked:
        if auto_include_untracked:
            candidates.extend(untracked)
            candidates = list(dict.fromkeys(candidates))
        elif not config.get('allow_untracked'):
            preview = ', '.join(sorted(untracked)[:OVERLAP_PREVIEW_LIMIT])
            return (
                None,
                'Untracked files present: {0}. Add them or enable allow_untracked.'.format(preview),
            )
    if config.get('require_clean'):
        allowed = set(candidates)
        outside: List[str] = []
        for entry in entries:
            path = entry.get('path')
            if not path or path in allowed:
                continue
            if entry.get('untracked') and (config.get('allow_untracked') or auto_include_untracked):
                continue
            outside.append(path)
        if outside:
            if auto_include_unrelated:
                candidates.extend(outside)
                candidates = list(dict.fromkeys(candidates))
            else:
                preview = ', '.join(sorted(outside)[:OVERLAP_PREVIEW_LIMIT])
                return None, 'Unrelated git changes present: {0}.'.format(preview)
    max_files = int(config.get('max_files') or 0)
    if max_files and len(candidates) > max_files:
        return (
            None,
            'Too many files to commit ({0} > {1}).'.format(len(candidates), max_files),
        )
    max_lines = int(config.get('max_lines') or 0)
    total_lines = 0
    if max_lines:
        stats = git_diff_numstat(candidates)
        for path in candidates:
            entry = entry_map.get(path) or {}
            if entry.get('untracked'):
                total_lines += git_count_file_lines(get_paths().root / path)
                continue
            added, deleted = stats.get(path, (0, 0))
            if added is None or deleted is None:
                total_lines = max_lines + 1
                break
            total_lines += int(added) + int(deleted)
        if total_lines > max_lines:
            return (
                None,
                'Too many lines changed ({0} > {1}).'.format(total_lines, max_lines),
            )
    return {
        'entries': entries,
        'entry_map': entry_map,
        'candidates': candidates,
        'total_lines': total_lines,
    }, None
