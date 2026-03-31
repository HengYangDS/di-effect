"""Tests for scripts.checks.check_ini_syntax."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_ini_syntax as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_valid_ini(tmp_path: Path):
    ini_path = tmp_path / 'tox.ini'
    ini_path.write_text('[tox]\nenvlist = py312\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_invalid_ini(tmp_path: Path):
    ini_path = tmp_path / 'broken.ini'
    ini_path.write_text('[section\nname = value\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert len(issues) == 1
    assert issues[0].startswith('broken.ini:')


def test_collect_issues_accepts_flat_key_value_ini(tmp_path: Path):
    ini_path = tmp_path / 'vale.ini'
    ini_path.write_text('StylesPath = ./styles\nMinAlertLevel = warning\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert issues == []


def test_resolve_targets_filters_non_ini_files(tmp_path: Path):
    ini_path = tmp_path / 'a.ini'
    txt_path = tmp_path / 'a.txt'
    ini_path.write_text('[x]\ny=1\n', encoding='utf-8')
    txt_path.write_text('x', encoding='utf-8')
    targets = module._resolve_targets(tmp_path, [str(ini_path), str(txt_path)])  # noqa: SLF001
    assert targets == [ini_path.resolve()]


def test_main_emits_failure_report_for_invalid_ini(monkeypatch, tmp_path: Path):
    ini_path = tmp_path / 'broken.ini'
    ini_path.write_text('[section\nname = value\n', encoding='utf-8')
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([ini_path.relative_to(tmp_path).as_posix()])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'INI syntax',
        issues=module._collect_issues([ini_path.resolve()], tmp_path),  # noqa: SLF001
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'INI syntax'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_ini_is_valid(monkeypatch, tmp_path: Path):
    ini_path = tmp_path / 'tox.ini'
    ini_path.write_text('[tox]\nenvlist = py312\n', encoding='utf-8')
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main([ini_path.relative_to(tmp_path).as_posix()])

    assert exit_code == 0
    assert messages == ['INI syntax passed.']
