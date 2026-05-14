"""Tests for control-plane convergence gates."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.control_plane.convergence as module
from di_effect_tooling.repo.control_plane.mcp import project_repo_local_mcp_payload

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


def test_convergence_readiness_blocks_peer_dirty_worktree_mutation() -> None:
    payload = {
        'worktree_intent': {
            'worktrees': [
                {
                    'current': True,
                    'dirty': False,
                    'name': 'di-effect-task-current',
                    'branch': 'task/current',
                },
                {
                    'current': False,
                    'dirty': True,
                    'name': 'di-effect-task-ci',
                    'branch': 'task/fix-hosted-ci-bootstrap',
                },
            ]
        }
    }

    readiness = module.convergence_readiness(payload)
    gate = module.convergence_action_gate(payload, action_label='task closeout')

    assert readiness['blocked'] is True
    assert readiness['state'] == 'peer_dirty_worktree'
    assert 'di-effect-task-ci@task/fix-hosted-ci-bootstrap' in readiness['message']
    assert gate['blocked'] is True
    assert gate['status'] == 'blocked'
    assert 'refusing task closeout' in gate['message']


def test_convergence_readiness_blocks_current_mutation_disabled_marker() -> None:
    payload = {
        'worktree_intent': {
            'worktrees': [
                {
                    'current': True,
                    'mutation_disabled': True,
                    'mutation_disabled_reason': 'control-plane init failed',
                    'mutation_disabled_marker': ('var/tools/control_plane/MUTATION_DISABLED.json'),
                    'mutation_disabled_recovery_command': 'di-effect control-plane init',
                    'name': 'di-effect-task-demo',
                    'branch': 'task/demo',
                }
            ]
        }
    }

    readiness = module.convergence_readiness(payload)
    gate = module.convergence_action_gate(payload, action_label='task update')

    assert readiness['blocked'] is True
    assert readiness['state'] == 'current_worktree_mutation_disabled'
    assert 'control-plane init failed' in readiness['message']
    assert readiness['remediation'][0]['command'] == 'di-effect control-plane init'
    assert gate['blocked'] is True
    assert 'refusing task update' in gate['message']


def test_repo_local_mcp_repair_command_ensures_runtime_venv() -> None:
    payload = project_repo_local_mcp_payload(
        {
            'profile': 'agentic-memory',
            'status': 'missing',
            'repair_required': True,
            'present_clients': [],
            'current_clients': [],
            'drifted_clients': [],
            'missing_clients': ['ai'],
            'unverified_clients': [],
            'targets': [{'client': 'ai', 'relative_path': '.ai/mcp/mcp.json'}],
        },
        expected_profile='agentic-memory',
    )

    assert payload['repair_commands'] == [
        'di-effect workspace mcp sync-local-clients --ensure-venv --target .ai/mcp/mcp.json'
    ]
    assert payload['check_commands'] == [
        'di-effect workspace mcp sync-local-clients --check --target .ai/mcp/mcp.json'
    ]
