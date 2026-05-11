"""Principle-level format-style checks for config governance.

Responsibility: validate abstract style principles against concrete formatter settings.
Usage: import ``check_principle_consistency`` from the format-style runtime.
Boundary: pure policy validation only; no filesystem reads.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.config.format_style.engines.loading import bool_value
from di_effect_tooling.repo.config.format_style.engines.loading import int_value
from di_effect_tooling.repo.config.format_style.engines.loading import str_value

from .constants import MULTILINE_ARRAY_MIN_ITEMS_FLOOR

# ============================================================================
# Public API
# ============================================================================


def check_principle_consistency(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
    style_json: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    """Validate principle settings against concrete formatter policy tables."""
    _check_tiered_line_width(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_stable_order(
        issues,
        style_principles=style_principles,
        style_toml=style_toml,
        style_json=style_json,
    )
    _check_multiline_structures(
        issues,
        style_principles=style_principles,
        style_toml=style_toml,
    )
    _check_deterministic_lists(
        issues,
        style_principles=style_principles,
        style_markdown=style_markdown,
    )
    _check_low_noise_whitespace(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_tiered_line_width(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    if not bool_value(style_principles, 'tiered_line_width'):
        return
    markdown_width = int_value(style_markdown, 'line_length')
    global_width = int_value(style_global, 'column_width')
    yaml_width = int_value(style_yaml, 'line_length')
    if markdown_width is None or global_width is None or yaml_width is None:
        return
    if markdown_width <= global_width <= yaml_width:
        return
    issues.append(
        'principles.tiered_line_width requires markdown.line_length <= '
        'global.column_width <= yaml.line_length'
    )


def _check_stable_order(
    issues: list,
    *,
    style_principles: dict,
    style_toml: dict,
    style_json: dict,
) -> None:
    if not bool_value(style_principles, 'stable_order'):
        return
    if bool_value(style_toml, 'reorder_keys') is True:
        issues.append('principles.stable_order requires toml.reorder_keys = false')
    if bool_value(style_json, 'sort_keys') is True:
        issues.append('principles.stable_order requires json.sort_keys = false')


def _check_multiline_structures(
    issues: list,
    *,
    style_principles: dict,
    style_toml: dict,
) -> None:
    if not bool_value(style_principles, 'multiline_structures'):
        return
    if bool_value(style_toml, 'array_auto_collapse') is not False:
        issues.append('principles.multiline_structures requires toml.array_auto_collapse = false')
    min_items = int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None:
        return
    if min_items < MULTILINE_ARRAY_MIN_ITEMS_FLOOR:
        issues.append(
            'principles.multiline_structures requires toml.multiline_arrays_min_items >= 2'
        )


def _check_deterministic_lists(
    issues: list,
    *,
    style_principles: dict,
    style_markdown: dict,
) -> None:
    if not bool_value(style_principles, 'deterministic_lists'):
        return
    if str_value(style_markdown, 'ordered_list_style') != 'one':
        issues.append('principles.deterministic_lists requires markdown.ordered_list_style = "one"')
    if str_value(style_markdown, 'unordered_list_style') != 'dash':
        issues.append(
            'principles.deterministic_lists requires markdown.unordered_list_style = "dash"'
        )


def _check_low_noise_whitespace(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
) -> None:
    if not bool_value(style_principles, 'low_noise_whitespace'):
        return
    blank_lines = int_value(style_toml, 'allowed_blank_lines')
    if blank_lines is not None and blank_lines > 1:
        issues.append('principles.low_noise_whitespace requires toml.allowed_blank_lines <= 1')
    if bool_value(style_global, 'final_newline') is not True:
        issues.append('principles.low_noise_whitespace requires global.final_newline = true')
