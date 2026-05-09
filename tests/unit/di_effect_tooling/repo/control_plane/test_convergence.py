"""Tests for control-plane convergence gates."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.control_plane.convergence as module

# ============================================================================
# Tests
# ============================================================================


def test_convergence_readiness_uses_registered_sync_state_command() -> None:
    payload = {
        'worktree_intent': {
            'worktrees': [
                {
                    'current': True,
                    'directive_drift': True,
                    'name': 'task/kernel-convergence',
                }
            ]
        }
    }

    readiness = module.convergence_readiness(payload)

    assert readiness['blocked'] is True
    assert readiness['state'] == 'current_worktree_directive_drift'
    assert readiness['remediation'][0]['command'] == (
        'di-effect control-plane sync-state --json-lines'
    )
