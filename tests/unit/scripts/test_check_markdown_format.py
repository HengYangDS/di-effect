"""Tests for scripts.checks.check_markdown_format."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_format


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_check_code_blocks_allows_myst_toctree_fence():
    errors = check_markdown_format._check_code_blocks(  # noqa: SLF001
        [
            '# Title',
            '',
            '```{toctree}',
            'child-doc',
            '```',
        ],
        Path('docs/architecture/architecture-layers.md'),
    )

    assert errors == []


def test_check_code_blocks_rejects_unknown_fence_language():
    path = Path('docs/example.md')
    errors = check_markdown_format._check_code_blocks(  # noqa: SLF001
        [
            '# Title',
            '',
            '```unknown-directive',
            'value',
            '```',
        ],
        path,
    )

    assert errors == ['docs/example.md:3 unsupported code fence language "unknown-directive"']


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_format, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_format, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_markdown_format, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_format.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Markdown format skipped: no markdown files to check.']


def test_run_emits_failure_report_when_format_issues_are_found(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    issues = ['docs/guide.md:3 code fence missing language identifier']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_format, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_format, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path]
    )
    monkeypatch.setattr(check_markdown_format, 'read_lines', lambda *args, **kwargs: ['# Title'])
    monkeypatch.setattr(check_markdown_format, '_check_h1', lambda lines, rel_path: issues)
    monkeypatch.setattr(check_markdown_format, '_check_code_blocks', lambda lines, rel_path: [])
    monkeypatch.setattr(
        check_markdown_format,
        '_scan_fences_and_headings',
        lambda lines, rel_path: [],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_format.run(  # type: ignore[misc]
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
        'Markdown format',
        issues=issues,
        hint='keep H1/title rules, use lowercase fenced code-block languages, and avoid prompt or blank-edge fences',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown format'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_format_issues_are_absent(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_format, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_format, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path]
    )
    monkeypatch.setattr(check_markdown_format, 'read_lines', lambda *args, **kwargs: ['# Title'])
    monkeypatch.setattr(check_markdown_format, '_check_h1', lambda lines, rel_path: [])
    monkeypatch.setattr(check_markdown_format, '_check_code_blocks', lambda lines, rel_path: [])
    monkeypatch.setattr(
        check_markdown_format,
        '_scan_fences_and_headings',
        lambda lines, rel_path: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_format.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Markdown format passed.']
