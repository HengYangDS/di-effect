"""Tests for scripts.maintenance.normalize_mermaid_long_labels."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import normalize_mermaid_long_labels

# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_wraps_long_mermaid_labels():
    lines = [
        '```mermaid',
        'flowchart LR',
        'A["This is a very very long mermaid label"] --> B["ok"]',
        '```',
    ]
    normalized, changed, rewrites = normalize_mermaid_long_labels._normalize_lines(  # noqa: SLF001
        lines,
        max_segment_len=12,
    )
    assert changed is True
    assert rewrites == 1
    assert '<br/>' in normalized[2]


def test_normalize_lines_skips_non_mermaid_content():
    lines = [
        'A["This is a very very long mermaid label"]',
    ]
    normalized, changed, rewrites = normalize_mermaid_long_labels._normalize_lines(  # noqa: SLF001
        lines,
        max_segment_len=12,
    )
    assert normalized == lines
    assert changed is False
    assert rewrites == 0


def test_normalize_label_text_keeps_urls():
    value = 'https://example.com/some/very/long/path'
    normalized = normalize_mermaid_long_labels._normalize_label_text(  # noqa: SLF001
        value,
        max_segment_len=8,
    )
    assert normalized == value


def test_normalize_label_text_respects_existing_breaks_when_within_limit():
    value = 'Short<br/>Label'
    normalized = normalize_mermaid_long_labels._normalize_label_text(  # noqa: SLF001
        value,
        max_segment_len=8,
    )
    assert normalized == value
