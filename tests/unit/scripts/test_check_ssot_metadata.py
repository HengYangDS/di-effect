"""Tests for scripts.checks.check_ssot_metadata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_ssot_metadata as module

# ============================================================================
# Helpers
# ============================================================================


def _write_doc(path: Path, title: str, metadata: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'# {title}', '', *metadata, '', '## Scope', '', 'Body.']
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _standard_metadata() -> List[str]:
    return [
        '- **Status**: Draft',
        '- **Last Updated**: 2026-03-31',
        '- **Reference map**: [Guide](guide.md)',
    ]


# ============================================================================
# Tests
# ============================================================================


def test_run_skips_when_no_ssot_markdown_files(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[], scan_all=False, warn_only=False))

    assert exit_code == 0
    assert messages == ['SSOT metadata skipped: no SSOT markdown files to check.']


def test_run_emits_failure_report_when_explicit_ssot_metadata_is_missing(
    monkeypatch, tmp_path: Path
):
    reports = []
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(
        SimpleNamespace(
            paths=[Path('docs/guides/reference/guide.md')],
            scan_all=False,
            warn_only=False,
            base=None,
            head=None,
        )
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'SSOT metadata',
        rows=[('Files checked', 1)],
        issues=['docs/guides/reference/guide.md:1 missing metadata block'],
        hint='add one contiguous metadata block immediately after the H1 using single-line "- **Key**:" bullets for Status, Last Updated (or Date), and Reference map',
    )
    assert kwargs['level'] == 'error'


def test_run_emits_success_when_explicit_ssot_metadata_is_valid(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    _write_doc(doc_path, 'Guide', _standard_metadata())
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(
        SimpleNamespace(
            paths=[Path('docs/guides/reference/guide.md')],
            scan_all=False,
            warn_only=False,
            base=None,
            head=None,
        )
    )

    assert exit_code == 0
    assert messages == ['SSOT metadata passed: checked 1 SSOT markdown file.']


def test_run_defaults_to_changed_scope_and_ignores_non_ssot_docs(monkeypatch, tmp_path: Path):
    messages = []
    guide_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'
    notice_path = tmp_path / 'docs' / 'operations' / 'notice.md'

    _write_doc(guide_path, 'Guide', _standard_metadata())
    _write_doc(notice_path, 'Notice', [])
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda _root, _base, _head: ['docs/operations/notice.md', 'docs/guides/reference/guide.md'],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[], scan_all=False, warn_only=False))

    assert exit_code == 0
    assert messages == ['SSOT metadata passed: checked 1 SSOT markdown file.']


def test_run_all_scans_current_ssot_surface(monkeypatch, tmp_path: Path):
    messages = []
    guide_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'
    plan_path = tmp_path / 'docs' / 'planning' / 'plan.md'

    _write_doc(guide_path, 'Guide', _standard_metadata())
    _write_doc(
        plan_path,
        'Plan',
        [
            '- **Status**: Active',
            '- **Date**: 2026-03-31',
            '- **Reference map**: [Plan](plan.md)',
        ],
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[], scan_all=True, warn_only=False))

    assert exit_code == 0
    assert messages == ['SSOT metadata passed: checked 2 SSOT markdown files.']


def test_run_warn_only_reports_findings_without_failing(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(
        SimpleNamespace(
            paths=[Path('docs/guides/reference/guide.md')],
            scan_all=False,
            warn_only=True,
            base=None,
            head=None,
        )
    )

    assert exit_code == 0
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert 'warn-only enabled; not failing this run' in report
    assert 'docs/guides/reference/guide.md:1 missing metadata block' in report
    assert kwargs['level'] == 'warning'


def test_run_errors_when_changed_scope_cannot_be_resolved(monkeypatch, tmp_path: Path):
    messages = []
    guide_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    _write_doc(guide_path, 'Guide', _standard_metadata())
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda _root, _base, _head: None)
    monkeypatch.setattr(
        reporting_module,
        'emit_line',
        lambda message, **_kwargs: messages.append(message),
    )

    exit_code = module._run(SimpleNamespace(paths=[], scan_all=False, warn_only=False))

    assert exit_code == 2
    assert messages == [
        reporting_module.render_check_error(
            'SSOT metadata',
            reason='unable to resolve git changed files; pass explicit SSOT paths or use --all',
        )
    ]


def test_scan_ssot_file_requires_metadata_immediately_after_h1(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        '# Guide\n\nIntro paragraph.\n\n- **Status**: Draft\n- **Last Updated**: 2026-03-31\n- **Reference map**: [Guide](guide.md)\n',
        encoding='utf-8',
    )

    assert module._scan_ssot_file(doc_path, tmp_path) == [
        'docs/guides/reference/guide.md:1 missing metadata block'
    ]


def test_scan_ssot_file_rejects_indented_metadata_continuation_lines(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        '# Guide\n\n- **Status**: Draft\n- **Current Authority**: [Guide](guide.md)\n  [Parent](parent.md)\n- **Last Updated**: 2026-03-31\n- **Reference map**: [Guide](guide.md)\n',
        encoding='utf-8',
    )

    assert module._scan_ssot_file(doc_path, tmp_path) == [
        'docs/guides/reference/guide.md:5 metadata block must use single-line "- **Key**:" bullets without indented continuation lines'
    ]


def test_scan_ssot_file_allows_body_bullets_after_metadata_block(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'guides' / 'reference' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        '# Guide\n\n- **Status**: Draft\n- **Last Updated**: 2026-03-31\n- **Reference map**: [Guide](guide.md)\n- Body bullet that belongs to the document body, not metadata.\n  Continued body text.\n',
        encoding='utf-8',
    )

    assert module._scan_ssot_file(doc_path, tmp_path) == []


def test_scan_ssot_file_accepts_updated_field_for_current_adr_layout(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-999-demo.md'

    _write_doc(
        doc_path,
        'ADR-999: Demo',
        [
            '- **Status**: Accepted',
            '- **Updated**: 2026-03-31',
            '- **Reference map**: [ADR Index](../adr-index.md)',
        ],
    )

    assert module._scan_ssot_file(doc_path, tmp_path) == []
