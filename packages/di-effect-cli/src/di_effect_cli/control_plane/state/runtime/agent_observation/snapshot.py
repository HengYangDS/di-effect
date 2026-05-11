"""Snapshot accessors for agent observation projection."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_cli.control_plane.state.analysis.awareness._task_reports import _build_task_reports
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Private Helpers
# ============================================================================


def _agent_heartbeat(snapshot: object, agent_id: str) -> Dict[str, object]:
    for heartbeat in mapping_sequence(getattr(snapshot, 'heartbeats', [])):
        if str(heartbeat.get('agent_id') or '').strip() == agent_id:
            return heartbeat
    return {}


def _coordination_task_reports(snapshot: object) -> Dict[str, Dict[str, object]]:
    awareness = getattr(snapshot, 'awareness', {})
    awareness = awareness if isinstance(awareness, dict) else {}
    task_reports = awareness.get('tasks')
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    task_ids = set(tasks.keys())
    if isinstance(task_reports, dict) and set(task_reports.keys()) == task_ids:
        return object_record_map(task_reports)
    return _build_task_reports(
        tasks,
        object_record_map(getattr(snapshot, 'leases', {})),
        object_record_map(getattr(snapshot, 'coordination', {})),
        mapping_sequence(getattr(snapshot, 'events', [])),
        mapping_sequence(getattr(snapshot, 'heartbeats', [])),
        paths=getattr(snapshot, 'paths', None),
        task_executions=object_record_map(getattr(snapshot, 'task_executions', {})),
    )


def _subject_ids_for_tasks(tasks: Dict[str, Dict[str, object]], task_ids: List[str]) -> List[str]:
    subject_ids: List[str] = []
    for task_id in task_ids:
        kernel = normalize_task_kernel_metadata_snapshot(tasks.get(task_id) or {})
        subject_ids = merge_list_tokens(subject_ids, kernel.get('subject_ids'))
    return subject_ids


def _context_refs_for_tasks(tasks: Dict[str, Dict[str, object]], task_ids: List[str]) -> List[str]:
    context_refs: List[str] = []
    for task_id in task_ids:
        context_refs = merge_list_tokens(
            context_refs,
            normalize_context_refs((tasks.get(task_id) or {}).get('context_refs')),
        )
    return context_refs
