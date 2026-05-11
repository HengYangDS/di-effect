"""Focused tests for format-style principle helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.config.format_style.model.principles as format_style_principles

# ============================================================================
# Tests
# ============================================================================


def test_check_principle_consistency_reports_tiered_line_width_violation() -> None:
    issues = []
    format_style_principles.check_principle_consistency(
        issues,
        style_principles={'tiered_line_width': True},
        style_global={'column_width': 120},
        style_toml={},
        style_json={},
        style_yaml={'line_length': 100},
        style_markdown={'line_length': 110},
    )
    assert (
        'principles.tiered_line_width requires markdown.line_length <= '
        'global.column_width <= yaml.line_length' in issues
    )


def test_check_principle_consistency_reports_deterministic_list_violation() -> None:
    issues = []
    format_style_principles.check_principle_consistency(
        issues,
        style_principles={'deterministic_lists': True},
        style_global={},
        style_toml={},
        style_json={},
        style_yaml={},
        style_markdown={'ordered_list_style': 'ordered', 'unordered_list_style': 'asterisk'},
    )
    assert 'principles.deterministic_lists requires markdown.ordered_list_style = "one"' in issues
    assert (
        'principles.deterministic_lists requires markdown.unordered_list_style = "dash"' in issues
    )
