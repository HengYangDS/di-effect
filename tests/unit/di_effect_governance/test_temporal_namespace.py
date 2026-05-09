"""Tests for di_effect_governance.runtime.temporal.namespace."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_governance.runtime.temporal.namespace as governance

# ============================================================================
# Tests
# ============================================================================


def test_governance_namespace_policy_violation() -> None:
    payload = governance.evaluate_namespace_policy(
        temporal_namespace='default',
        allow_noncanonical=False,
    )
    assert payload['violated'] is True
    assert payload['canonical_namespace'] == 'di-effect'


def test_governance_parse_open_workflows() -> None:
    workflow_ids = governance.parse_open_workflow_ids_json(
        '[{"execution":{"workflowId":"wf-a"}},{"execution":{"workflowId":"wf-b"}}]'
    )
    assert workflow_ids == ['wf-a', 'wf-b']
