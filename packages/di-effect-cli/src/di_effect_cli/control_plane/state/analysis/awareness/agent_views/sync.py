"""Sync-target derivation for coordination-awareness agent views."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _event_sync_reasons
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _event_task_ids
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _report_peer_agent_ids
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _sorted_reasons
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _valid_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Private Helpers
# ============================================================================


def _sync_target_bucket(
    targets: Dict[str, Dict[str, Any]],
    related_agent_id: str,
) -> Dict[str, Any]:
    """Return one stable sync-target bucket for the related agent."""
    return targets.setdefault(
        related_agent_id,
        {
            'agent_id': related_agent_id,
            'task_ids': set(),
            'subject_ids': set(),
            'context_refs': set(),
            'reasons': set(),
            'sources': set(),
        },
    )


def _sync_targets(
    *,
    agent_id: str,
    primary_task_ids: List[str],
    relevant_subject_ids: List[str],
    relevant_context_refs: List[str],
    task_reports: Dict[str, Dict[str, Any]],
    recent_items: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    targets: Dict[str, Dict[str, Any]] = {}
    for task_id in primary_task_ids:
        report = task_reports.get(task_id) or {}
        reasons_by_task = report.get('reasons_by_task')
        reasons_by_task = reasons_by_task if isinstance(reasons_by_task, dict) else {}
        for related_task_id, reasons in reasons_by_task.items():
            related_report = task_reports.get(str(related_task_id)) or {}
            related_agent_ids = list(related_report.get('agent_ids') or [])
            for related_agent_id in related_agent_ids:
                token = text_token(related_agent_id)
                if not token or token == agent_id:
                    continue
                target = _sync_target_bucket(targets, token)
                target['task_ids'].add(str(related_task_id))
                target['reasons'].update(_valid_tokens(reasons))
                target['sources'].add('task')
    _merge_handoff_sync_targets(
        targets,
        agent_id=agent_id,
        primary_task_ids=primary_task_ids,
        task_reports=task_reports,
    )
    _merge_scope_sync_targets(
        targets,
        agent_id=agent_id,
        relevant_subject_ids=relevant_subject_ids,
        relevant_context_refs=relevant_context_refs,
        task_reports=task_reports,
    )
    _merge_event_sync_targets(targets, agent_id=agent_id, recent_items=recent_items)
    normalized_targets: List[Dict[str, Any]] = []
    for target in targets.values():
        normalized_targets.append(
            _normalized_sync_target(
                agent_id=text_token(target.get('agent_id')),
                task_ids=sorted(target.get('task_ids') or []),
                subject_ids=sorted(target.get('subject_ids') or []),
                context_refs=sorted(target.get('context_refs') or []),
                reasons=_sorted_reasons(target.get('reasons') or []),
            )
        )
    normalized_targets.sort(key=lambda item: item['agent_id'])
    return normalized_targets


def _merge_scope_sync_targets(
    targets: Dict[str, Dict[str, Any]],
    *,
    agent_id: str,
    relevant_subject_ids: List[str],
    relevant_context_refs: List[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> None:
    relevant_subject_id_set = set(relevant_subject_ids)
    relevant_context_ref_set = set(relevant_context_refs)
    if not relevant_subject_id_set and not relevant_context_ref_set:
        return
    for task_id, report in task_reports.items():
        report_subject_ids = _valid_tokens(report.get('subject_ids') or [])
        matched_subject_ids = relevant_subject_id_set.intersection(report_subject_ids)
        report_context_refs = set(normalize_context_refs(report.get('context_refs')))
        matched_context_refs = relevant_context_ref_set.intersection(report_context_refs)
        reasons = set()
        if matched_subject_ids:
            reasons.add('subject')
        if matched_context_refs:
            reasons.add('context')
        if not reasons:
            continue
        for related_agent_id in _report_peer_agent_ids(report, agent_id=agent_id):
            if related_agent_id == agent_id:
                continue
            target = _sync_target_bucket(targets, related_agent_id)
            target['task_ids'].add(str(task_id))
            target['subject_ids'].update(matched_subject_ids)
            target['context_refs'].update(matched_context_refs)
            target['reasons'].update(reasons)
            target['sources'].add('scope')


def _merge_handoff_sync_targets(
    targets: Dict[str, Dict[str, Any]],
    *,
    agent_id: str,
    primary_task_ids: List[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> None:
    for task_id in primary_task_ids:
        report = task_reports.get(task_id) or {}
        if not _report_requires_handoff_sync(report):
            continue
        for related_agent_id in _report_peer_agent_ids(report, agent_id=agent_id):
            target = _sync_target_bucket(targets, related_agent_id)
            target['task_ids'].add(str(task_id))
            target['reasons'].add('handoff')
            target['sources'].add('handoff')


def _merge_event_sync_targets(
    targets: Dict[str, Dict[str, Any]],
    *,
    agent_id: str,
    recent_items: List[Dict[str, Any]],
) -> None:
    for item in recent_items:
        related_agent_id = text_token(item.get('related_agent_id'))
        if not related_agent_id or related_agent_id == agent_id:
            continue
        reasons = _event_sync_reasons(item)
        if not reasons:
            continue
        task_ids = _event_task_ids(item)
        target = targets.get(related_agent_id)
        if task_ids and (not target or 'task' in set(target.get('sources') or [])):
            continue
        if target is None:
            target = _sync_target_bucket(targets, related_agent_id)
        target['subject_ids'].update(_valid_tokens(item.get('subject_ids') or []))
        target['context_refs'].update(normalize_context_refs(item.get('refs')))
        target['reasons'].update(reasons)
        target['sources'].add('event')


def _report_requires_handoff_sync(report: Dict[str, Any]) -> bool:
    if bool(report.get('handoff_ready')):
        return True
    last_activity = report.get('last_activity')
    last_activity = last_activity if isinstance(last_activity, dict) else {}
    execution_disposition = text_token(last_activity.get('execution_disposition'))
    if execution_disposition == 'handoff':
        return True
    if text_token(last_activity.get('type')) != 'lease.release':
        return False
    status = text_token(last_activity.get('status'))
    return bool(status) and status != 'done'


def _normalized_sync_target(
    *,
    agent_id: str,
    task_ids: List[str],
    subject_ids: List[str],
    context_refs: List[str],
    reasons: List[str],
) -> Dict[str, Any]:
    payload = {
        'agent_id': agent_id,
        'task_ids': task_ids,
        'reasons': reasons,
    }
    if not task_ids:
        if subject_ids:
            payload['subject_ids'] = subject_ids
        if context_refs:
            payload['context_refs'] = context_refs
    return payload
