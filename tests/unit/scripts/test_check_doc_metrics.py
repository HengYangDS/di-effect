"""Tests for scripts.checks.check_doc_metrics."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from scripts.checks import check_doc_metrics as module
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text

# ============================================================================
# Helpers
# ============================================================================


def _seed_docs(root: Path) -> None:
    docs_root = root / 'docs'
    docs_root.mkdir(parents=True, exist_ok=True)
    (docs_root / 'guide.md').write_text(
        '\n'.join(
            [
                '# Guide',
                '- **Status**: active',
                '- **Date**: 2026-03-29',
                '- **Version**: 1.0',
                'Reference map:',
                '[Internal](guide.md)',
                '[External](https://example.com)',
                '[Anchor](#guide)',
                '## Details',
            ]
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_emits_error_when_docs_dir_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.sys, 'argv', ['check_doc_metrics.py'])
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module.main()

    assert exit_code == 2
    assert messages == ['Doc metrics error: docs directory not found: docs.']


def test_main_emits_human_report_and_success(monkeypatch, tmp_path: Path):
    reports = []
    messages = []
    _seed_docs(tmp_path)
    metrics_path = tmp_path / module.DOC_METRICS_METRICS_PATH
    metrics_path_label = module.DOC_METRICS_METRICS_PATH

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.sys, 'argv', ['check_doc_metrics.py'])
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    expected_report = render_report(
        'Documentation metrics',
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'generated'),
                    ('Metrics file', metrics_path_label),
                    ('Total documents', 1),
                    ('SSOT docs', 1),
                    ('Research docs', 0),
                    ('README files', 0),
                    ('Documentation health', 'excellent'),
                    ('Oversized docs', 0),
                ],
            ),
            render_section(
                'File counts',
                rows=[
                    ('Markdown files', 1),
                    ('reStructuredText files', 0),
                    ('SSOT docs', 1),
                    ('Research docs', 0),
                    ('README files', 0),
                ],
            ),
            render_section(
                'Size distribution',
                rows=[
                    ('Documents measured', 1),
                    ('Total lines', 9),
                    ('Average', '9.0 lines'),
                    ('Median', '9 lines'),
                    ('Range', '9-9 lines'),
                    ('Under soft threshold', '1 docs (100.0%)'),
                    ('Soft to hard threshold', '0 docs (0.0%)'),
                    ('Over hard threshold', '0 docs (0.0%)'),
                ],
            ),
            render_section(
                'Metadata coverage',
                rows=[
                    ('Documents checked', 1),
                    ('Status field', '1/1 (100.0%)'),
                    ('Date field', '1/1 (100.0%)'),
                    ('Version field', '1/1'),
                    ('Reference map', '1/1 (100.0%)'),
                ],
            ),
            render_section(
                'Link analysis',
                rows=[
                    ('Total links', 3),
                    ('Internal links', 1),
                    ('External links', 1),
                    ('Anchor links', 1),
                    ('Average links per doc', '3.0'),
                ],
            ),
            render_section(
                'Heading distribution',
                rows=[
                    ('Total headings', 2),
                    ('Average headings per doc', '2.0'),
                ],
                bullets=['H1: 1', 'H2: 1'],
            ),
            render_section(
                'Quality indicators',
                rows=[
                    ('Overall health', 'excellent'),
                    ('Size compliance', '100.0%'),
                    ('Metadata completeness', '100.0%'),
                    ('Oversized docs', 0),
                ],
            ),
            render_section(
                'Largest documents',
                bullets=['docs/guide.md (9 lines)'],
            ),
            render_section(
                'Hint',
                bullets=[
                    'use --json when a machine consumer needs a pure JSON payload from this command'
                ],
            ),
        ],
    )

    assert exit_code == 0
    assert reports == [(expected_report, {})]
    assert messages == ['Doc metrics passed: saved metrics to {0}.'.format(metrics_path_label)]
    assert metrics_path.exists()
    assert load_json_mapping_file(metrics_path)['largest_documents'] == [
        {'lines': 9, 'path': 'docs/guide.md'}
    ]


def test_main_emits_pure_json_when_requested(monkeypatch, tmp_path: Path, capsys):
    reports = []
    _seed_docs(tmp_path)
    metrics_path = tmp_path / module.DOC_METRICS_METRICS_PATH

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.sys, 'argv', ['check_doc_metrics.py', '--json'])
    monkeypatch.setenv('DI_EFFECT_LOG_JSON', '1')
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()
    captured = capsys.readouterr()

    assert exit_code == 0
    assert reports == []
    assert captured.err == ''
    assert parse_json_mapping_text(captured.out) == load_json_mapping_file(metrics_path)
    assert captured.out == metrics_path.read_text(encoding='utf-8')
