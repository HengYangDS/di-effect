"""Tests for fenced-block behavior in scripts.checks.check_doc_contracts."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_doc_contracts as module

# ============================================================================
# Tests
# ============================================================================


def test_heading_stats_ignore_fenced_code_headings():
    text = '\n'.join(
        [
            '# Real Title',
            '',
            '## Real Section',
            '',
            '```bash',
            '# fake h1 in code',
            '## fake h2 in code',
            '###### fake h6 in code',
            '```',
        ]
    )
    h1_count, max_level = module._heading_stats(text)  # noqa: SLF001
    assert h1_count == 1
    assert max_level == 2


def test_extract_fields_ignore_fenced_metadata_like_lines():
    text = '\n'.join(
        [
            '- **Status**: Active',
            '',
            '```md',
            '- **Last Updated**: 2026-03-10',
            '- **Reference map**: ignored',
            '```',
        ]
    )
    fields = module._extract_fields(text)  # noqa: SLF001
    assert fields == ['Status']
