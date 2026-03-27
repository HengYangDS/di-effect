"""Tests for scripts.checks.check_markdown_format."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_markdown_format

# ============================================================================
# Tests
# ============================================================================


def test_check_code_blocks_allows_myst_toctree_fence():
    errors = check_markdown_format._check_code_blocks(  # noqa: SLF001
        [
            '# Title',
            '',
            '```{toctree}',
            'child-doc',
            '```',
        ],
        Path('docs/architecture/architecture-layers.md'),
    )

    assert errors == []


def test_check_code_blocks_rejects_unknown_fence_language():
    path = Path('docs/example.md')
    errors = check_markdown_format._check_code_blocks(  # noqa: SLF001
        [
            '# Title',
            '',
            '```unknown-directive',
            'value',
            '```',
        ],
        path,
    )

    assert errors == [f'{path}:3 unsupported code fence language "unknown-directive"']
