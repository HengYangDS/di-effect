"""Tests for scripts.checks.check_diff_coverage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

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
