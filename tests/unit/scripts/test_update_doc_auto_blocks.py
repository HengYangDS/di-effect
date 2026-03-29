"""Tests for scripts.maintenance.update_doc_auto_blocks."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.maintenance import update_doc_auto_blocks as mod

# ============================================================================
# Tests
# ============================================================================


def test_process_auto_blocks_check_ignores_false_positive(monkeypatch, tmp_path: Path) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(mod, '_update_doc_block', lambda *args, **kwargs: doc.as_posix())
    monkeypatch.setattr(mod, '_doc_has_auto_block_drift', lambda *args, **kwargs: False)

    result = mod._process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == 0


def test_process_auto_blocks_check_reports_verified_drift(monkeypatch, tmp_path: Path) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(mod, '_update_doc_block', lambda *args, **kwargs: doc.as_posix())
    monkeypatch.setattr(mod, '_doc_has_auto_block_drift', lambda *args, **kwargs: True)

    result = mod._process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == 1


def test_render_freshness_table_uses_fixed_width_columns() -> None:
    lines = mod._render_freshness_table(
        [
            {
                'path': 'docs/studies/legacy-control-plane-operating-model-v1.md',
                'class': 'core',
                'last_updated': 'missing',
                'age': None,
                'issue': 'missing metadata',
            }
        ]
    )

    assert lines == [
        '',
        '| Path                                                    | Class | Last Updated | Age (days) | Issue            |',
        '| ------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |',
        '| docs/studies/legacy-control-plane-operating-model-v1.md | core  | missing      |            | missing metadata |',
    ]


def test_read_junit_includes_error_count(tmp_path: Path) -> None:
    report = tmp_path / 'junit.xml'
    report.write_text(
        (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuites><testsuite tests="4" failures="1" errors="2" skipped="3" '
            'timestamp="2026-03-25T00:00:00+00:00" /></testsuites>'
        ),
        encoding='utf-8',
    )

    assert mod._read_junit(report) == {  # noqa: SLF001
        'tests': '4',
        'failures': '1',
        'errors': '2',
        'skipped': '3',
        'timestamp': '2026-03-25T00:00:00+00:00',
    }


def test_read_coverage_fail_under_reads_percent_threshold(tmp_path: Path) -> None:
    pyproject = tmp_path / 'pyproject.toml'
    pyproject.write_text(
        '\n'.join(
            [
                '[tool.coverage.report]',
                'fail_under = 95',
                '',
            ]
        ),
        encoding='utf-8',
    )

    assert mod._read_coverage_fail_under(pyproject) == 0.95  # noqa: SLF001


def test_read_summary_returns_status_commit_and_dirty(tmp_path: Path) -> None:
    summary = tmp_path / 'summary.json'
    summary.write_text(
        json.dumps(
            {
                'status': 'failed',
                'run': {
                    'start': '2026-03-10T11:52:23Z',
                    'end': '2026-03-10T11:53:46Z',
                    'git': {'commit': 'd4c5e3ef', 'dirty': 'true'},
                },
                'collection': {'selected': 12, 'deselected': 3, 'total': 15},
            }
        ),
        encoding='utf-8',
    )

    assert mod._read_summary(summary) == {  # noqa: SLF001
        'status': 'failed',
        'start': '2026-03-10T11:52:23Z',
        'end': '2026-03-10T11:53:46Z',
        'report_commit': 'd4c5e3ef',
        'report_dirty': 'true',
        'selected': '12',
        'deselected': '3',
        'total': '15',
    }


def test_format_test_collection_reports_scope_when_available() -> None:
    rendered = mod._format_test_collection(  # noqa: SLF001
        {'selected': '12', 'deselected': '3', 'total': '15'},
        {'tests': '12'},
    )

    assert rendered == 'selected 12, deselected 3, collection total 15'


def test_format_test_collection_reports_unavailable_when_inconsistent() -> None:
    rendered = mod._format_test_collection(  # noqa: SLF001
        {'selected': '0', 'deselected': '0', 'total': '0'},
        {'tests': '1'},
    )

    assert rendered == 'collection summary unavailable'


def test_format_test_evidence_marks_stale_report_commit() -> None:
    rendered = mod._format_test_evidence(  # noqa: SLF001
        {
            'status': 'failed',
            'end': '2026-03-10T11:53:46Z',
            'report_commit': 'd4c5e3ef',
            'report_dirty': 'true',
        },
        'abc12345',
        '2026-03-25T18:10:52.686825+00:00',
    )

    assert rendered.endswith('stale vs current HEAD')


def test_render_status_metrics_reports_threshold_and_report_identity(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        mod,
        '_read_junit',
        lambda _path: {
            'tests': '1',
            'failures': '0',
            'errors': '1',
            'skipped': '0',
            'timestamp': '2026-03-25T18:10:52.686825+00:00',
        },
    )
    monkeypatch.setattr(mod, '_read_coverage', lambda _path: 0.8643)
    monkeypatch.setattr(mod, '_read_coverage_fail_under', lambda _path: 0.95)
    monkeypatch.setattr(
        mod,
        '_read_adr_counts',
        lambda _path: {'total': 36, 'Accepted': 36, 'Draft': 0, 'Superseded': 0},
    )
    monkeypatch.setattr(mod, '_count_packages', lambda _path: 31)
    monkeypatch.setattr(
        mod,
        '_read_python_policy',
        lambda _path: {'min': '3.6', 'max': '3.13', 'default': '3.12'},
    )
    monkeypatch.setattr(
        mod,
        '_read_summary',
        lambda _path: {
            'status': 'failed',
            'start': '2026-03-10T11:52:23Z',
            'end': '2026-03-10T11:53:46Z',
            'report_commit': 'd4c5e3ef',
            'report_dirty': 'true',
            'selected': '0',
            'deselected': '0',
            'total': '0',
        },
    )
    monkeypatch.setattr(mod, '_read_git_head', lambda _root: 'abc12345')

    rendered = mod._render_status_metrics(tmp_path)  # noqa: SLF001

    assert '- Tests (latest junit): 1 total, 0 failed, 1 errors, 0 skipped' in rendered
    assert '- Test collection: collection summary unavailable' in rendered
    assert '- Coverage (line-rate): 86.43% vs fail-under 95.00% (below threshold)' in rendered
    assert (
        '- Test evidence: failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, '
        'current head abc12345, report dirty true, stale vs current HEAD'
    ) in rendered


def test_render_package_inventory_links_to_package_readmes(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-demo'
    package_dir.mkdir(parents=True)
    (package_dir / 'README.md').write_text('# Demo\n', encoding='utf-8')

    rendered = mod._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert (
        '| `di-effect-demo` | [`packages/di-effect-demo`](../../packages/di-effect-demo/README.md) |'
        in rendered
    )


def test_render_package_inventory_links_to_directory_when_readme_missing(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-demo'
    package_dir.mkdir(parents=True)
    (package_dir / 'pyproject.toml').write_text(
        '[project]\nname = "di-effect-demo"\n', encoding='utf-8'
    )

    rendered = mod._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert (
        '| `di-effect-demo` | [`packages/di-effect-demo`](../../packages/di-effect-demo/) |'
        in rendered
    )
