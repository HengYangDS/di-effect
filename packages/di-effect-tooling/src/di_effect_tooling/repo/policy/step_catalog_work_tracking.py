"""Work-tracking step slice for the policy step catalog."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import di_effect_tooling.repo.policy.shared as policy_shared

# ============================================================================
# Helpers
# ============================================================================


def _work_tracking_steps(context: dict) -> List[dict]:
    """Build work-tracking policy steps.

    Args:
        context (dict): Policy build context.

    Returns:
        List[dict]: List of work-tracking policy steps.
    """
    work_tracking_control_plane_lock_command = context['work_tracking_control_plane_lock_command']
    work_tracking_provider_contract_command = context['work_tracking_provider_contract_command']
    work_tracking_reconcile_command = context['work_tracking_reconcile_command']
    work_tracking_stability_command = context['work_tracking_stability_command']
    work_tracking_master_switch_command = context['work_tracking_master_switch_command']
    work_tracking_ops_cycle_command = context['work_tracking_ops_cycle_command']
    work_tracking_reconcile_enabled = context['work_tracking_reconcile_enabled']
    work_tracking_stability_window_enabled = context['work_tracking_stability_window_enabled']
    work_tracking_master_switch_enabled = context['work_tracking_master_switch_enabled']
    work_tracking_ops_cycle_enabled = context['work_tracking_ops_cycle_enabled']
    return [
        policy_shared.make_step(
            'Check work-tracking control-plane lock',
            work_tracking_control_plane_lock_command,
        ),
        policy_shared.make_step(
            'Check work-tracking provider contract',
            work_tracking_provider_contract_command,
        ),
        *(
            [
                policy_shared.make_step(
                    'Reconcile work-tracking dual-track state',
                    work_tracking_reconcile_command,
                )
            ]
            if work_tracking_reconcile_enabled
            else []
        ),
        *(
            [
                policy_shared.make_step(
                    'Check work-tracking stability window',
                    work_tracking_stability_command,
                )
            ]
            if work_tracking_stability_window_enabled
            else []
        ),
        *(
            [
                policy_shared.make_step(
                    'Run work-tracking master-switch drill',
                    work_tracking_master_switch_command,
                )
            ]
            if work_tracking_master_switch_enabled
            else []
        ),
        *(
            [
                policy_shared.make_step(
                    'Run work-tracking master-switch snapshot',
                    context['work_tracking_master_switch_snapshot_command'],
                )
            ]
            if context['work_tracking_master_switch_snapshot_enabled']
            else []
        ),
        *(
            [
                policy_shared.make_step(
                    'Run work-tracking ops cycle',
                    work_tracking_ops_cycle_command,
                )
            ]
            if work_tracking_ops_cycle_enabled
            else []
        ),
    ]
