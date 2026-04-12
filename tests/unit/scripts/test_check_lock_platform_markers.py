"""Tests for scripts.checks.check_lock_platform_markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_lock_platform_markers as module

# ============================================================================
# Tests
# ============================================================================


def test_validate_requirement_line_requires_marker_for_pywin32():
    error = module._validate_requirement_line('pywin32==311')  # noqa: SLF001
    assert error is not None
    assert 'platform marker' in error


def test_validate_requirement_line_requires_marker_for_pywinpty():
    error = module._validate_requirement_line('pywinpty==3.0.3')  # noqa: SLF001
    assert error is not None
    assert 'platform marker' in error


def test_validate_requirement_line_accepts_win32_marker():
    error = module._validate_requirement_line(  # noqa: SLF001
        "pywin32==311 ; sys_platform == 'win32'"
    )
    assert error is None


def test_validate_requirement_line_rejects_non_platform_marker():
    error = module._validate_requirement_line(  # noqa: SLF001
        "pywin32==311 ; python_version >= '3.10'"
    )
    assert error is not None
    assert 'must reference' in error


def test_validate_requirement_line_accepts_win32_marker_for_pywinpty():
    error = module._validate_requirement_line(  # noqa: SLF001
        "pywinpty==3.0.3 ; sys_platform == 'win32'"
    )
    assert error is None


def test_collect_issues_reports_file_line_and_requirement(tmp_path: Path):
    lock_file = tmp_path / 'requirements.lock'
    lock_file.write_text(
        '\n'.join(
            [
                '# header',
                'pywin32==311',
                "pywin32==311 ; sys_platform == 'win32'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = module._collect_issues([lock_file], tmp_path)  # noqa: SLF001
    assert len(issues) == 1
    assert 'requirements.lock:2' in issues[0]
    assert '(pywin32==311)' in issues[0]


def test_main_emits_failure_report_when_marker_issues_are_found(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['requirements.lock:2: pywin32 must include a platform marker (pywin32==311)']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_lock_files', lambda root: [tmp_path / 'requirements.lock'])
    monkeypatch.setattr(module, '_collect_issues', lambda lock_files, root: issues)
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
        'Lock platform markers',
        issues=issues,
        hint='add platform markers to platform-specific lock entries',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Lock platform markers'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_lock_markers_are_valid(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_lock_files', lambda root: [])
    monkeypatch.setattr(module, '_collect_issues', lambda lock_files, root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Lock platform markers passed.']
