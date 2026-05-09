"""Transition capsule field groups.

Responsibility: define stable field-group constants for transition continuity capsules.
Usage: import from transition capsule builders, normalization, and query surfaces.
Boundary: constants only; no normalization, query logic, or IO.
"""

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_CAPSULE_TEXT_FIELDS = (
    'updated',
    'actor_id',
    'branch',
    'subject_kind',
    'subject_id',
    'status',
    'task_branch',
    'execution_id',
    'execution_disposition',
    'checkout_root',
    'checkout_branch',
    'checkout_kind',
    'primary_root',
    'primary_expected_branch',
    'expected_checkout_root',
    'last_step',
    'next_action',
    'rollback_hint',
    'owner_surface',
    'proof_closure',
    'integration_destination',
    'projection_policy',
    'rollback_boundary',
)
TRANSITION_CAPSULE_LIST_FIELDS = (
    'blockers',
    'work_items',
    'in_progress',
    'spec_refs',
    'evidence_refs',
    'recovery_commands',
    'file_manifest',
    'proof_commands',
    'closeout_commands',
)
TRANSITION_CAPSULE_CLOSEOUT_TEXT_FIELDS = (
    'owner_surface',
    'proof_closure',
    'integration_destination',
    'projection_policy',
    'rollback_boundary',
)
TRANSITION_CAPSULE_CLOSEOUT_LIST_FIELDS = (
    'file_manifest',
    'proof_commands',
    'closeout_commands',
)
TRANSITION_CAPSULE_CLOSEOUT_FIELDS = (
    *TRANSITION_CAPSULE_CLOSEOUT_TEXT_FIELDS,
    *TRANSITION_CAPSULE_CLOSEOUT_LIST_FIELDS,
)
TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS = (
    'next_action',
    'spec_refs',
    'recovery_commands',
    *TRANSITION_CAPSULE_CLOSEOUT_FIELDS,
)
TRANSITION_CAPSULE_FIELDS = (
    *TRANSITION_CAPSULE_TEXT_FIELDS,
    *TRANSITION_CAPSULE_LIST_FIELDS,
)
