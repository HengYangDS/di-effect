"""Tests for markdown reference-label validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    _collect_line_findings,
)
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    _collect_reference_label_findings,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_line_findings_rejects_generic_source_link_label(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([source][ref-1]) for the implementation.']

    findings = _collect_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "source"']


def test_collect_line_findings_accepts_semantic_role_labels(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Use ([implementation][ref-1]) for code.',
        'Use ([proof][ref-2]) for tests.',
        'Use ([authority][ref-3]) for decisions.',
    ]

    findings = _collect_line_findings(path, lines)

    assert findings == []


def test_collect_line_findings_ignores_domain_source_words_and_fences(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Treat Tao as the source of truth.',
        'The literal `([source][ref-*])` demonstrates the rejected pattern.',
        '```markdown',
        '([source][ref-1])',
        '```',
        'Configure `--source-provider` when needed.',
    ]

    findings = _collect_line_findings(path, lines)

    assert findings == []


def test_collect_reference_label_findings_skips_archive_paths(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'dec' / 'archive' / 'record.md'
    path.parent.mkdir(parents=True)
    path.write_text('Historical ([source][ref-1]) link.\n', encoding='utf-8')

    findings = _collect_reference_label_findings([path])

    assert findings == []
