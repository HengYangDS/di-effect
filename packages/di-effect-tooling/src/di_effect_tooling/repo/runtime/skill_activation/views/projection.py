"""Skill-activation projection helpers.

Responsibility: project activation payloads into canonical downstream summary facts.
Usage: import from governance-facts, plan enrichment, or operator-facing reporting.
Boundary: read-only payload projection only; contract loading and manifest I/O stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import MutableMapping
from typing import Tuple

from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.skill_activation.policy.obligations import (
    collect_activation_obligations,
)
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_ACTIVATION_CONTROL_PLANE_FIELDS = (
    'active_skill_names',
    'activation_obligations',
    'activation_skill_count',
    'activation_unmatched_path_count',
    'activation_pre_read_count',
    'activation_during_rule_count',
    'activation_post_check_count',
    'activation_broadcast_target_count',
    'activation_closure_artifact_count',
    'activation_source',
)

# ============================================================================
# Public API
# ============================================================================


def activation_skill_names(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return ordered active skill names from one activation payload."""
    skills = mapping_sequence(payload.get('skills'))
    if not skills:
        return tuple(text_tokens(payload.get('active_skill_names')))
    names: List[str] = []
    for raw_skill in skills:
        token = text_token(raw_skill.get('name'))
        if token:
            names.append(token)
    return tuple(names)


def activation_skill_obligations(payload: Mapping[str, object]) -> Dict[str, List[str]]:
    """Return ordered unique activation obligations from one payload."""
    return collect_activation_obligations(payload)


def activation_governance_summary_fields(payload: Mapping[str, object]) -> Dict[str, object]:
    """Project one activation payload into canonical governance-facing summary fields."""
    activation_summary = mapping_or_empty(payload.get('summary'))
    skill_names = activation_skill_names(payload)
    obligations = activation_skill_obligations(payload)
    return {
        'active_skill_names': list(skill_names),
        'activation_obligations': obligations,
        'activation_skill_count': max(
            int_value(activation_summary.get('skill_count'), default=0),
            len(skill_names),
        ),
        'activation_unmatched_path_count': int_value(
            activation_summary.get('unmatched_path_count'),
            default=0,
        ),
        'activation_pre_read_count': len(obligations['pre_reads']),
        'activation_during_rule_count': len(obligations['during_rules']),
        'activation_post_check_count': len(obligations['post_checks']),
        'activation_broadcast_target_count': len(obligations['broadcast_targets']),
        'activation_closure_artifact_count': len(obligations['closure_artifacts']),
    }


def activation_control_plane_fields(
    payload: Mapping[str, object],
    *,
    activation_source: object = None,
) -> Dict[str, object]:
    """Project one activation payload into canonical control-plane summary fields."""
    fields = activation_governance_summary_fields(payload)
    raw_source = (
        payload.get('activation_source') if activation_source is None else activation_source
    )
    source_token = text_token(raw_source)
    if source_token:
        fields['activation_source'] = source_token
    return fields


def activation_control_plane_present(payload: Mapping[str, object]) -> bool:
    """Return whether one payload carries any activation facts worth projecting."""
    if activation_skill_names(payload):
        return True
    obligations = activation_skill_obligations(payload)
    if any(values for values in obligations.values()):
        return True
    return bool(text_token(payload.get('activation_source')))


def clear_activation_control_plane_fields(payload: MutableMapping[str, object]) -> None:
    """Drop activation control-plane projection residue from one mutable payload."""
    for key in _ACTIVATION_CONTROL_PLANE_FIELDS:
        payload.pop(key, None)
