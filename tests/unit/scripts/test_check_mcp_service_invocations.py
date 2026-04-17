"""Tests for scripts.checks.check_mcp_service_invocations."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_mcp_service_invocations as module
from tests._json import parse_json_mapping_text
from tests._json import write_jsonl_documents_file

# ============================================================================
# Helpers
# ============================================================================


def _write_events(path: Path, rows: List[Dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(path, rows, ensure_ascii=True)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clear_ci_env(monkeypatch) -> None:
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)


def _set_explicit_youtrack_mcp_env(monkeypatch) -> None:
    monkeypatch.setenv('YOUTRACK_MCP_URL', 'https://youtrack.internal/mcp')
    monkeypatch.setenv('YOUTRACK_MCP_AUTH_HEADER', 'Bearer explicit-token')


# ============================================================================
# Tests
# ============================================================================


def test_main_emits_error_when_changed_files_are_unavailable(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    assert module.main() == 2
    assert messages == [
        'MCP/service invocation evidence error: unable to resolve changed files from git.'
    ]


def test_main_passes_when_no_sensitive_scope_changes(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: ['packages/demo.py'])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == [
        'MCP/service invocation evidence skipped: no MCP-sensitive service changes.'
    ]


def test_main_treats_repo_mcp_config_changes_as_mcp_core_scope(monkeypatch, tmp_path: Path):
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['.config/tooling/mcp/runtime.toml'],
    )
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert module.main() == 1
    assert len(reports) == 1
    report, _kwargs = reports[0]
    assert 'di-effect-agents, di-effect-runbook, di-effect-ssot, openspec' in report


def test_main_skips_youtrack_wrapper_only_changes(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['scripts/run/run_youtrack_admin_recovery.py'],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == [
        'MCP/service invocation evidence skipped: no MCP-sensitive service changes.'
    ]


def test_main_skips_unconfigured_youtrack_scope_in_ci(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv('GITLAB_CI', '1')
    monkeypatch.delenv('YOUTRACK_MCP_URL', raising=False)
    monkeypatch.delenv('YOUTRACK_MCP_AUTH_HEADER', raising=False)
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == [
        'MCP/service invocation evidence skipped: '
        'no configured MCP-sensitive services for current environment.'
    ]


def test_main_requires_youtrack_scope_in_ci_when_explicit_mcp_env_exists(
    monkeypatch,
    tmp_path: Path,
):
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv('GITLAB_CI', '1')
    _set_explicit_youtrack_mcp_env(monkeypatch)
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert module.main() == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert 'Required services' in report
    assert 'youtrack' in report
    assert 'youtrack: no recent evidence found' in report
    assert kwargs['report_title'] == 'MCP/service invocation evidence'


def test_main_skips_when_no_changed_files(monkeypatch, tmp_path: Path):
    captured = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == ['MCP/service invocation evidence skipped: no changed files.']


def test_main_emits_failure_report_when_openspec_scope_lacks_evidence(
    monkeypatch,
    tmp_path: Path,
):
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['openspec/specs/change-lifecycle/spec.md'],
    )
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert module.main() == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'MCP/service invocation evidence',
        rows=[
            ('Changed files', 1),
            ('Required services', 'openspec'),
            ('Event log', 'var/tools/mcp/events.jsonl'),
            ('Max evidence age (hours)', 24),
        ],
        issues=[
            'openspec: no recent evidence found in var/tools/mcp/events.jsonl within 24 hour(s)'
        ],
        hint=(
            'python -m di_effect_tooling.mcp smoke --use-ai-config --servers openspec; '
            'set DI_EFFECT_ALLOW_MCP_SERVICE_BYPASS=1 with '
            'DI_EFFECT_MCP_SERVICE_BYPASS_REASON only for emergency bypass'
        ),
        issue_title='Missing evidence',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'MCP/service invocation evidence'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_passes_when_openspec_tool_invocation_event_exists(monkeypatch, tmp_path: Path):
    messages = []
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
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    assert module.main() == 0
    assert messages == ['MCP/service invocation evidence passed: verified services: openspec.']


def test_main_passes_when_openspec_smoke_event_exists(monkeypatch, tmp_path: Path):
    messages = []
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
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    assert module.main() == 0
    assert messages == ['MCP/service invocation evidence passed: verified services: openspec.']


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
    messages = []
    _clear_ci_env(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.setenv(module.BYPASS_REASON_ENV, 'emergency-fallback-for-outage')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    assert module.main() == 0
    assert messages == [
        'MCP/service invocation evidence notice: '
        'break-glass bypass enabled for missing services youtrack; '
        'audit event appended to var/tools/mcp/events.jsonl; '
        'reason: emergency-fallback-for-outage.'
    ]
    events_path = tmp_path / module.DEFAULT_EVENT_LOG
    rows = [
        parse_json_mapping_text(line)
        for line in events_path.read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]
    assert any(row.get('event') == 'mcp_evidence_bypass' for row in rows)


def test_main_allows_break_glass_bypass_in_ci_when_explicit_mcp_env_exists(
    monkeypatch,
    tmp_path: Path,
):
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv('GITLAB_CI', '1')
    _set_explicit_youtrack_mcp_env(monkeypatch)
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.setenv(module.BYPASS_REASON_ENV, 'emergency-fallback-for-outage')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    assert module.main() == 0
    assert messages == [
        'MCP/service invocation evidence notice: '
        'break-glass bypass enabled for missing services youtrack; '
        'audit event appended to var/tools/mcp/events.jsonl; '
        'reason: emergency-fallback-for-outage.'
    ]


def test_main_rejects_break_glass_without_reason(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    _clear_ci_env(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.delenv(module.BYPASS_REASON_ENV, raising=False)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    assert module.main() == 2
    assert messages == [
        'MCP/service invocation evidence error: '
        'break-glass requested via DI_EFFECT_ALLOW_MCP_SERVICE_BYPASS=1 '
        'but DI_EFFECT_MCP_SERVICE_BYPASS_REASON is empty.'
    ]


def test_main_emits_notice_when_bypass_audit_write_fails(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    _clear_ci_env(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv(module.BYPASS_ENV, '1')
    monkeypatch.setenv(module.BYPASS_REASON_ENV, 'emergency-fallback-for-outage')
    monkeypatch.setattr(
        module,
        '_emit_bypass_audit_event',
        lambda **kwargs: (_ for _ in ()).throw(OSError('disk full')),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    assert module.main() == 0
    assert messages == [
        'MCP/service invocation evidence notice: '
        'failed to write bypass audit event to var/tools/mcp/events.jsonl: disk full.',
        'MCP/service invocation evidence notice: '
        'break-glass bypass enabled for missing services youtrack; '
        'audit event could not be written to var/tools/mcp/events.jsonl; '
        'reason: emergency-fallback-for-outage.',
    ]
