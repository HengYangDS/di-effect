"""Transition capsule builders.

Responsibility: construct stable transition continuity capsules from canonical builder inputs.
Usage: import from task handoff and rollout checkpoint writers that author capsule payloads.
Boundary: construction only; field groups, normalization, and queries live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from .normalization import normalize_transition_capsule_snapshot

# ============================================================================
# Public API
# ============================================================================


def build_transition_capsule(  # noqa: PLR0913
    *,
    updated: str = '',
    actor_id: str = '',
    branch: str = '',
    subject_kind: str = '',
    subject_id: str = '',
    status: str = '',
    task_branch: str = '',
    execution_id: str = '',
    execution_disposition: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    last_step: str = '',
    next_action: str = '',
    rollback_hint: str = '',
    owner_surface: str = '',
    proof_closure: str = '',
    integration_destination: str = '',
    projection_policy: str = '',
    rollback_boundary: str = '',
    blockers: object = None,
    work_items: object = None,
    in_progress: object = None,
    spec_refs: object = None,
    evidence_refs: object = None,
    recovery_commands: object = None,
    file_manifest: object = None,
    proof_commands: object = None,
    closeout_commands: object = None,
) -> Dict[str, object]:
    """Return one normalized transition capsule snapshot."""
    next_action_token = str(next_action or '').strip()
    commands = recovery_commands
    if commands in (None, '', [], ()):
        commands = [next_action_token] if next_action_token else []
    return normalize_transition_capsule_snapshot(
        {
            'updated': updated,
            'actor_id': actor_id,
            'branch': branch,
            'subject_kind': subject_kind,
            'subject_id': subject_id,
            'status': status,
            'task_branch': task_branch,
            'execution_id': execution_id,
            'execution_disposition': execution_disposition,
            'checkout_root': checkout_root,
            'checkout_branch': checkout_branch,
            'checkout_kind': checkout_kind,
            'primary_root': primary_root,
            'primary_expected_branch': primary_expected_branch,
            'expected_checkout_root': expected_checkout_root,
            'last_step': last_step,
            'next_action': next_action_token,
            'rollback_hint': rollback_hint,
            'owner_surface': owner_surface,
            'proof_closure': proof_closure,
            'integration_destination': integration_destination,
            'projection_policy': projection_policy,
            'rollback_boundary': rollback_boundary,
            'blockers': blockers,
            'work_items': work_items,
            'in_progress': in_progress,
            'spec_refs': spec_refs,
            'evidence_refs': evidence_refs,
            'recovery_commands': commands,
            'file_manifest': file_manifest,
            'proof_commands': proof_commands,
            'closeout_commands': closeout_commands,
        }
    )
