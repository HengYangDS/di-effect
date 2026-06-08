"""Deferred design-prep pack projection for autonomy capsules.

Responsibility: normalize deferred post-LTS pack rows into bounded capsule refs.
Usage: import from execution capsule builders that need selected transition pack facts.
Boundary: read-only projection only; no branch, worktree, OpenSpec, or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_tooling.repo.task_branch.design_prep.deferred_packs import (
    DESIGN_PREP_DEFERRED_PACK_REPORT_REF,
)

# ============================================================================
# Public API
# ============================================================================


def build_deferred_pack_capsule_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return the bounded capsule ref for one deferred pack ledger."""
    packs = [_deferred_pack_row_ref(row) for row in _sequence(payload.get('packs'))]
    recommended_pack = _deferred_pack_row_ref(payload.get('recommended_pack'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'report_ref': DESIGN_PREP_DEFERRED_PACK_REPORT_REF,
        'source_report_ref': payload.get('source_report_ref') or '',
        'resolution_policy_ref': payload.get('resolution_policy_ref') or '',
        'entry_count': payload.get('entry_count') or 0,
        'pack_count': payload.get('pack_count') or 0,
        'current_lts_actionable_count': payload.get('current_lts_actionable_count') or 0,
        'current_lts_terminal': bool(payload.get('current_lts_terminal')),
        'deferred_post_lts_count': payload.get('deferred_post_lts_count') or 0,
        'pack_ids': list(_sequence(payload.get('pack_ids'))),
        'recommended_pack_id': payload.get('recommended_pack_id') or '',
        'recommended_transition_candidate_id': (
            payload.get('recommended_transition_candidate_id') or ''
        ),
        'recommended_task_branch': payload.get('recommended_task_branch') or '',
        'recommended_pack': dict(recommended_pack) if recommended_pack.get('pack_id') else {},
        'packs': packs,
        'policy': dict(_mapping(payload.get('policy'))),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _deferred_pack_row_ref(value: object) -> Mapping[str, object]:
    row = _mapping(value)
    return {
        'pack_id': row.get('pack_id') or '',
        'summary': row.get('summary') or '',
        'entry_count': row.get('entry_count') or 0,
        'top_levels': list(_sequence(row.get('top_levels'))),
        'requires': list(_sequence(row.get('requires'))),
        'prerequisite_refs': list(
            _sequence(row.get('prerequisite_refs')) or _sequence(row.get('requires'))
        ),
        'path_preview': list(_sequence(row.get('path_preview'))),
        'omitted_path_count': row.get('omitted_path_count') or 0,
        'transition_rank': row.get('transition_rank') or 0,
        'transition_candidate_id': row.get('transition_candidate_id') or '',
        'activation_stage': row.get('activation_stage') or '',
        'suggested_task_branch': row.get('suggested_task_branch') or '',
        'evidence_refs': list(_sequence(row.get('evidence_refs'))),
        'selected_for_transition': bool(row.get('selected_for_transition')),
        'claims_current_support': bool(row.get('claims_current_support')),
        'current_lts_actionable': bool(row.get('current_lts_actionable')),
        'next_action': row.get('next_action') or '',
    }


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
