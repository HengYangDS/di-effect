"""Tests for scripts.maintenance.normalize_markdown_compact_metrics."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import normalize_markdown_compact_metrics

# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_splits_compact_metrics():
    lines = [
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        '',
    ]
    normalized, changed, rewrites = normalize_markdown_compact_metrics._normalize_lines(  # noqa: SLF001
        lines,
        min_labels=3,
    )
    assert changed is True
    assert rewrites == 1
    assert normalized[:3] == [
        '- **Total Examples**: 39',
        '- **Test Coverage**: 100%',
        '- **Quality**: Production',
    ]


def test_normalize_lines_skips_fenced_blocks():
    lines = [
        '```mermaid',
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        '```',
    ]
    normalized, changed, rewrites = normalize_markdown_compact_metrics._normalize_lines(  # noqa: SLF001
        lines,
        min_labels=3,
    )
    assert changed is False
    assert rewrites == 0
    assert normalized == lines
