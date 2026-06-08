"""Python 3.12 epoch capsule projection.

Responsibility: project Python 3.12 readiness payloads into bounded execution-capsule refs.
Usage: called by the autonomy execution capsule summary and next-action selector.
Boundary: read-only payload normalization only.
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


def python312_epoch_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return the bounded Python 3.12 epoch ref used by the execution capsule."""
    target = _mapping(payload.get('target_epoch'))
    epoch_switch = _mapping(payload.get('epoch_switch'))
    root_policy = _mapping(payload.get('root_python_policy'))
    floors = _mapping(payload.get('package_python_floors'))
    design_prep = _mapping(payload.get('design_prep'))
    blockers = _sequence(payload.get('activation_blockers'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'state': target.get('status') or 'unknown',
        'target_epoch': target.get('id') or 'python-312',
        'epoch_switch_status': epoch_switch.get('status') or '',
        'minimum_python': target.get('minimum_python') or '3.12',
        'current_lts_floor': target.get('current_lts_floor') or 'python-312',
        'root_default': root_policy.get('default') or '',
        'root_minimum_python': root_policy.get('min') or '',
        'packages_below_target_count': floors.get('packages_below_target_count') or 0,
        'packages_at_target_count': floors.get('packages_at_target_count') or 0,
        'deferred_post_lts_count': design_prep.get('deferred_post_lts_count') or 0,
        'deferred_pack_count': design_prep.get('deferred_pack_count') or 0,
        'recommended_pack_id': design_prep.get('recommended_pack_id') or '',
        'recommended_transition_candidate_id': (
            design_prep.get('recommended_transition_candidate_id') or ''
        ),
        'recommended_task_branch': design_prep.get('recommended_task_branch') or '',
        'recommended_prerequisite_refs': list(
            _sequence(design_prep.get('recommended_prerequisite_refs'))
        ),
        'recommended_evidence_refs': list(_sequence(design_prep.get('recommended_evidence_refs'))),
        'blocking_gate_count': len(blockers),
        'blocking_gates': [str(_mapping(row).get('gate') or '') for row in blockers],
        'next_action': _mapping(payload.get('next_action')),
        'validation_commands': list(_sequence(payload.get('validation_commands'))),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping(value: object) -> Mapping[str, object]:
    return cast('Mapping[str, object]', value) if isinstance(value, Mapping) else {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return value
    return ()
