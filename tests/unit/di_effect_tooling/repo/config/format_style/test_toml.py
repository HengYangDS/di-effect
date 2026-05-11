"""Focused tests for format-style TOML formatter helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.config.format_style.engines.toml as format_style_toml

# ============================================================================
# Tests
# ============================================================================


def test_check_taplo_style_consistency_reports_width_mismatch() -> None:
    issues = []
    format_style_toml.check_taplo_style_consistency(
        issues,
        {'indent': 2, 'column_width': 100, 'final_newline': True, 'newline': 'lf'},
        {'reorder_keys': False, 'allowed_blank_lines': 1},
        {
            'formatting': {
                'indent_string': '  ',
                'column_width': 120,
                'trailing_newline': True,
                'crlf': False,
                'reorder_keys': False,
                'allowed_blank_lines': 1,
            }
        },
    )

    assert 'taplo column_width must match format-style.toml [global.column_width]' in issues


def test_check_taplo_style_consistency_reports_toml_policy_mismatch() -> None:
    issues = []
    format_style_toml.check_taplo_style_consistency(
        issues,
        {'indent': 2, 'column_width': 100, 'final_newline': True, 'newline': 'lf'},
        {'reorder_keys': False, 'allowed_blank_lines': 1},
        {
            'formatting': {
                'indent_string': '    ',
                'column_width': 100,
                'trailing_newline': False,
                'crlf': True,
                'reorder_keys': True,
                'allowed_blank_lines': 2,
            }
        },
    )

    assert 'taplo indent_string must match format-style.toml [global.indent]' in issues
    assert 'taplo trailing_newline must match format-style.toml [global.final_newline]' in issues
    assert 'taplo crlf must match .config/lint/toml/format-style.toml [global.newline]' in issues
    assert 'taplo reorder_keys must match format-style.toml [toml.reorder_keys]' in issues
    assert (
        'taplo allowed_blank_lines must match format-style.toml [toml.allowed_blank_lines]'
        in issues
    )
