"""Tests for scripts.checks.check_markdown_line_breaks."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_markdown_line_breaks

# ============================================================================
# Tests
# ============================================================================


def test_compact_metric_line_flags_three_labels():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        'README.md',
        10,
    )
    assert len(issues) == 1
    assert 'packs 3 bold metric labels' in issues[0]


def test_compact_metric_line_ignores_two_labels():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '**Problem**: Missing cache **Solution**: Add cache',
        'README.md',
        12,
    )
    assert issues == []


def test_compact_metric_line_ignores_list_item():
    issues = check_markdown_line_breaks._check_compact_metric_line(  # noqa: SLF001
        '- **Total**: 1 **Coverage**: 100% **Quality**: Stable',
        'README.md',
        22,
    )
    assert issues == []
