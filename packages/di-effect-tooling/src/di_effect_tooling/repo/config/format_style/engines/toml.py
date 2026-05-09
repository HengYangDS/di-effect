"""TOML formatter checks for config format-style policy.

Responsibility: compare taplo settings to the tracked format-style SSOT.
Usage: import formatter-specific checks from the format-style runtime and tests.
Boundary: pure payload validation only; no filesystem reads.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.config.format_style.engines.loading import bool_value
from di_effect_tooling.repo.config.format_style.engines.loading import indent_size
from di_effect_tooling.repo.config.format_style.engines.loading import int_value
from di_effect_tooling.repo.config.format_style.engines.loading import table
from di_effect_tooling.repo.config.format_style.model.comparisons import check_taplo_newline_mode

# ============================================================================
# Types and Constants
# ============================================================================

_TAPLO_BOOL_KEYS = (
    'reorder_keys',
    'align_entries',
    'trailing_comma',
    'array_trailing_comma',
    'array_auto_expand',
    'array_auto_collapse',
    'compact_arrays',
    'compact_inline_tables',
    'inline_table_expand',
)
_TAPLO_INT_KEYS = ('allowed_blank_lines',)

# ============================================================================
# Public API
# ============================================================================


def check_taplo_style_consistency(
    issues: list,
    style_global: dict,
    style_toml: dict,
    taplo_payload: object,
) -> None:
    """Check taplo config against TOML and global style policy."""
    if not isinstance(taplo_payload, dict):
        return

    formatting = table(taplo_payload, 'formatting')
    if not formatting:
        issues.append('taplo [formatting] table is required')
        return

    _check_taplo_indent(issues, style_global, formatting)
    _check_int_match(
        issues,
        style_global,
        'column_width',
        formatting,
        'column_width',
        'taplo column_width',
        reference='global.column_width',
    )
    _check_bool_match(
        issues,
        style_global,
        'final_newline',
        formatting,
        'trailing_newline',
        'taplo trailing_newline',
        reference='global.final_newline',
    )
    check_taplo_newline_mode(issues, style_global, formatting)

    for key in _TAPLO_BOOL_KEYS:
        _check_bool_match(
            issues,
            style_toml,
            key,
            formatting,
            key,
            f'taplo {key}',
            reference=f'toml.{key}',
        )
    for key in _TAPLO_INT_KEYS:
        _check_int_match(
            issues,
            style_toml,
            key,
            formatting,
            key,
            f'taplo {key}',
            reference=f'toml.{key}',
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_taplo_indent(issues: list, style_global: dict, taplo_formatting: dict) -> None:
    style_indent = int_value(style_global, 'indent')
    taplo_indent = indent_size(taplo_formatting.get('indent_string'))
    if style_indent is None:
        return
    if taplo_indent is None:
        issues.append(
            'taplo indent_string must be spaces matching format-style.toml [global.indent]'
        )
        return
    if style_indent != taplo_indent:
        issues.append('taplo indent_string must match format-style.toml [global.indent]')


def _check_bool_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    reference: str,
) -> None:
    left_value = bool_value(left, left_key)
    right_value = bool_value(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match format-style.toml [{reference}]')


def _check_int_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    reference: str,
) -> None:
    left_value = int_value(left, left_key)
    right_value = int_value(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match format-style.toml [{reference}]')
