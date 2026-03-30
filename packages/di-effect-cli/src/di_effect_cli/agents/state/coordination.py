"""Shared-worktree coordination helpers.

Responsibility: Classify overlapping task files for shared-worktree coordination.
Usage: Call build_coordination_state() from diagnostics, board, and commit planning.
Boundary: Pure analysis over task and claim mappings; no persistence or git access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List

from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_coordination_state',
]

# ============================================================================
# Public API
# ============================================================================


def build_coordination_state(  # noqa: C901, PLR0912, PLR0915
    tasks: Dict[str, Dict[str, Any]],
    claims: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Build shared-worktree coordination analysis for task files.

    Args:
        tasks (Dict[str, Dict[str, Any]]): Task mapping keyed by task id.
        claims (Dict[str, Dict[str, Any]]): Claim mapping keyed by task id.

    Returns:
        Dict[str, Any]: Coordination analysis with task/file reports and warnings.
    """
    task_reports: Dict[str, Dict[str, Any]] = {
        task_id: {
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
        for task_id in sorted(tasks)
    }
    warnings: List[str] = []
    for task_id in sorted(tasks):
        task = tasks[task_id]
        claim = claims.get(task_id) or {}
        task_branch = _expected_task_branch(task_id, task, claim)
        report = task_reports[task_id]
        report['expected_task_branch'] = task_branch
        report['checkout_root'] = str(claim.get('checkout_root') or '').strip()
        report['checkout_branch'] = str(claim.get('checkout_branch') or '').strip()
        report['checkout_kind'] = str(claim.get('checkout_kind') or '').strip()
        report['expected_checkout_root'] = str(claim.get('expected_checkout_root') or '').strip()
        report['branch_mismatch'] = bool(
            report['checkout_branch']
            and report['expected_task_branch']
            and report['checkout_branch'] != report['expected_task_branch']
        )
        if report['branch_mismatch'] and not claim.get('stale'):
            warnings.append(
                'Task {0} is claimed on branch {1} but expects {2}.'.format(
                    task_id,
                    report['checkout_branch'],
                    report['expected_task_branch'],
                )
            )
        if (
            report['checkout_root']
            and report['expected_checkout_root']
            and report['checkout_root'] != report['expected_checkout_root']
            and not claim.get('stale')
        ):
            warnings.append(
                'Task {0} is bound to checkout {1} instead of canonical task worktree {2}.'.format(
                    task_id,
                    report['checkout_root'],
                    report['expected_checkout_root'],
                )
            )
        files = list(task.get('files') or [])
        shared_files = list(task.get('shared_files') or [])
        shared_file_owner_task_id = str(task.get('shared_file_owner_task_id') or '').strip()
        outside = [path for path in shared_files if path and path not in files]
        if outside:
            warnings.append(
                'Task {0} declares shared files outside task.files: {1}.'.format(
                    task_id,
                    _preview(outside),
                )
            )
        if shared_files and not shared_file_owner_task_id:
            warnings.append(
                'Task {0} declares shared files without a shared-file owner task id.'.format(
                    task_id
                )
            )
        if shared_file_owner_task_id and not shared_files:
            warnings.append(
                'Task {0} declares shared-file owner task id {1} without shared files.'.format(
                    task_id,
                    shared_file_owner_task_id,
                )
            )

    checkout_map: Dict[str, List[str]] = {}
    for task_id in sorted(claims):
        claim = claims[task_id]
        if claim.get('stale'):
            continue
        checkout_root = str(claim.get('checkout_root') or '').strip()
        if not checkout_root:
            continue
        checkout_map.setdefault(checkout_root, []).append(task_id)
    for checkout_root in sorted(checkout_map):
        task_ids = sorted(dict.fromkeys(checkout_map[checkout_root]))
        if len(task_ids) <= 1:
            continue
        warnings.append(
            'Multiple active tasks share checkout {0}: {1}.'.format(
                checkout_root,
                ', '.join(task_ids),
            )
        )
        for task_id in task_ids:
            task_report = task_reports.get(task_id)
            if not task_report:
                continue
            for foreign_task_id in task_ids:
                if foreign_task_id == task_id:
                    continue
                _append_unique(task_report['checkout_conflict_task_ids'], foreign_task_id)

    file_map: Dict[str, List[str]] = {}
    for task_id in sorted(tasks):
        task = tasks[task_id]
        if task.get('status') == 'done':
            continue
        for file_path in task.get('files') or []:
            if not file_path:
                continue
            file_map.setdefault(file_path, []).append(task_id)

    file_reports: Dict[str, Dict[str, Any]] = {}
    for file_path in sorted(file_map):
        task_ids = sorted(dict.fromkeys(file_map[file_path]))
        if len(task_ids) <= 1:
            continue
        shared_task_ids = [
            task_id
            for task_id in task_ids
            if file_path in (tasks.get(task_id, {}).get('shared_files') or [])
        ]
        shared_file_owner_task_ids = sorted(
            {
                str(tasks.get(task_id, {}).get('shared_file_owner_task_id') or '').strip()
                for task_id in task_ids
                if file_path in (tasks.get(task_id, {}).get('shared_files') or [])
                and str(tasks.get(task_id, {}).get('shared_file_owner_task_id') or '').strip()
            }
        )
        active_task_ids = sorted(
            [
                task_id
                for task_id in task_ids
                if task_id in claims and not claims[task_id].get('stale')
            ]
        )
        status = 'blocked'
        owner_task_id = ''
        if len(shared_task_ids) == len(task_ids):
            if len(shared_file_owner_task_ids) == 1 and shared_file_owner_task_ids[0] in task_ids:
                status = 'shared-owned'
                owner_task_id = shared_file_owner_task_ids[0]
            elif not shared_file_owner_task_ids:
                status = 'shared-owner-missing'
            else:
                status = 'shared-owner-conflict'
        file_reports[file_path] = {
            'path': file_path,
            'task_ids': task_ids,
            'shared_declaring_task_ids': shared_task_ids,
            'status': status,
            'owner_task_id': owner_task_id,
            'shared_file_owner_task_ids': shared_file_owner_task_ids,
            'active_task_ids': active_task_ids,
        }

        if status == 'blocked':
            if len(shared_task_ids) == len(task_ids):
                warnings.append(
                    'File overlap {0} in tasks: {1}.'.format(
                        file_path,
                        ', '.join(task_ids),
                    )
                )
            else:
                warnings.append(
                    'File overlap {0} in tasks: {1}. Shared declaration is incomplete.'.format(
                        file_path,
                        ', '.join(task_ids),
                    )
                )
        elif status == 'shared-owner-missing':
            warnings.append(
                'Shared file {0} in tasks: {1} has no shared-file owner task id.'.format(
                    file_path,
                    ', '.join(task_ids),
                )
            )
        elif status == 'shared-owner-conflict':
            warnings.append(
                'Shared file {0} in tasks: {1} has conflicting shared-file owner task ids: {2}.'.format(
                    file_path,
                    ', '.join(task_ids),
                    ', '.join(shared_file_owner_task_ids) or '(none)',
                )
            )

        for task_id in task_ids:
            foreign_active = [item for item in active_task_ids if item != task_id]
            report = task_reports[task_id]
            if status == 'shared-owned':
                key = 'owned_shared_files' if task_id == owner_task_id else 'non_owned_shared_files'
                report[key].append(file_path)
                for foreign_task_id in foreign_active:
                    _append_unique(report['foreign_active_shared_task_ids'], foreign_task_id)
                continue
            key = (
                'blocked_overlap_files' if status == 'blocked' else 'invalid_shared_ownership_files'
            )
            report[key].append(file_path)
            for foreign_task_id in foreign_active:
                _append_unique(report['foreign_active_overlap_task_ids'], foreign_task_id)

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


def _preview(items: List[str], *, limit: int = 3) -> str:
    preview = ', '.join(items[:limit])
    if len(items) > limit:
        preview = '{0}, ...'.format(preview)
    return preview


def _expected_task_branch(task_id: str, task: Dict[str, Any], claim: Dict[str, Any]) -> str:
    token = str(task.get('task_branch') or claim.get('task_branch') or task_id or '').strip()
    if not token:
        return ''
    try:
        return normalize_task_branch_name(token)
    except ValueError:
        return token
