"""Commit planning for control-plane git commits.

Responsibility: Build commit candidate plans from git status and config.
Usage: Call build_commit_plan(...) during commit workflows.
Boundary: Does not stage or commit changes; reads git status only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_cli.control_plane.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.control_plane.git.diff import git_count_file_lines
from di_effect_cli.control_plane.git.diff import git_diff_numstat
from di_effect_cli.control_plane.git.status import git_status_entries
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.coordination import build_coordination_state
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_Payload = Dict[str, DynamicValue]

# ============================================================================
# Public API
# ============================================================================


def build_commit_plan(
    task_data: Optional[_Payload],
    config: _Payload,
    *,
    task_id: str = '',
    tasks: Optional[Dict[str, _Payload]] = None,
    leases: Optional[Dict[str, _Payload]] = None,
    root: Optional[object] = None,
) -> Tuple[Optional[Dict[str, object]], Optional[str]]:
    """Build a commit plan from git status and config."""
    snapshot, snapshot_error = _collect_status_snapshot(task_data=task_data, root=root)
    if snapshot is None:
        return None, snapshot_error
    candidates, candidate_error = _candidate_paths(snapshot)
    if candidate_error:
        return None, candidate_error
    coordination_error = _coordination_validation_error(
        task_id=task_id,
        tasks=tasks,
        leases=leases,
        candidates=candidates,
    )
    if coordination_error:
        return None, coordination_error
    total_lines, size_error = _candidate_total_lines_with_limit(
        candidates=candidates,
        snapshot=snapshot,
        config=config,
    )
    if size_error:
        return None, size_error
    return {
        'entries': snapshot.entries,
        'entry_map': snapshot.entry_map,
        'candidates': candidates,
        'total_lines': total_lines,
    }, None


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _CommitStatusSnapshot:
    repo_root: Path
    entries: List[_Payload]
    entry_map: Dict[str, _Payload]
    task_files: Set[str]


def _collect_status_snapshot(
    *,
    task_data: Optional[_Payload],
    root: Optional[object],
) -> Tuple[Optional[_CommitStatusSnapshot], str]:
    if task_data is None:
        return None, 'Task context missing.'
    repo_root = _resolve_repo_root(root)
    entries = git_status_entries(cwd=repo_root)
    if not entries:
        return None, 'No git changes to commit.'
    task_files = {str(path) for path in task_data.get('files') or [] if str(path)}
    if not task_files:
        return None, 'Task files are empty. Record task.files before committing.'
    return (
        _CommitStatusSnapshot(
            repo_root=repo_root,
            entries=entries,
            entry_map=_entry_map(entries),
            task_files=task_files,
        ),
        '',
    )


def _entry_map(entries: List[_Payload]) -> Dict[str, _Payload]:
    entry_map: Dict[str, _Payload] = {}
    for entry in entries:
        path = str(entry.get('path') or '').strip()
        if path:
            entry_map[path] = entry
    return entry_map


def _candidate_paths(snapshot: _CommitStatusSnapshot) -> Tuple[List[str], str]:
    candidates = _matching_candidate_paths(snapshot.entries, snapshot.task_files)
    if not candidates:
        return [], 'No matching git changes for task files. Sync task files first.'
    untracked_scope_error = _untracked_scope_error(snapshot.entries, snapshot.task_files)
    if untracked_scope_error:
        return [], untracked_scope_error
    outside_scope = _outside_scope_paths(snapshot.entries, snapshot.task_files)
    if outside_scope:
        return [], f'Changes outside task.files: {_preview(outside_scope)}.'
    return _unique_paths(candidates + _untracked_paths(snapshot.entries)), ''


def _matching_candidate_paths(
    entries: List[_Payload],
    task_files: Set[str],
) -> List[str]:
    candidates: List[str] = []
    for entry in entries:
        path = str(entry.get('path') or '').strip()
        rename_from = str(entry.get('rename_from') or '').strip()
        if not path:
            continue
        if path in task_files or (rename_from and rename_from in task_files):
            candidates.append(path)
    return _unique_paths(candidates)


def _untracked_scope_error(entries: List[_Payload], task_files: Set[str]) -> str:
    outside_untracked = [path for path in _untracked_paths(entries) if path not in task_files]
    if not outside_untracked:
        return ''
    return f'Untracked files outside task scope: {_preview(outside_untracked)}. Add to task.files or clean them.'


def _untracked_paths(entries: List[_Payload]) -> List[str]:
    return [
        path
        for entry in entries
        if entry.get('untracked')
        for path in [str(entry.get('path') or '').strip()]
        if path
    ]


def _outside_scope_paths(entries: List[_Payload], task_files: Set[str]) -> List[str]:
    outside: List[str] = []
    for entry in entries:
        path = str(entry.get('path') or '').strip()
        rename_from = str(entry.get('rename_from') or '').strip()
        if not path:
            continue
        if path in task_files:
            continue
        if rename_from and rename_from in task_files:
            continue
        outside.append(path)
    return outside


def _coordination_validation_error(
    *,
    task_id: str,
    tasks: Optional[Dict[str, _Payload]],
    leases: Optional[Dict[str, _Payload]],
    candidates: List[str],
) -> str:
    if not task_id or tasks is None or leases is None:
        return ''
    coordination = build_coordination_state(tasks, leases)
    task_coordination = coordination['tasks'].get(task_id) or {}
    invalid_shared_error = _invalid_shared_ownership_error(task_coordination, candidates)
    if invalid_shared_error:
        return invalid_shared_error
    shared_owner_error = _shared_non_owner_error(coordination, task_coordination, candidates)
    if shared_owner_error:
        return shared_owner_error
    return _blocked_overlap_error(coordination, task_coordination, candidates, task_id)


def _invalid_shared_ownership_error(
    task_coordination: _Payload,
    candidates: List[str],
) -> str:
    invalid_candidates = [
        path
        for path in candidates
        if path in (task_coordination.get('invalid_shared_ownership_files') or [])
    ]
    if not invalid_candidates:
        return ''
    return f'Shared-file ownership invalid for: {_preview(invalid_candidates)}.'


def _shared_non_owner_error(
    coordination: _Payload,
    task_coordination: _Payload,
    candidates: List[str],
) -> str:
    shared_non_owner = [
        path
        for path in candidates
        if path in (task_coordination.get('non_owned_shared_files') or [])
    ]
    if not shared_non_owner:
        return ''
    owner_task_ids = sorted(
        {
            str(coordination['files'].get(path, {}).get('owner_task_id') or '').strip()
            for path in shared_non_owner
            if str(coordination['files'].get(path, {}).get('owner_task_id') or '').strip()
        }
    )
    owner_label = ', '.join(owner_task_ids) or 'another task'
    return f'Shared files owned by {owner_label}: {_preview(shared_non_owner)}. Only the shared-file owner task may commit them.'


def _blocked_overlap_error(
    coordination: _Payload,
    task_coordination: _Payload,
    candidates: List[str],
    task_id: str,
) -> str:
    blocked_paths: List[str] = []
    foreign_tasks: List[str] = []
    blocked_overlap_files = task_coordination.get('blocked_overlap_files') or []
    for path in candidates:
        if path not in blocked_overlap_files:
            continue
        active_foreign = _active_foreign_task_ids(coordination['files'].get(path) or {}, task_id)
        if not active_foreign:
            continue
        blocked_paths.append(path)
        for foreign_task_id in active_foreign:
            if foreign_task_id not in foreign_tasks:
                foreign_tasks.append(foreign_task_id)
    if not blocked_paths:
        return ''
    return 'Active overlap on {} with tasks: {}.'.format(
        _preview(blocked_paths),
        ', '.join(foreign_tasks),
    )


def _active_foreign_task_ids(file_report: _Payload, task_id: str) -> List[str]:
    return [
        foreign_task_id
        for foreign_task_id in file_report.get('active_task_ids') or []
        if foreign_task_id != task_id
    ]


def _candidate_total_lines_with_limit(
    *,
    candidates: List[str],
    snapshot: _CommitStatusSnapshot,
    config: _Payload,
) -> Tuple[int, str]:
    max_files = int(config.get('max_files') or 0)
    if max_files and len(candidates) > max_files:
        return 0, f'Too many files to commit ({len(candidates)} > {max_files}).'
    max_lines = int(config.get('max_lines') or 0)
    total_lines = _candidate_total_lines(
        candidates=candidates, snapshot=snapshot, max_lines=max_lines
    )
    if max_lines and total_lines > max_lines:
        return total_lines, f'Too many lines changed ({total_lines} > {max_lines}).'
    return total_lines, ''


def _candidate_total_lines(
    *,
    candidates: List[str],
    snapshot: _CommitStatusSnapshot,
    max_lines: int,
) -> int:
    if not max_lines:
        return 0
    total_lines = 0
    stats = git_diff_numstat(candidates, cwd=snapshot.repo_root)
    for path in candidates:
        entry = snapshot.entry_map.get(path) or {}
        if entry.get('untracked'):
            total_lines += git_count_file_lines(snapshot.repo_root / path)
            continue
        added, deleted = stats.get(path, (0, 0))
        if added is None or deleted is None:
            total_lines += git_count_file_lines(snapshot.repo_root / path)
            continue
        total_lines += int(added) + int(deleted)
    return total_lines


def _unique_paths(paths: List[str]) -> List[str]:
    return list(dict.fromkeys(path for path in paths if path))


def _preview(items: List[str]) -> str:
    return ', '.join(sorted(items)[:OVERLAP_PREVIEW_LIMIT])


def _resolve_repo_root(root: Optional[object]) -> Path:
    if root is not None:
        return Path(str(root)).resolve()
    return Path(str(get_paths().root)).resolve()
