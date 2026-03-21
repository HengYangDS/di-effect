"""Tests for scripts.checks.check_mcp_service_invocations."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

from scripts.checks import check_mcp_service_invocations as module

# ============================================================================
# Helpers
# ============================================================================


def _write_events(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = '\n'.join(json.dumps(row, ensure_ascii=True) for row in rows)
    path.write_text(payload + '\n', encoding='utf-8')


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ============================================================================
# Tests
# ============================================================================


def test_main_passes_when_no_sensitive_scope_changes(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: ['packages/demo.py'])
    assert module.main() == 0


def test_main_fails_when_openspec_scope_lacks_evidence(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/active/0001-demo.md'],
    )
    assert module.main() == 1


def test_main_passes_when_openspec_tool_invocation_event_exists(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/active/0001-demo.md'],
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


def test_main_accepts_legacy_server_alias_in_smoke_event(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/changes/active/2026-03-21-demo.md'],
    )
    _write_events(
        tmp_path / module.DEFAULT_EVENT_LOG,
        [
            {
                'event': 'mcp_smoke',
                'timestamp_utc': _now_iso(),
                'ok': True,
                'results': [
                    {'name': 'di-effect-spec-native', 'ok': True},
                ],
            }
        ],
    )
    assert module.main() == 0


def test_main_respects_event_age_window(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/active/0001-demo.md'],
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
    assert module.main() == 0
