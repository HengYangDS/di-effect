"""Tests for scripts.checks.check_legacy_selector_residue."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_legacy_selector_residue as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_collect_issues_detects_legacy_tokens(tmp_path: Path):
    target = tmp_path / 'scripts/maintenance/run_single_agent_orchestrator.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('--phase scout\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert len(issues) == 1
    assert '--phase' in issues[0]


def test_collect_issues_accepts_stage_selector_surface(tmp_path: Path):
    target = tmp_path / 'scripts/maintenance/run_single_agent_orchestrator.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('--stage scout\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert issues == []


def test_main_emits_failure_report_when_legacy_selector_issues_exist(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['scripts/maintenance/run_single_agent_orchestrator.py:1: forbidden token "--phase"']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Legacy selector residue',
        issues=issues,
        hint='replace legacy phase selectors with stage terminology in active autonomy execution surfaces',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Legacy selector residue'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_legacy_selector_surface_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Legacy selector residue passed.']
