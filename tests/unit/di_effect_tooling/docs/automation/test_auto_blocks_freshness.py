"""Tests for docs auto-block freshness runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.auto_blocks.freshness as auto_blocks_freshness

# ============================================================================
# Tests
# ============================================================================


def test_render_doc_freshness_audit_reports_stale_and_missing_docs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    stale_doc = tmp_path / 'docs' / 'architecture' / 'overview.md'
    stale_doc.parent.mkdir(parents=True, exist_ok=True)
    stale_doc.write_text(
        '# Overview\n\n- **Last Updated**: 2026-01-01\n',
        encoding='utf-8',
    )
    missing_doc = tmp_path / 'docs' / 'guides' / 'guide.md'
    missing_doc.parent.mkdir(parents=True, exist_ok=True)
    missing_doc.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(auto_blocks_freshness, 'utc_today', lambda: date(2026, 3, 1))

    rendered = auto_blocks_freshness.render_doc_freshness_audit(
        tmp_path,
        {
            'doc_classes': {
                'architecture': {
                    'patterns': ['docs/architecture/*.md'],
                    'max_age_days': 30,
                    'metadata_field': 'Last Updated',
                    'metadata_required': True,
                },
                'guides': {
                    'patterns': ['docs/guides/*.md'],
                    'max_age_days': 30,
                    'metadata_field': 'Last Updated',
                    'metadata_required': True,
                },
            }
        },
    )

    assert '- Governed docs: 2' in rendered
    assert '- Stale (age): 1' in rendered
    assert '- Missing metadata: 1' in rendered
    assert 'docs/guides/guide.md' in rendered
    assert 'docs/architecture/overview.md' in rendered


def test_render_freshness_table_uses_fixed_width_columns() -> None:
    lines = auto_blocks_freshness._render_freshness_table(  # noqa: SLF001
        [
            {
                'path': 'docs/studies/archive/control-plane-operating-model-v1.md',
                'class': 'core',
                'last_updated': 'missing',
                'age': None,
                'issue': 'missing metadata',
            }
        ]
    )

    assert lines == [
        '',
        '| Path                                                     | Class | Last Updated | Age (days) | Issue            |',
        '| -------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |',
        '| docs/studies/archive/control-plane-operating-model-v1.md | core  | missing      |            | missing metadata |',
    ]


def test_render_freshness_table_escapes_underscores() -> None:
    lines = auto_blocks_freshness._render_freshness_table(  # noqa: SLF001
        [
            {
                'path': 'docs/_generated/quality_tooling_inventory.md',
                'class': 'generated_docs',
                'last_updated': 'missing',
                'age': None,
                'issue': 'missing metadata',
            }
        ]
    )

    assert 'docs/\\_generated/quality\\_tooling\\_inventory.md' in lines[-1]
    assert 'generated\\_docs' in lines[-1]


def test_match_doc_class_uses_repo_relative_path_semantics(tmp_path: Path) -> None:
    direct = tmp_path / 'docs' / 'guide.md'
    nested = tmp_path / 'docs' / 'guides' / 'guide.md'
    classes = (
        auto_blocks_freshness._DocClass(  # noqa: SLF001
            name='direct',
            patterns=('docs/*',),
            max_age_days=30,
            metadata_field='Last Updated',
            metadata_required=True,
        ),
        auto_blocks_freshness._DocClass(  # noqa: SLF001
            name='nested',
            patterns=('docs/*/*.md',),
            max_age_days=30,
            metadata_field='Last Updated',
            metadata_required=True,
        ),
    )

    assert auto_blocks_freshness._match_doc_class(direct, classes, tmp_path) == classes[0]  # noqa: SLF001
    assert auto_blocks_freshness._match_doc_class(nested, classes, tmp_path) == classes[1]  # noqa: SLF001
