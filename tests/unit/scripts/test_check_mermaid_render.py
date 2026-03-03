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


def test_strip_inline_default_renderer_removes_override_only():
    block = (
        '%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre"}, "theme": "base"}}%%\n'
        'flowchart LR\n'
        'A --> B'
    )
    stripped = check_mermaid_render._strip_inline_default_renderer(block)  # noqa: SLF001
    assert '"defaultRenderer"' not in stripped
    assert '"curve"' in stripped
    assert '"theme"' in stripped


def test_strip_inline_default_renderer_removes_empty_init_line():
    block = '%%{init: {"flowchart": {"defaultRenderer": "elk"}}}%%\nflowchart LR\nA --> B'
    stripped = check_mermaid_render._strip_inline_default_renderer(block)  # noqa: SLF001
    assert stripped.startswith('flowchart LR')
