"""Tests for scripts.checks.check_markdown_format_idempotence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_markdown_format_idempotence

# ============================================================================
# Tests
# ============================================================================


def test_protect_restore_math_blocks_roundtrip():
    text = 'A\n\n$$\na = b + c\n$$\n\nB\n'
    protected, blocks = check_markdown_format_idempotence._protect_math_blocks(text)  # noqa: SLF001
    restored = check_markdown_format_idempotence._restore_math_blocks(protected, blocks)  # noqa: SLF001
    assert restored == text


def test_is_idempotent_for_basic_markdown(tmp_path: Path):
    path = tmp_path / 'sample.md'
    path.write_text(
        '# Header\n\n```python\nfrom typing import Any\n\n\nclass X:\n    pass\n```\n',
        encoding='utf-8',
    )

    assert check_markdown_format_idempotence._is_idempotent(path=path, config_dir=None)  # noqa: SLF001
