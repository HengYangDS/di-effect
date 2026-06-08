"""Tests for documentation freshness runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.signals.freshness as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _policy(tmp_path: Path) -> Path:
    path = tmp_path / 'governance.toml'
    write_toml_text_file(
        path,
        '[doc_classes.core]\npatterns = ["docs/**/*.md"]\nmax_age_days = 30\nmetadata_field = "Last Updated"\nmetadata_required = true',
    )
    return path


def _args(**overrides: object) -> object:
    payload = {
        'governance_config': '',
        'changed_only': False,
        'base': None,
        'head': None,
        'propose_archive': False,
        'paths': [],
    }
    payload.update(overrides)
    return TestNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_collect_freshness_rows_reports_stale_and_missing_metadata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale = tmp_path / 'docs' / 'stale.md'
    stale.parent.mkdir(parents=True)
    stale.write_text('# Stale\n\n- **Last Updated**: 2026-01-01\n', encoding='utf-8')
    missing = tmp_path / 'docs' / 'missing.md'
    missing.write_text('# Missing\n', encoding='utf-8')
    current = tmp_path / 'docs' / 'current.md'
    current.write_text('# Current\n\n- **Last Updated**: 2026-02-20\n', encoding='utf-8')
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 3, 1))
    classes = module._load_doc_classes(  # noqa: SLF001
        module._load_governance_policy(tmp_path, _policy(tmp_path))  # noqa: SLF001
    )

    rows = module._collect_freshness_rows(  # noqa: SLF001
        tmp_path,
        [stale, missing, current],
        classes,
    )

    assert [row.path for row in rows] == ['docs/missing.md', 'docs/stale.md']
    assert [row.issue for row in rows] == ['missing metadata', 'stale age']


def test_collect_freshness_report_rows_reuses_full_scope_policy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale = tmp_path / 'docs' / 'stale.md'
    stale.parent.mkdir(parents=True)
    stale.write_text('# Stale\n\n- **Last Updated**: 2026-01-01\n', encoding='utf-8')
    current = tmp_path / 'docs' / 'current.md'
    current.write_text('# Current\n\n- **Last Updated**: 2026-02-20\n', encoding='utf-8')
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 3, 1))

    rows = module.collect_freshness_report_rows(
        tmp_path,
        governance_config=_policy(tmp_path),
    )

    assert rows == [
        {
            'path': 'docs/stale.md',
            'class': 'core',
            'metadata_field': 'Last Updated',
            'last_updated': '2026-01-01',
            'age_days': 59,
            'max_age_days': 30,
            'issue': 'stale age',
        }
    ]


def test_collect_freshness_rows_skips_archived_docs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    archived = tmp_path / 'docs' / 'archived.md'
    archived.parent.mkdir(parents=True)
    archived.write_text(
        '# Archived\n\n- **Status**: Archived\n- **Last Updated**: 2026-01-01\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 3, 1))
    classes = module._load_doc_classes(  # noqa: SLF001
        module._load_governance_policy(tmp_path, _policy(tmp_path))  # noqa: SLF001
    )

    rows = module._collect_freshness_rows(tmp_path, [archived], classes)  # noqa: SLF001

    assert rows == []


def test_collect_freshness_rows_prefers_markdown_status_over_frontmatter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    archived = tmp_path / 'docs' / 'archived.md'
    archived.parent.mkdir(parents=True)
    archived.write_text(
        '---\nStatus: stable\n---\n\n# Archived\n\n- **Status**: Archived\n- **Last Updated**: 2026-01-01',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 3, 1))
    classes = module._load_doc_classes(  # noqa: SLF001
        module._load_governance_policy(tmp_path, _policy(tmp_path))  # noqa: SLF001
    )

    rows = module._collect_freshness_rows(tmp_path, [archived], classes)  # noqa: SLF001

    assert rows == []


def test_run_writes_archive_candidates_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale = tmp_path / 'docs' / 'stale.md'
    stale.parent.mkdir(parents=True)
    stale.write_text('# Stale\n\n- **Last Updated**: 2026-01-01\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 3, 1))

    exit_code = module.run(
        _args(
            governance_config=_policy(tmp_path).as_posix(),
            propose_archive=True,
            paths=[Path('docs/stale.md')],
        )
    )
    payload = load_json_mapping_file(tmp_path / module.ARCHIVE_CANDIDATES_REPORT)

    assert exit_code == 1
    assert payload['summary']['selected'] == 1
    assert payload['summary']['candidates'] == 1
    assert payload['candidates'][0]['path'] == 'docs/stale.md'


def test_selected_freshness_paths_uses_changed_scope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale = tmp_path / 'docs' / 'stale.md'
    stale.parent.mkdir(parents=True)
    stale.write_text('# Stale\n\n- **Last Updated**: 2026-01-01\n', encoding='utf-8')
    ignored = tmp_path / 'README.md'
    ignored.write_text('# Root\n', encoding='utf-8')
    classes = module._load_doc_classes(  # noqa: SLF001
        module._load_governance_policy(tmp_path, _policy(tmp_path))  # noqa: SLF001
    )
    monkeypatch.setattr(
        module,
        'resolve_changed_scope_paths',
        lambda *_args, **_kwargs: ('docs/stale.md', 'README.md'),
    )

    paths = module._selected_freshness_paths(  # noqa: SLF001
        tmp_path,
        _args(changed_only=True),
        classes,
    )

    assert paths == [stale]


def test_match_doc_class_prefers_specific_patterns(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'guides' / 'usage' / 'example.md'
    path.parent.mkdir(parents=True)
    path.write_text('# Example\n', encoding='utf-8')
    classes = (
        module._DocClass(  # noqa: SLF001
            name='core',
            patterns=('docs/**',),
            max_age_days=90,
            metadata_field='Last Updated',
            metadata_required=True,
        ),
        module._DocClass(  # noqa: SLF001
            name='guide',
            patterns=('docs/guides/**/*.md',),
            max_age_days=180,
            metadata_field='Last Updated',
            metadata_required=True,
        ),
    )

    doc_class = module._match_doc_class(path, classes, tmp_path)  # noqa: SLF001

    assert doc_class is not None
    assert doc_class.name == 'guide'


def test_read_metadata_date_reads_frontmatter_scalar(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'adr.md'
    path.parent.mkdir(parents=True)
    path.write_text(
        '---\nrecord_reviewed: 2026-05-13\n---\n\n# ADR',
        encoding='utf-8',
    )

    assert module._read_metadata_date(path, 'record_reviewed') == date(2026, 5, 13)  # noqa: SLF001
