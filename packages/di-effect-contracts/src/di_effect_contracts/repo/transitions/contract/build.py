"""Governed transition contract builders.

Responsibility: construct stable governed transition rows and identifiers from normalized inputs.
Usage: import from planning or runtime surfaces that author governed transition rows.
Boundary: construction only; normalization and aggregation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from .normalization import normalize_transition_contract_patch
from .normalization import normalize_transition_contract_tokens

# ============================================================================
# Public API
# ============================================================================


def build_transition_contract(  # noqa: PLR0913
    *,
    id: str = '',  # noqa: A002
    stage: str = '',
    subject_ids: object = None,
    contract_ids: object = None,
    owner_surfaces: object = None,
    principle_ids: object = None,
    proof_set_ids: object = None,
    projection_ids: object = None,
    construction_set_ids: object = None,
    reuse_decision: str = '',
    reuse_decision_source: str = '',
    compaction_required: object = None,
    verbs: object = None,
    inscription_refs: object = None,
) -> Dict[str, object]:
    """Return one compact normalized governed transition contract row."""
    payload = normalize_transition_contract_patch(
        {
            key: value
            for key, value in {
                'id': id,
                'stage': stage,
                'subject_ids': subject_ids,
                'contract_ids': contract_ids,
                'owner_surfaces': owner_surfaces,
                'principle_ids': principle_ids,
                'proof_set_ids': proof_set_ids,
                'projection_ids': projection_ids,
                'construction_set_ids': construction_set_ids,
                'reuse_decision': reuse_decision,
                'reuse_decision_source': reuse_decision_source,
                'compaction_required': compaction_required,
                'verbs': verbs,
                'inscription_refs': inscription_refs,
            }.items()
            if _build_field_present(value)
        }
    )
    if not str(payload.get('id') or '').strip():
        payload['id'] = build_transition_contract_id(
            payload.get('stage'),
            payload.get('subject_ids') or [],
        )
    if 'compaction_required' not in payload and payload.get('reuse_decision') == 'extract':
        payload['compaction_required'] = True
    return payload


def build_transition_contract_id(stage: object, subject_ids: object) -> str:
    """Build a stable transition identifier from one stage and subject id set."""
    stage_token = str(stage or '').strip().lower() or 'unknown'
    ordered_subject_ids = normalize_transition_contract_tokens(subject_ids)
    if not ordered_subject_ids:
        return f'transition.{stage_token}.unresolved'
    return 'transition.{}.{}'.format(stage_token, '__'.join(ordered_subject_ids))


# ============================================================================
# Private Helpers
# ============================================================================


def _build_field_present(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple)):
        return True
    return True
