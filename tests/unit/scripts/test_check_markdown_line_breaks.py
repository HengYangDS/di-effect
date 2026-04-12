"""Tests for scripts.checks.check_markdown_line_breaks."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_line_breaks


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_compact_metric_line_flags_three_labels():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        'README.md',
        10,
    )
    assert len(issues) == 1
    assert 'packs 3 bold metric labels' in issues[0]


def test_compact_metric_line_ignores_two_labels():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '**Problem**: Missing cache **Solution**: Add cache',
        'README.md',
        12,
    )
    assert issues == []


def test_compact_metric_line_ignores_list_item():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '- **Total**: 1 **Coverage**: 100% **Quality**: Stable',
        'README.md',
        22,
    )
    assert issues == []


def test_run_emits_failure_report_when_line_break_issues_are_found(monkeypatch, tmp_path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    issues = ['docs/guide.md:7 ends with a backslash']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_line_breaks, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_line_breaks, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_line_breaks,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_line_breaks, 'read_lines', lambda *args, **kwargs: ['# Title']
    )
    monkeypatch.setattr(check_markdown_line_breaks, '_is_ssot_path', lambda rel_path_obj: False)
    monkeypatch.setattr(
        check_markdown_line_breaks, '_scan_line_rules', lambda lines, rel_path: issues
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_line_breaks.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Markdown line-breaks',
        issues=issues,
        hint='use bullet lists for metadata, avoid trailing backslashes, and split compact multi-metric lines',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown line-breaks'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_line_break_issues_are_absent(monkeypatch, tmp_path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_line_breaks, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_line_breaks, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_line_breaks,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_line_breaks, 'read_lines', lambda *args, **kwargs: ['# Title']
    )
    monkeypatch.setattr(check_markdown_line_breaks, '_is_ssot_path', lambda rel_path_obj: False)
    monkeypatch.setattr(check_markdown_line_breaks, '_scan_line_rules', lambda lines, rel_path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_line_breaks.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Markdown line-breaks passed.']
