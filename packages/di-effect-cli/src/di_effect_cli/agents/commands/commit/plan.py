"""Commit planning for control-plane git commits.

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
from di_effect_cli.agents.state.coordination import build_coordination_state

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_commit_plan',
]

# ============================================================================
# Public API
# ============================================================================


def build_commit_plan(  # noqa: C901, PLR0911, PLR0912, PLR0915
    task_data: Optional[Dict[str, Any]],
    config: Dict[str, Any],
    *,
    task_id: str = '',
    tasks: Optional[Dict[str, Dict[str, Any]]] = None,
    claims: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Build a commit plan from git status and config.

    Args:
        task_data (Optional[Dict[str, Any]]): Task metadata for file scoping.
        config (Dict[str, Any]): Git commit config.
        task_id (str): Task identifier for coordination checks.
        tasks (Optional[Dict[str, Dict[str, Any]]]): Full task mapping for overlap analysis.
        claims (Optional[Dict[str, Dict[str, Any]]]): Claim mapping for active-overlap checks.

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
    task_files_set = set(task_files)
    if not task_files_set:
        return None, 'Task files are empty. Record task.files before committing.'
    candidates: List[str] = []
    for entry in entries:
        path = entry.get('path')
        if not path:
            continue
        rename_from = entry.get('rename_from')
        if path in task_files_set or (rename_from and rename_from in task_files_set):
            candidates.append(path)
    candidates = [item for item in candidates if item]
    candidates = list(dict.fromkeys(candidates))
    if not candidates:
        return None, 'No matching git changes for task files. Sync task files first.'

    untracked = [entry['path'] for entry in entries if entry.get('untracked')]
    if untracked:
        outside_untracked = [path for path in untracked if path not in task_files_set]
        if outside_untracked:
            preview = ', '.join(sorted(outside_untracked)[:OVERLAP_PREVIEW_LIMIT])
            return (
                None,
                'Untracked files outside task scope: {0}. Add to task.files or clean them.'.format(
                    preview
                ),
            )
        candidates.extend(untracked)
        candidates = list(dict.fromkeys(candidates))

    # Enforce strict subset: every changed path must belong to task.files
    outside: List[str] = []
    for entry in entries:
        path = entry.get('path')
        if not path:
            continue
        rename_from = entry.get('rename_from')
        if path in task_files_set:
            continue
        if rename_from and rename_from in task_files_set:
            continue
        if entry.get('untracked') and path in task_files_set:
            continue
        outside.append(path)
    if outside:
        preview = ', '.join(sorted(outside)[:OVERLAP_PREVIEW_LIMIT])
        return None, 'Changes outside task.files: {0}.'.format(preview)
    if task_id and tasks is not None and claims is not None:
        coordination = build_coordination_state(tasks, claims)
        task_coordination = coordination['tasks'].get(task_id) or {}
        invalid_candidates = [
            path
            for path in candidates
            if path in (task_coordination.get('invalid_shared_ownership_files') or [])
        ]
        if invalid_candidates:
            return (
                None,
                'Shared-file ownership invalid for: {0}.'.format(_preview(invalid_candidates)),
            )
        shared_non_owner = [
            path
            for path in candidates
            if path in (task_coordination.get('non_owned_shared_files') or [])
        ]
        if shared_non_owner:
            owner_task_ids = sorted(
                {
                    str(coordination['files'].get(path, {}).get('owner_task_id') or '').strip()
                    for path in shared_non_owner
                    if str(coordination['files'].get(path, {}).get('owner_task_id') or '').strip()
                }
            )
            owner_label = ', '.join(owner_task_ids) or 'another task'
            return (
                None,
                'Shared files owned by {0}: {1}. Only the shared-file owner task may commit them.'.format(
                    owner_label,
                    _preview(shared_non_owner),
                ),
            )
        blocked_active_candidates: List[str] = []
        foreign_tasks: List[str] = []
        for path in candidates:
            if path not in (task_coordination.get('blocked_overlap_files') or []):
                continue
            file_report = coordination['files'].get(path) or {}
            active_foreign = [
                foreign_task_id
                for foreign_task_id in file_report.get('active_task_ids') or []
                if foreign_task_id != task_id
            ]
            if not active_foreign:
                continue
            blocked_active_candidates.append(path)
            for foreign_task_id in active_foreign:
                if foreign_task_id not in foreign_tasks:
                    foreign_tasks.append(foreign_task_id)
        if blocked_active_candidates:
            return (
                None,
                'Active overlap on {0} with tasks: {1}.'.format(
                    _preview(blocked_active_candidates),
                    ', '.join(foreign_tasks),
                ),
            )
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
                total_lines += git_count_file_lines(get_paths().root / path)
                continue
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


def _preview(items: List[str]) -> str:
    return ', '.join(sorted(items)[:OVERLAP_PREVIEW_LIMIT])
