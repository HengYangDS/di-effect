"""Tests for scripts.checks.check_diff_coverage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_diff_coverage as module

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_when_no_changed_lines(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_base', lambda root, base: 'origin/main')
    monkeypatch.setattr(module, '_git_diff', lambda base, head: '')
    monkeypatch.setattr(module, '_parse_hunks', lambda diff_text: {})
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            coverage_json='coverage.json',
            base=None,
            head='HEAD',
            fail_under=90.0,
            show_missing=True,
        )
    )

    assert exit_code == 0
    assert messages == ['Diff coverage skipped: no changed lines detected.']


def test_run_skips_when_no_executable_python_lines_changed(monkeypatch, tmp_path: Path):
    messages = []
    coverage_path = tmp_path / 'coverage.json'
    coverage_path.write_text('{"files": {}}', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_base', lambda root, base: 'origin/main')
    monkeypatch.setattr(module, '_git_diff', lambda base, head: 'diff')
    monkeypatch.setattr(module, '_parse_hunks', lambda diff_text: {'scripts/demo.py': {1}})
    monkeypatch.setattr(module, '_load_coverage', lambda root, path: ({}, {}))
    monkeypatch.setattr(module, '_summarize', lambda *args: (0, 0, []))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            coverage_json='coverage.json',
            base=None,
            head='HEAD',
            fail_under=90.0,
            show_missing=True,
        )
    )

    assert exit_code == 0
    assert messages == ['Diff coverage skipped: no executable Python lines changed.']


def test_run_emits_success_when_threshold_is_met(monkeypatch, tmp_path: Path):
    messages = []
    coverage_path = tmp_path / 'coverage.json'
    coverage_path.write_text('{"files": {}}', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_base', lambda root, base: 'origin/main')
    monkeypatch.setattr(module, '_git_diff', lambda base, head: 'diff')
    monkeypatch.setattr(module, '_parse_hunks', lambda diff_text: {'scripts/demo.py': {1, 2}})
    monkeypatch.setattr(module, '_load_coverage', lambda root, path: ({}, {}))
    monkeypatch.setattr(module, '_summarize', lambda *args: (2, 2, []))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            coverage_json='coverage.json',
            base=None,
            head='HEAD',
            fail_under=90.0,
            show_missing=True,
        )
    )

    assert exit_code == 0
    assert messages == ['Diff coverage passed: 100.00% (2/2 lines) against threshold 90.00%.']


def test_run_emits_failure_report_when_threshold_is_missed(monkeypatch, tmp_path: Path):
    reports = []
    coverage_path = tmp_path / 'coverage.json'
    coverage_path.write_text('{"files": {}}', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_base', lambda root, base: 'origin/main')
    monkeypatch.setattr(module, '_git_diff', lambda base, head: 'diff')
    monkeypatch.setattr(module, '_parse_hunks', lambda diff_text: {'scripts/demo.py': {1, 2}})
    monkeypatch.setattr(module, '_load_coverage', lambda root, path: ({}, {}))
    monkeypatch.setattr(module, '_summarize', lambda *args: (1, 2, ['scripts/demo.py:2']))

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            coverage_json='coverage.json',
            base=None,
            head='HEAD',
            fail_under=90.0,
            show_missing=True,
        )
    )

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Diff coverage',
                rows=[
                    ('Coverage', '50.00%'),
                    ('Covered lines', 1),
                    ('Changed lines', 2),
                    ('Threshold', '90.00%'),
                    ('Missing lines', 1),
                ],
                issues=['scripts/demo.py:2'],
                issue_title='Missing lines',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_error_when_coverage_report_is_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_base', lambda root, base: 'origin/main')
    monkeypatch.setattr(module, '_git_diff', lambda base, head: 'diff')
    monkeypatch.setattr(module, '_parse_hunks', lambda diff_text: {'scripts/demo.py': {1}})
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            coverage_json='coverage.json',
            base=None,
            head='HEAD',
            fail_under=90.0,
            show_missing=True,
        )
    )

    assert exit_code == 2
    assert messages == [
        'Diff coverage error: coverage report not found: {0}.'.format(tmp_path / 'coverage.json')
    ]
