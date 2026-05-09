"""Markdown and YAML formatter checks for config format-style policy.

Responsibility: compare mdformat, markdownlint, and yamllint settings to style policy.
Usage: import formatter-specific checks from the format-style runtime and tests.
Boundary: pure payload validation only; no filesystem reads.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.config.format_style.model.comparisons import check_int_match
from di_effect_tooling.repo.config.format_style.model.comparisons import check_str_match

from .loading import bool_value
from .loading import int_value
from .loading import str_value
from .loading import table

# ============================================================================
# Public API
# ============================================================================


def check_mdformat_style_consistency(
    issues: list,
    style_global: dict,
    style_markdown: dict,
    mdformat_payload: object,
) -> None:
    """Check mdformat config against markdown and global style policy."""
    if not isinstance(mdformat_payload, dict):
        return

    style_line = int_value(style_markdown, 'line_length')
    md_wrap = int_value(mdformat_payload, 'wrap')
    if style_line is not None and md_wrap is not None and style_line != md_wrap:
        issues.append(
            'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_newline = str_value(style_global, 'newline')
    md_newline = str_value(mdformat_payload, 'end_of_line')
    if style_newline is not None and md_newline is not None and style_newline != md_newline:
        issues.append(
            'mdformat end_of_line must match .config/lint/toml/format-style.toml [global.newline]'
        )

    ordered_style = str_value(style_markdown, 'ordered_list_style')
    md_number = bool_value(mdformat_payload, 'number')
    if ordered_style == 'one' and md_number is not None and md_number:
        issues.append('mdformat number must be false when markdown.ordered_list_style is "one"')
    if ordered_style == 'ordered' and md_number is not None and not md_number:
        issues.append('mdformat number must be true when markdown.ordered_list_style is "ordered"')


def check_markdownlint_style_consistency(
    issues: list,
    style_markdown: dict,
    markdownlint_payload: object,
) -> None:
    """Check markdownlint rules against markdown style policy."""
    if not isinstance(markdownlint_payload, dict):
        return

    line_rule = _rule_table(markdownlint_payload, 'MD013')
    list_indent_rule = _rule_table(markdownlint_payload, 'MD007')
    ordered_rule = _rule_table(markdownlint_payload, 'MD029')
    unordered_rule = _rule_table(markdownlint_payload, 'MD004')
    heading_rule = _rule_table(markdownlint_payload, 'MD003')
    thematic_rule = _rule_table(markdownlint_payload, 'MD035')
    em_open_rule = _rule_table(markdownlint_payload, 'MD049')
    em_close_rule = _rule_table(markdownlint_payload, 'MD050')

    style_line = int_value(style_markdown, 'line_length')
    rule_line = int_value(line_rule, 'line_length')
    if style_line is not None and rule_line is not None and style_line != rule_line:
        issues.append(
            'markdownlint MD013.line_length must match .config/lint/toml/format-style.toml '
            '[markdown.line_length]'
        )

    style_indent = int_value(style_markdown, 'list_indent')
    rule_indent = int_value(list_indent_rule, 'indent')
    if style_indent is not None and rule_indent is not None and style_indent != rule_indent:
        issues.append(
            'markdownlint MD007.indent must match .config/lint/toml/format-style.toml '
            '[markdown.list_indent]'
        )

    check_str_match(
        issues,
        style_markdown,
        'ordered_list_style',
        ordered_rule,
        'style',
        'markdownlint MD029.style',
        section='markdown',
    )
    check_str_match(
        issues,
        style_markdown,
        'unordered_list_style',
        unordered_rule,
        'style',
        'markdownlint MD004.style',
        section='markdown',
    )
    check_str_match(
        issues,
        style_markdown,
        'heading_style',
        heading_rule,
        'style',
        'markdownlint MD003.style',
        section='markdown',
    )
    check_str_match(
        issues,
        style_markdown,
        'thematic_break',
        thematic_rule,
        'style',
        'markdownlint MD035.style',
        section='markdown',
    )
    check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_open_rule,
        'style',
        'markdownlint MD049.style',
        section='markdown',
    )
    check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_close_rule,
        'style',
        'markdownlint MD050.style',
        section='markdown',
    )


def check_yamllint_style_consistency(
    issues: list,
    style_yaml: dict,
    yamllint_payload: object,
) -> None:
    """Check yamllint rules against YAML style policy."""
    if not isinstance(yamllint_payload, dict):
        return

    rules = table(yamllint_payload, 'rules')
    line_length = table(rules, 'line-length')
    indentation = table(rules, 'indentation')

    check_int_match(
        issues,
        style_yaml,
        'line_length',
        line_length,
        'max',
        'yamllint line-length.max',
    )
    check_str_match(
        issues,
        style_yaml,
        'indent_sequences',
        indentation,
        'indent-sequences',
        'yamllint indentation.indent-sequences',
        section='yaml',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _rule_table(payload: object, rule_key: str) -> dict:
    return table(table(payload, 'config'), rule_key)
