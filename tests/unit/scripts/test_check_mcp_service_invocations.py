"""Tests for scripts.checks.check_mcp_service_invocations."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_mcp_service_invocations as module

# ============================================================================
# Helpers
# ============================================================================


def _write_events(path: Path, rows: List[Dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = '\n'.join(json.dumps(row, ensure_ascii=True) for row in rows)
    path.write_text(payload + '\n', encoding='utf-8')


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ============================================================================
# Tests
# ============================================================================


def test_main_passes_when_no_sensitive_scope_changes(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: ['packages/demo.py'])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == [
        'MCP/service invocation evidence skipped: no MCP-sensitive service changes.'
    ]


def test_main_skips_when_no_changed_files(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == ['MCP/service invocation evidence skipped: no changed files.']


def test_main_fails_when_openspec_scope_lacks_evidence(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/change-lifecycle/spec.md'],
    )
    assert module.main() == 1


def test_main_passes_when_openspec_tool_invocation_event_exists(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/change-lifecycle/spec.md'],
    )
    _write_events(
        tmp_path / module.DEFAULT_EVENT_LOG,
        [
            {
                'event': 'mcp_tool_invocation',
                'timestamp_utc': _now_iso(),
                'server': 'openspec',
                'tool': 'openspec',
                'ok': True,
            }
        ],
    )
    assert module.main() == 0


def test_main_passes_when_openspec_smoke_event_exists(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/changes/2026-03-21-demo/proposal.md'],
    )
    _write_events(
        tmp_path / module.DEFAULT_EVENT_LOG,
        [
            {
                'event': 'mcp_smoke',
                'timestamp_utc': _now_iso(),
                'ok': True,
                'results': [
                    {'name': 'openspec', 'ok': True},
                ],
            }
        ],
    )
    assert module.main() == 0


def test_main_uses_event_log_override_when_set(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/changes/2026-03-21-demo/proposal.md'],
    )
    event_log = tmp_path / 'var' / 'custom' / 'mcp-events.jsonl'
    _write_events(
        event_log,
        [
            {
                'event': 'mcp_tool_invocation',
                'timestamp_utc': _now_iso(),
                'server': 'openspec',
                'tool': 'openspec',
                'ok': True,
            }
        ],
    )
    monkeypatch.setenv(module.EVENT_LOG_PATH_ENV, 'var/custom/mcp-events.jsonl')

    assert module.main() == 0


def test_main_respects_event_age_window(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/change-lifecycle/spec.md'],
    )
    old = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
    _write_events(
        tmp_path / module.DEFAULT_EVENT_LOG,
        [
            {
                'event': 'mcp_tool_invocation',
                'timestamp_utc': old,
                'server': 'openspec',
                'tool': 'openspec',
                'ok': True,
            }
        ],
    )
    assert module.main() == 1


def test_main_allows_break_glass_bypass(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['scripts/run/run_youtrack_channel_poc.py'],
    )
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.setenv(module.BYPASS_REASON_ENV, 'emergency-fallback-for-outage')

    assert module.main() == 0
    events_path = tmp_path / module.DEFAULT_EVENT_LOG
    rows = [
        json.loads(line)
        for line in events_path.read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]
    assert any(row.get('event') == 'mcp_evidence_bypass' for row in rows)


def test_main_rejects_break_glass_without_reason(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['scripts/run/run_youtrack_channel_poc.py'],
    )
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.delenv(module.BYPASS_REASON_ENV, raising=False)

    assert module.main() == 1
