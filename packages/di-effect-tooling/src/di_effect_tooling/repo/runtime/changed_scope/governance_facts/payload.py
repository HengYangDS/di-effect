"""Governance-facts payload construction and projection."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.repo.control_plane.directives import (
    normalize_command_plane_directive_payload,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_governance_summary_fields,
)

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_FACTS_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def build_governance_facts_payload(
    *,
    paths: Sequence[object],
    activation_payload: Optional[Mapping[str, object]] = None,
    directive_payload: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build one normalized governance-facts payload."""
    return _build_governance_facts_payload(
        normalize_paths(paths),
        _normalize_string_key_mapping(activation_payload),
        _normalize_directive_payload(directive_payload),
    )


def governance_facts_match_paths(payload: Mapping[str, object], paths: Sequence[object]) -> bool:
    """Return whether one governance-facts payload exactly matches one path scope."""
    return governance_fact_paths(payload) == normalize_paths(paths)


def governance_fact_paths(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return normalized changed paths from one governance-facts payload."""
    raw_paths = payload.get('paths')
    if not isinstance(raw_paths, list):
        return ()
    return normalize_paths(raw_paths)


def governance_activation_payload(payload: Mapping[str, object]) -> Optional[Dict[str, object]]:
    """Return normalized activation payload from one governance-facts payload."""
    raw_activation = payload.get('activation')
    if not isinstance(raw_activation, Mapping):
        return None
    return _normalize_string_key_mapping(raw_activation)


def governance_directive_payload(payload: Mapping[str, object]) -> Dict[str, object]:
    """Return normalized active-directive payload from one governance-facts payload."""
    raw_directive = payload.get('directive')
    if not isinstance(raw_directive, Mapping):
        return {}
    return _normalize_directive_payload(raw_directive)


def governance_facts_control_plane_fields(
    payload: Mapping[str, object],
    *,
    governance_facts_source: object = None,
    activation_source: object = None,
    directive_source: object = None,
) -> Dict[str, object]:
    """Project one governance-facts payload into canonical control-plane summary fields."""
    fields: Dict[str, object] = {
        'schema_version': normalize_int(payload.get('schema_version')),
        'paths': list(governance_fact_paths(payload)),
    }
    governance_source_token = str(
        payload.get('governance_facts_source')
        if governance_facts_source is None
        else governance_facts_source
    ).strip()
    if governance_source_token:
        fields['governance_facts_source'] = governance_source_token
    directive = governance_directive_payload(payload)
    directive_id = str(directive.get('directive_id') or '').strip()
    if directive_id:
        fields['directive_id'] = directive_id
        fields['directive_revision'] = normalize_int(directive.get('revision'))
    directive_source_token = str(
        payload.get('directive_source') if directive_source is None else directive_source
    ).strip()
    if directive_source_token:
        fields['directive_source'] = directive_source_token
    activation = governance_activation_payload(payload)
    if activation is not None:
        fields.update(
            activation_control_plane_fields(
                activation,
                activation_source=activation_source,
            )
        )
    return fields


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_governance_facts_payload(raw_payload: Mapping[str, object]) -> Dict[str, object]:
    schema_version = raw_payload.get('schema_version')
    if schema_version != GOVERNANCE_FACTS_SCHEMA_VERSION:
        raise ValueError('unsupported governance facts schema version')
    return _build_governance_facts_payload(
        normalize_paths(_path_values(raw_payload.get('paths'))),
        _normalize_string_key_mapping(raw_payload.get('activation')),
        _normalize_directive_payload(raw_payload.get('directive')),
    )


def _normalize_string_key_mapping(raw_payload: object) -> Dict[str, object]:
    if not isinstance(raw_payload, Mapping):
        return {}
    normalized: Dict[str, object] = {}
    for key, value in raw_payload.items():
        if isinstance(key, str):
            normalized[key] = value
    return normalized


def _normalize_directive_payload(raw_payload: object) -> Dict[str, object]:
    normalized = _normalize_string_key_mapping(raw_payload)
    if not normalized:
        return {}
    return normalize_command_plane_directive_payload(normalized)


def _path_values(raw_paths: object) -> Sequence[object]:
    if isinstance(raw_paths, (list, tuple)):
        return raw_paths
    return ()


def _build_governance_facts_payload(
    normalized_paths: Tuple[str, ...],
    normalized_activation: Dict[str, object],
    normalized_directive: Dict[str, object],
) -> Dict[str, object]:
    activation_fields = activation_governance_summary_fields(normalized_activation)
    activation_obligations = activation_fields['activation_obligations']
    activation = dict(normalized_activation)
    activation['obligations'] = activation_obligations
    summary: Dict[str, object] = {'path_count': len(normalized_paths)}
    summary.update(
        {
            key: value
            for key, value in activation_fields.items()
            if key not in {'active_skill_names', 'activation_obligations'}
        }
    )
    directive = dict(normalized_directive)
    if directive:
        summary['directive_id'] = str(directive.get('directive_id') or '').strip()
        summary['directive_revision'] = normalize_int(directive.get('revision'))
    payload: Dict[str, object] = {
        'schema_version': GOVERNANCE_FACTS_SCHEMA_VERSION,
        'paths': list(normalized_paths),
        'activation': activation,
        'activation_obligations': activation_obligations,
        'active_skill_names': activation_fields['active_skill_names'],
        'summary': summary,
    }
    if directive:
        payload['directive'] = directive
    return payload
