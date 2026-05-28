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
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    _selected_reference_label_paths,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_line_findings_rejects_generic_source_link_label(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([source][ref-1]) for the implementation.']

    findings = _collect_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "source"']


def test_collect_line_findings_rejects_generic_reference_link_label(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([reference][ref-1]) for the target.']

    findings = _collect_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "reference"']


def test_collect_line_findings_accepts_semantic_role_labels(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Use ([implementation][ref-1]) for code.',
        'Use ([proof][ref-2]) for tests.',
        'Use ([authority][ref-3]) for decisions.',
        'Use [SSOT Reference Map][ref-4] for the owner map.',
    ]

    findings = _collect_line_findings(path, lines)

    assert findings == []


def test_collect_line_findings_ignores_domain_source_words_and_fences(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Treat Tao as the source of truth.',
        '- **Reference map**: [Guide Index](README.md)',
        'The literal `([source][ref-*])` demonstrates the rejected pattern.',
        'The literal `([reference][ref-*])` demonstrates another rejected pattern.',
        '```markdown',
        '([source][ref-1])',
        '([reference][ref-2])',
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


def test_default_selection_scans_live_governed_markdown_outside_docs(
    tmp_path: Path,
) -> None:
    docs_path = tmp_path / 'docs' / 'guide.md'
    specs_path = tmp_path / 'openspec' / 'specs' / 'proof' / 'spec.md'
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / 'old' / 'spec.md'
    docs_path.parent.mkdir(parents=True)
    specs_path.parent.mkdir(parents=True)
    archive_path.parent.mkdir(parents=True)
    docs_path.write_text('Docs ([source][ref-1]) link.\n', encoding='utf-8')
    specs_path.write_text('Spec ([source][ref-2]) link.\n', encoding='utf-8')
    archive_path.write_text('Archive ([source][ref-3]) link.\n', encoding='utf-8')

    selected_paths = _selected_reference_label_paths(None, root=tmp_path)
    findings = _collect_reference_label_findings(selected_paths)

    assert findings == [
        f'{docs_path}:1: replace generic link label "source"',
        f'{specs_path}:1: replace generic link label "source"',
    ]
