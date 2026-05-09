"""Tests for MCP service-evidence collection."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.mcp.runtime.operations.service_evidence as service_evidence_mod

# ============================================================================
# Tests
# ============================================================================


def test_collect_service_evidence_accepts_successful_mcp_smoke_event() -> None:
    event = {
        'event': 'mcp_smoke',
        'ok': True,
        'servers': ('di-effect-ssot', 'di-effect-runbook'),
        'failed_servers': (),
        'results': (
            {'name': 'di-effect-ssot', 'ok': True, 'tool_error': False},
            {'name': 'di-effect-runbook', 'ok': True, 'tool_error': False},
        ),
    }

    evidence = service_evidence_mod.collect_service_evidence(
        [event],
        ['di-effect-ssot', 'di-effect-runbook'],
        max_age_hours=0,
    )

    assert evidence == {
        'di-effect-runbook': event,
        'di-effect-ssot': event,
    }
