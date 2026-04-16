"""Tests for scripts.maintenance.update_doc_auto_blocks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.maintenance import update_doc_auto_blocks as mod
from tests._json import write_json_mapping_file
from tests._toml import write_toml_mapping_text_file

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
    entry = {
        'path': 'docs/studies/archive/control-plane-operating-model-v1.md',
        'class': 'core',
        'last_updated': 'missing',
        'age': None,
        'issue': 'missing metadata',
    }
    lines = mod._render_freshness_table([entry])
    headers = ['Path', 'Class', 'Last Updated', 'Age (days)', 'Issue']
    row = [
        str(entry['path']),
        str(entry['class']),
        str(entry['last_updated']),
        '',
        str(entry['issue']),
    ]
    widths = [max(len(headers[idx]), len(row[idx])) for idx in range(len(headers))]

    assert lines == [
        '',
        mod._format_markdown_row(headers, widths),
        mod._format_markdown_row(['-' * width for width in widths], widths),
        mod._format_markdown_row(row, widths),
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
    write_toml_mapping_text_file(
        pyproject,
        '\n'.join(
            [
                '[tool.coverage.report]',
                'fail_under = 95',
                '',
            ]
        ),
    )

    assert mod._read_coverage_fail_under(pyproject) == 0.95  # noqa: SLF001


def test_read_python_policy_reads_shared_python_policy(tmp_path: Path) -> None:
    pyproject = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(
        pyproject,
        '\n'.join(
            [
                '[tool.di_effect.python]',
                'min = "3.10"',
                'max = "3.13"',
                'default = "3.12"',
            ]
        )
        + '\n',
    )

    assert mod._read_python_policy(pyproject) == {  # noqa: SLF001
        'min': '3.10',
        'max': '3.13',
        'default': '3.12',
    }


def test_read_summary_returns_status_commit_and_dirty(tmp_path: Path) -> None:
    summary = tmp_path / 'summary.json'
    write_json_mapping_file(
        summary,
        {
            'status': 'failed',
            'run': {
                'start': '2026-03-10T11:52:23Z',
                'end': '2026-03-10T11:53:46Z',
                'git': {'commit': 'd4c5e3ef', 'dirty': 'true'},
            },
            'collection': {'selected': 12, 'deselected': 3, 'total': 15},
        },
        indent=None,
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


def test_format_test_evidence_omits_checkout_head() -> None:
    rendered = mod._format_test_evidence(  # noqa: SLF001
        {
            'status': 'failed',
            'end': '2026-03-10T11:53:46Z',
            'report_commit': 'd4c5e3ef',
            'report_dirty': 'true',
        },
        '2026-03-25T18:10:52.686825+00:00',
    )

    assert rendered == 'failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, report dirty true'


def test_format_test_evidence_suppresses_ephemeral_end_without_report_identity() -> None:
    rendered = mod._format_test_evidence(  # noqa: SLF001
        {
            'status': 'unknown',
            'end': '2026-04-16T17:57:00.558309+08:00',
            'report_commit': '',
            'report_dirty': '',
        },
        '2026-04-16T09:57:00.558309+00:00',
    )

    assert rendered == 'unknown, end unknown, report commit unknown, report dirty unknown'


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
    rendered = mod._render_status_metrics(tmp_path)  # noqa: SLF001

    assert '- Tests (latest junit): 1 total, 0 failed, 1 errors, 0 skipped' in rendered
    assert '- Test collection: collection summary unavailable' in rendered
    assert '- Coverage (line-rate): 86.43% vs fail-under 95.00% (below threshold)' in rendered
    assert (
        '- Test evidence: failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, '
        'report dirty true'
    ) in rendered


def test_render_status_metrics_suppresses_ephemeral_test_reports_without_identity(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        mod,
        '_read_junit',
        lambda _path: {
            'tests': '7148',
            'failures': '0',
            'errors': '0',
            'skipped': '5',
            'timestamp': '2026-04-16T09:57:00.558309+00:00',
        },
    )
    monkeypatch.setattr(mod, '_read_coverage', lambda _path: 0.9725)
    monkeypatch.setattr(mod, '_read_coverage_fail_under', lambda _path: 0.95)
    monkeypatch.setattr(
        mod,
        '_read_adr_counts',
        lambda _path: {'total': 40, 'Accepted': 40, 'Draft': 0, 'Superseded': 0},
    )
    monkeypatch.setattr(mod, '_count_packages', lambda _path: 13)
    monkeypatch.setattr(
        mod,
        '_read_python_policy',
        lambda _path: {'min': '3.6', 'max': '3.13', 'default': '3.12'},
    )
    monkeypatch.setattr(
        mod,
        '_read_summary',
        lambda _path: {
            'status': 'passed',
            'start': '2026-04-16T09:50:00.000000+00:00',
            'end': '2026-04-16T09:57:00.558309+00:00',
            'report_commit': '',
            'report_dirty': '',
            'selected': '7148',
            'deselected': '0',
            'total': '7148',
        },
    )

    rendered = mod._render_status_metrics(tmp_path)  # noqa: SLF001

    assert (
        '- Tests (latest junit): unknown total, unknown failed, unknown errors, unknown skipped'
        in rendered
    )
    assert '- Test collection: collection summary unavailable' in rendered
    assert '- Coverage (line-rate): unknown vs fail-under 95.00% (threshold unknown)' in rendered
    assert (
        '- Test evidence: unknown, end unknown, report commit unknown, report dirty unknown'
        in rendered
    )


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
    write_toml_mapping(package_dir / 'pyproject.toml', {'project': {'name': 'di-effect-demo'}})

    rendered = mod._render_package_inventory(  # noqa: SLF001
        tmp_path,
        doc_path=Path('docs/architecture/framework-overview.md'),
    )

    assert (
        '| `di-effect-demo` | [`packages/di-effect-demo`](../../packages/di-effect-demo/) |'
        in rendered
    )
