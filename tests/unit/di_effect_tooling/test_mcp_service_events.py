"""Tests for MCP service-evidence collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

import di_effect_tooling.mcp.runtime.operations.service_evidence as service_evidence_mod
from tests._json import write_jsonl_documents_file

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


def test_load_mcp_event_log_reads_recent_tail_rows(tmp_path: Path) -> None:
    event_log = tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl'
    write_jsonl_documents_file(
        event_log,
        [
            {'event': 'mcp_tool_invocation', 'ok': True, 'server': f'service-{index}'}
            for index in range(5)
        ],
        ensure_parent=True,
    )

    rows = service_evidence_mod.load_mcp_event_log(event_log, max_rows=2)

    assert [row.get('server') for row in rows] == ['service-3', 'service-4']


def test_load_mcp_event_log_honors_tail_byte_budget(tmp_path: Path) -> None:
    event_log = tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl'
    write_jsonl_documents_file(
        event_log,
        [
            {'event': 'mcp_tool_invocation', 'ok': True, 'server': 'old'},
            {'event': 'mcp_tool_invocation', 'ok': True, 'server': 'new', 'padding': 'x' * 200},
        ],
        ensure_parent=True,
    )

    rows = service_evidence_mod.load_mcp_event_log(event_log, max_rows=2, max_bytes=120)

    assert rows == ()


def test_load_mcp_event_log_default_tail_budget_is_eight_megabytes() -> None:
    defaults = cast('dict[str, object]', service_evidence_mod.load_mcp_event_log.__kwdefaults__)

    assert defaults['max_bytes'] == 8_000_000


def test_parse_service_evidence_args_accepts_refresh() -> None:
    parsed = service_evidence_mod._parse_service_evidence_args(  # noqa: SLF001
        ['--refresh', '--service', 'openspec']
    )
    payload = cast('dict[str, object]', parsed)

    assert payload.get('refresh') is True
    assert payload.get('services') == ('openspec',)
