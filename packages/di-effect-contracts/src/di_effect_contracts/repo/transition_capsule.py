"""Shared transition capsule contract.

Responsibility: Define and normalize the stable continuity capsule shared by
task handoff and rollout checkpoint JSON projections.
Usage: Import from repo workflows that write or read durable transition state.
Boundary: Pure contract normalization only; no IO, rendering, or registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TRANSITION_CAPSULE_FIELDS',
    'TRANSITION_CAPSULE_LIST_FIELDS',
    'TRANSITION_CAPSULE_TEXT_FIELDS',
    'build_transition_capsule',
    'handoff_locator_fields_present',
    'handoff_json_ref_from_markdown_ref',
    'normalize_transition_capsule_patch',
    'normalize_transition_capsule_snapshot',
    'normalize_transition_capsule_tokens',
    'resolve_handoff_json_ref',
    'resolve_handoff_json_ref_fields',
    'resolve_transition_capsule_snapshot',
    'transition_capsule_has_handoff',
]

# ============================================================================
# Constants
# ============================================================================

TRANSITION_CAPSULE_TEXT_FIELDS = (
    'updated',
    'actor_id',
    'branch',
    'subject_kind',
    'subject_id',
    'status',
    'task_branch',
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
)
TRANSITION_CAPSULE_LIST_FIELDS = (
    'blockers',
    'work_items',
    'in_progress',
    'spec_refs',
    'evidence_refs',
    'recovery_commands',
)
TRANSITION_CAPSULE_FIELDS = (
    *TRANSITION_CAPSULE_TEXT_FIELDS,
    *TRANSITION_CAPSULE_LIST_FIELDS,
)

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def build_transition_capsule(  # noqa: PLR0913
    *,
    updated: str = '',
    actor_id: str = '',
    branch: str = '',
    subject_kind: str = '',
    subject_id: str = '',
    status: str = '',
    task_branch: str = '',
    execution_id: str = '',
    execution_disposition: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    last_step: str = '',
    next_action: str = '',
    rollback_hint: str = '',
    blockers: object = None,
    work_items: object = None,
    in_progress: object = None,
    spec_refs: object = None,
    evidence_refs: object = None,
    recovery_commands: object = None,
) -> Dict[str, object]:
    """Return one normalized transition capsule snapshot."""
    next_action_token = str(next_action or '').strip()
    commands = recovery_commands
    if commands in (None, '', [], ()):
        commands = [next_action_token] if next_action_token else []
    return normalize_transition_capsule_snapshot(
        {
            'updated': updated,
            'actor_id': actor_id,
            'branch': branch,
            'subject_kind': subject_kind,
            'subject_id': subject_id,
            'status': status,
            'task_branch': task_branch,
            'execution_id': execution_id,
            'execution_disposition': execution_disposition,
            'checkout_root': checkout_root,
            'checkout_branch': checkout_branch,
            'checkout_kind': checkout_kind,
            'primary_root': primary_root,
            'primary_expected_branch': primary_expected_branch,
            'expected_checkout_root': expected_checkout_root,
            'last_step': last_step,
            'next_action': next_action_token,
            'rollback_hint': rollback_hint,
            'blockers': blockers,
            'work_items': work_items,
            'in_progress': in_progress,
            'spec_refs': spec_refs,
            'evidence_refs': evidence_refs,
            'recovery_commands': commands,
        }
    )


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
        if raw is _MISSING or raw is None:
            continue
        payload[field] = _normalize_transition_capsule_field(field, raw)
    return payload


def normalize_transition_capsule_tokens(value: object) -> List[str]:
    """Normalize comma-separated/list capsule values to stable ordered tokens."""
    if isinstance(value, str):
        items = value.split(',')
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return []
    rows: List[str] = []
    seen = set()
    for item in items:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return rows


def handoff_json_ref_from_markdown_ref(markdown_ref: object) -> str:
    """Return the canonical JSON handoff ref paired with one legacy markdown ref."""
    token = str(markdown_ref or '').strip()
    if not token:
        return ''
    if not token.lower().endswith('.md'):
        return ''
    return '{0}.json'.format(token[:-3])


def resolve_handoff_json_ref(*values: object) -> str:
    """Return the first canonical JSON handoff ref across explicit and legacy values."""
    for value in values:
        token = str(value or '').strip()
        if not token:
            continue
        legacy_ref = handoff_json_ref_from_markdown_ref(token)
        if legacy_ref:
            return legacy_ref
        return token
    return ''


def resolve_handoff_json_ref_fields(*sources: object, derived: object = '') -> str:
    """Return canonical handoff JSON ref across source mappings and one derived fallback."""
    explicit_values = []
    legacy_values = []
    for source in sources:
        explicit_value = _source_value(source, 'handoff_json_ref')
        if explicit_value is not _MISSING:
            explicit_values.append(explicit_value)
        legacy_value = _source_value(source, 'handoff_ref')
        if legacy_value is not _MISSING:
            legacy_values.append(legacy_value)
    return resolve_handoff_json_ref(*explicit_values, *legacy_values, derived)


def handoff_locator_fields_present(*sources: object) -> bool:
    """Return whether any source explicitly carries handoff locator fields."""
    for source in sources:
        if _source_field_present(source, 'handoff_json_ref'):
            return True
        if _source_field_present(source, 'handoff_ref'):
            return True
    return False


def resolve_transition_capsule_snapshot(source: object) -> Dict[str, object]:
    """Return one full capsule snapshot with compatibility fallback for legacy shapes."""
    explicit_capsule = _explicit_transition_capsule_mapping(source)
    payload = normalize_transition_capsule_snapshot(explicit_capsule or source)
    payload = _merge_transition_capsule_patch(payload, _legacy_task_handoff_patch(source))
    payload = _merge_transition_capsule_patch(payload, _legacy_checkpoint_patch(source))
    if not normalize_transition_capsule_tokens(payload.get('recovery_commands')):
        next_action = str(payload.get('next_action') or '').strip()
        payload['recovery_commands'] = [next_action] if next_action else []
    return payload


def transition_capsule_has_handoff(source: object) -> bool:
    """Return whether one source carries handoff continuity semantics."""
    if _string_token(_source_value(source, 'handoff_ref')):
        return True
    if _string_token(_source_value(source, 'handoff_json_ref')):
        return True
    capsule = resolve_transition_capsule_snapshot(source)
    return bool(str(capsule.get('next_action') or '').strip())


# ============================================================================
# Private Helpers
# ============================================================================


def _transition_capsule_defaults() -> Dict[str, object]:
    payload = cast(
        Dict[str, object],
        dict.fromkeys(TRANSITION_CAPSULE_TEXT_FIELDS, ''),
    )
    payload.update({field: [] for field in TRANSITION_CAPSULE_LIST_FIELDS})
    return payload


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
        values = normalize_transition_capsule_tokens(merged.get(field))
        if values:
            continue
        fallback_values = normalize_transition_capsule_tokens(patch.get(field))
        if fallback_values:
            merged[field] = fallback_values
    return merged


def _legacy_task_handoff_patch(source: object) -> Dict[str, object]:
    task_id = _string_token(_source_value(source, 'task_id'))
    agent_id = _string_token(_source_value(source, 'agent_id'))
    execution_id = _string_token(_source_value(source, 'execution_id'))
    next_action = _string_token(_source_value(source, 'next_action')) or _string_token(
        _source_value(source, 'handoff_next_action')
    )
    last_step = _string_token(_source_value(source, 'last_step'))
    if not any((task_id, agent_id, execution_id, next_action, last_step)):
        return {}
    task_branch = _string_token(_source_value(source, 'task_branch'))
    checkout_branch = _string_token(_source_value(source, 'checkout_branch'))
    updated = _source_value(source, 'updated')
    if updated in (_MISSING, None, ''):
        updated = _source_value(source, 'handoff_updated')
    return normalize_transition_capsule_patch(
        {
            'updated': updated,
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


def _legacy_checkpoint_patch(source: object) -> Dict[str, object]:
    metadata = _mapping_token_source(source, 'metadata')
    work_ledger = _mapping_token_source(source, 'work_ledger')
    spec_ledger = _mapping_token_source(source, 'spec_ledger')
    validation_ledger = _mapping_token_source(source, 'validation_ledger')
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
    source_mapping = _string_object_mapping(source)
    if source_mapping:
        return _mapping_value(source_mapping, key)
    direct = getattr(source, key, _MISSING)
    if direct is not _MISSING:
        return direct
    capsule = _string_object_mapping(getattr(source, 'transition_capsule', _MISSING))
    if capsule:
        return _mapping_value(capsule, key)
    payload = _string_object_mapping(getattr(source, 'payload', _MISSING))
    if payload:
        return _mapping_value(payload, key)
    return _MISSING


def _source_field_present(source: object, key: str) -> bool:
    source_mapping = _string_object_mapping(source)
    if source_mapping:
        if key in source_mapping:
            return True
        payload = _string_object_mapping(source_mapping.get('payload'))
        return bool(payload) and key in payload
    if getattr(source, key, _MISSING) is not _MISSING:
        return True
    payload = _string_object_mapping(getattr(source, 'payload', _MISSING))
    return bool(payload) and key in payload


def _mapping_token_source(source: object, key: str) -> Mapping[str, object]:
    source_mapping = _string_object_mapping(source)
    if source_mapping:
        value = _string_object_mapping(source_mapping.get(key))
        if value:
            return value
        payload = _string_object_mapping(source_mapping.get('payload'))
        if payload:
            nested = _string_object_mapping(payload.get(key))
            if nested:
                return nested
        return {}
    raw_value = getattr(source, key, None)
    value_mapping = _string_object_mapping(raw_value)
    if value_mapping:
        return value_mapping
    payload = _string_object_mapping(getattr(source, 'payload', None))
    if payload:
        nested = _string_object_mapping(payload.get(key))
        if nested:
            return nested
    return {}


def _explicit_transition_capsule_mapping(source: object) -> Mapping[str, object]:
    source_mapping = _string_object_mapping(source)
    if source_mapping:
        capsule = _string_object_mapping(source_mapping.get('transition_capsule'))
        if capsule:
            return capsule
        payload = _string_object_mapping(source_mapping.get('payload'))
        if payload:
            nested = _string_object_mapping(payload.get('transition_capsule'))
            if nested:
                return nested
        return {}
    capsule = _string_object_mapping(getattr(source, 'transition_capsule', _MISSING))
    if capsule:
        return capsule
    payload = _string_object_mapping(getattr(source, 'payload', _MISSING))
    if payload:
        nested = _string_object_mapping(payload.get('transition_capsule'))
        if nested:
            return nested
    return {}


def _mapping_value(mapping: Mapping[str, object], key: str) -> object:
    if key in mapping:
        return mapping.get(key, _MISSING)
    capsule = _string_object_mapping(mapping.get('transition_capsule'))
    if capsule and key in capsule:
        return capsule.get(key, _MISSING)
    payload = _string_object_mapping(mapping.get('payload'))
    if payload:
        if key in payload:
            return payload.get(key, _MISSING)
        payload_capsule = _string_object_mapping(payload.get('transition_capsule'))
        if payload_capsule and key in payload_capsule:
            return payload_capsule.get(key, _MISSING)
    return _MISSING


def _string_object_mapping(value: object) -> Mapping[str, object]:
    """Return a typed string-key mapping view for dynamic nested payloads."""
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _normalize_transition_capsule_field(field: str, value: object) -> object:
    if field in TRANSITION_CAPSULE_LIST_FIELDS:
        return normalize_transition_capsule_tokens(value)
    return str(value or '').strip()


def _string_token(value: object) -> str:
    if value is _MISSING:
        return ''
    return str(value or '').strip()
