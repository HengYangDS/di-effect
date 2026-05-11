"""Focused tests for format-style TOML array helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.config.format_style.model.toml_arrays as format_style_toml_arrays

# ============================================================================
# Tests
# ============================================================================


def test_line_has_multi_item_inline_array_detects_multiple_entries() -> None:
    assert format_style_toml_arrays.line_has_multi_item_inline_array(
        'extensions = ["gfm", "frontmatter", "tables"]',
        2,
    )


def test_line_has_multi_item_inline_array_handles_commas_inside_string() -> None:
    assert not format_style_toml_arrays.line_has_multi_item_inline_array(
        'item = ["networkx>=2.5,<3.0"]',
        2,
    )
