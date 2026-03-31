"""Policy tests for scripts.checks.check_doc_freshness."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_doc_freshness as module

# ============================================================================
# Tests
# ============================================================================


def test_generated_doc_class_can_skip_last_updated(monkeypatch, tmp_path):
    doc = tmp_path / 'docs' / '_generated' / 'report.md'
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text('# Generated Report\n\n- Metric: 1\n', encoding='utf-8')

    classes = [
        module._DocClass(  # noqa: SLF001
            name='generated',
            patterns=('docs/_generated/*.md',),
            max_age_days=0,
            metadata_field='Last Updated',
            metadata_required=False,
        ),
        module._DocClass(  # noqa: SLF001
            name='core',
            patterns=('docs/**',),
            max_age_days=90,
            metadata_field='Last Updated',
            metadata_required=True,
        ),
    ]
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    failures, stale_details = module._check_docs([doc], classes)  # noqa: SLF001

    assert failures == []
    assert stale_details == []


def test_generated_doc_class_matches_before_core(tmp_path):
    policy = {
        'doc_classes': {
            'generated': {
                'patterns': ['docs/_generated/*.md'],
                'max_age_days': 0,
                'metadata_field': 'Last Updated',
                'metadata_required': False,
            },
            'core': {
                'patterns': ['docs/**'],
                'max_age_days': 90,
                'metadata_field': 'Last Updated',
                'metadata_required': True,
            },
        }
    }
    classes = module._load_doc_classes(policy)  # noqa: SLF001
    doc = tmp_path / 'docs' / '_generated' / 'report.md'
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text('# Generated Report\n', encoding='utf-8')

    matched = module._match_doc_class(doc, classes, tmp_path)  # noqa: SLF001

    assert matched is not None
    assert matched.name == 'generated'
