"""Canonical control-plane presence semantics.

Responsibility: own the semantic projection for agent presence payloads, pulse metadata, and
progress/runtime control-plane facts.
Usage: import from CLI runtime boundaries that read or write presence records.
Boundary: semantic payload shaping only; path discovery and file IO stay in the caller.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_compat.stdlib.datetime import datetime_fromisoformat
from di_effect_core.events.agent import AgentPulse
from di_effect_core.normalize.projection.execution import apply_projection
from di_effect_core.normalize.projection.model import ProjectionField
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.numbers import optional_int_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_tooling.repo.control_plane.checkout import apply_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import checkout_metadata_present
from di_effect_tooling.repo.control_plane.directives import build_agent_directive_ack
from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
    load_activation_control_plane_facts,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_present,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    clear_activation_control_plane_fields,
)
from di_effect_tooling.repo.task_branch.identity import TASK_ID_RE
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_PROGRESS_TEXT_FIELDS = (
    'progress_phase',
    'progress_summary',
    'progress_next_step',
    'last_progress_ts',
)
_PROGRESS_LIST_FIELDS = (
    'progress_blockers',
    'progress_owned_paths',
    'progress_evidence_refs',
)
PRESENCE_KIND_FILE = 'file'
PRESENCE_KIND_PULSE = 'pulse'
_TEXT_TOKENS = partial(text_tokens, split_commas=True)

# ============================================================================
# Public API
# ============================================================================


def build_presence_control_plane_env_payload(
    root: object,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Return canonical control-plane facts bound from the current environment."""
    checkout_root = _resolve_checkout_root(root)
    payload: Dict[str, object] = {}
    apply_projection(
        payload,
        {
            'changed_scope_authority': control_plane_authority.canonical_changed_scope_authority(
                env=env
            )
        },
        _PRESENCE_ENV_TEXT_FIELDS,
        omit_empty=True,
    )
    _apply_optional_manifest_path(
        payload,
        'governance_facts_manifest',
        control_plane_env.governance_facts_manifest_value(env=env),
        checkout_root=checkout_root,
    )
    _apply_optional_manifest_path(
        payload,
        'active_skill_manifest',
        control_plane_env.active_skill_manifest_value(env=env),
        checkout_root=checkout_root,
    )
    payload.update(load_activation_control_plane_facts(checkout_root, env=env))
    normalize_presence_projection(payload)
    return payload


def build_agent_presence_payload(
    agent_id: str,
    *,
    runtime: Mapping[str, object],
    existing: Mapping[str, object],
    updates: Mapping[str, object],
) -> Dict[str, object]:
    """Return the canonical file-backed presence payload for one agent."""
    existing_mapping = dict(existing or {})
    updates_mapping = dict(updates or {})
    payload: Dict[str, object] = {
        'agent_id': text_token(agent_id),
    }
    payload.update(mapping_or_empty(runtime))
    _apply_update_projection_fields(
        payload,
        existing_mapping,
        updates_mapping,
        _PRESENCE_LIST_UPDATE_FIELDS,
        preserve_existing=_existing_list_present,
    )
    _apply_update_projection_fields(
        payload,
        existing_mapping,
        updates_mapping,
        _PRESENCE_TEXT_UPDATE_FIELDS,
        preserve_existing=_existing_value_present,
    )
    _apply_presence_progress_revision(payload, existing_mapping)
    normalize_presence_projection(payload)
    return payload


def build_agent_presence_runtime_payload(
    *,
    ts: object,
    pid: object,
    host: object,
    directive: Mapping[str, object],
    checkout_metadata: Mapping[str, object],
    control_plane_facts: Mapping[str, object],
    provider: object = None,
    model: object = None,
    capabilities: object = None,
) -> Dict[str, object]:
    """Return the canonical runtime envelope shared by file-backed presence payloads."""
    payload: Dict[str, object] = {
        'ts': text_token(ts),
        'pid': int_token(pid),
    }
    apply_projection(
        payload,
        {'host': host},
        _PRESENCE_HOST_TEXT_FIELDS,
        omit_empty=True,
    )
    payload.update(build_agent_directive_ack(mapping_or_empty(directive)))
    apply_checkout_metadata(
        payload, canonical_checkout_metadata(mapping_or_empty(checkout_metadata))
    )
    payload.update(mapping_or_empty(control_plane_facts))
    apply_projection(
        payload,
        {
            'provider': provider,
            'model': model,
            'capabilities': capabilities,
        },
        _PRESENCE_RUNTIME_AGENT_TEXT_FIELDS,
        omit_empty=True,
    )
    normalize_presence_projection(payload)
    return payload


def project_file_presence_payload(
    data: Mapping[str, object],
    *,
    path: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> Dict[str, object]:
    """Return the canonical runtime projection for one file-backed presence record."""
    payload = dict(data or {})
    payload['agent_id'] = text_token(payload.get('agent_id') or _path_stem(path) or 'unknown')
    payload['age_seconds'] = _age_seconds(payload.get('ts'), now=now)
    if path is not None:
        payload['path'] = path
    payload['kind'] = PRESENCE_KIND_FILE
    normalize_presence_projection(payload)
    apply_presence_progress_metadata(payload, now=now)
    return payload


def build_pulse_presence_payload(
    pulse: AgentPulse,
    *,
    now: Optional[datetime] = None,
) -> Dict[str, object]:
    """Return the canonical runtime projection for one standardized pulse."""
    effective_now = now or utc_datetime()
    metadata = mapping_or_empty(pulse.metadata)
    payload: Dict[str, object] = {
        'agent_id': str(pulse.agent_id or '').strip(),
        'ts': datetime.fromtimestamp(int(pulse.timestamp), tz=timezone.utc).isoformat(),
        'pid': int(pulse.pid),
        'stage': str(pulse.stage or '').strip(),
        'subject_ids': list(pulse.subject_ids or []),
        'age_seconds': max(0, int(effective_now.timestamp() - int(pulse.timestamp))),
        'kind': PRESENCE_KIND_PULSE,
        'metadata': metadata,
    }
    payload.update(
        _build_pulse_presence_projection(
            metadata,
            fallback_subject_ids=pulse.subject_ids,
        )
    )
    apply_presence_progress_metadata(payload, now=effective_now)
    return payload


def normalize_presence_projection(payload: MutableMapping[str, object]) -> None:
    """Canonicalize public control-plane presence projection fields."""
    if checkout_metadata_present(payload):
        apply_checkout_metadata(payload, canonical_checkout_metadata(payload))
    authority = control_plane_authority.canonical_changed_scope_authority(
        authority=payload.get('changed_scope_authority'),
        governance_facts_manifest=payload.get('governance_facts_manifest'),
    )
    if authority:
        payload['changed_scope_authority'] = authority
    else:
        payload.pop('changed_scope_authority', None)
    _normalize_activation_projection(payload)
    control_plane_authority.clear_noncanonical_changed_manifest_fields(payload)


def apply_presence_progress_metadata(
    payload: MutableMapping[str, object],
    *,
    now: Optional[datetime],
) -> None:
    """Apply derived progress age metadata to one mutable presence payload."""
    _normalize_presence_progress(payload)
    last_progress_ts = text_token(payload.get('last_progress_ts'))
    if not last_progress_ts or now is None:
        payload.pop('progress_age_seconds', None)
        return
    parsed = _parse_timestamp(last_progress_ts)
    if parsed is None:
        payload.pop('progress_age_seconds', None)
        return
    payload['progress_age_seconds'] = max(0, int((now - parsed).total_seconds()))


# ============================================================================
# Private Helpers
# ============================================================================


def _build_pulse_presence_projection(
    metadata: Mapping[str, object],
    *,
    fallback_subject_ids: object,
) -> Dict[str, object]:
    raw_metadata = mapping_or_empty(metadata)
    payload: Dict[str, object] = {}
    checkout_source = raw_metadata.get('checkout')
    checkout_metadata = mapping_or_empty(checkout_source) or raw_metadata
    if checkout_metadata_present(checkout_metadata):
        apply_checkout_metadata(payload, canonical_checkout_metadata(checkout_metadata))
    apply_projection(payload, raw_metadata, _PULSE_LIST_FIELDS, omit_empty=True)
    if not text_tokens(payload.get('active_subject_ids')):
        active_subject_ids = _TEXT_TOKENS(fallback_subject_ids or raw_metadata.get('subject_ids'))
        if active_subject_ids:
            payload['active_subject_ids'] = active_subject_ids
    apply_projection(payload, raw_metadata, _PULSE_TEXT_FIELDS, omit_empty=True)
    apply_projection(payload, raw_metadata, _PULSE_PROGRESS_LIST_FIELDS, omit_empty=True)
    progress_revision = optional_int_token(raw_metadata.get('progress_revision'))
    if progress_revision is not None and progress_revision > 0:
        payload['progress_revision'] = progress_revision
    apply_projection(payload, raw_metadata, _PULSE_RUNTIME_TEXT_FIELDS, omit_empty=True)
    _apply_activation_control_plane_projection(payload, raw_metadata)
    apply_projection(payload, raw_metadata, _PULSE_DIRECTIVE_FIELDS, omit_empty=True)
    normalize_presence_projection(payload)
    return payload


def _apply_update_projection_fields(
    payload: Dict[str, object],
    existing: Mapping[str, object],
    updates: Mapping[str, object],
    fields: Sequence[ProjectionField],
    *,
    preserve_existing: Callable[[object], bool],
) -> None:
    for field in fields:
        if field.key in updates:
            apply_projection(payload, updates, (field,), omit_empty=True)
            continue
        if preserve_existing(existing.get(field.key)):
            apply_projection(payload, existing, (field,), omit_empty=True)


def _apply_optional_manifest_path(
    payload: Dict[str, object],
    key: str,
    value: object,
    *,
    checkout_root: Path,
) -> None:
    token = text_token(value)
    if not token:
        return
    candidate = Path(token)
    resolved = candidate if candidate.is_absolute() else (checkout_root / candidate)
    payload[key] = path_token(resolved, resolve=True)


def _apply_presence_progress_revision(
    payload: MutableMapping[str, object],
    existing: Mapping[str, object],
) -> None:
    _normalize_presence_progress(payload)
    current_progress = _progress_projection(payload)
    existing_progress = _progress_projection(existing)
    if not current_progress:
        payload.pop('progress_revision', None)
        payload.pop('last_progress_ts', None)
        return
    existing_revision = optional_int_token(existing.get('progress_revision'))
    existing_last_progress_ts = text_token(existing.get('last_progress_ts'))
    if current_progress == existing_progress:
        payload['progress_revision'] = (
            existing_revision if existing_revision and existing_revision > 0 else 1
        )
        payload['last_progress_ts'] = existing_last_progress_ts or text_token(payload.get('ts'))
        return
    baseline_revision = existing_revision if existing_revision and existing_progress else 0
    payload['progress_revision'] = baseline_revision + 1
    payload['last_progress_ts'] = text_token(payload.get('ts'))


def _normalize_presence_progress(payload: MutableMapping[str, object]) -> None:
    for key in _PROGRESS_TEXT_FIELDS:
        token = text_token(payload.get(key))
        if token:
            payload[key] = token
        else:
            payload.pop(key, None)
    for key in _PROGRESS_LIST_FIELDS:
        values = _TEXT_TOKENS(payload.get(key))
        if values:
            payload[key] = values
        else:
            payload.pop(key, None)
    revision = optional_int_token(payload.get('progress_revision'))
    if revision is not None and revision > 0:
        payload['progress_revision'] = revision
    else:
        payload.pop('progress_revision', None)


def _progress_projection(source: Mapping[str, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    for key in _PROGRESS_TEXT_FIELDS[:-1]:
        token = text_token(source.get(key))
        if token:
            payload[key] = token
    for key in _PROGRESS_LIST_FIELDS:
        values = _TEXT_TOKENS(source.get(key))
        if values:
            payload[key] = values
    return payload


def _normalize_activation_projection(payload: MutableMapping[str, object]) -> None:
    if activation_control_plane_present(payload):
        payload.update(
            activation_control_plane_fields(
                payload,
                activation_source=payload.get('activation_source'),
            )
        )
        return
    clear_activation_control_plane_fields(payload)


def _apply_activation_control_plane_projection(
    payload: MutableMapping[str, object],
    source: Mapping[str, object],
) -> None:
    if not activation_control_plane_present(source):
        return
    payload.update(
        activation_control_plane_fields(
            source,
            activation_source=source.get('activation_source'),
        )
    )


def _resolve_checkout_root(root: object) -> Path:
    candidate = Path(str(root)).expanduser() if root is not None else Path.cwd()
    try:
        return candidate.resolve()
    except OSError:
        return candidate.absolute()


def _age_seconds(value: object, *, now: Optional[datetime]) -> Optional[int]:
    parsed = _parse_timestamp(text_token(value))
    if parsed is None:
        return None
    effective_now = now or utc_datetime()
    return max(0, int((effective_now - parsed).total_seconds()))


def _parse_timestamp(value: str) -> Optional[datetime]:
    token = text_token(value)
    if not token:
        return None
    if token.endswith('Z'):
        token = token[:-1] + '+00:00'
    try:
        return datetime_fromisoformat(token)
    except ValueError:
        return None


def _normalize_task_ids(value: object) -> List[str]:
    normalized: List[str] = []
    for token in text_tokens(value, split_commas=True):
        if not TASK_ID_RE.match(token):
            continue
        normalized.append(token)
    return normalized


def _normalize_context_refs(value: object) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for token in text_tokens(value, split_commas=True):
        item = token.replace('\\', '/')
        if not item or item in seen:
            continue
        seen.add(item)
        normalized.append(item)
    return normalized


def _path_stem(path: Optional[Path]) -> str:
    if path is None:
        return ''
    return text_token(path.stem)


def _existing_list_present(value: object) -> bool:
    return isinstance(value, list) and bool(value)


def _existing_value_present(value: object) -> bool:
    return bool(text_token(value))


# ============================================================================
# Module State
# ============================================================================

_PRESENCE_ENV_TEXT_FIELDS = (projection_field('changed_scope_authority', normalizer=text_token),)
_PRESENCE_HOST_TEXT_FIELDS = (projection_field('host', normalizer=text_token),)
_PRESENCE_RUNTIME_AGENT_TEXT_FIELDS = projection_fields(
    ('provider', 'model', 'capabilities'),
    normalizer=text_token,
)
_PRESENCE_LIST_UPDATE_FIELDS = (
    projection_field('active_task_ids', normalizer=_normalize_task_ids),
    projection_field('coordination_task_ids', normalizer=_normalize_task_ids),
    projection_field('active_subject_ids', normalizer=_TEXT_TOKENS),
    projection_field('active_context_refs', normalizer=_normalize_context_refs),
    projection_field('coordination_subject_ids', normalizer=_TEXT_TOKENS),
    projection_field('coordination_context_refs', normalizer=_normalize_context_refs),
    projection_field('progress_blockers', normalizer=_TEXT_TOKENS),
    projection_field('progress_owned_paths', normalizer=_TEXT_TOKENS),
    projection_field('progress_evidence_refs', normalizer=_TEXT_TOKENS),
)
_PRESENCE_TEXT_UPDATE_FIELDS = projection_fields(
    (
        'observed_event_id',
        'observed_ts',
        'progress_phase',
        'progress_summary',
        'progress_next_step',
    ),
    normalizer=text_token,
)
_PULSE_LIST_FIELDS = (
    projection_field('active_task_ids', normalizer=_normalize_task_ids),
    projection_field('coordination_task_ids', normalizer=_normalize_task_ids),
    projection_field('active_context_refs', normalizer=_normalize_context_refs),
    projection_field('coordination_context_refs', normalizer=_normalize_context_refs),
    projection_field('active_subject_ids', normalizer=_TEXT_TOKENS),
    projection_field('coordination_subject_ids', normalizer=_TEXT_TOKENS),
)
_PULSE_TEXT_FIELDS = projection_fields(
    (
        'observed_event_id',
        'observed_ts',
        'progress_phase',
        'progress_summary',
        'progress_next_step',
    ),
    normalizer=text_token,
)
_PULSE_PROGRESS_LIST_FIELDS = projection_fields(
    _PROGRESS_LIST_FIELDS,
    normalizer=_TEXT_TOKENS,
)
_PULSE_RUNTIME_TEXT_FIELDS = projection_fields(
    (
        'last_progress_ts',
        'provider',
        'model',
        'capabilities',
        'host',
        'changed_scope_authority',
        'governance_facts_manifest',
        'active_skill_manifest',
    ),
    normalizer=text_token,
)
_PULSE_DIRECTIVE_FIELDS = (
    projection_field('directive_revision', normalizer=optional_int_token),
    projection_field('directive_id', normalizer=text_token),
)
