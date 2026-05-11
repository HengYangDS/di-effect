"""Shared-worktree coordination helpers.

Responsibility: Classify overlapping task files for shared-worktree coordination.
Usage: Call build_coordination_state() from diagnostics, board, and commit planning.
Boundary: Pure analysis over task and lease mappings; no persistence or git access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name

# ============================================================================
# Public API
# ============================================================================


def build_coordination_state(
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Build shared-worktree coordination analysis for task files."""
    task_reports = _initial_task_reports(tasks)
    warnings = _collect_task_report_warnings(tasks, leases, task_reports)
    _apply_checkout_conflicts(leases, task_reports, warnings)
    file_reports = _build_file_reports(tasks, leases, task_reports, warnings)

    return {
        'tasks': task_reports,
        'files': file_reports,
        'warnings': warnings,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _append_unique(target: List[str], value: str) -> None:
    if value and value not in target:
        target.append(value)


def _initial_task_reports(tasks: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Return empty coordination reports keyed by task id."""
    return {task_id: _empty_task_report() for task_id in sorted(tasks)}


def _empty_task_report() -> Dict[str, Any]:
    """Return the default coordination report payload for one task."""
    return {
        'blocked_overlap_files': [],
        'invalid_shared_ownership_files': [],
        'owned_shared_files': [],
        'non_owned_shared_files': [],
        'foreign_active_overlap_task_ids': [],
        'foreign_active_shared_task_ids': [],
        'checkout_root': '',
        'checkout_branch': '',
        'checkout_kind': '',
        'expected_task_branch': '',
        'expected_checkout_root': '',
        'checkout_conflict_task_ids': [],
        'branch_mismatch': False,
    }


def _collect_task_report_warnings(
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Populate per-task checkout metadata and shared-file contract warnings."""
    warnings: List[str] = []
    for task_id in sorted(tasks):
        task = tasks[task_id]
        lease = leases.get(task_id) or {}
        report = task_reports[task_id]
        _populate_task_checkout_report(task_id, task, lease, report, warnings)
        _append_task_shared_file_contract_warnings(task_id, task, warnings)
    return warnings


def _populate_task_checkout_report(
    task_id: str,
    task: Dict[str, Any],
    lease: Dict[str, Any],
    report: Dict[str, Any],
    warnings: List[str],
) -> None:
    """Populate checkout expectations and mismatch warnings for one task."""
    checkout_metadata = canonical_checkout_metadata(lease)
    report['expected_task_branch'] = _expected_task_branch(task_id, task, lease)
    report['checkout_root'] = checkout_metadata['checkout_root']
    report['checkout_branch'] = checkout_metadata['checkout_branch']
    report['checkout_kind'] = checkout_metadata['checkout_kind']
    report['expected_checkout_root'] = checkout_metadata.get('expected_checkout_root', '')
    report['branch_mismatch'] = _branch_mismatch(report)
    if report['branch_mismatch'] and not lease.get('stale'):
        warnings.append(
            'Task {} is leased on branch {} but expects {}.'.format(
                task_id,
                report['checkout_branch'],
                report['expected_task_branch'],
            )
        )
    if _checkout_root_mismatch(report) and not lease.get('stale'):
        warnings.append(
            'Task {} is bound to checkout {} instead of canonical task worktree {}.'.format(
                task_id,
                report['checkout_root'],
                report['expected_checkout_root'],
            )
        )


def _branch_mismatch(report: Dict[str, Any]) -> bool:
    """Return whether actual and expected task branches disagree."""
    return bool(
        report['checkout_branch']
        and report['expected_task_branch']
        and report['checkout_branch'] != report['expected_task_branch']
    )


def _checkout_root_mismatch(report: Dict[str, Any]) -> bool:
    """Return whether the lease points at a non-canonical checkout root."""
    return bool(
        report['checkout_root']
        and report['expected_checkout_root']
        and report['checkout_root'] != report['expected_checkout_root']
    )


def _append_task_shared_file_contract_warnings(
    task_id: str,
    task: Dict[str, Any],
    warnings: List[str],
) -> None:
    """Append shared-file contract warnings for one task."""
    files = list(task.get('files') or [])
    shared_files = list(task.get('shared_files') or [])
    shared_file_owner_task_id = str(task.get('shared_file_owner_task_id') or '').strip()
    outside = [path for path in shared_files if path and path not in files]
    if outside:
        warnings.append(
            'Task {} declares shared files outside task.files: {}.'.format(
                task_id,
                preview_tokens(outside, overflow='ellipsis'),
            )
        )
    if shared_files and not shared_file_owner_task_id:
        warnings.append(
            f'Task {task_id} declares shared files without a shared-file owner task id.'
        )
    if shared_file_owner_task_id and not shared_files:
        warnings.append(
            f'Task {task_id} declares shared-file owner task id {shared_file_owner_task_id} without shared files.'
        )


def _apply_checkout_conflicts(
    leases: Dict[str, Dict[str, Any]],
    task_reports: Dict[str, Dict[str, Any]],
    warnings: List[str],
) -> None:
    """Annotate tasks that share one active checkout root."""
    checkout_map: Dict[str, List[str]] = {}
    for task_id in sorted(leases):
        lease = leases[task_id]
        if lease.get('stale'):
            continue
        checkout_root = str(lease.get('checkout_root') or '').strip()
        if not checkout_root:
            continue
        checkout_map.setdefault(checkout_root, []).append(task_id)
    for checkout_root in sorted(checkout_map):
        task_ids = sorted(dict.fromkeys(checkout_map[checkout_root]))
        if len(task_ids) <= 1:
            continue
        warnings.append(
            'Multiple active tasks share checkout {}: {}.'.format(
                checkout_root,
                ', '.join(task_ids),
            )
        )
        for task_id in task_ids:
            task_report = task_reports.get(task_id)
            if task_report is None:
                continue
            _extend_unique(
                task_report['checkout_conflict_task_ids'],
                [foreign_task_id for foreign_task_id in task_ids if foreign_task_id != task_id],
            )


def _build_file_reports(
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
    task_reports: Dict[str, Dict[str, Any]],
    warnings: List[str],
) -> Dict[str, Dict[str, Any]]:
    """Return file overlap reports and propagate their impact into task reports."""
    file_reports: Dict[str, Dict[str, Any]] = {}
    for file_path, task_ids in _task_ids_by_file(tasks).items():
        if len(task_ids) <= 1:
            continue
        file_report = _build_file_report(file_path, task_ids, tasks, leases)
        file_reports[file_path] = file_report
        _append_file_report_warning(file_report, warnings)
        _apply_file_report_to_tasks(file_report, task_reports)
    return file_reports


def _task_ids_by_file(tasks: Dict[str, Dict[str, Any]]) -> Dict[str, List[str]]:
    """Return unfinished task ids keyed by file path."""
    file_map: Dict[str, List[str]] = {}
    for task_id in sorted(tasks):
        task = tasks[task_id]
        if task.get('status') == 'done':
            continue
        for file_path in task.get('files') or []:
            if file_path:
                file_map.setdefault(file_path, []).append(task_id)
    return {file_path: sorted(dict.fromkeys(task_ids)) for file_path, task_ids in file_map.items()}


def _build_file_report(
    file_path: str,
    task_ids: List[str],
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Return one normalized file overlap report."""
    shared_task_ids = _shared_declaring_task_ids(file_path, task_ids, tasks)
    shared_file_owner_task_ids = _shared_file_owner_task_ids(file_path, task_ids, tasks)
    active_task_ids = _active_task_ids(task_ids, leases)
    status, owner_task_id = _file_report_status(
        task_ids,
        shared_task_ids=shared_task_ids,
        shared_file_owner_task_ids=shared_file_owner_task_ids,
    )
    return {
        'path': file_path,
        'task_ids': task_ids,
        'shared_declaring_task_ids': shared_task_ids,
        'status': status,
        'owner_task_id': owner_task_id,
        'shared_file_owner_task_ids': shared_file_owner_task_ids,
        'active_task_ids': active_task_ids,
    }


def _shared_declaring_task_ids(
    file_path: str,
    task_ids: List[str],
    tasks: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Return task ids that declare one overlapped file as shared."""
    return [
        task_id
        for task_id in task_ids
        if file_path in (tasks.get(task_id, {}).get('shared_files') or [])
    ]


def _shared_file_owner_task_ids(
    file_path: str,
    task_ids: List[str],
    tasks: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Return normalized owner ids declared for one shared file."""
    return sorted(
        {
            str(tasks.get(task_id, {}).get('shared_file_owner_task_id') or '').strip()
            for task_id in task_ids
            if file_path in (tasks.get(task_id, {}).get('shared_files') or [])
            and str(tasks.get(task_id, {}).get('shared_file_owner_task_id') or '').strip()
        }
    )


def _active_task_ids(
    task_ids: List[str],
    leases: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Return active non-stale leased task ids within one overlap set."""
    return sorted(
        [task_id for task_id in task_ids if task_id in leases and not leases[task_id].get('stale')]
    )


def _file_report_status(
    task_ids: List[str],
    *,
    shared_task_ids: List[str],
    shared_file_owner_task_ids: List[str],
) -> Tuple[str, str]:
    """Return the file coordination status plus owner task id."""
    if len(shared_task_ids) != len(task_ids):
        return 'blocked', ''
    if len(shared_file_owner_task_ids) == 1 and shared_file_owner_task_ids[0] in task_ids:
        return 'shared-owned', shared_file_owner_task_ids[0]
    if not shared_file_owner_task_ids:
        return 'shared-owner-missing', ''
    return 'shared-owner-conflict', ''


def _append_file_report_warning(file_report: Dict[str, Any], warnings: List[str]) -> None:
    """Append the warning line implied by one file overlap report."""
    status = str(file_report['status'])
    file_path = str(file_report['path'])
    task_ids = list(file_report['task_ids'])
    if status == 'blocked':
        warnings.append(
            'File overlap {} in tasks: {}. Shared declaration is incomplete.'.format(
                file_path,
                ', '.join(task_ids),
            )
        )
        return
    if status == 'shared-owner-missing':
        warnings.append(
            'Shared file {} in tasks: {} has no shared-file owner task id.'.format(
                file_path,
                ', '.join(task_ids),
            )
        )
        return
    if status == 'shared-owner-conflict':
        warnings.append(
            'Shared file {} in tasks: {} has conflicting shared-file owner task ids: {}.'.format(
                file_path,
                ', '.join(task_ids),
                ', '.join(list(file_report['shared_file_owner_task_ids'])) or '(none)',
            )
        )


def _apply_file_report_to_tasks(
    file_report: Dict[str, Any],
    task_reports: Dict[str, Dict[str, Any]],
) -> None:
    """Propagate one file overlap report into per-task coordination buckets."""
    for task_id in list(file_report['task_ids']):
        foreign_active = [item for item in list(file_report['active_task_ids']) if item != task_id]
        report = task_reports[task_id]
        if file_report['status'] == 'shared-owned':
            key = (
                'owned_shared_files'
                if task_id == file_report['owner_task_id']
                else 'non_owned_shared_files'
            )
            report[key].append(file_report['path'])
            _extend_unique(report['foreign_active_shared_task_ids'], foreign_active)
            continue
        report[_task_overlap_bucket(file_report['status'])].append(file_report['path'])
        _extend_unique(report['foreign_active_overlap_task_ids'], foreign_active)


def _task_overlap_bucket(status: str) -> str:
    """Return the task-report bucket name for one non-owned overlap status."""
    if status == 'blocked':
        return 'blocked_overlap_files'
    return 'invalid_shared_ownership_files'


def _extend_unique(target: List[str], values: List[str]) -> None:
    """Append each non-empty value once while preserving order."""
    for value in values:
        _append_unique(target, value)


def _expected_task_branch(task_id: str, task: Dict[str, Any], lease: Dict[str, Any]) -> str:
    token = str(task.get('task_branch') or lease.get('task_branch') or task_id or '').strip()
    if not token:
        return ''
    try:
        return normalize_task_branch_name(token)
    except ValueError:
        return token
