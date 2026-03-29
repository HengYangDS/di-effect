"""Tests for scripts.checks.check_cli_smoke."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_cli_smoke

# ============================================================================
# Tests
# ============================================================================


def test_should_check_version_accepts_explicit_version_flag():
    output = 'Usage: tool [OPTIONS]\n  --version  Show version and exit.\n'
    assert check_cli_smoke._should_check_version(output)  # noqa: SLF001


def test_should_check_version_rejects_version_toggle_pair():
    output = 'Usage: tool [OPTIONS]\n  --version/--no-version  Toggle check.\n'
    assert not check_cli_smoke._should_check_version(output)  # noqa: SLF001


def test_should_check_version_does_not_match_versions_plural():
    output = 'Usage: tool [OPTIONS]\n  --versions TEXT  Version list.\n'
    assert not check_cli_smoke._should_check_version(output)  # noqa: SLF001


def test_emit_logs_bypasses_json_wrapping(monkeypatch, capsys):
    monkeypatch.setenv('DI_EFFECT_LOG_JSON', '1')

    check_cli_smoke._emit_logs(True, ['line one', 'line two'])  # noqa: SLF001

    captured = capsys.readouterr()
    assert captured.out == 'line one\nline two\n'
    assert captured.err == ''


def test_run_skips_when_no_cli_entries(monkeypatch, tmp_path):
    messages = []
    monkeypatch.setattr(check_cli_smoke, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_cli_smoke, 'apply_pythonpath', dict)
    monkeypatch.setattr(check_cli_smoke, '_resolve_timeout', lambda value: value)
    monkeypatch.setattr(check_cli_smoke, '_resolve_check_version', lambda value: value)
    monkeypatch.setattr(check_cli_smoke, '_resolve_cache_enabled', lambda value: False)
    monkeypatch.setattr(check_cli_smoke, '_build_smoke_entries', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_cli_smoke._run(  # noqa: SLF001
        SimpleNamespace(
            timeout=None,
            check_version=True,
            cache=False,
            cache_path=None,
            paths=[],
            jobs=None,
            verbose=False,
        )
    )

    assert exit_code == 0
    assert messages == ['CLI smoke skipped: no CLI entries to check.']


def test_emit_results_emits_success_detail(monkeypatch):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_cli_smoke._emit_results(  # noqa: SLF001
        [],
        [
            {
                'command': 'python -m demo',
                'calls': [{'flag': '--help', 'seconds': 0.40}],
                'cached': False,
            },
            {
                'command': 'python -m cached-demo',
                'calls': [],
                'cached': True,
            },
        ],
    )

    assert exit_code == 0
    assert messages == [
        'CLI smoke passed: checked 2 CLI entry point(s) in 0.40s (0.20s avg, 1 cached).'
    ]


def test_emit_results_emits_failure_report(monkeypatch):
    reports = []
    failures = [('python -m demo', '--help', 'Traceback: demo failure')]
    timings = [
        {
            'command': 'python -m demo',
            'calls': [{'flag': '--help', 'seconds': 0.75}],
            'cached': False,
        },
        {
            'command': 'python -m cached-demo',
            'calls': [],
            'cached': True,
        },
    ]
    monkeypatch.setattr(
        check_cli_smoke,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_cli_smoke._emit_results(failures, timings)  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            check_cli_smoke._render_failure_report(failures, timings),  # noqa: SLF001
            {'level': 'error'},
        )
    ]
