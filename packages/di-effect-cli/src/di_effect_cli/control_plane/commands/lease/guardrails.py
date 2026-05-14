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

from di_effect_cli.control_plane.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_text
from di_effect_cli.control_plane.state.analysis.control.coordination import build_coordination_state
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profile_sources,
)
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_is
from di_effect_tooling.repo.task_execution.store.paths import TaskExecutionStorePaths
from di_effect_tooling.repo.task_execution.store.registry import current_execution_for_task
from di_effect_tooling.runtime.shape import int_value

# ============================================================================
# Types and Constants
# ============================================================================

_OWNER_SURFACE_PREVIEW_LIMIT = 3

# ============================================================================
# Public API
# ============================================================================


def lease_binding_error(task_id: str, binding: object, *, agent_id: str = '') -> str:
    """Return binding validation errors for one lease-acquire attempt."""
    current_checkout_kind = text_token(getattr(binding, 'current_checkout_kind', ''))
    current_branch = text_token(getattr(binding, 'current_branch', ''))
    task_branch = text_token(getattr(binding, 'task_branch', ''))
    primary_expected_branch = text_token(getattr(binding, 'primary_expected_branch', ''))
    primary_root = getattr(binding, 'primary_root', None)
    current_root = getattr(binding, 'current_root', None)
    expected_checkout_root = getattr(binding, 'expected_task_worktree_path', None)
    if current_root is not None:
        session_conflict = checkout_single_writer_error(current_root, current_agent_id=agent_id)
        if session_conflict:
            return session_conflict
    if not getattr(binding, 'primary_matches_expected', False):
        return (
            'Primary checkout must remain on {} before acquiring task leases. Repair {} first.'
        ).format(
            primary_expected_branch or 'dev',
            primary_root.as_posix() if primary_root is not None else 'the primary checkout',
        )
    if current_checkout_kind == 'primary':
        return (
            'Refusing to acquire the lease for {} from the primary checkout. Use linked worktree {} '
            'on branch {}.'
        ).format(
            task_id,
            expected_checkout_root.as_posix()
            if expected_checkout_root is not None
            else 'for this task',
            task_branch or f'task/{task_id}',
        )
    if not current_branch or current_branch != task_branch:
        return ('Current worktree is on {}; task {} must be leased from branch {}.').format(
            current_branch or 'DETACHED',
            task_id,
            task_branch or f'task/{task_id}',
        )
    return ''


def lease_dependency_error(task: Dict, tasks: Dict[str, Dict]) -> str:
    """Return unresolved dependency errors for one lease-acquire attempt."""
    unresolved = []
    for dependency_id in task.get('depends_on_task_ids') or []:
        dependency_task = tasks.get(dependency_id) or {}
        dependency_status = text_token(dependency_task.get('status') or 'missing') or 'missing'
        if dependency_status == 'done':
            continue
        unresolved.append(f'{dependency_id}({dependency_status})')
    if not unresolved:
        return ''
    return 'Task is blocked by unresolved dependencies: {}.'.format(', '.join(unresolved))


def lease_start_contract_error(
    task: Dict,
    *,
    execution: Optional[Dict[str, object]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    task_convergence_profile: Optional[Dict[str, object]] = None,
) -> str:
    """Return missing start-contract errors for one lease-acquire attempt."""
    convergence_profile = _task_convergence_profile(
        task=task,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
        task_convergence_profile=task_convergence_profile,
    )
    contract = mapping_payload(convergence_profile.get('start_contract'))
    gaps = collect_text_tokens(
        convergence_profile.get('start_gap_fields'),
        contract.get('start_gap_fields'),
    )
    if not gaps:
        return ''
    task_id = first_text_token(task.get('id'), task.get('task_id')) or 'this task'
    return (
        'Task {} cannot be leased until its start contract is complete: {}. '
        'Fill the missing start-contract fields before opening new scope.'
    ).format(task_id, ', '.join(gaps))


def lease_takeover_error(*, lease_path: Path, force: bool) -> str:
    """Return takeover validation errors for an existing lease file without mutating it."""
    if not lease_path.exists():
        return ''
    data = read_json(lease_path) or {}
    if not force:
        return 'Task already leased. Use --force only for stale leases.'
    if not _lease_is_stale(lease_path, data):
        return 'Lease is active. Takeover allowed only for stale leases.'
    return ''


def lease_takeover_evidence(*, lease_path: Path, force: bool) -> Dict[str, object]:
    """Return structured stale-lease takeover evidence for a validated forced acquire."""
    if not force or not lease_path.exists():
        return {}
    data = read_json(lease_path) or {}
    if not _lease_is_stale(lease_path, data):
        return {}
    return {
        'previous_task_id': text_token(data.get('task_id') or lease_path.stem),
        'previous_agent': text_token(data.get('agent') or 'unknown'),
        'previous_checkout_root': text_token(data.get('checkout_root')),
        'previous_task_branch': text_token(data.get('task_branch')),
        'previous_execution_id': text_token(data.get('execution_id')),
        'previous_ttl_minutes': int_value(
            data.get('ttl_minutes'),
            default=DEFAULT_LEASE_TTL_MIN,
        ),
        'previous_age_seconds': _lease_age_seconds(lease_path),
        'previous_lease_path': lease_path.as_posix(),
        'takeover_kind': 'stale-lease-explicit-force',
    }


def lease_coordination_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    leases: Dict[str, Dict],
    task_executions: Optional[Dict[str, Dict]] = None,
    binding: object,
    force: bool = False,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    task_convergence_profile: Optional[Dict[str, object]] = None,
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
            'Checkout {} already has active leases for tasks: {}. '
            'Acquire task leases from isolated linked task worktrees.'
        ).format(checkout_root or '(unknown)', ', '.join(checkout_conflicts))
    owner_surface_wip_error = lease_owner_surface_wip_error(
        task_id=task_id,
        task=task,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        force=force,
        root=root,
        handoffs_dir=handoffs_dir,
        task_convergence_profile=task_convergence_profile,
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
            'Task {} overlaps active tasks {} without a valid shared-file contract: {}.'
        ).format(
            task_id,
            ', '.join(foreign_overlap_task_ids),
            ', '.join(blocked_files),
        )
    invalid_files = _normalized_report_list(report, 'invalid_shared_ownership_files')
    if invalid_files and foreign_overlap_task_ids:
        return ('Task {} has invalid shared-file ownership against active tasks {}: {}.').format(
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
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    task_convergence_profile: Optional[Dict[str, object]] = None,
) -> str:
    """Return owner-surface WIP-cap failures for one lease-acquire attempt."""
    if force:
        return ''
    convergence_profile = _task_convergence_profile(
        task=task,
        task_id=task_id,
        tasks=tasks,
        leases=leases,
        execution=task_executions.get(task_id) if isinstance(task_executions, dict) else None,
        task_executions=task_executions,
        root=root,
        handoffs_dir=handoffs_dir,
        task_convergence_profile=task_convergence_profile,
    )
    owner_surface_wip = mapping_payload(convergence_profile.get('owner_surface_wip'))
    blocking_task_ids = _normalized_task_ids(
        convergence_profile.get('owner_wip_blocking_task_ids')
        or owner_surface_wip.get('wip_blocking_task_ids')
    )
    if not blocking_task_ids:
        return ''
    owner_surface = text_token(owner_surface_wip.get('owner_surface'))
    owner_surface_label = owner_surface or '(unresolved owner surface)'
    blocking_entries = _normalized_blocking_entries(owner_surface_wip.get('wip_blocking_entries'))
    blocking_preview = _owner_surface_blocking_preview(blocking_entries) or ', '.join(
        blocking_task_ids
    )
    if _owner_surface_close_first_required(blocking_entries):
        blocking_detail = _owner_surface_blocking_detail_text(blocking_entries)
        return (
            'Task {} cannot open new scope on owner surface {} while same-owner close-first '
            'blockers remain: {}. {}Use --force to override.'
        ).format(
            task_id,
            owner_surface_label,
            blocking_preview,
            f'{blocking_detail} ' if blocking_detail else 'Close the earlier slice first. ',
        )
    return (
        'Task {} cannot open new scope on owner surface {} while live unreplayed tasks remain: '
        '{}. Close or replay the live slice first. Use --force to override.'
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
    normalized_execution_id = text_token(execution_id)
    normalized_checkout_root = text_token(checkout_root)
    if not lease_path.is_file():
        return f'Lease convergence failed for {task_id}: lease file missing.'
    lease = read_json(lease_path) or {}
    if text_token(lease.get('execution_id')) != normalized_execution_id:
        return f'Lease convergence failed for {task_id}: lease file execution mismatch.'
    if not text_token_is(lease.get('execution_disposition'), 'active'):
        return f'Lease convergence failed for {task_id}: lease file is not active.'
    if text_token(lease.get('checkout_root')) != normalized_checkout_root:
        return f'Lease convergence failed for {task_id}: lease checkout mismatch.'
    execution = current_execution_for_task(task_id, store=execution_store) or {}
    if text_token(execution.get('execution_id')) != normalized_execution_id:
        return f'Lease convergence failed for {task_id}: execution registry mismatch.'
    if not text_token_is(execution.get('disposition'), 'active'):
        return f'Lease convergence failed for {task_id}: execution registry is not active.'
    if text_token(execution.get('checkout_root')) != normalized_checkout_root:
        return f'Lease convergence failed for {task_id}: execution checkout mismatch.'
    return ''


# ============================================================================
# Private Helpers
# ============================================================================


def _task_convergence_profile(
    *,
    task: Dict,
    task_id: str = '',
    tasks: Optional[Dict[str, Dict]] = None,
    leases: Optional[Dict[str, Dict]] = None,
    execution: Optional[Dict[str, object]] = None,
    task_executions: Optional[Dict[str, Dict]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    task_convergence_profile: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    profile = task_convergence_profile if isinstance(task_convergence_profile, dict) else {}
    if profile:
        return profile
    return resolve_task_convergence_profile_sources(
        task,
        task_id=task_id or first_text_token(task.get('id'), task.get('task_id')),
        tasks=tasks,
        leases=leases,
        execution=execution,
        task_executions=task_executions,
        root=root,
        handoffs_dir=handoffs_dir,
    )


def _lease_is_stale(path: Path, data: Dict) -> bool:
    """Return whether one lease file is older than its declared TTL."""
    ttl = int_value(data.get('ttl_minutes'), default=DEFAULT_LEASE_TTL_MIN)
    return _lease_age_seconds(path) > ttl * 60


def _lease_age_seconds(path: Path) -> int:
    """Return the file-age evidence used to classify stale lease takeover."""
    try:
        return max(0, int(time.time() - path.stat().st_mtime))
    except OSError:
        return 0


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
        if text_token(lease.get('checkout_root')) != checkout_root:
            continue
        conflicts.append(other_task_id)
    return conflicts


def _binding_checkout_root(binding: object) -> str:
    """Return the normalized checkout root string from one binding object."""
    current_root = getattr(binding, 'current_root', None)
    if current_root is None:
        return ''
    return path_token(current_root)


def _normalized_report_list(report: object, key: str) -> List[str]:
    """Return one report list field as unique ordered strings."""
    payload = mapping_payload(report)
    return collect_text_tokens(payload.get(key))


def _normalized_task_ids(values: object) -> List[str]:
    """Return one ordered unique task-id list."""
    if not isinstance(values, list):
        return []
    return collect_text_tokens(values)


def _normalized_blocking_entries(values: object) -> List[Dict[str, object]]:
    normalized: List[Dict[str, object]] = []
    for value in mapping_list(values):
        task_id = text_token(value.get('task_id'))
        if not task_id:
            continue
        normalized.append(value)
    return normalized


def _owner_surface_close_first_required(entries: List[Dict[str, object]]) -> bool:
    return any(not text_token_is(entry.get('state'), 'live-unreplayed') for entry in entries)


def _owner_surface_blocking_preview(entries: List[Dict[str, object]]) -> str:
    preview: List[str] = []
    for entry in entries[:_OWNER_SURFACE_PREVIEW_LIMIT]:
        task_id = text_token(entry.get('task_id'))
        if not task_id:
            continue
        label = text_token(entry.get('label'))
        preview.append(f'{task_id} ({label})' if label else task_id)
    if not preview:
        return ''
    if len(entries) > _OWNER_SURFACE_PREVIEW_LIMIT:
        preview.append(f'+{len(entries) - _OWNER_SURFACE_PREVIEW_LIMIT} more')
    return ', '.join(preview)


def _owner_surface_blocking_detail_text(entries: List[Dict[str, object]]) -> str:
    if not entries:
        return ''
    return closeout_plan_summary_text(entries[0], include_operator_hint=False)
