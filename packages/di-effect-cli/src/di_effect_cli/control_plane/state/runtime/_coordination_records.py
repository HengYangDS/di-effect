"""Coordination runtime record persistence helpers.

Responsibility: Normalize, reopen, and update persisted coordination runtime records.
Usage: Import from coordination runtime orchestration when syncing or mutating record state.
Boundary: Pure record transformation helpers only; callers own file IO and event emission.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _COORDINATION_RUNTIME_VERSION,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import _elapsed_seconds
from di_effect_cli.control_plane.state.runtime.coordination_claims import coordination_action_key
from di_effect_core.normalize.projection.execution import apply_projection
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.execution import project_mapping_list
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.numbers import positive_int_token
from di_effect_core.normalize.tokens.sequences.lists import sorted_list_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_ACTION_LIST_FIELDS = (
    'agent_ids',
    'task_ids',
    'subject_ids',
    'context_refs',
    'reasons',
    'pending_observation_agent_ids',
)
_OBSERVED_STATUS_TEXT_FIELDS = (
    'acked_ts',
    'acked_by_agent_id',
    'ack_note',
    'claimed_ts',
    'claimed_by_agent_id',
    'claim_note',
)
_RUNTIME_RECORD_FIELDS = (
    projection_field('key', normalizer=text_token, default=''),
    projection_field('active', normalizer=bool, default=False),
    projection_field('cycle', normalizer=positive_int_token, default=1),
    projection_field('kind', normalizer=text_token, default=''),
    projection_field('severity', normalizer=text_token, default=''),
    *projection_fields(_ACTION_LIST_FIELDS, normalizer=sorted_list_tokens, default=[]),
    projection_field('first_seen_ts', normalizer=text_token, default=''),
    projection_field('last_seen_ts', normalizer=text_token, default=''),
    projection_field('resolved_ts', normalizer=text_token, default=''),
    *projection_fields(_OBSERVED_STATUS_TEXT_FIELDS, normalizer=text_token, default=''),
    projection_field('claim_state', normalizer=text_token, default=''),
    projection_field('claimed_reclaimable', normalizer=bool, default=False),
    projection_field('claim_owner_heartbeat_state', normalizer=text_token, default=''),
    projection_field('claim_owner_last_scope_activity_ts', normalizer=text_token, default=''),
    projection_field(
        'claim_progress_timeout_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field('claim_progress_basis_ts', normalizer=text_token, default=''),
    projection_field('claim_progress_deadline_ts', normalizer=text_token, default=''),
    projection_field('claim_takeover_allowed', normalizer=bool, default=False),
    projection_field('claim_takeover_requires_force', normalizer=bool, default=False),
    projection_field('claim_takeover_now', normalizer=bool, default=False),
    projection_field('claim_takeover_in_seconds', normalizer=non_negative_int_token, default=0),
    projection_field(
        'claim_takeover_overdue_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field('claim_reclaimable_observed_ts', normalizer=text_token, default=''),
    projection_field('escalated_ts', normalizer=text_token, default=''),
    projection_field(
        'blocking_escalation_timeout_seconds',
        normalizer=non_negative_int_token,
        default=0,
    ),
    projection_field('blocking_escalation_due_ts', normalizer=text_token, default=''),
    projection_field(
        'blocking_escalation_in_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field(
        'blocking_escalation_overdue_seconds',
        normalizer=non_negative_int_token,
        default=0,
    ),
)
_NORMALIZED_ACTION_FIELDS = (
    projection_field('kind', normalizer=text_token, default=''),
    projection_field('severity', normalizer=text_token, default=''),
    *projection_fields(_ACTION_LIST_FIELDS, normalizer=sorted_list_tokens, default=[]),
    *projection_fields(_OBSERVED_STATUS_TEXT_FIELDS, normalizer=text_token, default=''),
    projection_field('claimed', normalizer=bool, default=False),
    projection_field('claimed_reclaimable', normalizer=bool, default=False),
    projection_field('claim_state', normalizer=text_token, default=''),
)
_OBSERVATION_METADATA_FIELDS = (
    projection_field('claim_state', normalizer=text_token, default=''),
    projection_field('claimed_reclaimable', normalizer=bool, default=False),
    projection_field('claim_owner_heartbeat_state', normalizer=text_token, default=''),
    projection_field('claim_owner_last_scope_activity_ts', normalizer=text_token, default=''),
    projection_field(
        'claim_progress_timeout_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field('claim_progress_basis_ts', normalizer=text_token, default=''),
    projection_field('claim_progress_deadline_ts', normalizer=text_token, default=''),
    projection_field('claim_takeover_allowed', normalizer=bool, default=False),
    projection_field('claim_takeover_requires_force', normalizer=bool, default=False),
    projection_field('claim_takeover_now', normalizer=bool, default=False),
    projection_field('claim_takeover_in_seconds', normalizer=non_negative_int_token, default=0),
    projection_field(
        'claim_takeover_overdue_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field('claim_reclaimable_observed_ts', normalizer=text_token, default=''),
    projection_field(
        'blocking_escalation_timeout_seconds',
        normalizer=non_negative_int_token,
        default=0,
    ),
    projection_field('blocking_escalation_due_ts', normalizer=text_token, default=''),
    projection_field(
        'blocking_escalation_in_seconds', normalizer=non_negative_int_token, default=0
    ),
    projection_field(
        'blocking_escalation_overdue_seconds',
        normalizer=non_negative_int_token,
        default=0,
    ),
)
_ACTION_UPDATE_FIELDS = (
    projection_field('kind', normalizer=text_token, default=''),
    projection_field('severity', normalizer=text_token, default=''),
    *projection_fields(_ACTION_LIST_FIELDS, normalizer=sorted_list_tokens, default=[]),
)
_OBSERVED_STATUS_FIELDS = projection_fields(_OBSERVED_STATUS_TEXT_FIELDS, normalizer=text_token)
_REOPENED_CLAIM_CONTINUITY_FIELDS = ('claim_reclaimable_observed_ts',)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_runtime_payload(payload: Dict[str, object]) -> Dict[str, object]:
    actions = object_record_map(payload.get('actions'))
    normalized_actions = {
        key: _normalized_runtime_record(key, value)
        for key, value in sorted(actions.items())
        if str(key or '').strip()
    }
    return {
        'version': _COORDINATION_RUNTIME_VERSION,
        'actions': normalized_actions,
    }


def _normalized_runtime_record(key: str, payload: Dict[str, object]) -> Dict[str, object]:
    source = dict(payload)
    source['key'] = key
    return project_mapping(source, _RUNTIME_RECORD_FIELDS)


def _runtime_action_record(
    state: Dict[str, object],
    key: str,
    *,
    action: Optional[Dict[str, object]] = None,
) -> Optional[Dict[str, object]]:
    if not key:
        return None
    actions = object_record_map(state.get('actions'))
    record_key = _matching_runtime_record_key(actions, action or {}, key)
    record = actions.get(record_key)
    if not isinstance(record, dict):
        return None
    return dict(record)


def _normalized_actions(actions: List[Dict[str, Any]]) -> List[Dict[str, object]]:
    return project_mapping_list(actions, _NORMALIZED_ACTION_FIELDS)


def _project_runtime_observation_metadata(
    state: Dict[str, object],
    *,
    awareness: Dict[str, object],
) -> Dict[str, object]:
    records = object_record_map(state.get('actions'))
    awareness_actions = awareness.get('coordination_actions')
    awareness_actions = awareness_actions if isinstance(awareness_actions, list) else []
    actions_by_key: Dict[str, Dict[str, object]] = {}
    for raw_action in awareness_actions:
        action = object_dict(raw_action)
        key = coordination_action_key(action)
        if not key:
            continue
        actions_by_key[key] = action
    projected_actions = {
        key: _project_runtime_record_observation_metadata(
            key,
            record,
            action=actions_by_key.get(key),
        )
        for key, record in sorted(records.items())
    }
    return {
        'version': _COORDINATION_RUNTIME_VERSION,
        'actions': projected_actions,
    }


def _project_runtime_record_observation_metadata(
    key: str,
    record: Dict[str, object],
    *,
    action: Optional[Dict[str, object]],
) -> Dict[str, object]:
    payload = dict(record)
    source = action if isinstance(action, dict) else record
    payload = _merged_observed_runtime_status(payload, source)
    apply_projection(payload, source, _OBSERVATION_METADATA_FIELDS)
    return _normalized_runtime_record(key, payload)


def _synced_runtime_payload(
    current_state: Dict[str, object],
    awareness: Dict[str, Any],
    *,
    seen_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    records = object_record_map(current_state.get('actions'))
    active_keys = set()
    for action in _normalized_actions(mapping_list(awareness.get('coordination_actions'))):
        key = coordination_action_key(action)
        if not key:
            continue
        active_keys.add(key)
        lookup_key = _matching_runtime_record_key(records, action, key)
        record = records.get(lookup_key) if lookup_key else None
        if record is None:
            records[key] = _opened_runtime_record(
                action,
                key,
                seen_ts=seen_ts,
                cycle=1,
                coordination_policy=coordination_policy,
            )
            continue
        if lookup_key and lookup_key != key:
            payload = dict(record)
            payload['key'] = key
            records.pop(lookup_key, None)
            records[key] = payload
            record = payload
        if not bool(record.get('active')):
            cycle = max(1, positive_int_token(record.get('cycle'), default=1) + 1)
            records[key] = _reopened_runtime_record(
                action,
                key,
                previous_record=record,
                seen_ts=seen_ts,
                cycle=cycle,
                coordination_policy=coordination_policy,
            )
            continue
        records[key] = _updated_runtime_record(
            record,
            action,
            seen_ts=seen_ts,
            coordination_policy=coordination_policy,
        )
    for key, record in records.items():
        if key in active_keys or not bool(record.get('active')):
            continue
        record['active'] = False
        record['resolved_ts'] = seen_ts
    return _normalized_runtime_payload(
        {
            'version': _COORDINATION_RUNTIME_VERSION,
            'actions': records,
        }
    )


def _opened_runtime_record(
    action: Dict[str, object],
    key: str,
    *,
    seen_ts: str,
    cycle: int,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    payload = project_mapping(
        action,
        _ACTION_UPDATE_FIELDS,
        fixed={
            'key': key,
            'active': True,
            'cycle': positive_int_token(cycle),
            'first_seen_ts': seen_ts,
            'last_seen_ts': seen_ts,
            'resolved_ts': '',
            'escalated_ts': '',
        },
    )
    apply_projection(payload, action, _OBSERVED_STATUS_FIELDS, omit_empty=True)
    return _maybe_escalate_record(
        payload,
        seen_ts=seen_ts,
        coordination_policy=coordination_policy,
    )


def _reopened_runtime_record(
    action: Dict[str, object],
    key: str,
    *,
    previous_record: Dict[str, object],
    seen_ts: str,
    cycle: int,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    payload = _opened_runtime_record(
        action,
        key,
        seen_ts=seen_ts,
        cycle=cycle,
        coordination_policy=coordination_policy,
    )
    if _same_observed_claim(previous_record, payload):
        _copy_claim_continuity(payload, previous_record)
    return payload


def _same_observed_claim(
    previous_record: Dict[str, object],
    next_record: Dict[str, object],
) -> bool:
    return text_token(previous_record.get('claimed_by_agent_id')) == text_token(
        next_record.get('claimed_by_agent_id')
    ) and text_token(previous_record.get('claimed_ts')) == text_token(next_record.get('claimed_ts'))


def _copy_claim_continuity(
    payload: Dict[str, object],
    previous_record: Dict[str, object],
) -> None:
    for field_name in _REOPENED_CLAIM_CONTINUITY_FIELDS:
        value = previous_record.get(field_name)
        if value and not payload.get(field_name):
            payload[field_name] = value


def _matching_runtime_record_key(
    records: Dict[str, Dict[str, object]],
    action: Dict[str, object],
    key: str,
) -> str:
    if key and key in records:
        return key
    from di_effect_cli.control_plane.state.runtime._coordination_support import (
        _coordination_action_scope_key,
    )

    scope_key = _coordination_action_scope_key(action)
    if not scope_key:
        return ''
    current_pending_agent_ids = sorted_list_tokens(action.get('pending_observation_agent_ids'))
    active_matches = [
        record_key
        for record_key, record in records.items()
        if _coordination_action_scope_key(record) == scope_key
        and bool(record.get('active'))
        and _record_pending_transition_matches(
            record,
            current_pending_agent_ids=current_pending_agent_ids,
        )
    ]
    if len(active_matches) == 1:
        return active_matches[0]
    matches = [
        record_key
        for record_key, record in records.items()
        if _coordination_action_scope_key(record) == scope_key
        and _record_pending_transition_matches(
            record,
            current_pending_agent_ids=current_pending_agent_ids,
        )
    ]
    if len(matches) == 1:
        return matches[0]
    return ''


def _record_pending_transition_matches(
    record: Dict[str, object],
    *,
    current_pending_agent_ids: List[str],
) -> bool:
    record_pending_agent_ids = sorted_list_tokens(record.get('pending_observation_agent_ids'))
    if current_pending_agent_ids:
        return not record_pending_agent_ids
    return bool(record_pending_agent_ids)


def _updated_runtime_record(
    current: Dict[str, object],
    action: Dict[str, object],
    *,
    seen_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    payload = dict(current)
    payload['active'] = True
    apply_projection(payload, action, _ACTION_UPDATE_FIELDS)
    payload['last_seen_ts'] = seen_ts
    payload['resolved_ts'] = ''
    payload = _merged_observed_runtime_status(payload, action)
    return _maybe_escalate_record(
        payload,
        seen_ts=seen_ts,
        coordination_policy=coordination_policy,
    )


def _maybe_escalate_record(
    record: Dict[str, object],
    *,
    seen_ts: str,
    coordination_policy: Dict[str, int],
) -> Dict[str, object]:
    if str(record.get('severity') or '').strip() != 'blocking':
        payload = dict(record)
        payload['escalated_ts'] = ''
        return payload
    if str(record.get('escalated_ts') or '').strip():
        return record
    age_seconds = _elapsed_seconds(str(record.get('first_seen_ts') or '').strip(), seen_ts)
    if age_seconds is None or age_seconds < coordination_policy['blocking_escalation_seconds']:
        return record
    payload = dict(record)
    payload['escalated_ts'] = seen_ts
    return payload


def _merged_observed_runtime_status(
    record: Dict[str, object],
    action: Dict[str, object],
) -> Dict[str, object]:
    payload = dict(record)
    apply_projection(payload, action, _OBSERVED_STATUS_FIELDS, omit_empty=True)
    return payload
