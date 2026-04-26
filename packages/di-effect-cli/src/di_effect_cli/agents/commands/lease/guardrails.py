"""Lease guardrail helpers.

Responsibility: Validate lease-acquire flows against takeover, coordination, and convergence constraints.
Usage: Import from lease-acquire command handlers before mutating lease projection state.
Boundary: Reads only local control-plane lease and execution projections; no CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.agents.core.worktree import checkout_single_writer_error
from di_effect_cli.agents.io.json import read_json
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_owner_surface_wip
from di_effect_cli.agents.state.analysis.coordination import build_coordination_state
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_start_contract
from di_effect_tooling.repo.task_execution.store.paths import TaskExecutionStorePaths
from di_effect_tooling.repo.task_execution.store.registry import current_execution_for_task

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'lease_binding_error',
    'lease_convergence_error',
    'lease_coordination_error',
    'lease_dependency_error',
    'lease_owner_surface_wip_error',
    'lease_start_contract_error',
    'lease_takeover_error',
]

# ============================================================================
# Public API
# ============================================================================


def lease_binding_error(task_id: str, binding: object) -> str:
    """Return binding validation errors for one lease-acquire attempt."""
    current_checkout_kind = str(getattr(binding, 'current_checkout_kind', '') or '').strip()
    current_branch = str(getattr(binding, 'current_branch', '') or '').strip()
    task_branch = str(getattr(binding, 'task_branch', '') or '').strip()
    primary_expected_branch = str(getattr(binding, 'primary_expected_branch', '') or '').strip()
    primary_root = getattr(binding, 'primary_root', None)
    current_root = getattr(binding, 'current_root', None)
    expected_checkout_root = getattr(binding, 'expected_task_worktree_path', None)
    if current_root is not None:
        session_conflict = checkout_single_writer_error(current_root)
        if session_conflict:
            return session_conflict
    if not getattr(binding, 'primary_matches_expected', False):
        return (
            'Primary checkout must remain on {0} before acquiring task leases. Repair {1} first.'
        ).format(
            primary_expected_branch or 'dev',
            primary_root.as_posix() if primary_root is not None else 'the primary checkout',
        )
    if current_checkout_kind == 'primary':
        return (
            'Refusing to acquire the lease for {0} from the primary checkout. Use linked worktree {1} '
            'on branch {2}.'
        ).format(
            task_id,
            expected_checkout_root.as_posix()
            if expected_checkout_root is not None
            else 'for this task',
            task_branch or 'task/{0}'.format(task_id),
        )
    if not current_branch or current_branch != task_branch:
        return ('Current worktree is on {0}; task {1} must be leased from branch {2}.').format(
            current_branch or 'DETACHED',
            task_id,
            task_branch or 'task/{0}'.format(task_id),
        )
    return ''


def lease_dependency_error(task: Dict, tasks: Dict[str, Dict]) -> str:
    """Return unresolved dependency errors for one lease-acquire attempt."""
    unresolved = []
    for dependency_id in task.get('depends_on_task_ids') or []:
        dependency_task = tasks.get(dependency_id) or {}
        dependency_status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        if dependency_status == 'done':
            continue
        unresolved.append('{0}({1})'.format(dependency_id, dependency_status))
    if not unresolved:
        return ''
    return 'Task is blocked by unresolved dependencies: {0}.'.format(', '.join(unresolved))


def lease_start_contract_error(task: Dict) -> str:
    """Return missing start-contract errors for one lease-acquire attempt."""
    contract = resolve_task_start_contract(
        task=task,
        transition_capsule=task.get('transition_capsule'),
    )
    gaps = list(contract.get('start_gap_fields') or [])
    if not gaps:
        return ''
    task_id = str(task.get('id') or task.get('task_id') or '').strip() or 'this task'
    return (
        'Task {0} cannot be leased until its start contract is complete: {1}. '
        'Fill the missing start-contract fields before opening new scope.'
    ).format(task_id, ', '.join(gaps))


def lease_takeover_error(*, lease_path: Path, force: bool) -> str:
    """Return takeover validation errors for an existing lease file."""
    if not lease_path.exists():
        return ''
    data = read_json(lease_path) or {}
    if not force:
        return 'Task already leased. Use --force only for stale leases.'
    if not _lease_is_stale(lease_path, data):
        return 'Lease is active. Takeover allowed only for stale leases.'
    try:
        lease_path.unlink()
    except OSError:
        return 'Failed to remove stale lease.'
    return ''


def lease_coordination_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
    task_executions: Optional[Dict[str, Dict]] = None,
    binding: object,
    force: bool = False,
) -> str:
    """Return coordination failures that must block a new lease acquisition."""
    checkout_conflicts = _active_checkout_conflict_task_ids(
        task_id=task_id,
        leases=leases,
        binding=binding,
    )
    if checkout_conflicts:
        checkout_root = _binding_checkout_root(binding)
        return (
            'Checkout {0} already has active leases for tasks: {1}. '
            'Acquire task leases from isolated linked task worktrees.'
        ).format(checkout_root or '(unknown)', ', '.join(checkout_conflicts))
    owner_surface_wip_error = lease_owner_surface_wip_error(
        task_id=task_id,
        task=task,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        force=force,
    )
    if owner_surface_wip_error:
        return owner_surface_wip_error
    coordination = build_coordination_state(tasks, leases)
    task_reports = coordination.get('tasks')
    report = task_reports.get(task_id) if isinstance(task_reports, dict) else {}
    blocked_files = _normalized_report_list(report, 'blocked_overlap_files')
    foreign_overlap_task_ids = _normalized_report_list(report, 'foreign_active_overlap_task_ids')
    if blocked_files and foreign_overlap_task_ids:
        return (
            'Task {0} overlaps active tasks {1} without a valid shared-file contract: {2}.'
        ).format(
            task_id,
            ', '.join(foreign_overlap_task_ids),
            ', '.join(blocked_files),
        )
    invalid_files = _normalized_report_list(report, 'invalid_shared_ownership_files')
    if invalid_files and foreign_overlap_task_ids:
        return ('Task {0} has invalid shared-file ownership against active tasks {1}: {2}.').format(
            task_id,
            ', '.join(foreign_overlap_task_ids),
            ', '.join(invalid_files),
        )
    return ''


def lease_owner_surface_wip_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
    task_executions: Optional[Dict[str, Dict]] = None,
    force: bool = False,
) -> str:
    """Return owner-surface WIP-cap failures for one lease-acquire attempt."""
    if force:
        return ''
    owner_surface_wip = resolve_task_owner_surface_wip(
        task_id=task_id,
        task=task,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
    )
    blocking_task_ids = _normalized_task_ids(owner_surface_wip.get('wip_blocking_task_ids'))
    if not blocking_task_ids:
        return ''
    owner_surface = str(owner_surface_wip.get('owner_surface') or '').strip()
    owner_surface_label = owner_surface or '(unresolved owner surface)'
    return (
        'Task {0} cannot open new scope on owner surface {1} while live unreplayed tasks remain: '
        '{2}. Close or replay the live slice first. Use --force to override.'
    ).format(task_id, owner_surface_label, ', '.join(blocking_task_ids))


def lease_convergence_error(
    *,
    task_id: str,
    lease_path: Path,
    execution_store: TaskExecutionStorePaths,
    checkout_root: str,
    execution_id: str,
) -> str:
    """Return post-write convergence errors for lease and execution projections."""
    normalized_execution_id = str(execution_id or '').strip()
    normalized_checkout_root = str(checkout_root or '').strip()
    if not lease_path.is_file():
        return 'Lease convergence failed for {0}: lease file missing.'.format(task_id)
    lease = read_json(lease_path) or {}
    if str(lease.get('execution_id') or '').strip() != normalized_execution_id:
        return 'Lease convergence failed for {0}: lease file execution mismatch.'.format(task_id)
    if str(lease.get('execution_disposition') or '').strip() != 'active':
        return 'Lease convergence failed for {0}: lease file is not active.'.format(task_id)
    if str(lease.get('checkout_root') or '').strip() != normalized_checkout_root:
        return 'Lease convergence failed for {0}: lease checkout mismatch.'.format(task_id)
    execution = current_execution_for_task(task_id, store=execution_store) or {}
    if str(execution.get('execution_id') or '').strip() != normalized_execution_id:
        return 'Lease convergence failed for {0}: execution registry mismatch.'.format(task_id)
    if str(execution.get('disposition') or '').strip() != 'active':
        return 'Lease convergence failed for {0}: execution registry is not active.'.format(task_id)
    if str(execution.get('checkout_root') or '').strip() != normalized_checkout_root:
        return 'Lease convergence failed for {0}: execution checkout mismatch.'.format(task_id)
    return ''


# ============================================================================
# Private Helpers
# ============================================================================


def _lease_is_stale(path: Path, data: Dict) -> bool:
    """Return whether one lease file is older than its declared TTL."""
    ttl = int(data.get('ttl_minutes') or DEFAULT_LEASE_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60


def _active_checkout_conflict_task_ids(
    *,
    task_id: str,
    leases: Dict[str, Dict],
    binding: object,
) -> List[str]:
    """Return foreign active task ids already bound to the current checkout root."""
    checkout_root = _binding_checkout_root(binding)
    if not checkout_root:
        return []
    conflicts: List[str] = []
    for other_task_id in sorted(leases):
        if other_task_id == task_id:
            continue
        lease = leases.get(other_task_id) or {}
        if lease.get('stale'):
            continue
        if str(lease.get('checkout_root') or '').strip() != checkout_root:
            continue
        conflicts.append(other_task_id)
    return conflicts


def _binding_checkout_root(binding: object) -> str:
    """Return the normalized checkout root string from one binding object."""
    current_root = getattr(binding, 'current_root', None)
    if current_root is None:
        return ''
    if hasattr(current_root, 'as_posix'):
        return str(current_root.as_posix()).strip()
    return str(current_root).strip()


def _normalized_report_list(report: object, key: str) -> List[str]:
    """Return one report list field as unique ordered strings."""
    if not isinstance(report, dict):
        return []
    raw = report.get(key)
    if not isinstance(raw, list):
        return []
    normalized: List[str] = []
    for item in raw:
        value = str(item or '').strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def _normalized_task_ids(values: object) -> List[str]:
    """Return one ordered unique task-id list."""
    if not isinstance(values, list):
        return []
    normalized: List[str] = []
    for item in values:
        value = str(item or '').strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized
