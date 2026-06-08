"""Python 3.12 epoch continuation selection.

Responsibility: build bounded continuation actions after the Python 3.12 epoch is active.
Usage: called by the global execution capsule when design-prep terminal queues are empty.
Boundary: read-only action projection only; no branch, worktree, provider, or proof mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_tooling.repo.autonomy.deferred_pack_selection import build_deferred_pack_capsule_ref
from di_effect_tooling.repo.autonomy.post_lts.target_topology import (
    post_lts_target_topology_next_action,
)
from di_effect_tooling.repo.autonomy.post_lts.target_topology import post_lts_target_topology_ref

# ============================================================================
# Public API
# ============================================================================


def active_epoch_continuation_action(python312_ref: Mapping[str, object]) -> Mapping[str, object]:
    """Return the continuation after the Python 3.12 epoch switch is complete."""
    return {
        'kind': 'open-post-lts-target-topology',
        'summary': (
            'Python 3.12 epoch is active; open governed post-LTS target topology '
            'and Rust boundary work before provider execution'
        ),
        'authority': 'python312-epoch-readiness',
        'autocontinue_allowed': True,
        'requires_human': False,
        'selected_slice_id': '',
        'selected_pack_id': '',
        'transition_candidate_id': '',
        'suggested_task_branch': '',
        'prerequisite_refs': [
            'openspec/specs/kernel/spec.md',
            'openspec/specs/data-platform/spec.md',
            'openspec/specs/runtime-readiness/spec.md',
        ],
        'evidence_refs': list(_sequence(python312_ref.get('recommended_evidence_refs')))
        or [
            'var/artifacts/coordination/design_prep_deferred_packs.json',
            'var/artifacts/coordination/design_prep_terminal_slices.json',
        ],
        'deferred_post_lts_count': 0,
        'claims_provider_execution': False,
        'claims_rust_hot_path_runtime': False,
    }


def terminal_design_prep_next_action(
    *,
    design_prep_ref: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
    python312_ref: Mapping[str, object],
    post_lts_target_topology: Mapping[str, object],
) -> Mapping[str, object]:
    """Return the continuation after current-LTS design-prep queues close."""
    deferred_count = _int_token(design_prep_ref.get('deferred_post_lts_count'))
    deferred_ref = build_deferred_pack_capsule_ref(design_prep_deferred_packs)
    recommended_pack = _mapping(deferred_ref.get('recommended_pack'))
    selected_pack_id = str(recommended_pack.get('pack_id') or '').strip()
    transition_candidate_id = str(recommended_pack.get('transition_candidate_id') or '').strip()
    suggested_task_branch = str(recommended_pack.get('suggested_task_branch') or '').strip()
    if python312_ref.get('state') == 'active' and deferred_count == 0 and not selected_pack_id:
        target_topology_ref = post_lts_target_topology_ref(post_lts_target_topology)
        if target_topology_ref.get('activation_status') == 'blocked':
            return post_lts_target_topology_next_action(target_topology_ref)
        return active_epoch_continuation_action(python312_ref)
    if deferred_count == 0 and not selected_pack_id:
        return {
            'kind': 'switch-python312-epoch',
            'summary': (
                'current-LTS design-prep queue closed with no deferred post-LTS entries; '
                'run the governed Python 3.12 epoch switch'
            ),
            'authority': 'python312-epoch-readiness',
            'autocontinue_allowed': True,
            'requires_human': False,
            'selected_slice_id': '',
            'selected_pack_id': '',
            'transition_candidate_id': '',
            'suggested_task_branch': '',
            'prerequisite_refs': [],
            'evidence_refs': [],
            'deferred_post_lts_count': 0,
        }
    return {
        'kind': 'open-python312-epoch-transition',
        'summary': (
            'current-LTS design-prep queue closed; open Python 3.12 epoch transition '
            'pack {} for {} deferred post-LTS entries'.format(
                selected_pack_id or 'from deferred ledger',
                deferred_count,
            )
        ),
        'authority': 'python312-epoch-readiness',
        'autocontinue_allowed': True,
        'requires_human': False,
        'selected_slice_id': '',
        'selected_pack_id': selected_pack_id,
        'transition_candidate_id': transition_candidate_id,
        'suggested_task_branch': suggested_task_branch,
        'prerequisite_refs': list(_sequence(recommended_pack.get('prerequisite_refs'))),
        'evidence_refs': list(_sequence(recommended_pack.get('evidence_refs'))),
        'deferred_post_lts_count': deferred_count,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value or '').strip()
    if not text:
        return 0
    try:
        return int(text)
    except ValueError:
        return 0
