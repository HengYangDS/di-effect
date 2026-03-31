"""Tests for scripts.checks.check_mermaid_label_len."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_mermaid_label_len

# ============================================================================
# Tests
# ============================================================================


def test_max_visible_segment_len_splits_br_tags():
    value = 'Stage 1 ·<br/>Foundations'
    max_len = check_mermaid_label_len._max_visible_segment_len(value)  # noqa: SLF001
    assert max_len == len('Foundations')


def test_scan_file_flags_plain_long_label(tmp_path):
    path = tmp_path / 'demo.md'
    path.write_text(
        '\n'.join(
            [
                '```mermaid',
                'flowchart LR',
                'A["This is a very very long mermaid label"] --> B["ok"]',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    hits = check_mermaid_label_len._scan_file(path, max_len=18)  # noqa: SLF001
    assert len(hits) == 1


def test_scan_file_allows_wrapped_mermaid_label_segments(tmp_path):
    path = tmp_path / 'demo.md'
    path.write_text(
        '\n'.join(
            [
                '```mermaid',
                'flowchart LR',
                'A["Stage 1 ·<br/>Foundations"] --> B["ok"]',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    hits = check_mermaid_label_len._scan_file(path, max_len=18)  # noqa: SLF001
    assert hits == []


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_mermaid_label_len, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_mermaid_label_len, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_mermaid_label_len._run(  # noqa: SLF001
        check_mermaid_label_len.SimpleNamespace(root='.', max_len=18, paths=[Path('docs')])
    )

    assert exit_code == 0
    assert messages == ['Mermaid label length skipped: no markdown files to check.']


def test_run_emits_failure_report_when_labels_exceed_limit(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'diagram.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('', encoding='utf-8')
    monkeypatch.setattr(check_mermaid_label_len, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_mermaid_label_len,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_mermaid_label_len,
        '_scan_file',
        lambda path, max_len: [(3, 'This is a very very long mermaid label')],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_mermaid_label_len._run(  # noqa: SLF001
        check_mermaid_label_len.SimpleNamespace(root='docs', max_len=18, paths=[Path('docs')])
    )

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Mermaid label length',
                rows=[('Files checked', 1), ('Max label length', 18)],
                issues=[
                    'docs/diagram.md:3 visible segment 38 > 18: This is a very very long mermaid label'
                ],
                hint='shorten long Mermaid labels or add <br/> breaks so each visible segment fits the limit',
                issue_title='Labels',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_mermaid_labels_fit_limit(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'diagram.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('', encoding='utf-8')
    monkeypatch.setattr(check_mermaid_label_len, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_mermaid_label_len,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(check_mermaid_label_len, '_scan_file', lambda path, max_len: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_mermaid_label_len._run(  # noqa: SLF001
        check_mermaid_label_len.SimpleNamespace(root='docs', max_len=18, paths=[Path('docs')])
    )

    assert exit_code == 0
    assert messages == ['Mermaid label length passed: checked 1 markdown file.']
