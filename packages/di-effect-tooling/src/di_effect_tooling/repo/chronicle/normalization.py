"""Chronicle transition normalization helpers.

Responsibility: normalize transition chronicle rows into the shared event contract.
Usage: import from chronicle consumers that need stable transition event shapes.
Boundary: normalization only; no filesystem reads or chronicle projection.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_contracts.repo.chronicle.rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle.rows import chronicle_is_event
from di_effect_contracts.repo.events.lease import normalize_lease_event_type
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS
from di_effect_contracts.repo.transitions.capsule.fields import TRANSITION_CAPSULE_FIELDS
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_handoff_json_ref_fields,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_has_handoff
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_COORDINATION_RUNTIME_FIELDS = (
    'coordination_key',
    'coordination_kind',
    'coordination_cycle',
    'peer_agent_ids',
    'acked_ts',
    'acked_by_agent_id',
    'claim_note',
    'claimed_ts',
    'claimed_by_agent_id',
    'claim_state',
    'claimed_reclaimable',
    'claim_owner_heartbeat_state',
    'claim_progress_basis_ts',
    'claim_progress_deadline_ts',
    'claim_takeover_allowed',
    'claim_takeover_requires_force',
    'claim_takeover_now',
    'claim_takeover_overdue_seconds',
    'claim_reclaimable_observed_ts',
    'escalated_ts',
    'resolved_ts',
    'blocking_escalation_timeout_seconds',
    'blocking_escalation_due_ts',
    'blocking_escalation_overdue_seconds',
)
TRANSITION_LOADED_FIELDS = (
    'task_id',
    'status',
    'title',
    'task_branch',
    'goal',
    'scope',
    'priority',
    'reason',
    'message',
    'kind',
    'responsible_agent_id',
    'commit_type',
    'acceptance',
    'risk_budget',
    *TASK_KERNEL_METADATA_FIELDS,
    'depends_on_task_ids',
    'context_refs',
    'files',
    'shared_files',
    'shared_file_owner_task_id',
    'commit_cadence_minutes',
    'handoff_json_ref',
    'related_task_ids',
    'refs',
    'ttl_minutes',
    'checkout_root',
    'checkout_branch',
    'checkout_kind',
    'primary_root',
    'primary_expected_branch',
    'primary_matches_expected',
    'expected_checkout_root',
    'execution_id',
    'execution_disposition',
    'worktree_root',
    'branch',
    'checkout_role',
    'expected_primary_branch',
    'evidence_tag',
    'inscription_refs',
    'paths',
    *TRANSITION_COORDINATION_RUNTIME_FIELDS,
)
TRANSITION_PRESERVE_EMPTY_FIELDS = tuple(TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS)
TRANSITION_CAPSULE_FIELD_SET = frozenset(TRANSITION_CAPSULE_FIELDS)
TRANSITION_CONTINUITY_TRIGGER_FIELDS = frozenset(
    (
        'execution_id',
        'execution_disposition',
        'checkout_root',
        'checkout_branch',
        'checkout_kind',
        'primary_root',
        'primary_expected_branch',
        'expected_checkout_root',
        'last_step',
        'next_action',
        'rollback_hint',
        'blockers',
        'work_items',
        'in_progress',
        'spec_refs',
        'evidence_refs',
        'recovery_commands',
    )
)
TRANSITION_LOADED_PAYLOAD_FIELDS = tuple(
    dict.fromkeys(
        (
            'ts',
            'event_id',
            'trace_id',
            'policy_profile',
            'result',
            'actor',
            'transitions',
            'transition_capsule',
            *TRANSITION_LOADED_FIELDS,
            *TRANSITION_CONTINUITY_TRIGGER_FIELDS,
        )
    )
)

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_chronicle_event(
    row: Dict[str, object],
) -> Optional[Dict[str, object]]:
    """Normalize one chronicle transition row into the shared event contract."""
    if chronicle_is_event(row) and chronicle_entry_kind(row) != 'transition':
        return None
    payload_dict = _loaded_transition_payload(row)
    event_type_token = normalize_lease_event_type(
        str(row.get('event_type') or payload_dict.get('type') or '').strip()
    )
    if not event_type_token:
        return None

    normalized = _build_loaded_transition_base(row, payload_dict, event_type_token)
    _merge_loaded_transition_actor(normalized, row, payload_dict)
    _merge_loaded_transition_fields(normalized, row, payload_dict)
    _merge_loaded_transition_capsule(normalized, row, payload_dict)
    normalized['payload'] = payload_dict
    return normalized


def transition_event_field(
    event: Dict[str, object],
    payload: Dict[str, object],
    field: str,
) -> object:
    """Return the first populated field from event or payload."""
    if field == 'handoff_json_ref':
        return resolve_handoff_json_ref_fields(event, payload)
    value = event.get(field)
    if value not in (None, '', [], {}):
        return value
    value = payload.get(field)
    if value not in (None, '', [], {}):
        return value
    if field not in TRANSITION_CAPSULE_FIELD_SET:
        return value
    for mapping in (event, payload):
        capsule = mapping_or_empty(mapping.get('transition_capsule'))
        if not capsule:
            continue
        nested = capsule.get(field)
        if nested not in (None, '', [], {}):
            return nested
    return value


def extract_transition_inscription_refs(
    event: Dict[str, object],
    payload: Dict[str, object],
) -> List[str]:
    """Extract repo-relative path references from one transition event."""
    refs: List[str] = []
    seen = set()
    for mapping in (event, payload):
        if not isinstance(mapping, dict):
            continue
        for field in ('files', 'changed_files', 'final_changed_files', 'paths', 'inscription_refs'):
            value = mapping.get(field)
            if isinstance(value, str):
                entries = [value]
            elif isinstance(value, list):
                entries = [item for item in value if isinstance(item, str)]
            else:
                continue
            for entry in entries:
                token = str(entry).strip().replace('\\', '/')
                if not token or token in seen:
                    continue
                seen.add(token)
                refs.append(token)
    return refs


# ============================================================================
# Private Helpers
# ============================================================================


def _loaded_transition_payload(row: Dict[str, object]) -> Dict[str, object]:  # noqa: C901
    payload = mapping_or_empty(row.get('payload'))
    if not payload:
        return {}
    normalized: Dict[str, object] = {}
    event_type_token = normalize_lease_event_type(
        str(payload.get('type') or payload.get('event_type') or '').strip()
    )
    if event_type_token:
        normalized['type'] = event_type_token
    handoff_json_ref = resolve_handoff_json_ref_fields(payload)
    if handoff_json_ref:
        normalized['handoff_json_ref'] = handoff_json_ref
    for field in TRANSITION_LOADED_PAYLOAD_FIELDS:
        if field in ('actor', 'handoff_json_ref', 'transition_capsule', 'transitions'):
            continue
        value = payload.get(field)
        if value in (None, {}):
            continue
        if value in ('', []) and field not in TRANSITION_PRESERVE_EMPTY_FIELDS:
            continue
        normalized[field] = value
    actor = payload.get('actor')
    if isinstance(actor, dict):
        normalized['actor'] = mapping_or_empty(actor)
    transition_rows = normalize_transition_contract_rows(payload.get('transitions'))
    if transition_rows:
        normalized['transitions'] = transition_rows
    payload_transition_capsule = mapping_or_empty(payload.get('transition_capsule'))
    if payload_transition_capsule:
        normalized['transition_capsule'] = resolve_transition_capsule_snapshot(
            {'transition_capsule': payload_transition_capsule}
        )
    return normalized


def _build_loaded_transition_base(
    row: Dict[str, object],
    payload_dict: Dict[str, object],
    event_type_token: str,
) -> Dict[str, object]:
    normalized = dict(payload_dict)
    normalized['type'] = event_type_token

    timestamp = str(
        row.get('recorded_at_utc') or row.get('generated_at_utc') or payload_dict.get('ts') or ''
    ).strip()
    if timestamp:
        normalized['ts'] = timestamp

    for target, raw_value in (
        ('event_id', row.get('event_id') or payload_dict.get('event_id')),
        ('trace_id', row.get('trace_id') or payload_dict.get('trace_id')),
        ('policy_profile', row.get('policy_profile') or payload_dict.get('policy_profile')),
        ('result', row.get('judgment') or payload_dict.get('result')),
    ):
        value = str(raw_value or '').strip()
        if value:
            normalized[target] = value
    return normalized


def _merge_loaded_transition_actor(
    normalized: Dict[str, object],
    row: Dict[str, object],
    payload_dict: Dict[str, object],
) -> None:
    actor = row.get('actor')
    if isinstance(actor, dict):
        normalized['actor'] = mapping_or_empty(actor)

    agent = _resolved_transition_agent_id(row, payload_dict)
    if not agent:
        return
    normalized['agent'] = agent
    normalized.setdefault(
        'actor',
        {
            'kind': 'agent',
            'id': agent,
        },
    )


def _merge_loaded_transition_fields(
    normalized: Dict[str, object],
    row: Dict[str, object],
    payload_dict: Dict[str, object],
) -> None:
    for field in TRANSITION_LOADED_FIELDS:
        value = transition_event_field(row, payload_dict, field)
        if value in (None, {}):
            continue
        if value in ('', []) and field not in TRANSITION_PRESERVE_EMPTY_FIELDS:
            continue
        if value in ('', []) and field not in row and field not in payload_dict:
            continue
        normalized[field] = value


def _merge_loaded_transition_capsule(
    normalized: Dict[str, object],
    row: Dict[str, object],
    payload_dict: Dict[str, object],
) -> None:
    if not _loaded_transition_has_capsule(row, payload_dict, normalized):
        return
    normalized['transition_capsule'] = resolve_transition_capsule_snapshot(
        {
            **row,
            **payload_dict,
            **normalized,
        }
    )


def _loaded_transition_has_capsule(
    row: Dict[str, object],
    payload_dict: Dict[str, object],
    normalized: Dict[str, object],
) -> bool:
    for mapping in (normalized, payload_dict, row):
        if mapping_or_empty(mapping.get('transition_capsule')):
            return True
    if transition_capsule_has_handoff({**row, **payload_dict, **normalized}):
        return True
    return any(
        mapping.get(field) not in (None, '', [], {})
        for field in TRANSITION_CONTINUITY_TRIGGER_FIELDS
        for mapping in (normalized, payload_dict, row)
    )


def _resolved_transition_agent_id(event: Dict[str, object], payload: Dict[str, object]) -> str:
    agent = str(event.get('agent') or payload.get('agent') or '').strip()
    if agent:
        return agent
    actor = event.get('actor')
    if not isinstance(actor, dict):
        actor = payload.get('actor')
        if not isinstance(actor, dict):
            return ''
    return str(mapping_or_empty(actor).get('id') or '').strip()
