"""Post-LTS target topology capsule projection.

Responsibility: bound the data-platform topology boundary for agent continuation payloads.
Usage: imported by the global execution capsule.
Boundary: projection only; no provider execution, target backend execution, Rust runtime, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def post_lts_target_topology_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return a compact execution-capsule ref for the post-LTS topology boundary."""
    runtime_claims = _mapping(payload.get('runtime_claims'))
    role_membranes = _mapping(payload.get('role_membranes'))
    next_action = _mapping(payload.get('next_action'))
    blockers = _sequence(payload.get('blockers'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'scope': payload.get('scope') or 'post-lts-target-topology-boundary',
        'boundary_status': payload.get('boundary_status') or 'unknown',
        'activation_status': payload.get('activation_status') or 'blocked',
        'target_topology_active': bool(payload.get('target_topology_active')),
        'python312_epoch_state': payload.get('python312_epoch_state') or 'unknown',
        'support_claim': payload.get('support_claim') or 'target-contract-only',
        'role_membrane_count': role_membranes.get('count') or 0,
        'all_role_membranes_have_deletion_tests': bool(
            role_membranes.get('all_have_deletion_tests')
        ),
        'blocking_gate_count': payload.get('blocking_gate_count') or len(blockers),
        'blocker_refs': [
            str(_mapping(row).get('gate') or '') for row in blockers if _mapping(row).get('gate')
        ],
        'rust_hot_path_runtime_supported': bool(runtime_claims.get('rust_hot_path_runtime')),
        'provider_execution_supported': bool(runtime_claims.get('provider_execution')),
        'target_backend_execution_supported': bool(runtime_claims.get('target_backend_execution')),
        'evidence_refs': list(_sequence(payload.get('evidence_refs')))[:8],
        'next_action': {
            'kind': next_action.get('kind') or 'close-post-lts-target-topology-prerequisites',
            'summary': next_action.get('summary') or '',
            'blocker_refs': list(_sequence(next_action.get('blocker_refs')))[:8],
            'evidence_refs': list(_sequence(next_action.get('evidence_refs')))[:8],
        },
        'policy': {
            'read_only': True,
            'executes_rust_runtime': False,
            'executes_providers': False,
            'executes_target_backends': False,
        },
    }


def post_lts_target_topology_next_action(
    topology_ref: Mapping[str, object],
) -> Mapping[str, object]:
    """Return the capsule continuation for the post-LTS topology boundary."""
    next_action = _mapping(topology_ref.get('next_action'))
    blocker_refs = list(_sequence(next_action.get('blocker_refs'))) or list(
        _sequence(topology_ref.get('blocker_refs'))
    )
    evidence_refs = list(_sequence(next_action.get('evidence_refs'))) or list(
        _sequence(topology_ref.get('evidence_refs'))
    )
    return {
        'kind': 'close-post-lts-target-topology-prerequisites',
        'summary': next_action.get('summary')
        or 'define post-LTS target topology boundary before provider execution',
        'authority': 'post-lts-target-topology-boundary',
        'autocontinue_allowed': True,
        'requires_human': False,
        'selected_slice_id': '',
        'selected_pack_id': '',
        'transition_candidate_id': '',
        'suggested_task_branch': '',
        'target_topology_boundary_status': topology_ref.get('boundary_status') or 'unknown',
        'target_topology_activation_status': topology_ref.get('activation_status') or 'blocked',
        'blocker_refs': blocker_refs,
        'prerequisite_refs': blocker_refs,
        'evidence_refs': evidence_refs,
        'deferred_post_lts_count': 0,
        'claims_provider_execution': False,
        'claims_target_backend_execution': False,
        'claims_rust_hot_path_runtime': False,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
