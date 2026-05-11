"""Transition capsule normalization helpers.

Responsibility: normalize transition continuity capsule payloads and task or checkpoint projections into stable snapshots.
Usage: import from transition capsule builders, storage, and continuity projections.
Boundary: normalization only; no handoff policy decisions, workflow orchestration, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_contracts.repo.payloads.access import (
    source_field_present as payload_source_field_present,
)
from di_effect_contracts.repo.transitions.source.access import MISSING
from di_effect_contracts.repo.transitions.source.access import explicit_nested_mapping
from di_effect_contracts.repo.transitions.source.access import source_field_present
from di_effect_contracts.repo.transitions.source.access import source_mapping
from di_effect_contracts.repo.transitions.source.access import source_value
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens

from .fields import TRANSITION_CAPSULE_FIELDS
from .fields import TRANSITION_CAPSULE_LIST_FIELDS
from .fields import TRANSITION_CAPSULE_TEXT_FIELDS

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_capsule_snapshot(source: object) -> Dict[str, object]:
    """Return full normalized capsule with defaults for every field."""
    payload = _transition_capsule_defaults()
    payload.update(normalize_transition_capsule_patch(source))
    return payload


def normalize_transition_capsule_patch(source: object) -> Dict[str, object]:
    """Return normalized capsule fields explicitly present on the source."""
    payload: Dict[str, object] = {}
    for field in TRANSITION_CAPSULE_FIELDS:
        raw = _source_value(source, field)
        if raw is MISSING or raw is None:
            continue
        payload[field] = _normalize_transition_capsule_field(field, raw)
    return payload


def resolve_handoff_json_ref(*values: object) -> str:
    """Return the first explicit canonical JSON handoff ref."""
    for value in values:
        token = str(value or '').strip()
        if not token or not token.lower().endswith('.json'):
            continue
        return token
    return ''


def resolve_handoff_json_ref_fields(*sources: object, derived: object = '') -> str:
    """Return canonical handoff JSON ref across explicit fields and one derived fallback."""
    explicit_values = []
    for source in sources:
        explicit_value = _source_value(source, 'handoff_json_ref')
        if explicit_value is not MISSING:
            explicit_values.append(explicit_value)
    return resolve_handoff_json_ref(*explicit_values, derived)


def handoff_locator_fields_present(*sources: object) -> bool:
    """Return whether any source explicitly carries handoff locator fields."""
    return any(payload_source_field_present(source, 'handoff_json_ref') for source in sources)


def resolve_transition_capsule_snapshot(source: object) -> Dict[str, object]:
    """Return one full capsule snapshot with fallback for task and checkpoint shapes."""
    explicit_capsule = _explicit_transition_capsule_mapping(source)
    payload = normalize_transition_capsule_snapshot(explicit_capsule or source)
    payload = _merge_transition_capsule_patch(payload, _task_execution_shape_patch(source))
    payload = _merge_transition_capsule_patch(payload, _checkpoint_shape_patch(source))
    if not _normalize_transition_capsule_tokens(payload.get('recovery_commands')):
        next_action = str(payload.get('next_action') or '').strip()
        payload['recovery_commands'] = [next_action] if next_action else []
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _transition_capsule_defaults() -> Dict[str, object]:
    payload: Dict[str, object] = dict.fromkeys(TRANSITION_CAPSULE_TEXT_FIELDS, '')
    payload.update({field: [] for field in TRANSITION_CAPSULE_LIST_FIELDS})
    return payload


def _normalize_transition_capsule_tokens(value: object) -> List[str]:
    """Normalize comma-separated/list capsule values to stable ordered tokens."""
    if not isinstance(value, (str, list, tuple)):
        return []
    return collect_text_tokens(value, split_commas=True)


def _merge_transition_capsule_patch(
    payload: Dict[str, object],
    patch: Dict[str, object],
) -> Dict[str, object]:
    merged = dict(payload)
    for field in TRANSITION_CAPSULE_TEXT_FIELDS:
        token = str(merged.get(field) or '').strip()
        if token:
            continue
        fallback = str(patch.get(field) or '').strip()
        if fallback:
            merged[field] = fallback
    for field in TRANSITION_CAPSULE_LIST_FIELDS:
        values = _normalize_transition_capsule_tokens(merged.get(field))
        if values:
            continue
        fallback = _normalize_transition_capsule_tokens(patch.get(field))
        if fallback:
            merged[field] = fallback
    return merged


def _task_execution_shape_patch(source: object) -> Dict[str, object]:
    task_id = _string_token(_source_value(source, 'task_id'))
    agent_id = _string_token(_source_value(source, 'agent_id'))
    execution_id = _string_token(_source_value(source, 'execution_id'))
    next_action = _string_token(_source_value(source, 'next_action'))
    last_step = _string_token(_source_value(source, 'last_step'))
    if not any((task_id, agent_id, execution_id, next_action, last_step)):
        return {}
    task_branch = _string_token(_source_value(source, 'task_branch'))
    checkout_branch = _string_token(_source_value(source, 'checkout_branch'))
    return normalize_transition_capsule_patch(
        {
            'updated': _source_value(source, 'updated'),
            'actor_id': agent_id,
            'branch': checkout_branch or task_branch,
            'subject_kind': 'task' if task_id else '',
            'subject_id': task_id,
            'status': _source_value(source, 'status'),
            'task_branch': task_branch,
            'execution_id': execution_id,
            'execution_disposition': _source_value(source, 'execution_disposition'),
            'checkout_root': _source_value(source, 'checkout_root'),
            'checkout_branch': checkout_branch,
            'checkout_kind': _source_value(source, 'checkout_kind'),
            'primary_root': _source_value(source, 'primary_root'),
            'primary_expected_branch': _source_value(source, 'primary_expected_branch'),
            'expected_checkout_root': _source_value(source, 'expected_checkout_root'),
            'last_step': last_step,
            'next_action': next_action,
            'rollback_hint': _source_value(source, 'rollback_hint'),
            'blockers': _source_value(source, 'blockers'),
            'spec_refs': _source_value(source, 'spec_refs'),
            'evidence_refs': _source_value(source, 'evidence_refs'),
            'recovery_commands': _source_value(source, 'recovery_commands'),
        }
    )


def _checkpoint_shape_patch(source: object) -> Dict[str, object]:
    metadata = source_mapping(source, 'metadata')
    work_ledger = source_mapping(source, 'work_ledger')
    spec_ledger = source_mapping(source, 'spec_ledger')
    validation_ledger = source_mapping(source, 'validation_ledger')
    checkpoint_id = _string_token(_source_value(source, 'checkpoint_id'))
    if not any((metadata, work_ledger, spec_ledger, validation_ledger, checkpoint_id)):
        return {}
    stage = _string_token(metadata.get('stage')) if metadata else ''
    return normalize_transition_capsule_patch(
        {
            'updated': metadata.get('timestamp') if metadata else '',
            'actor_id': metadata.get('owner') if metadata else '',
            'branch': metadata.get('branch') if metadata else '',
            'subject_kind': 'stage' if stage or checkpoint_id else '',
            'subject_id': stage or checkpoint_id,
            'status': metadata.get('status') if metadata else '',
            'last_step': _source_value(source, 'handoff_last_step'),
            'next_action': work_ledger.get('next_action') if work_ledger else '',
            'rollback_hint': _source_value(source, 'handoff_rollback_hint'),
            'blockers': work_ledger.get('blocked') if work_ledger else [],
            'work_items': work_ledger.get('work_items') if work_ledger else [],
            'in_progress': work_ledger.get('in_progress') if work_ledger else [],
            'spec_refs': spec_ledger.get('touched_refs') if spec_ledger else [],
            'evidence_refs': validation_ledger.get('evidence_refs') if validation_ledger else [],
            'recovery_commands': work_ledger.get('recovery_commands') if work_ledger else [],
        }
    )


def _source_value(source: object, key: str) -> object:
    return source_value(source, key, nested_key='transition_capsule')


def _source_field_present(source: object, key: str) -> bool:
    return source_field_present(source, key, nested_key='transition_capsule')


def _explicit_transition_capsule_mapping(source: object) -> Dict[str, object]:
    return explicit_nested_mapping(source, 'transition_capsule')


def _normalize_transition_capsule_field(field: str, value: object) -> object:
    if field in TRANSITION_CAPSULE_LIST_FIELDS:
        return _normalize_transition_capsule_tokens(value)
    return str(value or '').strip()


def _string_token(value: object) -> str:
    if value is MISSING:
        return ''
    return str(value or '').strip()
