"""Chronicle runtime transition normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_contracts.repo.chronicle_rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle_rows import chronicle_is_event
from di_effect_contracts.repo.transition_capsule import handoff_locator_fields_present
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff
<<<<<<< HEAD
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CAPSULE_FIELD_SET
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CONTINUITY_TRIGGER_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_LOADED_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_PRESERVE_EMPTY_FIELDS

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
    event_type_token = str(row.get('event_type') or payload_dict.get('type') or '').strip()
    if not event_type_token:
        return None

    normalized = _build_loaded_transition_base(row, payload_dict, event_type_token)
    _merge_loaded_transition_actor(normalized, row, payload_dict)
    _merge_loaded_transition_fields(normalized, row, payload_dict)
    _merge_loaded_transition_capsule(normalized, row, payload_dict)
    normalized['payload'] = payload_dict
    return normalized


# ============================================================================
# Shared Transition Helpers
# ============================================================================


def _loaded_transition_payload(row: Dict[str, Any]) -> Dict[str, Any]:
    """Return normalized payload mapping for one transition chronicle row."""
    payload = row.get('payload')
    if not isinstance(payload, dict):
        return {}
    normalized = dict(payload)
    handoff_json_ref = resolve_handoff_json_ref_fields(normalized)
    if handoff_json_ref or handoff_locator_fields_present(normalized):
        normalized['handoff_json_ref'] = handoff_json_ref
    normalized.pop('handoff_ref', None)
    normalized.pop('handoff_next_action', None)
    normalized.pop('handoff_updated', None)
    return normalized


def _build_loaded_transition_base(
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
    event_type_token: str,
) -> Dict[str, Any]:
    """Build the normalized base payload for one transition chronicle row."""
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
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge actor fields from one transition chronicle row."""
    actor = row.get('actor')
    if isinstance(actor, dict):
        normalized['actor'] = dict(actor)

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
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge selected business fields from one transition chronicle row."""
    for field in _TRANSITION_LOADED_FIELDS:
        value = _transition_event_field(row, payload_dict, field)
        if value in (None, {}):
            continue
        if value in ('', []) and field not in _TRANSITION_PRESERVE_EMPTY_FIELDS:
            continue
        if value in ('', []) and field not in row and field not in payload_dict:
            continue
        normalized[field] = value


def _merge_loaded_transition_capsule(
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge one canonical transition capsule into a normalized transition event."""
    if not _loaded_transition_has_capsule(row, payload_dict, normalized):
        return
    normalized['transition_capsule'] = resolve_transition_capsule_snapshot(
        {
            **row,
            **payload_dict,
            **normalized,
        }
    )


def _transition_event_field(
    event: Dict[str, object],
    payload: Dict[str, Any],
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
    if field not in _TRANSITION_CAPSULE_FIELD_SET:
        return value
    for mapping in (event, payload):
        capsule = mapping.get('transition_capsule')
        if not isinstance(capsule, dict):
            continue
        nested = capsule.get(field)
        if nested not in (None, '', [], {}):
            return nested
    return value


def _loaded_transition_has_capsule(
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
    normalized: Dict[str, Any],
) -> bool:
    """Return whether one loaded transition row carries continuity capsule semantics."""
    for mapping in (normalized, payload_dict, row):
        if isinstance(mapping.get('transition_capsule'), dict) and mapping.get('transition_capsule'):
||||||| cdf0a5b61
=======

from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CAPSULE_FIELD_SET
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_CONTINUITY_TRIGGER_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_LOADED_FIELDS
from di_effect_tooling.repo._chronicle_runtime_shared import _TRANSITION_PRESERVE_EMPTY_FIELDS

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
    event_type_token = str(row.get('event_type') or payload_dict.get('type') or '').strip()
    if not event_type_token:
        return None

    normalized = _build_loaded_transition_base(row, payload_dict, event_type_token)
    _merge_loaded_transition_actor(normalized, row, payload_dict)
    _merge_loaded_transition_fields(normalized, row, payload_dict)
    _merge_loaded_transition_capsule(normalized, row, payload_dict)
    normalized['payload'] = payload_dict
    return normalized


# ============================================================================
# Shared Transition Helpers
# ============================================================================


def _loaded_transition_payload(row: Dict[str, Any]) -> Dict[str, Any]:
    """Return normalized payload mapping for one transition chronicle row."""
    payload = row.get('payload')
    if not isinstance(payload, dict):
        return {}
    normalized = dict(payload)
    handoff_json_ref = resolve_handoff_json_ref_fields(normalized)
    if handoff_json_ref or handoff_locator_fields_present(normalized):
        normalized['handoff_json_ref'] = handoff_json_ref
    normalized.pop('handoff_ref', None)
    normalized.pop('handoff_next_action', None)
    normalized.pop('handoff_updated', None)
    return normalized


def _build_loaded_transition_base(
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
    event_type_token: str,
) -> Dict[str, Any]:
    """Build the normalized base payload for one transition chronicle row."""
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
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge actor fields from one transition chronicle row."""
    actor = row.get('actor')
    if isinstance(actor, dict):
        normalized['actor'] = dict(actor)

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
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge selected business fields from one transition chronicle row."""
    for field in _TRANSITION_LOADED_FIELDS:
        value = _transition_event_field(row, payload_dict, field)
        if value in (None, {}):
            continue
        if value in ('', []) and field not in _TRANSITION_PRESERVE_EMPTY_FIELDS:
            continue
        if value in ('', []) and field not in row and field not in payload_dict:
            continue
        normalized[field] = value


def _merge_loaded_transition_capsule(
    normalized: Dict[str, Any],
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
) -> None:
    """Merge one canonical transition capsule into a normalized transition event."""
    if not _loaded_transition_has_capsule(row, payload_dict, normalized):
        return
    normalized['transition_capsule'] = resolve_transition_capsule_snapshot(
        {
            **row,
            **payload_dict,
            **normalized,
        }
    )


def _transition_event_field(
    event: Dict[str, object],
    payload: Dict[str, Any],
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
    if field not in _TRANSITION_CAPSULE_FIELD_SET:
        return value
    for mapping in (event, payload):
        capsule = mapping.get('transition_capsule')
        if not isinstance(capsule, dict):
            continue
        nested = capsule.get(field)
        if nested not in (None, '', [], {}):
            return nested
    return value


def _loaded_transition_has_capsule(
    row: Dict[str, Any],
    payload_dict: Dict[str, Any],
    normalized: Dict[str, Any],
) -> bool:
    """Return whether one loaded transition row carries continuity capsule semantics."""
    for mapping in (normalized, payload_dict, row):
        if isinstance(mapping.get('transition_capsule'), dict) and mapping.get(
            'transition_capsule'
        ):
>>>>>>> dev
            return True
    if transition_capsule_has_handoff({**row, **payload_dict, **normalized}):
        return True
    return any(
        (
            mapping.get(field) not in (None, '', [], {})
            for field in _TRANSITION_CONTINUITY_TRIGGER_FIELDS
            for mapping in (normalized, payload_dict, row)
        )
    )


def _resolved_transition_agent_id(event: Dict[str, Any], payload: Dict[str, Any]) -> str:
    """Resolve the agent id from transition or payload fields."""
    agent = str(event.get('agent') or payload.get('agent') or '').strip()
    if agent:
        return agent
    actor = event.get('actor')
    if not isinstance(actor, dict):
        actor = payload.get('actor')
        if not isinstance(actor, dict):
            return ''
    return str(actor.get('id') or '').strip()


def _extract_transition_inscription_refs(
    event: Dict[str, object],
    payload: Dict[str, Any],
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
