"""Coordination-awareness shared primitives.

Responsibility: normalize agent/task tokens, heartbeat scope, and shared awareness projection primitives.
Usage: import from sibling awareness task-report, event, model, and agent-view modules.
Boundary: pure projection primitives only; no control-plane IO or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Set

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

ACTIVE_AGENT_STALE_SECONDS = 120
AGENT_PROGRESS_STALE_SECONDS = 300
_SYNC_REASON_ORDER = (
    'handoff',
    'dependency',
    'dependent',
    'overlap',
    'shared-file',
    'checkout',
    'context',
    'subject',
    'note',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _task_has_conflict(report: Mapping[str, Any]) -> bool:
    return bool(
        list(report.get('foreign_active_overlap_task_ids') or [])
        or list(report.get('checkout_conflict_task_ids') or [])
        or list(report.get('foreign_active_shared_task_ids') or [])
    )


def _task_responsible_agent_id(task: Mapping[str, Any]) -> str:
    return text_token(task.get('responsible_agent_id'))


def _collect_subject_ids(task_ids: Iterable[str], tasks: Dict[str, Dict[str, Any]]) -> List[str]:
    subject_ids: List[str] = []
    for task_id in task_ids:
        kernel = normalize_task_kernel_metadata_snapshot(tasks.get(task_id) or {})
        subject_ids = collect_text_tokens(subject_ids, kernel.get('subject_ids'))
    return subject_ids


def _collect_context_refs(task_ids: Iterable[str], tasks: Dict[str, Dict[str, Any]]) -> List[str]:
    context_refs: List[str] = []
    for task_id in task_ids:
        context_refs = collect_text_tokens(
            context_refs,
            normalize_context_refs((tasks.get(task_id) or {}).get('context_refs')),
        )
    return context_refs


def _collect_report_subject_ids(
    task_ids: Iterable[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[str]:
    subject_ids: List[str] = []
    for task_id in collect_text_tokens(task_ids):
        report = task_reports.get(task_id) or {}
        subject_ids = collect_text_tokens(subject_ids, report.get('subject_ids'))
    return subject_ids


def _collect_report_context_refs(
    task_ids: Iterable[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[str]:
    context_refs: List[str] = []
    for task_id in collect_text_tokens(task_ids):
        report = task_reports.get(task_id) or {}
        context_refs = collect_text_tokens(context_refs, report.get('context_refs'))
    return context_refs


def _related_task_ids(
    primary_task_ids: Iterable[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[str]:
    related: List[str] = []
    primary_ids = collect_text_tokens(primary_task_ids)
    seen = set(primary_ids)
    for task_id in primary_ids:
        report = task_reports.get(task_id) or {}
        for related_task_id in list(report.get('related_task_ids') or []):
            token = text_token(related_task_id)
            if not token or token in seen:
                continue
            related.append(token)
            seen.add(token)
    return related


def _heartbeat_scope_snapshot(heartbeat: Mapping[str, Any]) -> Dict[str, List[str]]:
    return {
        'active_task_ids': normalize_task_ids(heartbeat.get('active_task_ids')),
        'active_subject_ids': collect_text_tokens(heartbeat.get('active_subject_ids')),
        'active_context_refs': normalize_context_refs(heartbeat.get('active_context_refs')),
        'coordination_task_ids': normalize_task_ids(heartbeat.get('coordination_task_ids')),
        'coordination_subject_ids': collect_text_tokens(heartbeat.get('coordination_subject_ids')),
        'coordination_context_refs': normalize_context_refs(
            heartbeat.get('coordination_context_refs')
        ),
    }


def _heartbeat_stale(heartbeat: Mapping[str, Any]) -> bool:
    age_seconds = heartbeat.get('age_seconds')
    if not isinstance(age_seconds, int):
        return False
    return age_seconds > ACTIVE_AGENT_STALE_SECONDS


def _valid_tokens(values: object) -> Set[str]:
    return set(text_tokens(values)).difference({'unknown'})


def _sorted_valid_tokens(values: object) -> List[str]:
    return sorted(_valid_tokens(values))


def _sorted_reasons(values: object) -> List[str]:
    reason_set = _valid_tokens(values)
    ordered = [reason for reason in _SYNC_REASON_ORDER if reason in reason_set]
    extras = sorted(reason_set.difference(set(_SYNC_REASON_ORDER)))
    return ordered + extras


def _report_peer_agent_ids(report: Mapping[str, Any], *, agent_id: str) -> List[str]:
    return sorted(
        (
            _valid_tokens(report.get('observed_active_agent_ids') or [])
            | _valid_tokens(report.get('observed_coordination_agent_ids') or [])
        ).difference({text_token(agent_id)})
    )


def _event_task_ids(event: Mapping[str, Any]) -> List[str]:
    return collect_text_tokens(
        normalize_task_ids(event.get('task_id')),
        normalize_task_ids(event.get('related_task_ids')),
    )


def _event_sync_reasons(
    event: Mapping[str, Any],
    *,
    include_subject: bool = False,
) -> List[str]:
    reasons = set()
    raw_type = text_token(event.get('type'))
    kind = text_token(event.get('kind'))
    if raw_type == 'note':
        reasons.add('note')
    if kind in ('handoff', 'dependency', 'context'):
        reasons.add(kind)
    if normalize_context_refs(event.get('refs')):
        reasons.add('context')
    if include_subject and _valid_tokens(event.get('subject_ids') or []):
        reasons.add('subject')
    return _sorted_reasons(reasons)


def _heartbeat_progress_snapshot(heartbeat: Mapping[str, Any]) -> Dict[str, Any]:
    payload = {
        'progress_phase': text_token(heartbeat.get('progress_phase')),
        'progress_summary': text_token(heartbeat.get('progress_summary')),
        'progress_next_step': text_token(heartbeat.get('progress_next_step')),
        'progress_blockers': collect_text_tokens(heartbeat.get('progress_blockers')),
        'progress_owned_paths': collect_text_tokens(heartbeat.get('progress_owned_paths')),
        'progress_evidence_refs': collect_text_tokens(heartbeat.get('progress_evidence_refs')),
        'progress_revision': max(0, int_token(heartbeat.get('progress_revision'))),
        'last_progress_ts': text_token(heartbeat.get('last_progress_ts')),
        'progress_age_seconds': max(0, int_token(heartbeat.get('progress_age_seconds'))),
    }
    payload['progress_present'] = bool(
        payload['progress_phase']
        or payload['progress_summary']
        or payload['progress_next_step']
        or payload['progress_blockers']
        or payload['progress_owned_paths']
        or payload['progress_evidence_refs']
        or payload['progress_revision']
        or payload['last_progress_ts']
    )
    payload['progress_stale'] = bool(
        payload['progress_present']
        and not _heartbeat_stale(heartbeat)
        and int(payload['progress_age_seconds']) > AGENT_PROGRESS_STALE_SECONDS
    )
    return payload


def _preview_text(value: str, *, limit: int = 60) -> str:
    token = collapsed_text_token(value)
    if len(token) <= limit:
        return token
    return f'{token[: limit - 3].rstrip()}...'
