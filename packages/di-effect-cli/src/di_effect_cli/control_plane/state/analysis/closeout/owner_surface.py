"""Owner-surface WIP-cap derivation for closeout analysis."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_task_continuity_closeout_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.state import closeout_state_payload
from di_effect_cli.control_plane.state.analysis.closeout.state import closeout_state_sort_rank
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_LIVE_UNREPLAYED_EXECUTION_DISPOSITIONS = frozenset(
    ('active', 'handoff', 'preserved', 'replay_conflicted')
)

# ============================================================================
# Public API
# ============================================================================


def resolve_task_owner_surface_wip(
    *,
    task_id: str = '',
    task: Optional[Dict[str, object]] = None,
    tasks: Optional[Dict[str, Dict[str, object]]] = None,
    leases: Optional[Dict[str, Dict[str, object]]] = None,
    task_executions: Optional[Dict[str, Dict[str, object]]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    owner_surface: str = '',
) -> Dict[str, object]:
    """Return one owner-surface WIP-cap projection for a task candidate."""
    task_map = tasks if isinstance(tasks, dict) else {}
    lease_map = leases if isinstance(leases, dict) else {}
    execution_map = task_executions if isinstance(task_executions, dict) else {}
    resolved_task = dict(task) if isinstance(task, dict) else {}
    task_token = text_token(task_id) or text_token(
        resolved_task.get('id') or resolved_task.get('task_id')
    )
    if task_token and resolved_task and not isinstance(task_map.get(task_token), dict):
        task_map = {
            **task_map,
            task_token: resolved_task,
        }
    if task_map and task_token:
        owner_surface_wip_map = resolve_task_owner_surface_wip_map(
            tasks=task_map,
            leases=lease_map,
            task_executions=execution_map,
            root=root,
            handoffs_dir=handoffs_dir,
        )
        payload = owner_surface_wip_map.get(task_token)
        if isinstance(payload, dict):
            return dict(payload)
    if not resolved_task and task_token and isinstance(task_map.get(task_token), dict):
        resolved_task = dict(task_map.get(task_token) or {})
    owner_surface_token = text_token(owner_surface) or _resolve_task_owner_surface(
        task=resolved_task,
        execution=execution_map.get(task_token),
        root=root,
        handoffs_dir=handoffs_dir,
    )
    blocking_entries: List[Dict[str, object]] = []
    if owner_surface_token:
        for raw_other_task_id, raw_other_task in sorted(task_map.items()):
            other_task = raw_other_task if isinstance(raw_other_task, dict) else {}
            other_task_id = text_token(raw_other_task_id) or text_token(
                other_task.get('id') or other_task.get('task_id')
            )
            if not other_task_id or other_task_id == task_token:
                continue
            other_owner_surface = _resolve_task_owner_surface(
                task=other_task,
                execution=execution_map.get(other_task_id),
                root=root,
                handoffs_dir=handoffs_dir,
            )
            if other_owner_surface != owner_surface_token:
                continue
            blocking_entry = _resolve_owner_surface_blocking_entry(
                task_id=other_task_id,
                task=other_task,
                lease=lease_map.get(other_task_id),
                execution=execution_map.get(other_task_id),
                root=root,
                handoffs_dir=handoffs_dir,
            )
            if not blocking_entry:
                continue
            blocking_entries.append(blocking_entry)
    blocking_entries.sort(key=_owner_surface_blocking_sort_key)
    blocking_task_ids = [
        text_token(entry.get('task_id'))
        for entry in blocking_entries
        if text_token(entry.get('task_id'))
    ]
    return {
        'owner_surface': owner_surface_token,
        'wip_blocking_task_ids': blocking_task_ids,
        'wip_blocking_entries': blocking_entries,
        'wip_cap_ready': not blocking_entries,
    }


def resolve_task_owner_surface_wip_map(
    *,
    tasks: Optional[Dict[str, Dict[str, object]]] = None,
    leases: Optional[Dict[str, Dict[str, object]]] = None,
    task_executions: Optional[Dict[str, Dict[str, object]]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
    continuity_by_task_id: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """Return canonical owner-surface WIP-cap projections for every task."""
    task_map = tasks if isinstance(tasks, dict) else {}
    lease_map = leases if isinstance(leases, dict) else {}
    execution_map = task_executions if isinstance(task_executions, dict) else {}
    continuity_map = _resolved_task_continuity_by_task_id(
        task_map=task_map,
        execution_map=execution_map,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity_by_task_id=continuity_by_task_id,
    )
    owner_surface_by_task_id: Dict[str, str] = {}
    blocking_entry_by_task_id: Dict[str, Dict[str, object]] = {}
    task_ids_by_owner_surface: Dict[str, List[str]] = {}
    for raw_task_id, raw_task in sorted(task_map.items()):
        task = raw_task if isinstance(raw_task, dict) else {}
        task_token = text_token(raw_task_id) or text_token(task.get('id') or task.get('task_id'))
        if not task_token:
            continue
        continuity = continuity_map.get(task_token)
        continuity = continuity if isinstance(continuity, dict) else {}
        closeout_contract = object_dict(continuity.get('closeout_contract'))
        owner_surface = text_token(closeout_contract.get('owner_surface'))
        owner_surface_by_task_id[task_token] = owner_surface
        if owner_surface:
            task_ids_by_owner_surface.setdefault(owner_surface, []).append(task_token)
        blocking_entry_by_task_id[task_token] = _resolve_owner_surface_blocking_entry(
            task_id=task_token,
            task=task,
            lease=lease_map.get(task_token),
            execution=execution_map.get(task_token),
            root=root,
            handoffs_dir=handoffs_dir,
            continuity=continuity,
        )
    owner_surface_wip_map: Dict[str, Dict[str, object]] = {}
    for task_id in sorted(owner_surface_by_task_id):
        owner_surface = owner_surface_by_task_id.get(task_id, '')
        blocking_entries = [
            entry
            for other_task_id in task_ids_by_owner_surface.get(owner_surface, [])
            for entry in [object_dict(blocking_entry_by_task_id.get(other_task_id))]
            if other_task_id != task_id and entry
        ]
        blocking_entries.sort(key=_owner_surface_blocking_sort_key)
        owner_surface_wip_map[task_id] = {
            'owner_surface': owner_surface,
            'wip_blocking_task_ids': [
                text_token(entry.get('task_id'))
                for entry in blocking_entries
                if text_token(entry.get('task_id'))
            ],
            'wip_blocking_entries': blocking_entries,
            'wip_cap_ready': not blocking_entries,
        }
    return owner_surface_wip_map


# ============================================================================
# Private Helpers
# ============================================================================


def _task_is_live_unreplayed(
    *,
    task: Optional[Dict[str, object]],
    lease: Optional[Dict[str, object]],
    execution: Optional[Dict[str, object]],
) -> bool:
    resolved_task = task if isinstance(task, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else {}
    resolved_execution = execution if isinstance(execution, dict) else {}
    if resolved_lease and not bool(resolved_lease.get('stale')):
        return True
    if text_token(resolved_execution.get('disposition')) in _LIVE_UNREPLAYED_EXECUTION_DISPOSITIONS:
        return True
    return text_token(resolved_task.get('status')) == 'now'


def _resolve_task_owner_surface(
    *,
    task: Optional[Dict[str, object]],
    execution: Optional[Dict[str, object]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
) -> str:
    continuity = resolve_task_continuity_closeout_contract(
        task=task,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    contract = object_dict(continuity.get('closeout_contract'))
    return text_token(contract.get('owner_surface'))


def _resolved_task_continuity_by_task_id(
    *,
    task_map: Dict[str, Dict[str, object]],
    execution_map: Dict[str, Dict[str, object]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
    continuity_by_task_id: Optional[Dict[str, Dict[str, object]]],
) -> Dict[str, Dict[str, object]]:
    resolved_map: Dict[str, Dict[str, object]] = {}
    cached = continuity_by_task_id if isinstance(continuity_by_task_id, dict) else {}
    for raw_task_id, raw_task in sorted(task_map.items()):
        task = raw_task if isinstance(raw_task, dict) else {}
        task_token = text_token(raw_task_id) or text_token(task.get('id') or task.get('task_id'))
        if not task_token:
            continue
        continuity = cached.get(task_token)
        if isinstance(continuity, dict) and continuity:
            resolved_map[task_token] = dict(continuity)
            continue
        resolved_map[task_token] = resolve_task_continuity_closeout_contract(
            task=task,
            execution=execution_map.get(task_token),
            root=root,
            handoffs_dir=handoffs_dir,
        )
    return resolved_map


def _resolve_owner_surface_blocking_entry(
    *,
    task_id: str,
    task: Optional[Dict[str, object]],
    lease: Optional[Dict[str, object]],
    execution: Optional[Dict[str, object]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
    continuity: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    resolved_task = task if isinstance(task, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else {}
    resolved_execution = execution if isinstance(execution, dict) else {}
    live_unreplayed = _task_is_live_unreplayed(
        task=resolved_task,
        lease=resolved_lease,
        execution=resolved_execution,
    )
    resolved_continuity = continuity if isinstance(continuity, dict) else {}
    if not resolved_continuity:
        resolved_continuity = resolve_task_continuity_closeout_contract(
            task=resolved_task,
            execution=resolved_execution,
            root=root,
            handoffs_dir=handoffs_dir,
        )
    closeout_contract = object_dict(resolved_continuity.get('closeout_contract'))
    handoff_json_ref = text_token(resolved_continuity.get('handoff_json_ref'))
    break_glass_active = _lease_is_active_break_glass(resolved_lease)
    handoff_ready = bool(resolved_continuity.get('handoff_ready'))
    state_payload = closeout_state_payload(
        closeout_contract,
        handoff_ready=handoff_ready,
        break_glass_active=break_glass_active,
        live_unreplayed=live_unreplayed,
    )
    if not state_payload:
        return {}
    entry: Dict[str, object] = {
        'task_id': task_id,
        'state': str(state_payload.get('state') or '').strip(),
        'label': str(state_payload.get('label') or '').strip(),
    }
    entry.update(
        _owner_surface_blocking_entry_fields(
            closeout_contract=closeout_contract,
            handoff_json_ref=handoff_json_ref,
            closeout_gap_fields=text_tokens(state_payload.get('closeout_gap_fields')),
            lease=resolved_lease,
            live_unreplayed=live_unreplayed,
        )
    )
    return entry


def _lease_is_active_break_glass(lease: Dict[str, object]) -> bool:
    if bool(lease.get('stale')):
        return False
    return bool(lease.get('forced')) or bool(text_tokens(lease.get('force_override_reasons')))


def _owner_surface_blocking_entry_fields(
    *,
    closeout_contract: Dict[str, object],
    handoff_json_ref: str,
    closeout_gap_fields: List[str],
    lease: Dict[str, object],
    live_unreplayed: bool,
) -> Dict[str, object]:
    entry: Dict[str, object] = {}
    owner_surface = text_token(closeout_contract.get('owner_surface'))
    if owner_surface:
        entry['owner_surface'] = owner_surface
    if handoff_json_ref:
        entry['handoff_json_ref'] = handoff_json_ref
    next_action = text_token(closeout_contract.get('next_action'))
    if next_action:
        entry['next_action'] = next_action
    if closeout_gap_fields:
        entry['closeout_gap_fields'] = closeout_gap_fields
    proof_commands = text_tokens(closeout_contract.get('proof_commands'))
    if proof_commands:
        entry['proof_commands'] = proof_commands
    closeout_commands = text_tokens(closeout_contract.get('closeout_commands'))
    if closeout_commands:
        entry['closeout_commands'] = closeout_commands
    break_glass_reasons = text_tokens(lease.get('force_override_reasons'))
    if break_glass_reasons:
        entry['break_glass_reasons'] = break_glass_reasons
    break_glass_note = text_token(lease.get('force_note'))
    if break_glass_note:
        entry['break_glass_note'] = break_glass_note
    if live_unreplayed:
        entry['live_unreplayed'] = True
    return entry


def _owner_surface_blocking_sort_key(entry: Dict[str, object]) -> Tuple[int, str]:
    state = text_token(entry.get('state'))
    task_id = text_token(entry.get('task_id'))
    return (
        closeout_state_sort_rank(state),
        task_id,
    )
