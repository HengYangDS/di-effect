"""Tests for scripts.checks.check_test_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_test_layout as module

# ============================================================================
# Tests
# ============================================================================


def test_main_skips_when_tests_directory_is_missing(monkeypatch, tmp_path):
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Test layout skipped: tests/ directory not found.']


def test_main_emits_failure_report_when_layer_root_contains_test_files(monkeypatch, tmp_path: Path):
    reports = []
    tests_root = tmp_path / 'tests'
    tests_root.mkdir()
    offender = tests_root / 'unit' / 'test_root.py'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_check_layer',
        lambda layer_root, allowed_files: [offender] if layer_root.name == 'unit' else [],
    )
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Test layout',
        issues=['tests/unit/test_root.py'],
        hint='move tests under tests/<layer>/<component>/ or tests/e2e/<domain>/',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Test layout'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_tests_are_nested_under_components(monkeypatch, tmp_path: Path):
    messages = []
    (tmp_path / 'tests').mkdir()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_check_layer', lambda layer_root, allowed_files: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Test layout passed.']
