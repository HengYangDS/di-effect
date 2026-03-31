"""Tests for scripts.checks.check_ssot_metadata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_ssot_metadata as module

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_when_no_ssot_markdown_files(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[Path('docs/ssot')]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['SSOT metadata skipped: no SSOT markdown files to check.']


def test_run_emits_failure_report_when_ssot_metadata_is_missing(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'ssot' / 'guide.md'
    issues = ['docs/ssot/guide.md:1 metadata missing Reference map']

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_scan_ssot_file', lambda path, root: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(paths=[Path('docs/ssot')]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'SSOT metadata',
                rows=[('Files checked', 1)],
                issues=issues,
                hint='add metadata bullets after the H1 with Status, Last Updated (or Date), and Reference map',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_ssot_metadata_is_valid(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'ssot' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_scan_ssot_file', lambda path, root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[Path('docs/ssot')]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['SSOT metadata passed: checked 1 SSOT markdown file.']
