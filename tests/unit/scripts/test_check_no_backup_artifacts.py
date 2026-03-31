"""Tests for scripts.checks.check_no_backup_artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_no_backup_artifacts as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_backup_patterns_and_runtime_residue():
    issues = module._collect_issues(  # noqa: SLF001
        [
            'scripts/run/policy/changes.py.bak_before_patch',
            'packages/mod/src/__pycache__/core.cpython-312.pyc',
            'docs/readme.md',
        ]
    )
    assert any('backup artifact' in item for item in issues)
    assert any('runtime residue' in item for item in issues)


def test_collect_issues_accepts_clean_paths():
    issues = module._collect_issues(  # noqa: SLF001
        [
            'scripts/run/run_policy.py',
            'docs/planning/cutover/co-005-unattended-execution-full-roadmap.md',
        ]
    )
    assert issues == []


def test_main_emits_failure_report_for_tracked_backup_artifacts(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_tracked_paths',
        lambda _root: ['scripts/run/demo.py.bak'],
    )  # noqa: SLF001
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
        'Backup/residual artifacts',
        issues=['tracked backup artifact detected: scripts/run/demo.py.bak'],
        hint='remove tracked backup/residual files and runtime residue to keep no-legacy guarantees',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Backup/residual artifacts'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_no_backup_artifacts_are_tracked(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Backup/residual artifacts passed.']
