"""Tests for scripts.checks.check_mermaid_render."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_mermaid_render

# ============================================================================
# Tests
# ============================================================================


def test_has_legacy_neutral_theme_detects_neutral_inline_init():
    block = '%%{init: {"theme": "neutral"}}%%\nflowchart LR\nA --> B'
    assert check_mermaid_render._has_legacy_neutral_theme(block) is True  # noqa: SLF001


def test_has_legacy_neutral_theme_ignores_base_inline_init():
    block = '%%{init: {"theme": "base"}}%%\nflowchart LR\nA --> B'
    assert check_mermaid_render._has_legacy_neutral_theme(block) is False  # noqa: SLF001
