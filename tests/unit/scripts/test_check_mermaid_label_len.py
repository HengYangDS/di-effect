"""Tests for scripts.checks.check_mermaid_label_len."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_mermaid_label_len

# ============================================================================
# Tests
# ============================================================================


def test_max_visible_segment_len_splits_br_tags():
    value = 'Stage 1 ·<br/>Foundations'
    max_len = check_mermaid_label_len._max_visible_segment_len(value)  # noqa: SLF001
    assert max_len == len('Foundations')


def test_scan_file_flags_plain_long_label(tmp_path):
    path = tmp_path / 'demo.md'
    path.write_text(
        '\n'.join(
            [
                '```mermaid',
                'flowchart LR',
                'A["This is a very very long mermaid label"] --> B["ok"]',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    hits = check_mermaid_label_len._scan_file(path, max_len=18)  # noqa: SLF001
    assert len(hits) == 1


def test_scan_file_allows_wrapped_mermaid_label_segments(tmp_path):
    path = tmp_path / 'demo.md'
    path.write_text(
        '\n'.join(
            [
                '```mermaid',
                'flowchart LR',
                'A["Stage 1 ·<br/>Foundations"] --> B["ok"]',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    hits = check_mermaid_label_len._scan_file(path, max_len=18)  # noqa: SLF001
    assert hits == []
