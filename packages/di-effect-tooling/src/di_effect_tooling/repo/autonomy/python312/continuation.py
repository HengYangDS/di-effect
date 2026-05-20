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


# ============================================================================
# Private Helpers
# ============================================================================


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return value
    return ()
