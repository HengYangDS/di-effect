"""Tests for scripts.checks.check_require_callable."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_require_callable as module

# ============================================================================
# Tests
# ============================================================================


def test_scan_file_detects_builtin_callable_usage(tmp_path: Path):
    path = tmp_path / 'plugins.py'
    path.write_text('if callable(handler):\n    pass\n', encoding='utf-8')

    hits = module._scan_file(path)  # noqa: SLF001

    assert hits == [(1, 'if callable(handler):')]


def test_main_emits_failure_report_when_callable_violations_exist(monkeypatch, tmp_path: Path):
    reports = []
    path = tmp_path / 'packages' / 'demo' / 'plugins.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [path])
    monkeypatch.setattr(module, '_scan_file', lambda path: [(3, 'if callable(plugin):')])
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Require callable',
        issues=['packages/demo/plugins.py:3: if callable(plugin):'],
        hint='use di_effect_core.optional.core.require_callable for callability checks',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Require callable'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_callable_usage_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Require callable passed.']
