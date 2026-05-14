"""Coordination runtime awareness projection helpers.

Responsibility: Enrich awareness actions with persisted claim and escalation lifecycle metadata.
Usage: Import from coordination runtime orchestration when projecting readable awareness state.
Boundary: Pure projection logic only; callers own runtime persistence and event emission.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _RECLAIMABLE_CLAIM_STATES,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import _elapsed_seconds
from di_effect_cli.control_plane.state.runtime._coordination_support import _ts_plus_seconds
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    _coordination_action_reclaimable_now,
)
from di_effect_core.normalize.projection.execution import apply_projection
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.numbers import positive_int_token
from di_effect_core.normalize.tokens.sequences.lists import sorted_list_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_ACTION_RUNTIME_TEXT_FIELDS = (
    'first_seen_ts',
    'last_seen_ts',
    'resolved_ts',
    'acked_by_agent_id',
    'ack_note',
    'claimed_by_agent_id',
    'claim_note',
    'claim_reclaimable_observed_ts',
)
_ACTION_RUNTIME_TIMESTAMP_FLAGS = (
    ('acked_ts', 'acked'),
    ('claimed_ts', 'claimed'),
    ('escalated_ts', 'escalated'),
)
_CLAIM_DERIVED_FIELDS = (
    'claim_state',
    'claimed_reclaimable',
    'claim_owner_heartbeat_state',
    'claim_owner_last_scope_activity_ts',
    'claim_progress_timeout_seconds',
    'claim_progress_basis_ts',
    'claim_progress_deadline_ts',
    'claim_takeover_allowed',
    'claim_takeover_requires_force',
    'claim_takeover_now',
    'claim_takeover_in_seconds',
    'claim_takeover_overdue_seconds',
    'claim_reclaimable_observed_ts',
)
_ESCALATION_TIMING_FIELDS = (
    'blocking_escalation_timeout_seconds',
    'blocking_escalation_due_ts',
    'blocking_escalation_in_seconds',
    'blocking_escalation_overdue_seconds',
)
_LIFECYCLE_EVENT_TEXT_FIELDS = (
    'acked_by_agent_id',
    'claimed_ts',
    'claimed_by_agent_id',
    'claim_state',
    'claim_owner_heartbeat_state',
    'claim_progress_basis_ts',
    'claim_progress_deadline_ts',
    'blocking_escalation_due_ts',
)
_LIFECYCLE_EVENT_TRUE_FIELDS = (
    'claimed_reclaimable',
    'claim_takeover_allowed',
    'claim_takeover_requires_force',
    'claim_takeover_now',
)
_LIFECYCLE_EVENT_INT_FIELDS = (
    'claim_takeover_overdue_seconds',
    'blocking_escalation_timeout_seconds',
    'blocking_escalation_overdue_seconds',
)
_LIFECYCLE_EVENT_TYPE_FIELDS = {
    'coordination.escalated': 'escalated_ts',
    'coordination.resolved': 'resolved_ts',
    'coordination.reclaimable': 'claim_reclaimable_observed_ts',
}
_ACTION_RUNTIME_TEXT_PROJECTION_FIELDS = projection_fields(
    _ACTION_RUNTIME_TEXT_FIELDS,
    normalizer=text_token,
)
_LIFECYCLE_EVENT_TEXT_PROJECTION_FIELDS = projection_fields(
    _LIFECYCLE_EVENT_TEXT_FIELDS,
    normalizer=text_token,
)
_LIFECYCLE_EVENT_INT_PROJECTION_FIELDS = tuple(
    projection_field(field_name, normalizer=lambda value: non_negative_int_token(value) or None)
    for field_name in _LIFECYCLE_EVENT_INT_FIELDS
)

# ============================================================================
# Private Helpers
# ============================================================================


def _copy_runtime_timestamp_flags(
    payload: Dict[str, object],
    record: Dict[str, object],
    *,
    field_pairs: Tuple[Tuple[str, str], ...],
) -> None:
    for timestamp_field, flag_field in field_pairs:
        timestamp_value = text_token(record.get(timestamp_field))
        if not timestamp_value:
            continue
        payload[flag_field] = True
        payload[timestamp_field] = timestamp_value


def _project_taskless_scope_fields(
    payload: Dict[str, object],
    record: Dict[str, object],
) -> None:
    if sorted_list_tokens(payload.get('task_ids')):
        return
    subject_ids = sorted_list_tokens(record.get('subject_ids'))
    if subject_ids:
        payload['subject_ids'] = subject_ids
    context_refs = sorted_list_tokens(record.get('context_refs'))
    if context_refs:
        payload['context_refs'] = context_refs


def _reset_projection_fields(
    payload: Dict[str, object],
    *,
    field_names: Tuple[str, ...],
) -> Dict[str, object]:
    for field_name in field_names:
        payload.pop(field_name, None)
    return payload


def _claim_owner_runtime_view(
    agents: Dict[str, object],
    *,
    claimed_by_agent_id: str,
) -> Dict[str, object]:
    agent_view = agents.get(claimed_by_agent_id)
    return mapping_or_empty(agent_view)


def _claim_owner_heartbeat_state(agent_view: Dict[str, object]) -> str:
    if not bool(agent_view.get('heartbeat_present')):
        return 'missing'
    if bool(agent_view.get('stale')):
        return 'stale'
    return 'active'


def _claim_state_from_heartbeat_state(heartbeat_state: str) -> str:
    if heartbeat_state == 'missing':
        return 'orphaned'
    if heartbeat_state == 'stale':
        return 'stale-owner'
    return 'active'


def _claim_runtime_status(
    action: Dict[str, object],
    *,
    agents: Dict[str, object],
    tasks: Dict[str, object],
    activity_index: Dict[str, object],
    claimed_by_agent_id: str,
    observed_now_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, str]:
    claimed_ts = text_token(action.get('claimed_ts'))
    heartbeat_state = _claim_owner_heartbeat_state(
        _claim_owner_runtime_view(
            agents,
            claimed_by_agent_id=claimed_by_agent_id,
        )
    )
    claim_state = _claim_state_from_heartbeat_state(heartbeat_state)
    latest_owner_activity_ts = _claim_owner_activity_ts(
        action,
        tasks=tasks,
        activity_index=activity_index,
        claimed_by_agent_id=claimed_by_agent_id,
        claimed_ts=claimed_ts,
    )
    if claim_state == 'active' and _claim_owner_stuck(
        action,
        tasks=tasks,
        activity_index=activity_index,
        claimed_by_agent_id=claimed_by_agent_id,
        observed_now_ts=observed_now_ts,
        coordination_policy=coordination_policy,
        latest_owner_activity_ts=latest_owner_activity_ts,
    ):
        claim_state = 'stuck-owner'
    return {
        'claimed_ts': claimed_ts,
        'heartbeat_state': heartbeat_state,
        'claim_state': claim_state,
        'latest_owner_activity_ts': latest_owner_activity_ts,
    }


def _project_claim_progress_fields(
    payload: Dict[str, object],
    *,
    claim_state: str,
    claimed_ts: str,
    latest_owner_activity_ts: str,
    observed_now_ts: str,
    coordination_policy: Dict[str, int],
) -> None:
    timeout_seconds = coordination_policy['claim_progress_timeout_seconds']
    payload['claim_progress_timeout_seconds'] = timeout_seconds
    if latest_owner_activity_ts:
        payload['claim_owner_last_scope_activity_ts'] = latest_owner_activity_ts
    authority_basis_ts = latest_owner_activity_ts or claimed_ts
    if not authority_basis_ts:
        return
    payload['claim_progress_basis_ts'] = authority_basis_ts
    deadline_ts = _ts_plus_seconds(authority_basis_ts, timeout_seconds)
    if deadline_ts:
        payload['claim_progress_deadline_ts'] = deadline_ts
    activity_age_seconds = _elapsed_seconds(authority_basis_ts, observed_now_ts)
    if activity_age_seconds is None or timeout_seconds <= 0:
        return
    if claim_state == 'active':
        payload['claim_takeover_in_seconds'] = max(0, timeout_seconds - activity_age_seconds)
        return
    if claim_state == 'stuck-owner':
        payload['claim_takeover_overdue_seconds'] = max(
            0,
            activity_age_seconds - timeout_seconds,
        )


def _project_claim_takeover_fields(
    payload: Dict[str, object],
    *,
    claim_state: str,
    existing_reclaimable_observed_ts: str,
    observed_now_ts: str,
) -> None:
    payload['claim_state'] = claim_state
    if claim_state in _RECLAIMABLE_CLAIM_STATES:
        payload['claimed_reclaimable'] = True
        payload['claim_takeover_allowed'] = True
        payload['claim_takeover_now'] = True
        payload['claim_reclaimable_observed_ts'] = (
            existing_reclaimable_observed_ts or observed_now_ts
        )
        return
    payload['claim_takeover_requires_force'] = True


def _lifecycle_scope_fields(record: Dict[str, object]) -> Dict[str, object]:
    task_ids = sorted_list_tokens(record.get('task_ids'))
    if task_ids:
        payload: Dict[str, object] = {'task_id': task_ids[0]}
        if len(task_ids) > 1:
            payload['related_task_ids'] = task_ids[1:]
        return payload
    payload = {}
    subject_ids = sorted_list_tokens(record.get('subject_ids'))
    if subject_ids:
        payload['subject_ids'] = subject_ids
    context_refs = sorted_list_tokens(record.get('context_refs'))
    if context_refs:
        payload['refs'] = context_refs
    return payload


def _lifecycle_optional_text_fields(record: Dict[str, object]) -> Dict[str, object]:
    return project_mapping(record, _LIFECYCLE_EVENT_TEXT_PROJECTION_FIELDS, omit_empty=True)


def _lifecycle_optional_true_fields(record: Dict[str, object]) -> Dict[str, object]:
    return {
        field_name: True
        for field_name in _LIFECYCLE_EVENT_TRUE_FIELDS
        if bool(record.get(field_name))
    }


def _lifecycle_optional_int_fields(record: Dict[str, object]) -> Dict[str, object]:
    return project_mapping(record, _LIFECYCLE_EVENT_INT_PROJECTION_FIELDS, omit_empty=True)


def _lifecycle_event_type_fields(
    event_type: str,
    record: Dict[str, object],
) -> Dict[str, object]:
    field_name = _LIFECYCLE_EVENT_TYPE_FIELDS.get(event_type, '')
    if not field_name:
        return {}
    value = text_token(record.get(field_name))
    if not value:
        return {}
    return {field_name: value}


def _enriched_action_payload(
    action: Dict[str, object],
    record: Dict[str, object],
) -> Dict[str, object]:
    payload = dict(action)
    payload['coordination_key'] = text_token(record.get('key'))
    payload['coordination_cycle'] = positive_int_token(record.get('cycle'))
    _project_taskless_scope_fields(payload, record)
    apply_projection(payload, record, _ACTION_RUNTIME_TEXT_PROJECTION_FIELDS, omit_empty=True)
    _copy_runtime_timestamp_flags(
        payload,
        record,
        field_pairs=_ACTION_RUNTIME_TIMESTAMP_FLAGS,
    )
    return payload


def _enriched_escalation_timing_payload(
    action: Dict[str, object],
    *,
    record: Dict[str, object],
    observed_now_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    payload = _reset_projection_fields(
        dict(action),
        field_names=_ESCALATION_TIMING_FIELDS,
    )
    if str(payload.get('severity') or '').strip() != 'blocking':
        return payload
    timeout_seconds = coordination_policy['blocking_escalation_seconds']
    payload['blocking_escalation_timeout_seconds'] = timeout_seconds
    first_seen_ts = str(record.get('first_seen_ts') or payload.get('first_seen_ts') or '').strip()
    if not first_seen_ts or timeout_seconds <= 0:
        return payload
    due_ts = _ts_plus_seconds(first_seen_ts, timeout_seconds)
    if due_ts:
        payload['blocking_escalation_due_ts'] = due_ts
    age_seconds = _elapsed_seconds(first_seen_ts, observed_now_ts)
    if age_seconds is None:
        return payload
    if bool(payload.get('escalated')):
        payload['blocking_escalation_overdue_seconds'] = max(0, age_seconds - timeout_seconds)
        return payload
    payload['blocking_escalation_in_seconds'] = max(0, timeout_seconds - age_seconds)
    return payload


def _enriched_claim_state_payload(
    action: Dict[str, object],
    *,
    agents: Dict[str, object],
    tasks: Dict[str, object],
    activity_index: Dict[str, object],
    observed_now_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    payload = dict(action)
    existing_reclaimable_observed_ts = str(
        payload.get('claim_reclaimable_observed_ts') or ''
    ).strip()
    payload = _reset_projection_fields(
        payload,
        field_names=_CLAIM_DERIVED_FIELDS,
    )
    claimed_by_agent_id = str(payload.get('claimed_by_agent_id') or '').strip()
    if not claimed_by_agent_id:
        return payload
    payload['claim_takeover_allowed'] = False
    payload['claim_takeover_requires_force'] = False
    status = _claim_runtime_status(
        payload,
        agents=agents,
        tasks=tasks,
        activity_index=activity_index,
        claimed_by_agent_id=claimed_by_agent_id,
        observed_now_ts=observed_now_ts,
        coordination_policy=coordination_policy,
    )
    payload['claim_owner_heartbeat_state'] = status['heartbeat_state']
    _project_claim_progress_fields(
        payload,
        claim_state=status['claim_state'],
        claimed_ts=status['claimed_ts'],
        latest_owner_activity_ts=status['latest_owner_activity_ts'],
        observed_now_ts=observed_now_ts,
        coordination_policy=coordination_policy,
    )
    _project_claim_takeover_fields(
        payload,
        claim_state=status['claim_state'],
        existing_reclaimable_observed_ts=existing_reclaimable_observed_ts,
        observed_now_ts=observed_now_ts,
    )
    return payload


def _coordination_action_claim_sort_rank(action: Dict[str, object]) -> int:
    if _coordination_action_reclaimable_now(action):
        return 0
    if not bool(action.get('claimed')):
        return 1
    return 2


def _runtime_peer_claim_owner(
    action: Dict[str, object],
    *,
    record: Optional[Dict[str, object]],
    actor_agent_id: str,
) -> str:
    active_record = record if isinstance(record, dict) and bool(record.get('active')) else {}
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    if not claimed_by_agent_id:
        claimed_by_agent_id = str(active_record.get('claimed_by_agent_id') or '').strip()
    actor = str(actor_agent_id or '').strip()
    if not claimed_by_agent_id or (actor and claimed_by_agent_id == actor):
        return ''
    return claimed_by_agent_id


def _reset_claim_runtime_status(
    record: Dict[str, object],
    *,
    claimed_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    """Reset persisted owner-health metadata after one claim owner change."""
    payload = dict(record)
    timeout_seconds = coordination_policy['claim_progress_timeout_seconds']
    payload['claim_state'] = 'active'
    payload['claimed_reclaimable'] = False
    payload['claim_owner_heartbeat_state'] = 'active'
    payload['claim_owner_last_scope_activity_ts'] = ''
    payload['claim_progress_timeout_seconds'] = timeout_seconds
    payload['claim_progress_basis_ts'] = claimed_ts
    payload['claim_progress_deadline_ts'] = _ts_plus_seconds(claimed_ts, timeout_seconds)
    payload['claim_takeover_allowed'] = False
    payload['claim_takeover_requires_force'] = False
    payload['claim_takeover_now'] = False
    payload['claim_takeover_in_seconds'] = timeout_seconds
    payload['claim_takeover_overdue_seconds'] = 0
    payload['claim_reclaimable_observed_ts'] = ''
    return payload


def _claim_owner_stuck(
    action: Dict[str, object],
    *,
    tasks: Dict[str, object],
    activity_index: Dict[str, object],
    claimed_by_agent_id: str,
    observed_now_ts: str,
    coordination_policy: Dict[str, int],
    latest_owner_activity_ts: str = '',
) -> bool:
    claimed_ts = str(action.get('claimed_ts') or '').strip()
    if not claimed_ts:
        return False
    effective_latest_owner_activity_ts = latest_owner_activity_ts or _claim_owner_activity_ts(
        action,
        tasks=tasks,
        activity_index=activity_index,
        claimed_by_agent_id=claimed_by_agent_id,
        claimed_ts=claimed_ts,
    )
    effective_owner_activity_ts = effective_latest_owner_activity_ts or claimed_ts
    activity_age_seconds = _elapsed_seconds(effective_owner_activity_ts, observed_now_ts)
    return activity_age_seconds is not None and (
        activity_age_seconds >= coordination_policy['claim_progress_timeout_seconds']
    )


def _claim_owner_activity_ts(
    action: Dict[str, object],
    *,
    tasks: Dict[str, object],
    activity_index: Dict[str, object],
    claimed_by_agent_id: str,
    claimed_ts: str,
) -> str:
    latest_progress_ts = ''
    for entry in mapping_sequence(activity_index.get(claimed_by_agent_id)):
        activity_ts = str(entry.get('ts') or '').strip()
        if not activity_ts or activity_ts <= claimed_ts:
            continue
        if not _coordination_scope_overlaps(action, activity=entry, tasks=tasks):
            continue
        if not latest_progress_ts or activity_ts > latest_progress_ts:
            latest_progress_ts = activity_ts
    for task_id in sorted_list_tokens(action.get('task_ids')):
        task_report = mapping_or_empty(tasks.get(task_id))
        activity_by_agent = mapping_or_empty(task_report.get('_last_activity_by_agent'))
        activity = mapping_or_empty(activity_by_agent.get(claimed_by_agent_id))
        activity_ts = str(activity.get('ts') or '').strip()
        if not activity_ts or activity_ts <= claimed_ts:
            continue
        if not latest_progress_ts or activity_ts > latest_progress_ts:
            latest_progress_ts = activity_ts
    return latest_progress_ts


def _coordination_scope_overlaps(
    action: Dict[str, object],
    *,
    activity: Dict[str, object],
    tasks: Dict[str, object],
) -> bool:
    action_task_ids = set(sorted_list_tokens(action.get('task_ids')))
    activity_task_ids = set(sorted_list_tokens(activity.get('task_ids')))
    if action_task_ids and activity_task_ids.intersection(action_task_ids):
        return True
    action_subject_ids = set(sorted_list_tokens(action.get('subject_ids')))
    activity_subject_ids = set(sorted_list_tokens(activity.get('subject_ids')))
    if action_subject_ids and activity_subject_ids.intersection(action_subject_ids):
        return True
    action_context_refs = set(sorted_list_tokens(action.get('context_refs')))
    activity_context_refs = set(sorted_list_tokens(activity.get('context_refs')))
    if action_context_refs and activity_context_refs.intersection(action_context_refs):
        return True
    if action_task_ids:
        for task_id in action_task_ids:
            task_report = mapping_or_empty(tasks.get(task_id))
            task_subject_ids = set(sorted_list_tokens(task_report.get('subject_ids')))
            task_context_refs = set(sorted_list_tokens(task_report.get('context_refs')))
            if task_subject_ids and activity_subject_ids.intersection(task_subject_ids):
                return True
            if task_context_refs and activity_context_refs.intersection(task_context_refs):
                return True
    return False


def _coordination_lifecycle_events(
    current_state: Dict[str, object],
    next_state: Dict[str, object],
) -> List[Dict[str, object]]:
    current_actions = mapping_or_empty(current_state.get('actions'))
    next_actions = mapping_or_empty(next_state.get('actions'))
    events: List[Dict[str, object]] = []
    for key, raw_next_record in next_actions.items():
        next_record = mapping_or_empty(raw_next_record)
        previous_record = mapping_or_empty(current_actions.get(key))
        if (
            str(next_record.get('claimed_by_agent_id') or '').strip()
            and bool(next_record.get('claimed_reclaimable'))
            and _reclaimable_lifecycle_event_required(
                previous_record,
                next_record,
            )
        ):
            events.append(_coordination_lifecycle_event('coordination.reclaimable', next_record))
        if (
            not str(previous_record.get('escalated_ts') or '').strip()
            and str(next_record.get('escalated_ts') or '').strip()
        ):
            events.append(_coordination_lifecycle_event('coordination.escalated', next_record))
        if bool(previous_record.get('active')) and not bool(next_record.get('active')):
            events.append(_coordination_lifecycle_event('coordination.resolved', next_record))
    return events


def _reclaimable_lifecycle_event_required(
    previous_record: Dict[str, object],
    next_record: Dict[str, object],
) -> bool:
    if not bool(previous_record.get('claimed_reclaimable')):
        return True
    return not _same_reclaimable_claim(previous_record, next_record)


def _same_reclaimable_claim(
    previous_record: Dict[str, object],
    next_record: Dict[str, object],
) -> bool:
    return text_token(previous_record.get('claimed_by_agent_id')) == text_token(
        next_record.get('claimed_by_agent_id')
    ) and text_token(previous_record.get('claimed_ts')) == text_token(next_record.get('claimed_ts'))


def _coordination_lifecycle_event(
    event_type: str,
    record: Dict[str, object],
) -> Dict[str, object]:
    event: Dict[str, object] = {
        'type': event_type,
        'agent': 'coordination-runtime',
        'actor': {
            'kind': 'system',
            'id': 'coordination-runtime',
        },
        'coordination_key': str(record.get('key') or '').strip(),
        'coordination_kind': str(record.get('kind') or '').strip(),
        'coordination_cycle': int_value(record.get('cycle'), default=1),
        'peer_agent_ids': sorted_list_tokens(record.get('agent_ids')),
    }
    event.update(_lifecycle_scope_fields(record))
    event.update(_lifecycle_event_type_fields(event_type, record))
    event.update(_lifecycle_optional_text_fields(record))
    event.update(_lifecycle_optional_true_fields(record))
    event.update(_lifecycle_optional_int_fields(record))
    return event
