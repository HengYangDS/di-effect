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
