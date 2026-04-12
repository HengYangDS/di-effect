"""Tests for scripts.checks.check_doc_native_markdown."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_doc_native_markdown as module

# ============================================================================
# Tests
# ============================================================================


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(paths=kwargs['paths'])


def test_scan_lines_flags_myst_fence_directive():
    issues = module._scan_lines(  # noqa: SLF001
        [
            '```{note}',
            'body',
            '```',
        ],
        'docs/example.md',
    )

    assert issues == ['docs/example.md:1 uses MyST fence directive']


def test_run_emits_failure_report_when_non_native_syntax_is_detected(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    issues = ['docs/guide.md:4 uses MyST directive']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'read_lines', lambda *args, **kwargs: ['# Title'])
    monkeypatch.setattr(module, '_scan_lines', lambda lines, rel_path: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Native Markdown syntax',
        issues=issues,
        hint='remove Sphinx/MyST directives or move them to .rst files',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Native Markdown syntax'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_only_native_markdown_is_present(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'read_lines', lambda *args, **kwargs: ['# Title'])
    monkeypatch.setattr(module, '_scan_lines', lambda lines, rel_path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Native Markdown syntax passed.']
