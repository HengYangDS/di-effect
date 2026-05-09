"""Shared control-loop candidate gate reporting.

Responsibility: normalize start-contract and owner-WIP gate checks for runtime loops.
Usage: imported by watch and autopilot loop runtimes before lease acquisition.
Boundary: pure candidate projection and report assembly; does not mutate leases or tasks.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def start_contract_gap_fields(candidate: Dict[str, object]) -> List[str]:
    """Return normalized start-contract gaps for one runtime candidate."""
    return [
        str(field).strip()
        for field in object_list(candidate.get('start_gap_fields'))
        if str(field).strip()
    ]


def owner_wip_blocking_task_ids(candidate: Dict[str, object]) -> List[str]:
    """Return normalized owner-surface WIP blockers for one runtime candidate."""
    owner_surface_wip = _owner_surface_wip(candidate)
    blocking_task_ids = owner_surface_wip.get('wip_blocking_task_ids')
    if not isinstance(blocking_task_ids, list):
        blocking_task_ids = object_list(candidate.get('owner_wip_blocking_task_ids'))
    return [str(task_id).strip() for task_id in blocking_task_ids if str(task_id).strip()]


def owner_wip_blocking_entries(candidate: Dict[str, object]) -> List[Dict[str, object]]:
    """Return normalized owner-surface blocker entries for one runtime candidate."""
    entries = _owner_surface_wip(candidate).get('wip_blocking_entries')
    if not isinstance(entries, list):
        return []
    return [object_dict(entry) for entry in entries if isinstance(entry, dict)]


def start_contract_file_manifest(candidate: Dict[str, object]) -> List[str]:
    """Return normalized file-manifest entries from one candidate start contract."""
    start_contract = object_dict(candidate.get('start_contract'))
    return [
        str(path).strip()
        for path in object_list(start_contract.get('file_manifest'))
        if str(path).strip()
    ]


def emit_start_gate_report(
    candidate: Dict[str, object],
    *,
    title: str,
    start_gap_fields: List[str],
    deps: DynamicValue,
) -> None:
    """Emit one quiet-mode start gate report for runtime lease attempts."""
    start_contract = object_dict(candidate.get('start_contract'))
    rows = [('Task', str(candidate.get('task_id') or '').strip()), ('Start ready', False)]
    integration_destination = str(start_contract.get('integration_destination') or '').strip()
    if integration_destination:
        rows.append(('Integrate to', integration_destination))
    body = ['start gaps: {}'.format(', '.join(start_gap_fields))]
    file_manifest = start_contract_file_manifest(candidate)
    if file_manifest:
        body.append('files: {}'.format(', '.join(file_manifest[:4])))
    body.append('Skipped lease acquisition until the task start contract is complete.')
    deps.emit_runtime_report(title, rows=rows, body=body)


def emit_owner_wip_gate_report(
    candidate: Dict[str, object],
    *,
    title: str,
    owner_wip_blocking_task_ids: List[str],
    deps: DynamicValue,
) -> None:
    """Emit one quiet-mode owner-surface WIP gate report for runtime lease attempts."""
    owner_surface_wip = _owner_surface_wip(candidate)
    blocking_entries = owner_wip_blocking_entries(candidate)
    rows = [('Task', str(candidate.get('task_id') or '').strip()), ('Owner WIP ready', False)]
    owner_surface = str(owner_surface_wip.get('owner_surface') or '').strip()
    if owner_surface:
        rows.append(('Owner surface', owner_surface))
    body = ['blocking tasks: {}'.format(', '.join(owner_wip_blocking_task_ids))]
    body.extend(_owner_wip_blocking_lines(blocking_entries))
    file_manifest = start_contract_file_manifest(candidate)
    if file_manifest:
        body.append('files: {}'.format(', '.join(file_manifest[:4])))
    if owner_wip_close_first_required(blocking_entries):
        body.append('Finish the earlier same-owner slice before opening new scope.')
    else:
        body.append('Close or replay the live slice before opening new scope.')
    deps.emit_runtime_report(title, rows=rows, body=body)


def owner_wip_close_first_required(entries: List[Dict[str, object]]) -> bool:
    """Return whether any owner-WIP blocker must be closed before new scope starts."""
    return any(str(entry.get('state') or '').strip() != 'live-unreplayed' for entry in entries)


# ============================================================================
# Private Helpers
# ============================================================================


def _owner_surface_wip(candidate: Dict[str, object]) -> Dict[str, object]:
    return object_dict(candidate.get('owner_surface_wip'))


def _owner_wip_blocking_lines(entries: List[Dict[str, object]]) -> List[str]:
    if not entries:
        return []
    entry = entries[0]
    task_id = str(entry.get('task_id') or '').strip()
    label = str(entry.get('label') or '').strip()
    lines: List[str] = []
    if task_id:
        summary = f'{task_id} ({label})' if label else task_id
        lines.append(f'close-first: {summary}')
    lines.extend(closeout_plan_summary_lines(entry, include_operator_hint=False))
    if len(entries) > 1:
        lines.append(f'+{len(entries) - 1} more blocker(s)')
    return lines
