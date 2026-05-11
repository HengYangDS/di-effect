"""Tests for MCP service-evidence collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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


def test_refresh_service_evidence_invokes_supported_services(tmp_path: Path) -> None:
    calls = []

    refreshed = service_evidence_mod.refresh_service_evidence(
        tmp_path,
        ['di-effect-ssot', 'openspec', 'unknown-service'],
        refreshers={
            'di-effect-ssot': lambda: calls.append('di-effect-ssot'),
            'openspec': lambda: calls.append('openspec'),
        },
    )

    assert refreshed == ('di-effect-ssot', 'openspec')
    assert calls == ['di-effect-ssot', 'openspec']


def test_parse_service_evidence_args_accepts_refresh() -> None:
    parsed = service_evidence_mod._parse_service_evidence_args(  # noqa: SLF001
        ['--refresh', '--service', 'openspec']
    )

    assert parsed['refresh'] is True
    assert parsed['services'] == ('openspec',)
