"""Tests for scripts.checks.check_markdown_structure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_structure


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_should_skip_structure_checks_for_generated_docs():
    assert (
        check_markdown_structure._should_skip_structure_checks(  # noqa: SLF001
            Path('docs/_generated/quality_tooling_inventory.md')
        )
        is True
    )


def test_should_not_skip_structure_checks_for_authored_docs():
    assert (
        check_markdown_structure._should_skip_structure_checks(  # noqa: SLF001
            Path('docs/guides/reference/runbook-registry.md')
        )
        is False
    )


def test_run_emits_failure_report_when_structure_issues_are_found(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    issues = ['docs/guide.md:9 missing thematic break before H2 heading']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_structure, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_structure, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_structure, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path]
    )
    monkeypatch.setattr(check_markdown_structure, '_check_file', lambda path, rel_path: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_structure.run(  # type: ignore[misc]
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
        'Markdown structure',
        issues=issues,
        hint='keep thematic breaks before H2 headings and ensure tables use valid separators with consistent column counts',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown structure'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_structure_issues_are_absent(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_structure, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_structure, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_structure, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path]
    )
    monkeypatch.setattr(check_markdown_structure, '_check_file', lambda path, rel_path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_structure.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Markdown structure passed.']
